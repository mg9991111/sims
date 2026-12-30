"""Tables from up_people.py's results (results/v2_up/): Aerolamps on the walls aimed level and 5, 10, 15, 20 degrees above level, with and
without reflection (every surface 7.8%), the second set's people, 250 days. 60 and 75 degrees: the check with reflection from this run,
people from results/v2_tilt (no reflection). Reads stored results only.

'off' = no reflection anywhere (as the earlier runs, and as Illuminate's page starts). 'on' = the room reflects and the check counts it.
'cross' = the room reflects but the check was run with reflection off.
Dim steps: 20, 40, 70 and 100% of the rated output, taken as shares of the optical output.

py up_people_tell.py   ->  logs/up_people.txt when redirected
"""
import os, json, glob
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); med = np.median; STEPS = (0.2, 0.4, 0.7, 1.0)
U = {}; T = {}
for f in glob.glob(os.path.join(HERE, 'results', 'v2_up', '*.json')): U.update(json.load(open(f)))
for f in glob.glob(os.path.join(HERE, 'results', 'v2_tilt', '*.json')): T.update(json.load(open(f)))
ROWS = []
for k, r in U.items():
    rf = r['refl']
    if 'meta' in r:
        w = r['worst_by_day']; m = r['meta']; d = int(np.argmax(w['share_r']))
        ROWS.append(dict(key=r['key'], plan=r['plan'], kind=r['kind'], LZ=r['LZ'], tilt=r['tilt'], c18=r['check18'], c18r=r['check18r'], c13=r['check13'], c13r=r['check13r'], mw=m['power_mw'], bz=m['bz_mean'], bzr=rf['bz_mean_r'],
                         room=m['room_mean'], roomr=rf['room_mean_r'], top=max(w['share']), top8=max(w['share_w8']), top_r=max(w['share_r']), top_r8=max(w['share_r_w8']), top_x=max(w['share_x']), who=w['who'][d], eye=bool(w['eye_sets_r'][d]), days=r['days'], nfix=r['n_fix']))
    elif k in T:
        s = T[k]; w = s['worst_by_day']; m = s['meta']
        ROWS.append(dict(key=r['key'], plan=r['plan'], kind=r['kind'], LZ=r['LZ'], tilt=r['tilt'], c18=s['check18'], c18r=rf['check18r'], c13=s['check13'], c13r=rf['check13r'], mw=m['power_mw'], bz=m['bz_mean'], bzr=rf['bz_mean_r'],
                         room=m['room_mean'], roomr=rf['room_mean_r'], top=max(w['share']), top8=max(w['share_w8']), top_r=None, top_r8=None, top_x=None, who=None, eye=None, days=s['days'], nfix=s['n_fix']))
TILTS = sorted({r['tilt'] for r in ROWS}); CEIL = sorted({r['LZ'] for r in ROWS}); RATED = ROWS[0]['mw']; NAME = {60: '60 (default)', 75: '75', 90: 'level', 95: '5 up', 100: '10 up', 105: '15 up', 110: '20 up'}
print(f"{len(ROWS)} configurations, {len({r['plan'] for r in ROWS})} floor plans. Aerolamp on the walls, rated {RATED:.0f} mW a fixture. Reflection, where on: 7.8% on every surface. Medians are over the floor plans at that ceiling.")


def sel(t, z): return [r for r in ROWS if r['tilt'] == t and abs(r['LZ'] - z) < 0.05]


def step(c):
    ok = [s for s in STEPS if s * c <= 1 + 1e-9]; return max(ok) if ok else 0.0


def cont(c): return min(1.0, 1 / c)


print("\n1. TODAY'S CHECK (eight hours at the brightest point at 1.8 m, guv-calcs' own) at rated output, as multiples of the limit, and what reflection adds to it")
print("   ceiling aim          |   n | check, median: off, on | reflection raises the check: median, highest | rooms that pass at rated output: off, on")
for z in CEIL:
    for t in TILTS:
        s = sel(t, z); up = np.array([r['c18r'] / r['c18'] - 1 for r in s])
        print(f"   {z} m  {NAME[t]:12s} | {len(s):3d} | x{med([r['c18'] for r in s]):5.2f}, x{med([r['c18r'] for r in s]):5.2f} | +{100 * med(up):4.1f}%, +{100 * up.max():4.1f}% | {sum(r['c18'] <= 1 for r in s):3d}, {sum(r['c18r'] <= 1 for r in s):3d}")
    print()

print("2. OUTPUT TODAY'S CHECK ALLOWS (mW per fixture, never above rated) AND THE BREATHING-ZONE FLUENCE RATE AT THAT OUTPUT (uW/cm2, ASHRAE 62.1 breathing zone), medians; a lamp dimmed to any level")
print("   ceiling aim          | off: mW, fluence rate | on: mW, fluence rate (direct + reflected)")
for z in CEIL:
    for t in TILTS:
        s = sel(t, z); f0 = np.array([cont(r['c18']) for r in s]); f1 = np.array([cont(r['c18r']) for r in s])
        print(f"   {z} m  {NAME[t]:12s} | {med([r['mw'] for r in s] * f0):5.1f}, {med([r['bz'] for r in s] * f0):.3f} | {med([r['mw'] for r in s] * f1):5.1f}, {med([(r['bz'] + r['bzr']) for r in s] * f1):.3f}")
    print()

print("3. THE AEROLAMP'S DIM STEPS (20, 40, 70, 100% of rated). Highest step that passes today's check: in EVERY room at that ceiling, and in the median room; breathing-zone fluence rate (median) at the every-room step")
print("   ceiling aim          | off: every room, median room, fluence rate | on: every room, median room, fluence rate | rooms with no passing step: off, on")
BEST = {}
for z in CEIL:
    for t in TILTS:
        s = sel(t, z); s0 = np.array([step(r['c18']) for r in s]); s1 = np.array([step(r['c18r']) for r in s]); a0, a1 = s0.min(), s1.min()
        b0 = med([r['bz'] for r in s]) * a0; b1 = med([r['bz'] + r['bzr'] for r in s]) * a1; BEST[z, t] = (a0, b0, a1, b1)
        print(f"   {z} m  {NAME[t]:12s} | {100 * a0:3.0f}%, {100 * med(s0):3.0f}%, {b0:.3f} | {100 * a1:3.0f}%, {100 * med(s1):3.0f}%, {b1:.3f} | {int((s0 == 0).sum()):2d}, {int((s1 == 0).sum()):2d}")
    print()

print("4. THE MOST EXPOSED PERSON'S WORST DAY IN 250 as a share of the dose today's check assumes. Below 100% = within the limit whenever the check passes.")
print("   ceiling aim          | off: median, highest (worst eight hours in a row) | on: median, highest (worst eight hours) | cross (room reflects, check run with reflection off): median, highest | eye reading sets it | most exposed (highest case, on)")
for z in CEIL:
    for t in TILTS:
        s = sel(t, z); a = np.array([r['top'] for r in s]); line = f"   {z} m  {NAME[t]:12s} | {100 * med(a):3.0f}%, {100 * a.max():3.0f}% ({100 * max(r['top8'] for r in s):3.0f}%)"
        if s[0]['top_r'] is not None:
            b = np.array([r['top_r'] for r in s]); x = np.array([r['top_x'] for r in s]); hi = max(s, key=lambda r: r['top_r'])
            line += f" | {100 * med(b):3.0f}%, {100 * b.max():3.0f}% ({100 * max(r['top_r8'] for r in s):3.0f}%) | {100 * med(x):3.0f}%, {100 * x.max():3.0f}% | {100 * np.mean([r['eye'] for r in s]):3.0f}% | {hi['who']} ({hi['kind']} {hi['plan']})"
        else: line += " | people not run with reflection at this aim"
        print(line)
    print()

print("5. MOUNTING TABLE, reflection OFF (the numbers of record; his word 12-19 21:57: reflectance is too unreliable to be on by default). For each ceiling, every aim at the highest step that passes today's check")
print("   in every room, with the breathing-zone fluence rate (median, uW/cm2) and, at that step, the most exposed person's worst day as a share of the ICNIRP limit: median, highest of the rooms. * = the aim with the most fluence at that ceiling")
for z in CEIL:
    best = max(TILTS, key=lambda t: BEST[z, t][1]); print(f"   {z} m ceiling")
    for t in TILTS:
        s = sel(t, z); a0, b0 = BEST[z, t][:2]; line = f"      {'*' if t == best else ' '} {NAME[t]:12s} | " + (f"{100 * a0:3.0f}% = {RATED * a0:4.1f} mW | {b0:.3f}" if a0 else "no step passes in every room |    -")
        if a0:
            d = np.array([r['top'] * r['c18'] * a0 for r in s]); line += f" | {100 * med(d):3.0f}%, {100 * d.max():3.0f}%"
        print(line)
print("\n   Side check: the same with reflection ON (7.8% on every surface) in the check and in the room")
for z in CEIL:
    best = max(TILTS, key=lambda t: BEST[z, t][3]); print(f"   {z} m ceiling")
    for t in TILTS:
        s = sel(t, z); a1, b1 = BEST[z, t][2:]; line = f"      {'*' if t == best else ' '} {NAME[t]:12s} | " + (f"{100 * a1:3.0f}% = {RATED * a1:4.1f} mW | {b1:.3f}" if a1 else "no step passes in every room |    -")
        if a1 and s[0]['top_r'] is not None:
            d = np.array([r['top_r'] * r['c18r'] * a1 for r in s]); line += f" | {100 * med(d):3.0f}%, {100 * d.max():3.0f}%"
        print(line)

print("\n6. IF THE ROOM REFLECTS BUT THE CHECK WAS RUN WITH REFLECTION OFF (Illuminate's starting state): the every-room step from the check with reflection off, the most exposed person's worst day with reflection as a share of the limit")
print("   ceiling aim          | step | median, highest | rooms with somebody over the limit")
for z in CEIL:
    for t in TILTS:
        s = sel(t, z); a0 = BEST[z, t][0]
        if not a0 or s[0]['top_x'] is None: continue
        d = np.array([r['top_x'] * r['c18'] * a0 for r in s]); print(f"   {z} m  {NAME[t]:12s} | {100 * a0:3.0f}% | {100 * med(d):3.0f}%, {100 * d.max():3.0f}% | {int((d > 1 + 1e-9).sum())} of {len(s)}")
    print()

print("7. BY KIND OF ROOM, all ceilings: highest share of the dose today's check assumes, reflection on (median in brackets)")
for kind in sorted({r['kind'] for r in ROWS}):
    print(f"   {kind:10s} " + ' | '.join(f"{NAME[t]}: {100 * max(r['top_r'] for r in ROWS if r['kind'] == kind and r['tilt'] == t):3.0f}% ({100 * med([r['top_r'] for r in ROWS if r['kind'] == kind and r['tilt'] == t]):3.0f}%)" for t in TILTS if t >= 90))

print("\n8. MOUNTING TABLE BY NUMBER OF LAMPS IN THE ROOM, reflection OFF. From level upward the check is the same in every room with up to 4 lamps and higher with 5 or more (lamps across the room add at the eye).")
print("   Highest step that passes today's check in every room of the group, breathing-zone fluence rate (median of the group, uW/cm2), most exposed person's worst day as a share of the ICNIRP limit: median, highest. * = most fluence")
for lab, grp in (('up to 4 lamps', lambda n: n <= 4), ('5 or more lamps', lambda n: n >= 5)):
    for z in CEIL:
        out = []
        for t in TILTS:
            g = [r for r in sel(t, z) if grp(r['nfix'])]
            if not g: continue
            a = min(step(r['c18']) for r in g); cs = [r['c18'] for r in g]
            out.append((t, a, med([r['bz'] for r in g]) * a, np.array([r['top'] * r['c18'] * a for r in g]), len(g), min(cs), max(cs)))
        if not out: continue
        best = max(out, key=lambda o: o[2])[0]; print(f"   {lab}, {z} m ceiling ({out[0][4]} rooms)")
        for t, a, b, d, n, c0, c1 in out:
            print(f"      {'*' if t == best else ' '} {NAME[t]:12s} | check x{c0:.2f} to x{c1:.2f} | " + (f"{100 * a:3.0f}% = {RATED * a:4.1f} mW | {b:.3f} | {100 * med(d):3.0f}%, {100 * d.max():3.0f}%" if a else "no step passes"))
