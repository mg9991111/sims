"""Two LD2450 per lamp, CROSSED: radar A as normal (measures azimuth), radar B turned 90 deg about its boresight
(measures elevation). A target reported by both, matched on slant range, gets a height.

Model (controller only, no aerosol run):
  - A sees +/-60 deg azimuth x +/-35 deg pitch; B sees +/-35 deg azimuth x +/-60 deg pitch; both 6 m, three targets
    each (nearest three assumed), both on the lamp's aim, no toe-out
  - a height needs the person in both reports and no other reported person within RES_M of slant range (the two
    radars can only be matched on range)
  - the radar's point is the torso (head height - 0.5 m); its height estimate has error = slant range x SIG (angle error)
  - a person is called seated only if the estimate is below standing torso height by 2 errors; otherwise standing
  - several lamps with a height on the same person must all call seated
  - 'hold': the posture call is kept with the remembered position; otherwise it lasts only while reported

py radar2450x.py KEY [seed]   -> results2450/<key>_s<seed>_crossed.npz + printed table
"""
import os, sys, time
import numpy as np
from scenarios import SCENARIOS, ICNIRP_MJ, STAND_Z, SEAT_Z
from agents import make_day
from control import sample, head_metrics
from radar2450 import RANGE_M, MAX_T, HOLD_S, anon_loop

HERE = os.path.dirname(os.path.abspath(__file__))
RES_M = 0.75
VARIANTS = [
    dict(name='cross_perfect', sig=0.0, hold=False, label='Crossed pair, no angle error (field of view and 3-target cap only)'),
    dict(name='cross_2deg', sig=2.0, hold=False, label='Crossed pair, 2 deg elevation error'),
    dict(name='cross_5deg', sig=5.0, hold=False, label='Crossed pair, 5 deg elevation error'),
    dict(name='cross_10deg', sig=10.0, hold=False, label='Crossed pair, 10 deg elevation error'),
    dict(name='cross_5deg_hold', sig=5.0, hold=True, label='Crossed pair, 5 deg, posture call remembered 15 min'),
]


def nearest3(vis, dist):
    dv = np.where(vis, dist, np.inf); order = np.argsort(dv, 1)[:, :MAX_T]
    rep = np.zeros(vis.shape, bool); np.put_along_axis(rep, order, np.isfinite(np.take_along_axis(dv, order, 1)), 1)
    return rep


def crossed_reports(scn, day, rng, sig_deg):
    """-> reported [T,J] (radar A gives x/y), seat_call [T,J], has3d [T,J]"""
    xy, zh, present = day['xy'], day['z'], day['present']; T, J = present.shape
    reported = np.zeros((T, J), bool); n3d = np.zeros((T, J), np.int8); ncall = np.zeros((T, J), np.int8)
    sig = np.radians(sig_deg); torso = zh - 0.5
    for l in scn['lamps']:
        ax, ay, az = l['aimx'] - l['x'], l['aimy'] - l['y'], l['aimz'] - l['z']
        head0, pitch = np.arctan2(ay, ax), np.arcsin(az / np.sqrt(ax * ax + ay * ay + az * az))
        dx, dy, dz = xy[..., 0] - l['x'], xy[..., 1] - l['y'], torso - l['z']
        dh = np.hypot(dx, dy); d = np.sqrt(dh ** 2 + dz ** 2)
        el = np.arcsin(dz / np.maximum(d, 1e-6)) - pitch
        daz = (np.arctan2(dy, dx) - head0 + np.pi) % (2 * np.pi) - np.pi
        inr = present & (d <= RANGE_M)
        repA = nearest3(inr & (np.abs(daz) <= np.radians(60)) & (np.abs(el) <= np.radians(35)), dh)
        repB = nearest3(inr & (np.abs(daz) <= np.radians(35)) & (np.abs(el) <= np.radians(60)), d)
        anyrep = repA | repB; amb = np.zeros((T, J), bool)
        for t0 in range(0, T, 1000):                                     # another reported person at the same range
            dd = np.where(anyrep[t0:t0 + 1000], d[t0:t0 + 1000], np.nan).astype(np.float32)
            gap = np.abs(dd[:, :, None] - dd[:, None, :]); gap[:, np.arange(J), np.arange(J)] = np.inf
            amb[t0:t0 + 1000] = (gap < RES_M).any(2)
        ok = repA & repB & ~amb
        h_est = torso + rng.standard_normal((T, J)).astype(np.float32) * d * sig
        call = ok & (h_est < (STAND_Z - 0.5) - 2 * d * sig - 1e-3)
        reported |= repA; n3d += ok; ncall += call
    return reported, (n3d > 0) & (ncall == n3d), n3d > 0


def controller_view(scn, vols, day, v, seed):
    rng = np.random.default_rng(7000 + seed)
    xy, present, seated = day['xy'], day['present'], day['seated']; T, J = present.shape; L = len(vols)
    xy_r = np.roll(xy, 1, 0) + rng.normal(0, 0.2, xy.shape).astype(np.float32); xy_r[0] = xy[0]
    rep, call, has3d = crossed_reports(scn, day, rng, v['sig'])
    stats = dict(seated_called=float(call[present & seated].mean()) if (present & seated).any() else 0.0,
                 standing_called_seated=float(call[present & ~seated].mean()) if (present & ~seated).any() else 0.0,
                 has_height=float(has3d[present].mean()))
    rep = np.roll(rep, 1, 0); rep[0] = False; call = np.roll(call, 1, 0); call[0] = False          # 1 s lag
    tt = np.arange(T)[:, None]
    last = np.maximum.accumulate(np.where(rep, tt, -1), 0); lc = np.clip(last, 0, None)
    pos = np.take_along_axis(xy_r, lc[:, :, None].repeat(2, 2), 0)
    at_door = np.hypot(pos[..., 0] - scn['door'][0], pos[..., 1] - scn['door'][1]) < 1.0
    active = (last >= 0) & ((tt - last) <= HOLD_S) & (rep | ~at_door)
    seat = np.take_along_axis(call, lc, 0) if v['hold'] else (call & rep)
    zc = np.where(seat, SEAT_Z, STAND_Z).astype(np.float32)
    F = np.zeros((T, L, J), np.float32)
    for ox, oy in ((0, 0), (0.3, 0), (-0.3, 0), (0, 0.3), (0, -0.3)):
        p = pos + np.array([ox, oy], np.float32)
        p[..., 0] = np.clip(p[..., 0], 0.05, scn['LX'] - 0.05); p[..., 1] = np.clip(p[..., 1], 0.05, scn['LY'] - 0.05)
        F = np.maximum(F, sample(vols, p, zc).transpose(1, 0, 2))
    F *= active[:, None, :]
    stats['tracked_share'] = float(active[present].mean())
    return F.astype(np.float64), active, stats


def main(key, seed=1):
    scn = SCENARIOS[key]; fields = np.load(os.path.join(HERE, 'cache', f'fields_{key}.npz'))
    vols = fields['vols'].astype(np.float32); L = len(vols); day = make_day(scn, seed)
    present = day['present']; T, J = present.shape
    V = vols.reshape(L, -1).mean(1).astype(np.float64)
    E = head_metrics(scn, vols, day['xy'], day['z'], day['gaze'], present)
    anyone = present.any(1)
    base = np.load(os.path.join(HERE, 'results2450', f'{key}_s{seed}.npz'), allow_pickle=True)
    bn = list(base['names'])
    print(f"\n{key} seed {seed}: full-output room mean {V.sum():.2f} uW/cm2, {J} people, seated share of person-time "
          f"{100 * day['seated'][present].mean():.0f}%")
    print(f"{'controller':18s} {'F_occ':>6s} | worst person % of ICNIRP (facing) | over limit | has height / seated called seated / standing called seated")
    for n in ('static', 'dual_trust', 'lp_ideal'):
        ci = bn.index(n); print(f"{n:18s} {base['F_occ'][ci]:6.3f} | {100 * base['dose'][0, ci].max() / ICNIRP_MJ:5.0f} |")
    out = {}
    for v in VARIANTS:
        t0 = time.time(); F, active, st = controller_view(scn, vols, day, v, seed)
        S, led = anon_loop(F, active, V)
        dose = np.einsum('tl,mtlj->mj', S.astype(np.float64), E.astype(np.float64)) / 1000.0
        f = float((S @ V)[anyone].mean()); out[v['name']] = (f, dose, st)
        print(f"{v['name']:18s} {f:6.3f} | {100 * dose[0].max() / ICNIRP_MJ:5.0f} | {int((dose[0] > ICNIRP_MJ * 1.001).sum()):3d} | "
              f"{100 * st['has_height']:.0f}% / {100 * st['seated_called']:.0f}% / {100 * st['standing_called_seated']:.1f}%   "
              f"(ledger {led:.1f} mJ, {time.time() - t0:.0f} s)", flush=True)
    np.savez_compressed(os.path.join(HERE, 'results2450', f'{key}_s{seed}_crossed.npz'), names=np.array(list(out)),
                        F_occ=np.array([out[n][0] for n in out]), dose=np.stack([out[n][1] for n in out]),
                        stats=np.array([str({n: out[n][2] for n in out})]))


if __name__ == '__main__':
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1)
