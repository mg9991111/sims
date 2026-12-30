"""Shoulder-badge readings with the wearer's own head and neck in the way (review finding 20, 2026-12-13).

py shade_badge.py N_DAYS [--var] [room ...]
badge_multi.py puts the badge on the body axis, 0.30 m below the head point, with nothing shading it. Here the badge
sits on top of one shoulder, 0.18 m to the side of the body axis (both shoulders are computed and averaged), and a
lamp contributes nothing while the straight line from badge to lamp passes through the head (a sphere of radius
0.10 m centred 0.11 m below the head point) or the neck (a sphere of radius 0.07 m centred 0.24 m below it).
The lamps are treated as points at their mounting positions. Other people and furniture do not shade.
The head-plane and eye-plane readings that set the worst person's dose are not changed by this: nothing of the
wearer is above the top of the head, and the eye plane already has the standard's 80 degree vertical field of view.
Same days, rooms, layouts and 11 lamp files as badge_multi.py. Numbers in results/shade_badge_{std,var}.json.
"""
import os, sys, json, time
import numpy as np
from multiprocessing import Pool
from scenarios import SCENARIOS, LAMP_KEYS, LAYOUTS, DAY_S
from badge_multi import load, day_worker, DX, SHOULDER_DROP, MIN_PRESENT_S

HERE = os.path.dirname(os.path.abspath(__file__))
SIDE, BLOCKERS = 0.18, ((0.11, 0.10), (0.24, 0.07))                 # (drop of the centre below the head point, radius)


def doses(V, scn, xy, z, gaze, pr, chunk=7200):
    """-> [K, 3, J] uJ/cm2 over the day at full output: badge on the axis unshaded, on the shoulders unshaded, on the shoulders shaded."""
    import torch
    import torch.nn.functional as Fn
    dev = V.device; L = len(scn['lamps']); K = V.shape[1] // L; nx, ny, nz = V.shape[2:]
    lp = torch.tensor([[l['x'], l['y'], l['z']] for l in scn['lamps']], device=dev)
    T, J = pr.shape; out = torch.zeros(K, 3, J, device=dev, dtype=torch.float64)

    def samp(xy_, z_):
        g = torch.stack([2 * (z_ / DX - 0.5) / (nz - 1) - 1, 2 * (xy_[..., 1] / DX - 0.5) / (ny - 1) - 1,
                         2 * (xy_[..., 0] / DX - 0.5) / (nx - 1) - 1], -1)[None, :, :, None, :]
        return Fn.grid_sample(V, g, mode='bilinear', padding_mode='border', align_corners=True)[0, :, :, :, 0].reshape(K, L, *z_.shape)

    for a in range(0, T, chunk):
        s = slice(a, min(T, a + chunk))
        xy_ = torch.from_numpy(xy[s]).to(dev); z_ = torch.from_numpy(z[s]).to(dev); gz_ = torch.from_numpy(gaze[s]).to(dev); p_ = torch.from_numpy(pr[s]).to(dev).float()
        zb = z_ - SHOULDER_DROP
        def horiz(bxy):                                                       # cosine factor of a horizontal detector at bxy, zb, per lamp
            v = torch.stack([lp[:, None, None, 0] - bxy[None, ..., 0], lp[:, None, None, 1] - bxy[None, ..., 1], lp[:, None, None, 2] - zb[None]], -1)   # [L, t, J, 3]
            d = v.norm(dim=-1); return v, d, v[..., 2].clamp_min(0) / d
        v, d, c = horiz(xy_); out[:, 0] += (samp(xy_, zb) * c[None]).sum(1).mul(p_[None]).sum(1).double()
        perp = torch.stack([-gz_[..., 1], gz_[..., 0]], -1)
        for sgn in (1.0, -1.0):
            bxy = xy_ + sgn * SIDE * perp; v, d, c = horiz(bxy); F = samp(bxy, zb); u = v / d[..., None]
            clear = torch.ones_like(d)
            for drop, rad in BLOCKERS:
                w = torch.stack([xy_[..., 0] - bxy[..., 0], xy_[..., 1] - bxy[..., 1], (z_ - drop) - zb], -1)[None]                               # badge -> blocker centre
                proj = (w * u).sum(-1); miss2 = (w * w).sum(-1) - proj ** 2
                clear = clear * (~((proj > 0) & (proj < d) & (miss2 < rad ** 2))).float()
            out[:, 1] += 0.5 * (F * c[None]).sum(1).mul(p_[None]).sum(1).double()
            out[:, 2] += 0.5 * (F * (c * clear)[None]).sum(1).mul(p_[None]).sum(1).double()
    return out.cpu().numpy()


if __name__ == '__main__':
    import torch
    arg = [x for x in sys.argv[1:] if not x.startswith('--')]; var = '--var' in sys.argv
    n = int(arg[0]); rooms = arg[1:] or ['office', 'classroom', 'waiting']; seeds = list(range(2000, 2000 + n) if var else range(1000, 1000 + n))
    fn = os.path.join(HERE, 'results', f"shade_badge_{'var' if var else 'std'}.json"); res = json.load(open(fn)) if os.path.exists(fn) else {}
    print(f"{n} {'variable-schedule' if var else 'fixed-schedule'} days. Mean badge ratio (% of the horizontal peak at 1.8 m): on the body axis / on the shoulders / on the shoulders with head shading; shaded over unshaded for the mean and for single person-days")
    for room in rooms:
        for layout in LAYOUTS:
            keys = [f'{room}__{layout}__{lk}' for lk in LAMP_KEYS]; scn = SCENARIOS[keys[0]]; vols, meta = load(keys); K = len(keys)
            V = torch.from_numpy(vols.reshape(1, -1, *vols.shape[2:])).cuda(); rate = [[] for _ in range(K)]; t0 = time.time()
            with Pool(4) as pool:
                for seed, xy, z, gaze, pr, label in pool.imap(day_worker, [(keys[0], s, var) for s in seeds]):
                    D = doses(V, scn, xy, z, gaze, pr); secs = pr.sum(0).astype(float); ok = secs >= MIN_PRESENT_S
                    for k in range(K): rate[k].append(D[k][:, ok] / secs[ok] * DAY_S / meta[k]['peak_h'])
            for k, lk in enumerate(LAMP_KEYS):
                r = np.concatenate(rate[k], 1); q = r[2] / np.maximum(r[1], 1e-12)
                res[keys[k]] = dict(axis=float(r[0].mean()), shoulder=float(r[1].mean()), shaded=float(r[2].mean()), person_days=int(r.shape[1]),
                                    ratio_p05=float(np.percentile(q, 5)), ratio_median=float(np.median(q)), ratio_p95=float(np.percentile(q, 95)), max_shaded=float(r[2].max()), max_unshaded=float(r[1].max()))
            json.dump(res, open(fn, 'w'), indent=1)
            a = np.array([[res[k]['axis'], res[k]['shoulder'], res[k]['shaded']] for k in keys]) * 100; q = a[:, 2] / a[:, 1]
            print(f"  {room:9s} {layout:4s}: {a[:, 0].min():.1f}-{a[:, 0].max():.1f} / {a[:, 1].min():.1f}-{a[:, 1].max():.1f} / {a[:, 2].min():.1f}-{a[:, 2].max():.1f}; shaded/unshaded mean {q.min():.2f}-{q.max():.2f} over the 11 lamps, "
                  f"person-days 5th-95th {min(res[k]['ratio_p05'] for k in keys):.2f}-{max(res[k]['ratio_p95'] for k in keys):.2f} ({time.time() - t0:.0f} s)", flush=True)
