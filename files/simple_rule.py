"""His question, 2026-12-18 17:49: the clearance rule "seems complex, can we simplify it even if it costs a couple
percentage of output?" Tests simpler wordings on results already in hand; no new dose runs.

The rule of record: no all-day place within 1 x h, floor distance, of a fixture's line (h = fixture height above 1.8 m;
line = the spot under a ceiling fixture, or the floor line from under a wall fixture to where its beam axis comes down
to seated head height).

Simpler wordings tried, each with ONE fixed number and no h:
  path D    no all-day place within D metres (floor) of a fixture's line            (keeps the line, drops h)
  under D   no all-day place within D metres (floor) of the spot under a fixture    (drops the line and h)
  line D    no fixture within D metres, straight line, of the head (at 1.8 m) of anyone at an all-day place
  axis D    no all-day place within D metres (floor) of the line on the floor from under the fixture to the spot ON THE
            FLOOR its beam axis points at (longer than the line of record, which stops where the axis comes down to
            seated head height; one sentence covers both mountings: a fixture pointing straight down points at the spot
            under it)
and with h but no line:
  under X x h
Also printed: four hours with NO condition, by ceiling height (the simplest rule of all would be a ceiling-height limit).

First set: results/aim_rule.json (aim_rule.py). It stores the floor distance to the line (path), the smallest straight
line from a fixture to a head (line; fixtures are above 1.8 m, so that is the 1.8 m head) and h, so the floor distance
to the spot under the fixture is sqrt(line^2 - h^2); the floor distance to the axis line is worked out again here from
the rooms (scenarios.py, scenarios_tall.py, scenarios_health.py) with aim_rule.py's list of all-day places, copied below
because aim_rule.py runs when imported. Second set: results/score2.json (score2.py) + rooms2.py, distances worked out
here unrounded.
Share = most exposed person's worst day in 250 over the dose from eight hours at the brightest point of the 1.8 m plane.

py simple_rule.py  ->  printed tables (logs/simple_rule.txt when redirected), results/simple_rule.json
"""
import json, math, os
from collections import defaultdict
import numpy as np
import rooms2

HERE = os.path.dirname(os.path.abspath(__file__))
INF = float('inf')

EPS = 1e-6                     # the keep-clear rooms put fixtures exactly at a clearance; do not let rounding drop them


LANES = (1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0)        # fixed lane lengths tried, metres out from under the lamp


def floor_dist(xy, lamps, down_to, length=None):
    """smallest floor distance from the places xy to any fixture's line, the line running from under the fixture to where
    its beam axis comes down to the height down_to (1.3 = seated head height, the line of record; 0 = the floor), or, with
    length given, a fixed number of metres out in the direction the fixture faces"""
    best = INF
    for l in lamps:
        ax, ay, az = float(l['aimx']) - l['x'], float(l['aimy']) - l['y'], float(l['aimz']) - l['z']
        dx = xy[:, 0] - l['x']; dy = xy[:, 1] - l['y']; ah = math.hypot(ax, ay)
        if ah < 1e-6: d = np.hypot(dx, dy)
        else:
            L = length if length is not None else (l['z'] - down_to) * ah / max(-az, 1e-6); ux, uy = ax / ah, ay / ah
            t = np.clip(dx * ux + dy * uy, 0, L); d = np.hypot(dx - t * ux, dy - t * uy)
        best = min(best, float(d.min()))
    return best


BOXES = (3.0, 3.5, 4.0, 4.5, 5.0)                       # box depths tried, metres out from the lamp


def box_clear(xy, lamps, depth, half=1.5):
    """True when no place is inside any fixture's box: for a tilted fixture the patch of floor in front of it, `half`
    metres to each side of the way it faces and `depth` metres out (the 0.3 m behind is counted, for a fixture standing
    off its wall); for a fixture pointing straight down the circle of radius `half` under it"""
    for l in lamps:
        ax, ay = float(l['aimx']) - l['x'], float(l['aimy']) - l['y']; dx = xy[:, 0] - l['x']; dy = xy[:, 1] - l['y']; ah = math.hypot(ax, ay)
        if ah < 1e-6: inside = np.hypot(dx, dy) < half - EPS
        else:
            ux, uy = ax / ah, ay / ah; along = dx * ux + dy * uy; perp = np.abs(dx * uy - dy * ux); inside = (along >= -0.3) & (along < depth - EPS) & (perp < half - EPS)
        if inside.any(): return False
    return True


def stationed(s):
    """all-day places of a first-set room: aim_rule.stationed, copied 2026-12-18 (aim_rule.py runs when imported)"""
    k = s['kind']; P = []
    if k == 'exam': P += [(p['x'], p['y']) for p in s['posts']]
    elif k == 'ward': P += [(b['x'], b['y']) for b in s['beds']] + [(p['x'], p['y']) for p in s['posts']]
    elif k == 'treatment' and s['mode'] == 'dental': P += [tuple(c['clinician']) for c in s['chairs']] + [tuple(c['assistant']) for c in s['chairs']]
    elif k == 'treatment': P += [(c['x'], c['y']) for c in s['chairs']] + [(p['x'], p['y']) for p in s['posts']]
    elif k in ('lobby', 'shop', 'restaurant', 'hall'):
        for p in s['posts']:
            if 'zone' in p:
                x0, x1, y0, y1 = p['zone']; P += [(x, y) for x in np.arange(x0, x1 + 1e-6, 0.25) for y in np.arange(y0, y1 + 1e-6, 0.25)]
            else: P.append((p['x'], p['y']))
        if k == 'lobby': P.append((s['posts'][0]['x'], s['posts'][0]['y'] - 0.9))
    elif k == 'waiting': P += [(s['desk']['x'], s['desk']['y']), (s['desk']['x'] - 0.9, s['desk']['y'])]
    else:
        P += [(q['x'], q['y']) for q in s['seats']]
        if 'teacher_zone' in s:
            x0, x1, y0, y1 = s['teacher_zone']; P += [(x, y) for x in np.arange(x0, x1 + 1e-6, 0.25) for y in np.arange(y0, y1 + 1e-6, 0.25)]
            if s['LY'] > 5.9: P.append((1.0, 5.5))
    return np.array(P, float)


# ---- first set
import scenarios as S, scenarios_tall, scenarios_health
V1 = dict(S.SCENARIOS); V1.update(scenarios_tall.register()); V1.update(scenarios_health.register())
A = []; worst_gap = 0.0
for x in json.load(open(os.path.join(HERE, 'results', 'aim_rule.json'))):
    s = V1[x['key']]; h = x['h']; under = math.sqrt(max(x['line'] ** 2 - h ** 2, 0.0)); P = stationed(s)
    path = floor_dist(P, s['lamps'], 1.3); worst_gap = max(worst_gap, abs(path - x['path']))
    A.append(dict(key=x['key'], set=x['set'], kind=x['kind'], LZ=x['LZ'], wall=x['layout'] != 'down', h=h, top=x['top'], path=path, axis=floor_dist(P, s['lamps'], 0.0), ray=floor_dist(P, s['lamps'], -1e9), under=under,
                  line=x['line'], group=(x['room'], x['LZ'], x['layout']), tilt=s.get('tilt', s.get('wall_tilt')), **{f'lane{X}': floor_dist(P, s['lamps'], 0, X) for X in LANES}, **{f'box{X}': box_clear(P, s['lamps'], X) for X in BOXES}))
print(f'first set: {len(A)} configurations; floor distance to the line worked out again here differs from aim_rule.json by at most {worst_gap:.2g} m')

# ---- second set
R = {s['key']: s for s in rooms2.rooms()}
B = []
for x in json.load(open(os.path.join(HERE, 'results', 'score2.json'))):
    s = R[x['key']]; P = rooms2.all_day_places(s); h = s['fix_z'] - 1.8
    if P:
        xy = np.array([(p[0], p[1]) for p in P], float)
        under = min(float(np.hypot(xy[:, 0] - l['x'], xy[:, 1] - l['y']).min()) for l in s['lamps'])
        line = min(float(np.sqrt((xy[:, 0] - l['x']) ** 2 + (xy[:, 1] - l['y']) ** 2 + (l['z'] - 1.8) ** 2).min()) for l in s['lamps'])
        path = floor_dist(xy, s['lamps'], 1.3); axis = floor_dist(xy, s['lamps'], 0.0); ray = floor_dist(xy, s['lamps'], -1e9)
    else: under = line = path = axis = ray = INF
    B.append(dict(key=x['key'], set='second', kind=x['kind'], LZ=x['LZ'], wall=x['layout'] == 'wall', h=h, top=x['top'], top8=x['top8'], path=path, axis=axis, ray=ray, under=under, line=line,
                  group=(x['plan'], x['LZ'], x['layout']), tilt=s.get('tilt'), **{f'lane{X}': (floor_dist(xy, s['lamps'], 0, X) if P else INF) for X in LANES}, **{f'box{X}': (box_clear(xy, s['lamps'], X) if P else True) for X in BOXES}))
print(f'second set: {len(B)} configurations')

RULES = [('of record: path 1.0 x h', lambda r: r['path'] >= 1.0 * r['h'] - EPS)]
RULES += [(f'path {D} m', lambda r, D=D: r['path'] >= D - EPS) for D in (1.0, 1.25, 1.5, 1.75, 2.0, 2.5)]
RULES += [(f'axis {D} m', lambda r, D=D: r['axis'] >= D - EPS) for D in (1.0, 1.25, 1.5, 1.75, 2.0)]
RULES += [(f'axis {X} x h', lambda r, X=X: r['axis'] >= X * r['h'] - EPS) for X in (1.0,)]
RULES += [('axis 1.0 m to 3.0, 1.5 above', lambda r: r['axis'] >= (1.0 if r['LZ'] <= 3.05 else 1.5) - EPS)]      # two rows: 1 m under ceilings up to 3.0 m, 1.5 m above
RULES += [('path 1.0 m to 3.0, 1.5 above', lambda r: r['path'] >= (1.0 if r['LZ'] <= 3.05 else 1.5) - EPS)]
# 18:29, he said "i'm not sure it's always easy to find the spot on the floor a lamp points at": the line is run on in the
# direction the lamp faces with no end (to the far wall), so only the facing direction is needed
RULES += [(f'ray {D} m', lambda r, D=D: r['ray'] >= D - EPS) for D in (1.0, 1.25, 1.5)]
# 18:52, he said the lane to the far wall "seems wrong to me, someone across a big room from a diagonal lamp is getting
# barely any dose compared to someone near it": the lane is given a fixed length out from under the lamp instead
RULES += [(f'lane {X} m long, 1.5 m', lambda r, X=X: r[f'lane{X}'] >= 1.5 - EPS) for X in LANES]
RULES += [(f'lane {X} m long, 1.25 m', lambda r, X=X: r[f'lane{X}'] >= 1.25 - EPS) for X in (2.0, 3.0, 4.0)]
RULES += [(f'lane {X} m long, 2.0 m', lambda r, X=X: r[f'lane{X}'] >= 2.0 - EPS) for X in (1.0, 2.0, 3.0)]
RULES += [(f'box 3 m wide, {X} m deep', lambda r, X=X: r[f'box{X}']) for X in BOXES]      # the same as a plain box: 1.5 m to each side, X m out
RULES += [(f'under {D} m', lambda r, D=D: r['under'] >= D - EPS) for D in (1.0, 1.5, 2.0, 2.5, 3.0)]
RULES += [(f'under {X} x h', lambda r, X=X: r['under'] >= X * r['h'] - EPS) for X in (1.0, 1.5, 2.0)]
RULES += [(f'line {D} m', lambda r, D=D: r['line'] >= D - EPS) for D in (1.5, 2.0, 2.5, 3.0, 3.5)]


def tell(rows, scope=''):
    G = defaultdict(list)
    for r in rows:
        if r['set'] != 'keep-clear': G[r['group']].append(r)          # rooms as built: fixtures placed without regard to people
    print(f"  {'rule':26s} {'meet it':>8s} {'highest':>8s} {'over 4 h':>9s} {'over 4.5 h':>10s} {'over 5 h':>9s}   rooms as built that meet it (of {len(G)})")
    out = {}
    for nm, f in RULES:
        sel = [r for r in rows if f(r)]
        if not sel: print(f'  {nm:26s} none'); continue
        v = np.array([r['top'] for r in sel]); gm = sum(1 for g in G.values() if f(g[0]))
        print(f"  {nm:26s} {len(sel):8d} {100 * v.max():7.0f}% {int((v > 0.5).sum()):9d} {int((v > 0.5625).sum()):10d} {int((v > 0.625).sum()):9d}   {gm} ({100 * gm / max(len(G), 1):.0f}%)")
        out[nm] = dict(n=len(sel), highest=float(v.max()), over4=int((v > 0.5).sum()), over45=int((v > 0.5625).sum()), over5=int((v > 0.625).sum()), rooms=gm, rooms_of=len(G))
    return out


OUT = {}
for nm, rows in (('FIRST SET', A), ('SECOND SET', B)):
    for sc, sel in (('ceilings up to 3.6 m', [r for r in rows if r['LZ'] <= 3.65]), ('every ceiling height', rows),
                    ('ceilings up to 3.6 m, ceiling fixtures', [r for r in rows if r['LZ'] <= 3.65 and not r['wall']]),
                    ('ceilings up to 3.6 m, wall fixtures', [r for r in rows if r['LZ'] <= 3.65 and r['wall']]),
                    ('ceilings up to 3.0 m', [r for r in rows if r['LZ'] <= 3.05]), ('ceilings 3.2 to 3.6 m', [r for r in rows if 3.05 < r['LZ'] <= 3.65])):
        print(f'\n{nm}, {sc}: {len(sel)} configurations'); OUT[f'{nm}, {sc}'] = tell(sel)

print('\nFOUR HOURS WITH NO CONDITION, by ceiling height (rooms whose fixtures were placed without regard to people)')
for nm, rows in (('FIRST SET', [r for r in A if r['set'] != 'keep-clear']), ('SECOND SET', B)):
    print(f' {nm}')
    for z in sorted({r['LZ'] for r in rows}):
        for lay, sel in (('ceiling', [r for r in rows if r['LZ'] == z and not r['wall']]), ('wall', [r for r in rows if r['LZ'] == z and r['wall']])):
            if sel:
                v = np.array([r['top'] for r in sel])
                print(f"   {z} m {lay:8s} {len(sel):5d} | highest {100 * v.max():3.0f}%, over 4 h {int((v > 0.5).sum()):4d} ({100 * (v > 0.5).mean():4.1f}%), over 4.5 h {int((v > 0.5625).sum()):4d}, over 5 h {int((v > 0.625).sum()):4d}, over 6 h {int((v > 0.75).sum()):3d}"
                      f" | kinds over 4 h: {', '.join(sorted({r['kind'] for r in sel if r['top'] > 0.5})) or 'none'}")

print('\nNEAREST MISSES under the simple candidates (ceilings up to 3.6 m), ten highest each')
for nm, f in (('path 1.5 m', lambda r: r['path'] >= 1.5 - EPS), ('axis 1.5 m', lambda r: r['axis'] >= 1.5 - EPS), ('axis 1.25 m', lambda r: r['axis'] >= 1.25 - EPS), ('under 2.0 m', lambda r: r['under'] >= 2.0)):
    print(f' {nm}')
    for r in sorted([r for r in A + B if r['LZ'] <= 3.65 and f(r)], key=lambda r: -r['top'])[:10]:
        print(f"   {r['key']:38s} {r['set']:11s} {r['kind']:20s} {r['LZ']} m {'wall' if r['wall'] else 'ceiling':7s} {100 * r['top']:3.0f}% | h {r['h']:.2f} m, to the line {r['path']:.2f} m, to the axis line {r['axis']:.2f} m, under {r['under']:.2f} m, straight line {r['line']:.2f} m")
json.dump(OUT, open(os.path.join(HERE, 'results', 'simple_rule.json'), 'w'), indent=1)

# ---- 18:52: people in line with a tilted fixture but beyond a short lane (his point: they get barely any dose)
print('\nIN LINE WITH A FIXTURE BUT FAR FROM IT (ceilings up to 3.6 m): configurations with an all-day place within 1.5 m of the line a fixture')
print('faces along, none of them inside the first X metres (lane X m long met, endless lane not met)')
for X in (2.5, 3.0):
    for nm, rows in (('first set', A), ('second set', B)):
        sel = [r for r in rows if r['LZ'] <= 3.65 and r[f'lane{X}'] >= 1.5 - EPS and r['ray'] < 1.5 - EPS]
        if sel:
            v = np.array([r['top'] for r in sel]); print(f"  lane {X} m, {nm}: {len(sel)} configurations, median share {100 * np.median(v):.0f}%, highest {100 * v.max():.0f}%, over four hours {int((v > 0.5).sum())}")
print('the two first-set configurations over four hours with a lane 2.0 m long:')
for r in sorted([r for r in A if r['LZ'] <= 3.65 and r['lane2.0'] >= 1.5 - EPS and r['top'] > 0.5], key=lambda r: -r['top']):
    print(f"   {r['key']:38s} {r['set']:11s} {r['kind']:10s} {r['LZ']} m, h {r['h']:.2f} m, tilt {r['tilt']}: {100 * r['top']:.0f}% | nearest all-day place {r['ray']:.2f} m from the line, {r['under']:.2f} m from under the fixture")

# ---- 19:44, he answered the 3 x 4.5 m box with "Hmm". That box is sized for 3.6 m ceilings and throws out most rooms with
# ordinary ceilings that were in fact fine. How small can the box be when the rule is kept to ordinary ceilings?
def places_of(r): return stationed(V1[r['key']]) if r['set'] != 'second' else np.array([(p[0], p[1]) for p in rooms2.all_day_places(R[r['key']])], float)
def lamps_of(r): return (V1[r['key']] if r['set'] != 'second' else R[r['key']])['lamps']
print('\nSMALL BOXES UNDER ORDINARY CEILINGS: box in front of a tilted fixture `half` m to each side and `depth` m out, circle of radius `half` under a ceiling fixture')
for zmax, znm in ((2.75, 'ceilings up to 2.7 m'), (3.05, 'ceilings up to 3.0 m')):
    for nm, rows in (('FIRST SET', A), ('SECOND SET', B)):
        sel = [r for r in rows if r['LZ'] <= zmax]; G = defaultdict(list)
        for r in sel:
            if r['set'] != 'keep-clear': G[r['group']].append(r)
        geo = {r['key']: (places_of(r), lamps_of(r)) for r in sel}
        v0 = np.array([r['top'] for r in sel]); print(f" {nm}, {znm}: {len(sel)} configurations, {len(G)} rooms as built; with no condition: highest {100 * v0.max():.0f}%, over four hours {int((v0 > 0.5).sum())}")
        for half in (0.5, 0.75, 1.0, 1.25, 1.5):
            for depth in (1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5):
                ok = {k: (len(P) == 0 or box_clear(P, L, depth, half)) for k, (P, L) in geo.items()}
                met = [r for r in sel if ok[r['key']]]; v = np.array([r['top'] for r in met]); gm = sum(1 for g in G.values() if ok[g[0]['key']])
                print(f"   {half:4.2f} m each side, {depth:3.1f} m out: {len(met):5d} meet it, highest {100 * v.max():3.0f}%, over four hours {int((v > 0.5).sum()):3d} | rooms as built that meet it {gm} ({100 * gm / len(G):.0f}%)")
                if (half, depth) == (0.75, 2.5):
                    for r in sorted([r for r in met if r['top'] > 0.5], key=lambda r: -r['top'])[:8]:
                        P, L = geo[r['key']]; near = []
                        for l in L:                                  # the all-day place nearest this fixture's line: how far out, how far to the side
                            ax, ay = float(l['aimx']) - l['x'], float(l['aimy']) - l['y']; ah = math.hypot(ax, ay)
                            if ah < 1e-6: continue
                            al = (P[:, 0] - l['x']) * ax / ah + (P[:, 1] - l['y']) * ay / ah; pe = np.abs((P[:, 0] - l['x']) * ay / ah - (P[:, 1] - l['y']) * ax / ah); m = (pe < 0.75) & (al > 0)
                            near += [(round(float(a), 2), round(float(p), 2)) for a, p in zip(al[m], pe[m])]
                        print(f"        over: {r['key']:36s} {100 * r['top']:.0f}% tilt {r['tilt']} h {r['h']:.2f} | places in line (m out, m to the side): {sorted(near)[:4]}")
