"""His question 2026-12-19 12:02, quoting the recommended rule (seated assumption; no all-day seat or post within 1 m of
the lamp's line; line = spot under a ceiling lamp or the first 4.5 m in the direction a wall lamp faces; ceilings up to
3 m): "Can we simplify this further?" Which parts can go, on stored results (rule_rows.py). No new runs.

Assumption throughout: eight hours at the brightest point at 1.3 m ("the person at the brightest spot sits there").
Each line: configurations that meet the condition, how many have somebody over the assumed dose, the nearest case as a
share of what is allowed, rooms as built that meet it, median multiple of today's output.

py rule_simplify.py        ->  logs/rule_simplify.txt when redirected
py rule_simplify.py --one  ->  sections 1 to 5 again, then 7 and 8 (his answer 12:07: removing a paragraph is worth a few
                               points of fluence): rules whose condition fits inside the sentence. logs/rule_simplify_one.txt
"""
import sys
import numpy as np
from rule_rows import rows, clear, score, line, EPS

ROWS = rows(); SIT = ('sit', 1.3)
print(f'{len(ROWS)} configurations')

print('\n1. HOW FAR OUT in front of a wall lamp (1 m to each side; 1 m around the spot under a ceiling lamp). Ceilings up to 3.0 m')
for d in (1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 1e9): print(line(f"{'to the far wall' if d > 99 else f'{d} m out'}", score(ROWS, SIT, (1.0, d, False), 3.0)))

print('\n2. HOW WIDE, 3.0 m out. Ceilings up to 3.0 m')
for hw in (0.5, 0.75, 1.0, 1.25, 1.5): print(line(f'{hw} m each side', score(ROWS, SIT, (hw, 3.0, False), 3.0)))

print('\n3. ONE NUMBER: no all-day place within D m (floor) of the spot under the lamp, whichever way it faces. Ceilings up to 3.0 m')
def near(D): return lambda r: not ((np.hypot(r['al'], r['pe']) < D - EPS).any() or (r['dn'] < D - EPS).any())
for D in (1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0): print(line(f'{D} m from under the lamp', score(ROWS, SIT, None, 3.0, test=near(D))))
print('   the same, but only the half in front of a wall lamp counts')
def front(D): return lambda r: not (((np.hypot(r['al'], r['pe']) < D - EPS) & (r['al'] >= -0.3)).any() or (r['dn'] < D - EPS).any())
for D in (2.0, 2.5, 3.0, 3.5, 4.0): print(line(f'{D} m, in front', score(ROWS, SIT, None, 3.0, test=front(D))))
print('   by tilt of the wall fixtures: 3.0 m from under the lamp')
for t in (45, 60, 75):
    sel = [r for r in ROWS if r['wall'] and r['tilt'] == t]; print(line(f'tilt {t}: 2.0 m', score(sel, SIT, None, 3.0, test=near(2.0)))); print(line(f'tilt {t}: 3.0 m', score(sel, SIT, None, 3.0, test=near(3.0))))

print('\n4. THE CEILING LIMIT: zone 1 m each side and 3.0 m out, one ceiling height at a time (over / meet, nearest)')
for zn, zone in (('1 m, 3.0 m out', (1.0, 3.0, False)), ('1 m, 3.5 m out', (1.0, 3.5, False)), ('1 m, 4.5 m out', (1.0, 4.5, False)), ('1.25 m, 3.0 m out', (1.25, 3.0, False)), ('1.5 m, 3.0 m out', (1.5, 3.0, False))):
    print(f' {zn}')
    for st in ('first', 'second'):
        t = f'   {st:6s}'
        for z in (2.4, 2.7, 3.0, 3.3, 3.6, 4.0, 4.5):
            o = score(ROWS, SIT, zone, z, z)[st]; t += f" | {z} m {o['over']:3d}/{o['meet']:4d} {100 * o['worst']:3.0f}%"
        print(t)

print('\n5. NO KEEP-CLEAR CONDITION AT ALL, by the height the dose is checked at. Ceilings up to 3.0 m')
for z in (1.5, 1.4, 1.3): print(line(f'eight hours at {z} m', score(ROWS, ('sit', z), None, 3.0)))
for n in (7, 6, 5): print(line(f'{n} hours at 1.8 m', score(ROWS, ('h', n), None, 3.0)))

if '--one' in sys.argv:
    # 12:07, his answer: "If we can remove a paragraph at a cost of a few points of fluence that is valuable in practice".
    # The paragraph is the definition of "aimed at". Rules whose condition fits inside the sentence, with whatever assumption holds.
    FAR = 1e9
    def allrooms(o):          # mean multiple of today's output over the rooms as built: the rule's multiple where the room meets the condition, today's elsewhere
        return ' | all rooms as built: ' + ', '.join(f"x{1 + o[s]['rooms'] / max(o[s]['rooms_of'], 1) * (o[s]['mult_med'] - 1):.2f}" for s in ('first', 'second'))
    print('\n7. ONE SENTENCE, NO DEFINITION. Ceilings up to 3.0 m. Condition in the sentence; the assumptions that hold are marked by "over 0" in both sets.')
    CONDS = [('no condition', None, None)] + [(f'{w} m of the line it points along', (w, FAR, False), None) for w in (0.75, 1.0, 1.25, 1.5)] + [(f'{D} m of the lamp, any direction', None, near(D)) for D in (1.0, 1.5, 2.0, 2.5, 3.0)]
    for cn, zone, test in CONDS:
        print(f' nobody stationed within {cn}' if zone or test else ' no condition')
        for an, a in (('seated, 1.3 m', ('sit', 1.3)), ('head at 1.4 m', ('sit', 1.4)), ('head at 1.5 m', ('sit', 1.5)), ('4 h', ('h', 4)), ('5 h', ('h', 5)), ('6 h', ('h', 6)), ('7 h', ('h', 7))):
            o = score(ROWS, a, zone, 3.0, test=test); print(line(an, o, 16) + allrooms(o))
    print('\n8. The one-clause strip (1 m of the line the lamp points along, no cut-off), seated, one ceiling height at a time (over / meet, nearest)')
    for w in (0.75, 1.0, 1.25):
        print(f' {w} m')
        for st in ('first', 'second'):
            t = f'   {st:6s}'
            for z in (2.4, 2.7, 3.0, 3.3, 3.6, 4.0, 4.5):
                o = score(ROWS, SIT, (w, FAR, False), z, z)[st]; t += f" | {z} m {o['over']:3d}/{o['meet']:4d} {100 * o['worst']:3.0f}%"
            print(t)
    raise SystemExit

print('\n6. NEAREST CASES, zone 1 m each side and 3.0 m out, ceilings up to 3.0 m')
for r in sorted([r for r in ROWS if r['LZ'] <= 3.05 and clear(r, 1.0, 3.0)], key=lambda r: -r['top'] / r['frac']['1.3'])[:10]:
    m = (r['al'] >= -0.3) & (r['pe'] < 1.0); far = f"{r['al'][m].min():.1f} m out" if m.any() else 'none in line'
    print(f"   {r['key']:38s} {r['set']:6s} {r['kind']:10s} {r['LZ']} m {'wall' if r['wall'] else 'ceiling':7s} tilt {r['tilt']} | share {100 * r['top']:3.0f}%, allowed {100 * r['frac']['1.3']:3.0f}% | nearest all-day place in line: {far} | {r['who']}")
