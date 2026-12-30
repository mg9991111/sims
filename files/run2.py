"""Occupant doses in the second generation of rooms (rooms2.py, people2.py). 2026-12-18.

py run2.py N_DAYS [plan ...]      plans like v2o03; default all 84. A plan already in results/v2/ is skipped, so an
                                  interrupted run can simply be started again.
py run2.py --selftest             the dose code here against badge_multi.doses on one first-generation day

One floor plan at a time:
  1. the fields of every ceiling x mounting x lamp file of the plan are calculated (guv-calcs, in the worker
     processes) and held in memory. Nothing is written to cache/: the disk has little room left, and a field can be
     calculated again from rooms2.py.
  2. each simulated day is generated ONCE (the people do not depend on the ceiling, the mounting or the lamp file) and
     its doses are evaluated under every one of those fields on the GPU.
Per person-day, head point as before (1.8 m standing, 1.3 m seated, 1.0 m lying):
  skin_h     horizontal surface facing up at the head (what the standards' skin plane measures)
  eye_worst  vertical surface at the head turned toward each fixture, fixtures more than 40 degrees above level left out
  badge      horizontal surface 0.30 m below the head (a shoulder badge)
  facing     fluence rate at the head
The day is longer than eight hours for most people, and the limit is per eight hours. Two readings are kept:
  share      the WHOLE day's dose over the dose from eight hours at the brightest point of the 1.8 m plane
  share_w8   the same for the person's worst eight hours in a row (15-minute steps)
Both use the larger of the skin and the eye ratio, each against its own ICNIRP limit for that lamp's spectrum.
People in the room less than 10 minutes in the day are left out, as before.
Results: results/v2/<plan>.json, one record per configuration. Progress: logs/run2.log.
"""
import be_gentle
be_gentle.apply(quiet=__name__ != '__main__', threads=None if __name__ == '__main__' else 1)
import os, sys, json, time, math
import numpy as np
from multiprocessing import Pool
import rooms2

ROOMS = rooms2.register()                    # runs in every worker too: Windows starts workers by importing this file
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'results', 'v2')
KIND = {s['plan']: s['kind'] for s in ROOMS.values()}


def out_file(plan):
    """results/v2/<plan>_<kind>.json. The kind is in the name because Windows file names ignore capitals: v2W00 (ward) and
    v2w00 (waiting room) were the same file, so the first full run (12-18 11:24) skipped waiting rooms 00 to 05 as 'done'."""
    return os.path.join(OUT, f'{plan}_{KIND[plan]}.json')
DX = 0.1; MIN_PRESENT_S = 600; BIN = 900; W8 = 32; SHOULDER_DROP = 0.30; TAN40 = math.tan(math.radians(40)); EIGHT = 28800.0
WORKERS = 4


def field_worker(key):
    import warnings
    warnings.filterwarnings('ignore')
    from fields import one_lamp_room
    from guv_calcs.safety import PhotStandard
    s = ROOMS[key]; nx, ny, nz = round(s['LX'] / DX), round(s['LY'] / DX), round(s['LZ'] / DX); vols = []; skin = 0.0; eye = 0.0
    for lamp in s['lamps']:
        room, L = one_lamp_room(s, lamp); room.add_standard_zones(); Z = room.calc_zones['WholeRoomFluence']; Z.set_num_points(nx, ny, nz); room.calculate()
        v = np.asarray(Z.get_values(), float); assert v.shape == (nx, ny, nz), (key, v.shape)
        ax = [np.unique(np.round(Z.geometry.coords[:, d], 6)) for d in range(3)]
        for d, (n, Ld) in enumerate(zip((nx, ny, nz), (s['LX'], s['LY'], s['LZ']))):      # the sampler assumes a cell-centred 0.1 m grid
            assert len(ax[d]) == n and abs(ax[d][0] - DX / 2) < 1e-3 and abs(ax[d][-1] - (Ld - DX / 2)) < 1e-3, (key, d, ax[d][:2], ax[d][-1])
        vols.append(v.astype(np.float32)); skin = skin + np.asarray(room.calc_zones['SkinLimits'].get_values(), float); eye = eye + np.asarray(room.calc_zones['EyeLimits'].get_values(), float)
    vols = np.stack(vols)
    meta = dict(key=key, power_mw=float(L.get_total_power()), peak_h=float(skin.max()) * 1000, peak_eye=float(eye.max()) * 1000, floor_over_peak=float(skin.mean() / skin.max()),
                icnirp=[float(x) for x in L.get_tlvs(PhotStandard.ICNIRP)], acgih=[float(x) for x in L.get_tlvs(PhotStandard.ACGIH)], room_mean_fluence=float(vols.sum(0).mean()))
    return key, vols, meta


def day_worker(a):
    key, seed = a
    from people2 import make_day2
    d = make_day2(ROOMS[key], seed, light=True, min_present=MIN_PRESENT_S)
    return seed, d['xy'], d['z'], d['present'], np.asarray(d['label']).astype(str)


def doses2(V, lp, xy, z, pr, chunk=7200):
    """V: torch [1, K*L, nx, ny, nz] on cuda, lp: [L, 3] fixture positions. -> totals [K, 4, J] (badge, facing, skin_h, eye_worst)
    and the same two limit readings in 15-minute steps [K, 2, nb, J]; uJ/cm2 at full output (numpy)."""
    import torch
    import torch.nn.functional as Fn
    dev = V.device; L = lp.shape[0]; K = V.shape[1] // L; nx, ny, nz = V.shape[2:]; T, J = pr.shape; nb = math.ceil(T / BIN)
    chunk = int(np.clip(1.5e8 // max(1, K * L * J) // BIN * BIN, BIN, chunk))          # a full hall has hundreds of people: shorter stretches keep the GPU memory in hand
    tot = torch.zeros(K, 4, J, device=dev, dtype=torch.float64); bins = torch.zeros(K, 2, nb, J, device=dev, dtype=torch.float64)

    def samp(xy_, z_):
        g = torch.stack([2 * (z_ / DX - 0.5) / (nz - 1) - 1, 2 * (xy_[..., 1] / DX - 0.5) / (ny - 1) - 1, 2 * (xy_[..., 0] / DX - 0.5) / (nx - 1) - 1], -1)[None, :, :, None, :]
        return Fn.grid_sample(V, g, mode='bilinear', padding_mode='border', align_corners=True)[0, :, :, :, 0].reshape(K, L, *z_.shape)

    for a in range(0, T, chunk):
        s = slice(a, min(T, a + chunk)); n = s.stop - s.start
        xy_ = torch.from_numpy(xy[s]).to(dev); z_ = torch.from_numpy(z[s]).to(dev); p_ = torch.from_numpy(pr[s]).to(dev).float()
        dx = lp[:, None, None, 0] - xy_[None, ..., 0]; dy = lp[:, None, None, 1] - xy_[None, ..., 1]; dh = torch.hypot(dx, dy)
        zb = z_ - SHOULDER_DROP; dz = lp[:, None, None, 2] - zb[None]; d = torch.sqrt(dh ** 2 + dz ** 2)
        tot[:, 0] += (samp(xy_, zb) * (dz.clamp_min(0) / d)[None]).sum(1).mul(p_[None]).sum(1).double()
        dz = lp[:, None, None, 2] - z_[None]; d = torch.sqrt(dh ** 2 + dz ** 2); F = samp(xy_, z_)
        in_v = ((dz / dh.clamp_min(1e-6)) <= TAN40).float()
        tot[:, 1] += F.sum(1).mul(p_[None]).sum(1).double()
        sk = (F * (dz.clamp_min(0) / d)[None]).sum(1).mul(p_[None]).double(); ey = (F * ((dh / d) * in_v)[None]).sum(1).mul(p_[None]).double()      # [K, n, J]
        tot[:, 2] += sk.sum(1); tot[:, 3] += ey.sum(1)
        for i, v in enumerate((sk, ey)):
            pad = (-n) % BIN
            if pad: v = torch.cat([v, torch.zeros(K, pad, J, device=dev, dtype=v.dtype)], 1)
            bins[:, i, a // BIN:a // BIN + v.shape[1] // BIN] += v.reshape(K, -1, BIN, J).sum(2)
        del F, sk, ey
    return tot.cpu().numpy(), bins.cpu().numpy()


def worst8(bins):
    """[K, 2, nb, J] -> the largest sum over 32 steps in a row (eight hours) [K, 2, J]"""
    nb = bins.shape[2]
    if nb <= W8: return bins.sum(2)
    cs = np.concatenate([np.zeros_like(bins[:, :, :1]), np.cumsum(bins, 2)], 2)
    return (cs[:, :, W8:] - cs[:, :, :-W8]).max(2)


def stats(v):
    v = np.asarray(v, float)
    if len(v) == 0: return dict(n=0)
    return dict(n=int(len(v)), mean=float(v.mean()), median=float(np.median(v)), p05=float(np.percentile(v, 5)), p95=float(np.percentile(v, 95)), max=float(v.max()))


def run_plan(plan, seeds, pool, say):
    import torch
    keys = [k for k, s in ROOMS.items() if s['plan'] == plan]; groups = {}
    for k in keys: groups.setdefault((ROOMS[k]['LZ'], ROOMS[k]['layout']), []).append(k)
    t0 = time.time(); F = {}; M = {}
    for key, vols, meta in pool.imap_unordered(field_worker, keys): F[key] = vols; M[key] = meta
    G = []
    for (LZ, layout), ks in groups.items():
        s0 = ROOMS[ks[0]]; V = torch.from_numpy(np.stack([F[k] for k in ks]).reshape(1, -1, *F[ks[0]].shape[1:])).cuda()
        lp = torch.tensor([[l['x'], l['y'], l['z']] for l in s0['lamps']], device='cuda', dtype=torch.float32)
        lim = np.array([M[k]['icnirp'] for k in ks]); peak = np.array([[M[k]['peak_h'], M[k]['peak_eye']] for k in ks]) / 1000          # mJ/cm2 per eight hours at the brightest point
        G.append(dict(keys=ks, V=V, lp=lp, lim=lim, peak=peak, check=(peak / lim).max(1), K=len(ks),
                      worst=np.zeros((len(ks), len(seeds), 6)), who=[[''] * len(seeds) for _ in ks], who8=[[''] * len(seeds) for _ in ks],
                      role=[dict() for _ in ks], shares=[[] for _ in ks], badge=[[] for _ in ks]))
    del F
    t1 = time.time(); npd = 0; hours = []; scn = ROOMS[keys[0]]
    for di, (seed, xy, z, pr, label) in enumerate(pool.imap(day_worker, [(keys[0], s) for s in seeds])):
        J = pr.shape[1]
        if J == 0: continue
        secs = pr.sum(0).astype(float); npd += J; hours += list(secs / 3600)
        for g in G:
            tot, bins = doses2(g['V'], g['lp'], xy, z, pr); w8 = worst8(bins) / 1000; day = tot[:, 2:4] / 1000                                  # mJ/cm2: [K, 2, J]
            sh = (day / g['lim'][:, :, None]).max(1) / g['check'][:, None]; sh8 = (w8 / g['lim'][:, :, None]).max(1) / g['check'][:, None]   # [K, J]
            for k in range(g['K']):
                i, i8 = int(sh[k].argmax()), int(sh8[k].argmax())
                g['worst'][k, di] = (sh[k, i], sh8[k, i8], day[k, 0].max(), day[k, 1].max(), w8[k, 0].max(), w8[k, 1].max()); g['who'][k][di] = str(label[i]); g['who8'][k][di] = str(label[i8])
                g['shares'][k].append(sh[k].astype(np.float32)); g['badge'][k].append((tot[k, 0] / secs * EIGHT / (g['peak'][k, 0] * 1000)).astype(np.float32))
                for r in set(label.tolist()):
                    sel = label == r; rw = g['role'][k].setdefault(r, [0.0, 0.0, []]); rw[0] = max(rw[0], float(sh[k, sel].max())); rw[1] = max(rw[1], float(sh8[k, sel].max())); rw[2].append(sh[k, sel].astype(np.float32))
    res = {}
    for g in G:
        for k, key in enumerate(g['keys']):
            s = ROOMS[key]; w = g['worst'][k]
            res[key] = dict(meta=M[key], plan=plan, kind=s['kind'], LZ=s['LZ'], layout=s['layout'], lamp=s['lamp_key'], fix_z=s['fix_z'], n_fix=len(s['lamps']), tilt=s['tilt'],
                            m2_per_fixture=round(s['LX'] * s['LY'] / len(s['lamps']), 1), day_h=s['day_h'], days=len(seeds), people=npd,
                            check_icnirp=float(g['check'][k]), check_acgih=float((g['peak'][k] / np.array(M[key]['acgih'])).max()),
                            worst_by_day=dict(share=[round(float(x), 4) for x in w[:, 0]], share_w8=[round(float(x), 4) for x in w[:, 1]], who=g['who'][k], who_w8=g['who8'][k],
                                              skin_h=[round(float(x), 4) for x in w[:, 2]], eye_worst=[round(float(x), 4) for x in w[:, 3]],
                                              skin_h_w8=[round(float(x), 4) for x in w[:, 4]], eye_worst_w8=[round(float(x), 4) for x in w[:, 5]]),
                            by_role={r: dict(top=v[0], top_w8=v[1], **stats(np.concatenate(v[2]))) for r, v in g['role'][k].items()},
                            badge=stats(np.concatenate(g['badge'][k])) if g['badge'][k] else {}, share_all=stats(np.concatenate(g['shares'][k])) if g['shares'][k] else {}, hours=stats(hours))
        del g['V']
    torch.cuda.empty_cache()
    json.dump(res, open(out_file(plan), 'w'))
    top = max(res.values(), key=lambda r: max(r['worst_by_day']['share'])); a = np.array([max(r['worst_by_day']['share']) for r in res.values()]); a8 = np.array([max(r['worst_by_day']['share_w8']) for r in res.values()])
    say(f"{plan} {scn['kind']:10s} {scn['LX']:4.1f} x {scn['LY']:4.1f} m, {scn['n_fix']} fixtures, {len(res):3d} configurations, {npd} person-days | fields {t1 - t0:4.0f} s, days {time.time() - t1:5.0f} s | "
        f"most exposed person, whole day: median {100 * np.median(a):3.0f}% highest {100 * a.max():3.0f}% ({top['layout']} {top['lamp']} {top['LZ']} m); worst eight hours: median {100 * np.median(a8):3.0f}% highest {100 * a8.max():3.0f}%; "
        f"over four hours {int((a > 0.5).sum())}, over six {int((a > 0.75).sum())}")


def selftest():
    import torch
    from scenarios import SCENARIOS
    from agents_var import make_day_var
    from badge_multi import load, doses
    key = 'office__T60__aerolamp'; scn = SCENARIOS[key]; vols, meta = load([key]); d = make_day_var(scn, 2000)
    V = torch.from_numpy(vols.reshape(1, -1, *vols.shape[2:])).cuda(); ref = doses(V, scn, d['xy'], d['z'], d['gaze'], d['present'])[0]          # badge, neck, facing, skin_h, eye_worst, eye_gaze
    lp = torch.tensor([[l['x'], l['y'], l['z']] for l in scn['lamps']], device='cuda', dtype=torch.float32)
    tot, bins = doses2(V, lp, d['xy'], d['z'], d['present']); got = tot[0]
    for i, j, nm in ((0, 0, 'badge'), (1, 2, 'facing'), (2, 3, 'skin_h'), (3, 4, 'eye_worst')): print(f'{nm:10s} largest relative difference from badge_multi.doses: {np.abs(got[i] / np.maximum(ref[j], 1e-9) - 1)[ref[j] > 1].max():.2e}')
    print('15-minute steps add up to the day:', float(np.abs(bins.sum(2)[0] - tot[0, 2:4]).max()), '| eight-hour day, so worst eight hours = whole day:', float(np.abs(worst8(bins)[0] - tot[0, 2:4]).max()))


def main():
    import torch
    n = int(sys.argv[1]); plans = sys.argv[2:] or sorted({s['plan'] for s in ROOMS.values()}); seeds = list(range(2000, 2000 + n)); os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(HERE, 'logs', 'run2.log'), 'a')

    def say(s):
        print(s, flush=True); log.write(s + '\n'); log.flush()
    say(f"\n=== {time.strftime('%Y-%m-%d %H:%M')} run2.py {n} days, {len(plans)} floor plans, GPU {torch.cuda.get_device_name(0)}")
    with Pool(WORKERS, maxtasksperchild=60) as pool:
        for plan in plans:
            if os.path.exists(out_file(plan)): continue
            try: run_plan(plan, seeds, pool, say)
            except Exception as e:
                import traceback
                say(f'{plan} FAILED: {e!r}\n{traceback.format_exc()}'); torch.cuda.empty_cache()
    say(f"=== {time.strftime('%Y-%m-%d %H:%M')} RUN2_DONE")


if __name__ == '__main__':
    if '--selftest' in sys.argv: selftest()
    else: main()
