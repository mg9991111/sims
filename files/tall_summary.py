"""Summary of the tall rooms (results/badge_tall_var.json): lobby, shop, restaurant, hall at 3.3 to 4.5 m. 2026-12-17.

Share = a person's worst day as a share of the dose from eight hours at the brightest point at head height (the same
definition as everywhere else). Questions answered:
  1. How close does the most exposed person come, by kind of room, mounting and ceiling?
  2. Who is it: someone stationed at a post, staff who walk the room all day, or a visitor?
  3. Does keeping the staffed posts clear of the fixtures decide it? Floor distance from the nearest fixture to the
     nearest post, as a multiple of the fixture's height above standing head height (1.8 m).
py tall_summary.py -> printed tables and results/tall_summary.json
"""
import json, math
import numpy as np
import scenarios_tall

ROOMS = scenarios_tall.register()
R = json.load(open('results/badge_tall_var.json'))
STATIONED = ('staff: receptionist', 'staff: guard', 'staff: cashier', 'staff: counter', 'staff: host', 'staff: technician')
WALKING = ('staff: floor', 'staff: waiter')
SPEAKER = ('speaker', 'speaker, all sessions')


def group(role):
    return 'stationed staff' if role in STATIONED else 'walking staff' if role in WALKING else 'speaker' if role in SPEAKER else 'visitors'


def post_points(s):
    pts = []
    for p in s['posts']:
        if 'zone' in p:
            x0, x1, y0, y1 = p['zone']; pts += [(x, y) for x in np.arange(x0, x1 + 1e-6, 0.25) for y in np.arange(y0, y1 + 1e-6, 0.25)]
        else: pts.append((p['x'], p['y']))
    if s['kind'] == 'lobby': pts.append((s['posts'][0]['x'], s['posts'][0]['y'] - 0.9))             # second receptionist on 30% of days (agents_tall.py); left out until 12-18 10:00
    return np.array(pts)


rows = []
for k, r in R.items():
    s = ROOMS[k]; m = r['meta']; ci = r['check_icnirp']
    a = np.array(r['worst_by_day']['skin_h']) / m['icnirp'][0]; b = np.array(r['worst_by_day']['eye_worst']) / m['icnirp'][1]; top = float((np.maximum(a, b) / ci).max())
    g = {}
    for role, (sk, ey) in r['worst_by_role'].items():
        v = max(sk / m['icnirp'][0], ey / m['icnirp'][1]) / ci; g[group(role)] = max(g.get(group(role), 0.0), v)
    P = post_points(s); z = s['lamps'][0]['z']; h = z - 1.8
    dpost = min(float(np.hypot(P[:, 0] - l['x'], P[:, 1] - l['y']).min()) for l in s['lamps'])
    rows.append(dict(key=k, room=k[:7], kind=s['kind'], LZ=s['LZ'], layout=s['layout'], lamp=s['lamp_key'], top=top, conform_mw=m['power_mw'] / ci, post_m=dpost, post_x=dpost / h,
                     who=max(g, key=g.get), **{f'g_{n}': g.get(n) for n in ('stationed staff', 'walking staff', 'speaker', 'visitors')}))
print(len(rows), 'configurations of', len(ROOMS))
out = dict(rows=rows)
print('\n1. Most exposed person, share of the assumed dose: median / highest (configurations over four hours, over six hours)')
for kind in ('lobby', 'shop', 'restaurant', 'hall'):
    for lay, nm in (('T60', 'wall'), ('down', 'ceiling')):
        line = f'  {kind:10s} {nm:7s}'
        for LZ in scenarios_tall.CEILINGS:
            v = np.array([x['top'] for x in rows if x['kind'] == kind and x['layout'] == lay and x['LZ'] == LZ])
            line += f' | {LZ} m: ' + (f'{100 * np.median(v):3.0f}% / {100 * v.max():3.0f}% ({int((v > 0.5).sum())}, {int((v > 0.75).sum())} of {len(v)})' if len(v) else 'not run')
        print(line)
v = np.array([x['top'] for x in rows])
print(f'  all: median {100 * np.median(v):.0f}%, highest {100 * v.max():.0f}%, over four hours {int((v > 0.5).sum())}, over five {int((v > 0.625).sum())}, over six {int((v > 0.75).sum())} of {len(v)}')
print('\n2. Who: highest share reached by each group (median over configurations / highest), and how often that group holds the most exposed person')
for kind in ('lobby', 'shop', 'restaurant', 'hall'):
    sel = [x for x in rows if x['kind'] == kind]; line = f'  {kind:10s}'
    for n in ('stationed staff', 'walking staff', 'speaker', 'visitors'):
        v = np.array([x[f'g_{n}'] for x in sel if x[f'g_{n}'] is not None])
        if len(v): line += f' | {n}: {100 * np.median(v):.0f}% / {100 * v.max():.0f}%, most exposed in {sum(x["who"] == n for x in sel)}'
    print(line + f' (of {len(sel)})')
print('  visitors by ceiling, highest: ' + ', '.join(f"{LZ} m {100 * max([x['g_visitors'] for x in rows if x['LZ'] == LZ and x['g_visitors'] is not None] or [0]):.0f}%" for LZ in scenarios_tall.CEILINGS))
print('  walking staff by ceiling, highest: ' + ', '.join(f"{LZ} m {100 * max([x['g_walking staff'] for x in rows if x['LZ'] == LZ and x['g_walking staff'] is not None] or [0]):.0f}%" for LZ in scenarios_tall.CEILINGS))
print('\n3. Nearest staffed post to a fixture (floor distance as a multiple of the fixture height above head height): highest share of anyone / of stationed staff / of visitors')
for lo, hi in ((0, 0.5), (0.5, 1.0), (1.0, 1.5), (1.5, 2.0), (2.0, 99)):
    sel = [x for x in rows if lo <= x['post_x'] < hi]
    if not sel: print(f'  {lo} to {hi} x: none'); continue
    st = [x['g_stationed staff'] for x in sel if x['g_stationed staff'] is not None]; vi = [x['g_visitors'] for x in sel if x['g_visitors'] is not None]
    print(f"  {lo} to {hi} x: {len(sel)} configurations in {len({x['room'] for x in sel})} rooms | anyone {100 * max(x['top'] for x in sel):.0f}% (over four hours in {sum(x['top'] > 0.5 for x in sel)}) | stationed staff "
          + (f'{100 * max(st):.0f}%' if st else '-') + ' | visitors ' + (f'{100 * max(vi):.0f}%' if vi else '-')
          + ' | rooms without walking staff: anyone ' + (f"{100 * max([x['top'] for x in sel if x['g_walking staff'] is None] or [0]):.0f}%"))
print('\n4. Output that conforms today, aerolamp (98 mW rated), mW per fixture, median by ceiling: '
      + '; '.join(f"{nm} " + ', '.join(f"{LZ} m {np.median([x['conform_mw'] for x in rows if x['lamp'] == 'aerolamp' and x['layout'] == lay and x['LZ'] == LZ] or [0]):.0f}" for LZ in scenarios_tall.CEILINGS) for lay, nm in (('T60', 'wall'), ('down', 'ceiling'))))
print('\nworst ten')
for x in sorted(rows, key=lambda x: -x['top'])[:10]:
    print(f"  {x['key']:34s} {x['kind']:10s} {100 * x['top']:.0f}% ({x['who']}), nearest post {x['post_m']:.1f} m ({x['post_x']:.1f} x)")
json.dump(out, open('results/tall_summary.json', 'w'), indent=1)
