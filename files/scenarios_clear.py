"""Rooms laid out to a keep-clear rule, to test "assume four hours where every seat, desk and counter is at least D m
from a fixture" (his wording, 2026-12-17).

The rooms, seats and behaviour come from the same generators as scenarios_random.py (own seed, so they are new rooms).
The clearance D is a multiple (1.0, 1.5, 2.0, 2.5) of the fixture's height above standing head height (1.8 m), measured
along the floor. For each room, multiple and ceiling the fixtures are put AS CLOSE to people as the rule allows, which
is the worst case for the rule:
  'down'  ceiling fixtures aimed straight down, at spots whose floor distance to the nearest stay place is D to
          D + 0.25 m (the nearest such spots if the band is empty); up to four, at least 2 m apart
  'T60'   wall fixtures tilted 60 degrees from straight down (the usual corner or wall mounting), at wall or corner
          positions whose floor distance to the nearest stay place is D to D + 0.5 m; up to two, far apart;
          aimed at the room's centre (corners: along the diagonal)
Stay places: seats, the reception desk, the office's standing spots and the teacher's zone.
A layout that cannot be built (no spot that far from everyone) is left out; clear_rooms() reports those.
Ceilings 2.7, 3.0, 3.3, 3.6 m; fixtures 0.1 m below the ceiling; all eleven lamp files.
Keys look like  rnko03k20_H27__down__aerolamp  (room rnko03, clearance 2.0 x the height above head height, ceiling 2.7 m).
This module must not import scenarios.py (scenarios.py imports it).
"""
import math
import numpy as np
from scenarios_random import _office, _classroom, _waiting, _wall_lamps, _r, CEILINGS

SEED = 20261219
N_PER_KIND = dict(o=6, c=3, w=6)      # classrooms can rarely be built at all (the seats fill the room), so fewer of them
# 12-17 15:55: the clearance now SCALES with the fixture's height above standing head height (1.8 m), because a fixed
# distance cannot hold at every mounting height (README). Floor distance from the fixture to the nearest stay place
# = MULTIPLE x (fixture height - 1.8 m). The first version of this file used fixed 1.0 / 1.5 / 2.0 m; it was stopped
# after 39 fields and nothing of it was kept.
MULTIPLES = (1.0, 1.5, 2.0, 2.5)
HEAD = 1.8


def stay_points(s):
    pts = [(q['x'], q['y']) for q in s['seats']] + [(q['x'], q['y']) for q in s.get('spots', [])]
    if 'desk' in s: pts.append((s['desk']['x'], s['desk']['y']))
    if 'teacher_zone' in s:
        x0, x1, y0, y1 = s['teacher_zone']
        pts += [(x, y) for x in np.arange(x0, x1 + 1e-6, 0.25) for y in np.arange(y0, y1 + 1e-6, 0.25)]
    return np.array(pts)


def _nearest(P, x, y): return float(np.hypot(P[:, 0] - x, P[:, 1] - y).min())


def _pick(cands, D, band, n, sep):
    """cands: (distance to the nearest stay place, x, y, ...). Take up to n, closest to D first, at least sep apart."""
    ok = sorted([c for c in cands if c[0] >= D], key=lambda c: c[0])
    if not ok: return []
    inband = [c for c in ok if c[0] <= D + band] or ok[:max(1, len(ok) // 10)]
    out = []
    for c in inband:
        if all(math.hypot(c[1] - o[1], c[2] - o[2]) >= sep for o in out): out.append(c)
        if len(out) == n: break
    return out


def ceiling_layout(base, P, z, D, n):
    LX, LY = base['LX'], base['LY']
    cands = [(_nearest(P, x, y), x, y) for x in np.arange(0.5, LX - 0.49, 0.25) for y in np.arange(0.5, LY - 0.49, 0.25)]
    pick = _pick(cands, D, 0.25, n, 2.0)
    return [dict(name=f'c{i}', x=_r(x), y=_r(y), z=z, aimx=_r(x), aimy=_r(y), aimz=z - 1.0, clear=round(d, 2)) for i, (d, x, y) in enumerate(pick)]


def wall_layout(base, P, z, D, n, tilt=60):
    LX, LY = base['LX'], base['LY']; I = 0.10; t = math.radians(tilt)
    pts = [(I, I), (LX - I, I), (I, LY - I), (LX - I, LY - I)]
    pts += [(x, yy) for x in np.arange(1.0, LX - 0.99, 0.5) for yy in (I, LY - I)] + [(xx, y) for y in np.arange(1.0, LY - 0.99, 0.5) for xx in (I, LX - I)]
    cands = [(_nearest(P, x, y), x, y) for x, y in pts]
    pick = _pick(cands, D, 0.5, n, min(LX, LY) * 0.8); out = []
    for i, (d, x, y) in enumerate(pick):
        corner = (x in (I, LX - I)) and (y in (I, LY - I))
        tx, ty = (LX - x, LY - y) if corner else (LX / 2, LY / 2)
        if not corner:                                            # a wall fixture faces straight out from its wall
            if y in (I, LY - I): tx = x
            else: ty = y
        dd = math.hypot(tx - x, ty - y); ux, uy = (tx - x) / dd, (ty - y) / dd
        out.append(dict(name=f'w{i}', x=_r(x), y=_r(y), z=z, aimx=x + ux * math.sin(t), aimy=y + uy * math.sin(t), aimz=z - math.cos(t), clear=round(d, 2)))
    return out


def clear_rooms(lamp_keys, z_below=0.10, report=False):
    rng = np.random.default_rng(SEED); out = []; skipped = []
    for kind, make in (('o', _office), ('c', _classroom), ('w', _waiting)):
        for i in range(N_PER_KIND[kind]):
            base = make(rng); name = f'rnk{kind}{i:02d}'; P = stay_points(base); n_c = int(rng.choice([1, 2, 4])); n_w = int(rng.choice([1, 2]))
            for M in MULTIPLES:
                for LZ in CEILINGS:
                    z = LZ - z_below; D = M * (z - HEAD); room = f'{name}k{round(M * 10):02d}_H{round(LZ * 10)}'
                    for layout, lamps in (('T60', wall_layout(base, P, z, D, n_w)), ('down', ceiling_layout(base, P, z, D, n_c))):
                        if not lamps:
                            skipped.append((name, base['kind'], M, LZ, layout))
                            continue
                        for lk in lamp_keys:
                            s = dict(base); s.update(key=f'{room}__{layout}__{lk}', LZ=LZ, lamps=lamps, lamp_key=lk, room=room, layout=layout, clearance=round(D, 2),
                                                     multiple=M, wall_layout='clear', wall_tilt=60, n_ceiling=len(lamps) if layout == 'down' else 0,
                                                     nearest_stay=min(l['clear'] for l in lamps),
                                                     title=f"{name} {base['kind']} {base['LX']} x {base['LY']} x {LZ} m, {len(lamps)} x {lk} "
                                                           + ('on the walls, tilt 60' if layout == 'T60' else 'on the ceiling, straight down')
                                                           + f", every stay place at least {D:.2f} m away along the floor ({M} x the height above head height)")
                            out.append(s)
    return (out, skipped) if report else out


if __name__ == '__main__':
    from collections import Counter
    rooms, skipped = clear_rooms(['aerolamp'], report=True)
    for s in rooms:
        if s['LZ'] in (2.7, 3.6) and s['multiple'] in (1.0, 2.5):
            print(f"{s['room']:16s} {s['layout']:4s} {s['kind']:9s} {s['LX']:4.1f} x {s['LY']:4.1f} m, {len(s['seats']):2d} seats, {len(s['lamps'])} fixtures, wanted {s['clearance']:.2f} m, nearest stay place {s['nearest_stay']:.2f} m "
                  + ' '.join(f"({l['x']},{l['y']})" for l in s['lamps']))
    print(len(rooms), 'configurations per lamp file;', len({s['room'] for s in rooms}), 'room-ceiling pairs')
    print('built, by (multiple, ceiling, layout):', sorted(Counter((s['multiple'], s['LZ'], s['layout']) for s in rooms).items()))
    print('could not be built, by (kind, multiple, ceiling):', sorted(Counter((k, m, lz) for _, k, m, lz, _ in skipped).items()))
