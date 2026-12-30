"""Occupant dose the way the measurement studies record it, at FULL output, over many simulated days.

Readings per person (cosine response, no shading by the head or body):
  badge   horizontal surface facing up at the shoulder (head point - 0.30 m). Welch 2025 film badge.
  neck    vertical surface at the chest (head point - 0.40 m) facing along the gaze. Stand-in for the
          neck-worn meter of First 2005; that paper's sensor orientation was not read, so this is ASSUMED.
  plus the four head metrics of control.head_metrics (facing, skin_h, eye_worst, eye_gaze).

Two ratios per person-day, both against the stationary worst case (peak x 8 h):
  rate   mean reading while in the room / peak reading. What a badge worn for part of a day and
         extrapolated to 8 h gives (Welch's ratio).
  day    actual dose over the day / peak x 8 h (time out of the room counts as zero).
Peaks: `peak_h` = highest horizontal irradiance at 1.8 m (guv-calcs skin plane, Welch's denominator),
       `check`  = the larger of the guv-calcs skin and eye planes (the room check used in the README).

py badge.py N_DAYS [--var] [scenario keys ...]      progress goes to logs/badge.log, numbers to results/badge*.json
"""
import os, sys, json, time
import numpy as np
from multiprocessing import Pool
from scenarios import SCENARIOS, DAY_S, STAND_Z

HERE = os.path.dirname(os.path.abspath(__file__))
SHOULDER_DROP, NECK_DROP = 0.30, 0.40
MIN_PRESENT_S = 600
NAMES = ['badge', 'neck', 'facing', 'skin_h', 'eye_worst', 'eye_gaze']
DEFAULT_KEYS = ['classroom_4L_T60', 'office_4L_T60', 'waiting_2L_T60']
_G = {}


def setup(key):
    f = np.load(os.path.join(HERE, 'cache', f'fields_{key}.npz'))
    _G.update(key=key, scn=SCENARIOS[key], vols=f['vols'].astype(np.float32))


def person_doses(scn, vols, day):
    """-> dose [6, J] in uJ/cm2 over the day at full output, seconds present [J]."""
    from control import sample, head_metrics
    xy, z, gaze, pr = day['xy'], day['z'], day['gaze'], day['present']
    lp = np.array([[l['x'], l['y'], l['z']] for l in scn['lamps']], np.float32)
    dx = lp[None, :, None, 0] - xy[:, None, :, 0]; dy = lp[None, :, None, 1] - xy[:, None, :, 1]
    dh = np.hypot(dx, dy)
    out = []
    zb = z - SHOULDER_DROP                                                   # shoulder badge, facing up
    dz = lp[None, :, None, 2] - zb[:, None, :]
    F = sample(vols, xy, zb).transpose(1, 0, 2)
    out.append((F * np.clip(dz, 0, None) / np.sqrt(dh ** 2 + dz ** 2)).sum(1))
    zn = z - NECK_DROP                                                       # neck meter, facing along the gaze
    dz = lp[None, :, None, 2] - zn[:, None, :]
    F = sample(vols, xy, zn).transpose(1, 0, 2)
    cos_az = (dx * gaze[:, None, :, 0] + dy * gaze[:, None, :, 1]) / np.maximum(dh, 1e-6)
    out.append((F * (dh / np.sqrt(dh ** 2 + dz ** 2)) * np.clip(cos_az, 0, None)).sum(1))
    del F, dz, cos_az, dx, dy, dh
    E = head_metrics(scn, vols, xy, z, gaze, pr).sum(2)                      # [4,T,J]
    dose = np.concatenate([np.stack(out) * pr[None], E]).sum(1)              # [6,J]
    return dose.astype(np.float64), pr.sum(0).astype(np.float64), day['seated'].sum(0) / np.maximum(pr.sum(0), 1)


def work(a):
    seed, var = a
    if var:
        from agents_var import make_day_var
        day = make_day_var(_G['scn'], seed)
    else:
        from agents import make_day
        day = make_day(_G['scn'], seed)
    dose, secs, seated = person_doses(_G['scn'], _G['vols'], day)
    return seed, dose, secs, seated, np.asarray(day['label']).astype(str)


def peaks(key):
    """Peak 8 h doses in uJ/cm2 at full output, from the guv-calcs planes, and our own horizontal peak as a check."""
    f = np.load(os.path.join(HERE, 'cache', f'fields_{key}.npz')); scn = SCENARIOS[key]
    skin = float(f['skin8h'].sum(0).max()) * 1000; eye = float(f['eye8h'].sum(0).max()) * 1000
    from control import sample
    xs = np.arange(0.05, scn['LX'], 0.05, dtype=np.float32); ys = np.arange(0.05, scn['LY'], 0.05, dtype=np.float32)
    X, Y = np.meshgrid(xs, ys, indexing='ij'); xy = np.stack([X, Y], -1); z = np.full(X.shape, STAND_Z, np.float32)
    F = sample(f['vols'].astype(np.float32), xy, z)
    lp = np.array([[l['x'], l['y'], l['z']] for l in scn['lamps']], np.float32)
    dz = lp[:, None, None, 2] - STAND_Z
    d = np.sqrt((lp[:, None, None, 0] - X) ** 2 + (lp[:, None, None, 1] - Y) ** 2 + dz ** 2)
    own = float((F * dz / d).sum(0).max()) * DAY_S
    return dict(peak_h=skin, peak_eye=eye, check=max(skin, eye), own_h=own)


def stats(v):
    v = np.asarray(v, float)
    if len(v) == 0:
        return None
    return dict(n=int(len(v)), mean=float(v.mean()), median=float(np.median(v)), p05=float(np.percentile(v, 5)),
                p95=float(np.percentile(v, 95)), max=float(v.max()))


def main():
    arg = [x for x in sys.argv[1:] if not x.startswith('--')]; var = '--var' in sys.argv
    n = int(arg[0]); keys = arg[1:] or DEFAULT_KEYS
    seeds = range(2000, 2000 + n) if var else range(1000, 1000 + n)
    os.makedirs(os.path.join(HERE, 'logs'), exist_ok=True)
    log = open(os.path.join(HERE, 'logs', 'badge.log'), 'a')
    def say(s):
        print(s, flush=True); log.write(s + '\n'); log.flush()
    say(f"\n=== {time.strftime('%Y-%m-%d %H:%M')} badge.py {n} {'varied' if var else 'standard'} days, keys {keys}")
    res = {}
    for key in keys:
        pk = peaks(key); t0 = time.time()
        say(f"{key}: peak horizontal at 1.8 m {pk['peak_h'] / 1000:.1f} mJ/8 h (own geometry {pk['own_h'] / 1000:.1f}), "
            f"eye plane {pk['peak_eye'] / 1000:.1f}, room check {pk['check'] / 1000:.1f}")
        rows = {m: dict(rate=[], day=[]) for m in NAMES}; who = []; daymax = {m: [] for m in NAMES}
        with Pool(4, initializer=setup, initargs=(key,)) as pool:
            for i, (seed, dose, secs, seated, label) in enumerate(pool.imap_unordered(work, [(s, var) for s in seeds])):
                ok = secs >= MIN_PRESENT_S
                for mi, m in enumerate(NAMES):
                    den = pk['peak_h'] if m in ('badge', 'skin_h', 'facing') else pk['peak_eye']
                    rows[m]['rate'] += list(dose[mi, ok] / secs[ok] * DAY_S / den)
                    rows[m]['day'] += list(dose[mi, ok] / den)
                    daymax[m].append(float((dose[mi, ok] / pk['check']).max()) if ok.any() else 0.0)
                who += [(int(seed), str(l), float(s) / 3600, float(st)) for l, s, st in zip(label[ok], secs[ok], seated[ok])]
                if (i + 1) % 10 == 0:
                    say(f"  {key}: {i + 1}/{n} days, {time.time() - t0:.0f} s")
        out = dict(peaks=pk, people=len(who), hours_median=float(np.median([w[2] for w in who])))
        for m in NAMES:
            out[m] = dict(rate=stats(rows[m]['rate']), day=stats(rows[m]['day']), worst_per_day_vs_check=stats(daymax[m]))
        lab = np.array([w[1] for w in who])
        for l in sorted(set(lab)):
            sel = lab == l
            out[f'badge_rate_{l}'] = stats(np.array(rows['badge']['rate'])[sel])
            out[f'neck_rate_{l}'] = stats(np.array(rows['neck']['rate'])[sel])
        res[key] = out
        say(f"  {key}: {len(who)} person-days of 10 min or more, median {out['hours_median']:.1f} h in the room")
        say(f"  {'reading':10s} | rate ratio %: mean median  5th 95th  max | day ratio %: mean median max | worst person per day vs room check %: median max")
        for m in NAMES:
            r, d, w = out[m]['rate'], out[m]['day'], out[m]['worst_per_day_vs_check']
            say(f"  {m:10s} | {100 * r['mean']:17.0f} {100 * r['median']:6.0f} {100 * r['p05']:4.0f} {100 * r['p95']:4.0f} {100 * r['max']:4.0f} |"
                f" {100 * d['mean']:16.0f} {100 * d['median']:6.0f} {100 * d['max']:3.0f} | {100 * w['median']:46.0f} {100 * w['max']:3.0f}")
        for l in sorted(set(lab)):
            b, k = out[f'badge_rate_{l}'], out[f'neck_rate_{l}']
            say(f"    {l:12s} n {b['n']:5d}: badge rate ratio mean {100 * b['mean']:.0f}% (5th-95th {100 * b['p05']:.0f}-{100 * b['p95']:.0f}, max {100 * b['max']:.0f}); "
                f"neck mean {100 * k['mean']:.0f}% (max {100 * k['max']:.0f})")
    fn = os.path.join(HERE, 'results', f"badge_{'var' if var else 'std'}.json")
    old = json.load(open(fn)) if os.path.exists(fn) else {}
    old.update(res); json.dump(old, open(fn, 'w'), indent=1)
    say(f"saved {fn}")


if __name__ == '__main__':
    main()
