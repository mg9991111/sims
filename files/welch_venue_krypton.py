"""Welch 2025's Boston venue with the lamp the published details point to, no people.

From the paper: main room about 9.3 x 4.78 m, ceiling 3.63 m, six Far UV Technologies ceiling lamps emitting
downward, peak 4.2 uW/cm2 at 1.8 m "at the position of the performer on stage"; performers mostly on a raised stage
at the front, staff moving about, patrons mostly seated. Figure 1 shows the stage at one end and four lamps in two
left/right pairs, one pair near the stage.
From Far UV Technologies' Krypton-36 sheet (the model for 11 to 35 ft ceilings; 3.63 m = 11.9 ft): 320 mW at
200-230 nm, "beam dispersion 0-40 deg (1/2 angle)".
ASSUMED: that the lamps are Krypton-36; the beam shape inside those 40 deg (three shapes tried); six lamps as
three left/right pairs along the room; stage height 0.3 m and depth 2 m at the x = 0 end.

Horizontal irradiance E = sum of I(theta) cos(theta) / d^2 over lamps, theta from straight down. numpy, CPU.
py welch_venue_krypton.py
"""
import numpy as np

LX, LY, LZ = 9.3, 4.78, 3.63
P_MW = 320.0
STAGE_H, STAGE_D = 0.3, 2.0
BEAMS = {
    'flat to 40 deg': lambda th: 1.0 / (1.0 + np.exp((np.degrees(th) - 40.0) / 1.5)),
    'half power at 40 deg (cos^2.6)': lambda th: np.clip(np.cos(th), 0, None) ** 2.6,
    'gaussian, 10% at 40 deg': lambda th: np.exp(-np.log(10) * (np.degrees(th) / 40.0) ** 2),
}


def lamps(pair_x):
    return [(x, y) for x in pair_x for y in (LY / 4, 3 * LY / 4)]


def field(beam, pts, z, X, Y):
    th = np.linspace(0, np.pi / 2, 2000)
    norm = np.trapezoid(beam(th) * 2 * np.pi * np.sin(th), th)             # sr, so that total power = P_MW
    E = np.zeros_like(X)
    for lx, ly in pts:
        dz = LZ - z; r = np.hypot(X - lx, Y - ly); d = np.hypot(r, dz); t = np.arctan2(r, dz)
        E += (P_MW * 1000 / norm) * beam(t) * (dz / d) / (d * 100) ** 2    # uW/cm2
    return E


xs = np.arange(0.2, LX - 0.2 + 1e-6, 0.05); ys = np.arange(0.2, LY - 0.2 + 1e-6, 0.05)
X, Y = np.meshgrid(xs, ys, indexing='ij')
stage = X < STAGE_D
print('Welch 2025 measured: peak 4.2 uW/cm2 at 1.8 m; badges mean 49% of peak x 8 h, single films 29 to 87%')
for lname, px in (('pairs at 1/6, 1/2, 5/6 of the length', (LX / 6, LX / 2, 5 * LX / 6)),
                  ('pairs at 1.0, 4.0, 7.5 m (one pair over the stage)', (1.0, 4.0, 7.5))):
    for bname, beam in BEAMS.items():
        pts = lamps(px)
        peak = field(beam, pts, 1.8, X, Y).max()                            # peak horizontal at 1.8 m above the floor
        peak_stage = field(beam, pts, 1.8 + STAGE_H, X, Y)[stage].max()     # 1.8 m above the stage
        stand = field(beam, pts, 1.5, X, Y)[~stage] / peak
        seat = field(beam, pts, 1.0, X, Y)[~stage] / peak
        perf = field(beam, pts, 1.5 + STAGE_H, X, Y)[stage] / peak
        print(f"{lname} | {bname}: peak at 1.8 m {peak:.1f} uW/cm2 (1.8 m above the stage {peak_stage:.1f}) | "
              f"staff standing, floor average {100 * stand.mean():.0f}% (5th-95th {100 * np.percentile(stand, 5):.0f}-{100 * np.percentile(stand, 95):.0f}) | "
              f"patrons seated {100 * seat.mean():.0f}% ({100 * np.percentile(seat, 5):.0f}-{100 * np.percentile(seat, 95):.0f}) | "
              f"performer on stage {100 * perf.mean():.0f}% (highest {100 * perf.max():.0f})")
