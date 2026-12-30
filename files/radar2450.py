"""Controllers fed by LD2450 radars on the lamps (one or two per lamp), fused across the room, no identities.

LD2450 as modelled (Hi-Link manual figures: 6 m, +/-60 deg azimuth, +/-35 deg pitch; three targets per frame, x/y only):
  - a radar sees a person when the body is within 6 m, within 60 deg of its heading and within 35 deg of its pitch
  - it reports at most three people, ASSUMED to be the three nearest it can see
  - positions are one second old with 0.2 m noise; posture unknown, so everyone is taken as standing
  - the controller remembers a reported position for HOLD_S after reports stop, unless the track ended at the door
  - optional flicker: a seated person shows up only in bursts
Two radars on a lamp are toed out +/-TOE_DEG about the lamp's aim, azimuth plane horizontal (assumed mounting).
Guard: a radar that reports three targets may be hiding more people farther out, so the controller adds a standing
person at the hottest point of that lamp's beam beyond its farthest reported target.

py radar2450.py KEY [seed]   -> results2450/<key>_s<seed>.npz + printed table
"""
import ctypes, os, sys, time
import numpy as np
from scipy.optimize import linprog

ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
from scenarios import SCENARIOS, ICNIRP_MJ, STAND_Z
from agents import make_day
from control import sample, head_metrics, static_level, B_UJ, DX

HERE = os.path.dirname(os.path.abspath(__file__))
RANGE_M, AZ_DEG, PITCH_DEG, MAX_T, TOE_DEG, HOLD_S = 6.0, 60.0, 35.0, 3, 9.0, 900

VARIANTS = [
    dict(name='single_guard', radars=1, guard=True, label='One LD2450 per lamp, guard on'),
    dict(name='dual_guard', radars=2, guard=True, label='Two LD2450 per lamp, guard on'),
    dict(name='dual_trust', radars=2, guard=False, label='Two LD2450 per lamp, tracked people only'),
    dict(name='dual_guard_flicker', radars=2, guard=True, flicker=(10.0, 40.0),
         label='Two LD2450, guard on, seated people seen 20% of the time'),
    dict(name='dual_trust_flicker', radars=2, guard=False, flicker=(10.0, 40.0),
         label='Two LD2450, tracked only, seated people seen 20% of the time'),
    # worst case for the three-target cap: each radar reports the three FARTHEST people it can see
    dict(name='far3_trust', radars=2, guard=False, select='far', label='Radars report the farthest three, tracked people only'),
    dict(name='far3_guard', radars=2, guard=True, select='far',
         label='Radars report the farthest three; a full radar assumes a person at the hottest point of its beam'),
]


def radar_reports(scn, day, n_radars, rng, flicker=None, select='near'):
    """-> reported [T,J] by any radar, r_guard [T,L] (distance of the farthest target of a full radar, inf if none full),
    seen_share: share of person-seconds visible to at least one radar before the three-target cap."""
    xy, zh, present, seated = day['xy'], day['z'], day['present'], day['seated']
    T, J = present.shape; L = len(scn['lamps'])
    reported = np.zeros((T, J), bool); visible_any = np.zeros((T, J), bool)
    r_guard = np.full((T, L), np.inf, np.float32)
    for li, l in enumerate(scn['lamps']):
        ax, ay, az = l['aimx'] - l['x'], l['aimy'] - l['y'], l['aimz'] - l['z']
        head0, pitch = np.arctan2(ay, ax), np.arcsin(az / np.sqrt(ax * ax + ay * ay + az * az))
        dx, dy, dz = xy[..., 0] - l['x'], xy[..., 1] - l['y'], (zh - 0.5) - l['z']       # to the torso
        dh = np.hypot(dx, dy); d = np.sqrt(dh ** 2 + dz ** 2)
        el = np.arcsin(dz / np.maximum(d, 1e-6)); bearing = np.arctan2(dy, dx)
        for toe in ([0.0] if n_radars == 1 else [-TOE_DEG, TOE_DEG]):
            daz = (bearing - (head0 + np.radians(toe)) + np.pi) % (2 * np.pi) - np.pi
            vis = present & (d <= RANGE_M) & (np.abs(daz) <= np.radians(AZ_DEG)) & (np.abs(el - pitch) <= np.radians(PITCH_DEG))
            if flicker:
                on = np.zeros((T, J), bool); state = rng.random(J) < flicker[0] / sum(flicker)
                u = rng.random((T, J))
                for t in range(T):
                    state = np.where(state, u[t] > 1 / flicker[0], u[t] < 1 / flicker[1]); on[t] = state
                vis &= on | ~seated                                              # moving / standing people always show
            visible_any |= vis
            dv = np.where(vis, dh if select == 'near' else -dh, np.inf)
            order = np.argsort(dv, 1)[:, :MAX_T]
            dsel = np.take_along_axis(dv, order, 1)
            rep = np.zeros((T, J), bool); np.put_along_axis(rep, order, np.isfinite(dsel), 1)
            reported |= rep
            full = np.isfinite(dsel).sum(1) >= MAX_T
            # nearest-three: hidden people are beyond the farthest report. Otherwise they could be anywhere (r = 0).
            r_guard[:, li] = np.minimum(r_guard[:, li], np.where(full, dsel.max(1) if select == 'near' else 0.0, np.inf))
    seen_share = visible_any[present].mean() if present.any() else 0.0
    return reported, r_guard, float(seen_share)


def guard_table(scn, vols):
    """For each lamp and distance r (0.25 m bins): all-lamp dose rates at the hottest standing-height point of that
    lamp's field at horizontal distance >= r.  -> [L, nbins, L]"""
    L = len(vols); k = int(round(STAND_Z / DX - 0.5))
    plane = vols[:, :, :, k]                                                     # [L,nx,ny]
    X, Y = np.meshgrid((np.arange(plane.shape[1]) + .5) * DX, (np.arange(plane.shape[2]) + .5) * DX, indexing='ij')
    bins = np.arange(0, 14.01, 0.25); tab = np.zeros((L, len(bins), L), np.float32)
    for li, l in enumerate(scn['lamps']):
        dh = np.hypot(X - l['x'], Y - l['y'])
        for bi, r in enumerate(bins):
            m = dh >= r
            if m.any():
                i = np.argmax(np.where(m, plane[li], -1)); tab[li, bi] = plane.reshape(L, -1)[:, i]
    return bins, tab


def controller_view(scn, vols, day, v, seed):
    rng = np.random.default_rng(5000 + seed)
    xy, present = day['xy'], day['present']; T, J = present.shape; L = len(vols)
    xy_r = np.roll(xy, 1, 0) + rng.normal(0, 0.2, xy.shape).astype(np.float32); xy_r[0] = xy[0]
    rep, r_guard, seen_share = radar_reports(scn, day, v['radars'], rng, v.get('flicker'), v.get('select', 'near'))
    rep = np.roll(rep, 1, 0); rep[0] = False; r_guard = np.roll(r_guard, 1, 0); r_guard[0] = np.inf       # 1 s lag
    tt = np.arange(T)[:, None]
    last = np.maximum.accumulate(np.where(rep, tt, -1), 0)                                             # [T,J]
    pos = np.take_along_axis(xy_r, np.clip(last, 0, None)[:, :, None].repeat(2, 2), 0)
    at_door = np.hypot(pos[..., 0] - scn['door'][0], pos[..., 1] - scn['door'][1]) < 1.0
    active = (last >= 0) & ((tt - last) <= HOLD_S) & (rep | ~at_door)
    F = np.zeros((T, L, J), np.float32)
    for ox, oy in ((0, 0), (0.3, 0), (-0.3, 0), (0, 0.3), (0, -0.3)):
        p = pos + np.array([ox, oy], np.float32)
        p[..., 0] = np.clip(p[..., 0], 0.05, scn['LX'] - 0.05); p[..., 1] = np.clip(p[..., 1], 0.05, scn['LY'] - 0.05)
        F = np.maximum(F, sample(vols, p, np.full(p.shape[:2], STAND_Z, np.float32)).transpose(1, 0, 2))
    F *= active[:, None, :]
    if v['guard']:
        bins, tab = guard_table(scn, vols)
        bi = np.clip(np.searchsorted(bins, np.where(np.isfinite(r_guard), r_guard, 0), side='right') - 1, 0, len(bins) - 1)
        G = tab[np.arange(L)[None, :], bi]                                       # [T, Lguard, L] rates from every lamp
        G = G * np.isfinite(r_guard)[:, :, None]
        F = np.concatenate([F, G.transpose(0, 2, 1)], 2)                         # extra columns = guard persons
        active = np.concatenate([active, np.isfinite(r_guard)], 1)
    stats = dict(seen_share=seen_share, tracked_share=float(active[:, :J][present].mean()),
                 ghost_s=float((active[:, :J] & ~present).sum() / max(1, present.sum())),
                 full_share=float(np.isfinite(r_guard).any(1).mean()))
    return F.astype(np.float64), active, stats


def anon_loop(F, active, V, lp_every=5):
    """Per-lamp LP with one worst-case ledger for the room, paced over the rest of the day."""
    T, L, P = F.shape; S = np.ones((T, L), np.float32); D = 0.0; s_lp = np.ones(L); last = None
    for t in range(T):
        idx = np.flatnonzero(active[t])
        if len(idx) == 0:
            last = None; continue
        A = F[t][:, idx].T; b = np.full(len(idx), max(B_UJ - D, 0) / max(T - t, 60))
        key = idx.tobytes()
        if t % lp_every == 0 or key != last:
            if (A.sum(1) <= b).all(): s_lp = np.ones(L)
            else:
                r = linprog(-V, A_ub=A, b_ub=b, bounds=[(0, 1)] * L, method='highs')
                s_lp = np.clip(r.x, 0, 1) if r.status == 0 else np.zeros(L)
            last = key
        r = A @ s_lp
        q = np.where(r > 1e-12, b / np.maximum(r, 1e-12), np.inf).min()
        s = s_lp * min(1.0, q); S[t] = s; D += (A @ s).max()
    return S, D / 1000.0


def main(key, seed=1):
    import torch
    from transport import transport
    from run import KS, DEP_DECAY_H
    scn = SCENARIOS[key]; fields = np.load(os.path.join(HERE, 'cache', f'fields_{key}.npz'))
    vols = fields['vols'].astype(np.float32); L = len(vols); day = make_day(scn, seed)
    present = day['present']; T, J = present.shape
    V = vols.reshape(L, -1).mean(1).astype(np.float64)
    E = head_metrics(scn, vols, day['xy'], day['z'], day['gaze'], present)
    old = np.load(os.path.join(HERE, 'cache', f'ctrl_{key}_s{seed}.npz'), allow_pickle=True)
    from control import CNAMES
    names = ['none', 'static', 'lp_2d_anon', 'lp_ideal']; S = [old['S'][CNAMES.index(n)] for n in names]
    stats = {}; led = {}
    for v in VARIANTS:
        t0 = time.time(); F, active, st = controller_view(scn, vols, day, v, seed)
        s, d = anon_loop(F, active, V); S.append(s); names.append(v['name']); stats[v['name']] = st; led[v['name']] = d
        print(f"  {v['name']}: {time.time() - t0:.0f} s", flush=True)
    S = np.stack(S)
    dose = np.einsum('ctl,mtlj->mcj', S.astype(np.float64), E.astype(np.float64)) / 1000.0
    anyone = present.any(1); F_occ = (S @ V)[:, anyone].mean(1)
    lam0 = scn['vent_ach'] + DEP_DECAY_H
    inh, air = transport(scn, vols, S, day, KS, lam0, seed=seed)
    sus = ~day['infector']; I = inh[1][:, sus].sum(1)
    os.makedirs(os.path.join(HERE, 'results2450'), exist_ok=True)
    np.savez_compressed(os.path.join(HERE, 'results2450', f'{key}_s{seed}.npz'), names=np.array(names), dose=dose, F_occ=F_occ,
                        inh=inh, V=V, hours=present.sum(0) / 3600, stats=np.array([str(stats)]))
    print(f"\n{key} seed {seed}: full-output room mean {V.sum():.2f} uW/cm2, {J} people")
    print(f"{'controller':20s} {'F_occ':>6s} {'%full':>5s} {'dose cut':>8s} | worst person % of ICNIRP (facing / top of head) | people over limit | seen / tracked share, ghost time, radar-full share, ledger")
    for ci, n in enumerate(names):
        st = stats.get(n)
        extra = (f"{100 * st['seen_share']:.0f}% / {100 * st['tracked_share']:.0f}%, {100 * st['ghost_s']:.0f}%, {100 * st['full_share']:.0f}%, {led[n]:.1f} mJ" if st else '')
        print(f"{n:20s} {F_occ[ci]:6.3f} {100 * F_occ[ci] / V.sum():5.0f} {100 * (1 - I[ci] / I[0]):7.0f}% | {100 * dose[0, ci].max() / ICNIRP_MJ:20.0f} / {100 * dose[1, ci].max() / ICNIRP_MJ:3.0f} "
              f"| {int((dose[0, ci] > ICNIRP_MJ * 1.001).sum()):3d} | {extra}")


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1)
