"""Randomly generated rooms, to test whether the occupant-dose result holds outside the three hand-built rooms (12-17).

Deterministic: the same 24 rooms every time (fixed seed), so worker processes see the same rooms.
  8 offices, 8 classrooms, 8 waiting rooms; each has its own floor size, seating, door and fixture layouts.
  Ceilings 2.7, 3.0, 3.3 and 3.6 m; fixtures 0.1 m below the ceiling.
  Two fixture layouts per room, using the key parts badge_multi.py expects:
    'T60'   wall-mounted: two or four corners, or the middle of two or four walls, tilted 45, 60 or 75 degrees from
            straight down (the tilt is drawn per room, so 'T60' here only means "the wall-mounted layout")
    'down'  ceiling: one, two, four or six fixtures aimed straight down
  All eleven guv-calcs lamp files for each.
Keys look like  rndo03_H27__T60__aerolamp  (room rndo03, ceiling 2.7 m). Room names: rnd + o/c/w + two digits.
This module must not import scenarios.py (scenarios.py imports it); the helpers it needs are passed in.
"""
import math
import numpy as np

SEED = 20261217
CEILINGS = (2.7, 3.0, 3.3, 3.6)      # the range he gave for commercial ceilings (12-17); 2.4 m is covered by the hand-built rooms
N_PER_KIND = 8


def _r(v): return round(float(v), 1)


def _wall_lamps(LX, LY, z, where, tilt):
    """Fixtures on the walls: in corners (aimed along the diagonal) or at wall midpoints (aimed across the room)."""
    t = math.radians(tilt); out = []; I = 0.10
    pts = {'sw': (I, I), 'se': (LX - I, I), 'nw': (I, LY - I), 'ne': (LX - I, LY - I),
           'w': (I, LY / 2), 'e': (LX - I, LY / 2), 's': (LX / 2, I), 'n': (LX / 2, LY - I)}
    for name in where:
        x, y = pts[name]
        tx, ty = (LX - x, LY - y) if len(name) == 2 else (LX / 2, LY / 2)        # opposite corner, or the room's centre
        d = math.hypot(tx - x, ty - y); ux, uy = (tx - x) / d, (ty - y) / d
        out.append(dict(name=name, x=x, y=y, z=z, aimx=x + ux * math.sin(t), aimy=y + uy * math.sin(t), aimz=z - math.cos(t)))
    return out


def _ceiling_lamps(LX, LY, z, n):
    if n == 1: pts = [(LX / 2, LY / 2)]
    elif n == 2: pts = [(LX / 2, LY / 4), (LX / 2, 3 * LY / 4)] if LY >= LX else [(LX / 4, LY / 2), (3 * LX / 4, LY / 2)]
    elif n == 4: pts = [(LX / 4, LY / 4), (3 * LX / 4, 3 * LY / 4), (3 * LX / 4, LY / 4), (LX / 4, 3 * LY / 4)]
    else:
        pts = [(LX * (2 * i + 1) / 4, LY * (2 * j + 1) / 6) for i in range(2) for j in range(3)] if LY >= LX else \
              [(LX * (2 * i + 1) / 6, LY * (2 * j + 1) / 4) for i in range(3) for j in range(2)]
    return [dict(name=f'c{i}', x=x, y=y, z=z, aimx=x, aimy=y, aimz=z - 1.0) for i, (x, y) in enumerate(pts)]


def _office(rng):
    LX, LY = _r(rng.uniform(4, 12)), _r(rng.uniform(5, 15))
    xs = np.arange(1.0, LX - 0.9, 1.7); ys = np.arange(1.0, LY - 0.9, 1.7)
    cand = [(x + rng.uniform(-0.2, 0.2), y + rng.uniform(-0.2, 0.2)) for x in xs for y in ys]
    while len(cand) < 8: cand.append((rng.uniform(0.9, LX - 0.9), rng.uniform(0.9, LY - 0.9)))
    n = int(min(len(cand), rng.integers(8, 17))); pick = rng.permutation(len(cand))[:n]
    gz = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    seats = [dict(x=_r(cand[i][0]), y=_r(cand[i][1]), gaze=gz[rng.integers(4)]) for i in pick]
    spots = [dict(x=_r(rng.uniform(0.6, LX - 0.6)), y=_r(rng.uniform(0.6, LY - 0.6)), name=f'spot{i}') for i in range(3)]
    return dict(LX=LX, LY=LY, kind='office', seats=seats, spots=spots, door=(_r(rng.uniform(0.8, LX - 0.8)), 0.15), vent_ach=2.0)


def _classroom(rng):
    LX, LY = _r(rng.uniform(7, 11)), _r(rng.uniform(6, 9))                       # the teacher's desk is fixed at (1.0, 5.5)
    xs = np.arange(2.6, LX - 0.5, 1.2); ys = np.linspace(1.2, LY - 1.2, int(rng.integers(3, 6)))
    seats = [dict(x=_r(x), y=_r(y), gaze=(-1, 0)) for x in xs for y in ys]
    return dict(LX=LX, LY=LY, kind='classroom', seats=seats, door=(0.15, _r(LY - 0.5)), teacher_zone=(0.6, 1.6, 1.0, _r(LY - 1.0)), vent_ach=3.0)


def _waiting(rng):
    LX, LY = _r(rng.uniform(4, 8)), _r(rng.uniform(5, 10))
    ys = np.arange(1.4, LY - 2.4, 0.8); n = int(rng.integers(8, 15)); seats = []
    for i in range(n):
        left = i % 2 == 0; y = ys[(i // 2) % len(ys)]
        seats.append(dict(x=0.5 if left else _r(LX - 0.5), y=_r(y), gaze=(1, 0) if left else (-1, 0)))
    if rng.random() < 0.5: desk = (_r(rng.choice([1.1, LX - 1.1])), _r(LY - rng.uniform(0.9, 1.4)))     # tucked into a corner
    else: desk = (_r(rng.uniform(1.2, LX - 1.2)), _r(rng.uniform(max(2.6, LY / 2), LY - 0.9)))
    return dict(LX=LX, LY=LY, kind='waiting', seats=seats, desk=dict(x=desk[0], y=desk[1], gaze=(0, -1)), door=(_r(LX / 2), 0.15),
                vent_ach=2.0, visit_mean_s=20 * 60, arrivals_per_h=12.0)


def random_rooms(lamp_keys, z_below=0.10, seed=SEED, prefix='rnd'):
    """seed, prefix: a second, independent set of rooms (12-17: seed 20261218, prefix 'rnv', to test the room classes
    found on the first set on rooms they were not fitted to)."""
    rng = np.random.default_rng(seed); out = []
    for kind, make in (('o', _office), ('c', _classroom), ('w', _waiting)):
        for i in range(N_PER_KIND):
            base = make(rng); name = f'{prefix}{kind}{i:02d}'
            where = [('sw', 'ne'), ('sw', 'ne', 'se', 'nw'), ('w', 'e') if base['LY'] >= base['LX'] else ('s', 'n'), ('w', 'e', 's', 'n')][rng.integers(4)]
            tilt = int(rng.choice([45, 60, 75])); n_ceiling = int(rng.choice([1, 2, 4, 6]))
            for LZ in CEILINGS:
                z = LZ - z_below; room = f'{name}_H{round(LZ * 10)}'
                for layout, lamps in (('T60', _wall_lamps(base['LX'], base['LY'], z, where, tilt)), ('down', _ceiling_lamps(base['LX'], base['LY'], z, n_ceiling))):
                    for lk in lamp_keys:
                        s = dict(base); s.update(key=f'{room}__{layout}__{lk}', LZ=LZ, lamps=lamps, lamp_key=lk, room=room, layout=layout,
                                                 wall_layout='+'.join(where), wall_tilt=tilt, n_ceiling=n_ceiling,
                                                 title=f"{name} {base['kind']} {base['LX']} x {base['LY']} x {LZ} m, "
                                                       + (f"{len(lamps)} x {lk} on the walls ({'+'.join(where)}), tilt {tilt}" if layout == 'T60' else f"{len(lamps)} x {lk} on the ceiling, straight down"))
                        out.append(s)
    return out


if __name__ == '__main__':
    rooms = random_rooms(['aerolamp'])
    for s in rooms:
        if s['layout'] == 'T60' and s['LZ'] == 2.7:
            print(f"{s['room'][:6]}: {s['kind']:9s} {s['LX']:4.1f} x {s['LY']:4.1f} m, {len(s['seats']):2d} seats, walls {s['wall_layout']:11s} tilt {s['wall_tilt']}, ceiling fixtures {s['n_ceiling']}"
                  + (f", desk at ({s['desk']['x']}, {s['desk']['y']})" if s['kind'] == 'waiting' else ''))
