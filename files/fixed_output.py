"""His question 2026-12-19 12:25: "A lot of lamps aren't dimmable: what would be a reasonable way to install them?"
Second set, every lamp file at its RATED output (Illuminate's lamp files as guv-calcs ships them). Stored results only
(rule_rows.py). A lamp that cannot dim has three things left to set: the ceiling it goes under, its tilt, its on-time.

py fixed_output.py  ->  logs/fixed_output.txt when redirected
"""
import numpy as np
from rule_rows import rows, clear

R = [r for r in rows() if r['set'] == 'second']; FAR = 1e9
print('1. AT RATED OUTPUT, per ceiling height: share of configurations where the check passes today (1.8 m) / passes seated (1.3 m) / nobody simulated is over,')
print('   then the median check as a multiple of the limit (today, seated). Wall fixtures sit 0.15 m under the ceiling, never above 3.2 m.')
for wall in (True, False):
    for lamp in sorted({r['lamp'] for r in R if r['wall'] == wall}):
        s0 = [r for r in R if r['wall'] == wall and r['lamp'] == lamp]; t = f" {'wall' if wall else 'ceiling':7s} {lamp:15s} {np.median([r['mw'] for r in s0]):4.0f} mW"
        for z in (2.4, 2.7, 3.0, 3.3, 3.6, 4.0, 4.5):
            s = [r for r in s0 if abs(r['LZ'] - z) < 0.05]
            if not s: continue
            chk = np.array([r['chk'] for r in s]); c13 = np.array([r['chk'] * r['frac']['1.3'] for r in s]); pers = np.array([r['chk'] * r['top'] for r in s])
            t += f" | {z}: {100 * (chk <= 1).mean():3.0f}/{100 * (c13 <= 1).mean():3.0f}/{100 * (pers <= 1).mean():3.0f}% x{np.median(chk):.1f},{np.median(c13):.1f}"
        print(t)

print('\n2. Keep-clear clause met (no all-day place within 1 m of the lamp or of the line it points along), ceilings up to 3.0 m: configurations where the SEATED')
print('   check passes at rated output, how many of those have somebody over, and the highest person as a share of the limit')
for wall in (True, False):
    for lamp in sorted({r['lamp'] for r in R if r['wall'] == wall}):
        allc = [r for r in R if r['wall'] == wall and r['lamp'] == lamp and r['LZ'] <= 3.05 and clear(r, 1.0, FAR)]; s = [r for r in allc if r['chk'] * r['frac']['1.3'] <= 1]
        print(f"   {'wall' if wall else 'ceiling':7s} {lamp:15s}: clause met in {len(allc):3d}, seated check passes in {len(s):3d}, somebody over in {sum(r['chk'] * r['top'] > 1 for r in s)}, highest person {100 * max([r['chk'] * r['top'] for r in s], default=0):.0f}%")

print('\n3. TILT of wall fixtures (degrees from straight down): median output that conforms, as a multiple of the same lamp file at tilt 60 under the same ceiling')
for z in (2.4, 2.7, 3.0):
    base = {}
    for lamp in sorted({r['lamp'] for r in R if r['wall']}):
        for t in (45, 60, 75):
            s = [r for r in R if r['wall'] and r['lamp'] == lamp and r['tilt'] == t and abs(r['LZ'] - z) < 0.05]
            if s: base[(lamp, t)] = (np.median([r['mw'] / r['chk'] for r in s]), np.median([r['mw'] / (r['chk'] * r['frac']['1.3']) for r in s]), len(s))
    for t in (45, 75):
        ls = [l for l in {k[0] for k in base} if (l, t) in base and (l, 60) in base]; a = [base[(l, t)][0] / base[(l, 60)][0] for l in ls]; b = [base[(l, t)][1] / base[(l, 60)][1] for l in ls]
        print(f"   {z} m, tilt {t} against 60: today x{np.median(a):.2f} ({min(a):.2f}-{max(a):.2f}), seated x{np.median(b):.2f} ({min(b):.2f}-{max(b):.2f})")
    print(f"   {z} m aerolamp, mW that conforms today / seated: " + ', '.join(f"tilt {t}: {base[('aerolamp', t)][0]:.1f} / {base[('aerolamp', t)][1]:.1f} (n {base[('aerolamp', t)][2]})" for t in (45, 60, 75)))

print('\n4. ON-TIME that conforms at rated output (the limit is a dose over eight hours): median share of the time, today / seated')
for wall in (True, False):
    for lamp in sorted({r['lamp'] for r in R if r['wall'] == wall}):
        t = f"   {'wall' if wall else 'ceiling':7s} {lamp:15s}"
        for z in (2.4, 2.7, 3.0):
            s = [r for r in R if r['wall'] == wall and r['lamp'] == lamp and abs(r['LZ'] - z) < 0.05]
            t += f" | {z} m: {100 * min(1, np.median([1 / r['chk'] for r in s])):3.0f}% / {100 * min(1, np.median([1 / (r['chk'] * r['frac']['1.3']) for r in s])):3.0f}%"
        print(t)
