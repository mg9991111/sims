"""Read the modelled irradiance maps of Welch et al. 2026 (J Hosp Infect 168:105, Figure 4, CC BY) back into numbers.

Figure 4A: horizontal irradiance at 1.8 m, colour bar ticks 0.0 / 0.4 / 1.0 / 1.7 / 2.8 uW/cm2 at equal spacing.
Figure 4B: the same at 1.0 m, ticks 0.0 / 0.2 / 0.4 / 0.7 / 1.1. The paper states for 1.8 m: clinic average 0.20,
maximum 2.81 uW/cm2 (their Visual Lighting model, 16 lamps, columns, 1.52 m partitions, 7% reflectance).
The clinic is 80 ft 5.5 in x 53 ft 3.25 in (Figure 2A), 24.5 x 16.2 m.
Bay grid read off Figure 4B's partition lines (fractions of the plot width and height), five rows of six bays.
Chairs per Figure 2A: 24 of the 30 bays; which six are support or faculty bays is my reading of the drawing.

py -I digitize_welch2026_fig4.py path/to/gr4_lrg.jpg
"""
import sys
import numpy as np
import cv2
from scipy.spatial import cKDTree
from scipy import ndimage

img = cv2.cvtColor(cv2.imread(sys.argv[1]), cv2.COLOR_BGR2RGB).astype(np.int32)
H, W = img.shape[:2]
sat = img.max(2) - img.min(2)
PANELS = [('1.8 m', (int(0.045 * H), int(0.50 * H)), [0.0, 0.4, 1.0, 1.7, 2.8]),
          ('1.0 m', (int(0.565 * H), H), [0.0, 0.2, 0.4, 0.7, 1.1])]
COLS = [(.085, .192), (.254, .363), (.363, .468), (.532, .639), (.639, .746), (.809, .916)]
ROW0, ROWH = .118, .1625
NOCHAIR = {(1, 1), (3, 1), (1, 2), (3, 2), (1, 5), (3, 5)}               # (row, column) from 0; support / faculty bays in Fig 2A, leaving 24 chairs
out = {}
for name, (y0, y1), ticks in PANELS:
    bar = sat[y0:y1, :int(0.06 * W)] > 60
    by = np.flatnonzero(bar.sum(1) > 15); bx = np.flatnonzero(bar[by[0]:by[-1]].sum(0) > 50)
    bt, bb, bl, br = y0 + by[0] + 3, y0 + by[-1] - 3, bx[0], bx[-1]
    lut = img[bt:bb, (bl + br) // 2 - 3:(bl + br) // 2 + 4].mean(1)
    t = 1 - np.arange(len(lut)) / (len(lut) - 1)
    val = np.interp(t, [0, .25, .5, .75, 1], ticks)
    plot = sat[y0:y1, int(0.2 * W):] > 60
    py = np.flatnonzero(plot.sum(1) > 0.5 * plot.shape[1]); px = np.flatnonzero(plot.sum(0) > 0.5 * len(py))
    pt, pb, pl, pr = y0 + py[0] + 4, y0 + py[-1] - 4, int(0.2 * W) + px[0] + 4, int(0.2 * W) + px[-1] - 4
    P = img[pt:pb, pl:pr].reshape(-1, 3)
    d, i = cKDTree(lut).query(P)
    V = val[i].reshape(pb - pt, pr - pl); bad = (d > 45).reshape(V.shape)
    idx = ndimage.distance_transform_edt(bad, return_distances=False, return_indices=True)
    V = V[idx[0], idx[1]]                                                    # overlays take the nearest clean pixel
    V = ndimage.median_filter(V, 5)
    out[name] = V
    print(f"{name}: plot {V.shape[1]} x {V.shape[0]} px ({V.shape[1] / V.shape[0]:.3f}, clinic 24.5 / 16.2 = {24.5 / 16.2:.3f}), "
          f"{100 * bad.mean():.1f}% overlay pixels; whole-clinic average {V.mean():.3f}, 99.9th percentile {np.percentile(V, 99.9):.2f}, max {V.max():.2f} uW/cm2")
    h, w = V.shape
    print('   bay averages, uW/cm2 (rows top to bottom, columns left to right; * = no chair as I read the plan):')
    chairs = []
    for r in range(5):
        row = []
        for c, (x0, x1) in enumerate(COLS):
            m = V[int((ROW0 + r * ROWH) * h):int((ROW0 + (r + 1) * ROWH) * h), int(x0 * w):int(x1 * w)].mean()
            row.append(f"{m:5.2f}{'*' if (r, c) in NOCHAIR else ' '}")
            if (r, c) not in NOCHAIR: chairs.append(m)
        print('     ' + ' '.join(row))
    chairs = np.array(chairs)
    print(f"   chair bays (n {len(chairs)}): mean {chairs.mean():.2f}, median {np.median(chairs):.2f}, range {chairs.min():.2f} to {chairs.max():.2f}; "
          f"bays in the four lamp columns only: {np.mean([m for m in chairs if m > 0.05]):.2f}")
np.savez_compressed(sys.argv[1].replace('.jpg', '_values.npz'), **{k.replace(' ', '').replace('.', 'p'): v for k, v in out.items()})
a, b = out['1.8 m'], out['1.0 m']
print(f"\nmeasured at the site (Welch 2025): peak horizontal at 1.8 m 3.98 uW/cm2; shoulder badges mean 0.88, range 0.33 to 1.42 uW/cm2 (17 films)")
