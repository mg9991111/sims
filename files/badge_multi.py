"""Badge and head doses under every guv-calcs lamp file at once, on the GPU, over many simulated days.

Scenarios: scenarios.lamp_variants(): three rooms x two layouts (corners at tilt 60, ceiling straight down) x 11
lamp files, each at its own output. People depend on the room and layout only, so each simulated day is generated
once per (room, layout) and its doses are evaluated under all 11 lamps together (torch grid_sample on cuda).
Readings and ratios are those of badge.py (shoulder badge, neck meter, four head metrics; rate ratio = mean reading
while in the room / peak reading). Added here: each lamp's own ICNIRP and ACGIH limits (guv-calcs, from its
spectrum), the floor average / peak of the 1.8 m horizontal plane (no people), and the worst person-day.

py badge_multi.py N_DAYS [--var] [room ...]        rooms: office classroom waiting (default all)
py badge_multi.py --selftest                       one day, GPU against badge.py's CPU numbers
Progress in logs/badge_multi.log, numbers in results/badge_multi_std.json / badge_multi_var.json.
"""
import os, sys, json, time
import numpy as np
from multiprocessing import Pool
from scenarios import SCENARIOS, LAMP_KEYS, LAYOUTS, DAY_S

HERE = os.path.dirname(os.path.abspath(__file__))
DX = 0.1
SHOULDER_DROP, NECK_DROP = 0.30, 0.40
MIN_PRESENT_S = 600
NAMES = ['badge', 'neck', 'facing', 'skin_h', 'eye_worst', 'eye_gaze']
TAN40 = np.tan(np.radians(40))


def day_worker(a):
    key, seed, var = a
    if var:
        from agents_var import make_day_var
        d = make_day_var(SCENARIOS[key], seed)
    else:
        from agents import make_day
        d = make_day(SCENARIOS[key], seed)
    return seed, d['xy'], d['z'], d['gaze'], d['present'], np.asarray(d['label']).astype(str)


def load(keys):
    vols, meta = [], []
    for k in keys:
        f = np.load(os.path.join(HERE, 'cache', f'fields_{k}.npz'))
        vols.append(f['vols'].astype(np.float32))
        sk, ey = f['skin8h'].sum(0), f['eye8h'].sum(0)
        meta.append(dict(key=k, power_mw=float(f['power_mw']), peak_h=float(sk.max()) * 1000, peak_eye=float(ey.max()) * 1000,
                         floor_over_peak=float(sk.mean() / sk.max()), icnirp=[float(x) for x in f['tlv_icnirp']],
                         acgih=[float(x) for x in f['tlv_acgih']], room_mean_fluence=float(f['vols'].sum(0).mean())))
    return np.stack(vols), meta                                              # [K, L, nx, ny, nz]


def doses(V, scn, xy, z, gaze, pr, chunk=7200):
    """V: torch [1, K*L, nx, ny, nz] on cuda. -> dose [K, 6, J] in uJ/cm2 over the day at full output (numpy)."""
    import torch
    import torch.nn.functional as Fn
    dev = V.device; L = len(scn['lamps']); K = V.shape[1] // L; nx, ny, nz = V.shape[2:]
    lp = torch.tensor([[l['x'], l['y'], l['z']] for l in scn['lamps']], device=dev)
    T, J = pr.shape; out = torch.zeros(K, 6, J, device=dev, dtype=torch.float64)

    def samp(xy_, z_):
        g = torch.stack([2 * (z_ / DX - 0.5) / (nz - 1) - 1, 2 * (xy_[..., 1] / DX - 0.5) / (ny - 1) - 1,
                         2 * (xy_[..., 0] / DX - 0.5) / (nx - 1) - 1], -1)[None, :, :, None, :]
        return Fn.grid_sample(V, g, mode='bilinear', padding_mode='border', align_corners=True)[0, :, :, :, 0].reshape(K, L, *z_.shape)

    for a in range(0, T, chunk):
        s = slice(a, min(T, a + chunk))
        xy_ = torch.from_numpy(xy[s]).to(dev); z_ = torch.from_numpy(z[s]).to(dev)
        gz_ = torch.from_numpy(gaze[s]).to(dev); p_ = torch.from_numpy(pr[s]).to(dev).float()
        dx = lp[:, None, None, 0] - xy_[None, ..., 0]; dy = lp[:, None, None, 1] - xy_[None, ..., 1]      # [L, t, J]
        dh = torch.hypot(dx, dy); cos_az = (dx * gz_[None, ..., 0] + dy * gz_[None, ..., 1]) / dh.clamp_min(1e-6)

        def geo(zz):
            dz = lp[:, None, None, 2] - zz[None]
            return dz, torch.sqrt(dh ** 2 + dz ** 2)

        zb = z_ - SHOULDER_DROP; dz, d = geo(zb)
        out[:, 0] += (samp(xy_, zb) * (dz.clamp_min(0) / d)[None]).sum(1).mul(p_[None]).sum(1).double()
        zn = z_ - NECK_DROP; dz, d = geo(zn)
        out[:, 1] += (samp(xy_, zn) * ((dh / d) * cos_az.clamp_min(0))[None]).sum(1).mul(p_[None]).sum(1).double()
        dz, d = geo(z_); F = samp(xy_, z_)
        in_v = ((dz / dh.clamp_min(1e-6)) <= TAN40).float()
        out[:, 2] += F.sum(1).mul(p_[None]).sum(1).double()
        out[:, 3] += (F * (dz.clamp_min(0) / d)[None]).sum(1).mul(p_[None]).sum(1).double()
        out[:, 4] += (F * ((dh / d) * in_v)[None]).sum(1).mul(p_[None]).sum(1).double()
        out[:, 5] += (F * ((dh / d) * in_v * cos_az.clamp_min(0) * (cos_az >= 0.5).float())[None]).sum(1).mul(p_[None]).sum(1).double()
        del F
    return out.cpu().numpy()


def stats(v):
    v = np.asarray(v, float)
    return dict(n=int(len(v)), mean=float(v.mean()), median=float(np.median(v)), p05=float(np.percentile(v, 5)),
                p95=float(np.percentile(v, 95)), max=float(v.max()))


def selftest():
    import torch
    from agents import make_day
    from badge import person_doses
    key = 'office_4L_T60'; scn = SCENARIOS[key]; vols, meta = load([key])
    day = make_day(scn, 1000)
    ref, secs, _ = person_doses(scn, vols[0], day)
    V = torch.from_numpy(vols.reshape(1, -1, *vols.shape[2:])).cuda()
    got = doses(V, scn, day['xy'], day['z'], day['gaze'], day['present'])[0]
    print('largest relative difference GPU vs CPU, per reading:', {n: f"{np.abs(got[i] / ref[i] - 1).max():.2e}" for i, n in enumerate(NAMES)})


def main():
    import torch
    argv = sys.argv[1:]; tag = ''
    if '--tag' in argv:                                     # --tag NAME: write results/badge_multi_<std|var>_NAME.json (12-16, mounting-height runs)
        i = argv.index('--tag'); tag = '_' + argv[i + 1]; argv = argv[:i] + argv[i + 2:]
    arg = [x for x in argv if not x.startswith('--')]; var = '--var' in argv
    n = int(arg[0]); rooms = arg[1:] or ['office', 'classroom', 'waiting']
    seeds = list(range(2000, 2000 + n) if var else range(1000, 1000 + n))
    log = open(os.path.join(HERE, 'logs', 'badge_multi.log'), 'a')
    def say(s):
        print(s, flush=True); log.write(s + '\n'); log.flush()
    say(f"\n=== {time.strftime('%Y-%m-%d %H:%M')} badge_multi.py {n} {'varied' if var else 'standard'} days, rooms {rooms}, GPU {torch.cuda.get_device_name(0)}")
    fn = os.path.join(HERE, 'results', f"badge_multi_{'var' if var else 'std'}{tag}.json")
    res = json.load(open(fn)) if os.path.exists(fn) else {}
    for room in rooms:
        for layout in LAYOUTS:
            keys = [f'{room}__{layout}__{lk}' for lk in LAMP_KEYS]
            if keys[0] not in SCENARIOS: continue           # a layout this room does not have (scenarios_clear.py leaves out layouts that cannot be built)
            scn = SCENARIOS[keys[0]]
            vols, meta = load(keys); K = len(keys)
            V = torch.from_numpy(vols.reshape(1, -1, *vols.shape[2:])).cuda()
            rate = [[[] for _ in NAMES] for _ in range(K)]; dayd = [[[] for _ in NAMES] for _ in range(K)]
            worst = np.zeros((K, len(seeds), 6)); labels = []; t0 = time.time(); npd = 0
            with Pool(4, maxtasksperchild=40) as pool:       # fresh workers every 40 days: the 1,000-day waiting-room runs died at day ~830 with Windows error 1450
                for di, (seed, xy, z, gaze, pr, label) in enumerate(pool.imap(day_worker, [(keys[0], s, var) for s in seeds])):
                    D = doses(V, scn, xy, z, gaze, pr); secs = pr.sum(0).astype(float); ok = secs >= MIN_PRESENT_S
                    npd += int(ok.sum()); labels += list(label[ok])
                    for k in range(K):
                        for mi, m in enumerate(NAMES):
                            # neck meter against the horizontal peak too: the eye-plane peak is near zero under downlights
                            den = meta[k]['peak_h'] if m in ('badge', 'skin_h', 'facing', 'neck') else meta[k]['peak_eye']
                            rate[k][mi] += list(D[k, mi, ok] / secs[ok] * DAY_S / den); dayd[k][mi] += list(D[k, mi, ok] / den)
                            worst[k, di, mi] = D[k, mi, ok].max() / 1000 if ok.any() else 0.0          # mJ/cm2
                    if (di + 1) % 25 == 0:
                        say(f"  {room} {layout}: {di + 1}/{len(seeds)} days, {time.time() - t0:.0f} s")
            say(f"{room}, {layout}: {npd} person-days of 10 min or more, {time.time() - t0:.0f} s")
            say(f"  {'lamp':15s} power  peak@1.8  check %ICNIRP/%ACGIH | floor/peak | badge ratio: mean  5th-95th  max | neck mean | worst person-day, % of ICNIRP: head plane, eye plane, eye along gaze (% ACGIH: head, eye plane)")
            for k, lk in enumerate(LAMP_KEYS):
                m = meta[k]; b = stats(rate[k][0]); nk = stats(rate[k][1]); w = worst[k].max(0)
                ci = max(m['peak_h'] / 1000 / m['icnirp'][0], m['peak_eye'] / 1000 / m['icnirp'][1]); ca = max(m['peak_h'] / 1000 / m['acgih'][0], m['peak_eye'] / 1000 / m['acgih'][1])
                res[keys[k]] = dict(meta=m, people=npd, check_icnirp=ci, check_acgih=ca, days=len(seeds),
                                    worst_by_day=dict(skin_h=[round(float(x), 4) for x in worst[k, :, 3]], eye_worst=[round(float(x), 4) for x in worst[k, :, 4]]),   # mJ/cm2, the day's most exposed person (12-14)
                                    **{nm: dict(rate=stats(rate[k][mi]), day=stats(dayd[k][mi]), worst_mj=dict(median=float(np.median(worst[k, :, mi])), max=float(worst[k, :, mi].max()))) for mi, nm in enumerate(NAMES)})
                say(f"  {lk:15s} {m['power_mw']:5.0f} {m['peak_h'] / DAY_S:8.2f}  {100 * ci:6.0f} / {100 * ca:4.0f}        | {100 * m['floor_over_peak']:6.1f}%    | {100 * b['mean']:15.1f}% {100 * b['p05']:4.0f}-{100 * b['p95']:3.0f} {100 * b['max']:5.0f} | {100 * nk['mean']:6.1f}%   | "
                    f"{100 * w[3] / m['icnirp'][0]:5.0f} {100 * w[4] / m['icnirp'][1]:5.0f} {100 * w[5] / m['icnirp'][1]:5.0f}   ({100 * w[3] / m['acgih'][0]:4.0f} {100 * w[4] / m['acgih'][1]:4.0f})")
            json.dump(res, open(fn, 'w'), indent=1)
            del V; torch.cuda.empty_cache()
    say(f"saved {fn}")


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        selftest()
    else:
        main()
