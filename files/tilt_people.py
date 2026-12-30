"""His word 2026-12-19 14:01: "yes run the occupants at level and 15 up".
The second set's people (people2.py, the same 250 days, seeds 2000 to 2249) under Aerolamps on the walls re-aimed to 60,
75, 90 (level) and 105 degrees from straight down (105 = 15 degrees above level), in all 84 floor plans at every ceiling
that has wall fixtures: 324 rooms x 4 tilts = 1,296 configurations. Positions and heights as rooms2.py. No reflectance.
60 and 75 are in so that every tilt is seen in the same rooms with the same people, and so that this run can be checked
against the stored one: a floor plan whose own tilt is 60 or 75 must give the stored result again, day by day.

What differs from run2.py, and why
  the check  run2.py added up the planes of one-fixture rooms. For the skin plane that IS guv-calcs' figure. For the eye
             plane it is not: with several fixtures guv-calcs (calc_manager.calculate_horizontal_fov; eye_worst_case =
             80 degrees up and down, 120 degrees across) counts at each point only the fixtures within 60 degrees of one
             another as seen from that point, and takes the worst such group. At tilt 60 and less the skin plane sets
             the check in all but a few rooms, so little changed there; from 75 up the eye plane sets it. Here the
             check is guv-calcs' own, all fixtures in one room: 'check18', and 'check13' for the same planes at 1.3 m.
             The added-up figure is kept as 'check_sum'.
  the eye    run2.doses2 turned a vertical surface at the head toward every fixture at once ('eye_all'). Kept, and
             beside it 'eye_fov': every second the worst group of fixtures within 60 degrees of one another, which is
             guv-calcs' rule applied to the person.
  share      the larger of skin_h and eye_fov, each over its ICNIRP limit, over check18 (whole day, as before).
             share_all: the same with eye_all, an upper bound. share_old: eye_all over check_sum, run2.py's reading.
             _w8: the person's worst eight hours in a row instead of the whole day.

py tilt_people.py N_DAYS [plan ...]   -> results/v2_tilt/<plan>_<kind>.json (a plan already there is skipped), logs/tilt_people.log
py tilt_people.py check               -> this run against results/v2, results/plane_guv2.json and results/tilt_up.json
py tilt_people.py selftest            -> doses3 against run2.doses2, and eye_fov against guv-calcs' eye plane, in one room
"""
import be_gentle
be_gentle.apply(quiet=__name__ != '__main__', threads=None if __name__ == '__main__' else 1)
import os, sys, json, time, math, glob
import numpy as np
from multiprocessing import Pool
import rooms2
import run2
from run2 import ROOMS, DX, BIN, TAN40, MIN_PRESENT_S, worst8, stats, day_worker

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'results', 'v2_tilt')
TILTS = (60, 75, 90, 105); WORKERS = 6; DAYS_AHEAD = 12; HALF_VIEW = math.radians(60) + 1e-6


def out_file(plan): return os.path.join(OUT, f'{plan}_{run2.KIND[plan]}.json')


def wall_keys(plan=None): return [k for k, s in ROOMS.items() if s['layout'] == 'wall' and s['lamp_key'] == 'aerolamp' and (plan is None or s['plan'] == plan)]


def lamps_at(s, tilt):
    lamps = rooms2.wall_lamps(s['wall_spots'], s['n_fix'], s['fix_z'], tilt)
    if tilt == s['tilt']: assert lamps == s['lamps'], s['key']
    return lamps


def all_in_one(s, lamps, heights=(1.8, 1.3)):
    """guv-calcs' own skin and eye planes with every fixture in the one room -> {height: (skin peak, eye peak)} mJ/cm2 per 8 h, and the room"""
    from guv_calcs import Room, Lamp
    room = Room(x=s['LX'], y=s['LY'], z=s['LZ'], units='meters', enable_reflectance=False)
    for i, l in enumerate(lamps):
        room.add_lamp(Lamp.from_keyword(s['lamp_key'], lamp_id=f'L{i}', x=l['x'], y=l['y'], z=l['z'], aimx=l['aimx'], aimy=l['aimy'], aimz=l['aimz'], scaling_factor=s.get('lamp_scale', 1.0)))
    room.add_standard_zones(); room.remove_calc_zone('WholeRoomFluence'); out = {}
    for h in heights:
        if h != 1.8:
            for nm in ('SkinLimits', 'EyeLimits'): room.calc_zones[nm].set_height(h)
        room.calculate(); out[h] = tuple(float(np.asarray(room.calc_zones[nm].get_values(), float).max()) for nm in ('SkinLimits', 'EyeLimits'))
    return out, room


def field_worker(a):
    import warnings
    warnings.filterwarnings('ignore')
    from fields import one_lamp_room
    from guv_calcs.safety import PhotStandard
    key, tilt = a; s = ROOMS[key]; lamps = lamps_at(s, tilt); nx, ny, nz = round(s['LX'] / DX), round(s['LY'] / DX), round(s['LZ'] / DX); vols = []; skin = 0.0; eye = 0.0
    for lamp in lamps:
        room, L = one_lamp_room(s, lamp); room.add_standard_zones(); Z = room.calc_zones['WholeRoomFluence']; Z.set_num_points(nx, ny, nz); room.calculate()
        v = np.asarray(Z.get_values(), float); assert v.shape == (nx, ny, nz), (key, v.shape)
        ax = [np.unique(np.round(Z.geometry.coords[:, d], 6)) for d in range(3)]
        for d, (n, Ld) in enumerate(zip((nx, ny, nz), (s['LX'], s['LY'], s['LZ']))):      # the sampler assumes a cell-centred 0.1 m grid
            assert len(ax[d]) == n and abs(ax[d][0] - DX / 2) < 1e-3 and abs(ax[d][-1] - (Ld - DX / 2)) < 1e-3, (key, d, ax[d][:2], ax[d][-1])
        vols.append(v.astype(np.float32)); skin = skin + np.asarray(room.calc_zones['SkinLimits'].get_values(), float); eye = eye + np.asarray(room.calc_zones['EyeLimits'].get_values(), float)
    vols = np.stack(vols); lim = [float(x) for x in L.get_tlvs(PhotStandard.ICNIRP)]; P, _ = all_in_one(s, lamps); tot = vols.sum(0)
    x = (np.arange(nx) + 0.5) * DX; y = (np.arange(ny) + 0.5) * DX; z = (np.arange(nz) + 0.5) * DX
    mx = (x > 0.6) & (x < s['LX'] - 0.6); my = (y > 0.6) & (y < s['LY'] - 0.6); mz = (z > 0.075 + DX / 2) & (z < 1.8)            # ASHRAE 62.1 breathing zone, as plane_stats.py
    meta = dict(key=key, tilt=tilt, power_mw=float(L.get_total_power()), icnirp=lim, acgih=[float(x) for x in L.get_tlvs(PhotStandard.ACGIH)],
                skin18=P[1.8][0], eye18=P[1.8][1], skin13=P[1.3][0], eye13=P[1.3][1], skin_sum=float(skin.max()), eye_sum=float(eye.max()),
                check18=max(P[1.8][0] / lim[0], P[1.8][1] / lim[1]), check13=max(P[1.3][0] / lim[0], P[1.3][1] / lim[1]), check_sum=max(float(skin.max()) / lim[0], float(eye.max()) / lim[1]),
                room_mean=float(tot.mean()), bz_mean=float(tot[mx][:, my][:, :, mz].mean()), up_mean=float(tot[:, :, z > 1.8].mean()))
    return key, tilt, vols, meta


def doses3(V, lp, xy, z, pr, chunk=7200):
    """V: torch [1, K*L, nx, ny, nz] on cuda, lp: [L, 3] fixture positions. -> totals [K, 3, J] (skin_h, eye_all, eye_fov) and the
    same in 15-minute steps [K, 3, nb, J]; uJ/cm2 at full output (numpy). skin_h and eye_all are run2.doses2's, line for line."""
    import torch
    import torch.nn.functional as Fn
    dev = V.device; L = lp.shape[0]; K = V.shape[1] // L; nx, ny, nz = V.shape[2:]; T, J = pr.shape; nb = math.ceil(T / BIN)
    chunk = int(np.clip(1.0e8 // max(1, K * L * J) // BIN * BIN, BIN, chunk))
    tot = torch.zeros(K, 3, J, device=dev, dtype=torch.float64); bins = torch.zeros(K, 3, nb, J, device=dev, dtype=torch.float64)

    def samp(xy_, z_):
        g = torch.stack([2 * (z_ / DX - 0.5) / (nz - 1) - 1, 2 * (xy_[..., 1] / DX - 0.5) / (ny - 1) - 1, 2 * (xy_[..., 0] / DX - 0.5) / (nx - 1) - 1], -1)[None, :, :, None, :]
        return Fn.grid_sample(V, g, mode='bilinear', padding_mode='border', align_corners=True)[0, :, :, :, 0].reshape(K, L, *z_.shape)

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
        tot[:, 0] += sk.sum(1); tot[:, 1] += ey.sum(1); tot[:, 2] += ef.sum(1)
        for i, v in enumerate((sk, ey, ef)):
            pad = (-n) % BIN
            if pad: v = torch.cat([v, torch.zeros(K, pad, J, device=dev, dtype=v.dtype)], 1)
            bins[:, i, a // BIN:a // BIN + v.shape[1] // BIN] += v.reshape(K, -1, BIN, J).sum(2)
        del F, sk, ey, ef
    return tot.cpu().numpy(), bins.cpu().numpy()


COLS = ('share', 'share_w8', 'share_all', 'share_all_w8', 'share_old', 'skin_h', 'eye_all', 'eye_fov', 'eye_sets')


def run_plan(plan, seeds, pool, say):
    import torch
    keys = wall_keys(plan); t0 = time.time(); F = {}; M = {}; K = len(TILTS); r4 = lambda v: [round(float(x), 4) for x in v]
    for key, tilt, vols, meta in pool.imap_unordered(field_worker, [(k, t) for k in keys for t in TILTS]): F[key, tilt] = vols; M[key, tilt] = meta
    G = []
    for key in keys:
        s0 = ROOMS[key]; V = torch.from_numpy(np.stack([F[key, t] for t in TILTS]).reshape(1, -1, *F[key, TILTS[0]].shape[1:])).cuda()
        lp = torch.tensor([[l['x'], l['y'], l['z']] for l in s0['lamps']], device='cuda', dtype=torch.float32)
        G.append(dict(key=key, V=V, lp=lp, lim=np.array([M[key, t]['icnirp'] for t in TILTS]), c18=np.array([M[key, t]['check18'] for t in TILTS]), csum=np.array([M[key, t]['check_sum'] for t in TILTS]),
                      worst=np.zeros((K, len(seeds), len(COLS))), who=[[''] * len(seeds) for _ in TILTS], role=[dict() for _ in TILTS], shares=[[] for _ in TILTS]))
    del F
    t1 = time.time(); npd = 0; hours = []; scn = ROOMS[keys[0]]; di = -1
    for c in range(0, len(seeds), DAYS_AHEAD):                                             # a few days at a time: the days are made faster than the GPU reads them, and a full hall's day is 100 MB
        for seed, xy, z, pr, label in pool.imap(day_worker, [(keys[0], s) for s in seeds[c:c + DAYS_AHEAD]]):
            di += 1; J = pr.shape[1]
            if J == 0: continue
            npd += J; hours += list(pr.sum(0).astype(float) / 3600)
            for g in G:
                tot, bins = doses3(g['V'], g['lp'], xy, z, pr); day = tot / 1000; w8 = worst8(bins) / 1000; lim = g['lim']          # mJ/cm2 [K, 3, J]
                rs, ra, rf = day[:, 0] / lim[:, :1], day[:, 1] / lim[:, 1:], day[:, 2] / lim[:, 1:]; rs8, ra8, rf8 = w8[:, 0] / lim[:, :1], w8[:, 1] / lim[:, 1:], w8[:, 2] / lim[:, 1:]
                c18, cs = g['c18'][:, None], g['csum'][:, None]
                sh, sh8, sha, sha8, sho = np.maximum(rs, rf) / c18, np.maximum(rs8, rf8) / c18, np.maximum(rs, ra) / c18, np.maximum(rs8, ra8) / c18, np.maximum(rs, ra) / cs
                for k in range(K):
                    i = int(sh[k].argmax())
                    g['worst'][k, di] = (sh[k, i], sh8[k].max(), sha[k].max(), sha8[k].max(), sho[k].max(), day[k, 0].max(), day[k, 1].max(), day[k, 2].max(), float(rf[k, i] > rs[k, i]))
                    g['who'][k][di] = str(label[i]); g['shares'][k].append(sh[k].astype(np.float32))
                    for r in set(label.tolist()):
                        sel = label == r; rw = g['role'][k].setdefault(r, [0.0, 0.0, []]); rw[0] = max(rw[0], float(sh[k, sel].max())); rw[1] = max(rw[1], float(sha[k, sel].max())); rw[2].append(sh[k, sel].astype(np.float32))
    res = {}
    for g in G:
        s = ROOMS[g['key']]
        for k, t in enumerate(TILTS):
            m = M[g['key'], t]; w = g['worst'][k]
            res[f"{g['key']}|{t}"] = dict(meta=m, key=g['key'], plan=plan, kind=s['kind'], LZ=s['LZ'], lamp=s['lamp_key'], fix_z=s['fix_z'], n_fix=len(s['lamps']), tilt=t, base_tilt=s['tilt'],
                                          m2_per_fixture=round(s['LX'] * s['LY'] / len(s['lamps']), 1), day_h=s['day_h'], days=len(seeds), people=npd, check18=m['check18'], check13=m['check13'], check_sum=m['check_sum'],
                                          worst_by_day=dict(who=g['who'][k], **{c: r4(w[:, j]) for j, c in enumerate(COLS)}),
                                          by_role={r: dict(top=v[0], top_all=v[1], **stats(np.concatenate(v[2]))) for r, v in g['role'][k].items()},
                                          share_stats=stats(np.concatenate(g['shares'][k])) if g['shares'][k] else {}, hours=stats(hours))
        del g['V']
    torch.cuda.empty_cache()
    json.dump(res, open(out_file(plan), 'w'))
    top = {t: np.array([max(r['worst_by_day']['share']) for r in res.values() if r['tilt'] == t]) for t in TILTS}
    say(f"{plan} {scn['kind']:10s} {scn['LX']:4.1f} x {scn['LY']:4.1f} m, {scn['n_fix']} fixtures, {len(res):3d} configurations, {npd} person-days | fields {t1 - t0:4.0f} s, days {time.time() - t1:5.0f} s | "
        "most exposed person, whole day, median over ceilings (highest): " + ', '.join(f"tilt {t} {100 * np.median(a):3.0f}% ({100 * a.max():3.0f}%)" for t, a in top.items()))


def selftest(key='v2o00_H27__wall__aerolamp', tilt=90):
    import torch
    s = ROOMS[key]; lamps = lamps_at(s, tilt); _, _, vols, meta = field_worker((key, tilt)); _, room = all_in_one(s, lamps, heights=(1.8,))
    V = torch.from_numpy(vols.reshape(1, -1, *vols.shape[1:])).cuda(); lp = torch.tensor([[l['x'], l['y'], l['z']] for l in lamps], device='cuda', dtype=torch.float32)
    d = run2.day_worker((key, 2000)); xy, z, pr = d[1], d[2], d[3]
    old, _ = run2.doses2(V, lp, xy, z, pr); new, bins = doses3(V, lp, xy, z, pr)
    for i, j, nm in ((2, 0, 'skin_h'), (3, 1, 'eye_all')): print(f'{nm:8s} largest relative difference from run2.doses2: {np.abs(new[0, j] / np.maximum(old[0, i], 1e-9) - 1)[old[0, i] > 1].max():.2e}')
    print(f"eye_fov over eye_all, person by person: {np.percentile(new[0, 2] / np.maximum(new[0, 1], 1e-9), [0, 50, 100]).round(3)}; 15-minute steps add up to the day: {float(np.abs(bins.sum(2) - new).max()):.2e}")
    for nm, j in (('SkinLimits', 0), ('EyeLimits', 2)):                                   # a 'person' standing one second at every point of guv-calcs' own plane
        Zp = room.calc_zones[nm]; c = np.asarray(Zp.coords, np.float32); g = np.asarray(Zp.get_values(), float).reshape(-1)
        t, _ = doses3(V, lp, c[None, :, :2].copy(), c[None, :, 2].copy(), np.ones((1, len(c)), bool)); mine = t[0, j] * 28800 / 1000; ok = g > 0.02 * g.max()
        print(f"{nm}: guv-calcs' plane peak {g.max():.2f}, mine at its points {mine.max():.2f} mJ/cm2 ({len(lamps)} fixtures, tilt {tilt}); point by point mine / guv-calcs: {np.percentile(mine[ok] / g[ok], [1, 50, 99]).round(3)}")
    print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in meta.items()})


def check():
    R = {}; S = {}
    for f in glob.glob(os.path.join(OUT, '*.json')): R.update(json.load(open(f)))
    for f in glob.glob(os.path.join(HERE, 'results', 'v2', '*.json')): S.update(json.load(open(f)))
    U = json.load(open(os.path.join(HERE, 'results', 'tilt_up.json'))); P = json.load(open(os.path.join(HERE, 'results', 'plane_guv2.json')))
    same = [r for r in R.values() if r['tilt'] == r['base_tilt']]; d = []; dc = []; dg = []
    for r in same:
        st = S[r['key']]; n = r['days']; d.append(np.abs(np.array(r['worst_by_day']['share_old']) - np.array(st['worst_by_day']['share'][:n])).max()); dc.append(abs(r['check_sum'] / st['check_icnirp'] - 1))
        g = P[r['key']]; lim = r['meta']['icnirp']; dg.append(max(abs(r['meta']['skin18'] / g['1.8'][0] - 1), abs(r['meta']['eye18'] / g['1.8'][1] - 1), abs(r['meta']['skin13'] / g['1.3'][0] - 1), abs(r['meta']['eye13'] / g['1.3'][1] - 1)))
    print(f"{len(R)} configurations in results/v2_tilt ({len({r['plan'] for r in R.values()})} floor plans); {len(same)} are at the tilt the stored run used.")
    if same: print(f"  against the stored run, same days: largest difference in the most exposed person's share, any day: {max(d):.4f} (shares are stored to 4 places); added-up check: {max(dc):.1e}; "
                   f"people {sum(r['people'] == S[r['key']]['people'] * r['days'] // S[r['key']]['days'] for r in same)} of {len(same)} equal; guv-calcs planes against plane_guv2.json: {max(dg):.1e}")
    both = [(r, U[f"{r['key']}|{r['tilt']}"]) for r in R.values() if f"{r['key']}|{r['tilt']}" in U]
    if both: print(f"  against tilt_up.json ({len(both)} in both): check at 1.8 m {max(abs(r['check18'] / u['check18'] - 1) for r, u in both):.1e}, at 1.3 m {max(abs(r['check13'] / u['check13'] - 1) for r, u in both):.1e}, "
                   f"whole-room mean {max(abs(r['meta']['room_mean'] / u['room_mean'] - 1) for r, u in both):.1e}, breathing zone {max(abs(r['meta']['bz_mean'] / u['bz_mean'] - 1) for r, u in both):.1e}")


def main():
    import torch
    n = int(sys.argv[1]); plans = sys.argv[2:] or sorted({ROOMS[k]['plan'] for k in wall_keys()}); seeds = list(range(2000, 2000 + n)); os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(HERE, 'logs', 'tilt_people.log'), 'a')

    def say(s):
        print(s, flush=True); log.write(s + '\n'); log.flush()
    say(f"\n=== {time.strftime('%Y-%m-%d %H:%M')} tilt_people.py {n} days, {len(plans)} floor plans, tilts {TILTS}, GPU {torch.cuda.get_device_name(0)}")
    with Pool(WORKERS, maxtasksperchild=60) as pool:
        for plan in plans:
            if os.path.exists(out_file(plan)): continue
            try: run_plan(plan, seeds, pool, say)
            except Exception as e:
                import traceback
                say(f'{plan} FAILED: {e!r}\n{traceback.format_exc()}'); torch.cuda.empty_cache()
    say(f"=== {time.strftime('%Y-%m-%d %H:%M')} TILT_PEOPLE_DONE")


if __name__ == '__main__':
    if sys.argv[1:] == ['check']: check()
    elif sys.argv[1:2] == ['selftest']: selftest(*sys.argv[2:3], *(int(v) for v in sys.argv[3:4]))
    else: main()
