"""Which simple conformance rule covers the most exposed simulated occupant in every room? (asked 2026-12-17)

py rule_test.py            (CPU, about a minute; reads the cached 1.8 m planes and the 250-day exposure results)

All 2,772 configurations: the three hand-built rooms at ten ceilings (results/badge_multi_var*.json) and the 24
generated rooms at four ceilings (results/badge_multi_var_random.json).
Everything is a share of today's assumed dose (eight hours at the brightest point of the 1.8 m plane, skin or eye
plane, whichever is closer to its limit). A rule gives a cap on that share; the rule holds in a configuration when the
most exposed person's worst day in 250 is at or under the cap. 1 / cap is how many times today's output would conform.

Field numbers per configuration (from the same 1.8 m planes an installer already computes):
  mean, p50..p99   the average and percentiles of the plane
  top10            the average over the brightest tenth of the plane
  stay_r           the brightest value within r metres of any place a person stays: seats, the reception desk, the
                   teacher's zone, and the office's named standing spots (printer, coffee, aisle)
Output: results/rule_test.json (per-configuration numbers) and the printed tables.
"""
import os, json, sys
import numpy as np
import scenarios as S

HERE = os.path.dirname(os.path.abspath(__file__))
TAG = sys.argv[1] if len(sys.argv) > 1 else ''          # py rule_test.py random2: the second generated set alone (results/badge_multi_var_random2.json),
OUTF = 'rule_test' + ('_' + TAG if TAG else '') + '.json'   # written to results/rule_test_random2.json so the 2,772 the rules were chosen from stay as they were
R = {}
for f in (('badge_multi_var_' + TAG,) if TAG else ('badge_multi_var', 'badge_multi_var_heights', 'badge_multi_var_heights2', 'badge_multi_var_random')):
    R.update(json.load(open(os.path.join(HERE, 'results', f + '.json'))))


def worst(r):
    m = r['meta']
    a = np.array(r['worst_by_day']['skin_h']) / m['icnirp'][0]; b = np.array(r['worst_by_day']['eye_worst']) / m['icnirp'][1]
    return np.maximum(a, b) / r['check_icnirp']


def stay_points(s):
    pts = [(q['x'], q['y']) for q in s['seats']] + [(q['x'], q['y']) for q in s.get('spots', [])]
    if 'desk' in s: pts.append((s['desk']['x'], s['desk']['y']))
    if 'teacher_zone' in s:
        x0, x1, y0, y1 = s['teacher_zone']
        pts += [(x, y) for x in np.arange(x0, x1 + 1e-6, 0.25) for y in np.arange(y0, y1 + 1e-6, 0.25)]
    return np.array(pts)


rows = []
for i, (k, r) in enumerate(R.items()):
    s = S.SCENARIOS[k]; f = np.load(os.path.join(HERE, 'cache', f'fields_{k}.npz')); L = f['tlv_icnirp']
    fld = np.maximum(f['skin8h'].sum(0) / L[0], f['eye8h'].sum(0) / L[1]); fld = fld / fld.max()
    X, Y = np.meshgrid(f['skin_x'], f['skin_y'], indexing='ij'); P = stay_points(s)
    d = np.sqrt((X[..., None] - P[:, 0]) ** 2 + (Y[..., None] - P[:, 1]) ** 2).min(-1)
    w = worst(r); v = np.sort(fld.ravel())
    row = dict(key=k, set='generated' if k.startswith('rnd') else 'generated 2' if k.startswith('rnv') else 'hand-built', LZ=s['LZ'], layout=s['layout'], kind=s['kind'],
               worst=float(w.max()), mean=float(v.mean()), top10=float(v[int(0.9 * len(v)):].mean()))
    for q in (50, 75, 90, 95, 99): row[f'p{q}'] = float(np.percentile(v, q))
    for rad in (0.3, 0.6, 1.0, 1.5):
        m = d <= max(rad, 0.5 * (f['skin_x'][1] - f['skin_x'][0]) * 1.5)
        row[f'stay_{rad}'] = float(fld[m].max())
    rows.append(row)
    if i % 400 == 0: print(i, 'of', len(R), flush=True)
json.dump(rows, open(os.path.join(HERE, 'results', OUTF), 'w'), indent=1)

A = {k: np.array([x[k] for x in rows]) for k in rows[0] if k not in ('key', 'set', 'layout', 'kind')}
LZ = A['LZ']; w = A['worst']; n = len(w)
bands = [('up to 2.7 m', LZ <= 2.7), ('2.8 to 3.0 m', (LZ > 2.7) & (LZ <= 3.0)), ('3.2 to 3.4 m', (LZ > 3.0) & (LZ <= 3.4)), ('3.6 to 3.8 m', LZ > 3.4)]
print('\n%d configurations; by ceiling band: %s' % (n, ', '.join('%s %d' % (b, m.sum()) for b, m in bands)))


def show(name, cap):
    cap = np.minimum(cap, 1.0); fail = w > cap + 1e-9
    over = (w / cap)[fail]
    print('%-58s fails %4d (%4.1f%%) | %s | output x median %.2f (2.7 m %.2f, 3.0 m %.2f, 3.3 m %.2f, 3.6 m %.2f) | worst overshoot %s'
          % (name, fail.sum(), 100 * fail.mean(), ' '.join('%3d' % (fail & m).sum() for _, m in bands), np.median(1 / cap),
             np.median(1 / cap[LZ == 2.7]), np.median(1 / cap[LZ == 3.0]), np.median(1 / cap[LZ == 3.3]), np.median(1 / cap[LZ == 3.6]),
             ('%.0f%%' % (100 * (over.max() - 1))) if fail.any() else '-'))


print('fails by band in the order: ' + ' | '.join(b for b, _ in bands))
print('\n-- a fixed number of hours at the brightest point')
for T in (4, 5, 6, 6.5, 7): show('%g h at the brightest point' % T, np.full(n, T / 8))
print('\n-- eight hours at a percentile or average of the head-height plane')
for q in (90, 95, 99): show('8 h at the %dth percentile of the plane' % q, A[f'p{q}'])
show('8 h at the average of the brightest tenth', A['top10'])
for kf in (2, 3, 4, 6): show('8 h at %d x the plane average' % kf, kf * A['mean'])
print('\n-- eight hours at the brightest place where a person stays (within r metres)')
for rad in (0.3, 0.6, 1.0, 1.5): show('8 h at brightest stay place, r = %.1f m' % rad, A[f'stay_{rad}'])
print('\n-- the larger of that and T hours at the brightest point')
for rad in (0.6, 1.0, 1.5):
    for T in (2, 3, 4): show('larger of stay place (r %.1f) and %d h at brightest point' % (rad, T), np.maximum(A[f'stay_{rad}'], T / 8))
print('\n-- eight hours at the brightest stay place PLUS T hours at the brightest point')
for rad in (0.6, 1.0):
    for T in (1, 2, 3): show('stay place (r %.1f) + %d h at brightest point' % (rad, T), A[f'stay_{rad}'] + T / 8)
print('\n-- eight hours at the plane average PLUS T hours at the brightest point')
for T in (1, 2, 3, 4): show('plane average + %d h at brightest point' % T, A['mean'] + T / 8)
for T in (2, 3, 4): show('2 x plane average + %d h at brightest point' % T, 2 * A['mean'] + T / 8)
print('\n-- half-and-half: four hours at the brightest point plus four hours at X')
show('4 h at brightest point + 4 h at the plane average', 0.5 + 0.5 * A['mean'])
show('4 h at brightest point + 4 h at brightest stay place (1.0)', 0.5 + 0.5 * A['stay_1.0'])
show('3 h at brightest point + 5 h at the plane average', 3 / 8 + 5 / 8 * A['mean'])
show('3 h at brightest point + 5 h at brightest stay place (1.0)', 3 / 8 + 5 / 8 * A['stay_1.0'])
show('2 h at brightest point + 6 h at brightest stay place (1.0)', 2 / 8 + 6 / 8 * A['stay_1.0'])

print('\nneeded hours at the brightest point on top of eight hours at X, to cover every configuration:')
for name, base in (('plane average', A['mean']), ('2 x plane average', 2 * A['mean']), ('stay place r 0.6', A['stay_0.6']), ('stay place r 1.0', A['stay_1.0'])):
    need = 8 * np.clip(w - base, 0, None)
    print('  %-20s all: %.2f h | 99th pct %.2f h | by band: %s' % (name, need.max(), np.percentile(need, 99), ', '.join('%s %.2f' % (b, need[m].max()) for b, m in bands)))
