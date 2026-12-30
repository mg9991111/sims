"""Why some keep-clear rooms fail four hours, and which tape-measure rule holds (2026-12-17 evening).

For every keep-clear configuration (results/badge_multi_var_clear.json) this works out, for each fixture and each
stay place: the floor distance, the straight-line distance to a seated head (1.3 m), and for a tilted fixture how far
off the line it points along the floor the stay place sits (bearing, degrees) and the angle between the beam axis
and the line to the seated head. "Stationed" places are where someone sits all day: every office seat, the reception
desk of a waiting room, every classroom seat and the teacher zone. Visitor seats in a waiting room are short-stay.

Share = most exposed person's worst day in 250 over the dose from eight hours at the brightest point; four hours
holds when share <= 50%.
py clear_geometry.py -> printed tables, results/clear_geometry.json
"""
import json, math
import numpy as np
import scenarios as S
from scenarios_clear import stay_points

R = json.load(open('results/badge_multi_var_clear.json'))
SEAT_Z = 1.3


def share(r):
    m = r['meta']
    a = np.array(r['worst_by_day']['skin_h']) / m['icnirp'][0]; b = np.array(r['worst_by_day']['eye_worst']) / m['icnirp'][1]
    return np.maximum(a, b) / r['check_icnirp']


def second_seat(s):
    """On a quarter of days agents_var.py seats a second receptionist 0.9 m beside the first. scenarios_clear.py did not
    count that seat when it laid the rooms out, and this script left it out until 12-18 04:00 (see README)."""
    return [(s['desk']['x'] - 0.9, s['desk']['y'])] if s['kind'] == 'waiting' else []


def every_place(s): return np.array([tuple(p) for p in stay_points(s)] + second_seat(s))


def stationed(s):
    if s['kind'] == 'waiting': return np.array([(s['desk']['x'], s['desk']['y'])] + second_seat(s))
    return stay_points(s)


def geom(l, P):
    """per stay place: floor distance, straight line to a seated head, bearing off the aim along the floor, angle off the beam axis"""
    dx = P[:, 0] - l['x']; dy = P[:, 1] - l['y']; fl = np.hypot(dx, dy); dz = SEAT_Z - l['z']; line = np.sqrt(fl ** 2 + dz ** 2)
    ax, ay, az = float(l['aimx']) - l['x'], float(l['aimy']) - l['y'], float(l['aimz']) - l['z']; an = math.sqrt(ax * ax + ay * ay + az * az)
    off = np.degrees(np.arccos(np.clip((dx * ax + dy * ay + dz * az) / (line * an), -1, 1)))
    ah = math.hypot(ax, ay)
    bear = np.degrees(np.arccos(np.clip((dx * ax + dy * ay) / (np.maximum(fl, 1e-9) * ah), -1, 1))) if ah > 1e-6 else np.full(len(P), 180.0)
    return fl, line, bear, off


rows = []
for k, r in R.items():
    s = S.SCENARIOS[k]; sh = share(r); z = s['lamps'][0]['z']; h = z - 1.8
    row = dict(key=k, room=k[:6], kind=s['kind'], LZ=s['LZ'], layout=s['layout'], M=s['multiple'], h=h, lamp=s['lamp_key'], nfix=len(s['lamps']),
               top=float(sh.max()), days_over_half=int((sh > 0.5).sum()))
    for nm, P in (('all', every_place(s)), ('st', stationed(s))):
        G = [geom(l, P) for l in s['lamps']]
        fl = np.concatenate([g[0] for g in G]); line = np.concatenate([g[1] for g in G]); bear = np.concatenate([g[2] for g in G]); off = np.concatenate([g[3] for g in G])
        row[nm + '_floor_x'] = float(fl.min() / h); row[nm + '_line_x'] = float(line.min() / h)
        for B in (30, 45, 60):                                    # nearest stay place in front of a fixture (within B degrees of where it points along the floor)
            m = bear <= B
            row[f'{nm}_front{B}_line_x'] = float(line[m].min() / h) if m.any() else 99.0
            row[f'{nm}_side{B}_line_x'] = float(line[~m].min() / h) if (~m).any() else 99.0
        row[nm + '_minoff'] = float(off.min())
        i = int(np.argmin(line)); row[nm + '_near_bear'] = float(bear[i])
    rows.append(row)


def tell(name, sel):
    v = np.array([x['top'] for x in sel])
    if not len(v): print(f'  {name}: none'); return
    by = ', '.join(f"{LZ} m {100 * max([x['top'] for x in sel if x['LZ'] == LZ] or [0]):.0f}%" for LZ in (2.7, 3.0, 3.3, 3.6))
    print(f"  {name}: {len(v)} configurations in {len({x['room'] for x in sel})} rooms, highest {100 * v.max():.0f}%, over four hours in {int((v > 0.5).sum())}; by ceiling {by}")


for lay, nm in (('down', 'CEILING FIXTURES POINTING STRAIGHT DOWN'), ('T60', 'WALL FIXTURES TILTED 60 DEGREES')):
    L = [x for x in rows if x['layout'] == lay]
    print('\n' + nm + f' ({len(L)} configurations)')
    print(' straight line from the fixture to a seated head at EVERY stay place, at least X x the height above head height')
    for X in (1.5, 2.0, 2.25, 2.5, 2.75, 3.0, 3.5): tell(f'{X} x', [x for x in L if x['all_line_x'] >= X])
    print(' the same, measured only to places where someone is stationed all day')
    for X in (1.5, 2.0, 2.25, 2.5, 2.75, 3.0, 3.5): tell(f'{X} x', [x for x in L if x['st_line_x'] >= X])
    print(' floor distance to every stay place, at least X x')
    for X in (1.0, 1.5, 2.0, 2.5, 3.0): tell(f'{X} x', [x for x in L if x['all_floor_x'] >= X - 1e-6])
    if lay == 'T60':
        print(' in front of the fixture (within B degrees of where it points, along the floor) at least F x straight line; elsewhere at least S x')
        for B in (30, 45, 60):
            for F in (3.0, 3.5):
                for Sx in (1.5, 2.0, 2.5):
                    tell(f'front {B} deg {F} x, elsewhere {Sx} x', [x for x in L if x[f'all_front{B}_line_x'] >= F and x[f'all_side{B}_line_x'] >= Sx])
        print(' the same, stationed places only')
        for B in (30, 45, 60):
            for F in (3.0, 3.5):
                for Sx in (1.5, 2.0, 2.5):
                    tell(f'front {B} deg {F} x, elsewhere {Sx} x', [x for x in L if x[f'st_front{B}_line_x'] >= F and x[f'st_side{B}_line_x'] >= Sx])
    print(' over four hours with floor clearance 1.5 x or more:')
    for x in sorted([x for x in L if x['top'] > 0.5 and x['M'] >= 1.5], key=lambda x: (x['room'], x['LZ'], -x['top'])):
        print(f"   {x['key']:36s} {100 * x['top']:.0f}% days over {x['days_over_half']:3d} | every place: floor {x['all_floor_x']:.1f} x, line {x['all_line_x']:.1f} x, nearest is {x['all_near_bear']:.0f} deg off the aim, closest to beam axis {x['all_minoff']:.0f} deg"
              f" | stationed: line {x['st_line_x']:.1f} x, {x['st_near_bear']:.0f} deg off the aim, closest to beam axis {x['st_minoff']:.0f} deg")
json.dump(rows, open('results/clear_geometry.json', 'w'), indent=1)
