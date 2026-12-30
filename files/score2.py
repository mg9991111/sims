"""Scores the second-generation run (results/v2/*.json from run2.py; rooms from rooms2.py). 2026-12-18.

Share = the most exposed person's worst day in 250 over the dose from eight hours at the brightest point of the 1.8 m
plane. N hours holds when share <= N / 8. Two readings of a day: the whole time the room is open (9 to 12 h), and the
worst eight hours in a row.

Clearance rule: no all-day place nearer than X x h, measured ALONG THE FLOOR, to any fixture's line. h = fixture height
above standing head height (fixture z - 1.8 m). The line of a ceiling fixture is the spot under it; the line of a tilted
wall fixture runs along the floor from under the fixture to where the centre of its beam comes down to seated head
height (1.3 m). All-day places come from rooms2.all_day_places (the same fields people2.py seats and stations people by).

py score2.py  ->  printed tables (logs/score2.txt when redirected), results/score2.json
"""
import glob, json, math, os, sys
from collections import Counter, defaultdict
import numpy as np
import rooms2

HERE = os.path.dirname(os.path.abspath(__file__))
R = {s['key']: s for s in rooms2.rooms()}


def clearance(s):
    """smallest floor distance (m) from any all-day place to any fixture's line; inf when the room has no all-day place"""
    P = rooms2.all_day_places(s)
    if not P: return float('inf'), 0
    xy = np.array([(p[0], p[1]) for p in P], float); best = float('inf')
    for l in s['lamps']:
        ax, ay, az = float(l['aimx']) - l['x'], float(l['aimy']) - l['y'], float(l['aimz']) - l['z']
        dx = xy[:, 0] - l['x']; dy = xy[:, 1] - l['y']; ah = math.hypot(ax, ay)
        if ah < 1e-6: d = np.hypot(dx, dy)
        else:
            L = (l['z'] - 1.3) * ah / max(-az, 1e-6); ux, uy = ax / ah, ay / ah
            t = np.clip(dx * ux + dy * uy, 0, L); d = np.hypot(dx - t * ux, dy - t * uy)
        best = min(best, float(d.min()))
    return best, len(P)


rows = []; files = sorted(glob.glob(os.path.join(HERE, 'results', 'v2', '*.json')))
for f in files:
    for k, r in json.load(open(f)).items():
        s = R[k]; w = r['worst_by_day']; i = int(np.argmax(w['share'])); i8 = int(np.argmax(w['share_w8'])); c, npl = clearance(s); h = s['fix_z'] - 1.8
        rows.append(dict(key=k, plan=r['plan'], kind=r['kind'], LZ=r['LZ'], layout=r['layout'], lamp=r['lamp'], fix_z=r['fix_z'], h=round(h, 2), n_fix=r['n_fix'], m2=r['m2_per_fixture'],
                         day_h=r['day_h'], top=w['share'][i], top8=w['share_w8'][i8], who=w['who'][i], who8=w['who_w8'][i8], longest_h=r['hours']['max'],
                         clear=None if math.isinf(c) else round(c, 2), clear_x=99.0 if math.isinf(c) else round(c / h, 3), places=npl))
plans_done = sorted({x['plan'] for x in rows}); missing = sorted({s['plan'] for s in R.values()} - set(plans_done))
print(f"{len(rows)} configurations of {len(R)}, {len(plans_done)} floor plans of {len({s['plan'] for s in R.values()})}" + (f"; NOT RUN: {' '.join(missing)}" if missing else ''))


def tell(name, sel, w=34):
    if not sel: print(f'  {name:{w}s} none'); return
    a = np.array([x['top'] for x in sel]); b = np.array([x['top8'] for x in sel])
    print(f"  {name:{w}s} {len(sel):5d} | whole day: median {100 * np.median(a):3.0f}% highest {100 * a.max():3.0f}%, over 4 h {int((a > 0.5).sum()):4d} ({100 * (a > 0.5).mean():4.1f}%), over 6 h {int((a > 0.75).sum()):3d}"
          f" | worst eight hours: highest {100 * b.max():3.0f}%, over 4 h {int((b > 0.5).sum()):4d} ({100 * (b > 0.5).mean():4.1f}%), over 6 h {int((b > 0.75).sum()):3d}")


KINDS = list(rooms2.N_PLANS)
print('\nALL'); tell('all', rows)
print('\nBY KIND OF ROOM')
for k in KINDS: tell(f"{k} (open {rooms2.DAY_H[k]} h)", [x for x in rows if x['kind'] == k])
print('\nBY CEILING HEIGHT')
for z in sorted({x['LZ'] for x in rows}): tell(f'{z} m', [x for x in rows if x['LZ'] == z])
print('\nBY MOUNTING AND LAMP FILE')
for lay in ('wall', 'ceiling'):
    tell(lay, [x for x in rows if x['layout'] == lay])
    for lk in sorted({x['lamp'] for x in rows if x['layout'] == lay}): tell(f'   {lk}', [x for x in rows if x['layout'] == lay and x['lamp'] == lk])
print('\nBY FLOOR AREA PER FIXTURE')
for nm, lo, hi in (('under 16 m2', 0, 16), ('16 to 20 m2', 16, 20), ('20 to 26 m2', 20, 26), ('26 to 33 m2', 26, 33), ('over 33 m2', 33, 1e9)): tell(nm, [x for x in rows if lo <= x['m2'] < hi])

print('\nCLEARANCE RULE: no all-day place within X x h (floor distance) of any fixture\'s line')
for nm, sel in (('every ceiling height', rows), ('ceilings up to 3.6 m', [x for x in rows if x['LZ'] <= 3.65]), ('ceilings of 4.0 and 4.5 m', [x for x in rows if x['LZ'] > 3.65]),
                ('wall fixtures', [x for x in rows if x['layout'] == 'wall']), ('ceiling fixtures', [x for x in rows if x['layout'] == 'ceiling'])):
    print(f' {nm}')
    for X in (0.5, 0.75, 1.0, 1.25, 1.5, 2.0): tell(f'met at {X} x h', [x for x in sel if x['clear_x'] >= X])
    tell('not met at 1.0 x h', [x for x in sel if x['clear_x'] < 1.0])
print(' by kind of room, met at 1.0 x h')
for k in KINDS: tell(k, [x for x in rows if x['kind'] == k and x['clear_x'] >= 1.0])
print(' by kind of room, not met at 1.0 x h')
for k in KINDS: tell(k, [x for x in rows if x['kind'] == k and x['clear_x'] < 1.0])

print('\nWHO IS THE MOST EXPOSED PERSON where four hours fails (whole day)')
for nm, sel in (('rule met at 1.0 x h', [x for x in rows if x['clear_x'] >= 1.0 and x['top'] > 0.5]), ('rule not met', [x for x in rows if x['clear_x'] < 1.0 and x['top'] > 0.5])):
    print(f"  {nm}: {len(sel)} |", ', '.join(f'{r} {n}' for r, n in Counter(x['who'] for x in sel).most_common()))
print('WHO where four hours fails (worst eight hours in a row)')
for nm, sel in (('rule met at 1.0 x h', [x for x in rows if x['clear_x'] >= 1.0 and x['top8'] > 0.5]), ('rule not met', [x for x in rows if x['clear_x'] < 1.0 and x['top8'] > 0.5])):
    print(f"  {nm}: {len(sel)} |", ', '.join(f'{r} {n}' for r, n in Counter(x['who8'] for x in sel).most_common()))

G = defaultdict(list)
for x in rows: G[(x['plan'], x['LZ'], x['layout'])].append(x)
print(f'\nROOMS AS BUILT (floor plan x ceiling x mounting: {len(G)}). The fixtures were placed without regard to where people are.')
for nm, sel in (('all', list(G.values())), ('wall fixtures', [g for (p, z, l), g in G.items() if l == 'wall']), ('ceiling fixtures', [g for (p, z, l), g in G.items() if l == 'ceiling'])):
    n = len(sel); met = [g for g in sel if g[0]['clear_x'] >= 1.0]; ok4 = [g for g in sel if max(x['top'] for x in g) <= 0.5]; ok48 = [g for g in sel if max(x['top8'] for x in g) <= 0.5]
    print(f"  {nm:18s} {n:4d} | meet the rule at 1.0 x h: {len(met)} ({100 * len(met) / n:.0f}%) | four hours holds for every lamp file with no condition: whole day {len(ok4)} ({100 * len(ok4) / n:.0f}%), worst eight hours {len(ok48)} ({100 * len(ok48) / n:.0f}%)")
print('  by kind of room: meet the rule at 1.0 x h')
for k in KINDS:
    sel = [g for g in G.values() if g[0]['kind'] == k]
    if sel: print(f"    {k:11s} {sum(1 for g in sel if g[0]['clear_x'] >= 1.0):3d} of {len(sel):3d}")

over6 = sorted([x for x in rows if x['top'] > 0.75], key=lambda x: -x['top'])
print(f'\nOVER SIX HOURS, whole day: {len(over6)}')
for x in over6:
    print(f"   {x['key']:34s} {100 * x['top']:3.0f}% (worst eight hours {100 * x['top8']:3.0f}%) {x['who']:22s} longest stay {x['longest_h']:.1f} h | {x['m2']} m2 a fixture | nearest all-day place "
          + (f"{x['clear']:.1f} m = {x['clear_x']:.2f} x h" if x['clear'] is not None else 'none in the room'))
met4 = sorted([x for x in rows if x['clear_x'] >= 1.0 and x['top'] > 0.5], key=lambda x: -x['top'])
print(f'\nRULE MET AT 1.0 x h BUT OVER FOUR HOURS, whole day: {len(met4)} (the 40 highest)')
for x in met4[:40]:
    print(f"   {x['key']:34s} {100 * x['top']:3.0f}% (worst eight hours {100 * x['top8']:3.0f}%) {x['who']:26s} | {x['m2']} m2 a fixture | nearest all-day place "
          + (f"{x['clear']:.1f} m = {x['clear_x']:.2f} x h" if x['clear'] is not None else 'none in the room'))
json.dump(rows, open(os.path.join(HERE, 'results', 'score2.json'), 'w'))
