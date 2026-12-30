"""Score the keep-clear rooms (scenarios_clear.py; results/badge_multi_var_clear.json), 2026-12-17.

Rule under test: assume four hours at the brightest point where every seat, desk and counter is at least a set distance
from every fixture. The distance scales with the fixture's height above standing head height (1.8 m); fixtures were
placed as close to people as each multiple allows. Share = the most exposed person's worst day in 250 as a share of
the dose from eight hours at the brightest point (same definition as everywhere else); four hours holds in a
configuration when the share is at most 50%.
Reported two ways, because he asked for both: floor distance and straight-line (3D) distance from the fixture to
seated head height (1.3 m) above the nearest stay place, each as a multiple of the fixture's height above 1.8 m.
py clear_summary.py  -> printed tables and results/clear_summary.json
"""
import json, math
import numpy as np
import scenarios as S

R = json.load(open('results/badge_multi_var_clear.json'))


def share(r):
    m = r['meta']
    a = np.array(r['worst_by_day']['skin_h']) / m['icnirp'][0]; b = np.array(r['worst_by_day']['eye_worst']) / m['icnirp'][1]
    return np.maximum(a, b) / r['check_icnirp']


rows = []
for k, r in R.items():
    s = S.SCENARIOS[k]; sh = share(r); z = s['lamps'][0]['z']; h = z - 1.8; fl = s['nearest_stay']
    rows.append(dict(key=k, room=k[:6], kind=s['kind'], LZ=s['LZ'], layout=s['layout'], M=s['multiple'], floor=fl, floor_x=fl / h,
                     line3d=math.hypot(fl, z - 1.3), line3d_x=math.hypot(fl, z - 1.3) / h, nfix=len(s['lamps']), lamp=s['lamp_key'],
                     top=float(sh.max()), days_over_half=int((sh > 0.5).sum())))
print(len(rows), 'configurations scored of', len([k for k in S.SCENARIOS if k.startswith('rnk')]))
out = dict(rows=rows, tables=[])
for lay, nm in (('down', 'ceiling fixtures aimed straight down'), ('T60', 'wall fixtures tilted 60 degrees')):
    print('\n' + nm + ': floor distance to the nearest stay place = MULTIPLE x the fixture height above head height')
    for M in (1.0, 1.5, 2.0, 2.5):
        line = f'  {M} x:'
        for LZ in (2.7, 3.0, 3.3, 3.6):
            sel = [x for x in rows if x['layout'] == lay and x['M'] == M and x['LZ'] == LZ]; v = np.array([x['top'] for x in sel])
            if not len(v): line += f' | {LZ} m: none built'; continue
            nr = len({x['room'] for x in sel})
            line += f" | {LZ} m ({np.median([x['floor'] for x in sel]):.1f} m): {nr} rooms, median {100 * np.median(v):.0f}%, highest {100 * v.max():.0f}%, over 4 h {int((v > 0.5).sum())}/{len(v)}"
            out['tables'].append(dict(layout=lay, M=M, ceiling=LZ, rooms=nr, n=len(v), median=float(np.median(v)), highest=float(v.max()), over4=int((v > 0.5).sum()),
                                      over5=int((v > 0.625).sum()), over6=int((v > 0.75).sum())))
        print(line)
    for M in (1.0, 1.5, 2.0, 2.5):
        sel = [x for x in rows if x['layout'] == lay and x['M'] == M]; v = np.array([x['top'] for x in sel])
        if len(v):
            by = {kd: max([x['top'] for x in sel if x['kind'] == kd] or [0]) for kd in ('office', 'classroom', 'waiting')}
            print(f"  {M} x, all ceilings: {len(v)} configurations in {len({x['room'] for x in sel})} rooms: highest {100 * v.max():.0f}%, over four hours in {int((v > 0.5).sum())}, over five in {int((v > 0.625).sum())}; highest by kind: "
                  + ', '.join(f'{kd} {100 * t:.0f}%' for kd, t in by.items()))
    print('  the same configurations by STRAIGHT-LINE distance to a seated head, as a multiple of the height above head height:')
    for lo, hi in ((0, 1.5), (1.5, 2.0), (2.0, 2.5), (2.5, 3.0), (3.0, 99)):
        sel = [x for x in rows if x['layout'] == lay and lo <= x['line3d_x'] < hi]; v = np.array([x['top'] for x in sel])
        if len(v):
            print(f"    {lo} to {hi} x: {len(v)} configurations in {len({x['room'] for x in sel})} rooms, highest {100 * v.max():.0f}%, over four hours in {int((v > 0.5).sum())}; by ceiling "
                  + ', '.join(f"{LZ} m {100 * max([x['top'] for x in sel if x['LZ'] == LZ] or [0]):.0f}%" for LZ in (2.7, 3.0, 3.3, 3.6)))
print('\nworst ten')
for x in sorted(rows, key=lambda x: -x['top'])[:10]:
    print(f"  {x['key']:36s} {x['kind']:9s} floor {x['floor']:.2f} m ({x['floor_x']:.1f} x), straight line {x['line3d']:.2f} m ({x['line3d_x']:.1f} x), {x['nfix']} fixtures: {100 * x['top']:.0f}%, days over half {x['days_over_half']}")
json.dump(out, open('results/clear_summary.json', 'w'), indent=1)
