"""Stylised versions of the two sites in Welch et al. 2025 (film badges), with no people: what share of the
stationary worst case would a shoulder badge read if its wearer were equally likely to be anywhere on the floor?

Welch gives: venue main room 9.3 x 4.78 m, ceiling 3.63 m, six ceiling lamps emitting downward (Far UV Technologies),
peak 4.2 uW/cm2 at 1.8 m at the performer's spot; badges averaged 49% of the stationary worst case (29 to 87%).
Dental clinic about 400 m2, ceiling 3 m, 16 R-Zero Vive lamps on poles at 2.9 m, three bulbs each at 45 deg outward,
peak horizontal 3.98 uW/cm2 at 1.8 m; badges averaged 22% (8 to 36%).
ASSUMED here (the paper gives none of it): lamp positions, the clinic's shape (20 x 20 m, poles on a 4 x 4 grid),
bulb azimuths, and the lamp photometry (guv-calcs files stand in; ratios do not depend on lamp output).
Badge = horizontal surface facing up at the shoulder: 1.5 m standing, 1.0 m seated. Peak = horizontal at 1.8 m.

py welch_sites.py        (CPU only: guv-calcs)
"""
import math, warnings
import numpy as np
warnings.filterwarnings('ignore')
from guv_calcs import Room, Lamp, CalcPlane

BADGE = [('standing shoulder 1.5 m', 1.5), ('seated shoulder 1.0 m', 1.0)]


def run(title, dims, lamps, key, npts):
    room = Room(x=dims[0], y=dims[1], z=dims[2], units='meters', enable_reflectance=False)
    for (x, y, z, ax, ay, az) in lamps:
        room.add_lamp(Lamp.from_keyword(key, x=x, y=y, z=z, aimx=ax, aimy=ay, aimz=az))
    room.add_standard_zones()
    skin = room.calc_zones['SkinLimits']; skin.set_num_points(*npts)
    for i, (_, h) in enumerate(BADGE):
        room.add_calc_zone(CalcPlane.from_face(dims=room.dim, wall='floor', normal_offset=h, zone_id=f'b{i}', name=f'b{i}',
                                               calc_mode=skin.calc_mode, dose=True, hours=8, num_points=npts))
    room.calculate()
    sk = np.asarray(skin.get_values(), float); peak = sk.max()
    out = [f"{title} [{key}]: floor average at 1.8 m {100 * sk.mean() / peak:.0f}% of peak"]
    for i, (name, _) in enumerate(BADGE):
        v = np.asarray(room.calc_zones[f'b{i}'].get_values(), float) / peak
        out.append(f"{name}: floor average {100 * v.mean():.0f}%, 5th-95th {100 * np.percentile(v, 5):.0f}-{100 * np.percentile(v, 95):.0f}%, highest {100 * v.max():.0f}%")
    print(' | '.join(out), flush=True)


def venue(layout):
    LX, LY, LZ = 9.3, 4.78, 3.63; z = LZ - 0.03
    if layout == '2x3':
        pts = [(LX * (2 * i + 1) / 6, LY * (2 * j + 1) / 4) for i in range(3) for j in range(2)]
    elif layout == '1x6':
        pts = [(LX * (2 * i + 1) / 12, LY / 2) for i in range(6)]
    else:                                   # two over a stage at one end, four over the rest
        pts = [(1.2, LY / 3), (1.2, 2 * LY / 3)] + [(LX * (2 * i + 3) / 8 + 0.6, LY * (2 * j + 1) / 4) for i in range(2) for j in range(2)]
    return (LX, LY, LZ), [(x, y, z, x, y, z - 1) for x, y in pts]


def clinic(spacing=5.0):
    LX = LY = 20.0; LZ = 3.0; z = 2.9; lamps = []
    n = int(LX / spacing)
    for i in range(n):
        for j in range(n):
            x, y = spacing * (i + 0.5), spacing * (j + 0.5)
            for a in (90, 210, 330):                      # three bulbs, 45 deg outward
                dx, dy = math.cos(math.radians(a)), math.sin(math.radians(a))
                lamps.append((x + 0.1 * dx, y + 0.1 * dy, z, x + 0.1 * dx + dx, y + 0.1 * dy + dy, z - 1.0))
    return (LX, LY, LZ), lamps


if __name__ == '__main__':
    print('Welch 2025 measured: venue main room mean 49% (29 to 87%); clinic mean 22% (8 to 36%)')
    for key in ('ushio_b1', 'ushio_b1.5', 'beacon', 'visium'):
        for layout in ('2x3', '1x6', 'stage'):
            d, l = venue(layout); run(f'venue {layout}', d, l, key, (93, 48))
    for key in ('ushio_b1', 'ushio_b1.5', 'lumenizer_zone'):
        d, l = clinic(); run('clinic 16 poles', d, l, key, (100, 100))
