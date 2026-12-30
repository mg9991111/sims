"""Does the keep-clear rule read off the keep-clear rooms hold in the tall rooms? (2026-12-17 night)

The tall rooms (scenarios_tall.py) place fixtures without regard to posts or seats, so they are rooms the rule was
not fitted to. Rule from clear_geometry.py, straight line from the fixture to the person's head, as a multiple of
h = fixture height - 1.8 m:
  fixture pointing straight down: at least 2 x h
  wall fixture tilted 60: at least 3 x h for a place within 30 degrees of where the fixture points along the floor,
                          at least 2 x h elsewhere
Head height: 1.3 m at a seat or a seated post, 1.8 m at a standing post (till, counter, host stand, guard, stage).
Tested two ways: measured to staffed posts only, and to posts and seats together.
Share = a person's worst day in 250 over the dose from eight hours at the brightest point; four hours holds at 50%.
py tall_geometry.py -> printed tables, results/tall_geometry.json
"""
import json, math
import numpy as np
import scenarios_tall
from tall_summary import group, post_points          # noqa: tall_summary prints its own tables on import

ROOMS = scenarios_tall.register()
R = json.load(open('results/badge_tall_var.json'))


def places(s, with_seats):
    P = []
    for p in s['posts']:
        zh = 1.3 if p.get('seated') else 1.8
        if 'zone' in p:
            x0, x1, y0, y1 = p['zone']; P += [(x, y, zh) for x in np.arange(x0, x1 + 1e-6, 0.25) for y in np.arange(y0, y1 + 1e-6, 0.25)]
        else: P.append((p['x'], p['y'], zh))
    if s['kind'] == 'lobby': P.append((s['posts'][0]['x'], s['posts'][0]['y'] - 0.9, 1.3))          # second receptionist on 30% of days (agents_tall.py); left out until 12-18 10:00
    if with_seats: P += [(q['x'], q['y'], 1.3) for q in s['seats']]
    return np.array(P)


def margin(s, P, front_x=3.0, side_x=2.0, down_x=2.0, B=30):
    """smallest (straight line / required straight line) over fixtures and places; the rule is met at 1 or more"""
    h = s['lamps'][0]['z'] - 1.8; worst = 99.0
    for l in s['lamps']:
        dx = P[:, 0] - l['x']; dy = P[:, 1] - l['y']; fl = np.hypot(dx, dy); line = np.sqrt(fl ** 2 + (l['z'] - P[:, 2]) ** 2)
        ax, ay = float(l['aimx']) - l['x'], float(l['aimy']) - l['y']; ah = math.hypot(ax, ay)
        if ah < 1e-6: need = np.full(len(P), down_x * h)
        else:
            bear = np.degrees(np.arccos(np.clip((dx * ax + dy * ay) / (np.maximum(fl, 1e-9) * ah), -1, 1)))
            need = np.where(bear <= B, front_x, side_x) * h
        worst = min(worst, float((line / need).min()))
    return worst


rows = []
for k, r in R.items():
    s = ROOMS[k]; m = r['meta']; ci = r['check_icnirp']
    a = np.array(r['worst_by_day']['skin_h']) / m['icnirp'][0]; b = np.array(r['worst_by_day']['eye_worst']) / m['icnirp'][1]; top = float((np.maximum(a, b) / ci).max())
    g = {}
    for role, (sk, ey) in r['worst_by_role'].items():
        v = max(sk / m['icnirp'][0], ey / m['icnirp'][1]) / ci; g[group(role)] = max(g.get(group(role), 0.0), v)
    rows.append(dict(key=k, room=k[:7], kind=s['kind'], LZ=s['LZ'], layout=s['layout'], lamp=s['lamp_key'], top=top, who=max(g, key=g.get),
                     posts=margin(s, places(s, False)), every=margin(s, places(s, True)),
                     **{n: g.get(n, 0.0) for n in ('stationed staff', 'walking staff', 'speaker', 'visitors')}))


def tell(name, sel):
    if not sel: print(f'  {name}: none'); return
    v = np.array([x['top'] for x in sel]); st = np.array([x['stationed staff'] for x in sel])
    who = {}
    for x in sel:
        if x['top'] > 0.5: who[x['who']] = who.get(x['who'], 0) + 1
    by = ', '.join(f"{LZ} m {100 * max([x['top'] for x in sel if x['LZ'] == LZ] or [0]):.0f}%" for LZ in (3.3, 3.6, 4.0, 4.5))
    print(f"  {name}: {len(sel)} configurations in {len({x['room'] for x in sel})} rooms | anyone: highest {100 * v.max():.0f}%, over four hours {int((v > 0.5).sum())}, over six {int((v > 0.75).sum())}"
          f" | stationed staff: highest {100 * st.max():.0f}%, over four hours {int((st > 0.5).sum())} | who is over: {who or 'nobody'} | by ceiling {by}")


print('\n\nKEEP-CLEAR RULE IN THE TALL ROOMS')
for lay, nm in (('down', 'ceiling fixtures pointing straight down'), ('T60', 'wall fixtures tilted 60')):
    L = [x for x in rows if x['layout'] == lay]
    print('\n' + nm)
    tell('all', L)
    for key, lab in (('posts', 'staffed posts'), ('every', 'posts and seats')):
        tell(f'rule met at the {lab}', [x for x in L if x[key] >= 1.0])
        tell(f'rule not met at the {lab}', [x for x in L if x[key] < 1.0])
        for lo, hi in ((0, 0.5), (0.5, 0.75), (0.75, 1.0), (1.0, 1.5), (1.5, 99)):
            tell(f'   {lab}: distance {lo} to {hi} of the rule', [x for x in L if lo <= x[key] < hi])
    for kind in ('lobby', 'shop', 'restaurant', 'hall'):
        tell(f'rule met at the staffed posts, {kind}', [x for x in L if x['posts'] >= 1.0 and x['kind'] == kind])
print('\nby ceiling, rule met at the staffed posts, both mountings')
for LZ in (3.3, 3.6, 4.0, 4.5): tell(f'{LZ} m', [x for x in rows if x['posts'] >= 1.0 and x['LZ'] == LZ])
json.dump(rows, open('results/tall_geometry.json', 'w'), indent=1)
