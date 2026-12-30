"""Tall rooms where most people stay briefly and a few staff are there all day (he asked for these 2026-12-17:
"in places where fixtures are mounted that high people probably spend less time near them also").

Four kinds, four rooms each (fixed seed), ceilings 3.3, 3.6, 4.0 and 4.5 m, fixtures 0.1 m below the ceiling:
  lobby       8-12 x 10-16 m. A reception desk (one or two receptionists), in most rooms a guard standing near the
              entrance, a few waiting seats. Visitors cross between the entrance and an inner door; some stop at the desk.
  shop        8-12 x 10-18 m. One or two tills with standing cashiers, one or two floor staff who walk the shop all day,
              customers who browse for a few minutes and queue at a till.
  restaurant  7-11 x 9-14 m. Tables for 24 to 56, a counter with one person behind it all day, one to three waiters
              walking between tables and the kitchen door, in some rooms a host at the entrance. Patrons sit 25 to 90 min.
  hall        9-13 x 12-18 m. Rows of seats facing a stage, two to four sessions a day, a speaker on the stage, in most
              rooms a technician at a desk at the back all day.
Behaviour is in agents_tall.py; every range is ASSUMED.
Two fixture layouts per room, with the key parts the exposure code expects:
  'T60'   four wall fixtures tilted 60 degrees from straight down, in the corners or at the middle of each wall
  'down'  four or six ceiling fixtures aimed straight down, evenly spaced
The fixtures are NOT placed with the staff posts in mind, so the posts end up near or far by chance; tall_summary.py
sorts the results by that distance.
Four lamp files (two narrow beam, two wide), not all eleven: the rooms are large and the fields slow to build.
Keys look like  tallL02_H36__down__aerolamp  (L lobby, S shop, R restaurant, H hall).
These rooms are NOT in scenarios.SCENARIOS (nothing else needs them): use register() before fields.build or a run.
"""
import numpy as np
from scenarios_random import _wall_lamps, _ceiling_lamps, _r

SEED = 20261220
CEILINGS = (3.3, 3.6, 4.0, 4.5)
N_PER_KIND = 4
LAMPS = ('aerolamp', 'ushio_b1', 'beacon', 'ushio_b1.5')


def _lobby(rng):
    LX, LY = _r(rng.uniform(8, 12)), _r(rng.uniform(10, 16))
    door = (_r(LX * rng.uniform(0.3, 0.7)), 0.15); door2 = (_r(LX * rng.uniform(0.3, 0.7)), _r(LY - 0.15))
    side = int(rng.integers(2)); dx = 1.2 if side == 0 else _r(LX - 1.2); dy = _r(LY * rng.uniform(0.3, 0.7))
    posts = [dict(name='reception desk', x=dx, y=dy, seated=True, gaze=(1 if side == 0 else -1, 0))]
    if rng.random() < 0.6: posts.append(dict(name='guard post', x=_r(float(np.clip(door[0] + rng.choice([-1.5, 1.5]), 0.6, LX - 0.6))), y=1.2, seated=False, gaze=(0, -1)))
    sx = 0.5 if side == 1 else _r(LX - 0.5); y0 = rng.uniform(1.5, LY - 6)
    seats = [dict(x=sx, y=_r(y0 + 0.8 * i), gaze=(1 if side == 1 else -1, 0)) for i in range(int(rng.integers(4, 11)))]
    seats = [s for s in seats if s['y'] < LY - 0.6]
    return dict(LX=LX, LY=LY, kind='lobby', door=door, door2=door2, posts=posts, seats=seats, vent_ach=2.0)


def _shop(rng):
    LX, LY = _r(rng.uniform(8, 12)), _r(rng.uniform(10, 18)); door = (_r(LX * rng.uniform(0.3, 0.7)), 0.15)
    side = int(rng.integers(2)); tx = 1.2 if side == 0 else _r(LX - 1.2)
    posts = [dict(name=f'till {i + 1}', x=tx, y=_r(1.8 + 1.4 * i), seated=False, gaze=(1 if side == 0 else -1, 0)) for i in range(int(rng.integers(1, 3)))]
    spots = [dict(x=_r(rng.uniform(0.8, LX - 0.8)), y=_r(rng.uniform(3.0, LY - 0.8)), name=f'shelf{i}') for i in range(int(rng.integers(12, 21)))]
    return dict(LX=LX, LY=LY, kind='shop', door=door, posts=posts, spots=spots, seats=[], n_floor=int(rng.integers(1, 3)), vent_ach=2.0)


def _restaurant(rng):
    LX, LY = _r(rng.uniform(7, 11)), _r(rng.uniform(9, 14)); door = (_r(LX * rng.uniform(0.3, 0.7)), 0.15); kitchen = (_r(LX - 0.6), _r(LY - 0.15))
    posts = [dict(name='counter', x=_r(LX * rng.uniform(0.25, 0.6)), y=_r(LY - 0.9), seated=False, gaze=(0, -1))]
    if rng.random() < 0.4: posts.append(dict(name='host stand', x=_r(float(np.clip(door[0] + 1.2, 0.6, LX - 0.6))), y=1.0, seated=False, gaze=(0, -1)))
    tables = []; seats = []
    for tx in np.arange(1.4, LX - 1.0, 2.1):
        for ty in np.arange(2.6, LY - 2.4, 2.0):
            n = int(rng.choice([2, 4, 4])); ti = len(tables); tables.append(dict(x=_r(tx), y=_r(ty), seats=[]))
            for dxy in ([(-0.55, 0), (0.55, 0)] if n == 2 else [(-0.55, -0.3), (0.55, -0.3), (-0.55, 0.3), (0.55, 0.3)]):
                tables[ti]['seats'].append(len(seats)); seats.append(dict(x=_r(tx + dxy[0]), y=_r(ty + dxy[1]), gaze=(-1 if dxy[0] > 0 else 1, 0), table=ti))
    return dict(LX=LX, LY=LY, kind='restaurant', door=door, door2=kitchen, posts=posts, seats=seats, tables=tables, n_waiters=int(rng.integers(1, 4)), vent_ach=3.0)


def _hall(rng):
    LX, LY = _r(rng.uniform(9, 13)), _r(rng.uniform(12, 18)); door = (_r(LX - 0.5), 0.15)
    rows = int(rng.integers(5, 9)); per = int(rng.integers(8, 13))
    xs = np.linspace(3.6, LX - 1.6, rows); ys = np.linspace(1.4, LY - 1.4, per)
    seats = [dict(x=_r(x), y=_r(y), gaze=(-1, 0)) for x in xs for y in ys]
    posts = [dict(name='stage', x=1.3, y=_r(LY / 2), seated=False, gaze=(1, 0), zone=(0.6, 2.0, _r(LY * 0.25), _r(LY * 0.75)))]
    if rng.random() < 0.6: posts.append(dict(name='technician desk', x=_r(LX - 0.8), y=_r(LY * rng.uniform(0.35, 0.65)), seated=True, gaze=(-1, 0)))
    return dict(LX=LX, LY=LY, kind='hall', door=door, posts=posts, seats=seats, stage=posts[0]['zone'], vent_ach=3.0)


def tall_rooms(lamp_keys=LAMPS, z_below=0.10):
    rng = np.random.default_rng(SEED); out = []
    for code, make in (('L', _lobby), ('S', _shop), ('R', _restaurant), ('H', _hall)):
        for i in range(N_PER_KIND):
            base = make(rng); name = f'tall{code}{i:02d}'; corners = bool(rng.random() < 0.5); n_c = int(rng.choice([4, 6]))
            where = ('sw', 'ne', 'se', 'nw') if corners else ('w', 'e', 's', 'n')
            for LZ in CEILINGS:
                z = LZ - z_below; room = f'{name}_H{round(LZ * 10)}'
                for layout, lamps in (('T60', _wall_lamps(base['LX'], base['LY'], z, where, 60)), ('down', _ceiling_lamps(base['LX'], base['LY'], z, n_c))):
                    for lk in lamp_keys:
                        s = dict(base); s.update(key=f'{room}__{layout}__{lk}', LZ=LZ, lamps=lamps, lamp_key=lk, room=room, layout=layout,
                                                 wall_layout='+'.join(where), wall_tilt=60, n_ceiling=n_c,
                                                 title=f"{name} {base['kind']} {base['LX']} x {base['LY']} x {LZ} m, {len(lamps)} x {lk} "
                                                       + ('on the walls, tilt 60' if layout == 'T60' else 'on the ceiling, straight down'))
                        out.append(s)
    return out


def register():
    """Add the tall rooms to scenarios.SCENARIOS in this process (fields.py and the exposure code look keys up there)."""
    import scenarios
    rooms = {s['key']: s for s in tall_rooms()}
    scenarios.SCENARIOS.update(rooms)
    return rooms


if __name__ == '__main__':
    for s in tall_rooms(['aerolamp']):
        if s['LZ'] == CEILINGS[0] and s['layout'] == 'T60':
            print(f"{s['room'][:7]} {s['kind']:10s} {s['LX']:4.1f} x {s['LY']:4.1f} m ({s['LX'] * s['LY']:3.0f} m2), {len(s['seats']):3d} seats, posts: "
                  + ', '.join(f"{p['name']} ({p['x']},{p['y']})" for p in s['posts']) + f"; walls {s['wall_layout']}, ceiling fixtures {s['n_ceiling']}")
    print(len(tall_rooms()), 'configurations')
