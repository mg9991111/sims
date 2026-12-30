"""Rooms, lamp layouts and occupancy patterns for the radar / ICNIRP study.

Units: metres, seconds. Lamp TILT uses the lamp-screen convention (0 = straight down, 90 = level).
"""
import math

LAMP_Z_BELOW_CEILING = 0.10   # lamp centre this far under the ceiling
WALL_INSET = 0.10


def corner_lamps(LX, LY, LZ, corners, tilt_deg):
    """Lamps in the named corners, each aimed along the floor diagonal at `tilt_deg` from straight down."""
    out = []
    pos = {'sw': (WALL_INSET, WALL_INSET), 'se': (LX - WALL_INSET, WALL_INSET),
           'nw': (WALL_INSET, LY - WALL_INSET), 'ne': (LX - WALL_INSET, LY - WALL_INSET)}
    z = LZ - LAMP_Z_BELOW_CEILING
    for c in corners:
        x, y = pos[c]
        tx, ty = LX - x, LY - y                      # opposite corner
        d = math.hypot(tx - x, ty - y)
        ux, uy = (tx - x) / d, (ty - y) / d
        t = math.radians(tilt_deg)
        out.append(dict(name=c, x=x, y=y, z=z,
                        aimx=x + ux * math.sin(t), aimy=y + uy * math.sin(t), aimz=z - math.cos(t)))
    return out


# A diffused lamp to stand in for Aerolamp's own diffuser (not the same optics): guv-calcs' file for Ushio's diffused
# B1.5 module as OSLUV measured it (peak 15.2 mW/sr), scaled x1.65 to a 25 mW/sr peak, the top of the diffused target.
DIFFUSED = dict(lamp_key='ushio_b1.5', lamp_scale=1.65)


def _lampopts(d, lamp):
    if lamp:
        d.update(lamp); d['key'] += '_dif'; d['title'] += ' (diffused stand-in)'
    return d


def _office(n_lamps, tilt, LZ=2.7, lamp=None):
    return _lampopts(_office0(n_lamps, tilt, LZ), lamp)


def _office0(n_lamps, tilt, LZ=2.7):
    LX, LY = 6.0, 10.0
    corners = ['sw', 'ne', 'se', 'nw'][:n_lamps]
    # eight desks in two rows of four, people face each other across a central aisle running along y
    seats = []
    for i, y in enumerate([1.6, 3.9, 6.2, 8.5]):
        seats.append(dict(x=1.3, y=y, gaze=(1, 0)))     # west row faces east (monitor between them and the aisle)
        seats.append(dict(x=4.7, y=y, gaze=(-1, 0)))    # east row faces west
    return dict(
        key=f'office_{n_lamps}L_T{tilt}' + ('' if LZ == 2.7 else f'_H{int(LZ * 10)}'),
        title=f'Open office 6 x 10 x {LZ} m, 8 desks, {n_lamps} Aerolamps at TILT {tilt}',
        LX=LX, LY=LY, LZ=LZ, lamps=corner_lamps(LX, LY, LZ, corners, tilt),
        kind='office', seats=seats, door=(3.0, 0.15),
        spots=[dict(x=5.3, y=0.9, name='printer'), dict(x=0.8, y=9.3, name='coffee'), dict(x=3.0, y=5.0, name='aisle')],
        vent_ach=2.0)


def _classroom(tilt=60, LZ=2.7):
    LX, LY = 9.0, 7.0
    seats = [dict(x=x, y=y, gaze=(-1, 0)) for x in (2.6, 3.8, 5.0, 6.2, 7.4, 8.4) for y in (1.2, 2.7, 4.3, 5.8)]
    return dict(
        key=f'classroom_4L_T{tilt}' + ('' if LZ == 2.7 else f'_H{round(LZ * 10)}'), title=f'Classroom 9 x 7 x {LZ} m, 24 students + teacher, 4 Aerolamps at TILT {tilt}',
        LX=LX, LY=LY, LZ=LZ, lamps=corner_lamps(LX, LY, LZ, ['sw', 'ne', 'se', 'nw'], tilt),
        kind='classroom', seats=seats, door=(0.15, 6.5), teacher_zone=(0.6, 1.6, 1.0, 6.0), vent_ach=3.0)


def _waiting(tilt=60, LZ=2.7):
    LX, LY = 5.0, 8.0
    seats = [dict(x=0.5, y=y, gaze=(1, 0)) for y in (1.5, 2.3, 3.1, 3.9, 4.7, 5.5)] + \
            [dict(x=4.5, y=y, gaze=(-1, 0)) for y in (1.5, 2.3, 3.1, 3.9)]
    return dict(
        key=f'waiting_2L_T{tilt}' + ('' if LZ == 2.7 else f'_H{round(LZ * 10)}'), title=f'Waiting room 5 x 8 x {LZ} m, receptionist + visitors, 2 Aerolamps at TILT {tilt}',
        LX=LX, LY=LY, LZ=LZ, lamps=corner_lamps(LX, LY, LZ, ['sw', 'ne'], tilt),
        kind='waiting', seats=seats, desk=dict(x=3.9, y=7.0, gaze=(0, -1)), door=(2.5, 0.15), vent_ach=2.0,
        visit_mean_s=20 * 60, arrivals_per_h=12.0)


def _goose_picture(tilt=60):
    """The classroom in the corner-view goose illustration (dice_comic final/t2_d4_corner_*), sizes read off the
    drawing 12-09: door + transom (about 2.65 m) sets the scale; ceiling about 3.0 m, board wall about 4.3 m wide
    (board then about 2.8 x 1.5 m), depth about 7 m (teacher's desk, four rows of desks, a metre behind).
    13 pupils as drawn: two pairs of desks per row with an aisle by the windows (y = 0) and cubbies on the door wall.
    Lamps: the drawing has two, high at the board end; corners listed board end first so [0, 1] = as drawn."""
    LX, LY, LZ = 7.0, 4.3, 3.0
    rows = [(2.2, (1.3, 1.9, 2.9, 3.5)), (3.2, (1.3, 1.9, 2.9, 3.5)), (4.2, (1.3, 1.9, 3.5)), (5.2, (1.9, 2.9))]
    seats = [dict(x=x, y=y, gaze=(-1, 0)) for x, ys in rows for y in ys]
    return dict(
        key=f'goosepic_T{tilt}', title=f'Goose-picture classroom 7 x 4.3 x 3.0 m, 13 pupils + teacher, Aerolamps at TILT {tilt}',
        LX=LX, LY=LY, LZ=LZ, lamps=corner_lamps(LX, LY, LZ, ['sw', 'nw', 'se', 'ne'], tilt),
        kind='classroom', seats=seats, door=(1.0, LY - 0.15), teacher_zone=(0.6, 1.7, 0.8, 3.5), vent_ach=3.0)


def _living_room(LZ=2.4, tilt=60):
    """12-10: two people seated across a living room, 5 x 4 m, about 8 ft (2.4) or 9 ft (2.7) ceiling
    (heights on the 0.1 m field grid).
    Sick person on the sofa at x 1.0, healthy one in a chair at x 4.0 (3 m apart), facing each other.
    One lamp at a time in a corner (sw/nw at the sick person's end, se/ne at the healthy one's). Used by living_room.py,
    which builds its own occupancy (agents.make_day has no living-room kind)."""
    LX, LY = 5.0, 4.0
    seats = [dict(x=1.0, y=2.0, gaze=(1, 0)), dict(x=4.0, y=2.0, gaze=(-1, 0))]
    return dict(key=f'living_{round(LZ * 100)}', title=f'Living room 5 x 4 x {LZ} m, two people 3 m apart, one Aerolamp',
                LX=LX, LY=LY, LZ=LZ, lamps=corner_lamps(LX, LY, LZ, ['sw', 'nw', 'se', 'ne'], tilt),
                kind='living', seats=seats, vent_ach=0.5)


LAMP_KEYS = ['aerolamp', 'beacon', 'lumenizer_zone', 'nukit_lantern', 'nukit_torch', 'sterilray', 'ushio_b1', 'ushio_b1.5',
             'uvpro222_b1', 'uvpro222_b2', 'visium']          # every lamp file in guv-calcs 0.7.1
LAYOUTS = ['T60', 'down']                                    # corners at tilt 60, or on the ceiling aimed straight down


def ceiling_lamps(LX, LY, LZ, n):
    """n lamps on the ceiling aimed straight down: quarter points for 4, along the long axis for 2."""
    z = LZ - LAMP_Z_BELOW_CEILING
    if n == 2:
        pts = [(LX / 2, LY / 4), (LX / 2, 3 * LY / 4)] if LY >= LX else [(LX / 4, LY / 2), (3 * LX / 4, LY / 2)]
    else:
        pts = [(LX / 4, LY / 4), (3 * LX / 4, 3 * LY / 4), (3 * LX / 4, LY / 4), (LX / 4, 3 * LY / 4)]
    return [dict(name=f'c{i}', x=x, y=y, z=z, aimx=x, aimy=y, aimz=z - 1.0) for i, (x, y) in enumerate(pts)]


def lamp_variants():
    """Three rooms x two layouts x every lamp file, at each file's own output. Keys like office__down__visium.
    Rooms with the same room and layout share their people (badge_multi.py runs each day once for all lamps)."""
    out = []
    for room, base in (('office', _office0(4, 60)), ('classroom', _classroom(60)), ('waiting', _waiting(60))):
        for layout in LAYOUTS:
            lamps = base['lamps'] if layout == 'T60' else ceiling_lamps(base['LX'], base['LY'], base['LZ'], len(base['lamps']))
            for lk in LAMP_KEYS:
                s = dict(base); s.update(key=f'{room}__{layout}__{lk}', lamps=lamps, lamp_key=lk, room=room, layout=layout,
                                         title=f"{room}, {len(lamps)} x {lk}, {'corners at tilt 60' if layout == 'T60' else 'ceiling, straight down'}")
                out.append(s)
    return out


HEIGHTS = [2.4, 3.0, 3.4,  # extra ceiling heights (12-16): fixtures sit 0.1 m below the ceiling, so 2.3, 2.9 and 3.3 m against 2.6 m
           2.5, 2.6, 2.8, 2.9, 3.2, 3.8]   # added 12-17 to test "hours at the brightest point per metre above head height"


def height_variants():
    """lamp_variants() again at the other ceiling heights. The room name carries the height: office_H24__T60__visium."""
    out = []
    for LZ in HEIGHTS:
        tag = f'_H{round(LZ * 10)}'
        for room, base in (('office', _office0(4, 60, LZ)), ('classroom', _classroom(60, LZ)), ('waiting', _waiting(60, LZ))):
            for layout in LAYOUTS:
                lamps = base['lamps'] if layout == 'T60' else ceiling_lamps(base['LX'], base['LY'], LZ, len(base['lamps']))
                for lk in LAMP_KEYS:
                    s = dict(base); s.update(key=f'{room}{tag}__{layout}__{lk}', lamps=lamps, lamp_key=lk, room=room + tag, layout=layout,
                                             title=f"{room} {LZ} m, {len(lamps)} x {lk}, {'corners at tilt 60' if layout == 'T60' else 'ceiling, straight down'}")
                    out.append(s)
    return out


SCENARIOS = {s['key']: s for s in lamp_variants() + height_variants() + [_goose_picture(60), _living_room(2.4), _living_room(2.7)] + [
    _office(4, 60), _office(2, 60), _office(4, 90), _office(4, 60, LZ=3.0),
    _classroom(60), _classroom(90), _waiting(60),
    _office(4, 60, lamp=DIFFUSED), _lampopts(_classroom(60), DIFFUSED), _lampopts(_waiting(60), DIFFUSED),
    _office(4, 90, lamp=DIFFUSED), _lampopts(_classroom(90), DIFFUSED)]}

# 24 generated rooms x 4 ceilings x 2 fixture layouts x 11 lamp files (12-17): scenarios_random.py, keys rnd*_H*__*__*
from scenarios_random import random_rooms
SCENARIOS.update({s['key']: s for s in random_rooms(LAMP_KEYS, LAMP_Z_BELOW_CEILING)})
# a second, independent set of 24 generated rooms (12-17 afternoon), keys rnv*: test set for the room classes
SCENARIOS.update({s['key']: s for s in random_rooms(LAMP_KEYS, LAMP_Z_BELOW_CEILING, seed=20261218, prefix='rnv')})
# rooms laid out to a keep-clear rule (12-17 afternoon), keys rnk*d10/d15/d20: scenarios_clear.py
from scenarios_clear import clear_rooms
SCENARIOS.update({s['key']: s for s in clear_rooms(LAMP_KEYS, LAMP_Z_BELOW_CEILING)})

# exposure limit for the Aerolamp spectrum, 8 h, mJ/cm2. Filled in / checked by fields.py from guv-calcs.
ICNIRP_MJ = 23.44
DAY_S = 8 * 3600
STAND_Z, SEAT_Z = 1.8, 1.3       # head point used for dose (Illuminate checks at 1.8 m)
