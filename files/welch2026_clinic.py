"""The Columbia dental clinic of Welch 2025 / 2026 rebuilt in guv-calcs from the published pole positions.

Inputs: paper/welch2026_figs/poles.json (welch2026_poles.py: 16 poles, three bulbs each, arm directions) and the
authors' own modelled map at 1.8 m read back from Figure 4 (digitize_welch2026_fig4.py, gr4_lrg_values.npz).
Each bulb: 0.12 m out from the pole along its arm, at 2.9 m, aimed 45 deg outward and down (paper).
UNKNOWN: the Vive bulb's photometry. Every guv-calcs lamp file is tried as a stand-in; each is scaled so the peak
horizontal reading at 1.8 m equals the authors' modelled 2.81 uW/cm2, then judged on (a) the clinic average at
1.8 m (authors: 0.20) and (b) the correlation of our map with theirs. No partitions, columns or reflectance
(the partitions are 1.52 m, below the 1.8 m plane; they do matter at seated height).

Then, for the best stand-ins: horizontal irradiance over the chair bays at shoulder height, standing 1.4 m and
seated 1.1 m (ASSUMED heights), against the badge readings (mean 0.88, range 0.33 to 1.42 uW/cm2, 17 films).
py welch2026_clinic.py        (CPU: guv-calcs)
"""
import os, json, math, warnings
import numpy as np
warnings.filterwarnings('ignore')
import cv2
from guv_calcs import Room, Lamp, CalcPlane
import guv_calcs.lamp as LM

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, 'paper', 'welch2026_figs')
P = json.load(open(os.path.join(FIG, 'poles.json'))); LX, LY, LZ = P['LX'], P['LY'], 3.0
THEIRS = np.load(os.path.join(FIG, 'gr4_lrg_values.npz'))['1p8m']             # [rows top to bottom, columns left to right]
NX, NY = 245, 162
HEIGHTS = [('1.8 m', 1.8), ('standing shoulder 1.4 m', 1.4), ('seated shoulder 1.1 m', 1.1)]
COLS = [(.085, .192), (.254, .363), (.363, .468), (.532, .639), (.639, .746), (.809, .916)]   # bay grid, as in the digitiser
ROW0, ROWH = .118, .1625
NOCHAIR = {(1, 1), (3, 1), (1, 2), (3, 2), (1, 5), (3, 5)}               # 24 chairs (Fig 2A, re-read 12-12 13:30)
BADGE = dict(mean=0.88, lo=0.33, hi=1.42)


def model(key):
    room = Room(x=LX, y=LY, z=LZ, units='meters', enable_reflectance=False)
    for p in P['poles']:
        for a in p['arms']:
            dx, dy = math.cos(math.radians(a)), math.sin(math.radians(a))
            x, y = p['x'] + 0.12 * dx, p['y'] + 0.12 * dy
            room.add_lamp(Lamp.from_keyword(key, x=x, y=y, z=2.9, aimx=x + dx, aimy=y + dy, aimz=2.9 - 1.0))
    room.add_standard_zones()
    skin = room.calc_zones['SkinLimits']
    out = {}
    for name, h in HEIGHTS:
        zid = f'h{int(h * 10)}'
        room.add_calc_zone(CalcPlane.from_face(dims=room.dim, wall='floor', normal_offset=h, zone_id=zid, name=zid,
                                               calc_mode=skin.calc_mode, dose=False, num_points=(NX, NY)))
    room.calculate()
    for name, h in HEIGHTS:
        v = np.asarray(room.calc_zones[f'h{int(h * 10)}'].get_values(), float)   # [x, y], uW/cm2
        out[name] = v.T[::-1]                                                     # -> rows top to bottom, columns left to right
    return out


def bays(V):
    h, w = V.shape; vals = []; cells = []
    for r in range(5):
        for c, (x0, x1) in enumerate(COLS):
            if (r, c) in NOCHAIR: continue
            cell = V[int((ROW0 + r * ROWH) * h):int((ROW0 + (r + 1) * ROWH) * h), int(x0 * w):int(x1 * w)]
            vals.append(cell.mean()); cells.append(cell.ravel())
    return np.array(vals), np.concatenate(cells)


theirs = cv2.resize(THEIRS, (NX, NY), interpolation=cv2.INTER_AREA)
print(f"authors' map at 1.8 m (digitised): average {theirs.mean():.3f}, max {THEIRS.max():.2f}; chair-bay mean {bays(theirs)[0].mean():.2f}")
res = []
for key in LM.get_valid_keys():
    m = model(key); a = m['1.8 m']; s = 2.81 / a.max()
    corr = np.corrcoef(a.ravel(), theirs.ravel())[0, 1]
    res.append((key, s, a.mean() * s, corr, m))
    print(f"{key:14s}: scale x{s:6.2f} to a 2.81 peak -> clinic average at 1.8 m {a.mean() * s:.3f} (authors 0.20), map correlation {corr:.2f}", flush=True)
res.sort(key=lambda r: -r[3])
print('\nShoulder-height readings over the chair bays, two best stand-ins by map correlation, uW/cm2')
print(f"badges measured: mean {BADGE['mean']}, range {BADGE['lo']} to {BADGE['hi']}")
for key, s, avg, corr, m in res[:2]:
    for peak, label in ((2.81, "scaled to the authors' modelled peak 2.81"), (3.98, 'scaled to the measured peak 3.98')):
        k = peak / m['1.8 m'].max()
        for name, _ in HEIGHTS:
            bv, px = bays(m[name] * k)
            print(f"  {key:12s} {label:42s} {name:24s}: bay mean {bv.mean():.2f} (bays {bv.min():.2f} to {bv.max():.2f}); "
                  f"share of chair-bay area above 0.33 / 0.88 / 1.42: {100 * (px > 0.33).mean():.0f}% / {100 * (px > 0.88).mean():.0f}% / {100 * (px > 1.42).mean():.1f}%; "
                  f"95th pct {np.percentile(px, 95):.2f}, max {px.max():.2f}")
