"""Summary of the 24 generated rooms (results/badge_multi_var_random.json), 12-17.

Share = the most exposed person's dose as a share of the assumed dose (eight hours at the brightest point at head
height), the same definition as results/height_summary10.json. "Over half" = someone over the limit on at least one of
the 250 days if the output were doubled.
Writes results/random_summary.json and prints the tables.
"""
import json
import numpy as np
import scenarios as S

R = json.load(open('results/badge_multi_var_random.json'))


def share(r):
    m = r['meta']
    a = np.array(r['worst_by_day']['skin_h']) / m['icnirp'][0]
    b = np.array(r['worst_by_day']['eye_worst']) / m['icnirp'][1]
    return np.maximum(a, b) / r['check_icnirp']


rows = []
for k, r in R.items():
    s = S.SCENARIOS[k]; sh = share(r)
    rows.append(dict(key=k, room=k[:6], kind=s['kind'], LZ=s['LZ'], layout=s['layout'], lamp=s['lamp_key'],
                     wall=s['wall_layout'], tilt=s['wall_tilt'], n_ceiling=s['n_ceiling'], LX=s['LX'], LY=s['LY'],
                     top=float(sh.max()), days_over_half=int((sh > 0.5).sum()), med=float(np.median(sh))))


def line(label, sel):
    v = np.array([x['top'] for x in sel])
    if not len(v): return None
    rooms_over = len({x['room'] for x in sel if x['top'] > 0.5})
    d = dict(label=label, n=len(v), median=float(np.median(v)), p95=float(np.percentile(v, 95)), highest=float(v.max()),
             over_half=int((v > 0.5).sum()), rooms_over=rooms_over, rooms=len({x['room'] for x in sel}))
    print('%-34s n %4d | median %4.1f%% | 95th %4.1f%% | highest %5.1f%% | over half %4d (%4.1f%%) in %2d of %2d rooms'
          % (label, d['n'], 100 * d['median'], 100 * d['p95'], 100 * d['highest'], d['over_half'], 100 * d['over_half'] / d['n'],
             rooms_over, d['rooms']))
    return d


out = dict(n=len(rows), tables={})
print(len(rows), 'configurations')
for name, lay in (('wall fixtures, tilted', 'T60'), ('ceiling fixtures, straight down', 'down')):
    print('\n' + name)
    t = []
    for LZ in (2.7, 3.0, 3.3, 3.6):
        t.append(line('ceiling %.1f m' % LZ, [x for x in rows if x['layout'] == lay and x['LZ'] == LZ]))
    out['tables'][name] = t

print('\nwall fixtures by tilt (degrees from straight down)')
t = []
for tilt in (45, 60, 75):
    for LZ in (2.7, 3.0, 3.3, 3.6):
        t.append(line('tilt %d, ceiling %.1f m' % (tilt, LZ), [x for x in rows if x['layout'] == 'T60' and x['tilt'] == tilt and x['LZ'] == LZ]))
out['tables']['by tilt'] = t

print('\nwall fixtures by position')
t = []
for w in sorted({x['wall'] for x in rows}):
    for LZ in (2.7, 3.0, 3.3, 3.6):
        t.append(line('%s, ceiling %.1f m' % (w, LZ), [x for x in rows if x['layout'] == 'T60' and x['wall'] == w and x['LZ'] == LZ]))
out['tables']['by wall position'] = t

print('\nceiling fixtures by number')
t = []
for n in (1, 2, 4, 6):
    for LZ in (2.7, 3.0, 3.3, 3.6):
        t.append(line('%d fixtures, ceiling %.1f m' % (n, LZ), [x for x in rows if x['layout'] == 'down' and x['n_ceiling'] == n and x['LZ'] == LZ]))
out['tables']['by ceiling count'] = t

print('\nby kind of room')
t = []
for kind in ('office', 'classroom', 'waiting'):
    for lay in ('T60', 'down'):
        for LZ in (2.7, 3.0, 3.3, 3.6):
            t.append(line('%s %s %.1f m' % (kind, lay, LZ), [x for x in rows if x['kind'] == kind and x['layout'] == lay and x['LZ'] == LZ]))
out['tables']['by kind'] = t

print('\nhours at the brightest point per metre of fixture height above head height (highest configuration)')
for lay in ('T60', 'down'):
    for LZ in (2.7, 3.0, 3.3, 3.6):
        v = [x['top'] for x in rows if x['layout'] == lay and x['LZ'] == LZ]
        print('  %-5s %.1f m: %.2f h per metre (%.1f h)' % (lay, LZ, 8 * max(v) / (LZ - 1.9), 8 * max(v)))

print('\nworst twelve configurations')
for x in sorted(rows, key=lambda x: -x['top'])[:12]:
    print('  %-34s %-9s %4.1f x %4.1f  walls %-11s tilt %d  ceiling n %d | %5.1f%% | days over half %d of 250'
          % (x['key'], x['kind'], x['LX'], x['LY'], x['wall'], x['tilt'], x['n_ceiling'], 100 * x['top'], x['days_over_half']))

print('\nrooms at 2.7 and 3.0 m with any configuration over half')
for LZ in (2.7, 3.0):
    for lay in ('T60', 'down'):
        sel = [x for x in rows if x['LZ'] == LZ and x['layout'] == lay and x['top'] > 0.5]
        by = {}
        for x in sel: by.setdefault(x['room'], []).append(x)
        for room, xs in sorted(by.items()):
            x0 = xs[0]
            print('  %.1f m %-4s %s %-9s %4.1f x %4.1f walls %-11s tilt %d n_ceiling %d: %d of 11 lamp files over, highest %.1f%%, most days over %d'
                  % (LZ, lay, room, x0['kind'], x0['LX'], x0['LY'], x0['wall'], x0['tilt'], x0['n_ceiling'], len(xs),
                     100 * max(x['top'] for x in xs), max(x['days_over_half'] for x in xs)))

out['rows'] = rows
json.dump(out, open('results/random_summary.json', 'w'), indent=1)
