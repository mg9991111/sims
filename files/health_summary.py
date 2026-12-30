"""Summary of the clinic and hospital rooms (results/badge_health_var.json). 2026-12-17.

Share = a person's worst day as a share of the dose from eight hours at the brightest point at standing head height
(the same definition as everywhere else). The simulated day is eight hours. An in-patient is in the room for the other
sixteen hours too; a patient who lay still all day would receive three times the eight-hour figure in 24 hours.
Questions: how close does the most exposed person come, who is it (a patient in a bed or chair, staff at a fixed place,
nurses on their feet, short-stay patients and visitors), and does the distance from the fixtures to the places where
someone stays decide it?
py health_summary.py -> printed tables and results/health_summary.json
"""
import json
import numpy as np
import scenarios_health

ROOMS = scenarios_health.register()
R = json.load(open('results/badge_health_var.json'))
GROUPS = {'in-patient': 'patient in a bed or chair', 'day patient': 'patient in a bed or chair', 'staff: clinician': 'staff at a fixed place', 'staff: assistant': 'staff at a fixed place',
          'staff: nurse': 'nurses on their feet', 'patient': 'short stay', 'companion': 'short stay', 'visitor': 'short stay', 'staff: doctor': 'short stay', 'staff: cleaner': 'short stay'}
GN = ('patient in a bed or chair', 'staff at a fixed place', 'nurses on their feet', 'short stay')


def kind_of(s): return s['kind'] if s['kind'] != 'treatment' else f"treatment, {s['mode']}"


def stay_points(s):
    if s['kind'] == 'exam': return np.array([(p['x'], p['y']) for p in s['posts']])
    if s['kind'] == 'ward': return np.array([(b['x'], b['y']) for b in s['beds']] + [(p['x'], p['y']) for p in s['posts']])
    if s['mode'] == 'dental': return np.array([c['clinician'] for c in s['chairs']] + [c['assistant'] for c in s['chairs']])
    return np.array([(c['x'], c['y']) for c in s['chairs']] + [(p['x'], p['y']) for p in s['posts']])


rows = []
for k, r in R.items():
    s = ROOMS[k]; m = r['meta']; ci = r['check_icnirp']
    a = np.array(r['worst_by_day']['skin_h']) / m['icnirp'][0]; b = np.array(r['worst_by_day']['eye_worst']) / m['icnirp'][1]; top = float((np.maximum(a, b) / ci).max())
    g = {}
    for role, (sk, ey) in r['worst_by_role'].items():
        v = max(sk / m['icnirp'][0], ey / m['icnirp'][1]) / ci; g[GROUPS[role]] = max(g.get(GROUPS[role], 0.0), v)
    P = stay_points(s); z = s['lamps'][0]['z']; h = z - 1.8
    d = min(float(np.hypot(P[:, 0] - l['x'], P[:, 1] - l['y']).min()) for l in s['lamps'])
    rows.append(dict(key=k, room=k[:7], kind=kind_of(s), LZ=s['LZ'], layout=s['layout'], lamp=s['lamp_key'], top=top, conform_mw=m['power_mw'] / ci, stay_m=d, stay_x=d / h,
                     who=max(g, key=g.get), **{f'g_{n}': g.get(n) for n in GN}))
print(len(rows), 'configurations of', len(ROOMS))
KN = ('exam', 'ward', 'treatment, dental', 'treatment, infusion')
print('\n1. Most exposed person, share of the assumed dose: median / highest (configurations over four hours, over six hours)')
for kind in KN:
    for lay, nm in (('T60', 'wall'), ('down', 'ceiling')):
        line = f'  {kind:20s} {nm:7s}'
        for LZ in scenarios_health.CEILINGS:
            v = np.array([x['top'] for x in rows if x['kind'] == kind and x['layout'] == lay and x['LZ'] == LZ])
            line += f' | {LZ} m: ' + (f'{100 * np.median(v):3.0f}% / {100 * v.max():3.0f}% ({int((v > 0.5).sum())}, {int((v > 0.75).sum())} of {len(v)})' if len(v) else 'not run')
        print(line)
v = np.array([x['top'] for x in rows])
print(f'  all: median {100 * np.median(v):.0f}%, highest {100 * v.max():.0f}%, over four hours {int((v > 0.5).sum())}, over five {int((v > 0.625).sum())}, over six {int((v > 0.75).sum())} of {len(v)}')
print('\n2. Who: highest share reached by each group (median over configurations / highest), and how often that group holds the most exposed person')
for kind in KN:
    sel = [x for x in rows if x['kind'] == kind]; line = f'  {kind:20s}'
    for n in GN:
        vv = np.array([x[f'g_{n}'] for x in sel if x[f'g_{n}'] is not None])
        if len(vv): line += f' | {n}: {100 * np.median(vv):.0f}% / {100 * vv.max():.0f}%, most exposed in {sum(x["who"] == n for x in sel)}'
    print(line + f' (of {len(sel)})')
print('  patients in a bed or chair, highest by ceiling: ' + ', '.join(f"{LZ} m {100 * max([x['g_patient in a bed or chair'] for x in rows if x['LZ'] == LZ and x['g_patient in a bed or chair'] is not None] or [0]):.0f}%" for LZ in scenarios_health.CEILINGS))
print('\n3. Nearest place where someone stays (bed head, chair-side position, desk) to a fixture, floor distance as a multiple of the fixture height above head height')
for lo, hi in ((0, 0.5), (0.5, 1.0), (1.0, 1.5), (1.5, 2.0), (2.0, 99)):
    sel = [x for x in rows if lo <= x['stay_x'] < hi]
    if not sel: print(f'  {lo} to {hi} x: none'); continue
    print(f"  {lo} to {hi} x: {len(sel)} configurations in {len({x['room'] for x in sel})} rooms | anyone: highest {100 * max(x['top'] for x in sel):.0f}%, over four hours in {sum(x['top'] > 0.5 for x in sel)} | by ceiling "
          + ', '.join(f"{LZ} m {100 * max([x['top'] for x in sel if x['LZ'] == LZ] or [0]):.0f}%" for LZ in scenarios_health.CEILINGS))
print('\n4. Output that conforms today, aerolamp (98 mW rated), mW per fixture, median by ceiling: '
      + '; '.join(f"{nm} " + ', '.join(f"{LZ} m {np.median([x['conform_mw'] for x in rows if x['lamp'] == 'aerolamp' and x['layout'] == lay and x['LZ'] == LZ] or [0]):.0f}" for LZ in scenarios_health.CEILINGS) for lay, nm in (('T60', 'wall'), ('down', 'ceiling'))))
print('\nworst ten')
for x in sorted(rows, key=lambda x: -x['top'])[:10]:
    print(f"  {x['key']:34s} {x['kind']:20s} {100 * x['top']:.0f}% ({x['who']}), nearest stay place {x['stay_m']:.1f} m ({x['stay_x']:.1f} x)")
json.dump(dict(rows=rows), open('results/health_summary.json', 'w'), indent=1)
