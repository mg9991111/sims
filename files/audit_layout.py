"""Audit of where the fixtures and the seats are (he asked 2026-12-18 09:43 to recheck the simulation parameters).
Counts only; no new dose runs. Reads results/aim_rule.json (every configuration's share) and the room definitions.

  1. Floor area per fixture, against Aerolamp's own sizing of one lamp per 250 sq ft (23 m2), and whether the results
     depend on it.
  2. Lamp file against mounting. Every lamp file was run both on the wall (tilted) and on the ceiling (straight down).
     Illuminate's own default mounting for each file (guv-calcs 0.7.1, lamp/lamp_configs.py, "placement"):
       wall (edge or corner)   aerolamp, beacon, nukit_lantern, uvpro222_b2, ushio_b1, ushio_b1.5, uvpro222_b1
       ceiling (downlight)     lumenizer_zone, visium; nukit_torch has no default (Illuminate then uses downlight)
       level on a wall         sterilray ("horizontal"): matches neither of the two mountings simulated
  3. Seats that sit on top of each other (generator artefacts).
  4. Staff who stand at one point all day (guard, till, counter, host stand): the dose rate at that exact point against
     the average within 1 m and within 2 m of it, from the cached fields. Shows how much pinning a standing person to a
     point matters. Tall rooms only (the only rooms with standing posts).
py audit_layout.py -> printed tables, results/audit_layout.json
"""
import json, collections
import numpy as np
import scenarios as S
import scenarios_tall, scenarios_health

scenarios_tall.register(); scenarios_health.register()
ROWS = json.load(open('results/aim_rule.json'))
WALL = ('aerolamp', 'beacon', 'nukit_lantern', 'uvpro222_b2', 'ushio_b1', 'ushio_b1.5', 'uvpro222_b1'); CEIL = ('lumenizer_zone', 'visium', 'nukit_torch')
OUT = {}


def line(name, v):
    if not v: return
    t = np.array([x['top'] for x in v])
    print(f"  {name:44s} {len(v):5d} | over four hours {int((t > 0.5).sum()):4d} ({100 * (t > 0.5).mean():3.0f}%) | over six {int((t > 0.75).sum()):3d} ({100 * (t > 0.75).mean():4.1f}%) | median {100 * np.median(t):3.0f}% | highest {100 * t.max():3.0f}%")
    return dict(n=len(v), over4=int((t > 0.5).sum()), over6=int((t > 0.75).sum()), median=float(np.median(t)), highest=float(t.max()))


for x in ROWS:
    s = S.SCENARIOS[x['key']]; x['lamp'] = x['key'].split('__')[2]; x['per_fixture'] = s['LX'] * s['LY'] / len(s['lamps']); x['n_fix'] = len(s['lamps']); x['area'] = s['LX'] * s['LY']
FREE = [x for x in ROWS if x['set'] != 'keep-clear']

print('1. FLOOR AREA PER FIXTURE (rooms whose fixtures were placed without regard to people)')
pf = np.array([x['per_fixture'] for x in FREE])
print(f"  all {len(FREE)} configurations: {pf.min():.0f} to {pf.max():.0f} m2 per fixture, median {np.median(pf):.0f}; Aerolamp sizes at 23 m2 (one per 250 sq ft)")
OUT['density'] = {}
for lay, nm in (('T60', 'wall'), ('down', 'ceiling')):
    for lab, lo, hi in (('under 12 m2 per fixture', 0, 12), ('12 to 35 m2 per fixture', 12, 35), ('over 35 m2 per fixture', 35, 1e9)):
        OUT['density'][f'{nm}, {lab}'] = line(f'{nm}, {lab}', [x for x in FREE if x['layout'] == lay and lo <= x['per_fixture'] < hi])
print('  by room type, m2 per fixture (smallest, median, largest) wall | ceiling:')
for k in sorted({x['kind'] for x in FREE}):
    a = np.array([x['per_fixture'] for x in FREE if x['kind'] == k and x['layout'] == 'T60']); b = np.array([x['per_fixture'] for x in FREE if x['kind'] == k and x['layout'] == 'down'])
    print(f"    {k:20s} {a.min():4.0f} {np.median(a):4.0f} {a.max():4.0f} | {b.min():4.0f} {np.median(b):4.0f} {b.max():4.0f}")

print('\n2. LAMP FILE AGAINST MOUNTING (all sets)')
OUT['mounting'] = {}
for lay, nm in (('T60', 'on the wall, tilted'), ('down', 'on the ceiling, straight down')):
    for lk in sorted({x['lamp'] for x in ROWS}):
        fit = 'as Illuminate mounts it' if (lk in WALL and lay == 'T60') or (lk in CEIL and lay == 'down') else 'NOT how Illuminate mounts it'
        OUT['mounting'][f'{lk}, {nm}'] = line(f'{lk}, {nm[:14]} ({fit[:3]})', [x for x in ROWS if x['lamp'] == lk and x['layout'] == lay])
ok = [x for x in ROWS if (x['lamp'] in WALL and x['layout'] == 'T60') or (x['lamp'] in CEIL and x['layout'] == 'down')]
ids = {x['key'] for x in ok}
OUT['mounting']['matched'] = line('lamp file in its own mounting', ok)
OUT['mounting']['not matched'] = line('lamp file in the other mounting', [x for x in ROWS if x['key'] not in ids])
for nm, sel in (('matched, ceilings up to 3.0 m', lambda x: x['key'] in ids and x['LZ'] <= 3.05), ('not matched, ceilings up to 3.0 m', lambda x: x['key'] not in ids and x['LZ'] <= 3.05),
                ('matched, 3.2 to 3.6 m', lambda x: x['key'] in ids and 3.05 < x['LZ'] <= 3.7), ('not matched, 3.2 to 3.6 m', lambda x: x['key'] not in ids and 3.05 < x['LZ'] <= 3.7)):
    OUT['mounting'][nm] = line(nm, [x for x in ROWS if sel(x)])
m1 = [x for x in ok if x['path_x'] >= 1.0 and x['LZ'] <= 3.6]; OUT['mounting']['matched, clearance met'] = line('matched, clearance met, up to 3.6 m', m1)

print('\n3. SEATS ON TOP OF EACH OTHER (one line per floor plan that has any pair of seats closer than 0.5 m)')
seen = set(); n_plans = 0; bad = []
for k, s in S.SCENARIOS.items():
    plan = k.split('__')[0].split('_H')[0]
    if plan in seen or not s.get('seats') or s['kind'] == 'living' or 'k' in plan[4:] and plan.startswith('rnk'): continue
    seen.add(plan); n_plans += 1
    P = np.array([(q['x'], q['y']) for q in s['seats']]); d = np.hypot(P[:, None, 0] - P[None, :, 0], P[:, None, 1] - P[None, :, 1]); iu = np.triu_indices(len(P), 1)
    close = int((d[iu] < 0.5).sum()); same = int((d[iu] < 0.05).sum())
    if close: bad.append((plan, s['kind'], len(P), close, same)); print(f"  {plan:12s} {s['kind']:10s} {len(P):3d} seats: {close} pairs under 0.5 m apart, {same} in the same place")
print(f'  {len(bad)} of {n_plans} floor plans with seats'); OUT['seat_overlap'] = dict(plans=n_plans, with_overlap=len(bad), list=bad)

print('\n4. STANDING POSTS: dose rate at the exact post against the average around it (tall rooms, head at 1.8 m)')


def rate_map(key, s):
    f = np.load(f'cache/fields_{key}.npz'); V = f['vols'].astype(float); nx, ny, nz = V.shape[1:]; iz = int(round(1.8 / 0.1 - 0.5))
    X = (np.arange(nx) + 0.5) * 0.1; Y = (np.arange(ny) + 0.5) * 0.1; gx, gy = np.meshgrid(X, Y, indexing='ij'); Eh = np.zeros((nx, ny)); Ee = np.zeros((nx, ny))
    for i, l in enumerate(s['lamps']):
        dz = l['z'] - 1.8; dh = np.hypot(gx - l['x'], gy - l['y']); d = np.sqrt(dh ** 2 + dz ** 2); F = V[i, :, :, iz]
        Eh += F * dz / d; Ee += F * (dh / d) * (dz / np.maximum(dh, 1e-6) <= np.tan(np.radians(40)))
    li = f['tlv_icnirp']; return gx, gy, np.maximum(Eh * 28.8 / li[0], Ee * 28.8 / li[1])          # share of the limit per eight hours at each point


res = []
R = json.load(open('results/badge_tall_var.json'))
for key in R:
    s = S.SCENARIOS[key]; posts = [p for p in s['posts'] if not p.get('seated') and 'zone' not in p]
    if not posts: continue
    gx, gy, M = rate_map(key, s)
    for p in posts:
        r = np.hypot(gx - p['x'], gy - p['y']); pt = float(M[r.argmin() // M.shape[1], r.argmin() % M.shape[1]])
        res.append(dict(key=key, kind=s['kind'], post=p['name'], LZ=s['LZ'], layout=s['layout'], point=pt, r1=float(M[r <= 1.0].mean()), r2=float(M[r <= 2.0].mean()), peak=float(M.max())))
for lab, sel in (('all standing posts', lambda x: True), ('posts at more than half the brightest point', lambda x: x['point'] > 0.5 * x['peak']), ('wall fixtures', lambda x: x['layout'] == 'T60'), ('ceiling fixtures', lambda x: x['layout'] == 'down')):
    v = [x for x in res if sel(x)]
    if not v: continue
    a1 = np.array([x['r1'] / x['point'] for x in v]); a2 = np.array([x['r2'] / x['point'] for x in v])
    print(f"  {lab:46s} {len(v):4d} | average within 1 m / at the point: median {np.median(a1):.2f}, 10th to 90th {np.percentile(a1, 10):.2f} to {np.percentile(a1, 90):.2f}"
          f" | within 2 m: median {np.median(a2):.2f}, {np.percentile(a2, 10):.2f} to {np.percentile(a2, 90):.2f}")
OUT['standing_posts'] = res
json.dump(OUT, open('results/audit_layout.json', 'w'), indent=1)
