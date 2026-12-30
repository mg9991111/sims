"""Behaviour-free layout numbers: how uneven is the field where people can be?

For each cached field (full output): horizontal irradiance (surface facing up, cosine response) over the whole floor
at four heights: standing head 1.8, standing shoulder 1.5, seated head 1.3, seated shoulder 1.0 m. Reported against
the peak horizontal reading at 1.8 m (the room check's skin plane):
  uniform   mean over the floor / peak = the badge ratio of a person equally likely to be anywhere
  median    median over the floor / peak
  hot area  share of the floor above half the peak, and above the cap (ICNIRP limit / 8 h)
  minutes   time at the hottest point to reach the ICNIRP limit

py exposure_area.py [scenario keys ...]
"""
import os, sys
import numpy as np
from scenarios import SCENARIOS, ICNIRP_MJ, DAY_S
from control import sample

HERE = os.path.dirname(os.path.abspath(__file__))
HEIGHTS = [('standing head', 1.8), ('standing shoulder', 1.5), ('seated head', 1.3), ('seated shoulder', 1.0)]
CAP = ICNIRP_MJ * 1000 / DAY_S
WALL = 0.2


def horiz(scn, vols, z):
    xs = np.arange(WALL, scn['LX'] - WALL + 1e-6, 0.05, dtype=np.float32); ys = np.arange(WALL, scn['LY'] - WALL + 1e-6, 0.05, dtype=np.float32)
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    F = sample(vols, np.stack([X, Y], -1), np.full(X.shape, z, np.float32))
    lp = np.array([[l['x'], l['y'], l['z']] for l in scn['lamps']], np.float32)
    dz = lp[:, None, None, 2] - z
    d = np.sqrt((lp[:, None, None, 0] - X) ** 2 + (lp[:, None, None, 1] - Y) ** 2 + dz ** 2)
    return (F * dz / d).sum(0)


keys = sys.argv[1:] or ['classroom_4L_T60', 'office_4L_T60', 'waiting_2L_T60', 'classroom_4L_T90', 'office_4L_T90',
                        'classroom_4L_T60_dif', 'office_4L_T60_dif', 'waiting_2L_T60_dif']
print(f"cap = {CAP:.2f} uW/cm2 (ICNIRP {ICNIRP_MJ} mJ/cm2 over 8 h)")
for key in keys:
    scn = SCENARIOS[key]; vols = np.load(os.path.join(HERE, 'cache', f'fields_{key}.npz'))['vols'].astype(np.float32)
    peak = horiz(scn, vols, 1.8).max()
    print(f"\n{key}: peak horizontal at 1.8 m {peak:.2f} uW/cm2 = {100 * peak / CAP:.0f}% of the cap, limit reached there in {480 * CAP / peak:.0f} min")
    print(f"  {'height':18s} uniform  median  area > half peak  area > cap  hottest/peak")
    for name, z in HEIGHTS:
        E = horiz(scn, vols, z)
        print(f"  {name:18s} {100 * E.mean() / peak:6.0f}% {100 * np.median(E) / peak:6.0f}% {100 * (E > peak / 2).mean():15.1f}% {100 * (E > CAP).mean():10.0f}% {100 * E.max() / peak:11.0f}%")
