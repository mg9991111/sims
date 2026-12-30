"""Assessment by the most exposed role, in place of the single-survey-day procedure (referee's point 8).

py role_assess.py [N_DAYS] [room ...]        default 250 variable-schedule days, all three rooms

A real time-motion assessment (NIOSH 2009; Curry Center 2024) does not pick a random day. It identifies the role
with the highest plausible exposure -- the standing teacher, the receptionist at a fixed desk, the worker at a
standing desk -- and assesses that role. Here, for each of the 66 configurations:

  1. Every person-day is scored on the binding metric: max(head horizontal plane / limit, eye plane / limit),
     at full lamp output, under ICNIRP.
  2. Person-days are grouped by the role label the behaviour model gives them (teacher, student, receptionist,
     visitor, worker, worker at a standing desk, other adult).
  3. The most exposed role is the one with the highest 95th-percentile person-day.
  4. Three candidate outputs are compared:
       role_p95   output at which that role's 95th-percentile day reaches the limit  (the assessment proposed here)
       role_max   output at which that role's worst day in the sample reaches the limit
       nobody     output at which no person-day in the sample reaches the limit      (the paper's "no occupant over")
     and, for reference, the ICNIRP room check.
  5. Each candidate is tested against every person-day of the same sample: the share of days with anyone over the
     limit, and the largest overshoot.

Output: results/role_assess.json, one entry per configuration.
"""
import os, sys, json, time
import numpy as np
from multiprocessing import Pool
from scenarios import SCENARIOS, LAMP_KEYS, LAYOUTS
from badge_multi import load, day_worker, doses, MIN_PRESENT_S

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    import torch
    arg = [x for x in sys.argv[1:] if not x.startswith('--')]
    n = int(arg[0]) if arg else 250; rooms = arg[1:] or ['office', 'classroom', 'waiting']
    seeds = list(range(2000, 2000 + n))                                   # the variable-schedule days of badge_multi
    res = {}; fn = os.path.join(HERE, 'results', 'role_assess.json')
    if os.path.exists(fn): res = json.load(open(fn))
    for room in rooms:
        for layout in LAYOUTS:
            keys = [f'{room}__{layout}__{lk}' for lk in LAMP_KEYS]; scn = SCENARIOS[keys[0]]
            vols, meta = load(keys); K = len(keys)
            V = torch.from_numpy(vols.reshape(1, -1, *vols.shape[2:])).cuda()
            frac = [[] for _ in range(K)]; roles = []; day_of = []; t0 = time.time()
            with Pool(4, maxtasksperchild=40) as pool:
                for di, (seed, xy, z, gaze, pr, label) in enumerate(pool.imap(day_worker, [(keys[0], s, True) for s in seeds])):
                    D = doses(V, scn, xy, z, gaze, pr)                     # [K, 6, J] uJ/cm2 over the day
                    ok = pr.sum(0).astype(float) >= MIN_PRESENT_S
                    roles += list(label[ok]); day_of += [di] * int(ok.sum())
                    for k in range(K):
                        m = meta[k]
                        f = np.maximum(D[k, 3, ok] / 1000 / m['icnirp'][0], D[k, 4, ok] / 1000 / m['icnirp'][1])
                        frac[k].append(f)
            roles = np.array(roles); day_of = np.array(day_of)
            for k, lk in enumerate(LAMP_KEYS):
                f = np.concatenate(frac[k])                                 # person-days, as a fraction of the limit at full output
                by = {}
                for r in sorted(set(roles)):
                    v = f[roles == r]
                    by[r] = dict(n=int(len(v)), median=float(np.median(v)), p95=float(np.percentile(v, 95)), max=float(v.max()))
                worst_role = max(by, key=lambda r: by[r]['p95'])
                cand = dict(role_p95=by[worst_role]['p95'], role_max=by[worst_role]['max'], nobody=f.max(),
                            room_check=res.get(keys[k], {}).get('check_icnirp', 0) or 0)
                out = dict(days=n, worst_role=worst_role, by_role=by, check_icnirp=float(json.load(open(os.path.join(HERE, 'results', 'badge_multi_var.json')))[keys[k]]['check_icnirp']))
                for name, denom in cand.items():
                    if name == 'room_check': continue
                    s = min(1.0, 1.0 / denom)
                    over = f * s > 1.0
                    bad_days = len(set(day_of[over].tolist()))
                    out[name] = dict(output=float(s), person_days_over=int(over.sum()), days_over=bad_days,
                                     share_days_over=bad_days / n, max_overshoot=float((f * s).max()))
                out['room_check_output'] = float(min(1.0, 1.0 / out['check_icnirp']))
                s = out['room_check_output']; out['room_check_max_frac'] = float((f * s).max())
                res[keys[k]] = out
            json.dump(res, open(fn, 'w'), indent=1)
            print(f"{room} {layout}: {len(roles)} person-days, {time.time() - t0:.0f} s; most exposed role " +
                  ', '.join(sorted({res[k]['worst_role'] for k in keys})), flush=True)
            del V; torch.cuda.empty_cache()

    # summary
    R = json.load(open(fn))
    print('\nassessment by the most exposed role, variable-schedule days, over the configurations that fail the ICNIRP room check:')
    sel = [k for k in R if R[k]['check_icnirp'] > 1]
    for name, lab in (('room_check', 'ICNIRP room check'), ('role_p95', 'worst role, 95th-percentile day'), ('role_max', 'worst role, worst day'), ('nobody', 'no person-day over')):
        if name == 'room_check':
            o = np.array([R[k]['room_check_output'] for k in sel]); mx = np.array([R[k]['room_check_max_frac'] for k in sel])
            print(f"  {lab:32s} output median {100 * np.median(o):5.1f}%; highest person-day reaches {100 * np.median(mx):.0f}% of the limit (median over configurations)")
            continue
        o = np.array([R[k][name]['output'] for k in sel]); d = np.array([R[k][name]['share_days_over'] for k in sel]); ov = np.array([R[k][name]['max_overshoot'] for k in sel])
        print(f"  {lab:32s} output median {100 * np.median(o):5.1f}% (range {100 * o.min():.0f}-{100 * o.max():.0f}); days with anyone over: median {100 * np.median(d):.1f}%, worst {100 * d.max():.1f}%; largest overshoot {100 * ov.max():.0f}% of the limit")


if __name__ == '__main__':
    main()
