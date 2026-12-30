"""Every number draft r12 quotes. 2026-12-20.

r12's conclusion (his words 12-20): under ICNIRP a wall-mounted 222 nm fixture is best used aimed level or upward, as a
safer and easier to install upper-room system: not as powerful as 254 nm upper-room, no professional installer needed
to prevent eye injury, and still a lot of pathogen control.

py r12_numbers.py            (CPU, seconds; reads stored results only) -> results/r12_numbers.json and a printed summary
py r12_numbers.py geometry   (CPU, about a minute; guv-calcs) -> results/r12_geometry.json: where the brightest point at
                             head height sits for one fixture at each ceiling and aim, three rooms with seven fixtures
                             computed with every fixture and with each fixture alone, and every floor plan's size

Sources: results/v2_tilt (tilt_people.py: aims 60 and 75, with people), results/v2_up (up_people.py: level, 5, 10, 15
and 20 degrees above level, with people; reflection off is the number of record, 7.8% reflection is a side check),
results/effect_tilt_<room>.json (cfd/effect_tilt.py: pathogens at four aims in the three hand-built rooms).
Aim is the tilt from straight down: 60 is the fixture's default, 90 is level, 110 is 20 degrees above level.
"""
import os, sys, json, glob, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, 'results'); med = np.median
STEPS = (0.2, 0.4, 0.7, 1.0); TILTS = (60, 75, 90, 95, 100, 105, 110)
NAME = {60: '60 (default)', 75: '75', 90: 'level', 95: '5 up', 100: '10 up', 105: '15 up', 110: '20 up'}
GEO = os.path.join(RES, 'r12_geometry.json')


def step(c):
    ok = [s for s in STEPS if s * c <= 1 + 1e-9]; return max(ok) if ok else 0.0


def geometry():
    import warnings
    warnings.filterwarnings('ignore')
    import tilt_people as tp
    from tilt_people import ROOMS
    out = dict(one=[], many=[], plans={})
    for k in sorted((k for k in tp.wall_keys() if ROOMS[k]['plan'] == 'v2w09'), key=lambda k: ROOMS[k]['LZ']):
        s = ROOMS[k]; assert s['n_fix'] == 1
        for tilt in TILTS:
            lamps = tp.lamps_at(s, tilt); P, room = tp.all_in_one(s, lamps, heights=(1.8,)); l = lamps[0]
            ax = np.array([l['aimx'] - l['x'], l['aimy'] - l['y'], l['aimz'] - l['z']]); ax /= np.linalg.norm(ax); d = dict(LZ=s['LZ'], fix_z=l['z'], tilt=tilt)
            for nm, tag in (('SkinLimits', 'skin'), ('EyeLimits', 'eye')):
                Z = room.calc_zones[nm]; v = np.asarray(Z.get_values(), float).reshape(-1); c = np.asarray(Z.geometry.coords, float).reshape(-1, 3); i = int(np.argmax(v)); r = c[i] - np.array([l['x'], l['y'], l['z']])
                d[tag] = dict(mj=float(v[i]), floor_m=float(math.hypot(r[0], r[1])), line_m=float(np.linalg.norm(r)), off_axis_deg=float(math.degrees(math.acos(float(r @ ax) / np.linalg.norm(r)))))
            out['one'].append(d); print(d)
    for key, tilt in (('v2o05_H30__wall__aerolamp', 90), ('v2L02_H33__wall__aerolamp', 90), ('v2o05_H27__wall__aerolamp', 100)):
        s = ROOMS[key]; lamps = tp.lamps_at(s, tilt); lim = 23.438433760337755; P, _ = tp.all_in_one(s, lamps, heights=(1.8,)); single = []
        for l in lamps:
            Q, _ = tp.all_in_one(s, [l], heights=(1.8,)); single.append(max(Q[1.8][0], Q[1.8][1]) / lim)
        d = dict(key=key, tilt=tilt, LX=s['LX'], LY=s['LY'], n_fix=len(lamps), all=max(P[1.8]) / lim, alone_low=min(single), alone_high=max(single)); out['many'].append(d); print(d)
    for k in tp.wall_keys():
        s = ROOMS[k]; out['plans'].setdefault(s['plan'], dict(kind=s['kind'], LX=s['LX'], LY=s['LY'], day_h=s['day_h']))
    json.dump(out, open(GEO, 'w'), indent=1); print('wrote', GEO)


def main():
    out = {}
    U = {}; T = {}
    for f in glob.glob(os.path.join(RES, 'v2_up', '*.json')): U.update(json.load(open(f)))
    for f in glob.glob(os.path.join(RES, 'v2_tilt', '*.json')): T.update(json.load(open(f)))
    ROWS = []
    for k in sorted(set(T) | set(U)):
        # aims 60 and 75: people from v2_tilt, reflection planes from v2_up. Level and above: v2_up (its level and 15-up people equal v2_tilt's: up_people.py check)
        u = U.get(k); r = u if (u is not None and 'meta' in u) else T[k]; w = r['worst_by_day']; m = r['meta']; lim = m['icnirp']; i = int(np.argmax(w['share']))
        ROWS.append(dict(key=r['key'], plan=r['plan'], kind=r['kind'], LZ=r['LZ'], tilt=r['tilt'], nfix=r['n_fix'], m2=r['m2_per_fixture'], fix_z=r['fix_z'], people=r['people'], day_h=r['day_h'],
                         c18=r['check18'], mw=m['power_mw'], bz=m['bz_mean'], up=m['up_mean'], room=m['room_mean'], eye_sets=m['eye18'] / lim[1] > m['skin18'] / lim[0],
                         acgih=max(m['skin18'] / m['acgih'][0], m['eye18'] / m['acgih'][1]), top=max(w['share']), top8=max(w['share_w8']), who=w['who'][i],
                         typical=T[k]['share_stats']['median'] if k in T else None, c18r=u['refl']['check18r'], bzr=u['refl']['bz_mean_r'],
                         top_r=max(w['share_r']) if 'share_r' in w else None, top_x=max(w['share_x']) if 'share_x' in w else None))
        if k in T and u is not None and 'meta' in u: assert abs(T[k]['check18'] - u['check18']) < 1e-9 and abs(max(T[k]['worst_by_day']['share']) - max(w['share'])) < 1e-4, k
    RATED = ROWS[0]['mw']; CEIL = sorted({r['LZ'] for r in ROWS})
    def sel(t, z, grp=None): return [r for r in ROWS if r['tilt'] == t and abs(r['LZ'] - z) < 0.05 and (grp is None or grp(r['nfix']))]
    FEW = lambda n: n <= 4
    MANY = lambda n: n >= 5
    assert len(ROWS) == 2268, len(ROWS)

    # ---------------------------------------------------------------- the rooms
    plans = {}
    for r in ROWS: plans.setdefault(r['plan'], r)
    rooms = {(r['plan'], r['LZ']): r for r in ROWS}
    geo = json.load(open(GEO)) if os.path.exists(GEO) else None
    print(f"{len(ROWS)} configurations = {len(rooms)} rooms (a floor plan at a ceiling height) x {len(TILTS)} aims; {len(plans)} floor plans of {len({r['kind'] for r in ROWS})} kinds. Fixture rated {RATED:.1f} mW; settings "
          + ', '.join(f'{s * RATED:.1f}' for s in STEPS) + ' mW.')
    out['counts'] = dict(configurations=len(ROWS), rooms=len(rooms), plans=len(plans), rated_mw=RATED, settings_mw=[s * RATED for s in STEPS], person_days=int(sum(r['people'] for r in ROWS if r['tilt'] == 60)),
                         rooms_by_ceiling={str(z): len(sel(60, z)) for z in CEIL}, few_by_ceiling={str(z): len(sel(60, z, FEW)) for z in CEIL}, many_by_ceiling={str(z): len(sel(60, z, MANY)) for z in CEIL})
    assert all(sum(r['people'] for r in ROWS if r['tilt'] == t) == out['counts']['person_days'] for t in TILTS)           # the same people and days under every aim
    print(f"   person-days simulated (the same ones under each of the seven aims): {out['counts']['person_days']:,}; rooms by ceiling: " + ', '.join(f"{z} m {len(sel(60, z))} ({len(sel(60, z, FEW))} with up to 4 fixtures, {len(sel(60, z, MANY))} with 5 or more)" for z in CEIL))
    out['kinds'] = {}
    for kind in sorted({r['kind'] for r in ROWS}):
        P = [p for p, r in plans.items() if r['kind'] == kind]; rr = [r for r in rooms.values() if r['kind'] == kind]
        d = dict(plans=len(P), ceilings=sorted({r['LZ'] for r in rr}), fixtures=[min(r['nfix'] for r in rr), max(r['nfix'] for r in rr)], day_h=sorted({r['day_h'] for r in rr}))
        if geo: a = [geo['plans'][p]['LX'] * geo['plans'][p]['LY'] for p in P]; d['area_m2'] = [min(a), max(a)]
        out['kinds'][kind] = d
        print(f"   {kind:10s} {d['plans']:2d} floor plans, ceilings {d['ceilings']}, fixtures {d['fixtures'][0]} to {d['fixtures'][1]}, open {d['day_h']} h" + (f", floor {d['area_m2'][0]:.0f} to {d['area_m2'][1]:.0f} m2" if geo else ''))
    out['m2_per_fixture'] = [min(r['m2'] for r in rooms.values()), float(med([r['m2'] for r in rooms.values()])), max(r['m2'] for r in rooms.values())]
    out['fix_z'] = {str(z): sorted({r['fix_z'] for r in sel(60, z)}) for z in CEIL}
    print(f"   floor per fixture {out['m2_per_fixture'][0]:.0f} to {out['m2_per_fixture'][2]:.0f} m2 (median {out['m2_per_fixture'][1]:.0f}); fixture height by ceiling {out['fix_z']}")
    if geo:
        a = [p['LX'] * p['LY'] for p in geo['plans'].values()]; out['area_m2'] = [min(a), float(med(a)), max(a)]; print(f"   floor area {min(a):.0f} to {max(a):.0f} m2 (median {med(a):.0f})")

    # ---------------------------------------------------------------- the check at rated output, and what it allows at any output
    print("\nA. TODAY'S CHECK at rated output (multiple of the ICNIRP limit), the output it allows (mW a fixture, any level up to rated) and the breathing-zone fluence rate at that output (uW/cm2); medians over rooms")
    print("   ceiling aim          | rooms | check: median, lowest, highest | eye plane sets it | conforms at rated | output mW | breathing zone | above 1.8 m / breathing zone | ACGIH check median, rooms that conform at rated")
    out['by_aim'] = []
    for z in CEIL:
        for t in TILTS:
            s = sel(t, z); c = np.array([r['c18'] for r in s]); f = np.minimum(1, 1 / c)
            d = dict(ceiling=z, tilt=t, n=len(s), check_median=float(med(c)), check_low=float(c.min()), check_high=float(c.max()), eye_sets=int(sum(r['eye_sets'] for r in s)), conform_rated=int((c <= 1 + 1e-9).sum()),
                     mw_median=float(med(f) * RATED), bz_at_output=float(med([r['bz'] * x for r, x in zip(s, f)])), bz_rated=float(med([r['bz'] for r in s])), up_over_bz=float(med([r['up'] / r['bz'] for r in s])),
                     room_at_output=float(med([r['room'] * x for r, x in zip(s, f)])), room_rated=float(med([r['room'] for r in s])),
                     acgih_median=float(med([r['acgih'] for r in s])), acgih_conform=int(sum(r['acgih'] <= 1 + 1e-9 for r in s)))
            out['by_aim'].append(d)
            print(f"   {z} m  {NAME[t]:12s} | {d['n']:3d} | x{d['check_median']:5.2f}, x{d['check_low']:5.2f}, x{d['check_high']:5.2f} | {d['eye_sets']:3d} | {d['conform_rated']:3d} | {d['mw_median']:5.1f} | whole room {d['room_at_output']:.3f} (at rated {d['room_rated']:.3f}), breathing zone {d['bz_at_output']:.3f} | {d['up_over_bz']:4.1f} | x{d['acgih_median']:.2f}, {d['acgih_conform']:3d}")
        # aims are ranked by WHOLE-ROOM fluence rate: in the three rooms where particles were tracked the inhaled-dose cut follows it (section E), not the breathing zone's
        b = max((d for d in out['by_aim'] if d['ceiling'] == z), key=lambda d: d['room_at_output']); b0 = [d for d in out['by_aim'] if d['ceiling'] == z and d['tilt'] == 60][0]
        print(f"      best aim at any output level: {NAME[b['tilt']]} (whole room {b['room_at_output']:.3f}, {b['room_at_output'] / b0['room_at_output']:.1f} times the default aim's {b0['room_at_output']:.3f})\n")
    out['best_any_output'] = {str(z): max((d for d in out['by_aim'] if d['ceiling'] == z), key=lambda d: d['room_at_output'])['tilt'] for z in CEIL}
    out['best_any_output_gain'] = {str(z): max(d['room_at_output'] for d in out['by_aim'] if d['ceiling'] == z) / [d for d in out['by_aim'] if d['ceiling'] == z and d['tilt'] == 60][0]['room_at_output'] for z in CEIL}

    # ---------------------------------------------------------------- the mounting table at the fixture's four settings
    print("B. MOUNTING TABLE at the fixture's four settings, reflection off. Highest setting that conforms in EVERY room of the group; whole-room and breathing-zone fluence rate (medians); the most exposed person's worst day in 250")
    print("   as a share of the ICNIRP limit (median room, highest room); 222 nm output per m3 of room (median). * = most whole-room fluence at that ceiling")
    out['table'] = {}; OZ = json.load(open(os.path.join(RES, 'ozone_check.json')))
    for lab, grp in (('few', FEW), ('many', MANY), ('all', None)):
        for z in CEIL:
            rows = []
            for t in TILTS:
                s = sel(t, z, grp); a = min(step(r['c18']) for r in s); d = dict(tilt=t, n=len(s), setting=a, mw=a * RATED, check_low=min(r['c18'] for r in s), check_high=max(r['c18'] for r in s))
                if a:
                    lim = np.array([r['top'] * r['c18'] * a for r in s]); j = int(np.argmax(lim))
                    d.update(bz=float(med([r['bz'] for r in s]) * a), room=float(med([r['room'] for r in s]) * a), limit_median=float(med(lim)), limit_high=float(lim.max()), limit_high_who=s[j]['who'], limit_high_kind=s[j]['kind'], limit_high_plan=s[j]['plan'],
                             mw_m3=float(med([r['mw'] * a / (r['m2'] * r['LZ']) for r in s])), up_over_bz=float(med([r['up'] / r['bz'] for r in s])),
                             margin=float(1 / max(r['c18'] * a for r in s)))
                    d['each_well_mixed'] = 3.6 * 2.62 * d['room']                 # equivalent air changes per hour for SARS-CoV-2 if the room were perfectly mixed (the particle runs came out below this: section E)
                    d['room_share_of_default_rated'] = d['room'] / float(med([r['room'] for r in sel(60, z, grp)]))
                    d['ozone_ppb_2ach'] = OZ['C']['aerolamp'] * d['room'] / (2.0 + OZ['decay'])          # guv-calcs' estimate, as ozone_check.py: production over (ventilation + surface loss)
                    if s[0]['c18r'] is not None:
                        d['fail_with_reflection'] = int(sum(r['c18r'] * a > 1 + 1e-9 for r in s)); d['setting_with_reflection'] = min(step(r['c18r']) for r in s)
                    if s[0]['top_x'] is not None: d['limit_high_reflecting_room'] = float(max(r['top_x'] * r['c18'] * a for r in s))
                rows.append(d)
            best = max(rows, key=lambda d: d.get('room', 0)); out['table'][f'{lab}|{z}'] = dict(rows=rows, best=best['tilt'], best_by_breathing_zone=max(rows, key=lambda d: d.get('bz', 0))['tilt'])
            print(f"   {'up to 4 fixtures' if lab == 'few' else '5 or more fixtures' if lab == 'many' else 'every room'}, {z} m ceiling ({rows[0]['n']} rooms)")
            for d in rows:
                print(f"      {'*' if d['tilt'] == best['tilt'] else ' '} {NAME[d['tilt']]:12s} | check x{d['check_low']:.2f} to x{d['check_high']:.2f} | " + (
                    f"{d['mw']:4.1f} mW | whole room {d['room']:.3f}, breathing zone {d['bz']:.3f} | {100 * d['limit_median']:3.0f}%, {100 * d['limit_high']:3.0f}% ({d['limit_high_who']}, {d['limit_high_kind']}) | {d['mw_m3']:.2f} mW/m3 | spare {100 * (d['margin'] - 1):3.0f}% | well-mixed {d['each_well_mixed']:.1f} air changes | {100 * d['room_share_of_default_rated']:.0f}% of the default aim at rated output"
                    + (f" | 7.8% reflection: {d['fail_with_reflection']} rooms over the check, a reflecting room's highest {100 * d['limit_high_reflecting_room']:.0f}%" if 'limit_high_reflecting_room' in d else '') if d['setting'] else 'no setting conforms'))
    tb = [max(v['rows'], key=lambda d: d.get('room', 0)) for k, v in out['table'].items() if k.startswith('few')]
    out['table_few_highest_share'] = max(d['limit_high'] for d in tb); out['table_few_highest_reflecting'] = max(d['limit_high_reflecting_room'] for d in tb)
    tm = [max(v['rows'], key=lambda d: d.get('room', 0)) for k, v in out['table'].items() if k.startswith('many')]
    out['table_many_highest_share'] = max(d['limit_high'] for d in tm)
    allrows = [d for k, v in out['table'].items() if not k.startswith('all') for d in v['rows'] if d['setting']]
    out['any_row_highest_share'] = max(d['limit_high'] for d in allrows); out['any_row_highest_reflecting'] = max(d.get('limit_high_reflecting_room', 0) for d in allrows)
    print(f"   best rows, up to 4 fixtures: highest share of the limit {100 * out['table_few_highest_share']:.0f}% ({100 * out['table_few_highest_reflecting']:.0f}% in a reflecting room); 5 or more: {100 * out['table_many_highest_share']:.0f}%")
    print(f"   any row of either group: highest {100 * out['any_row_highest_share']:.0f}%, in a reflecting room {100 * out['any_row_highest_reflecting']:.0f}%")
    out['ozone_best_rows_ppb'] = [min(d['ozone_ppb_2ach'] for d in tb + tm), max(d['ozone_ppb_2ach'] for d in tb + tm)]; out['mw_m3_best_rows'] = [min(d['mw_m3'] for d in tb + tm), max(d['mw_m3'] for d in tb + tm)]
    out['up_over_bz_best_rows'] = [min(d['up_over_bz'] for d in tb + tm), max(d['up_over_bz'] for d in tb + tm)]; out['share_of_default_rated_best_rows'] = [d['room_share_of_default_rated'] for d in tb]
    print(f"   best rows of both groups: added ozone at 2 air changes per hour {out['ozone_best_rows_ppb'][0]:.1f} to {out['ozone_best_rows_ppb'][1]:.1f} ppb (constant {OZ['C']['aerolamp']:.2f} ppb/h per uW/cm2, surface loss {OZ['decay']} per hour); "
          f"output per room volume {out['mw_m3_best_rows'][0]:.1f} to {out['mw_m3_best_rows'][1]:.1f} mW/m3; fluence rate above 1.8 m over the breathing zone's {out['up_over_bz_best_rows'][0]:.1f} to {out['up_over_bz_best_rows'][1]:.1f}")
    print('   up to 4 fixtures, best rows: ' + ', '.join(
        f"{NAME[d['tilt']]} {d['mw']:.0f} mW: whole room {d['room']:.2f}, well-mixed {d['each_well_mixed']:.1f} air changes, above/breathing {d['up_over_bz']:.1f}, ozone {d['ozone_ppb_2ach']:.1f} ppb, {100 * d['room_share_of_default_rated']:.0f}% of default aim at rated" for d in tb))
    print('   5 or more fixtures, best rows: ' + ', '.join(
        f"{NAME[d['tilt']]} {d['mw']:.0f} mW: whole room {d['room']:.2f}, well-mixed {d['each_well_mixed']:.1f} air changes, above/breathing {d['up_over_bz']:.1f}, ozone {d['ozone_ppb_2ach']:.1f} ppb" for d in tm))

    # ---------------------------------------------------------------- occupants against the assumed dose
    print("\nC. OCCUPANTS: the most exposed person's worst day in 250 as a share of the dose today's check assumes (whole day's dose; in brackets the worst eight hours in a row)")
    out['occupants'] = []
    for z in CEIL:
        for t in TILTS:
            s = sel(t, z); v = np.array([r['top'] for r in s]); v8 = np.array([r['top8'] for r in s]); j = int(np.argmax(v))
            d = dict(ceiling=z, tilt=t, median=float(med(v)), highest=float(v.max()), median8=float(med(v8)), highest8=float(v8.max()), who=s[j]['who'], kind=s[j]['kind'])
            if s[0]['typical'] is not None: d['typical_person_day'] = float(med([r['typical'] for r in s]))
            out['occupants'].append(d)
            print(f"   {z} m  {NAME[t]:12s} | median {100 * d['median']:3.0f}% ({100 * d['median8']:3.0f}%), highest {100 * d['highest']:3.0f}% ({100 * d['highest8']:3.0f}%) {d['who']}, {d['kind']}" + (f" | typical person-day {100 * d['typical_person_day']:.1f}%" if 'typical_person_day' in d else ''))
    v = np.array([r['top'] for r in ROWS]); out['occupants_all'] = dict(median=float(med(v)), highest=float(v.max()), over=int((v > 1).sum()))
    out['occupants_by_tilt'] = {str(t): dict(median=float(med([r['top'] for r in ROWS if r['tilt'] == t])), highest=float(max(r['top'] for r in ROWS if r['tilt'] == t))) for t in TILTS}
    ty = [r['typical'] for r in ROWS if r['typical'] is not None]; out['typical_person_day'] = float(med(ty))
    print(f"   all {len(ROWS)}: median {100 * med(v):.0f}%, highest {100 * v.max():.0f}%, over the assumed dose {int((v > 1).sum())}; typical person-day (aims 60 to 15 up, {len(ty)} configurations) {100 * med(ty):.1f}%")
    print('   by aim, all ceilings: ' + ', '.join(f"{NAME[t]} {100 * d['median']:.0f}% / {100 * d['highest']:.0f}%" for t, d in ((t, out['occupants_by_tilt'][str(t)]) for t in TILTS)))
    out['by_kind'] = {}
    for kind in sorted({r['kind'] for r in ROWS}):
        out['by_kind'][kind] = {str(t): dict(median=float(med([r['top'] for r in ROWS if r['kind'] == kind and r['tilt'] == t])), highest=float(max(r['top'] for r in ROWS if r['kind'] == kind and r['tilt'] == t))) for t in TILTS}
        print(f"   {kind:10s} " + ' | '.join(f"{NAME[t]}: {100 * out['by_kind'][kind][str(t)]['median']:3.0f}%, {100 * out['by_kind'][kind][str(t)]['highest']:3.0f}%" for t in TILTS))

    # ---------------------------------------------------------------- reflection, side check
    print("\nD. SIDE CHECK: 7.8% reflection on every surface. What it adds to the check (median room, highest room) and to the breathing-zone fluence rate (median)")
    out['reflection'] = []
    for z in CEIL:
        for t in TILTS:
            s = sel(t, z); a = np.array([r['c18r'] / r['c18'] - 1 for r in s]); d = dict(ceiling=z, tilt=t, check_add_median=float(med(a)), check_add_high=float(a.max()), bz_add_median=float(med([r['bzr'] / r['bz'] for r in s])))
            out['reflection'].append(d); print(f"   {z} m  {NAME[t]:12s} | check +{100 * d['check_add_median']:.1f}%, +{100 * d['check_add_high']:.1f}% | breathing zone +{100 * d['bz_add_median']:.0f}%")
    out['reflection_by_tilt'] = {str(t): dict(median=float(med([r['c18r'] / r['c18'] - 1 for r in ROWS if r['tilt'] == t])), highest=float(max(r['c18r'] / r['c18'] - 1 for r in ROWS if r['tilt'] == t))) for t in TILTS}
    print('   by aim, all ceilings (median, highest): ' + ', '.join(f"{NAME[t]} +{100 * d['median']:.1f}% / +{100 * d['highest']:.0f}%" for t, d in ((t, out['reflection_by_tilt'][str(t)]) for t in TILTS)))

    # ---------------------------------------------------------------- pathogens in the three hand-built rooms
    print("\nE. PATHOGENS, three hand-built rooms, 2.7 m ceiling, fixtures in the corners 0.1 m below the ceiling, OpenFOAM diffuser air. Equivalent air changes = (ventilation + deposition) x cut / (1 - cut), cut = reduction in inhaled dose")
    out['pathogen'] = {}
    for room in ('office', 'classroom', 'waiting'):
        r = json.load(open(os.path.join(RES, f'effect_tilt_{room}.json'))); M = np.array([d['inhaled'] for d in r['seeds'].values()]); cut = 1 - M / M[:, :, :1]; lam = r['vent_ach'] + r['dep']; ks = r['ks']; i = ks.index(2.62)
        R = dict(days=len(r['seeds']), vent_ach=r['vent_ach'], dep=r['dep'], ks=ks, conds=[]); out['pathogen'][room] = R
        print(f"   {room}: {R['days']} days, {r['vent_ach']:g} air changes per hour of ventilation, deposition {r['dep']:.2f} per hour, {len(ks)} rate constants {ks}")
        for ci, c in enumerate(r['conds']):
            if c['tilt'] is None: continue
            ti = r['tilts'].index(c['tilt']); lv = c['level']; x = float(cut[:, i, ci].mean()); e_f = 3.6 * 2.62 * r['room_mean'][ti] * lv
            d = dict(tilt=c['tilt'], what=c['what'], mw=c['mw'], cut=x, cut_low_day=float(cut[:, i, ci].min()), cut_high_day=float(cut[:, i, ci].max()), each=float(lam * x / (1 - x)), each_formula=float(e_f),
                     room_mean=r['room_mean'][ti] * lv, bz=r['bz_mean'][ti] * lv, up=r['up_mean'][ti] * lv, cut_by_k={str(k): float(cut[:, ks.index(k), ci].mean()) for k in ks})
            R['conds'].append(d)
            print(f"      {NAME[c['tilt']]:12s} {'conforms today' if c['what'] == 'today' else 'rated output  '} {d['mw']:5.1f} mW | inhaled SARS-CoV-2 dose cut {100 * x:4.1f}% | equivalent air changes {d['each']:4.1f} (well-mixed formula {d['each_formula']:4.1f}, {100 * (d['each_formula'] / d['each'] - 1):+.0f}%) | breathing zone {d['bz']:.3f}, above 1.8 m {d['up']:.3f}")
    P = out['pathogen']
    def get(room, tilt, what): return [d for d in P[room]['conds'] if d['tilt'] == tilt and d['what'] == what][0]
    out['pathogen_summary'] = dict(
        each_today={str(t): [get(rm, t, 'today')['each'] for rm in P] for t in (60, 75, 90, 105)}, cut_today={str(t): [get(rm, t, 'today')['cut'] for rm in P] for t in (60, 75, 90, 105)},
        each_rated={str(t): [get(rm, t, 'full')['each'] for rm in P] for t in (60, 75, 90, 105)}, mw_today={str(t): [get(rm, t, 'today')['mw'] for rm in P] for t in (60, 75, 90, 105)},
        up_vs_default_today=[get(rm, 105, 'today')['each'] / get(rm, 60, 'today')['each'] for rm in P], default_rated_vs_up=[get(rm, 60, 'full')['each'] / get(rm, 105, 'today')['each'] for rm in P],
        formula_over_run_up=[get(rm, 105, 'today')['each_formula'] / get(rm, 105, 'today')['each'] - 1 for rm in P], formula_over_run_default=[get(rm, 60, 'today')['each_formula'] / get(rm, 60, 'today')['each'] - 1 for rm in P],
        formula_over_run_level=[get(rm, 90, 'today')['each_formula'] / get(rm, 90, 'today')['each'] - 1 for rm in P])
    S = out['pathogen_summary']
    # which fluence rate the inhaled-dose cut follows: equivalent air changes over 3.6 x k x fluence rate, for the whole room and for the breathing zone, at the four aims
    S['each_per_room_fluence'] = {rm: [get(rm, t, 'today')['each'] / (3.6 * 2.62 * get(rm, t, 'today')['room_mean']) for t in (60, 75, 90, 105)] for rm in P}
    S['each_per_bz_fluence'] = {rm: [get(rm, t, 'today')['each'] / (3.6 * 2.62 * get(rm, t, 'today')['bz']) for t in (60, 75, 90, 105)] for rm in P}
    for rm in P:
        print(f"   {rm}: equivalent air changes over 3.6 x k x fluence rate at 60, 75, level, 15 up: whole room {', '.join(f'{x:.2f}' for x in S['each_per_room_fluence'][rm])}; breathing zone {', '.join(f'{x:.2f}' for x in S['each_per_bz_fluence'][rm])}")
    print(f"   15 up against the default aim, both at the output that conforms: {', '.join(f'{x:.1f} times' for x in S['up_vs_default_today'])}; default aim at rated output against 15 up: {', '.join(f'{x:.1f} times' for x in S['default_rated_vs_up'])}")
    print(f"   well-mixed formula over the run: default aim {', '.join(f'{100 * x:+.0f}%' for x in S['formula_over_run_default'])}; level {', '.join(f'{100 * x:+.0f}%' for x in S['formula_over_run_level'])}; 15 up {', '.join(f'{100 * x:+.0f}%' for x in S['formula_over_run_up'])}")

    # ---------------------------------------------------------------- where the brightest point is; many fixtures
    if geo:
        out['geometry'] = geo['one']; out['many_fixtures'] = geo['many']
        print("\nF. ONE FIXTURE: where the brightest point of the eye plane at 1.8 m sits (floor distance from the fixture, straight-line distance, angle off the beam axis)")
        for d in geo['one']:
            print(f"   {d['LZ']} m ceiling, fixture at {d['fix_z']:.2f} m, {NAME[d['tilt']]:12s} | eye plane: {d['eye']['floor_m']:.1f} m along the floor, {d['eye']['line_m']:.1f} m straight-line, {d['eye']['off_axis_deg']:.0f} deg off axis | skin plane: {d['skin']['floor_m']:.1f} m, {d['skin']['off_axis_deg']:.0f} deg")
        print("   SEVEN FIXTURES: the check with every fixture in the room against each fixture alone")
        for d in geo['many']: print(f"   {d['key']} {NAME[d['tilt']]}: {d['LX']} x {d['LY']} m, {d['n_fix']} fixtures: all x{d['all']:.2f}, alone x{d['alone_low']:.2f} to x{d['alone_high']:.2f}")
    else:
        print("\n(no results/r12_geometry.json yet: run  py r12_numbers.py geometry)")
    json.dump(out, open(os.path.join(RES, 'r12_numbers.json'), 'w'), indent=1); print('\nwrote results/r12_numbers.json')


if __name__ == '__main__':
    geometry() if sys.argv[1:] == ['geometry'] else main()
