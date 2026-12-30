"""Lamp controllers and personal dose accounting.

All controllers see the same people (agents.make_day) and return a dim level per lamp per second, S[C,T,L] in 0..1.
Tracking controllers keep a dose ledger and never let their own estimate of anyone's 8 h dose pass the ICNIRP limit:
at every second each person's dose rate is held to (limit - dose so far) / (time left in the day).

Dose metrics (uW/cm2 at the head point, per lamp at full output):
  facing    surface turned straight at the lamp; summed over lamps = fluence rate at the head (strictest, no pose needed)
  skin_h    horizontal surface facing up (top of head), Illuminate's skin plane
  eye_worst vertical surface turned toward each lamp, lamp counted only if under 40 deg above the horizon (Illuminate eye plane)
  eye_gaze  the same but along the person's actual gaze, 80 x 120 deg window
"""
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.optimize import linprog
from scenarios import ICNIRP_MJ, DAY_S, STAND_Z

DX = 0.1
B_UJ = ICNIRP_MJ * 1000.0            # limit in uJ/cm2 (= uW s / cm2)
STEPS = np.array([0.0, 0.2, 0.4, 0.7, 1.0])
METRICS = ['facing', 'skin_h', 'eye_worst', 'eye_gaze']

CONTROLLERS = [
    dict(name='none', kind='none', label='No far-UVC'),
    dict(name='full', kind='full', label='Full output always (ACGIH-style install)'),
    dict(name='static', kind='static', label='Fixed dim level that passes the ICNIRP room check'),
    dict(name='presence', kind='presence', label='Presence radar: full when empty, fixed ICNIRP level when occupied'),
    dict(name='track_uniform', kind='track', per_lamp=False, ledger='id', sense='ideal', met='facing', pace='day',
         label='Tracking, all lamps dim together'),
    dict(name='lp_ideal', kind='track', per_lamp=True, ledger='id', sense='ideal', met='facing', pace='day',
         label='Ideal radar: per-lamp dimming, knows who is who and their posture'),
    dict(name='lp_ideal_reg', kind='track', per_lamp=True, ledger='id', sense='ideal', met='reg', pace='day',
         label='Ideal radar, metering Illuminate\'s skin and eye planes'),
    dict(name='lp_anon', kind='track', per_lamp=True, ledger='anon', sense='ideal', met='facing', pace='day',
         label='Ideal positions, no identities (one worst-case ledger for the room)'),
    dict(name='lp_2d', kind='track', per_lamp=True, ledger='id', sense='2d', met='facing', pace='day',
         label='2D radar (x/y only, 0.2 m noise, 1 s lag, everyone assumed standing), identities kept'),
    dict(name='lp_2d_anon', kind='track', per_lamp=True, ledger='anon', sense='2d', met='facing', pace='day',
         label='2D radar, no identities'),
    dict(name='lp_steps', kind='track', per_lamp=True, ledger='id', sense='ideal', met='facing', pace='day', steps=True,
         label='Ideal radar, lamp limited to its real steps (off / 20 / 40 / 70 / full)'),
    dict(name='lp_spend2h', kind='track', per_lamp=True, ledger='id', sense='ideal', met='facing', pace='2h',
         label='Ideal radar, budget paced over a rolling 2 h instead of the rest of the day'),
]
CNAMES = [c['name'] for c in CONTROLLERS]


def sample(vols, xy, z):
    """Trilinear sample of per-lamp volumes [L,nx,ny,nz] at points; xy [...,2], z [...] -> [L, ...]."""
    c = np.stack([xy[..., 0] / DX - 0.5, xy[..., 1] / DX - 0.5, z / DX - 0.5])
    return np.stack([map_coordinates(v, c, order=1, mode='nearest') for v in vols])


def head_metrics(scn, vols, xy, z, gaze, present):
    """-> E [M, T, L, J] uW/cm2 at full output, zero when absent."""
    F = sample(vols, xy, z).transpose(1, 0, 2)                      # [T,L,J]
    lp = np.array([[l['x'], l['y'], l['z']] for l in scn['lamps']], np.float32)
    dx = lp[None, :, None, 0] - xy[:, None, :, 0]; dy = lp[None, :, None, 1] - xy[:, None, :, 1]
    dz = lp[None, :, None, 2] - z[:, None, :]
    dh = np.hypot(dx, dy); d = np.sqrt(dh ** 2 + dz ** 2)
    in_v = (dz / np.maximum(dh, 1e-6)) <= np.tan(np.radians(40))    # lamp no more than 40 deg above eye level
    cos_az = (dx * gaze[:, None, :, 0] + dy * gaze[:, None, :, 1]) / np.maximum(dh, 1e-6)
    E = np.stack([F, F * np.clip(dz, 0, None) / d, F * (dh / d) * in_v,
                  F * (dh / d) * in_v * np.clip(cos_az, 0, None) * (cos_az >= 0.5)])
    return (E * present[None, :, None, :]).astype(np.float32)


def static_level(fields):
    """Largest uniform dim level that passes guv-calcs' standing-height skin and eye planes for 8 h."""
    worst = max(fields['skin8h'].sum(0).max(), fields['eye8h'].sum(0).max())
    return float(min(1.0, ICNIRP_MJ / worst)), float(worst)


def run_controllers(scn, fields, day, seed=0, lp_every=5, controllers=CONTROLLERS):
    rng = np.random.default_rng(1000 + seed)
    vols = fields['vols'].astype(np.float32); L = len(vols)
    xy, z, present, gaze = day['xy'], day['z'], day['present'], day['gaze']
    T, J = present.shape
    E = head_metrics(scn, vols, xy, z, gaze, present)                  # true, [M,T,L,J]
    V = vols.reshape(L, -1).mean(1).astype(np.float64)                 # room-mean fluence per lamp at full
    zc = (np.arange(vols.shape[3]) + 0.5) * DX
    Vbz = vols[:, :, :, (zc > 0.8) & (zc < 1.8)].reshape(L, -1).mean(1)
    s0, worst8h = static_level(fields)

    # what a 2D radar would give: last second's position plus noise, posture unknown -> standing height,
    # and the largest reading within 0.3 m to cover the position error
    xy_r = np.roll(xy, 1, 0) + rng.normal(0, 0.2, xy.shape).astype(np.float32); xy_r[0] = xy[0]
    seen_2d = np.roll(present, 1, 0); seen_2d[0] = present[0]
    F2 = np.zeros((T, L, J), np.float32)
    for ox, oy in ((0, 0), (0.3, 0), (-0.3, 0), (0, 0.3), (0, -0.3)):
        p = xy_r + np.array([ox, oy], np.float32)
        p[..., 0] = np.clip(p[..., 0], 0.05, scn['LX'] - 0.05); p[..., 1] = np.clip(p[..., 1], 0.05, scn['LY'] - 0.05)
        F2 = np.maximum(F2, sample(vols, p, np.full(p.shape[:2], STAND_Z, np.float32)).transpose(1, 0, 2))
    F2 *= seen_2d[:, None, :]

    S = np.zeros((len(controllers), T, L), np.float32)
    ledgers = {}
    anyone = present.any(1)
    for ci, c in enumerate(controllers):
        if c['kind'] == 'none':
            continue
        if c['kind'] == 'full':
            S[ci] = 1; continue
        if c['kind'] == 'static':
            S[ci] = s0; continue
        if c['kind'] == 'presence':
            S[ci] = np.where(anyone, s0, 1.0)[:, None]; continue
        # ---- tracking controllers
        if c['sense'] == '2d':
            Eh, seen = [F2.astype(np.float64)], seen_2d
        else:
            Eh = [E[0].astype(np.float64)] if c['met'] == 'facing' else [E[1].astype(np.float64), E[2].astype(np.float64)]
            seen = present
        nm = len(Eh); anon = c['ledger'] == 'anon'
        D = np.zeros(nm) if anon else np.zeros((nm, J))
        s_lp = np.ones(L); last_set = None
        for t in range(T):
            pres = seen[t]
            if not pres.any():
                S[ci, t] = 1.0; last_set = None; continue
            idx = np.flatnonzero(pres)
            rem = max(T - t, 60) if c['pace'] == 'day' else max(min(T - t, 7200), 60)
            A = np.concatenate([Eh[m][t][:, idx].T for m in range(nm)])            # [nm*Jp, L]
            b = np.concatenate([np.full(len(idx), B_UJ - D[m]) if anon else (B_UJ - D[m, idx]) for m in range(nm)])
            b = np.clip(b, 0, None) / rem
            if c['per_lamp']:
                key = idx.tobytes()
                if t % lp_every == 0 or key != last_set:
                    if (A.sum(1) <= b).all():
                        s_lp = np.ones(L)
                    else:
                        r = linprog(-V, A_ub=A, b_ub=b, bounds=[(0, 1)] * L, method='highs')
                        s_lp = np.clip(r.x, 0, 1) if r.status == 0 else np.zeros(L)
                    last_set = key
                s = s_lp.copy()
            else:
                s = np.ones(L)
            r = A @ s
            with np.errstate(divide='ignore', invalid='ignore'):
                q = np.where(r > 1e-12, b / r, np.inf).min()
            s = s * min(1.0, q)
            if c.get('steps'):
                s = STEPS[np.searchsorted(STEPS, s + 1e-9, side='right') - 1]
            S[ci, t] = s
            for m in range(nm):
                rate = Eh[m][t].T @ s                                               # [J]
                if anon: D[m] += rate.max()
                else: D[m] += rate
        ledgers[c['name']] = D / 1000.0                                             # mJ/cm2

    dose = np.einsum('ctl,mtlj->mcj', S.astype(np.float64), E.astype(np.float64)) / 1000.0   # mJ/cm2 [M,C,J]
    Fbar = S @ V                                                                    # [C,T] room-mean fluence
    out = dict(S=S, dose=dose, V=V, Vbz=Vbz, s0=s0, worst8h=worst8h, anyone=anyone,
               F_all=Fbar.mean(1), F_occ=Fbar[:, anyone].mean(1), Fbz_occ=(S @ Vbz)[:, anyone].mean(1),
               Fbar_min=Fbar.reshape(len(controllers), -1, 60).mean(2),
               S_occ_mean=S[:, anyone].mean(1), hours=present.sum(0) / 3600.0)
    return out, ledgers


if __name__ == '__main__':
    import os, sys, time
    from scenarios import SCENARIOS
    from agents import make_day
    key = sys.argv[1] if len(sys.argv) > 1 else 'office_4L_T60'
    scn = SCENARIOS[key]
    fields = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cache', f'fields_{key}.npz'))
    day = make_day(scn, 1)
    t0 = time.time(); out, led = run_controllers(scn, fields, day, 1); print(f'{time.time() - t0:.0f} s')
    print(f'{key}: static level {out["s0"]:.3f} (worst 8 h plane dose at full {out["worst8h"]:.0f} mJ), full room-mean {out["V"].sum():.2f} uW/cm2')
    print(f'{"controller":14s} F_occ  F_bz   %full | max 8h dose mJ/cm2: ' + ' '.join(f'{m:>9s}' for m in METRICS) + ' | ledger max')
    for ci, c in enumerate(CONTROLLERS):
        lm = led.get(c['name']); lm = f'{np.max(lm):.1f}' if lm is not None else ''
        print(f'{c["name"]:14s} {out["F_occ"][ci]:.3f} {out["Fbz_occ"][ci]:.3f} {100 * out["F_occ"][ci] / out["V"].sum():5.0f} | ' +
              ' '.join(f'{out["dose"][m, ci].max():9.1f}' for m in range(4)) + f' | {lm}')
