"""The second set's stored configurations again, with guv-calcs' own check and its own eye rule (2026-12-19).

Why: run2.py added up the planes of one-fixture rooms for the check. For the eye plane that is not guv-calcs' figure
(it counts at each point only the fixtures within 60 degrees of one another), so the stored check is too high and the
stored share too low wherever the eye plane sets the check: 113 of the 3,756 configurations by more than 2%, in 18
floor plans (README 12-19 14:05; tilt_people.py has the detail). Same rooms, same fixtures, same people and days as
run2.py. Each record has
  share      larger of skin_h and eye_fov (guv-calcs' eye rule applied to the person), over guv-calcs' own check
  share_all  the same with every fixture on the eye at once (run2's reading) over guv-calcs' own check: an upper bound
  share_old  run2's reading over run2's added-up check: must equal results/v2 day by day (py fov2.py check)

py fov2.py N_DAYS            the 18 floor plans with an affected configuration
py fov2.py N_DAYS all        every floor plan, those 18 first
py fov2.py N_DAYS plan ...   named floor plans
   -> results/v2_fov/<plan>_<kind>.json (a plan already there is skipped), logs/fov2.log
py fov2.py check             against results/v2 and results/plane_guv2.json
"""
import be_gentle
be_gentle.apply(quiet=__name__ != '__main__', threads=None if __name__ == '__main__' else 1)
import os, sys, json, time, glob
import numpy as np
from multiprocessing import Pool
import run2
from run2 import ROOMS, worst8, stats, day_worker
import tilt_people as TP

TP.lamps_at = lambda s, tilt: s['lamps']          # the stored fixtures as they are (in every worker too: Windows starts workers by importing this file)
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'results', 'v2_fov'); WORKERS = 6; DAYS_AHEAD = 12
COLS = TP.COLS


def out_file(plan): return os.path.join(OUT, f'{plan}_{run2.KIND[plan]}.json')


def field_worker(key): return TP.field_worker((key, ROOMS[key]['tilt']))


def affected():
    """floor plans with a stored check more than 2% above guv-calcs' own"""
    g = json.load(open(os.path.join(HERE, 'results', 'plane_guv2.json'))); bad = set()
    for f in glob.glob(os.path.join(HERE, 'results', 'v2', '*.json')):
        for k, r in json.load(open(f)).items():
            lim = r['meta']['icnirp']
            if max(g[k]['1.8'][0] / lim[0], g[k]['1.8'][1] / lim[1]) < 0.98 * r['check_icnirp']: bad.add(r['plan'])
    return sorted(bad)


def run_plan(plan, seeds, pool, say):
    import torch
    keys = [k for k, s in ROOMS.items() if s['plan'] == plan]; groups = {}; r4 = lambda v: [round(float(x), 4) for x in v]
    for k in keys: groups.setdefault((ROOMS[k]['LZ'], ROOMS[k]['layout']), []).append(k)
    t0 = time.time(); F = {}; M = {}
    for key, _, vols, meta in pool.imap_unordered(field_worker, keys): F[key] = vols; M[key] = meta
    G = []
    for ks in groups.values():
        s0 = ROOMS[ks[0]]; V = torch.from_numpy(np.stack([F[k] for k in ks]).reshape(1, -1, *F[ks[0]].shape[1:])).cuda(); K = len(ks)
        lp = torch.tensor([[l['x'], l['y'], l['z']] for l in s0['lamps']], device='cuda', dtype=torch.float32)
        G.append(dict(keys=ks, K=K, V=V, lp=lp, lim=np.array([M[k]['icnirp'] for k in ks]), c18=np.array([M[k]['check18'] for k in ks]), csum=np.array([M[k]['check_sum'] for k in ks]),
                      worst=np.zeros((K, len(seeds), len(COLS))), who=[[''] * len(seeds) for _ in ks], role=[dict() for _ in ks], shares=[[] for _ in ks]))
    del F
    t1 = time.time(); npd = 0; hours = []; scn = ROOMS[keys[0]]; di = -1
    for c in range(0, len(seeds), DAYS_AHEAD):
        for seed, xy, z, pr, label in pool.imap(day_worker, [(keys[0], s) for s in seeds[c:c + DAYS_AHEAD]]):
            di += 1; J = pr.shape[1]
            if J == 0: continue
            npd += J; hours += list(pr.sum(0).astype(float) / 3600)
            for g in G:
                tot, bins = TP.doses3(g['V'], g['lp'], xy, z, pr); day = tot / 1000; w8 = worst8(bins) / 1000; lim = g['lim']          # mJ/cm2 [K, 3, J]: skin_h, eye_all, eye_fov
                rs, ra, rf = day[:, 0] / lim[:, :1], day[:, 1] / lim[:, 1:], day[:, 2] / lim[:, 1:]; rs8, ra8, rf8 = w8[:, 0] / lim[:, :1], w8[:, 1] / lim[:, 1:], w8[:, 2] / lim[:, 1:]
                c18, cs = g['c18'][:, None], g['csum'][:, None]
                sh, sh8, sha, sha8, sho = np.maximum(rs, rf) / c18, np.maximum(rs8, rf8) / c18, np.maximum(rs, ra) / c18, np.maximum(rs8, ra8) / c18, np.maximum(rs, ra) / cs
                for k in range(g['K']):
                    i = int(sh[k].argmax())
                    g['worst'][k, di] = (sh[k, i], sh8[k].max(), sha[k].max(), sha8[k].max(), sho[k].max(), day[k, 0].max(), day[k, 1].max(), day[k, 2].max(), float(rf[k, i] > rs[k, i]))
                    g['who'][k][di] = str(label[i]); g['shares'][k].append(sh[k].astype(np.float32))
                    for r in set(label.tolist()):
                        sel = label == r; rw = g['role'][k].setdefault(r, [0.0, 0.0, []]); rw[0] = max(rw[0], float(sh[k, sel].max())); rw[1] = max(rw[1], float(sha[k, sel].max())); rw[2].append(sh[k, sel].astype(np.float32))
    res = {}
    for g in G:
        for k, key in enumerate(g['keys']):
            s = ROOMS[key]; m = M[key]; w = g['worst'][k]
            res[key] = dict(meta=m, key=key, plan=plan, kind=s['kind'], LZ=s['LZ'], layout=s['layout'], lamp=s['lamp_key'], fix_z=s['fix_z'], n_fix=len(s['lamps']), tilt=s['tilt'],
                            m2_per_fixture=round(s['LX'] * s['LY'] / len(s['lamps']), 1), day_h=s['day_h'], days=len(seeds), people=npd, check18=m['check18'], check13=m['check13'], check_sum=m['check_sum'],
                            check_acgih=max(m['skin18'] / m['acgih'][0], m['eye18'] / m['acgih'][1]),
                            worst_by_day=dict(who=g['who'][k], **{c: r4(w[:, j]) for j, c in enumerate(COLS)}),
                            by_role={r: dict(top=v[0], top_all=v[1], **stats(np.concatenate(v[2]))) for r, v in g['role'][k].items()},
                            share_stats=stats(np.concatenate(g['shares'][k])) if g['shares'][k] else {}, hours=stats(hours))
        del g['V']
    torch.cuda.empty_cache()
    json.dump(res, open(out_file(plan), 'w'))
    a = np.array([max(r['worst_by_day']['share']) for r in res.values()]); o = np.array([max(r['worst_by_day']['share_old']) for r in res.values()]); top = max(res.values(), key=lambda r: max(r['worst_by_day']['share']))
    say(f"{plan} {scn['kind']:10s} {scn['LX']:4.1f} x {scn['LY']:4.1f} m, {scn['n_fix']} fixtures, {len(res):3d} configurations, {npd} person-days | fields {t1 - t0:4.0f} s, days {time.time() - t1:5.0f} s | "
        f"most exposed person, whole day: median {100 * np.median(a):3.0f}% highest {100 * a.max():3.0f}% ({top['layout']} {top['lamp']} {top['LZ']} m); as stored: median {100 * np.median(o):3.0f}% highest {100 * o.max():3.0f}%; "
        f"over four hours {int((a > 0.5).sum())}, over six {int((a > 0.75).sum())}")


def check():
    R = {}; S = {}
    for f in glob.glob(os.path.join(OUT, '*.json')): R.update(json.load(open(f)))
    for f in glob.glob(os.path.join(HERE, 'results', 'v2', '*.json')): S.update(json.load(open(f)))
    P = json.load(open(os.path.join(HERE, 'results', 'plane_guv2.json'))); d = []; dc = []; dg = []; pe = 0
    for k, r in R.items():
        st = S[k]; n = min(r['days'], st['days']); d.append(np.abs(np.array(r['worst_by_day']['share_old'][:n]) - np.array(st['worst_by_day']['share'][:n])).max()); dc.append(abs(r['check_sum'] / st['check_icnirp'] - 1))
        g = P[k]; m = r['meta']; dg.append(max(abs(m['skin18'] / g['1.8'][0] - 1), abs(m['eye18'] / g['1.8'][1] - 1), abs(m['skin13'] / g['1.3'][0] - 1), abs(m['eye13'] / g['1.3'][1] - 1))); pe += r['days'] == st['days'] and r['people'] == st['people']
    print(f"{len(R)} configurations in results/v2_fov ({len({r['plan'] for r in R.values()})} floor plans) against the stored run, same days: largest difference in the most exposed person's share, any day: {max(d):.4f} "
          f"(shares are stored to 4 places); added-up check: {max(dc):.1e}; person-days equal in {pe} of {len(R)}; guv-calcs planes against plane_guv2.json: {max(dg):.1e}")
    a = np.array([max(r['worst_by_day']['share']) for r in R.values()]); o = np.array([max(S[k]['worst_by_day']['share']) for k in R]); u = np.array([max(r['worst_by_day']['share_all']) for r in R.values()])
    print(f"  most exposed person's worst day, share of the assumed dose: stored median {100 * np.median(o):.1f}% highest {100 * o.max():.1f}%; now median {100 * np.median(a):.1f}% highest {100 * a.max():.1f}%; "
          f"upper bound (every fixture on the eye at once) highest {100 * u.max():.1f}%; now / stored: median {np.median(a / o):.3f}, {np.min(a / o):.3f} to {np.max(a / o):.3f}; higher than stored in {int((a > o + 1e-4).sum())}")


def main():
    import torch
    n = int(sys.argv[1]); bad = affected(); seeds = list(range(2000, 2000 + n)); os.makedirs(OUT, exist_ok=True)
    plans = bad if not sys.argv[2:] else (bad + sorted({s['plan'] for s in ROOMS.values()} - set(bad)) if sys.argv[2:] == ['all'] else sys.argv[2:])
    log = open(os.path.join(HERE, 'logs', 'fov2.log'), 'a')

    def say(s):
        print(s, flush=True); log.write(s + '\n'); log.flush()
    say(f"\n=== {time.strftime('%Y-%m-%d %H:%M')} fov2.py {n} days, {len(plans)} floor plans, GPU {torch.cuda.get_device_name(0)}")
    with Pool(WORKERS, maxtasksperchild=60) as pool:
        for plan in plans:
            if os.path.exists(out_file(plan)): continue
            try: run_plan(plan, seeds, pool, say)
            except Exception as e:
                import traceback
                say(f'{plan} FAILED: {e!r}\n{traceback.format_exc()}'); torch.cuda.empty_cache()
    say(f"=== {time.strftime('%Y-%m-%d %H:%M')} FOV2_DONE")


if __name__ == '__main__':
    check() if sys.argv[1:] == ['check'] else main()
