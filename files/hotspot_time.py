"""How much time do simulated heads spend in the hot zone at FULL output, and what does a time-weighted (real
occupancy) assessment allow with no sensor at all?

py hotspot_time.py
"""
import os
import numpy as np
from scenarios import SCENARIOS, ICNIRP_MJ, DAY_S
from agents import make_day
from control import head_metrics, static_level, METRICS

HERE = os.path.dirname(os.path.abspath(__file__))
CAP = ICNIRP_MJ * 1000 / DAY_S                       # uW/cm2 that gives exactly the limit over 8 h

import sys
for key in (sys.argv[1:] or ('classroom_4L_T60', 'office_4L_T60', 'waiting_2L_T60')):
    scn = SCENARIOS[key]; f = np.load(os.path.join(HERE, 'cache', f'fields_{key}.npz')); vols = f['vols'].astype(np.float32)
    day = make_day(scn, 1); pr = day['present']; V = vols.reshape(len(vols), -1).mean(1).sum()
    E = head_metrics(scn, vols, day['xy'], day['z'], day['gaze'], pr).sum(2)          # [M,T,J] all lamps at full
    dose = E.sum(1) / 1000.0 / ICNIRP_MJ * 100                                      # % of limit per person
    s0, worst8h = static_level(f)
    print(f"\n{key}: room check at full {100 * worst8h / ICNIRP_MJ:.0f}% of limit -> hottest standing point reaches the limit in "
          f"{480 * ICNIRP_MJ / worst8h:.0f} min; fixed level {100 * s0:.0f}% of full")
    r = E[0][pr]                                                                      # head fluence rate, person-seconds
    for k in (1, 2, 4):
        hot = r > k * CAP
        print(f"  head fluence rate above {k} x cap ({k * CAP:.2f} uW/cm2): {100 * hot.mean():.1f}% of person-time, "
              f"{100 * r[hot].sum() / r.sum():.0f}% of all dose received")
    seated = day['seated'][pr]
    print(f"  mean head rate seated {r[seated].mean():.2f}, standing {r[~seated].mean():.2f} uW/cm2; seated share of person-time {100 * seated.mean():.0f}%")
    for mi, m in enumerate(METRICS):
        d = dose[mi]; d = d[pr.any(0)]
        lvl = min(1.0, 100 / d.max())
        print(f"  {m:9s} 8 h dose at full, % of limit: median {np.median(d):4.0f}, 90th pct {np.percentile(d, 90):4.0f}, worst {d.max():4.0f} "
              f"-> fixed level that keeps the worst person at the limit: {100 * lvl:3.0f}% of full = {lvl * V:.2f} uW/cm2 room mean")
    w = int(dose[0].argmax()); hrs = pr[:, w].sum() / 3600
    print(f"  worst person: {day['label'][w]} {w}, {hrs:.1f} h in room, {100 * day['seated'][pr[:, w], w].mean():.0f}% seated")
