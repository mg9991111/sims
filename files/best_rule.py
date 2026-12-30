"""Which rule is the best combination of simple and effective (his words, 2026-12-19 10:29). Stored results only:
the shares of both sets (results/aim_rule.json, results/score2.json, results/v2/) and the field figures of plane_stats.py.

A rule = a condition on where people are stationed + what the assessment assumes when the condition is met.
  assumption 'N h'      a person STANDS at the brightest point of the 1.8 m plane for N hours (today: 8)
  assumption 'sit Z'    a person's head is at the brightest point of the plane at Z metres for eight hours
                        (Z = 1.3 is seated head height: "assume the person at the brightest point sits there all day")
  condition  zone       no all-day seat or post inside the zone of any fixture: `half` metres to each side of the way a
                        tilted fixture faces for its first `depth` metres, or within `half` metres of the spot under a
                        fixture pointing straight down (floor distances; simple_rule.box_clear). `half` is either a fixed
                        number of metres or a multiple of h, the fixture's height above 1.8 m.
The assumption holds in a configuration when the most exposed person's worst day in 250 is no more than the assumed dose:
share <= N/8, or share <= (check at Z) / (check at 1.8 m), the checks being the larger of the skin and the eye reading
against their ICNIRP limits, read off guv-calcs' own planes at its default spacing (plane_stats.py guv1 / guv2), as
today's check was. With --vol the check at Z is taken from the 0.1 m volumes instead (first set only), as a comparison.

py best_rule.py [--vol]  ->  printed tables (logs/best_rule.txt when redirected), results/best_rule.json
"""
import io, os, sys, json, glob, math, contextlib
from collections import defaultdict
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); VOL = '--vol' in sys.argv
with contextlib.redirect_stdout(io.StringIO()):
    import simple_rule as SR                      # runs its own tables when imported; they are not wanted here
EPS = SR.EPS


def load(name):
    p = os.path.join(HERE, 'results', name)
    return json.load(open(p)) if os.path.exists(p) else {}


PS1, PS2, G1, G2 = load('plane_stats_v1.json'), load('plane_stats_v2.json'), load('plane_guv1.json'), load('plane_guv2.json')
M2 = {}
for fn in glob.glob(os.path.join(HERE, 'results', 'v2', '*.json')):
    for k, v in json.load(open(fn)).items(): M2[k] = dict(icnirp=v['meta']['icnirp'], mw=v['meta']['power_mw'], chk=v['check_icnirp'], room=v['meta']['room_mean_fluence'], lamp=v['lamp'], who=v['worst_by_day']['who'][int(np.argmax(v['worst_by_day']['share']))])

ROWS = []
for r in SR.A + SR.B:
    second = r['set'] == 'second'; key = r['key']
    if second: m = M2[key]; lim = m['icnirp']; chk = m['chk']; mw = m['mw']; room = m['room']; bz = PS2[key]['bz_mean'] if key in PS2 else None; g = G2.get(key); who = m['who']; lamp = m['lamp']
    else:
        f = PS1[key]; lim = f['icnirp']; chk = max(f['guv_skin'] / lim[0], f['guv_eye'] / lim[1]); mw = f['power_mw']; room = f['room_mean']; bz = f['bz_mean']; g = G1.get(key); who = ''; lamp = key.split('__')[-1]
        if VOL: g = {z: v[:2] for z, v in f['peaks'].items()}
    if g is None: continue
    P = SR.places_of(r); Ls = SR.lamps_of(r); al = []; pe = []; dn = []
    for l in Ls:
        if len(P) == 0: break
        ax, ay = float(l['aimx']) - l['x'], float(l['aimy']) - l['y']; dx = P[:, 0] - l['x']; dy = P[:, 1] - l['y']; ah = math.hypot(ax, ay)
        if ah < 1e-6: dn.append(np.hypot(dx, dy))
        else: al.append((dx * ax + dy * ay) / ah); pe.append(np.abs(dx * ay - dy * ax) / ah)
    ROWS.append(dict(key=key, set='second' if second else 'first', sub=r['set'], kind=r['kind'], LZ=r['LZ'], wall=r['wall'], h=r['h'], top=r['top'], group=r['group'], built=r['set'] != 'keep-clear', who=who, lamp=lamp, tilt=r.get('tilt'),
                     al=np.concatenate(al) if al else np.zeros(0), pe=np.concatenate(pe) if pe else np.zeros(0), dn=np.concatenate(dn) if dn else np.zeros(0), chk=chk, mw=mw, bz=bz, room=room,
                     frac={z: max(v[0] / lim[0], v[1] / lim[1]) / chk for z, v in g.items()}))
print(f"{len(ROWS)} configurations ({sum(r['set'] == 'first' for r in ROWS)} first set, {sum(r['set'] == 'second' for r in ROWS)} second set); check at Z from {'the 0.1 m volumes (first set)' if VOL else 'guv-calcs planes'}")
d18 = np.array([r['frac']['1.8'] for r in ROWS if '1.8' in r['frac']])
print(f"1.8 m check worked out again here over the stored check: median {np.median(d18):.3f}, {d18.min():.3f} to {d18.max():.3f}")


def clear(r, half, depth, scaled=False):
    hw = half * r['h'] if scaled else half
    return not (((r['al'] >= -0.3) & (r['al'] < depth - EPS) & (r['pe'] < hw - EPS)).any() or (r['dn'] < hw - EPS).any())


def allowed(r, a):
    """the share of today's assumed dose that the assumption a allows: ('h', N) or ('sit', Z)"""
    return a[1] / 8 if a[0] == 'h' else r['frac'][f'{a[1]:.1f}']


def score(a, zone, zmax, zmin=0.0):
    out = {}
    for st in ('first', 'second'):
        sc = [r for r in ROWS if r['set'] == st and zmin - 0.05 <= r['LZ'] <= zmax + 0.05]; met = [r for r in sc if zone is None or clear(r, *zone)]
        G = defaultdict(list)
        for r in sc:
            if r['built']: G[r['group']].append(r)
        gm = sum(1 for g in G.values() if zone is None or clear(g[0], *zone))
        ratio = np.array([r['top'] / allowed(r, a) for r in met]); mult = np.array([1 / allowed(r, a) for r in met])
        out[st] = dict(scope=len(sc), meet=len(met), over=int((ratio > 1 + 1e-9).sum()), worst=float(ratio.max()) if len(met) else 0.0, rooms=gm, rooms_of=len(G), mult_med=float(np.median(mult)) if len(met) else 0.0)
    return out


def line(nm, o):
    f, s = o['first'], o['second']
    return (f"  {nm:30s} | first {f['meet']:5d} meet, over {f['over']:4d}, nearest {100 * f['worst']:3.0f}%, rooms {100 * f['rooms'] / max(f['rooms_of'], 1):3.0f}%, x{f['mult_med']:.2f}"
            f" | second {s['meet']:5d} meet, over {s['over']:4d}, nearest {100 * s['worst']:3.0f}%, rooms {100 * s['rooms'] / max(s['rooms_of'], 1):3.0f}%, x{s['mult_med']:.2f}")


OUT = {}
ZONES = [('no condition', None), ('0.5 m, 4.5 m out', (0.5, 4.5, False)), ('0.75 m, 4.5 m out', (0.75, 4.5, False)), ('1.0 m, 4.5 m out', (1.0, 4.5, False)), ('1.25 m, 4.5 m out', (1.25, 4.5, False)), ('1.5 m, 4.5 m out', (1.5, 4.5, False)),
         ('0.75 x h, 4.5 m out', (0.75, 4.5, True)), ('1.0 x h, 4.5 m out', (1.0, 4.5, True)), ('1.25 x h, 4.5 m out', (1.25, 4.5, True)),
         ('0.75 m, 3.0 m out', (0.75, 3.0, False)), ('0.75 m, 3.5 m out', (0.75, 3.5, False)), ('1.0 m, 3.5 m out', (1.0, 3.5, False)), ('1.25 m, 3.5 m out', (1.25, 3.5, False)), ('1.0 x h, 3.5 m out', (1.0, 3.5, True))]
ASSUME = [('6 h standing', ('h', 6)), ('4 h standing', ('h', 4)), ('3 h standing', ('h', 3)), ('8 h, head at 1.5 m', ('sit', 1.5)), ('8 h, head at 1.4 m', ('sit', 1.4)), ('8 h, head at 1.3 m', ('sit', 1.3)), ('8 h, head at 1.2 m', ('sit', 1.2))]
print('\nEach line: configurations that meet the zone, how many of them have somebody over the assumed dose, the nearest case as a share of what the assumption allows,')
print('rooms as built that meet the zone, and the median multiple of today\'s output the assumption allows.')
for zmax, znm in ((2.7, 'CEILINGS UP TO 2.7 m'), (3.0, 'CEILINGS UP TO 3.0 m'), (3.6, 'CEILINGS UP TO 3.6 m'), (9.9, 'EVERY CEILING HEIGHT (2.4 to 4.5 m)')):
    print(f'\n{znm}')
    for anm, a in ASSUME:
        print(f' {anm}')
        for zn, zone in ZONES:
            o = score(a, zone, zmax); OUT[f'{znm} | {anm} | {zn}'] = o
            if a in (('h', 4), ('h', 3), ('sit', 1.3), ('sit', 1.5)) or zone is None: print(line(zn, o))

print('\nBY CEILING HEIGHT: over / meet, and the nearest case as a share of what is allowed')
for anm, a in (('4 h standing', ('h', 4)), ('8 h, head at 1.3 m', ('sit', 1.3))):
    for zn, zone in (('0.75 m, 4.5 m out', (0.75, 4.5, False)), ('1.0 m, 4.5 m out', (1.0, 4.5, False)), ('1.25 m, 4.5 m out', (1.25, 4.5, False)), ('1.5 m, 4.5 m out', (1.5, 4.5, False)), ('1.0 x h, 4.5 m out', (1.0, 4.5, True))):
        print(f' {anm}, zone {zn}')
        for st in ('first', 'second'):
            t = f'   {st:6s}'
            for z in (2.4, 2.7, 3.0, 3.3, 3.6, 4.0, 4.5):
                o = score(a, zone, z, z)[st]; t += f" | {z} m {o['over']:3d}/{o['meet']:4d} {100 * o['worst']:3.0f}%"
            print(t)

print('\nWHAT THE SEATED ASSUMPTION ALLOWS, by ceiling height: share of today\'s assumed dose (median, lowest to highest) and the multiple of today\'s output')
for st in ('first', 'second'):
    for wall in (True, False):
        t = f"   {st:6s} {'wall' if wall else 'ceiling':7s}"
        for z in (2.4, 2.7, 3.0, 3.3, 3.6, 4.0, 4.5):
            f = np.array([r['frac']['1.3'] for r in ROWS if r['set'] == st and r['wall'] == wall and abs(r['LZ'] - z) < 0.05])
            if len(f): t += f" | {z} m {100 * np.median(f):3.0f}% ({100 * f.min():.0f}-{100 * f.max():.0f}) x{np.median(1 / f):.1f}"
        print(t)

print('\nNEAREST CASES under "8 h, head at 1.3 m", zone 1.0 x h and 4.5 m out')
for r in sorted([r for r in ROWS if clear(r, 1.0, 4.5, True)], key=lambda r: -r['top'] / r['frac']['1.3'])[:14]:
    print(f"   {r['key']:40s} {r['set']:6s} {r['kind']:10s} {r['LZ']} m {'wall' if r['wall'] else 'ceiling':7s} tilt {r['tilt']} | share {100 * r['top']:3.0f}%, allowed {100 * r['frac']['1.3']:3.0f}% | {r['who']}")

print('\nFLUENCE RATE (uW/cm2), rooms as built, medians by ceiling height; breathing zone = 0.075 to 1.8 m up and 0.6 m in from the walls (ASHRAE 62.1), where the volumes')
print('are in hand, else the whole-room mean (marked room). Not capped at the rated output. today = at the output that conforms today; "if met" = every room laid out to meet the zone;')
print('own people = the output at which the most exposed simulated person is at the limit. Zone 1.0 x h, 4.5 m out.')
for st in ('first', 'second'):
    for wall in (True, False):
        print(f" {st} set, {'wall' if wall else 'ceiling'} fixtures")
        for z in (2.4, 2.7, 3.0, 3.3, 3.6, 4.0, 4.5):
            sel = [r for r in ROWS if r['set'] == st and abs(r['LZ'] - z) < 0.05 and r['wall'] == wall and r['built']]
            if len(sel) < 20: continue
            bzok = all(r['bz'] is not None for r in sel); b0 = np.array([(r['bz'] if bzok else r['room']) / r['chk'] for r in sel]); ok = np.array([clear(r, 1.0, 4.5, True) for r in sel])
            f13 = np.array([r['frac']['1.3'] for r in sel]); t = np.array([r['top'] for r in sel]); mw = np.array([r['mw'] / r['chk'] for r in sel])
            print(f"   {z:.1f} m {len(sel):5d} {'bz  ' if bzok else 'room'} | today {np.median(mw):5.1f} mW per fixture, {np.median(b0):.3f} | as built: 4 h {np.median(b0 * np.where(ok, 2, 1)):.3f}, seated {np.median(b0 * np.where(ok, 1 / f13, 1)):.3f}"
                  f" | if met: 4 h {np.median(mw) * 2:5.1f} mW {np.median(b0 * 2):.3f}, seated {np.median(mw / f13):5.1f} mW {np.median(b0 / f13):.3f} | own people {np.median(mw / t):5.1f} mW {np.median(b0 / t):.3f} | meet the zone {100 * ok.mean():.0f}%")
json.dump(OUT, open(os.path.join(HERE, 'results', 'best_rule.json'), 'w'), indent=1)
