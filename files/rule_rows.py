"""One row per configuration of both sets, for testing rules on stored results (used by best_rule.py and
rule_simplify.py). Nothing is printed and nothing is run when this is imported, apart from simple_rule.py's own loading
(its tables are swallowed).

Each row: the most exposed person's share of today's assumed dose (top), where the all-day places are relative to every
fixture (al = metres out in the direction a tilted fixture faces, pe = metres to the side of that direction, dn = floor
distance from the spot under a fixture pointing straight down; one entry per place and fixture), the stored check at
1.8 m (chk), rated output (mw), fluence rates (bz = breathing zone, room = whole room), and frac[Z] = what "eight hours
at the brightest point at Z" allows as a share of today's assumed dose, from guv-calcs' planes (plane_stats.py guv1/guv2).
"""
import io, os, json, glob, math, contextlib
from collections import defaultdict
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
with contextlib.redirect_stdout(io.StringIO()):
    import simple_rule as SR                      # runs its own tables when imported; they are not wanted here
EPS = SR.EPS


def load(name):
    p = os.path.join(HERE, 'results', name)
    return json.load(open(p)) if os.path.exists(p) else {}


def rows(vol=False, fix=True):
    """vol=True: the check at Z from the 0.1 m volumes (first set only), as a comparison. fix=False: the check as stored (see below)."""
    PS1, PS2, G1, G2 = load('plane_stats_v1.json'), load('plane_stats_v2.json'), load('plane_guv1.json'), load('plane_guv2.json'); M2 = {}
    for fn in glob.glob(os.path.join(HERE, 'results', 'v2', '*.json')):
        for k, v in json.load(open(fn)).items():
            M2[k] = dict(icnirp=v['meta']['icnirp'], mw=v['meta']['power_mw'], chk=v['check_icnirp'], room=v['meta']['room_mean_fluence'], lamp=v['lamp'], who=v['worst_by_day']['who'][int(np.argmax(v['worst_by_day']['share']))])
    R = []
    for r in SR.A + SR.B:
        second = r['set'] == 'second'; key = r['key']
        if second: m = M2[key]; lim = m['icnirp']; chk = m['chk']; mw = m['mw']; room = m['room']; bz = PS2[key]['bz_mean'] if key in PS2 else None; g = G2.get(key); who = m['who']; lamp = m['lamp']
        else:
            f = PS1[key]; lim = f['icnirp']; chk = max(f['guv_skin'] / lim[0], f['guv_eye'] / lim[1]); mw = f['power_mw']; room = f['room_mean']; bz = f['bz_mean']; g = G1.get(key); who = ''; lamp = key.split('__')[-1]
            if vol: g = {z: v[:2] for z, v in f['peaks'].items()}
        if g is None: continue
        # 2026-12-19 14:20. The stored check added up the planes of one-fixture rooms. That is guv-calcs' figure for the skin plane but not for the
        # eye plane: with several fixtures guv-calcs counts at each point only the fixtures within 60 degrees of one another (tilt_people.py has the
        # detail), so the stored check is too high wherever the eye plane sets it (453 first-set and 113 second-set configurations by more than 2%,
        # up to 1.9 times). chk is now guv-calcs' own, all fixtures in one room (plane_guv1/2.json at 1.8 m), and top is the stored share put over
        # that check. top still counts every fixture on the eye at once, so where the eye sets it, it is an upper bound.
        stored = chk; top = r['top']
        if fix and not vol: chk = max(g['1.8'][0] / lim[0], g['1.8'][1] / lim[1]); top = r['top'] * stored / chk
        P = SR.places_of(r); Ls = SR.lamps_of(r); al = []; pe = []; dn = []
        for l in Ls:
            if len(P) == 0: break
            ax, ay = float(l['aimx']) - l['x'], float(l['aimy']) - l['y']; dx = P[:, 0] - l['x']; dy = P[:, 1] - l['y']; ah = math.hypot(ax, ay)
            if ah < 1e-6: dn.append(np.hypot(dx, dy))
            else: al.append((dx * ax + dy * ay) / ah); pe.append(np.abs(dx * ay - dy * ax) / ah)
        R.append(dict(key=key, set='second' if second else 'first', sub=r['set'], kind=r['kind'], LZ=r['LZ'], wall=r['wall'], h=r['h'], top=top, top_stored=r['top'], chk_stored=stored, group=r['group'], built=r['set'] != 'keep-clear', who=who, lamp=lamp, tilt=r.get('tilt'),
                      al=np.concatenate(al) if al else np.zeros(0), pe=np.concatenate(pe) if pe else np.zeros(0), dn=np.concatenate(dn) if dn else np.zeros(0), chk=chk, mw=mw, bz=bz, room=room,
                      frac={z: max(v[0] / lim[0], v[1] / lim[1]) / chk for z, v in g.items()}))
    return R


def clear(r, half, depth, scaled=False, under=None):
    """True when no all-day place is in any fixture's zone: `half` m to each side of the way a tilted fixture faces for its
    first `depth` m (the 0.3 m behind it counted), or within `under` m (default `half`) of the spot under a fixture pointing
    straight down. scaled: half is a multiple of h."""
    hw = half * r['h'] if scaled else half; un = hw if under is None else under
    return not (((r['al'] >= -0.3) & (r['al'] < depth - EPS) & (r['pe'] < hw - EPS)).any() or (r['dn'] < un - EPS).any())


def allowed(r, a):
    """the share of today's assumed dose that the assumption a allows: ('h', N) hours standing, or ('sit', Z) eight hours at Z m"""
    return a[1] / 8 if a[0] == 'h' else r['frac'][f'{a[1]:.1f}']


def score(ROWS, a, zone, zmax, zmin=0.0, test=None):
    """zone = None or the arguments of clear(); test = a function of a row in place of the zone"""
    ok = test if test is not None else ((lambda r: True) if zone is None else (lambda r: clear(r, *zone))); out = {}
    for st in ('first', 'second'):
        sc = [r for r in ROWS if r['set'] == st and zmin - 0.05 <= r['LZ'] <= zmax + 0.05]; met = [r for r in sc if ok(r)]
        G = defaultdict(list)
        for r in sc:
            if r['built']: G[r['group']].append(r)
        gm = sum(1 for g in G.values() if ok(g[0]))
        ratio = np.array([r['top'] / allowed(r, a) for r in met]); mult = np.array([1 / allowed(r, a) for r in met])
        out[st] = dict(scope=len(sc), meet=len(met), over=int((ratio > 1 + 1e-9).sum()), worst=float(ratio.max()) if len(met) else 0.0, rooms=gm, rooms_of=len(G), mult_med=float(np.median(mult)) if len(met) else 0.0)
    return out


def line(nm, o, w=30):
    f, s = o['first'], o['second']
    return (f"  {nm:{w}s} | first {f['meet']:5d} meet, over {f['over']:4d}, nearest {100 * f['worst']:3.0f}%, rooms {100 * f['rooms'] / max(f['rooms_of'], 1):3.0f}%, x{f['mult_med']:.2f}"
            f" | second {s['meet']:5d} meet, over {s['over']:4d}, nearest {100 * s['worst']:3.0f}%, rooms {100 * s['rooms'] / max(s['rooms_of'], 1):3.0f}%, x{s['mult_med']:.2f}")
