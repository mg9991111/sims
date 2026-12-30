"""Occupant doses in the tall rooms (scenarios_tall.py, agents_tall.py): lobby, shop, restaurant, hall. 2026-12-17.

py badge_tall.py N_DAYS [room ...]        rooms like tallL00_H33; default all
Same dose code and the same output fields as badge_multi.py (it imports them), plus, per configuration,
  worst_by_role   {role: [highest head-plane dose, highest eye-plane dose]} in mJ/cm2 at rated output over all days,
                  so the summary can say whether the most exposed person was staff or a visitor
Four lamp files per room and layout (scenarios_tall.LAMPS). Room-layouts already in the results file are skipped, so
an interrupted run can be started again. Progress in logs/badge_tall.log, numbers in results/badge_tall_var.json.
"""
import os, sys, json, time
import numpy as np
from multiprocessing import Pool
import scenarios_tall
ROOMS = scenarios_tall.register()            # runs in every worker too: Windows starts workers by importing this file
from badge_multi import load, doses, stats, NAMES, MIN_PRESENT_S, HERE
from scenarios import DAY_S

LAYOUTS = ('T60', 'down'); LAMPS = scenarios_tall.LAMPS


def day_worker(a):
    key, seed = a
    from agents_tall import make_day_tall
    d = make_day_tall(ROOMS[key], seed)
    return seed, d['xy'], d['z'], d['gaze'], d['present'], np.asarray(d['label']).astype(str)


def main():
    import torch
    n = int(sys.argv[1]); rooms = sys.argv[2:] or sorted({k.split('__')[0] for k in ROOMS}); seeds = list(range(2000, 2000 + n))
    log = open(os.path.join(HERE, 'logs', 'badge_tall.log'), 'a')

    def say(s):
        print(s, flush=True); log.write(s + '\n'); log.flush()
    say(f"\n=== {time.strftime('%Y-%m-%d %H:%M')} badge_tall.py {n} days, {len(rooms)} rooms, GPU {torch.cuda.get_device_name(0)}")
    fn = os.path.join(HERE, 'results', 'badge_tall_var.json'); res = json.load(open(fn)) if os.path.exists(fn) else {}
    for room in rooms:
        for layout in LAYOUTS:
            keys = [f'{room}__{layout}__{lk}' for lk in LAMPS]
            if keys[0] not in ROOMS or all(k in res for k in keys): continue
            scn = ROOMS[keys[0]]; vols, meta = load(keys); K = len(keys)
            V = torch.from_numpy(vols.reshape(1, -1, *vols.shape[2:])).cuda()
            rate = [[[] for _ in NAMES] for _ in range(K)]; dayd = [[[] for _ in NAMES] for _ in range(K)]
            worst = np.zeros((K, len(seeds), 6)); role_worst = [dict() for _ in range(K)]; t0 = time.time(); npd = 0
            with Pool(4, maxtasksperchild=40) as pool:
                for di, (seed, xy, z, gaze, pr, label) in enumerate(pool.imap(day_worker, [(keys[0], s) for s in seeds])):
                    D = doses(V, scn, xy, z, gaze, pr); secs = pr.sum(0).astype(float); ok = secs >= MIN_PRESENT_S; npd += int(ok.sum())
                    for k in range(K):
                        for mi, m in enumerate(NAMES):
                            den = meta[k]['peak_h'] if m in ('badge', 'skin_h', 'facing', 'neck') else meta[k]['peak_eye']
                            rate[k][mi] += list(D[k, mi, ok] / secs[ok] * DAY_S / den); dayd[k][mi] += list(D[k, mi, ok] / den)
                            worst[k, di, mi] = D[k, mi, ok].max() / 1000 if ok.any() else 0.0          # mJ/cm2
                        for role in set(label[ok].tolist()):
                            sel = ok & (label == role); rw = role_worst[k].setdefault(role, [0.0, 0.0])
                            rw[0] = max(rw[0], float(D[k, 3, sel].max()) / 1000); rw[1] = max(rw[1], float(D[k, 4, sel].max()) / 1000)
                    if (di + 1) % 50 == 0: say(f"  {room} {layout}: {di + 1}/{len(seeds)} days, {time.time() - t0:.0f} s")
            say(f"{room}, {layout}: {npd} person-days of 10 min or more, {time.time() - t0:.0f} s")
            for k, lk in enumerate(LAMPS):
                m = meta[k]; w = worst[k].max(0)
                ci = max(m['peak_h'] / 1000 / m['icnirp'][0], m['peak_eye'] / 1000 / m['icnirp'][1]); ca = max(m['peak_h'] / 1000 / m['acgih'][0], m['peak_eye'] / 1000 / m['acgih'][1])
                res[keys[k]] = dict(meta=m, people=npd, check_icnirp=ci, check_acgih=ca, days=len(seeds),
                                    worst_by_day=dict(skin_h=[round(float(x), 4) for x in worst[k, :, 3]], eye_worst=[round(float(x), 4) for x in worst[k, :, 4]]),
                                    worst_by_role=role_worst[k],
                                    **{nm: dict(rate=stats(rate[k][mi]), day=stats(dayd[k][mi]), worst_mj=dict(median=float(np.median(worst[k, :, mi])), max=float(worst[k, :, mi].max()))) for mi, nm in enumerate(NAMES)})
                top = max(w[3] / m['icnirp'][0], w[4] / m['icnirp'][1]) / ci
                who = max(role_worst[k].items(), key=lambda kv: max(kv[1][0] / m['icnirp'][0], kv[1][1] / m['icnirp'][1]))[0]
                say(f"  {lk:12s} {m['power_mw']:5.0f} mW, conforms today at {m['power_mw'] / ci:5.1f} mW | most exposed person {100 * top:4.0f}% of the assumed dose ({who})")
            json.dump(res, open(fn, 'w'), indent=1)
            del V; torch.cuda.empty_cache()
    say(f"saved {fn}")


if __name__ == '__main__':
    main()
