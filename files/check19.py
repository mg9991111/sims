"""The mounting table of r12 / r13 with the check made at 1.9 m as well as 1.8 m. 2026-12-20.

Why (his "sure", 12-20 17:39): at the table's upward aims the dose at the brightest point rises 16 to 33% for every
10 cm above 1.8 m (one fixture, plan v2w09). UL 8802 takes its reading on a plane 1.9 m above the floor, ASHRAE 241 at
1.8 m or below, and the paper cites both but checks at 1.8 m only. This asks what the table becomes if a row must
conform on both planes.

py check19.py         CPU, guv-calcs' own skin and eye planes with every fixture on, no people, no reflection:
                      324 rooms x 7 aims at 1.8, 1.9 and 2.0 m -> results/check19.json (resumes)
py check19.py tell    the table by r12's rule (highest setting that conforms in EVERY room of the group; the aim with
                      the most whole-room fluence rate) at 1.8 m, which must equal r12's, then with 1.9 m added
py check19.py test    one room: 1.8 m against the stored check

Whole-room fluence rates and the occupants' doses are the stored ones (results/v2_up, results/v2_tilt): the fields do
not depend on where the check is made.
"""
import be_gentle; be_gentle.apply(quiet=__name__ != '__main__')
import os, sys, json, glob, time
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, 'results'); OUT = os.path.join(RES, 'check19.json')
TILTS = (60, 75, 90, 95, 100, 105, 110); HEIGHTS = (1.8, 1.9, 2.0); STEPS = (0.2, 0.4, 0.7, 1.0); LIM = 23.438433760337755
WORKERS = 3 if 'idle' in sys.argv else 6
NAME = {60: '60 (default)', 75: '75', 90: 'level', 95: '5 up', 100: '10 up', 105: '15 up', 110: '20 up'}
med = np.median


def one(a):
    import warnings
    warnings.filterwarnings('ignore')
    import tilt_people as tp
    key, tilt = a; s = tp.ROOMS[key]; lamps = tp.lamps_at(s, tilt)
    hs = tuple(h for h in HEIGHTS if h < s['fix_z'] - 0.02)                      # a plane at or above the fixture is not a place a head can be under it
    P, _ = tp.all_in_one(s, lamps, heights=hs)
    return f'{key}|{tilt}', {str(h): max(P[h][0], P[h][1]) / LIM for h in hs}    # 8 h dose at the brightest point at rated output, multiple of the ICNIRP limit


def stored():
    U = {}; T = {}
    for f in glob.glob(os.path.join(RES, 'v2_up', '*.json')): U.update(json.load(open(f)))
    for f in glob.glob(os.path.join(RES, 'v2_tilt', '*.json')): T.update(json.load(open(f)))
    return U, T


def rows():
    """one row per configuration, as r12_numbers.py builds them, with the checks at each height added"""
    U, T = stored(); C = json.load(open(OUT)); R = []
    for k in sorted(U):
        u = U[k]; r = u if 'meta' in u else T[k]; w = r['worst_by_day']; m = r['meta']; c = C[k]
        assert abs(c['1.8'] / r['check18'] - 1) < 1e-6, (k, c['1.8'], r['check18'])          # the 1.8 m plane computed here is the stored check
        R.append(dict(key=r['key'], plan=r['plan'], kind=r['kind'], LZ=r['LZ'], tilt=r['tilt'], nfix=r['n_fix'], c18=r['check18'], c19=c['1.9'], c20=c.get('2.0'),
                      room=m['room_mean'], top=max(w['share']), who=w['who'][int(np.argmax(w['share']))]))
    assert len(R) == 2268, len(R)
    return R


def step(c):
    ok = [s for s in STEPS if s * c <= 1 + 1e-9]; return max(ok) if ok else 0.0


def table(R, grp, z, use):
    out = []
    for t in TILTS:
        s = [r for r in R if r['tilt'] == t and abs(r['LZ'] - z) < 0.05 and grp(r['nfix'])]; a = min(step(use(r)) for r in s); d = dict(tilt=t, n=len(s), setting=a)
        if a:
            d.update(room=float(med([r['room'] for r in s]) * a), margin=float(1 / max(use(r) * a for r in s) - 1), top=float(max(r['top'] * r['c18'] * a for r in s)),
                     c18=float(max(r['c18'] * a for r in s)), c19=float(max(r['c19'] * a for r in s)), c20=float(max((r['c20'] or 0) * a for r in s)))
        out.append(d)
    return out, max(out, key=lambda d: d.get('room', 0))


def tell():
    R = rows(); RATED = 97.9362688821651; CEIL = sorted({r['LZ'] for r in R})
    both = lambda r: max(r['c18'], r['c19'])
    print("Dose at the brightest point, 8 h, every fixture on, no reflection: how much higher on the 1.9 m and 2.0 m planes than on the 1.8 m plane (median over the rooms; lowest to highest)")
    for z in CEIL:
        print(f"   ceiling {z} m: " + '; '.join(f"{NAME[t]} x{med([r['c19'] / r['c18'] for r in R if r['tilt'] == t and abs(r['LZ'] - z) < 0.05]):.2f}" + (f" / x{med([r['c20'] / r['c18'] for r in R if r['tilt'] == t and abs(r['LZ'] - z) < 0.05 and r['c20']]):.2f}" if any(r['c20'] for r in R if abs(r['LZ'] - z) < 0.05) else '') for t in TILTS))
    for lab, grp in (('UP TO FOUR FIXTURES', lambda n: n <= 4), ('FIVE OR MORE FIXTURES', lambda n: n >= 5)):
        print(f"\n{lab}. Best row = the aim with the most whole-room fluence rate at a setting that conforms in every room of the group.")
        print("   ceiling | checked at 1.8 m only (r12's table): aim, mW per fixture, whole-room uW/cm2, margin, most exposed person | that row on the 1.9 m and 2.0 m planes, multiple of the limit (highest room) || checked at 1.8 and 1.9 m: aim, mW, whole-room, margin, most exposed person, on the 2.0 m plane | whole-room kept")
        for z in CEIL:
            _, a = table(R, grp, z, lambda r: r['c18']); tb, b = table(R, grp, z, both)
            print(f"   {z} m | {NAME[a['tilt']]:6s} {a['setting'] * RATED:3.0f} mW  {a['room']:.2f}  {100 * a['margin']:3.0f}%  {100 * a['top']:3.0f}% | x{a['c19']:.2f}, x{a['c20']:.2f} || {NAME[b['tilt']]:6s} {b['setting'] * RATED:3.0f} mW  {b['room']:.2f}  {100 * b['margin']:3.0f}%  {100 * b['top']:3.0f}%  x{b['c20']:.2f} | {100 * b['room'] / a['room']:3.0f}%")
            print("          every aim with 1.9 m included: " + '; '.join(f"{NAME[d['tilt']]} " + (f"{d['setting'] * RATED:.0f} mW {d['room']:.2f}" if d['setting'] else 'none') for d in tb))


def main():
    import tilt_people as tp
    keys = tp.wall_keys(); todo = [(k, t) for k in keys for t in TILTS]; C = json.load(open(OUT)) if os.path.exists(OUT) else {}
    todo = [a for a in todo if f'{a[0]}|{a[1]}' not in C]; t0 = time.time(); print(f'{len(keys)} rooms x {len(TILTS)} aims; {len(C)} stored, {len(todo)} to do', flush=True)
    with Pool(WORKERS, initializer=be_gentle.apply, initargs=(14, True, 'idle' in sys.argv, 1)) as p:      # "idle": lowest priority, for when he is using the machine
        for i, (k, d) in enumerate(p.imap_unordered(one, sorted(todo, key=lambda a: -tp.ROOMS[a[0]]['n_fix']), chunksize=1)):
            C[k] = d
            if (i + 1) % 200 == 0 or i + 1 == len(todo):
                json.dump(C, open(OUT, 'w')); print(f'   {i + 1} of {len(todo)}, {time.time() - t0:.0f} s', flush=True)
    json.dump(C, open(OUT, 'w')); print('wrote', OUT, len(C))


if __name__ == '__main__':
    if 'tell' in sys.argv: tell()
    elif 'test' in sys.argv:
        U, T = stored(); k = 'v2o05_H27__wall__aerolamp'; t0 = time.time()
        for t in (60, 105):
            key, d = one((k, t)); print(key, d, 'stored check at 1.8 m', (U[key] if 'meta' in U[key] else T[key])['check18'], f'{time.time() - t0:.1f} s')
    else: main()
