"""Sanity checks on the LD2450 view: is the guard exercised, do two radars on a lamp report different people,
who is untracked and what dose do they get.   py check2450.py KEY"""
import os, sys
import numpy as np
from scenarios import SCENARIOS, ICNIRP_MJ
from agents import make_day
import radar2450 as R

key = sys.argv[1] if len(sys.argv) > 1 else 'classroom_4L_T60'
scn = SCENARIOS[key]; vols = np.load(os.path.join(R.HERE, 'cache', f'fields_{key}.npz'))['vols'].astype(np.float32)
day = make_day(scn, 1); present = day['present']; T, J = present.shape; L = len(vols)
for nr in (1, 2):
    rep, rg, seen = R.radar_reports(scn, day, nr, np.random.default_rng(0))
    print(f'{nr} radar(s) per lamp: reported share of person-seconds {rep[present].mean():.3f}, distinct people reported per second '
          f'(mean while anyone present) {rep.sum(1)[present.any(1)].mean():.2f} of {present.sum(1)[present.any(1)].mean():.2f} present')
v = dict(radars=2, guard=True)
F, active, st = R.controller_view(scn, vols, day, v, 1)
real, g = F[:, :, :J], F[:, :, J:]
ga = active[:, J:]; print('guard columns active share per lamp', ga.mean(0).round(2))
rmax = real.sum(1).max(1); gmax = g.sum(1).max(1)              # all lamps full: worst tracked person vs worst guard person
occ = present.any(1)
print(f'at full output, worst tracked person rate mean {rmax[occ].mean():.2f} uW/cm2, worst guard person {gmax[occ].mean():.2f}; '
      f'guard is the larger one {100 * (gmax > rmax)[occ].mean():.0f}% of occupied time')
d = np.load(os.path.join(R.HERE, 'results2450', f'{key}_s1.npz'), allow_pickle=True)
names = list(d['names']); ci = names.index('dual_guard')
tracked = active[:, :J] & present
share = tracked.sum(0) / np.maximum(present.sum(0), 1)
print('per-person tracked share (min, median):', share.min().round(2), np.median(share).round(2))
low = share < 0.5
print(f'{low.sum()} people tracked under half their time; their strict 8 h dose under dual_guard: max {100 * d["dose"][0, ci][low].max() / ICNIRP_MJ if low.any() else 0:.0f}% of ICNIRP; '
      f'everyone: max {100 * d["dose"][0, ci].max() / ICNIRP_MJ:.0f}%')
