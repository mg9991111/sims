"""Second generation of rooms, 2026-12-18. He asked, after the parameter audit (README 12-18 10:40): "change the
generators so they're more plausible. Drop the sabre. Double check all the other fixtures".
The first generation (scenarios.py, scenarios_random.py, scenarios_clear.py, scenarios_tall.py, scenarios_health.py) is
left as it was, so its results can still be read. Nothing here is in scenarios.SCENARIOS until register() is called.

What changed against the first generation
  Fixtures
    number      sized to the floor: one per 16 to 33 m2, drawn per floor plan (Aerolamp's own sizing is one per
                250 sq ft, 23 m2). Before, the number was drawn at random (6 to 101 m2 per fixture).
    wall height 0.15 m below the ceiling and never above 3.2 m (his layouts: 8 ft 6 in under 9 ft, 9 ft 9 in under
                10 ft 6 in, 10 ft 6 in in rooms of 13 ft and more). Before: 0.1 m below every ceiling, up to 4.4 m.
                So wall layouts are the same at every ceiling of 3.35 m or more and are run once, at 3.6 m.
    ceiling     fixtures stay 0.1 m below the ceiling at every height.
    lamp files  each only in a mounting it is made for (Illuminate's defaults, guv-calcs lamp_configs.py, and the
                makers' own pages; see README):
                  wall     aerolamp, beacon, nukit_lantern, uvpro222_b1, uvpro222_b2, ushio_b1, ushio_b1.5
                  ceiling  lumenizer_zone, visium, ushio_b1, ushio_b1.5 (the Ushio modules are what sits inside most
                           ceiling downlights, Visium included)
                Dropped: sterilray (GermBuster Sabre: a handheld wand, and 11% of its output is at 230 to 280 nm) and
                nukit_torch (a battery torch). Ushio modules on a wall are tilted 45 degrees at most (Illuminate's limit).
    wall tilt   60 degrees from straight down in three plans of five, 45 or 75 in the others (was a third each).
    positions   corners first in two plans of three (his practice), wall midpoints first in the others (Illuminate's
                default for the Aerolamp); then the remaining wall spots as the number grows. Still placed WITHOUT
                regard to where people are.
  Rooms
    office      desks in face-to-face rows, one per 7 to 12 m2 of floor (was 8 to 16 desks whatever the size);
                printer, coffee and the like at fixed spots, mostly by a wall or in a corner.
    classroom   20 to 32 desks in rows, all of them listed (no extra chairs at random spots); the teacher's desk is
                part of the room and can be on either side.
    waiting     16 to 55 m2 with a chair per 1.6 to 2.6 m2 (was 20 to 80 m2 with 8 to 14 chairs): chairs 0.6 m apart
                in unbroken rows along the walls (and down the middle of a wide room), none in the same place; the
                desk at the back wall or a side wall; the second receptionist's seat (1.2 m beside) is part of the room.
    lobby       the second receptionist's seat is part of the room; the guard has a 2 m area, not a point.
    shop        the cashier works within 0.4 m of the till.
    restaurant  35 to 108 m2 at 1.3 to 2.5 m2 a seat (was 63 to 154 m2, and 1.7 to 2.5 m2 a seat in rooms all over
                95 m2; he called one "kind of a huge restaurant"); the counter is a line 2 to 4 m long that its staff
                work along; the host stand is used at peak times; one waiter per 20 seats.
    hall        72 to 154 m2 with chairs in rows at 1.3 to 1.8 m2 a seat (was 108 to 234 m2 at 2.4 to 3.6).
    exam        three desk arrangements, and the wall fixture goes in any corner (before: one arrangement, with the
                desk always 1.1 m from a fixture). Half the rooms are the kind where the clinician comes in for the
                appointment and leaves (US), half where the clinician sits there all day (UK).
    ward, dental, infusion   as before, with the people changed (people2.py).
  Day
    each kind of room has its own opening hours ('day_h', 9 to 12 hours); people keep their own hours inside them
    (people2.py). The exposure limit is still per eight hours; run2.py records both the whole day's dose and the
    worst eight hours in a row.

Every all-day place is listed by all_day_places(), from the same fields people2.py uses.
Keys look like  v2o03_H27__wall__aerolamp  (o office, c classroom, w waiting, L lobby, S shop, R restaurant, H hall,
E exam, W ward, D dental, I infusion). This module must not import scenarios.py at import time.
"""
import math
import numpy as np

SEED = 20261222
WALL_DROP, WALL_MAX_Z, CEIL_DROP, INSET = 0.15, 3.2, 0.10, 0.10
WALL_LAMPS = ('aerolamp', 'beacon', 'nukit_lantern', 'uvpro222_b1', 'uvpro222_b2', 'ushio_b1', 'ushio_b1.5')
CEIL_LAMPS = ('lumenizer_zone', 'visium', 'ushio_b1', 'ushio_b1.5')
MAX_TILT = {'ushio_b1': 45, 'ushio_b1.5': 45}
AREA_PER_FIXTURE = (16.0, 33.0)
CEILINGS = dict(office=(2.4, 2.7, 3.0, 3.3, 3.6), classroom=(2.4, 2.7, 3.0, 3.3, 3.6), waiting=(2.4, 2.7, 3.0, 3.3, 3.6),
                lobby=(3.3, 3.6, 4.0, 4.5), shop=(3.3, 3.6, 4.0, 4.5), restaurant=(3.3, 3.6, 4.0, 4.5), hall=(3.3, 3.6, 4.0, 4.5),
                exam=(2.4, 2.7, 3.0, 3.3), ward=(2.4, 2.7, 3.0, 3.3), dental=(2.4, 2.7, 3.0, 3.3), infusion=(2.4, 2.7, 3.0, 3.3))
N_PLANS = dict(office=12, classroom=12, waiting=12, lobby=6, shop=6, restaurant=6, hall=6, exam=6, ward=6, dental=6, infusion=6)
CODE = dict(office='o', classroom='c', waiting='w', lobby='L', shop='S', restaurant='R', hall='H', exam='E', ward='W', dental='D', infusion='I')
DAY_H = dict(office=10, classroom=9, waiting=9, lobby=12, shop=10, restaurant=10, hall=9, exam=9, ward=12, dental=9, infusion=10)


def _r(v): return round(float(v), 2)


def _r1(v): return round(float(v), 1)          # room sizes on the 0.1 m grid the fields are calculated on


# ------------------------------------------------------------------ fixtures
def wall_order(LX, LY, corners_first, rng):
    """Up to twelve wall spots in the order they are used: (name, x, y, ux, uy), u = where the fixture faces along the floor."""
    I = INSET
    def corner(n, x, y):
        tx, ty = LX - x, LY - y; d = math.hypot(tx - x, ty - y); return (n, x, y, (tx - x) / d, (ty - y) / d)
    cs = dict(sw=corner('sw', I, I), ne=corner('ne', LX - I, LY - I), se=corner('se', LX - I, I), nw=corner('nw', I, LY - I))
    diag = [('sw', 'ne'), ('se', 'nw')][int(rng.integers(2))]; diag = diag[::-1] if rng.random() < 0.5 else diag
    corners = [cs[diag[0]], cs[diag[1]]] + [cs[n] for n in ('sw', 'ne', 'se', 'nw') if n not in diag]
    w, e, s, n = ('w', I, LY / 2, 1.0, 0.0), ('e', LX - I, LY / 2, -1.0, 0.0), ('s', LX / 2, I, 0.0, 1.0), ('n', LX / 2, LY - I, 0.0, -1.0)
    if LY >= LX:                                       # long walls are west and east
        long_m, short_m = [w, e], [s, n]
        quarters = [('w1', I, LY / 4, 1.0, 0.0), ('e3', LX - I, 3 * LY / 4, -1.0, 0.0), ('e1', LX - I, LY / 4, -1.0, 0.0), ('w3', I, 3 * LY / 4, 1.0, 0.0)]
    else:
        long_m, short_m = [s, n], [w, e]
        quarters = [('s1', LX / 4, I, 0.0, 1.0), ('n3', 3 * LX / 4, LY - I, 0.0, -1.0), ('n1', LX / 4, LY - I, 0.0, -1.0), ('s3', 3 * LX / 4, I, 0.0, 1.0)]
    if rng.random() < 0.5: long_m, short_m = long_m[::-1], short_m[::-1]
    return corners + long_m + short_m + quarters if corners_first else short_m + long_m + corners + quarters


def wall_lamps(order, n, z, tilt):
    t = math.radians(tilt)
    return [dict(name=nm, x=_r(x), y=_r(y), z=z, aimx=x + ux * math.sin(t), aimy=y + uy * math.sin(t), aimz=z - math.cos(t)) for nm, x, y, ux, uy in order[:n]]


def ceiling_lamps(LX, LY, n, z):
    """About n fixtures on an even grid (a across the short side, b along the long one; a x b can be one or two more than n)."""
    short, long_ = min(LX, LY), max(LX, LY); a = max(1, round(math.sqrt(n * short / long_))); b = math.ceil(n / a)
    na, nb = (a, b) if LY >= LX else (b, a)
    return [dict(name=f'c{i * nb + j}', x=_r(LX * (i + 0.5) / na), y=_r(LY * (j + 0.5) / nb), z=z, aimx=_r(LX * (i + 0.5) / na), aimy=_r(LY * (j + 0.5) / nb), aimz=z - 1.0)
            for i in range(na) for j in range(nb)]


# ------------------------------------------------------------------ rooms
def _spots(LX, LY, rng, names, keep_from, gap=0.9):
    """Fixed places where people stand (printer, coffee ...): a corner area, along a wall, or the open floor."""
    out = []; K = np.array(keep_from) if len(keep_from) else np.zeros((0, 2))
    for nm in names:
        for _ in range(200):
            u = rng.random()
            if u < 0.35: p = (rng.choice([rng.uniform(0.6, 1.5), LX - rng.uniform(0.6, 1.5)]), rng.choice([rng.uniform(0.6, 1.5), LY - rng.uniform(0.6, 1.5)]))
            elif u < 0.8:
                w = int(rng.integers(4)); d = rng.uniform(0.6, 0.9)
                p = (d if w == 0 else LX - d if w == 1 else rng.uniform(0.8, LX - 0.8), rng.uniform(0.8, LY - 0.8) if w < 2 else d if w == 2 else LY - d)
            else: p = (rng.uniform(1.0, LX - 1.0), rng.uniform(1.0, LY - 1.0))
            pts = np.vstack([K, np.array([[s['x'], s['y']] for s in out]).reshape(-1, 2)])
            if len(pts) == 0 or float(np.hypot(pts[:, 0] - p[0], pts[:, 1] - p[1]).min()) >= gap: out.append(dict(x=_r(p[0]), y=_r(p[1]), name=nm)); break
    return out


def _office(rng):
    LX, LY = _r1(rng.uniform(5, 12)), _r1(rng.uniform(6, 16)); nb = max(1, int((LX - 3.8) // 4.0) + 1); x0 = (LX - 4.0 * (nb - 1)) / 2
    cand = [(x0 + 4.0 * b + sx * 0.8, y, (-sx, 0)) for b in range(nb) for sx in (-1, 1) for y in np.arange(1.8, LY - 1.79, 1.6)]
    n = int(np.clip(round(LX * LY / rng.uniform(7, 12)), 2, len(cand))); i0 = int(rng.integers(len(cand))); pick = sorted((i0 + i) % len(cand) for i in range(n))     # desks side by side, not scattered
    seats = [dict(x=_r(cand[i][0]), y=_r(cand[i][1]), gaze=cand[i][2]) for i in pick]
    spots = _spots(LX, LY, rng, ['printer', 'coffee', 'window', 'board'][:int(rng.integers(2, 5))], [(s['x'], s['y']) for s in seats])
    return dict(LX=LX, LY=LY, kind='office', seats=seats, spots=spots, door=(_r(rng.uniform(1.0, LX - 1.0)), 0.15), vent_ach=2.0)


def _classroom(rng):
    LX, LY = _r1(rng.uniform(7, 10.5)), _r1(rng.uniform(6, 9)); ncol = int((LY - 2.2) // 1.1) + 1; target = int(rng.integers(20, 33))
    grid = [(x, y) for x in np.arange(2.8, LX - 0.89, 1.1) for y in np.linspace(1.1, LY - 1.1, ncol)][:target]
    side = int(rng.integers(2)); tdesk = dict(x=1.0, y=1.3 if side == 0 else _r(LY - 1.3), gaze=(1, 0))
    return dict(LX=LX, LY=LY, kind='classroom', seats=[dict(x=_r(x), y=_r(y), gaze=(-1, 0)) for x, y in grid], teacher_desk=tdesk,
                teacher_zone=(0.6, 1.9, 1.0, _r(LY - 1.0)), door=(_r(rng.uniform(0.5, 1.5)), _r(LY - 0.15) if side == 0 else 0.15), vent_ach=3.0)


def _waiting(rng):
    """16 to 55 m2 with one chair per 1.6 to 2.6 m2 of floor where the walls allow it (VA space planning: 16 sq ft, 1.5 m2,
    a seat, 25 for an accessible one; that is the seating area alone, without the desk and the way in)."""
    LX, LY = _r1(rng.uniform(3.5, 6.5)), _r1(rng.uniform(4.5, 8.5)); door = (_r(LX / 2), 0.15)
    if rng.random() < 0.6:
        dx = rng.uniform(1.2, LX - 1.2); desk = dict(x=_r(dx), y=_r(LY - 0.9), gaze=(0, -1)); desk2 = dict(x=_r(dx + 1.2 if dx + 1.2 <= LX - 0.6 else dx - 1.2), y=_r(LY - 0.9), gaze=(0, -1))
    else:
        left = rng.random() < 0.5; dy = LY - rng.uniform(1.3, 2.0); gz = (1, 0) if left else (-1, 0)
        desk = dict(x=0.9 if left else _r(LX - 0.9), y=_r(dy), gaze=gz); desk2 = dict(x=desk['x'], y=_r(dy - 1.2), gaze=gz)
    clear = lambda x, y: min(math.hypot(x - d['x'], y - d['y']) for d in (desk, desk2)) >= 1.4
    ys = np.arange(0.9, LY - 1.99, 0.6); lines = [[(0.45, y, (1, 0)) for y in ys], [(LX - 0.45, y, (-1, 0)) for y in ys]]                 # chairs along the side walls
    if LX >= 5.2: lines += [[(LX / 2 - 0.3, y, (-1, 0)) for y in ys[2:]], [(LX / 2 + 0.3, y, (1, 0)) for y in ys[2:]]]                   # and back to back down the middle of a wide room
    lines.append([(x, 0.45, (0, 1)) for x in np.arange(1.05, LX - 1.04, 0.6) if abs(x - door[0]) >= 0.9])                              # and along the wall by the door
    lines = [[p for p in ln if clear(p[0], p[1])] for ln in lines]; lines = sorted([ln for ln in lines if ln], key=len)          # short rows first, so the long ones take up what is left
    n = int(np.clip(round(LX * LY / rng.uniform(1.6, 2.6)), 4, sum(len(ln) for ln in lines))); cand = []; left_ = n
    for i, ln in enumerate(lines):                                     # chairs in unbroken rows, shared out over the walls
        m = min(len(ln), math.ceil(left_ / (len(lines) - i))); a = int(rng.integers(0, len(ln) - m + 1)); cand += ln[a:a + m]; left_ -= m
    return dict(LX=LX, LY=LY, kind='waiting', seats=[dict(x=_r(x), y=_r(y), gaze=g) for x, y, g in cand], desk=desk, desk2=desk2, door=door, vent_ach=2.0)


def _lobby(rng):
    LX, LY = _r1(rng.uniform(8, 12)), _r1(rng.uniform(10, 16))
    door = (_r(LX * rng.uniform(0.3, 0.7)), 0.15); door2 = (_r(LX * rng.uniform(0.3, 0.7)), _r(LY - 0.15))
    side = int(rng.integers(2)); dx = 1.2 if side == 0 else _r(LX - 1.2); dy = _r(LY * rng.uniform(0.3, 0.7)); gz = (1 if side == 0 else -1, 0)
    desk = dict(name='reception desk', x=dx, y=dy, seated=True, gaze=gz); desk2 = dict(name='reception desk, second seat', x=dx, y=_r(dy - 1.2), seated=True, gaze=gz)
    guard = dict(name='guard post', x=_r(float(np.clip(door[0] + rng.choice([-1.5, 1.5]), 0.8, LX - 0.8))), y=1.4, seated=False, gaze=(0, -1), radius=2.0) if rng.random() < 0.6 else None
    sx = 0.5 if side == 1 else _r(LX - 0.5); y0 = rng.uniform(1.5, LY - 6)
    seats = [dict(x=sx, y=_r(y0 + 0.6 * i), gaze=(1 if side == 1 else -1, 0)) for i in range(int(rng.integers(4, 11)))]
    return dict(LX=LX, LY=LY, kind='lobby', door=door, door2=door2, desk=desk, desk2=desk2, guard=guard, seats=[s for s in seats if s['y'] < LY - 0.6], vent_ach=2.0)


def _shop(rng):
    LX, LY = _r1(rng.uniform(8, 12)), _r1(rng.uniform(10, 18)); door = (_r(LX * rng.uniform(0.3, 0.7)), 0.15)
    side = int(rng.integers(2)); tx = 1.2 if side == 0 else _r(LX - 1.2)
    tills = [dict(name=f'till {i + 1}', x=tx, y=_r(1.8 + 1.4 * i), seated=False, gaze=(1 if side == 0 else -1, 0), radius=0.4) for i in range(int(rng.integers(1, 3)))]
    spots_random = [dict(x=_r(rng.uniform(0.8, LX - 0.8)), y=_r(rng.uniform(3.0, LY - 0.8)), name=f'shelf{i}') for i in range(int(rng.integers(12, 21)))]
    n_floor = int(rng.integers(1, 3))
    # Shelving in aisles (12-18 15:00). The first full run stood shop staff and customers at the 12 to 20 random points
    # above; in v2S00 nine of thirteen happened to lie in the beams and gave the only exception to the clearance rule.
    # A shop has shelves in rows. The random points are still drawn, so the room, the tills, the staff count and the
    # fixtures of every shop are exactly as in the first run and only where people stand has changed.
    # Shelf units 0.9 m wide back to back in runs along the room, wall shelves 0.45 m deep on both sides and the back,
    # aisles of 1.3 m or more; a place to stand at every 1.2 m shelf section, in the back aisle and at each run's front end.
    W, D = 0.9, 0.45; y0, y1 = 4.4, _r(LY - 1.7); g = max(1, int((LX - 2 * D - 1.3) // (W + 1.3))); aisle = (LX - 2 * D - W * g) / (g + 1)
    shelving = [(_r(D + aisle * (i + 1) + W * i), y0, W, _r(y1 - y0)) for i in range(g)] + [(0.0, y0, D, _r(LY - y0)), (_r(LX - D), y0, D, _r(LY - y0)), (D, _r(LY - D), _r(LX - 2 * D), D)]
    pts = [(D + aisle * (j + 0.5) + W * j, y) for j in range(g + 1) for y in np.arange(y0 + 0.6, y1 - 0.59, 1.2)]                   # in the aisles
    pts += [(x, (y1 + LY - D) / 2) for x in np.arange(D + 0.8, LX - D - 0.79, 1.2)]                                                # the back aisle
    pts += [(D + aisle * (i + 1) + W * (i + 0.5), y0 - 0.6) for i in range(g)]                                                      # the front end of each run
    spots = [dict(x=_r(x), y=_r(y), name=f'shelf{i}') for i, (x, y) in enumerate(pts)]
    return dict(LX=LX, LY=LY, kind='shop', door=door, tills=tills, spots=spots, spots_random=spots_random, shelving=shelving, aisle_m=_r(aisle), seats=[], n_floor=n_floor, vent_ach=2.0)


def _restaurant(rng):
    """A dining room of 35 to 108 m2 (he found the first set, 96 to 126 m2 for 38 to 74 seats, "kind of huge", 12-18 11:16).
    Tables 2.05 m apart one way (0.45 m between chair backs) and 1.55 m the other; the room as a whole comes to
    1.3 to 2.5 m2 a seat with the way in and the counter (planning figures: 12 to 15 sq ft, 1.1 to 1.4 m2, a seat for
    full service, 18 to 20 for fine dining; the building code's 15 net sq ft a person at tables and chairs)."""
    LX, LY = _r1(rng.uniform(5, 9)), _r1(rng.uniform(7, 12)); door = (_r(LX * rng.uniform(0.3, 0.7)), 0.15); kitchen = (_r(LX - 0.6), _r(LY - 0.15))
    half = rng.uniform(1.0, min(2.0, (LX - 1.8) / 2)); cx = float(np.clip(LX * rng.uniform(0.25, 0.6), half + 0.4, LX - half - 1.2))
    counter = dict(name='counter', x0=_r(cx - half), x1=_r(cx + half), y=_r(LY - 0.9), seated=False, gaze=(0, -1))
    host = dict(name='host stand', x=_r(float(np.clip(door[0] + 1.2, 0.8, LX - 0.8))), y=1.0, seated=False, gaze=(0, -1), radius=0.5) if rng.random() < 0.4 else None
    tables = []; seats = []; nc = int((LX - 1.8) // 2.05) + 1; nr = int((LY - 4.0) // 1.55) + 1; x0 = (LX - 2.05 * (nc - 1)) / 2
    for tx in x0 + 2.05 * np.arange(nc):
        for ty in 1.9 + 1.55 * np.arange(nr):
            n = int(rng.choice([2, 4, 4, 4])); ti = len(tables); tables.append(dict(x=_r(tx), y=_r(ty), seats=[]))
            for dxy in ([(-0.55, 0), (0.55, 0)] if n == 2 else [(-0.55, -0.3), (0.55, -0.3), (-0.55, 0.3), (0.55, 0.3)]):
                tables[ti]['seats'].append(len(seats)); seats.append(dict(x=_r(tx + dxy[0]), y=_r(ty + dxy[1]), gaze=(-1 if dxy[0] > 0 else 1, 0), table=ti))
    return dict(LX=LX, LY=LY, kind='restaurant', door=door, door2=kitchen, counter=counter, host=host, seats=seats, tables=tables,
                n_waiters=int(np.clip(round(len(seats) / 20), 1, 4)), vent_ach=3.0)


def _hall(rng):
    """A meeting or lecture hall of 72 to 154 m2 with chairs in rows 0.95 m apart, 0.55 m a chair, a middle aisle, 120 seats
    at most: 1.3 to 1.8 m2 a seat with the stage (the building code allows 7 net sq ft, 0.65 m2, a person on chairs alone)."""
    LX, LY = _r1(rng.uniform(8, 11)), _r1(rng.uniform(9, 14)); door = (_r(LX - 0.5), 0.15)
    ys = [y for y in np.arange(1.2, LY - 1.19, 0.55) if abs(y - LY / 2) >= 0.6]; seats = [dict(x=_r(x), y=_r(y), gaze=(-1, 0)) for x in np.arange(3.4, LX - 1.99, 0.95) for y in ys][:120]
    tech = dict(name='technician desk', x=_r(LX - 0.8), y=_r(LY * rng.uniform(0.35, 0.65)), seated=True, gaze=(-1, 0)) if rng.random() < 0.6 else None
    return dict(LX=LX, LY=LY, kind='hall', door=door, seats=seats, stage=(0.6, 2.0, _r(LY * 0.25), _r(LY * 0.75)), tech=tech, vent_ach=3.0)


def _exam(rng):
    LX, LY = _r1(rng.uniform(3.2, 4.2)), _r1(rng.uniform(3.6, 5.0)); v = int(rng.integers(3)); cx = _r(max(LX - 1.9, 1.85))       # the couch (0.65 m wide) lies along the left wall; the patient's chair is by the desk
    if v == 0:      # desk in the far right corner, the head of the couch at the far wall
        desk = dict(x=_r(LX - 0.8), y=_r(LY - 1.0), gaze=(-1, 0)); chair = dict(x=cx, y=_r(LY - 1.0), gaze=(1, 0)); chair2 = dict(x=cx, y=_r(LY - 1.9), gaze=(1, 0))
        couch = dict(x=0.6, y=_r(LY - 0.9), along=-1, stand=(1.25, _r(LY - 1.6))); door = (0.15, 0.6)
    elif v == 1:    # the same, mirrored: desk in the near right corner, door at the far left
        desk = dict(x=_r(LX - 0.8), y=1.0, gaze=(-1, 0)); chair = dict(x=cx, y=1.0, gaze=(1, 0)); chair2 = dict(x=cx, y=1.9, gaze=(1, 0))
        couch = dict(x=0.6, y=0.9, along=1, stand=(1.25, 1.6)); door = (0.15, _r(LY - 0.6))
    else:           # desk at the middle of the right wall, door in the near wall
        desk = dict(x=_r(LX - 0.8), y=_r(LY / 2), gaze=(-1, 0)); chair = dict(x=cx, y=_r(LY / 2), gaze=(1, 0)); chair2 = dict(x=cx, y=_r(LY / 2 + 0.9), gaze=(1, 0))
        couch = dict(x=0.6, y=_r(LY - 0.9), along=-1, stand=(1.25, _r(LY - 1.6))); door = (_r(LX / 2), 0.15)
    return dict(LX=LX, LY=LY, kind='exam', door=door, desk=desk, chair=chair, chair2=chair2, couch=couch, seats=[chair, chair2], clinician_stays=bool(rng.random() < 0.5), vent_ach=3.0)


def _ward(rng):
    LX, LY = _r1(rng.uniform(6.0, 8.0)), _r1(rng.uniform(7.0, 10.0)); door = (_r(LX / 2), 0.15); per = int(rng.choice([2, 3])); beds = []
    for side in (0, 1):
        for j in range(per):
            y = _r(1.6 + (LY - 2.6) * (j + 0.5) / per); hx = 0.5 if side == 0 else _r(LX - 0.5); s = 1 if side == 0 else -1
            beds.append(dict(x=hx, y=y, gaze=(s, 0), chair=dict(x=_r(hx + s * 0.6), y=_r(y + 0.9), gaze=(0, -1)), side=(_r(hx + s * 0.5), _r(y - 0.7))))
    desk = dict(name='staff desk', x=_r(LX / 2), y=_r(LY - 0.8), seated=True, gaze=(0, -1)) if rng.random() < 0.5 else None
    return dict(LX=LX, LY=LY, kind='ward', door=door, desk=desk, beds=beds, seats=[b['chair'] for b in beds], vent_ach=4.0)


def _bays(rng, kind):
    LX, LY = _r1(rng.uniform(6.5, 8.5)), _r1(rng.uniform(7.0, 12.0)); door = (_r(LX / 2), 0.15); chairs = []
    per = int(np.clip(round((LY - 3.0) / rng.uniform(2.2, 2.9)), 2, 5))            # a chair every 2.2 to 2.9 m along each side: 9 to 16 m2 of floor a chair (was 11 to 22)
    for side in (0, 1):
        for j in range(per):
            y = _r(1.8 + (LY - 3.0) * (j + 0.5) / per); hx = 1.0 if side == 0 else _r(LX - 1.0); s = 1 if side == 0 else -1
            chairs.append(dict(x=hx, y=y, gaze=(s, 0), clinician=(_r(hx + s * 0.1), _r(y - 0.6)), assistant=(_r(hx + s * 0.1), _r(y + 0.6))))
    desk = dict(name='nurses desk', x=_r(LX / 2), y=_r(LY - 0.8), seated=True, gaze=(0, -1)) if kind == 'infusion' else None
    return dict(LX=LX, LY=LY, kind=kind, door=door, desk=desk, chairs=chairs, seats=[], vent_ach=4.0)


MAKE = dict(office=_office, classroom=_classroom, waiting=_waiting, lobby=_lobby, shop=_shop, restaurant=_restaurant, hall=_hall, exam=_exam, ward=_ward,
            dental=lambda rng: _bays(rng, 'dental'), infusion=lambda rng: _bays(rng, 'infusion'))


def all_day_places(s):
    """Every place where somebody can be for most of a day: (x, y, how) with how = 'seat', 'stand' or 'lie'.
    Taken from the same fields people2.py uses. Areas (guard, counter, stage, teacher's zone) are given as points 0.25 m apart."""
    k = s['kind']; P = []
    def area(x0, x1, y0, y1, how): return [(float(x), float(y), how) for x in np.arange(x0, x1 + 1e-6, 0.25) for y in np.arange(y0, y1 + 1e-6, 0.25)]
    if k == 'office': P += [(q['x'], q['y'], 'seat') for q in s['seats']]
    elif k == 'classroom': P += [(q['x'], q['y'], 'seat') for q in s['seats']] + [(s['teacher_desk']['x'], s['teacher_desk']['y'], 'seat')] + area(*s['teacher_zone'], 'stand')
    elif k == 'waiting': P += [(s['desk']['x'], s['desk']['y'], 'seat'), (s['desk2']['x'], s['desk2']['y'], 'seat')]
    elif k == 'lobby':
        P += [(s['desk']['x'], s['desk']['y'], 'seat'), (s['desk2']['x'], s['desk2']['y'], 'seat')]
        if s['guard']:
            g = s['guard']; P += [p for p in area(g['x'] - g['radius'], g['x'] + g['radius'], g['y'] - g['radius'], g['y'] + g['radius'], 'stand')
                                  if math.hypot(p[0] - g['x'], p[1] - g['y']) <= g['radius'] and 0.2 <= p[0] <= s['LX'] - 0.2 and 0.2 <= p[1] <= s['LY'] - 0.2]
    elif k == 'shop': P += [(t['x'], t['y'], 'stand') for t in s['tills']]
    elif k == 'restaurant':
        c = s['counter']; P += area(c['x0'], c['x1'], c['y'], c['y'], 'stand')
        if s['host']: P.append((s['host']['x'], s['host']['y'], 'stand'))
    elif k == 'hall':
        P += area(*s['stage'], 'stand')
        if s['tech']: P.append((s['tech']['x'], s['tech']['y'], 'seat'))
    elif k == 'exam':
        if s['clinician_stays']: P.append((s['desk']['x'], s['desk']['y'], 'seat'))
    elif k == 'ward':
        P += [(b['x'], b['y'], 'lie') for b in s['beds']] + [(b['chair']['x'], b['chair']['y'], 'seat') for b in s['beds']]
        if s['desk']: P.append((s['desk']['x'], s['desk']['y'], 'seat'))
    elif k == 'dental': P += [(c['clinician'][0], c['clinician'][1], 'seat') for c in s['chairs']] + [(c['assistant'][0], c['assistant'][1], 'seat') for c in s['chairs']]
    elif k == 'infusion': P += [(c['x'], c['y'], 'lie') for c in s['chairs']] + [(s['desk']['x'], s['desk']['y'], 'seat')]
    return P


def plans(seed=SEED):
    """One dict per floor plan, with its fixture positions decided but no ceiling height or lamp file yet."""
    out = []
    for ki, (kind, n) in enumerate(N_PLANS.items()):
        for i in range(n):
            rng = np.random.default_rng([seed, ki, i])        # every floor plan has its own random stream, so changing one kind of room leaves the others as they were
            base = MAKE[kind](rng); area = base['LX'] * base['LY']; per = float(np.exp(rng.uniform(math.log(AREA_PER_FIXTURE[0]), math.log(AREA_PER_FIXTURE[1]))))
            nfix = min(12, max(1, round(area / per))); corners_first = bool(rng.random() < 2 / 3); tilt = int(rng.choice([60, 60, 60, 45, 75]))
            base.update(plan=f'v2{CODE[kind]}{i:02d}', day_h=DAY_H[kind], n_fix=nfix, m2_per_fixture=round(area / nfix, 1), wall_tilt=tilt, corners_first=corners_first,
                        wall_spots=wall_order(base['LX'], base['LY'], corners_first, rng))
            out.append(base)
    return out


def rooms(seed=SEED):
    """Every configuration: floor plan x ceiling x mounting x lamp file."""
    out = []
    for base in plans(seed):
        for LZ in CEILINGS[base['kind']]:
            zw = round(min(LZ - WALL_DROP, WALL_MAX_Z), 2); zc = round(LZ - CEIL_DROP, 2); room = f"{base['plan']}_H{round(LZ * 10)}"
            for layout, lamp_keys in (('wall', WALL_LAMPS), ('ceiling', CEIL_LAMPS)):
                if layout == 'wall' and LZ > 3.65: continue                # wall fixtures stay at 3.2 m: same as the 3.6 m room
                for lk in lamp_keys:
                    tilt = min(base['wall_tilt'], MAX_TILT.get(lk, 90))
                    lamps = wall_lamps(base['wall_spots'], base['n_fix'], zw, tilt) if layout == 'wall' else ceiling_lamps(base['LX'], base['LY'], base['n_fix'], zc)
                    s = dict(base); s.update(key=f'{room}__{layout}__{lk}', LZ=LZ, lamps=lamps, lamp_key=lk, room=room, layout=layout, fix_z=zw if layout == 'wall' else zc, tilt=tilt if layout == 'wall' else 0,
                                             title=f"{base['plan']} {base['kind']} {base['LX']} x {base['LY']} x {LZ} m, {len(lamps)} x {lk} "
                                                   + (f"on the walls at {zw} m, tilt {tilt}" if layout == 'wall' else f"on the ceiling at {zc} m, straight down"))
                    out.append(s)
    return out


def register():
    """Add these rooms to scenarios.SCENARIOS in this process (fields.py looks keys up there)."""
    import scenarios
    R = {s['key']: s for s in rooms()}
    scenarios.SCENARIOS.update(R)
    return R


if __name__ == '__main__':
    from collections import Counter
    P = plans(); R = rooms()
    for b in P:
        extra = (f"{len(b['seats'])} seats" if b['seats'] else '') + (f", {len(b.get('beds', []))} beds" if b['kind'] == 'ward' else '') + (f", {len(b.get('chairs', []))} chairs" if 'chairs' in b else '')
        nc = len(ceiling_lamps(b['LX'], b['LY'], b['n_fix'], 2.6))
        print(f"{b['plan']} {b['kind']:10s} {b['LX']:5.2f} x {b['LY']:5.2f} m ({b['LX'] * b['LY']:4.0f} m2) {extra:22s} | fixtures {b['n_fix']} on the walls ({'corners' if b['corners_first'] else 'walls'} first, tilt {b['wall_tilt']}), "
              f"{nc} on the ceiling, {b['m2_per_fixture']} m2 each | {len(all_day_places(b))} all-day places | open {b['day_h']} h")
    print(len(P), 'floor plans;', len(R), 'configurations;', dict(Counter(s['layout'] for s in R)), '; room-height-mounting groups', len({(s['room'], s['layout']) for s in R}))
