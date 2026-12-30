"""Time-split rules: T hours at the brightest point and the rest of the eight at the brightest place a person stays,
with that place assessed at the head height of the person using it (asked 2026-12-17; follows rule_test.py).

py rule_test2.py           (CPU, several minutes the first time: reads every cached fluence volume; then cached)

Stay-place doses are computed exactly as badge_multi.py scores a person (skin: horizontal plane at the head point; eye:
vertical plane facing each fixture, sources above 40 degrees elevation excluded), for a person there all eight hours:
  used     seats at seated head height (1.3 m); the teacher's zone standing (1.8 m); the reception desk seated
  used+    the same, plus office seats and the reception desk also standing (standing desks, check-in at the counter)
  stand    every stay place standing (1.8 m), office standing spots included
All as a share of today's assumed dose. Output: results/rule_test2.json and printed tables.
"""
import os, json, sys
import numpy as np
from scipy.ndimage import map_coordinates
import scenarios as S

HERE = os.path.dirname(os.path.abspath(__file__)); DX = 0.1; TAN40 = np.tan(np.radians(40)); DAY_S = S.DAY_S
TAG = ('_' + sys.argv[1]) if len(sys.argv) > 1 else ''     # py rule_test2.py random2: the second generated set alone, kept in its own files
OUT = os.path.join(HERE, 'results', f'rule_test2{TAG}.json')
base = {x['key']: x for x in json.load(open(os.path.join(HERE, 'results', f'rule_test{TAG}.json')))}


def at(vol, p): return map_coordinates(vol, (p / DX - 0.5).T, order=1, mode='nearest')


def places(s):
    seats = [(q['x'], q['y']) for q in s['seats']]; desk = [(s['desk']['x'], s['desk']['y'])] if 'desk' in s else []
    if s['kind'] == 'waiting': desk.append((s['desk']['x'] - 0.9, s['desk']['y']))     # the second receptionist's seat (agents_var.py, a quarter of days); left out until 12-18 04:00
    spots = [(q['x'], q['y']) for q in s.get('spots', [])]; tz = []
    if 'teacher_zone' in s:
        x0, x1, y0, y1 = s['teacher_zone']; tz = [(x, y) for x in np.arange(x0, x1 + 1e-6, 0.25) for y in np.arange(y0, y1 + 1e-6, 0.25)]
    sit = [(x, y, 1.3) for x, y in seats + desk]; std_used = [(x, y, 1.8) for x, y in tz]
    std_plus = std_used + ([(x, y, 1.8) for x, y in seats] if s['kind'] == 'office' else []) + [(x, y, 1.8) for x, y in desk]
    std_all = [(x, y, 1.8) for x, y in seats + desk + spots + tz]
    return dict(used=np.array(sit + std_used), usedp=np.array(sit + std_plus), stand=np.array(std_all))


def share_at(P, lamps, vols, L, assumed):
    hz = ez = 0.0
    for l, vol in zip(lamps, vols):
        v = np.array([l['x'], l['y'], l['z']]) - P; d = np.linalg.norm(v, axis=1); dh = np.hypot(v[:, 0], v[:, 1])
        F = at(vol, P); hz = hz + F * np.clip(v[:, 2], 0, None) / d; ez = ez + F * (dh / d) * ((v[:, 2] / np.maximum(dh, 1e-6)) <= TAN40)
    return float(np.maximum(hz * DAY_S / 1000 / L[0], ez * DAY_S / 1000 / L[1]).max() / assumed)


if os.path.exists(OUT): rows = json.load(open(OUT))
else:
    rows = []
    for i, (k, b) in enumerate(base.items()):
        s = S.SCENARIOS[k]; f = np.load(os.path.join(HERE, 'cache', f'fields_{k}.npz')); L = f['tlv_icnirp']
        assumed = max(f['skin8h'].sum(0).max() / L[0], f['eye8h'].sum(0).max() / L[1]); vols = f['vols']; P = places(s)
        r = dict(b); r.update({n: share_at(p, s['lamps'], vols, L, assumed) for n, p in P.items()})
        rows.append(r)
        if i % 200 == 0: print(i, 'of', len(base), flush=True)
    json.dump(rows, open(OUT, 'w'), indent=1)

A = {k: np.array([x[k] for x in rows]) for k in ('LZ', 'worst', 'used', 'usedp', 'stand', 'mean')}
gen = np.array([x['set'] == 'generated' for x in rows]); LZ = A['LZ']; w = A['worst']; n = len(w)
bands = [('up to 2.7 m', LZ <= 2.7), ('2.8 to 3.0 m', (LZ > 2.7) & (LZ <= 3.0)), ('3.2 to 3.4 m', (LZ > 3.0) & (LZ <= 3.4)), ('3.6 to 3.8 m', LZ > 3.4)]
print('%d configurations. Brightest stay place as a share of the assumed dose, median (95th pct, max):' % n)
for nm in ('used', 'usedp', 'stand'):
    print('  %-6s %s' % (nm, ' | '.join('%s %.0f%% (%.0f, %.0f)' % (b, 100 * np.median(A[nm][m]), 100 * np.percentile(A[nm][m], 95), 100 * A[nm][m].max()) for b, m in bands)))
print('most exposed person exceeds eight hours at the brightest stay place in: ' + ', '.join('%s %d' % (nm, (w > A[nm]).sum()) for nm in ('used', 'usedp', 'stand')))


def show(name, cap):
    cap = np.minimum(cap, 1.0); fail = w > cap + 1e-9; over = (w / cap)[fail]
    print('%-62s fails %4d (%4.1f%%) | %s | output x median %.2f (2.7 m %.2f, 3.0 m %.2f, 3.3 m %.2f, 3.6 m %.2f) | worst overshoot %s'
          % (name, fail.sum(), 100 * fail.mean(), ' '.join('%3d' % (fail & m).sum() for _, m in bands), np.median(1 / cap),
             np.median(1 / cap[LZ == 2.7]), np.median(1 / cap[LZ == 3.0]), np.median(1 / cap[LZ == 3.3]), np.median(1 / cap[LZ == 3.6]),
             ('%.0f%%' % (100 * (over.max() - 1))) if fail.any() else '-'))


print('\nfails by band in the order: ' + ' | '.join(b for b, _ in bands))
for nm, label in (('used', 'place as used'), ('usedp', 'as used + standing desks'), ('stand', 'standing at every place')):
    print('\n-- %s' % label)
    for T in (1, 2, 3, 4): show('%d h at brightest point + %d h at brightest stay place' % (T, 8 - T), T / 8 + (1 - T / 8) * A[nm])
    for T in (2, 3, 4): show('larger of 8 h at brightest stay place and %d h at brightest point' % T, np.maximum(A[nm], T / 8))
    need = 8 * np.clip(w - A[nm], 0, None) / np.clip(1 - A[nm], 1e-9, None)
    print('   hours at the brightest point needed (rest at the stay place) to cover all: %.2f h; 99th pct %.2f; by band %s'
          % (need.max(), np.percentile(need, 99), ', '.join('%s %.2f' % (b, need[m].max()) for b, m in bands)))
