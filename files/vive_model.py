"""A model of the R-Zero Vive (three KrCl bulbs at 45 deg) built from PNNL's published measurements, then put on
the 16 poles of the Columbia dental clinic.

Source: Holland et al. 2026, Photochem Photobiol 102:1123, doi 10.1111/php.70080 (via PubMed, PMC13575708),
supplement: Figure S5 (polar plot of relative radiant intensity of one Vive lamp, from the IES file a test lab made
of the unit after 500 h, 40 mW) and Table S5 (horizontal irradiance measured with a radiometer on a 5 x 5 grid at
0.9 m spacing centred under one ceiling-mounted Vive in a 5.6 x 5.6 x 2.6 m room, at 1.3 m and 1.8 m, with the
Photopia and Visual predictions). Radiometer calibration uncertainty at 222 nm: +/-26% (paper).

Bulb = beam symmetric about its axis, profile read off Figure S5. Fitted to the 50 measured values: output scale,
bulb height, tilt from straight down, azimuth of the first bulb, and a beam-width factor (1 = the IES shape).
ASSUMED: grid points numbered row by row, point 13 under the lamp; bulbs 0.1 m out from the centre.

py vive_model.py      (numpy / scipy, CPU)
"""
import os, json
import numpy as np
import cv2
from scipy.optimize import least_squares

HERE = os.path.dirname(os.path.abspath(__file__))
SUP = os.path.join(HERE, 'paper', 'holland2026')
# Table S5, WR Exp 2: point, [Photopia, Visual, Radiometry] at 1.3 m, the same at 1.8 m (uW/cm2)
S5 = """1 0.01 0.01 0.00 0.00 0.00 0.00|2 0.03 0.07 0.03 0.01 0.01 0.00|3 0.47 0.46 0.33 0.11 0.10 0.14|4 0.04 0.08 0.03 0.01 0.01 0.00
5 0.01 0.01 0.00 0.00 0.00 0.00|6 0.01 0.01 0.00 0.01 0.01 0.00|7 0.03 0.03 0.01 0.03 0.03 0.01|8 1.28 1.25 0.85 1.95 1.79 1.84
9 0.04 0.04 0.00 0.03 0.03 0.00|10 0.01 0.01 0.00 0.01 0.01 0.00|11 0.04 0.04 0.01 0.01 0.01 0.00|12 0.17 0.17 0.04 0.21 0.26 0.12
13 0.12 0.12 0.06 0.38 0.37 0.27|14 0.22 0.21 0.11 0.23 0.30 0.22|15 0.05 0.04 0.02 0.02 0.01 0.00|16 0.23 0.19 0.18 0.04 0.03 0.03
17 0.53 0.50 0.55 0.26 0.24 0.42|18 0.04 0.03 0.00 0.05 0.05 0.01|19 0.67 0.64 0.37 0.37 0.34 0.36|20 0.28 0.23 0.15 0.04 0.03 0.05
21 0.04 0.04 0.03 0.00 0.00 0.00|22 0.03 0.02 0.00 0.01 0.01 0.00|23 0.01 0.01 0.00 0.01 0.01 0.00|24 0.04 0.03 0.01 0.01 0.01 0.00
25 0.05 0.05 0.03 0.01 0.01 0.00"""
T = np.array([[float(v) for v in cell.split()] for cell in S5.replace('\n', '|').split('|')])
PX = ((T[:, 0] - 1) % 5 - 2) * 0.9; PY = (2 - (T[:, 0] - 1) // 5) * 0.9           # row 1 at +y
MEAS = {1.3: T[:, 3], 1.8: T[:, 6]}; VISUAL = {1.3: T[:, 2], 1.8: T[:, 5]}; PHOTOPIA = {1.3: T[:, 1], 1.8: T[:, 4]}


def profile_from_figure():
    """Relative intensity against angle from the beam axis, from the outer edge of the lobe in Figure S5 (left)."""
    im = cv2.imread(os.path.join(SUP, 'image6.png'), cv2.IMREAD_UNCHANGED).astype(float)
    g = (im[..., :3].mean(2) * im[..., 3] / 255 + 255 * (1 - im[..., 3] / 255))
    h, w = g.shape; dark = g < 90
    ys, xs = np.nonzero(dark); cx, cy = (w - 1) / 2, (h - 1) / 2
    r = np.hypot(xs - cx, ys - cy); Rc = np.median(r[r > 110])                   # the outer circle = relative intensity 1
    ang = np.degrees(np.arctan2(xs - cx, ys - cy))                               # 0 = straight down, + toward the right
    keep = (r < Rc - 3) & (r > 30) & (ang < -5) & (ang > -85)                    # the lobe's outline, clear of the circle and the hub
    edge = np.full(91, np.nan)                                                   # index = degrees from straight down, toward the lobe
    for a, rr in zip(np.round(-ang[keep]).astype(int), r[keep]):
        edge[a] = rr if np.isnan(edge[a]) else max(edge[a], rr)
    seen = np.flatnonzero(~np.isnan(edge)); a1, a2 = seen.min(), seen.max()
    top = seen[edge[seen] > 0.86 * Rc]                                           # between its two flanks the lobe runs along the circle
    edge[top.min():top.max() + 1] = np.where(np.isnan(edge[top.min():top.max() + 1]) | True, np.maximum(np.nan_to_num(edge[top.min():top.max() + 1]), Rc), 0)
    good = np.flatnonzero(~np.isnan(edge))
    rel = np.interp(np.arange(91), good, edge[good]) / Rc
    # outside the outline the lobe falls to the hub: extend each flank linearly to zero over 8 deg
    rel[:a1] = np.clip(rel[a1] * (1 - (a1 - np.arange(a1)) / 8.0), 0, None); rel[a2 + 1:] = np.clip(rel[a2] * (1 - (np.arange(a2 + 1, 91) - a2) / 8.0), 0, None)
    axis = float((top.min() + top.max()) / 2)
    off = np.arange(0, 91, dtype=float)
    prof = np.array([(np.interp(axis + o, np.arange(91), rel, right=0) + np.interp(axis - o, np.arange(91), rel, left=0)) / 2 for o in off])
    half = float(off[np.flatnonzero(prof >= 0.5).max()])
    return off, prof, axis, half


OFF, PROF, TILT_FIG, HALF = profile_from_figure()


def bulb_E(px, py, pz, bx, by, bz, az, tilt, I0, wfac):
    """Horizontal irradiance at points from one bulb at (bx, by, bz) aimed at azimuth az, `tilt` deg from straight down."""
    ax = np.array([np.sin(np.radians(tilt)) * np.cos(np.radians(az)), np.sin(np.radians(tilt)) * np.sin(np.radians(az)), -np.cos(np.radians(tilt))])
    dx, dy, dz = px - bx, py - by, pz - bz; d = np.sqrt(dx ** 2 + dy ** 2 + dz ** 2)
    cosa = (dx * ax[0] + dy * ax[1] + dz * ax[2]) / d
    alpha = np.degrees(np.arccos(np.clip(cosa, -1, 1)))
    I = I0 * np.interp(alpha / wfac, OFF, PROF, right=0.0)
    return I * np.clip(-dz, 0, None) / d / (d * 100) ** 2                        # uW/cm2 with I0 in uW/sr


def unit_E(px, py, pz, x0, y0, h, az0, tilt, I0, wfac, r_bulb=0.10):
    E = 0
    for k in range(3):
        az = az0 + 120 * k
        E = E + bulb_E(px, py, pz, x0 + r_bulb * np.cos(np.radians(az)), y0 + r_bulb * np.sin(np.radians(az)), h, az, tilt, I0, wfac)
    return E


def fit(free_width=True, free_tilt=True):
    def resid(p):
        I0, h, az0, tilt, wf = p
        return np.concatenate([np.sqrt(unit_E(PX, PY, z, 0, 0, h, az0, tilt, I0 * 1e3, wf)) - np.sqrt(MEAS[z]) for z in (1.3, 1.8)])
    lo = [1, 2.35, 60, TILT_FIG if not free_tilt else 35, 1.0 if not free_width else 0.6]
    hi = [1e4, 2.60, 120, TILT_FIG + 1e-6 if not free_tilt else 60, 1.0 + 1e-6 if not free_width else 2.5]
    best = None
    for az in (80, 90, 100):
        r = least_squares(resid, [20, 2.5, az, np.clip(TILT_FIG, lo[3], hi[3]), 1.0 + 5e-7], bounds=(lo, hi))
        if best is None or r.cost < best.cost: best = r
    return best.x


def report(name, p):
    I0, h, az0, tilt, wf = p; out = {}
    for z in (1.3, 1.8):
        out[z] = unit_E(PX, PY, z, 0, 0, h, az0, tilt, I0 * 1e3, wf)
    rm = lambda a, b: float(np.sqrt(np.mean((a - b) ** 2)))
    th = np.radians(np.arange(0, 180.5, 0.5)); prof = np.interp(np.degrees(th) / wf, OFF, PROF, right=0.0)
    power = 3 * I0 * 1e3 * np.trapezoid(prof * 2 * np.pi * np.sin(th), th) / 1000   # mW
    print(f"{name}: I0 {I0:.1f} mW/sr per bulb, bulb height {h:.2f} m, tilt {tilt:.0f} deg, first bulb azimuth {az0:.0f} deg, width factor {wf:.2f} "
          f"(half-power half-angle {HALF * wf:.0f} deg), total output {power:.0f} mW")
    print(f"   rms error against the radiometer: {rm(out[1.3], MEAS[1.3]):.3f} at 1.3 m, {rm(out[1.8], MEAS[1.8]):.3f} at 1.8 m uW/cm2 "
          f"(Visual: {rm(VISUAL[1.3], MEAS[1.3]):.3f}, {rm(VISUAL[1.8], MEAS[1.8]):.3f}; Photopia: {rm(PHOTOPIA[1.3], MEAS[1.3]):.3f}, {rm(PHOTOPIA[1.8], MEAS[1.8]):.3f})")
    for z in (1.8, 1.3):
        idx = [7, 12, 16, 18, 2, 11, 13]
        print(f"   {z} m, points 8 13 17 19 3 12 14: measured " + ' '.join(f'{MEAS[z][i]:.2f}' for i in idx) + ' | this model ' + ' '.join(f'{out[z][i]:.2f}' for i in idx)
              + ' | Visual ' + ' '.join(f'{VISUAL[z][i]:.2f}' for i in idx))
    return out


def clinic(p, label):
    I0, h, az0, tilt, wf = p
    P = json.load(open(os.path.join(HERE, 'paper', 'welch2026_figs', 'poles.json'))); LX, LY = P['LX'], P['LY']
    xs = np.arange(0.05, LX, 0.1); ys = np.arange(0.05, LY, 0.1); X, Y = np.meshgrid(xs, ys, indexing='ij')
    F = {}
    for z in (1.8, 1.4, 1.1):
        E = np.zeros_like(X)
        for q in P['poles']:
            for a in q['arms']:
                E += bulb_E(X, Y, z, q['x'] + 0.10 * np.cos(np.radians(a)), q['y'] + 0.10 * np.sin(np.radians(a)), 2.9 - (2.6 - h), a, tilt, I0 * 1e3, wf)
        F[z] = E.T[::-1]                                                          # rows top to bottom, columns left to right
    COLS = [(.085, .192), (.254, .363), (.363, .468), (.532, .639), (.639, .746), (.809, .916)]; ROW0, ROWH = .118, .1625
    NOCHAIR = {(1, 1), (3, 1), (1, 2), (3, 2), (1, 5), (3, 5)}
    def bays(V, cols=None):
        hh, ww = V.shape
        return np.array([V[int((ROW0 + r * ROWH) * hh):int((ROW0 + (r + 1) * ROWH) * hh), int(x0 * ww):int(x1 * ww)].mean()
                         for r in range(5) for c, (x0, x1) in enumerate(COLS) if (r, c) not in NOCHAIR and (cols is None or c in cols)])
    pk = F[1.8].max()
    print(f"\nClinic, 16 poles x 3 bulbs of the {label} Vive, bulbs at {2.9 - (2.6 - h):.2f} m, no partitions or columns:")
    print(f"   at 1.8 m: clinic average {F[1.8].mean():.2f}, peak {pk:.2f} uW/cm2 (authors' model 0.20 and 2.81; they measured a peak of 3.98); floor average / peak {100 * F[1.8].mean() / pk:.0f}%")
    for scale, sl in ((1.0, 'as the PNNL unit (aged 500 h)'), (3.98 / pk, f'scaled x{3.98 / pk:.2f} to the measured peak 3.98')):
        for z, nm in ((1.4, 'standing shoulder 1.4 m'), (1.1, 'seated shoulder 1.1 m')):
            a = bays(F[z]) * scale; c = bays(F[z], (1, 2)) * scale; l4 = bays(F[z], (0, 1, 2, 3)) * scale
            print(f"   {sl:42s} {nm:24s}: all 24 chair bays {a.mean():.2f} (bays {a.min():.2f} to {a.max():.2f}), four lamp columns {l4.mean():.2f}, two central columns {c.mean():.2f}")
    print('   badges measured (17 films): mean 0.88, median 0.86, range 0.33 to 1.42 uW/cm2')
    return F


if __name__ == '__main__':
    print(f"Figure S5 beam: axis {TILT_FIG:.0f} deg from straight down, half-power half-angle {HALF:.0f} deg; profile at 0/5/10/15/20/30 deg: "
          + ' '.join(f'{np.interp(a, OFF, PROF):.2f}' for a in (0, 5, 10, 15, 20, 30)))
    p_ies = fit(free_width=False, free_tilt=False); report('IES shape and tilt, output and height fitted', p_ies)
    p_fit = fit(); report('width and tilt also fitted to the measurements', p_fit)
    clinic(p_ies, 'IES-shape'); clinic(p_fit, 'measurement-fitted')
