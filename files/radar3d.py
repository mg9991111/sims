"""One 3D radar per lamp: tracked people have a head position in x, y and z, so the controller meters the dose rate at
each tracked head instead of a distance.

Sensor as modelled (ASSUMED, generic 60 GHz 3D radar): 8 m, +/-60 deg both axes about the lamp's aim, tracks the
nearest CAP people it can see, never loses a still person, positions one second old with 0.1 m noise.
Controller margin: largest reading within mxy sideways and up to mz higher than the reported head (variants below).
Untracked people: a radar at its cap may be hiding people beyond its farthest track; a point no radar can see may
hold anyone. Those points carry an unknown person, standing or seated. No identities: one ledger for the room.

  r3d_m00 .. r3d_m32    20 tracks, margins 0/0, 0.1/0.1, 0.3/0, 0.3/0.2 m; paced ledger (limit minus worst-case dose
                        so far, over the time left)
  r3d_m11_cap5          5 tracks per radar
  r3d_m11_rate          no ledger at all: every tracked head held under limit / 8 h at every instant

py radar3d.py KEY [seed] [--air]   -> results_radar3d/<key>_s<seed>.npz + printed table
"""
import os, sys, time
import numpy as np
from scipy.optimize import linprog
from scenarios import SCENARIOS, ICNIRP_MJ, DAY_S, STAND_Z, SEAT_Z
from agents import make_day
from control import sample, head_metrics, B_UJ, CNAMES
from seatmap import pareto

HERE = os.path.dirname(os.path.abspath(__file__))
RANGE_M, FOV, QUANT = 8.0, np.radians(60), 0.25
VARIANTS = [  # mxy / mz: controller margin on the reported head, metres sideways / upward
    dict(name='r3d_m00', cap=20, ledger=True, mxy=0.0, mz=0.0), dict(name='r3d_m11', cap=20, ledger=True, mxy=0.1, mz=0.1),
    dict(name='r3d_m30', cap=20, ledger=True, mxy=0.3, mz=0.0), dict(name='r3d_m32', cap=20, ledger=True, mxy=0.3, mz=0.2),
    dict(name='r3d_m11_cap5', cap=5, ledger=True, mxy=0.1, mz=0.1), dict(name='r3d_m11_rate', cap=20, ledger=False, mxy=0.1, mz=0.1)]


def geom(scn, x, y, zt):
    sl, vis = [], []
    for l in scn['lamps']:
        ax, ay, az = l['aimx'] - l['x'], l['aimy'] - l['y'], l['aimz'] - l['z']
        head0, pitch = np.arctan2(ay, ax), np.arcsin(az / np.sqrt(ax * ax + ay * ay + az * az))
        dx, dy, dz = x - l['x'], y - l['y'], zt - l['z']
        d = np.sqrt(dx * dx + dy * dy + dz * dz)
        el = np.arcsin(dz / np.maximum(d, 1e-6)) - pitch
        daz = (np.arctan2(dy, dx) - head0 + np.pi) % (2 * np.pi) - np.pi
        sl.append(d); vis.append((d <= RANGE_M) & (np.abs(daz) <= FOV) & (np.abs(el) <= FOV))
    return np.stack(sl, -1), np.stack(vis, -1)


def sense(scn, day, cap):
    """-> tracked [T,J], full [T,L], rN [T,L] (range of the farthest track of a full radar), all one second late"""
    xy, zh, present = day['xy'], day['z'], day['present']; T, J = present.shape; L = len(scn['lamps'])
    sl, vis = geom(scn, xy[..., 0], xy[..., 1], zh - 0.5)
    tracked = np.zeros((T, J), bool); full = np.zeros((T, L), bool); rN = np.full((T, L), np.inf)
    for l in range(L):
        d = np.where(vis[..., l] & present, sl[..., l], np.inf); order = np.argsort(d, 1)[:, :cap]
        dsel = np.take_along_axis(d, order, 1); rep = np.zeros((T, J), bool); np.put_along_axis(rep, order, np.isfinite(dsel), 1)
        tracked |= rep; full[:, l] = np.isfinite(dsel).sum(1) >= cap
        rN[:, l] = np.where(full[:, l], np.floor(np.where(np.isfinite(dsel), dsel, 0).max(1) / QUANT) * QUANT, np.inf)
    seen_any = (vis.any(2) & present)
    for a, fill in ((tracked, False), (full, False), (rN, np.inf)):
        a[1:] = a[:-1].copy(); a[0] = fill
    return tracked, full, rN, float(seen_any[present].mean())


def main(key, seed=1, air=False):
    scn = SCENARIOS[key]; vols = np.load(os.path.join(HERE, 'cache', f'fields_{key}.npz'))['vols'].astype(np.float32)
    L = len(vols); day = make_day(scn, seed); xy, present = day['xy'], day['present']; T, J = present.shape
    anyone = present.any(1); V = vols.reshape(L, -1).mean(1).astype(np.float64)
    E = head_metrics(scn, vols, xy, day['z'], day['gaze'], present)
    rng = np.random.default_rng(9000 + seed)
    xy_r = np.roll(xy, 1, 0) + rng.normal(0, 0.1, xy.shape).astype(np.float32); xy_r[0] = xy[0]
    z_r = np.roll(day['z'], 1, 0); z_r[0] = day['z'][0]
    reads = {}

    def read(mxy, mz):                                                         # what the controller reads at each head
        if (mxy, mz) not in reads:
            F = np.zeros((T, L, J), np.float32)
            for ox, oy in ((0, 0), (mxy, 0), (-mxy, 0), (0, mxy), (0, -mxy)) if mxy else ((0, 0),):
                p = xy_r + np.array([ox, oy], np.float32)
                p[..., 0] = np.clip(p[..., 0], 0.05, scn['LX'] - 0.05); p[..., 1] = np.clip(p[..., 1], 0.05, scn['LY'] - 0.05)
                for dz in ((0.0, mz) if mz else (0.0,)): F = np.maximum(F, sample(vols, p, z_r + dz).transpose(1, 0, 2))
            reads[(mxy, mz)] = F
        return reads[(mxy, mz)]
    # points an untracked person could stand or sit at
    gx = np.arange(0.15, scn['LX'] - 0.1, 0.2); gy = np.arange(0.15, scn['LY'] - 0.1, 0.2)
    X, Y = [a.ravel().astype(np.float32) for a in np.meshgrid(gx, gy, indexing='ij')]; P = len(X); g = np.stack([X, Y], 1)
    A = np.concatenate([sample(vols, g, np.full(P, STAND_Z, np.float32)).T, sample(vols, g, np.full(P, SEAT_Z, np.float32)).T]).astype(np.float64)
    slg, visg = geom(scn, np.tile(X, 2), np.tile(Y, 2), np.where(np.arange(2 * P) < P, STAND_Z, SEAT_Z) - 0.5)
    old = np.load(os.path.join(HERE, 'cache', f'ctrl_{key}_s{seed}.npz'), allow_pickle=True)
    names = ['none', 'static', 'lp_anon', 'lp_ideal']; S = [old['S'][CNAMES.index(n)] for n in names]; info = {}
    for v in VARIANTS:
        t0 = time.time(); tracked, full, rN, seen = sense(scn, day, v['cap']); Ft = read(v['mxy'], v['mz'])
        s_all = np.ones((T, L), np.float32); D = 0.0; cache = {}; last = None; s_lp = np.ones(L); hid = 0
        for t in range(T):
            rk = (full[t].tobytes(), rN[t].tobytes())
            if rk not in cache:
                m = (~visg | (full[t] & (slg >= rN[t] - 1e-6))).all(1); cache[rk] = pareto(A[m])
            ro = cache[rk]; idx = np.flatnonzero(tracked[t]); hid += len(ro) > 0
            if len(idx) == 0 and len(ro) == 0:
                last = None; continue
            At = np.concatenate([Ft[t][:, idx].T.astype(np.float64), ro]) if len(ro) else Ft[t][:, idx].T.astype(np.float64)
            b = max(B_UJ - D, 0) / max(T - t, 60) if v['ledger'] else B_UJ / DAY_S
            k = (idx.tobytes(), rk)
            if t % 5 == 0 or k != last:
                if (At.sum(1) <= b).all(): s_lp = np.ones(L)
                else:
                    r = linprog(-V, A_ub=At, b_ub=np.full(len(At), b), bounds=[(0, 1)] * L, method='highs')
                    s_lp = np.clip(r.x, 0, 1) if r.status == 0 else np.zeros(L)
                last = k
            rate = At @ s_lp; s = s_lp * min(1.0, np.where(rate > 1e-12, b / np.maximum(rate, 1e-12), np.inf).min())
            s_all[t] = s; D += (At @ s).max()
        S.append(s_all); names.append(v['name'])
        info[v['name']] = (f"tracked {100 * tracked[np.roll(present, 1, 0) & present].mean():.0f}% of person-time, unknown-person points active "
                           f"{100 * hid / T:.0f}% of day, worst-case ledger {D / 1000:.1f} mJ, {time.time() - t0:.0f} s")
        print('  done', v['name'], info[v['name']], flush=True)
    S = np.stack(S); dose = np.einsum('ctl,mtlj->mcj', S.astype(np.float64), E.astype(np.float64)) / 1000.0
    F_occ = (S @ V)[:, anyone].mean(1); cut = None
    if air:
        from transport import transport
        from run import KS, DEP_DECAY_H
        inh, _ = transport(scn, vols, S, day, KS, scn['vent_ach'] + DEP_DECAY_H, seed=seed)
        I = inh[1][:, ~day['infector']].sum(1); cut = 100 * (1 - I / I[0])
    os.makedirs(os.path.join(HERE, 'results_radar3d'), exist_ok=True)
    np.savez_compressed(os.path.join(HERE, 'results_radar3d', f'{key}_s{seed}.npz'), names=np.array(names), dose=dose, F_occ=F_occ,
                        V=V, cut=np.array(cut if cut is not None else []))
    print(f"\n{key} seed {seed}: full-output room mean {V.sum():.2f} uW/cm2, {J} people")
    print(f"{'controller':16s} {'F_occ':>6s} {'%full':>5s} {'dose cut':>8s} | worst person % of ICNIRP: facing (who) / top of head | over limit | mean lamp levels while occupied")
    for ci, n in enumerate(names):
        w = int(dose[0, ci].argmax())
        print(f"{n:16s} {F_occ[ci]:6.3f} {100 * F_occ[ci] / V.sum():5.0f} {(f'{cut[ci]:7.0f}%' if cut is not None else '       -')} | "
              f"{100 * dose[0, ci].max() / ICNIRP_MJ:5.0f} ({day['label'][w]} {w}) / {100 * dose[1, ci].max() / ICNIRP_MJ:3.0f} | "
              f"{int((dose[0, ci] > ICNIRP_MJ * 1.001).sum()):2d} | {np.round(S[ci][anyone].mean(0), 2)}  {info.get(n, '')}")


if __name__ == '__main__':
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    main(a[0], int(a[1]) if len(a) > 1 else 1, '--air' in sys.argv)
