"""Pole positions and bulb directions of the 16 Vive units, read off Figure 2B of Welch et al. 2026 (CC BY).

The figure's outer blue frame is the modelled clinic ("large volume", about 400 m2); the drawing in Figure 2A gives
80 ft 5.5 in x 53 ft 3.25 in = 24.52 x 16.24 m. Lamp icons are blue three-armed marks on a pink ground.
Output: paper/welch2026_figs/poles.json with x, y in metres (x left to right, y bottom to top) and the three arm
azimuths in degrees (0 = +x, counter-clockwise), plus a check picture poles_check.jpg.

py -I welch2026_poles.py paper/welch2026_figs/gr2_lrg.jpg
"""
import sys, json, os
import numpy as np
import cv2
from scipy import ndimage

LXM, LYM = 24.52, 16.24
path = sys.argv[1]
bgr = cv2.imread(path); H, W = bgr.shape[:2]
b, g, r = [bgr[..., i].astype(int) for i in range(3)]
blue = (b > 150) & (r < 110) & (g < 110)
half = np.zeros_like(blue); half[int(0.49 * H):] = True                 # panel B is the lower half
blue &= half
rows = np.flatnonzero(blue.sum(1) > 0.5 * W)
runs = np.split(rows, np.flatnonzero(np.diff(rows) > 5) + 1)             # frame top line, frame bottom line, then the legend arrow
top, bot = int(runs[0].min()), int(runs[1].max())
cols = np.flatnonzero(blue[top:bot].sum(0) > 0.6 * (bot - top))
left, right = int(cols.min()), int(cols.max())
fw = 14                                                                  # frame line width to skip, px
inner = np.zeros_like(blue); inner[top + fw:bot - fw, left + fw:right - fw] = True
lab, n = ndimage.label(ndimage.binary_closing(blue & inner, iterations=2))
sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
print(f"frame {right - left} x {bot - top} px, aspect {(right - left) / (bot - top):.3f} (clinic {LXM / LYM:.3f}); {n} blue blobs, sizes {sorted(int(s) for s in sizes)[-20:]}")
sx, sy = LXM / (right - left), LYM / (bot - top)
poles = []; vis = bgr.copy()
typ = np.median([s for s in sizes if s > 300])
for i in range(1, n + 1):
    if sizes[i - 1] < 0.4 * typ:
        continue
    ys, xs = np.nonzero(lab == i)
    k = int(round(sizes[i - 1] / typ))                                   # touching icons count as several
    if k <= 1:
        groups = [np.ones(len(xs), bool)]
    else:
        from scipy.cluster.vq import kmeans2
        cen, lbl = kmeans2(np.c_[xs, ys].astype(float), k, minit='++', seed=1)
        groups = [lbl == j for j in range(k)]
    for gsel in groups:
        x, y = xs[gsel], ys[gsel]
        # hub = the point whose three arms balance: take the pixel mass centre, then the arm directions from an angular histogram
        cx, cy = x.mean(), y.mean()
        ang = np.degrees(np.arctan2(-(y - cy), x - cx)) % 360; rad = np.hypot(x - cx, y - cy)
        hist = np.bincount((ang // 10).astype(int), weights=rad, minlength=36)
        hist = ndimage.uniform_filter1d(hist, 3, mode='wrap')
        up = hist[[8, 9, 10]].sum(); down = hist[[26, 27, 28]].sum()     # an arm pointing up (90) or down (270)?
        arms = [90, 210, 330] if up > down else [270, 30, 150]
        poles.append(dict(x=float((cx - left) * sx), y=float((bot - cy) * sy), arms=arms, px=[float(cx), float(cy)]))
        cv2.circle(vis, (int(cx), int(cy)), 9, (0, 200, 0), 3)
        for a in arms:
            cv2.line(vis, (int(cx), int(cy)), (int(cx + 60 * np.cos(np.radians(a))), int(cy - 60 * np.sin(np.radians(a)))), (0, 140, 255), 4)
poles.sort(key=lambda p: (round(p['x'] / 2.0), -p['y']))
for p in poles:
    print(f"  x {p['x']:5.2f} m, y {p['y']:5.2f} m, arms {p['arms']}")
print(len(poles), 'poles')
out = os.path.join(os.path.dirname(path), 'poles.json')
json.dump(dict(LX=LXM, LY=LYM, poles=[{k: v for k, v in p.items() if k != 'px'} for p in poles]), open(out, 'w'), indent=1)
crop = vis[top - 20:bot + 20, left - 20:right + 20]
cv2.imwrite(os.path.join(os.path.dirname(path), 'poles_check.jpg'), cv2.resize(crop, None, fx=0.45, fy=0.45, interpolation=cv2.INTER_AREA))
