"""Clinic and hospital rooms (he asked for these 2026-12-17: "can you add clinics/hospitals?").

Three kinds, four rooms each (fixed seed), ceilings 2.4, 2.7, 3.0 and 3.3 m, fixtures 0.1 m below the ceiling:
  exam       consulting room, 3.0-4.2 x 3.6-5.0 m: a clinician at a desk all day, a patient chair, a second chair, an
             examination couch. One patient at a time for 10 to 30 min.
  ward       multi-bed bay, 6-8 x 7-10 m: four or six beds with their heads to the side walls, a chair by each bed, in
             half the rooms a staff desk in the bay. Patients are in bed or beside it all day; nurses go from bed to bed.
  treatment  open treatment bays, 7-10 x 8-12 m: four to eight reclining chairs in two rows. Either 'dental'
             (appointments of 20 to 60 min, a clinician and an assistant beside each chair in use all day, as in the
             dental clinic of Welch et al.) or 'infusion' (sessions of 2.5 to 4.5 h, nurses walking between the chairs
             and a nurses' desk).
A clinic's waiting room is already covered by the 'waiting' kind.
Behaviour is in agents_health.py; every range is ASSUMED. A person lying on a bed, couch or reclined chair has the head
point at 1.0 m (seated 1.3 m, standing 1.8 m).
Two fixture layouts per room: 'T60' wall fixtures tilted 60 degrees from straight down (two in opposite corners, or
four), 'down' ceiling fixtures aimed straight down (one in an exam room, two to six elsewhere), placed without regard to
beds, chairs or desks. The same four lamp files as the tall rooms.
Keys look like  hlthW02_H27__down__aerolamp  (E exam, W ward, T treatment).
These rooms are NOT in scenarios.SCENARIOS: use register() before fields.build or a run.
"""
import numpy as np
from scenarios_random import _wall_lamps, _ceiling_lamps, _r

SEED = 20261221
CEILINGS = (2.4, 2.7, 3.0, 3.3)
N_PER_KIND = 4
LAMPS = ('aerolamp', 'ushio_b1', 'beacon', 'ushio_b1.5')
BED_Z = 1.0


def _exam(rng):
    LX, LY = _r(rng.uniform(3.0, 4.2)), _r(rng.uniform(3.6, 5.0)); door = (0.15, 0.6)
    desk = dict(name='desk', x=_r(LX - 0.8), y=_r(LY - 1.0), seated=True, gaze=(-1, 0))
    chair = dict(x=_r(LX - 1.9), y=_r(LY - 1.0), gaze=(1, 0)); chair2 = dict(x=_r(LX - 1.9), y=_r(LY - 1.9), gaze=(1, 0))
    couch = dict(x=0.6, y=_r(LY - 0.9), stand=(1.3, _r(LY - 1.2)))                       # head end of the couch, and where the clinician stands
    return dict(LX=LX, LY=LY, kind='exam', door=door, posts=[desk], chair=chair, chair2=chair2, couch=couch, seats=[chair, chair2], n_ceiling=1, vent_ach=3.0)


def _ward(rng):
    LX, LY = _r(rng.uniform(6.0, 8.0)), _r(rng.uniform(7.0, 10.0)); door = (_r(LX / 2), 0.15); per = int(rng.choice([2, 3])); beds = []
    for side in (0, 1):
        for j in range(per):
            y = _r(1.6 + (LY - 2.6) * (j + 0.5) / per); hx = 0.5 if side == 0 else _r(LX - 0.5); s = 1 if side == 0 else -1
            beds.append(dict(x=hx, y=y, gaze=(s, 0), chair=dict(x=_r(hx + s * 0.6), y=_r(y + 0.9), gaze=(0, -1)), side=(_r(hx + s * 0.5), _r(y - 0.7))))
    posts = [dict(name='staff desk', x=_r(LX / 2), y=_r(LY - 0.8), seated=True, gaze=(0, -1))] if rng.random() < 0.5 else []
    return dict(LX=LX, LY=LY, kind='ward', door=door, posts=posts, beds=beds, seats=[b['chair'] for b in beds], n_ceiling=int(rng.choice([2, 4])), vent_ach=4.0)


def _treatment(rng, mode):
    LX, LY = _r(rng.uniform(7.0, 10.0)), _r(rng.uniform(8.0, 12.0)); door = (_r(LX / 2), 0.15); per = int(rng.choice([2, 3, 4])); chairs = []
    for side in (0, 1):
        for j in range(per):
            y = _r(1.8 + (LY - 3.0) * (j + 0.5) / per); hx = 1.0 if side == 0 else _r(LX - 1.0); s = 1 if side == 0 else -1
            chairs.append(dict(x=hx, y=y, gaze=(s, 0), clinician=(_r(hx + s * 0.1), _r(y - 0.6)), assistant=(_r(hx + s * 0.1), _r(y + 0.6))))
    posts = [dict(name='nurses desk', x=_r(LX / 2), y=_r(LY - 0.8), seated=True, gaze=(0, -1))] if mode == 'infusion' else []
    return dict(LX=LX, LY=LY, kind='treatment', mode=mode, door=door, posts=posts, chairs=chairs, seats=[], n_ceiling=int(rng.choice([4, 6])), vent_ach=4.0)


def health_rooms(lamp_keys=LAMPS, z_below=0.10):
    rng = np.random.default_rng(SEED); out = []
    for code, make in (('E', _exam), ('W', _ward), ('T', _treatment)):
        for i in range(N_PER_KIND):
            base = make(rng, 'dental' if i % 2 == 0 else 'infusion') if code == 'T' else make(rng)      # two dental rooms, two infusion rooms
            name = f'hlth{code}{i:02d}'; four = bool(rng.random() < 0.5) and base['kind'] != 'exam'
            where = ('sw', 'ne', 'se', 'nw') if four else ('sw', 'ne')
            for LZ in CEILINGS:
                z = LZ - z_below; room = f'{name}_H{round(LZ * 10)}'
                for layout, lamps in (('T60', _wall_lamps(base['LX'], base['LY'], z, where, 60)), ('down', _ceiling_lamps(base['LX'], base['LY'], z, base['n_ceiling']))):
                    for lk in lamp_keys:
                        s = dict(base); s.update(key=f'{room}__{layout}__{lk}', LZ=LZ, lamps=lamps, lamp_key=lk, room=room, layout=layout, wall_layout='+'.join(where), wall_tilt=60,
                                                 title=f"{name} {base['kind']} {base['LX']} x {base['LY']} x {LZ} m, {len(lamps)} x {lk} "
                                                       + ('on the walls, tilt 60' if layout == 'T60' else 'on the ceiling, straight down'))
                        out.append(s)
    return out


def register():
    """Add the health rooms to scenarios.SCENARIOS in this process (fields.py looks keys up there)."""
    import scenarios
    rooms = {s['key']: s for s in health_rooms()}
    scenarios.SCENARIOS.update(rooms)
    return rooms


if __name__ == '__main__':
    for s in health_rooms(['aerolamp']):
        if s['LZ'] == CEILINGS[0] and s['layout'] == 'T60':
            extra = f"{len(s['beds'])} beds" if s['kind'] == 'ward' else f"{len(s['chairs'])} chairs, {s['mode']}" if s['kind'] == 'treatment' else 'desk, couch'
            print(f"{s['room'][:7]} {s['kind']:9s} {s['LX']:4.1f} x {s['LY']:4.1f} m ({s['LX'] * s['LY']:3.0f} m2), {extra}, posts: "
                  + (', '.join(f"{p['name']} ({p['x']},{p['y']})" for p in s['posts']) or 'none') + f"; walls {s['wall_layout']}, ceiling fixtures {s['n_ceiling']}")
    print(len(health_rooms()), 'configurations')
