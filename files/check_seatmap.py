"""Sanity checks for seatmap.py: does the moving-target rule change the lamp levels, and how often does it apply?"""
import os, sys
import numpy as np
from scenarios import SCENARIOS
from agents import make_day
import seatmap as sm

key = sys.argv[1] if len(sys.argv) > 1 else 'classroom_4L_T60'
scn = SCENARIOS[key]; vols = np.load(os.path.join(sm.HERE, 'cache', f'fields_{key}.npz'))['vols'].astype(np.float32)
day = make_day(scn, 1); present = day['present']; anyone = present.any(1); T = len(anyone)
g = sm.build(scn, vols); r, rm = sm.readings(scn, day)
mov = (rm < sm.RANGE_M).any(1)
print('moving target reported: %.1f%% of occupied time' % (100 * (mov & anyone).sum() / anyone.sum()))
t = int(np.flatnonzero(mov & anyone)[len(np.flatnonzero(mov & anyone)) // 2])
a = sm.rows_for('map_keepout', g, r[t], rm[t], True)[0][1]; b = sm.rows_for('map_keepout_motion', g, r[t], rm[t], True)[0][1]
print('t', t, 'r', r[t], 'rm', rm[t], 'rows', a.shape, b.shape, 'max row per lamp', a.max(0).round(2), b.max(0).round(2))
V = vols.reshape(len(vols), -1).mean(1).astype(np.float64)
seen = (r < sm.RANGE_M).any(1).astype(np.int32); c = np.concatenate([[0], np.cumsum(seen)])
occ = (c[1:] - c[np.clip(np.arange(T) - 60, 0, None)]) > 0
S1, _, _ = sm.run('map_keepout', g, r, rm, occ, V); S2, _, _ = sm.run('map_keepout_motion', g, r, rm, occ, V)
d = (S1 - S2)
print('seconds where levels differ: %d; mean level while a mover is reported: %s vs %s' % ((np.abs(d).max(1) > 1e-4).sum(),
      S1[mov & anyone].mean(0).round(3), S2[mov & anyone].mean(0).round(3)))
print('room-mean fluence while occupied: %.4f vs %.4f' % ((S1 @ V)[anyone].mean(), (S2 @ V)[anyone].mean()))
