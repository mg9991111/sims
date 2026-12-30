"""His question, 2026-12-17 23:40: "What if we just tell people not to aim a lamp directly at where someone stands all
day". Tested on every configuration run so far: hand-built and generated rooms (results/rule_test3.json, 2,772),
keep-clear rooms (results/badge_multi_var_clear.json, 3,487), tall rooms (results/badge_tall_var.json, 512).

Places where someone is stationed all day: every office seat, every classroom seat and the teacher zone, the
reception desk of a waiting room, every staffed post of a tall room. (Visitor seats, restaurant tables and hall
audience seats are not counted.) The head is tried at 1.3 m and at 1.8 m and the worse one is used.

Two ways to say "aimed at":
  angle   the angle at the fixture between where it points (beam axis) and the line to the person's head
  path    floor distance from the person to the line on the floor that runs from under the fixture to where its beam
          axis comes down to seated head height (for a fixture pointing straight down: to the point under it)
Share = most exposed person's worst day in 250 over the dose from eight hours at the brightest point. N hours holds
when share <= N / 8.
py aim_rule.py -> printed tables (also logs/aim_rule.txt when redirected), results/aim_rule.json
"""
import io, json, math, contextlib
import numpy as np
import scenarios as S
import scenarios_tall

TALL = scenarios_tall.register()
HEADS = (1.3, 1.8)


def stationed(s):
    k = s['kind']; P = []
    if k == 'exam': P += [(p['x'], p['y']) for p in s['posts']]                                   # clinic and hospital rooms, as in health_summary.py
    elif k == 'ward': P += [(b['x'], b['y']) for b in s['beds']] + [(p['x'], p['y']) for p in s['posts']]
    elif k == 'treatment' and s['mode'] == 'dental': P += [tuple(c['clinician']) for c in s['chairs']] + [tuple(c['assistant']) for c in s['chairs']]
    elif k == 'treatment': P += [(c['x'], c['y']) for c in s['chairs']] + [(p['x'], p['y']) for p in s['posts']]
    elif k in ('lobby', 'shop', 'restaurant', 'hall'):
        for p in s['posts']:
            if 'zone' in p:
                x0, x1, y0, y1 = p['zone']; P += [(x, y) for x in np.arange(x0, x1 + 1e-6, 0.25) for y in np.arange(y0, y1 + 1e-6, 0.25)]
            else: P.append((p['x'], p['y']))
        if k == 'lobby': P.append((s['posts'][0]['x'], s['posts'][0]['y'] - 0.9))                   # second receptionist on 30% of days (agents_tall.py); left out until 12-18 10:00
    elif k == 'waiting': P += [(s['desk']['x'], s['desk']['y']), (s['desk']['x'] - 0.9, s['desk']['y'])]   # second receptionist: 0.9 m beside the first on a quarter of days
    else:                                                                                                   # (agents_var.py; left out until 12-18 04:00, see README)
        P += [(q['x'], q['y']) for q in s['seats']]
        if 'teacher_zone' in s:
            x0, x1, y0, y1 = s['teacher_zone']; P += [(x, y) for x in np.arange(x0, x1 + 1e-6, 0.25) for y in np.arange(y0, y1 + 1e-6, 0.25)]
            if s['LY'] > 5.9: P.append((1.0, 5.5))                                                          # the teacher's own desk in agents_var.py
    return np.array(P)


def aim(s):
    """smallest angle off any beam axis (deg), smallest floor distance to any beam path (m), smallest straight line (m)"""
    P = stationed(s); ang = 999.0; path = 999.0; line = 999.0
    for l in s['lamps']:
        ax, ay, az = float(l['aimx']) - l['x'], float(l['aimy']) - l['y'], float(l['aimz']) - l['z']; an = math.sqrt(ax * ax + ay * ay + az * az)
        dx = P[:, 0] - l['x']; dy = P[:, 1] - l['y']; fl = np.hypot(dx, dy)
        for zh in (HEADS + (1.0,) if s['kind'] in ('exam', 'ward', 'treatment') else HEADS):     # 1.0 m: a head on a bed, couch or reclined chair
            dz = zh - l['z']; r = np.sqrt(fl ** 2 + dz ** 2)
            ang = min(ang, float(np.degrees(np.arccos(np.clip((dx * ax + dy * ay + dz * az) / (r * an), -1, 1))).min())); line = min(line, float(r.min()))
        ah = math.hypot(ax, ay)
        if ah < 1e-6: d = fl
        else:
            L = (l['z'] - 1.3) * ah / max(-az, 1e-6)                        # floor length of the beam path down to seated head height
            ux, uy = ax / ah, ay / ah; t = np.clip(dx * ux + dy * uy, 0, L); d = np.hypot(dx - t * ux, dy - t * uy)
        path = min(path, float(d.min()))
    return ang, path, line


def share_badge(r):
    m = r['meta']
    a = np.array(r['worst_by_day']['skin_h']) / m['icnirp'][0]; b = np.array(r['worst_by_day']['eye_worst']) / m['icnirp'][1]
    return float((np.maximum(a, b) / r['check_icnirp']).max())


rows = []
for x in json.load(open('results/rule_test3.json')):
    s = S.SCENARIOS[x['key']]; a, p, ln = aim(s)
    rows.append(dict(key=x['key'], set=x['set'], room=s['room'], kind=s['kind'], LZ=s['LZ'], layout=s['layout'], top=x['worst'], ang=a, path=p, line=ln, h=s['lamps'][0]['z'] - 1.8))
for k, r in json.load(open('results/badge_multi_var_clear.json')).items():
    s = S.SCENARIOS[k]; a, p, ln = aim(s)
    rows.append(dict(key=k, set='keep-clear', room=s['room'], kind=s['kind'], LZ=s['LZ'], layout=s['layout'], top=share_badge(r), ang=a, path=p, line=ln, h=s['lamps'][0]['z'] - 1.8))
for k, r in json.load(open('results/badge_tall_var.json')).items():
    s = TALL[k]; a, p, ln = aim(s); m = r['meta']; ci = r['check_icnirp']
    st = max([max(sk / m['icnirp'][0], ey / m['icnirp'][1]) / ci for role, (sk, ey) in r['worst_by_role'].items()
              if role in ('staff: receptionist', 'staff: guard', 'staff: cashier', 'staff: counter', 'staff: host', 'staff: technician')] or [0.0])
    rows.append(dict(key=k, set='tall', room=s['room'], kind=s['kind'], LZ=s['LZ'], layout=s['layout'], top=share_badge(r), stationed_top=st, ang=a, path=p, line=ln, h=s['lamps'][0]['z'] - 1.8))
HEALTH_ROWS = []
try:                                                               # clinic and hospital rooms: finished after the thresholds below were chosen
    import scenarios_health
    HR = scenarios_health.register()
    for k, r in json.load(open('results/badge_health_var.json')).items():
        s = HR[k]; a, p, ln = aim(s); h = s['lamps'][0]['z'] - 1.8
        HEALTH_ROWS.append(dict(key=k, set='health', room=s['room'], kind=s['kind'] if s['kind'] != 'treatment' else 'treatment, ' + s['mode'], LZ=s['LZ'], layout=s['layout'],
                                top=share_badge(r), ang=a, path=p, line=ln, h=h, path_x=p / h))
except FileNotFoundError: pass
RANDOM2_ROWS = []
try:                                                               # second set of 24 generated rooms (rnv*): finished 12-18 02:34, after every threshold below was chosen
    for k, r in json.load(open('results/badge_multi_var_random2.json')).items():
        s = S.SCENARIOS[k]; a, p, ln = aim(s); h = s['lamps'][0]['z'] - 1.8
        RANDOM2_ROWS.append(dict(key=k, set='generated 2', room=s['room'], kind=s['kind'], LZ=s['LZ'], layout=s['layout'], top=share_badge(r), ang=a, path=p, line=ln, h=h, path_x=p / h))
except FileNotFoundError: pass
for x in rows: x['path_x'] = x['path'] / x['h']
print(len(rows), 'configurations;', {n: sum(1 for x in rows if x['set'] == n) for n in ('hand-built', 'generated', 'keep-clear', 'tall')}, '; health rooms kept apart:', len(HEALTH_ROWS),
      '; second generated set kept apart:', len(RANDOM2_ROWS))
BANDS = (('up to 3.0 m', 0, 3.05), ('3.2 to 3.6 m', 3.05, 3.7), ('3.8 to 4.5 m', 3.7, 9))


def tell(name, sel):
    if not sel: print(f'  {name}: none'); return
    v = np.array([x['top'] for x in sel]); parts = []
    for bn, lo, hi in BANDS:
        w = np.array([x['top'] for x in sel if lo <= x['LZ'] < hi])
        parts.append(f"{bn}: {len(w)}, highest {100 * w.max():.0f}%, over 4 h {int((w > 0.5).sum())}, 5 h {int((w > 0.625).sum())}, 6 h {int((w > 0.75).sum())}" if len(w) else f'{bn}: none')
    print(f"  {name}: {len(v)} in {len({x['room'][:7] for x in sel})} rooms, highest {100 * v.max():.0f}%, over 4 h {int((v > 0.5).sum())}, 5 h {int((v > 0.625).sum())}, 6 h {int((v > 0.75).sum())} | " + ' | '.join(parts))


print('\nALL CONFIGURATIONS'); tell('all', rows)
for lay, nm in (('down', 'ceiling fixtures pointing straight down'), ('T60', 'wall or corner fixtures, tilted')):
    L = [x for x in rows if x['layout'] == lay]
    print(f'\n{nm.upper()} ({len(L)})'); tell('all', L)
    print(' no stationed person within A degrees of where any fixture points')
    for A in (10, 15, 20, 25, 30, 35, 40, 45, 50, 60): tell(f'A = {A}', [x for x in L if x['ang'] >= A])
    print(' someone stationed within A degrees')
    for A in (15, 30, 45): tell(f'A = {A}', [x for x in L if x['ang'] < A])
    print(' no stationed person within D metres (floor) of the beam path')
    for D in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0): tell(f'D = {D} m', [x for x in L if x['path'] >= D])
    print(' the same as a multiple of the fixture height above head height')
    for X in (0.5, 0.75, 1.0, 1.25, 1.5, 2.0): tell(f'{X} x', [x for x in L if x['path_x'] >= X])
T = [x for x in rows if x['set'] == 'tall']
print('\nTALL ROOMS, stationed staff only (their own highest share)')
for A in (0, 15, 30, 45):
    sel = [x for x in T if x['ang'] >= A]
    if sel:
        v = np.array([x['stationed_top'] for x in sel]); print(f"  no post within {A} degrees: {len(sel)}, stationed staff highest {100 * v.max():.0f}%, over 4 h {int((v > 0.5).sum())}, over 6 h {int((v > 0.75).sum())}")
for D in (1.0, 2.0, 3.0):
    sel = [x for x in T if x['path'] >= D]
    if sel:
        v = np.array([x['stationed_top'] for x in sel]); print(f"  no post within {D} m of a beam path: {len(sel)}, stationed staff highest {100 * v.max():.0f}%, over 4 h {int((v > 0.5).sum())}, over 6 h {int((v > 0.75).sum())}")
print('\nover six hours, every one:')
for x in sorted([x for x in rows if x['top'] > 0.75], key=lambda x: (x['ang'])):
    print(f"   {x['key']:36s} {x['set']:10s} {100 * x['top']:.0f}% | nearest stationed person {x['ang']:.0f} deg off the aim, {x['path']:.1f} m from the beam path, {x['line']:.1f} m straight line")
if HEALTH_ROWS:
    BANDS = (('2.4 m', 0, 2.55), ('2.7 m', 2.55, 2.85), ('3.0 m', 2.85, 3.15), ('3.3 m', 3.15, 9))
    print('\nCLINIC AND HOSPITAL ROOMS (not used to choose the thresholds)'); tell('all', HEALTH_ROWS)
    for lay, nm in (('down', 'ceiling fixtures pointing straight down'), ('T60', 'wall fixtures tilted 60')):
        L = [x for x in HEALTH_ROWS if x['layout'] == lay]; print(' ' + nm); tell('all', L)
        for A in (15, 30): tell(f'nobody stationed within {A} degrees', [x for x in L if x['ang'] >= A])
        for D in (1.0, 1.5, 2.0): tell(f'nobody stationed within {D} m of the beam path', [x for x in L if x['path'] >= D])
        for X in (1.0, 1.5): tell(f'nobody stationed within {X} x of the beam path', [x for x in L if x['path_x'] >= X])
    print(' over four hours, every one:')
    for x in sorted([x for x in HEALTH_ROWS if x['top'] > 0.5], key=lambda x: -x['top']):
        print(f"   {x['key']:34s} {x['kind']:20s} {100 * x['top']:.0f}% | nearest stationed person {x['ang']:.0f} deg off the aim, {x['path']:.1f} m from the beam path")
    for kd in ('exam', 'ward', 'treatment, dental', 'treatment, infusion'):
        L = [x for x in HEALTH_ROWS if x['kind'] == kd]
        print(f"  {kd}: 2 m from the path met in {sum(1 for x in L if x['path'] >= 2.0)} of {len(L)}, 1.5 m in {sum(1 for x in L if x['path'] >= 1.5)}, 30 degrees in {sum(1 for x in L if x['ang'] >= 30)}")
if RANDOM2_ROWS:
    BANDS = (('2.7 m', 0, 2.85), ('3.0 m', 2.85, 3.15), ('3.3 m', 3.15, 3.45), ('3.6 m', 3.45, 9))
    print('\nSECOND SET OF GENERATED ROOMS (not used to choose anything)'); tell('all', RANDOM2_ROWS)
    for lay, nm in (('down', 'ceiling fixtures pointing straight down'), ('T60', 'wall or corner fixtures, tilted')):
        L = [x for x in RANDOM2_ROWS if x['layout'] == lay]; print(' ' + nm); tell('all', L)
        for A in (15, 30): tell(f'nobody stationed within {A} degrees', [x for x in L if x['ang'] >= A])
        for D in (1.0, 1.5, 2.0): tell(f'nobody stationed within {D} m of the beam path', [x for x in L if x['path'] >= D])
        for X in (1.0, 1.5): tell(f'nobody stationed within {X} x of the beam path', [x for x in L if x['path_x'] >= X])
    print(' both mountings together')
    for A in (15, 30): tell(f'nobody stationed within {A} degrees', [x for x in RANDOM2_ROWS if x['ang'] >= A])
    for D in (1.0, 1.5, 2.0): tell(f'nobody stationed within {D} m of the beam path', [x for x in RANDOM2_ROWS if x['path'] >= D])
    tell('nobody stationed within 1.0 x of the beam path', [x for x in RANDOM2_ROWS if x['path_x'] >= 1.0])
    print(' over six hours, every one:')
    for x in sorted([x for x in RANDOM2_ROWS if x['top'] > 0.75], key=lambda x: -x['top']):
        print(f"   {x['key']:36s} {x['kind']:10s} {100 * x['top']:.0f}% | nearest stationed person {x['ang']:.0f} deg off the aim, {x['path']:.1f} m from the beam path ({x['path_x']:.2f} x), {x['line']:.1f} m straight line")
    for kd in ('office', 'classroom', 'waiting'):
        for lay in ('down', 'T60'):
            L = [x for x in RANDOM2_ROWS if x['kind'] == kd and x['layout'] == lay]
            print(f"  {kd} {lay}: 2 m from the path met in {sum(1 for x in L if x['path'] >= 2.0)} of {len(L)}, 30 degrees in {sum(1 for x in L if x['ang'] >= 30)}, 1 x in {sum(1 for x in L if x['path_x'] >= 1.0)}")
json.dump(rows + HEALTH_ROWS + RANDOM2_ROWS, open('results/aim_rule.json', 'w'), indent=1)
