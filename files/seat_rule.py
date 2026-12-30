"""Does "eight hours at the brightest seat" bound the most exposed simulated occupant? (asked 2026-12-16)

py seat_rule.py        (CPU, a few seconds; uses the cached fields and the 250- and 1,000-day exposure results)
For each of the 66 configurations:
  seat_max   eight hours at the seat with the highest irradiance, on the skin plane or the eye plane, whichever is
             closer to its ICNIRP limit, as a share of today's assumed dose (eight hours at the brightest point at
             1.8 m). Seats are at seated head height (1.3 m); the teacher's standing position (1.8 m) and the
             receptionist's desk count as seats (the same seat map as layout_number.py).
  worst250, worst1000   the most exposed simulated person's worst day in 250 and in 1,000 variable-schedule days,
             as a share of the same assumed dose (results/badge_multi_var.json and _var_1000.json).
Printed: how often the worst person exceeds the seat dose, by room and mounting; and the same test for a fraction of
the day at the brightest point, alone and combined with the seat dose. Output: results/seat_rule.json.
"""
import os, json
import numpy as np
from scipy.ndimage import map_coordinates
from scenarios import SCENARIOS, LAMP_KEYS, LAYOUTS, DAY_S

HERE = os.path.dirname(os.path.abspath(__file__)); DX = 0.1; TAN40 = np.tan(np.radians(40))
W = {t: json.load(open(os.path.join(HERE, 'results', f'badge_multi_var{t}.json'))) for t in ('', '_1000')}


def at(vol, p): return map_coordinates(vol, (p / DX - 0.5).T, order=1, mode='nearest')


def seat_map(scn, room):
    pts = [(s['x'], s['y'], 1.3) for s in scn['seats']]
    if room == 'classroom':
        x0, x1, y0, y1 = scn['teacher_zone']; pts.append(((x0 + x1) / 2, (y0 + y1) / 2, 1.8))
    if room == 'waiting': pts.append((scn['desk']['x'], scn['desk']['y'], 1.3))
    return np.array(pts)


def worst(r):
    m = r['meta']; sc_h = (m['peak_h'] / 1000 / m['icnirp'][0]) / r['check_icnirp']; sc_e = (m['peak_eye'] / 1000 / m['icnirp'][1]) / r['check_icnirp']
    return max(r['skin_h']['day']['max'] * sc_h, r['eye_worst']['day']['max'] * sc_e)


rows = []
for room in ('office', 'classroom', 'waiting'):
    for layout in LAYOUTS:
        for lamp in LAMP_KEYS:
            key = f'{room}__{layout}__{lamp}'; scn = SCENARIOS[key]; f = np.load(os.path.join(HERE, 'cache', f'fields_{key}.npz')); m = W[''][key]['meta']
            sk, ey = f['skin8h'].sum(0), f['eye8h'].sum(0); P = seat_map(scn, room); hz = ez = 0.0
            for l, vol in zip(scn['lamps'], f['vols']):
                lp = np.array([l['x'], l['y'], l['z']]); v = lp - P; d = np.linalg.norm(v, axis=1); dh = np.hypot(v[:, 0], v[:, 1])
                hz = hz + at(vol, P) * np.clip(v[:, 2], 0, None) / d; ez = ez + at(vol, P) * (dh / d) * ((v[:, 2] / np.maximum(dh, 1e-6)) <= TAN40)
            assumed = max(sk.max() / m['icnirp'][0], ey.max() / m['icnirp'][1])
            seat = np.maximum(hz * DAY_S / 1000 / m['icnirp'][0], ez * DAY_S / 1000 / m['icnirp'][1]) / assumed
            rows.append(dict(room=room, layout=layout, lamp=lamp, seat_max=float(seat.max()), worst250=worst(W[''][key]), worst1000=worst(W['_1000'][key])))
json.dump(rows, open(os.path.join(HERE, 'results', 'seat_rule.json'), 'w'), indent=1)
s, w, w250 = (np.array([r[k] for r in rows]) for k in ('seat_max', 'worst1000', 'worst250'))
print(f"brightest seat, 8 h, as a share of the assumed dose: median {100 * np.median(s):.1f}%, range {100 * s.min():.1f} to {100 * s.max():.1f}%")
print(f"worst person in 1,000 days exceeds the brightest-seat dose in {(w > s).sum()} of {len(rows)} configurations (ratio median {np.median(w / s):.2f}, max {(w / s).max():.1f})")
for room in ('office', 'classroom', 'waiting'):
    for lay in LAYOUTS:
        q = np.array([(r['seat_max'], r['worst1000']) for r in rows if r['room'] == room and r['layout'] == lay])
        print(f"  {room:9s} {lay:4s}: brightest seat {100 * q[:, 0].min():4.1f} to {100 * q[:, 0].max():4.1f}%, worst person {100 * q[:, 1].min():4.1f} to {100 * q[:, 1].max():4.1f}%, ratio {(q[:, 1] / q[:, 0]).min():.2f} to {(q[:, 1] / q[:, 0]).max():.2f}")
for F in (1.25, 1.5, 2.0): print(f"safety factor {F} on the seat dose: worst person exceeds it in {(w > F * s).sum()} configurations")
for T in (0.25, 1 / 3, 0.4, 0.5):
    print(f"{T:.2f} of the day at the brightest point: exceeded in {(w > T).sum()} configurations over 1,000 days ({(w250 > T).sum()} over 250); "
          f"larger of that and the seat dose: {(w > np.maximum(s, T)).sum()}")
