"""Layout numbers that need no simulation of people, against what the simulated people received (review finding 6).

py layout_number.py
For each of the 66 set-ups (3 rooms x 2 mountings x 11 lamp files), four numbers computed from the lamp fields alone:
  floor, horizontal   floor-average horizontal irradiance at 1.8 m / its peak (the number used so far)
  floor, eye plane    floor-average eye-plane irradiance at 1.8 m / its peak (vertical, toward each lamp, 80 degree field)
  seats, horizontal   horizontal irradiance at shoulder height averaged over the seat map / the 1.8 m horizontal peak
  seats, eye plane    eye-plane irradiance at head height averaged over the seat map / the 1.8 m eye-plane peak
The seat map is the room's seats with equal weight (seated: head 1.3 m, shoulder 1.0 m), plus the teacher standing at
the middle of the teaching zone and the receptionist seated at the desk.
Compared with the simulated occupants' mean badge ratio and mean eye-plane ratio over 250 days of each kind
(results/badge_multi_std.json and _var.json). Output: results/layout_number.json.
"""
import os, json
import numpy as np
from scipy.ndimage import map_coordinates
from scenarios import SCENARIOS, LAMP_KEYS, LAYOUTS, DAY_S

HERE = os.path.dirname(os.path.abspath(__file__)); DX = 0.1; TAN40 = np.tan(np.radians(40))
B = {t: json.load(open(os.path.join(HERE, 'results', f'badge_multi_{t}.json'))) for t in ('std', 'var')}


def seat_map(scn, room):
    pts = [(s['x'], s['y'], 1.3) for s in scn['seats']]
    if room == 'classroom':
        x0, x1, y0, y1 = scn['teacher_zone']; pts.append(((x0 + x1) / 2, (y0 + y1) / 2, 1.8))
    if room == 'waiting': pts.append((scn['desk']['x'], scn['desk']['y'], 1.3))
    return np.array(pts)


def at(vol, p):                      # trilinear sample of one lamp's fluence volume [nx, ny, nz] at points [n, 3]
    return map_coordinates(vol, (p / DX - 0.5).T, order=1, mode='nearest')


res = {}
for room in ('office', 'classroom', 'waiting'):
    for layout in LAYOUTS:
        for lamp in LAMP_KEYS:
            key = f'{room}__{layout}__{lamp}'; scn = SCENARIOS[key]; f = np.load(os.path.join(HERE, 'cache', f'fields_{key}.npz'))
            sk, ey = f['skin8h'].sum(0), f['eye8h'].sum(0); P = seat_map(scn, room); hz = ez = 0.0
            for l, vol in zip(scn['lamps'], f['vols']):
                lp = np.array([l['x'], l['y'], l['z']])
                sh = P - [0, 0, 0.30]; v = lp - sh; d = np.linalg.norm(v, axis=1); hz = hz + at(vol, sh) * np.clip(v[:, 2], 0, None) / d
                v = lp - P; d = np.linalg.norm(v, axis=1); dh = np.hypot(v[:, 0], v[:, 1]); ez = ez + at(vol, P) * (dh / d) * ((v[:, 2] / np.maximum(dh, 1e-6)) <= TAN40)
            # fields are in uW/cm2; the stored planes are 8 h doses in mJ/cm2
            res[key] = dict(floor_h=float(sk.mean() / sk.max()), floor_eye=float(ey.mean() / ey.max()),
                            seats_h=float(hz.mean() * DAY_S / 1000 / sk.max()), seats_eye=float(ez.mean() * DAY_S / 1000 / ey.max()),
                            **{f'sim_badge_{t}': B[t][key]['badge']['rate']['mean'] for t in B}, **{f'sim_eye_{t}': B[t][key]['eye_worst']['rate']['mean'] for t in B})
json.dump(res, open(os.path.join(HERE, 'results', 'layout_number.json'), 'w'), indent=1)
keys = list(res); geo = sorted({k.rsplit('__', 1)[0] for k in keys}, key=lambda g: keys.index(next(k for k in keys if k.startswith(g))))
q = lambda num, den: np.array([res[k][num] / max(res[k][den], 1e-12) for k in keys])
print('simulated mean ratio divided by the layout number: median and range over the 66 set-ups (1.00 = the layout number predicts the simulated people)')
for t, name in (('std', 'fixed-schedule'), ('var', 'variable-schedule')):
    for lab, num, den in (('badge / floor, horizontal', f'sim_badge_{t}', 'floor_h'), ('badge / seats, horizontal', f'sim_badge_{t}', 'seats_h'),
                          ('eye plane / floor, eye plane', f'sim_eye_{t}', 'floor_eye'), ('eye plane / seats, eye plane', f'sim_eye_{t}', 'seats_eye')):
        v = q(num, den); print(f"  {name:17s} {lab:30s} median {np.median(v):.2f}, range {v.min():.2f}-{v.max():.2f}; by geometry: " +
                               ', '.join(f"{g.replace('__', ' ')} {np.median([res[k][num] / max(res[k][den], 1e-12) for k in keys if k.startswith(g + '__')]):.2f}" for g in geo))
