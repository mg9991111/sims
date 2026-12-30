"""Shoulder reading predicted for the dental operators of Welch 2025, from the AUTHORS' OWN maps (Welch 2026 Fig 4).

Their maps include the real Vive photometry, the 1.52 m partitions and the columns: horizontal irradiance at 1.8 m
and at 1.0 m. Here they are interpolated linearly in height to a standing shoulder (1.4 m) and a seated shoulder
(1.1 m) and multiplied by 3.98 / 2.81, the measured peak over their modelled peak.

From Figure 2A (architectural drawing, read 12-12): six columns x five rows of bays, 8 ft 8.5 in pitch; 24 chairs;
no chair in rows 2 and 4 of columns 2, 3 and 6 (support / faculty touch-down bays). Columns 2+3 and 4+5 stand back
to back; aisles (5 ft clear) run between 1|2, 3|4 and 5|6. In every bay the operator's stool is drawn beside the
head of the chair on the AISLE side. ASSUMED: stool at mid-height of the bay, a set fraction of the bay width in
from the aisle edge (15 / 25 / 35% tried); reading = mean within 0.5 m of that point.
From Figure 1 (photo): an operator stands working about an arm's length from a pole; the poles are clamped to the
partitions and the lamp heads sit just under the vaulted ceiling.
Supplementary tables: 10 to 66 people in the clinic during sampling, typically about 50.

py -I welch2026_operators.py paper/welch2026_figs/gr4_lrg_values.npz
"""
import sys
import numpy as np

Z = np.load(sys.argv[1]); A, B = Z['1p8m'], Z['1p0m']                       # rows top to bottom, columns left to right
h = min(A.shape[0], B.shape[0]); w = min(A.shape[1], B.shape[1]); A, B = A[:h, :w], B[:h, :w]
LX, LY = 24.52, 16.24
K = 3.98 / 2.81
COLS = [(.085, .192), (.254, .363), (.363, .468), (.532, .639), (.639, .746), (.809, .916)]
ROW0, ROWH = .118, .1625
NOCHAIR = {(1, 1), (3, 1), (1, 2), (3, 2), (1, 5), (3, 5)}                 # 24 chairs
AISLE_RIGHT = {0: True, 1: False, 2: True, 3: False, 4: True, 5: False}    # which side of the bay the aisle (and stool) is on
BADGE = np.array([0.57, 1.22, 1.42, 0.57, 0.86, 0.91, 0.37, 0.82, 1.21, 1.30, 1.41, 0.48, 0.33, 0.63, 0.99, 1.20, 0.68])  # Welch 2025 Table 1, uW/cm2


def at_height(z):
    f = (z - 1.0) / 0.8
    return (B + f * (A - B)) * K


def table(V, frac):
    yy, xx = np.mgrid[0:h, 0:w]; res = {}
    for r in range(5):
        for c, (x0, x1) in enumerate(COLS):
            if (r, c) in NOCHAIR: continue
            cy = (ROW0 + (r + 0.5) * ROWH) * h
            cx = (x1 - frac * (x1 - x0)) * w if AISLE_RIGHT[c] else (x0 + frac * (x1 - x0)) * w
            rad = 0.5 / LX * w
            m = (xx - cx) ** 2 + (yy - cy) ** 2 <= rad ** 2
            bay = V[int((ROW0 + r * ROWH) * h):int((ROW0 + (r + 1) * ROWH) * h), int(x0 * w):int(x1 * w)]
            res[(r, c)] = (V[m].mean(), bay.mean())
    return res


print(f"badges (17 films): mean {BADGE.mean():.2f}, median {np.median(BADGE):.2f}, range {BADGE.min():.2f} to {BADGE.max():.2f} uW/cm2")
print(f"authors' maps x {K:.2f}; chair bays n = {30 - len(NOCHAIR)}")
for name, z in (('standing shoulder 1.4 m', 1.4), ('seated shoulder 1.1 m', 1.1)):
    V = at_height(z)
    for frac in (0.15, 0.25, 0.35):
        t = table(V, frac); st = np.array([v[0] for v in t.values()]); bay = np.array([v[1] for v in t.values()])
        lit = np.array([c in (0, 1, 2, 3) for (r, c) in t]); cen = np.array([c in (1, 2) for (r, c) in t])
        print(f"{name}, stool {int(frac * 100)}% in from the aisle: at the stool, all 24 chairs mean {st.mean():.2f} (median {np.median(st):.2f}, range {st.min():.2f} to {st.max():.2f}); "
              f"chairs in the four lamp columns {st[lit].mean():.2f} (n {lit.sum()}); two central columns {st[cen].mean():.2f} (n {cen.sum()}) | "
              f"whole-bay mean, all chairs {bay.mean():.2f}, lamp columns {bay[lit].mean():.2f}, central {bay[cen].mean():.2f}")
    t = table(V, 0.25)
    print('   at the stool (25%), by bay, rows top to bottom, columns 1 to 6 (-- = no chair):')
    for r in range(5):
        print('     ' + ' '.join(f"{t[(r, c)][0]:5.2f}" if (r, c) in t else '   --' for c in range(6)))
V = at_height(1.4); flat = np.sort(np.concatenate([V[int((ROW0 + r * ROWH) * h):int((ROW0 + (r + 1) * ROWH) * h), int(x0 * w):int(x1 * w)].ravel()
                                                   for r in range(5) for c, (x0, x1) in enumerate(COLS) if (r, c) not in NOCHAIR]))
for b in (BADGE.min(), np.median(BADGE), BADGE.mean(), BADGE.max()):
    print(f"   share of chair-bay floor at 1.4 m reading at least {b:.2f}: {100 * (flat >= b).mean():.0f}%")
