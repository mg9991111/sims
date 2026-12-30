"""A dedicated room tracker (overhead 3D sensor, not on the lamps): sees every head, and keeps a track per person for
as long as that person stays in the room.

Sensor as modelled (ASSUMED): every person in the room is tracked; head position one second old with 0.1 m noise;
controller margin mxy sideways / mz upward; a track ends when the person leaves the room.
Ledger: one per track. A new track cannot be told from someone who left earlier, so it starts with the highest dose
any ended track had reached that day (worst case).

  trk_m11   margin 0.1 / 0.1 m
  trk_m00   no margin
  trk_m11_noid, trk_m00_noid   same sensor, no track ledgers: one worst-case ledger for the room (for comparison)

py room_tracker.py [KEY ...] [--air]
"""
import os, sys, time
import numpy as np
from scipy.optimize import linprog
from scenarios import SCENARIOS, ICNIRP_MJ
from agents import make_day
from control import sample, head_metrics, B_UJ, CNAMES

HERE = os.path.dirname(os.path.abspath(__file__))
VARIANTS = [dict(name='trk_m11', mxy=0.1, mz=0.1, ids=True), dict(name='trk_m00', mxy=0.0, mz=0.0, ids=True),
            dict(name='trk_m11_noid', mxy=0.1, mz=0.1, ids=False), dict(name='trk_m00_noid', mxy=0.0, mz=0.0, ids=False)]


def loop(Ft, seen, V, ids):
    T, L, J = Ft.shape; S = np.ones((T, L), np.float32); D = np.zeros(J); Droom = 0.0; pool = 0.0
    s_lp = np.ones(L); last = None; prev = np.zeros(J, bool)
    for t in range(T):
        now = seen[t]
        if ids:
            gone = prev & ~now
            if gone.any(): pool = max(pool, D[gone].max())
            new = now & ~prev
            if new.any(): D[new] = pool                    # could be anyone who left before
        prev = now; idx = np.flatnonzero(now)
        if len(idx) == 0:
            last = None; continue
        A = Ft[t][:, idx].T; rem = max(T - t, 60)
        b = np.clip(B_UJ - (D[idx] if ids else Droom), 0, None) / rem * np.ones(len(idx))
        k = idx.tobytes()
        if t % 5 == 0 or k != last:
            if (A.sum(1) <= b).all(): s_lp = np.ones(L)
            else:
                r = linprog(-V, A_ub=A, b_ub=b, bounds=[(0, 1)] * L, method='highs')
                s_lp = np.clip(r.x, 0, 1) if r.status == 0 else np.zeros(L)
            last = k
        rate = A @ s_lp; s = s_lp * min(1.0, np.where(rate > 1e-12, b / np.maximum(rate, 1e-12), np.inf).min()); S[t] = s
        rate = A @ s
        if ids: D[idx] += rate
        else: Droom += rate.max()
    return S, pool / 1000.0


def main(key, seed=1, air=False):
    scn = SCENARIOS[key]; vols = np.load(os.path.join(HERE, 'cache', f'fields_{key}.npz'))['vols'].astype(np.float32)
    L = len(vols); day = make_day(scn, seed); xy, present = day['xy'], day['present']; T, J = present.shape
    anyone = present.any(1); V = vols.reshape(L, -1).mean(1).astype(np.float64)
    E = head_metrics(scn, vols, xy, day['z'], day['gaze'], present)
    rng = np.random.default_rng(9000 + seed)
    xy_r = np.roll(xy, 1, 0) + rng.normal(0, 0.1, xy.shape).astype(np.float32); xy_r[0] = xy[0]
    z_r = np.roll(day['z'], 1, 0); z_r[0] = day['z'][0]; seen = np.roll(present, 1, 0); seen[0] = False
    old = np.load(os.path.join(HERE, 'cache', f'ctrl_{key}_s{seed}.npz'), allow_pickle=True)
    names = ['none', 'static', 'lp_anon', 'lp_ideal']; S = [old['S'][CNAMES.index(n)] for n in names]; info = {}
    for v in VARIANTS:
        t0 = time.time(); F = np.zeros((T, L, J), np.float32)
        for ox, oy in ((0, 0), (v['mxy'], 0), (-v['mxy'], 0), (0, v['mxy']), (0, -v['mxy'])) if v['mxy'] else ((0, 0),):
            p = xy_r + np.array([ox, oy], np.float32)
            p[..., 0] = np.clip(p[..., 0], 0.05, scn['LX'] - 0.05); p[..., 1] = np.clip(p[..., 1], 0.05, scn['LY'] - 0.05)
            for dz in ((0.0, v['mz']) if v['mz'] else (0.0,)): F = np.maximum(F, sample(vols, p, z_r + dz).transpose(1, 0, 2))
        s, pool = loop((F * seen[:, None, :]).astype(np.float64), seen, V, v['ids']); S.append(s); names.append(v['name'])
        info[v['name']] = f"highest dose carried over to new tracks {pool:.1f} mJ, {time.time() - t0:.0f} s"
    S = np.stack(S); dose = np.einsum('ctl,mtlj->mcj', S.astype(np.float64), E.astype(np.float64)) / 1000.0
    F_occ = (S @ V)[:, anyone].mean(1); cut = None
    if air:
        from transport import transport
        from run import KS, DEP_DECAY_H
        inh, _ = transport(scn, vols, S, day, KS, scn['vent_ach'] + DEP_DECAY_H, seed=seed)
        I = inh[1][:, ~day['infector']].sum(1); cut = 100 * (1 - I / I[0])
    os.makedirs(os.path.join(HERE, 'results_room_tracker'), exist_ok=True)
    np.savez_compressed(os.path.join(HERE, 'results_room_tracker', f'{key}_s{seed}.npz'), names=np.array(names), dose=dose, F_occ=F_occ,
                        V=V, cut=np.array(cut if cut is not None else []))
    print(f"\n{key} seed {seed}: full-output room mean {V.sum():.2f} uW/cm2, {J} people")
    print(f"{'controller':14s} {'F_occ':>6s} {'%full':>5s} {'dose cut':>8s} | worst person % of ICNIRP: facing (who) / top of head | over limit | mean lamp levels while occupied")
    for ci, n in enumerate(names):
        w = int(dose[0, ci].argmax())
        print(f"{n:14s} {F_occ[ci]:6.3f} {100 * F_occ[ci] / V.sum():5.0f} {(f'{cut[ci]:7.0f}%' if cut is not None else '       -')} | "
              f"{100 * dose[0, ci].max() / ICNIRP_MJ:5.0f} ({day['label'][w]} {w}) / {100 * dose[1, ci].max() / ICNIRP_MJ:3.0f} | "
              f"{int((dose[0, ci] > ICNIRP_MJ * 1.001).sum()):2d} | {np.round(S[ci][anyone].mean(0), 2)}  {info.get(n, '')}")


if __name__ == '__main__':
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    for k in [x for x in sys.argv[1:] if not x.startswith('--')] or ['classroom_4L_T60', 'office_4L_T60', 'waiting_2L_T60']:
        main(k, 1, '--air' in sys.argv)
