"""His word 2026-12-19 21:47: "sure", to "run the occupants at 5, 10 and 20 degrees up with reflection on".
The second set's people (people2.py, the same 250 days, seeds 2000 to 2249) under Aerolamps on the walls aimed level and 5, 10, 15 and 20
degrees above level (90, 95, 100, 105, 110 degrees from straight down), in all 84 floor plans at every ceiling that has wall fixtures:
324 rooms x 5 aims = 1,620 configurations. Every figure is given twice: without reflection (as tilt_people.py; level and 15 up must give
results/v2_tilt again, day by day) and with every surface of the room reflecting REFL of what falls on it.

Reflection: guv-calcs 0.7.1's own default is 0 on every surface, and Illuminate's page starts with reflection off. 0.078 is the figure
the two review agents used (guv-calcs' usual one for 222 nm on painted walls). How guv-calcs adds reflected light, which is followed here
for the person exactly as for the check (reflectance.py, calc_manager.apply_plane_filters):
  skin plane   light from each patch of wall, ceiling and floor onto a level surface facing up (patches below the surface count nothing)
  eye plane    each patch within 40 degrees of level, as if the eye were turned to it, ALL patches at once (no 120 degree window for
               reflected light). That is an upper bound for a real eye, and it is the same bound in the check and in the person's dose.
The reflected part is read from guv-calcs' own planes (50 x 50 points) at the three head heights people2.py uses (1.0 lying, 1.3 seated,
1.8 standing) and added second by second to the direct reading (tilt_people.doses3, line for line).

  share     the most exposed person's whole day over eight hours at the brightest point of the 1.8 m plane, NO reflection in either
  share_r   the same with reflection in both (the room reflects and the check is run with reflection on)
  share_x   reflection in the dose only (the room reflects, the check was run with reflection off, as Illuminate starts)
  _w8       the person's worst eight hours in a row instead of the whole day
60 and 75 degrees: planes only (the check with reflection), no people; their people are in results/v2_tilt.

py up_people.py N_DAYS [plan ...]   -> results/v2_up/<plan>_<kind>.json (a plan already there is skipped), logs/up_people.log
py up_people.py check               -> this run against results/v2_tilt (level and 15 up, no reflection)
py up_people.py selftest [cpu]      -> the direct part against tilt_people.doses3, and a 'person' at every point of guv-calcs' planes with reflection on
"""
import be_gentle
be_gentle.apply(quiet=__name__ != '__main__', threads=None if __name__ == '__main__' else 1)
import os, sys, json, time, math, glob
import numpy as np
from multiprocessing import Pool
import run2
from run2 import ROOMS, DX, BIN, TAN40, worst8, stats, day_worker
import tilt_people as tp

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'results', os.environ.get('UP_OUT', 'v2_up'))    # UP_OUT=v2_up_test for a trial that the full run will not take for done
TILTS = (90, 95, 100, 105, 110); CHECK_ONLY = (60, 75); REFL = 0.078; HEIGHTS = (1.0, 1.3, 1.8); WORKERS = 6; DAYS_AHEAD = 12; HALF_VIEW = tp.HALF_VIEW


def out_file(plan): return os.path.join(OUT, f'{plan}_{run2.KIND[plan]}.json')


def refl_worker(a):
    """guv-calcs, every fixture in the one room, every surface reflecting REFL. -> the check with reflection at 1.8 and 1.3 m, the reflected part
    of the fluence rate (25 x 25 x 25 points), and with maps the reflected part of the skin and eye planes at HEIGHTS [2, 3, 50, 50] uW/cm2."""
    import warnings
    warnings.filterwarnings('ignore')
    from guv_calcs import Room, Lamp
    from guv_calcs.safety import PhotStandard
    key, tilt, maps = a; s = ROOMS[key]; lamps = tp.lamps_at(s, tilt)
    room = Room(x=s['LX'], y=s['LY'], z=s['LZ'], units='meters', enable_reflectance=True); room.set_reflectance(REFL)
    assert all(abs(v.R - REFL) < 1e-9 for v in room.surfaces.values()), {k: v.R for k, v in room.surfaces.items()}
    for i, l in enumerate(lamps):
        L = Lamp.from_keyword(s['lamp_key'], lamp_id=f'L{i}', x=l['x'], y=l['y'], z=l['z'], aimx=l['aimx'], aimy=l['aimy'], aimz=l['aimz'], scaling_factor=s.get('lamp_scale', 1.0)); room.add_lamp(L)
    room.add_standard_zones(); lim = [float(x) for x in L.get_tlvs(PhotStandard.ICNIRP)]; pk = {}; R = {}; T = {}; box = None
    for h in (1.8, 1.3, 1.0) if maps else (1.8, 1.3):
        if h != 1.8:
            for nm in ('SkinLimits', 'EyeLimits'): room.calc_zones[nm].set_height(h)
        room.calculate()
        for j, nm in enumerate(('SkinLimits', 'EyeLimits')):
            Z = room.calc_zones[nm]; b = np.asarray(Z.result.base_values, float); r = np.asarray(Z.result.reflected_values, float); g = np.asarray(Z.get_values(), float)
            assert abs(g.max() / ((b + r).max() * 28.8) - 1) < 1e-4, (key, tilt, h, nm)                 # the plane is base + reflected, uW/cm2, as an 8 h dose in mJ/cm2
            pk[h, j] = (float(b.max()) * 28.8, float(g.max())); R[h, j] = r.astype(np.float32); T[h, j] = g.astype(np.float32)
            c = np.asarray(Z.coords, float).reshape(*r.shape, 3); assert abs(c[..., 2] - h).max() < 1e-6 and np.ptp(c[:, 0, 0]) > 0 and np.ptp(c[0, :, 1]) > 0 and np.ptp(c[0, :, 0]) < 1e-9, (key, h)
            bx = (float(c[0, 0, 0]), float(c[-1, 0, 0]), float(c[0, 0, 1]), float(c[0, -1, 1])); assert box in (None, bx); box = bx
            assert abs(np.diff(c[:, 0, 0]) - (bx[1] - bx[0]) / (r.shape[0] - 1)).max() < 1e-6 and abs(np.diff(c[0, :, 1]) - (bx[3] - bx[2]) / (r.shape[1] - 1)).max() < 1e-6      # evenly spaced, x first
    Z = room.calc_zones['WholeRoomFluence']; v = np.asarray(Z.result.reflected_values, float); vb = np.asarray(Z.result.base_values, float); c = np.asarray(Z.coords, float).reshape(*v.shape, 3)
    x, y, z = c[:, 0, 0, 0], c[0, :, 0, 1], c[0, 0, :, 2]
    mx = (x > 0.6) & (x < s['LX'] - 0.6); my = (y > 0.6) & (y < s['LY'] - 0.6); mz = (z > 0.075) & (z < 1.8)
    out = dict(key=key, tilt=tilt, refl=REFL, icnirp=lim, skin18b=pk[1.8, 0][0], eye18b=pk[1.8, 1][0], skin13b=pk[1.3, 0][0], eye13b=pk[1.3, 1][0],
               skin18r=pk[1.8, 0][1], eye18r=pk[1.8, 1][1], skin13r=pk[1.3, 0][1], eye13r=pk[1.3, 1][1],
               check18b=max(pk[1.8, 0][0] / lim[0], pk[1.8, 1][0] / lim[1]), check18r=max(pk[1.8, 0][1] / lim[0], pk[1.8, 1][1] / lim[1]),
               check13b=max(pk[1.3, 0][0] / lim[0], pk[1.3, 1][0] / lim[1]), check13r=max(pk[1.3, 0][1] / lim[0], pk[1.3, 1][1] / lim[1]),
               room_mean_r=float(v.mean()), bz_mean_r=float(v[mx][:, my][:, :, mz].mean()), up_mean_r=float(v[:, :, z > 1.8].mean()),
               room_mean_b25=float(vb.mean()), bz_mean_b25=float(vb[mx][:, my][:, :, mz].mean()), box=box)
    if maps:
        out['maps'] = np.stack([np.stack([R[h, j] for h in HEIGHTS]) for j in (0, 1)]); out['tot'] = np.stack([np.stack([T[h, j] for h in HEIGHTS]) for j in (0, 1)])
    return out


def doses4(V, lp, RM, box, xy, z, pr, chunk=7200):
    """V: torch [1, K*L, nx, ny, nz], lp: [L, 3] fixture positions, RM: [1, K*2, npx, npy, 3] the reflected part of the skin and eye planes at
    HEIGHTS, box: the planes' first and last x and y. -> totals [K, 5, J] (skin_h, eye_all, eye_fov with no reflection; skin_h and eye_fov with
    the reflected part added) and in 15-minute steps [K, 4, nb, J] (skin_h, eye_fov, skin_h + reflected, eye_fov + reflected); uJ/cm2 at full
    output (numpy). The first three are tilt_people.doses3's, line for line."""
    import torch
    import torch.nn.functional as Fn
    dev = V.device; L = lp.shape[0]; K = V.shape[1] // L; nx, ny, nz = V.shape[2:]; T, J = pr.shape; nb = math.ceil(T / BIN); x0, x1, y0, y1 = box
    chunk = int(np.clip(1.0e8 // max(1, K * L * J) // BIN * BIN, BIN, chunk))
    tot = torch.zeros(K, 5, J, device=dev, dtype=torch.float64); bins = torch.zeros(K, 4, nb, J, device=dev, dtype=torch.float64)

    def samp(xy_, z_):
        g = torch.stack([2 * (z_ / DX - 0.5) / (nz - 1) - 1, 2 * (xy_[..., 1] / DX - 0.5) / (ny - 1) - 1, 2 * (xy_[..., 0] / DX - 0.5) / (nx - 1) - 1], -1)[None, :, :, None, :]
        return Fn.grid_sample(V, g, mode='bilinear', padding_mode='border', align_corners=True)[0, :, :, :, 0].reshape(K, L, *z_.shape)

    def sampr(xy_, z_):
        zi = (z_ > 1.15).float() + (z_ > 1.55).float() - 1                                # 1.0, 1.3, 1.8 m -> the first, middle and last plane
        g = torch.stack([zi, 2 * (xy_[..., 1] - y0) / (y1 - y0) - 1, 2 * (xy_[..., 0] - x0) / (x1 - x0) - 1], -1)[None, :, :, None, :]
        return Fn.grid_sample(RM, g, mode='bilinear', padding_mode='border', align_corners=True)[0, :, :, :, 0].reshape(K, 2, *z_.shape)

    for a in range(0, T, chunk):
        s = slice(a, min(T, a + chunk)); n = s.stop - s.start
        xy_ = torch.from_numpy(xy[s]).to(dev); z_ = torch.from_numpy(z[s]).to(dev); p_ = torch.from_numpy(pr[s]).to(dev).float()
        dx = lp[:, None, None, 0] - xy_[None, ..., 0]; dy = lp[:, None, None, 1] - xy_[None, ..., 1]; dh = torch.hypot(dx, dy)
        dz = lp[:, None, None, 2] - z_[None]; d = torch.sqrt(dh ** 2 + dz ** 2); F = samp(xy_, z_)
        in_v = ((dz / dh.clamp_min(1e-6)) <= TAN40).float()
        sk = (F * (dz.clamp_min(0) / d)[None]).sum(1).mul(p_[None]).double()
        F *= ((dh / d) * in_v)[None]; ey = F.sum(1).mul(p_[None]).double()                 # F is now each fixture's reading on a vertical surface turned to it [K, L, n, J]
        if L == 1: ef = ey
        else:
            az = torch.atan2(dy, dx); best = torch.zeros(K, n, J, device=dev)              # where each fixture is, seen from above, from the head
            for m in range(L):
                dd = (az - az[m][None]).abs(); dd = torch.minimum(dd, 2 * math.pi - dd)
                best = torch.maximum(best, (F * (dd <= HALF_VIEW)[None]).sum(1))
            ef = best.mul(p_[None]).double(); del best, az, dd
        Rr = sampr(xy_, z_); skr = sk + Rr[:, 0].mul(p_[None]).double(); efr = ef + Rr[:, 1].mul(p_[None]).double()
        tot[:, 0] += sk.sum(1); tot[:, 1] += ey.sum(1); tot[:, 2] += ef.sum(1); tot[:, 3] += skr.sum(1); tot[:, 4] += efr.sum(1)
        for i, v in enumerate((sk, ef, skr, efr)):
            pad = (-n) % BIN
            if pad: v = torch.cat([v, torch.zeros(K, pad, J, device=dev, dtype=v.dtype)], 1)
            bins[:, i, a // BIN:a // BIN + v.shape[1] // BIN] += v.reshape(K, -1, BIN, J).sum(2)
        del F, sk, ey, ef, Rr, skr, efr
    return tot.cpu().numpy(), bins.cpu().numpy()


def maps_tensor(rs, dev):
    """[K] refl_worker results -> [1, K*2, npx, npy, 3]"""
    import torch
    m = np.stack([r['maps'] for r in rs])                                                  # [K, 2, 3, npx, npy]
    return torch.from_numpy(np.ascontiguousarray(m.transpose(0, 1, 3, 4, 2)).reshape(1, -1, *m.shape[3:], m.shape[2])).to(dev)


COLS = ('share', 'share_w8', 'share_r', 'share_r_w8', 'share_x', 'share_x_w8', 'skin_h', 'eye_fov', 'skin_r', 'eye_r', 'eye_sets_r')


def run_plan(plan, seeds, pool, say):
    import torch
    keys = tp.wall_keys(plan); t0 = time.time(); F = {}; M = {}; RF = {}; K = len(TILTS); r4 = lambda v: [round(float(x), 4) for x in v]
    for key, tilt, vols, meta in pool.imap_unordered(tp.field_worker, [(k, t) for k in keys for t in TILTS]): F[key, tilt] = vols; M[key, tilt] = meta
    for r in pool.imap_unordered(refl_worker, [(k, t, t in TILTS) for k in keys for t in TILTS + CHECK_ONLY]): RF[r['key'], r['tilt']] = r
    G = []
    for key in keys:
        s0 = ROOMS[key]; V = torch.from_numpy(np.stack([F[key, t] for t in TILTS]).reshape(1, -1, *F[key, TILTS[0]].shape[1:])).cuda()
        lp = torch.tensor([[l['x'], l['y'], l['z']] for l in s0['lamps']], device='cuda', dtype=torch.float32)
        assert len({RF[key, t]['box'] for t in TILTS}) == 1, key
        G.append(dict(key=key, V=V, lp=lp, RM=maps_tensor([RF[key, t] for t in TILTS], 'cuda'), box=RF[key, TILTS[0]]['box'], lim=np.array([M[key, t]['icnirp'] for t in TILTS]),
                      c18=np.array([M[key, t]['check18'] for t in TILTS]), c18r=np.array([RF[key, t]['check18r'] for t in TILTS]),
                      worst=np.zeros((K, len(seeds), len(COLS))), who=[[''] * len(seeds) for _ in TILTS], role=[dict() for _ in TILTS], shares=[[] for _ in TILTS]))
    del F
    for r in RF.values(): r.pop('maps', None); r.pop('tot', None)
    t1 = time.time(); npd = 0; hours = []; scn = ROOMS[keys[0]]; di = -1
    for c in range(0, len(seeds), DAYS_AHEAD):                                             # a few days at a time: the days are made faster than the GPU reads them, and a full hall's day is 100 MB
        for seed, xy, z, pr, label in pool.imap(day_worker, [(keys[0], s) for s in seeds[c:c + DAYS_AHEAD]]):
            di += 1; J = pr.shape[1]
            if J == 0: continue
            assert np.isin(np.round(z[pr].astype(np.float64), 2), HEIGHTS).all(), (plan, seed)               # the reflected part is read at these three heights only
            npd += J; hours += list(pr.sum(0).astype(float) / 3600)
            for g in G:
                tot, bins = doses4(g['V'], g['lp'], g['RM'], g['box'], xy, z, pr); day = tot / 1000; w8 = worst8(bins) / 1000; lim = g['lim']          # mJ/cm2 [K, 5, J], [K, 4, J]
                ls, le = lim[:, :1], lim[:, 1:]; c18, c18r = g['c18'][:, None], g['c18r'][:, None]
                d0, d8 = np.maximum(day[:, 0] / ls, day[:, 2] / le), np.maximum(w8[:, 0] / ls, w8[:, 1] / le)                                             # the day's dose over the limit at full output, no reflection
                rsr, rfr = day[:, 3] / ls, day[:, 4] / le; dr, dr8 = np.maximum(rsr, rfr), np.maximum(w8[:, 2] / ls, w8[:, 3] / le)                       # with reflection
                for k in range(K):
                    i = int(dr[k].argmax())
                    g['worst'][k, di] = (d0[k].max() / c18[k, 0], d8[k].max() / c18[k, 0], dr[k, i] / c18r[k, 0], dr8[k].max() / c18r[k, 0], dr[k, i] / c18[k, 0], dr8[k].max() / c18[k, 0],
                                         day[k, 0].max(), day[k, 2].max(), day[k, 3].max(), day[k, 4].max(), float(rfr[k, i] > rsr[k, i]))
                    g['who'][k][di] = str(label[i]); g['shares'][k].append((dr[k] / c18r[k, 0]).astype(np.float32))
                    for r in set(label.tolist()):
                        sel = label == r; rw = g['role'][k].setdefault(r, [0.0, 0.0, []]); rw[0] = max(rw[0], float(d0[k, sel].max() / c18[k, 0])); rw[1] = max(rw[1], float(dr[k, sel].max() / c18r[k, 0]))
                        rw[2].append((dr[k, sel] / c18r[k, 0]).astype(np.float32))
    res = {}
    for g in G:
        s = ROOMS[g['key']]
        for k, t in enumerate(TILTS):
            m = M[g['key'], t]; rf = RF[g['key'], t]; w = g['worst'][k]
            res[f"{g['key']}|{t}"] = dict(meta=m, refl=rf, key=g['key'], plan=plan, kind=s['kind'], LZ=s['LZ'], lamp=s['lamp_key'], fix_z=s['fix_z'], n_fix=len(s['lamps']), tilt=t, base_tilt=s['tilt'],
                                          m2_per_fixture=round(s['LX'] * s['LY'] / len(s['lamps']), 1), day_h=s['day_h'], days=len(seeds), people=npd,
                                          check18=m['check18'], check13=m['check13'], check18r=rf['check18r'], check13r=rf['check13r'],
                                          worst_by_day=dict(who=g['who'][k], **{c: r4(w[:, j]) for j, c in enumerate(COLS)}),
                                          by_role={r: dict(top=v[0], top_r=v[1], **stats(np.concatenate(v[2]))) for r, v in g['role'][k].items()},
                                          share_stats=stats(np.concatenate(g['shares'][k])) if g['shares'][k] else {}, hours=stats(hours))
        for t in CHECK_ONLY:
            s = ROOMS[g['key']]; res[f"{g['key']}|{t}"] = dict(refl=RF[g['key'], t], key=g['key'], plan=plan, kind=s['kind'], LZ=s['LZ'], n_fix=len(s['lamps']), tilt=t, planes_only=True)
        del g['V'], g['RM']
    torch.cuda.empty_cache()
    json.dump(res, open(out_file(plan), 'w'))
    top = {t: np.array([[max(r['worst_by_day'][c]) for c in ('share', 'share_r')] for r in res.values() if r['tilt'] == t and 'meta' in r]) for t in TILTS}
    up = {t: np.median([r['check18r'] / r['check18'] for r in res.values() if r['tilt'] == t and 'meta' in r]) for t in TILTS}
    say(f"{plan} {scn['kind']:10s} {scn['LX']:4.1f} x {scn['LY']:4.1f} m, {scn['n_fix']} fixtures, {sum('meta' in r for r in res.values()):3d} configurations, {npd} person-days | fields {t1 - t0:4.0f} s, days {time.time() - t1:5.0f} s | "
        "most exposed person, median over ceilings, no reflection / with (reflection raises the check by): " + ', '.join(f"{t} {100 * np.median(a[:, 0]):3.0f}% / {100 * np.median(a[:, 1]):3.0f}% (+{100 * (up[t] - 1):.0f}%)" for t, a in top.items()))


def selftest(dev='cuda', key='v2o00_H27__wall__aerolamp', tilt=105):
    import torch
    s = ROOMS[key]; lamps = tp.lamps_at(s, tilt); _, _, vols, meta = tp.field_worker((key, tilt)); rf = refl_worker((key, tilt, True))
    V = torch.from_numpy(vols.reshape(1, -1, *vols.shape[1:])).to(dev); lp = torch.tensor([[l['x'], l['y'], l['z']] for l in lamps], device=dev, dtype=torch.float32); RM = maps_tensor([rf], dev)
    d = run2.day_worker((key, 2000)); xy, z, pr = d[1], d[2], d[3]
    if dev == 'cpu': xy, z, pr = xy[:3600], z[:3600], pr[:3600]
    old, ob = tp.doses3(V, lp, xy, z, pr); new, bins = doses4(V, lp, RM, rf['box'], xy, z, pr)
    print(f"{key} tilt {tilt} on {dev}: the three direct readings against tilt_people.doses3, largest difference {np.abs(new[:, :3] - old).max():.2e} uJ/cm2 (largest reading {old.max():.0f}); "
          f"15-minute steps add up to the day: {float(np.abs(bins.sum(2) - new[:, [0, 2, 3, 4]]).max()):.2e}")
    print(f"reflected part of the day's dose, person by person: skin +{100 * np.median(new[0, 3] / np.maximum(new[0, 0], 1e-9) - 1):.1f}% (median), eye +{100 * np.median(new[0, 4] / np.maximum(new[0, 2], 1e-9) - 1):.1f}%")
    print(f"check at 1.8 m: no reflection {meta['check18']:.4f} (the reflecting room's direct part {rf['check18b']:.4f}), with {rf['check18r']:.4f}; at 1.3 m {meta['check13']:.4f} ({rf['check13b']:.4f}), with {rf['check13r']:.4f}; "
          f"breathing-zone fluence rate {meta['bz_mean']:.4f} uW/cm2 direct (on guv-calcs' 25-point grid {rf['bz_mean_b25']:.4f}), reflected part {rf['bz_mean_r']:.4f}")
    x = np.linspace(rf['box'][0], rf['box'][1], rf['tot'].shape[2]); y = np.linspace(rf['box'][2], rf['box'][3], rf['tot'].shape[3]); X, Y = np.meshgrid(x, y, indexing='ij')
    for hi, h in enumerate(HEIGHTS):                                                       # a 'person' standing one second at every point of guv-calcs' own planes, reflection on
        c = np.stack([X.ravel(), Y.ravel()], -1).astype(np.float32)[None]; zz = np.full((1, c.shape[1]), h, np.float32)
        t, _ = doses4(V, lp, RM, rf['box'], c, zz, np.ones((1, c.shape[1]), bool))
        for j, col, nm in ((0, 3, 'skin'), (1, 4, 'eye ')):
            g = rf['tot'][j, hi].ravel().astype(float); mine = t[0, col] * 28800 / 1000; ok = g > 0.02 * g.max(); refl = rf['maps'][j, hi].ravel() * 28.8
            print(f"  {h} m {nm} plane with reflection: guv-calcs' peak {g.max():6.2f} mJ/cm2, mine at its points {mine.max():6.2f}; point by point mine / guv-calcs {np.percentile(mine[ok] / g[ok], [1, 50, 99]).round(3)}; "
                  f"reflected part at the peak {refl[g.argmax()]:.2f}, over the plane {refl.mean():.2f} of {g.mean():.2f} (mean)")


def check():
    R = {}; S = {}
    for f in glob.glob(os.path.join(OUT, '*.json')): R.update(json.load(open(f)))
    for f in glob.glob(os.path.join(HERE, 'results', 'v2_tilt', '*.json')): S.update(json.load(open(f)))
    P = [r for r in R.values() if 'meta' in r]; both = [(r, S[f"{r['key']}|{r['tilt']}"]) for r in P if f"{r['key']}|{r['tilt']}" in S]
    print(f"{len(P)} configurations with people in results/v2_up ({len({r['plan'] for r in P})} floor plans), {len(R) - len(P)} with planes only; {len(both)} are also in results/v2_tilt (level and 15 up, no reflection).")
    if both:
        d = max(np.abs(np.array(r['worst_by_day']['share']) - np.array(s['worst_by_day']['share'][:r['days']])).max() for r, s in both)
        d8 = max(np.abs(np.array(r['worst_by_day']['share_w8']) - np.array(s['worst_by_day']['share_w8'][:r['days']])).max() for r, s in both)
        print(f"  no reflection, against the stored run, same days: largest difference in the most exposed person's share, any day: {d:.4f}, worst eight hours {d8:.4f} (stored to 4 places); "
              f"check at 1.8 m {max(abs(r['check18'] / s['check18'] - 1) for r, s in both):.1e}; people {sum(r['people'] == s['people'] * r['days'] // s['days'] for r, s in both)} of {len(both)} equal")
    print(f"  the reflecting room's direct part against the room with reflection off: check at 1.8 m {max(abs(r['refl']['check18b'] / r['check18'] - 1) for r in P):.1e}, at 1.3 m {max(abs(r['refl']['check13b'] / r['check13'] - 1) for r in P):.1e}")
    print(f"  reflection never lowers a dose (share_x >= share on every day): {all((np.array(r['worst_by_day']['share_x']) >= np.array(r['worst_by_day']['share']) - 1e-4).all() for r in P)}")


def main():
    import torch
    n = int(sys.argv[1]); plans = sys.argv[2:] or sorted({ROOMS[k]['plan'] for k in tp.wall_keys()}); seeds = list(range(2000, 2000 + n)); os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(HERE, 'logs', 'up_people.log'), 'a')

    def say(s):
        print(s, flush=True); log.write(s + '\n'); log.flush()
    say(f"\n=== {time.strftime('%Y-%m-%d %H:%M')} up_people.py {n} days, {len(plans)} floor plans, tilts {TILTS}, reflection {REFL}, planes only at {CHECK_ONLY}, GPU {torch.cuda.get_device_name(0)}")
    with Pool(WORKERS, maxtasksperchild=60) as pool:
        for plan in plans:
            if os.path.exists(out_file(plan)): continue
            try: run_plan(plan, seeds, pool, say)
            except Exception as e:
                import traceback
                say(f'{plan} FAILED: {e!r}\n{traceback.format_exc()}'); torch.cuda.empty_cache()
    say(f"=== {time.strftime('%Y-%m-%d %H:%M')} UP_PEOPLE_DONE")


if __name__ == '__main__':
    if sys.argv[1:] == ['check']: check()
    elif sys.argv[1:2] == ['selftest']: selftest(*sys.argv[2:3])
    else: main()
