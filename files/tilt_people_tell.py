"""Tables from tilt_people.py's results (results/v2_tilt/): what people get under Aerolamps on the walls aimed 60, 75,
90 (level) and 105 degrees from straight down (15 degrees above level). Reads stored results only.

Per configuration: the most exposed person's worst day in 250 as a share of the dose today's check assumes ('top';
guv-calcs' own check with all fixtures in the room, and its own eye rule applied to the person; 'top_all' counts every
fixture on the eye at once, as the stored second set did). The keep-clear condition is taken from the same floor plan's
stored row (rule_rows.py): where the all-day places are does not depend on the tilt.

py tilt_people_tell.py   ->  logs/tilt_people.txt when redirected
"""
import os, json, glob
from collections import defaultdict
import numpy as np
from rule_rows import rows as rule_rows_of, clear

HERE = os.path.dirname(os.path.abspath(__file__)); med = np.median; FAR = 1e9
R = {}
for f in glob.glob(os.path.join(HERE, 'results', 'v2_tilt', '*.json')): R.update(json.load(open(f)))
GEO = {r['key']: r for r in rule_rows_of() if r['set'] == 'second'}
ROWS = []
for r in R.values():
    w = r['worst_by_day']; m = r['meta']; lim = m['icnirp']; d = int(np.argmax(w['share'])); g = GEO[r['key']]
    ROWS.append(dict(key=r['key'], plan=r['plan'], kind=r['kind'], LZ=r['LZ'], tilt=r['tilt'], base=r['base_tilt'], n_fix=r['n_fix'], c18=r['check18'], c13=r['check13'], csum=r['check_sum'],
                     top=max(w['share']), top_all=max(w['share_all']), top8=max(w['share_w8']), med_day=float(med(w['share'])), who=w['who'][d], eye_person=bool(w['eye_sets'][d]),
                     eye_check=m['eye18'] / lim[1] > m['skin18'] / lim[0], mw=m['power_mw'], bz=m['bz_mean'], room=m['room_mean'], frac13=r['check13'] / r['check18'],
                     al=g['al'], pe=g['pe'], dn=g['dn'], h=g['h'], days=r['days']))
TILTS = sorted({r['tilt'] for r in ROWS}); CEIL = sorted({r['LZ'] for r in ROWS}); RATED = ROWS[0]['mw']
print(f"{len(ROWS)} configurations, {len({r['plan'] for r in ROWS})} floor plans, {ROWS[0]['days']} days each. Aerolamp on the walls, rated {RATED:.0f} mW. Tilt in degrees from straight down: 90 = level, 105 = 15 degrees above level.")


def sel(t, z=None, zmax=None): return [r for r in ROWS if r['tilt'] == t and (z is None or abs(r['LZ'] - z) < 0.05) and (zmax is None or r['LZ'] <= zmax + 0.05)]


def pct(v, q): return float(np.percentile(v, q)) if len(v) else float('nan')


print("\n1. THE MOST EXPOSED PERSON'S WORST DAY as a share of the dose today's check assumes (eight hours at the brightest point at 1.8 m)")
print("   ceiling tilt |   n | check at rated output, median x the limit | eye plane sets the check | share: median, 9 in 10 below, highest | highest counting every fixture on the eye at once | highest, worst eight hours in a row | most exposed (highest case)")
for z in CEIL:
    for t in TILTS:
        s = sel(t, z); a = np.array([r['top'] for r in s]); hi = max(s, key=lambda r: r['top'])
        print(f"   {z} m  {t:3d} | {len(s):3d} | x{med([r['c18'] for r in s]):5.2f} | {100 * np.mean([r['eye_check'] for r in s]):3.0f}% | {100 * med(a):3.0f}%, {100 * pct(a, 90):3.0f}%, {100 * a.max():3.0f}% | {100 * max(r['top_all'] for r in s):3.0f}% | {100 * max(r['top8'] for r in s):3.0f}% | {hi['who']} ({hi['kind']} {hi['plan']})")
    print()

print("2. HOW MANY HOURS at the brightest point would cover everybody: configurations with somebody over N hours' worth, of all (no keep-clear condition)")
print("   ceilings      tilt |   n | over 4 h | over 5 h | over 6 h | over 7 h | over 8 h (today's assumption)")
for nm, zmax in (('up to 3.0 m', 3.0), ('all (to 3.6 m)', None)):
    for t in TILTS:
        s = sel(t, zmax=zmax); a = np.array([r['top'] for r in s])
        print(f"   {nm:14s} {t:3d} | {len(s):3d} | " + ' | '.join(f"{int((a > n / 8 + 1e-9).sum()):3d}" for n in (4, 5, 6, 7, 8)))

print("\n3. THE SEATED CHECK (eight hours at the brightest point at 1.3 m, not 1.8 m): somebody over what it allows / configurations that meet the condition, and the nearest case as a share of what it allows")
print("   ceiling tilt | it allows, median share of today's assumed dose | no condition | all-day places 1 m clear of each lamp and of the line it points along | the same, 0.75 m")
for z in CEIL:
    for t in TILTS:
        s = sel(t, z); out = []
        for zone in (None, (1.0, FAR), (0.75, FAR)):
            m = [r for r in s if zone is None or clear(r, *zone)]; q = np.array([r['top'] / r['frac13'] for r in m])
            out.append(f"{int((q > 1 + 1e-9).sum()):3d}/{len(m):3d} {100 * q.max() if len(q) else 0:4.0f}%")
        print(f"   {z} m  {t:3d} | {100 * med([r['frac13'] for r in s]):3.0f}% | " + ' | '.join(out))
    print()

print("4. OUTPUT AND BREATHING-ZONE FLUENCE RATE, medians over the floor plans. mW per fixture (never above the rated output), fluence rate in uW/cm2 (ASHRAE 62.1 breathing zone, no reflection counted)")
print("   'nobody over' = the output at which the most exposed person's worst day in 250 is exactly at the ICNIRP limit: the most any rule could allow in that room")
print("   ceiling tilt | today's check: mW, breathing zone | seated check: mW, breathing zone | nobody over: mW, breathing zone, whole room | at rated output: somebody over the limit in")
for z in CEIL:
    for t in TILTS:
        s = sel(t, z); f18 = np.array([min(1, 1 / r['c18']) for r in s]); f13 = np.array([min(1, 1 / r['c13']) for r in s]); fp = np.array([min(1, 1 / (r['top'] * r['c18'])) for r in s])
        bz = np.array([r['bz'] for r in s]); rm = np.array([r['room'] for r in s]); mw = np.array([r['mw'] for r in s])
        print(f"   {z} m  {t:3d} | {med(mw * f18):5.1f}, {med(bz * f18):.3f} | {med(mw * f13):5.1f}, {med(bz * f13):.3f} | {med(mw * fp):5.1f}, {med(bz * fp):.3f}, {med(rm * fp):.3f} | {100 * np.mean([r['top'] * r['c18'] > 1 for r in s]):3.0f}%")
    print()

print("5. THE SAME ROOM AT ANOTHER TILT, against tilt 60 (median of the per-room ratios; ceilings up to 3.0 m and all)")
BY = {(r['key'], r['tilt']): r for r in ROWS}
for nm, zmax in (('up to 3.0 m', 3.0), ('all', 9)):
    for t in TILTS:
        if t == 60: continue
        a = defaultdict(list)
        for (k, tt), r in BY.items():
            if tt != t or r['LZ'] > zmax + 0.05: continue
            r0 = BY[(k, 60)]
            a['share'].append(r['top'] / r0['top']); a['today'].append(r['bz'] * min(1, 1 / r['c18']) / (r0['bz'] * min(1, 1 / r0['c18'])))
            a['people'].append(r['bz'] * min(1, 1 / (r['top'] * r['c18'])) / (r0['bz'] * min(1, 1 / (r0['top'] * r0['c18']))))
            a['dose'].append(r['top'] * r['c18'] / (r0['top'] * r0['c18'])); a['bzr'].append(r['bz'] / r0['bz'])
        print(f"   {nm:11s} tilt {t:3d}: share of the assumed dose x{med(a['share']):.2f} | at the same output: most exposed person's dose x{med(a['dose']):.2f}, breathing-zone fluence x{med(a['bzr']):.2f} | "
              f"breathing zone under today's check x{med(a['today']):.2f} | breathing zone with nobody over x{med(a['people']):.2f}")

print("\n6. WHO IS MOST EXPOSED (the highest person-day of each configuration), by tilt: role, and whether the eye or the skin reading set it")
for t in TILTS:
    s = sel(t); c = defaultdict(int)
    for r in s: c[r['who']] += 1
    top = sorted(c.items(), key=lambda kv: -kv[1])[:6]
    print(f"   tilt {t:3d}: eye reading in {100 * np.mean([r['eye_person'] for r in s]):3.0f}% | " + ', '.join(f"{k} {v}" for k, v in top))

print("\n7. BY KIND OF ROOM, ceilings up to 3.6 m: highest share by tilt (median in brackets)")
for kind in sorted({r['kind'] for r in ROWS}):
    print(f"   {kind:10s} " + ' | '.join(f"tilt {t}: {100 * max(r['top'] for r in sel(t) if r['kind'] == kind):3.0f}% ({100 * med([r['top'] for r in sel(t) if r['kind'] == kind]):3.0f}%)" for t in TILTS))

print("\n8. THIS RUN AGAINST THE STORED ONE, where the tilt is the floor plan's own (60 or 75): share with guv-calcs' eye rule over the stored share (every fixture on the eye at once, over the added-up check)")
same = [r for r in ROWS if r['tilt'] == r['base']]
for t in (60, 75):
    s = [r for r in same if r['tilt'] == t]
    if not s: continue
    stored = np.array([r['top_all'] * r['c18'] / r['csum'] for r in s]); new = np.array([r['top'] for r in s])
    print(f"   tilt {t}: {len(s)} configurations; stored share median {100 * med(stored):.0f}%, highest {100 * stored.max():.0f}%; now median {100 * med(new):.0f}%, highest {100 * new.max():.0f}%; ratio now / stored: median {med(new / stored):.3f}, {min(new / stored):.3f} to {max(new / stored):.3f}; "
          f"added-up check over guv-calcs' own: median {med([r['csum'] / r['c18'] for r in s]):.3f}, up to {max(r['csum'] / r['c18'] for r in s):.3f}")
