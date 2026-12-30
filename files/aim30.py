"""The wall mount turned upside down: the Aerolamp aimed 30 degrees above level (tilt 120). 2026-12-21.

Why (his question, 12-21 10:46): the end-swivel wall mount holds the lamp at tilt 60 (30 degrees below level). Turned
upside down it holds it 30 degrees ABOVE level. The stored sweep (results/v2_up, v2_tilt) stops at 20 degrees up.
This adds tilt 115 and 120 in the same 324 rooms, light fields only: guv-calcs' own skin and eye planes at 1.8 m (the
check of record) and 1.9 m with every fixture on, no reflection, and the fluence rate over the whole room, the
breathing zone and above 1.8 m.

py aim30.py          CPU -> results/aim30.json (resumes)
py aim30.py tell     by ceiling and fixture count: the highest setting that conforms in every room, beside r13's Table 1 row
py aim30.py test     tilt 110 in three rooms against the stored run
"""
import be_gentle; be_gentle.apply(quiet=__name__ != '__main__')
import os, sys, json, glob, time
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, 'results'); OUT = os.path.join(RES, 'aim30.json')
NEW = (115, 120); STEPS = (0.2, 0.4, 0.7, 1.0); RATED = 97.9362688821651
NAME = {60: 'default (60)', 75: '75', 90: 'level', 95: '5 up', 100: '10 up', 105: '15 up', 110: '20 up', 115: '25 up', 120: '30 up'}
med = np.median


def one(a):
    import warnings
    warnings.filterwarnings('ignore')
    import tilt_people as tp
    key, tilt = a; s = tp.ROOMS[key]
    _, _, _, m = tp.field_worker((key, tilt))                                    # the stored runs' own field code; the volumes are dropped
    d = dict(key=key, tilt=tilt, LZ=s['LZ'], n_fix=s['n_fix'], check18=m['check18'], room_mean=m['room_mean'], bz_mean=m['bz_mean'], up_mean=m['up_mean'])
    if 1.9 < s['fix_z'] - 0.02:
        P, _ = tp.all_in_one(s, tp.lamps_at(s, tilt), heights=(1.9,)); d['check19'] = max(P[1.9][0] / m['icnirp'][0], P[1.9][1] / m['icnirp'][1])
    return f'{key}|{tilt}', d


def stored():
    U = {}; T = {}
    for f in glob.glob(os.path.join(RES, 'v2_up', '*.json')): U.update(json.load(open(f)))
    for f in glob.glob(os.path.join(RES, 'v2_tilt', '*.json')): T.update(json.load(open(f)))
    R = []
    for k in sorted(U):
        u = U[k]; r = u if 'meta' in u else T[k]; m = r['meta']
        R.append(dict(key=r['key'], tilt=r['tilt'], LZ=r['LZ'], n_fix=r['n_fix'], check18=r['check18'], room_mean=m['room_mean'], bz_mean=m['bz_mean'], up_mean=m['up_mean']))
    return R


def step(c):
    ok = [s for s in STEPS if s * c <= 1 + 1e-9]; return max(ok) if ok else 0.0


def tell():
    R = stored() + list(json.load(open(OUT)).values()); CEIL = sorted({r['LZ'] for r in R}); tilts = sorted({r['tilt'] for r in R})
    print(f"{len(R)} configurations ({len(R) // len(tilts)} rooms x {len(tilts)} aims). Setting = the highest of 20/39/69/98 mW at which the 1.8 m check conforms in EVERY room of the group.")
    for lab, grp in (('UP TO FOUR FIXTURES', lambda n: n <= 4), ('FIVE OR MORE FIXTURES', lambda n: n >= 5)):
        print(f"\n{lab}\n   ceiling | aim: mW per fixture, whole-room fluence rate uW/cm2 (median room), breathing zone, check at that setting in the highest room")
        for z in CEIL:
            rows = []
            for t in tilts:
                s = [r for r in R if r['tilt'] == t and abs(r['LZ'] - z) < 0.05 and grp(r['n_fix'])]
                if not s: continue
                a = min(step(r['check18']) for r in s)
                rows.append(dict(t=t, n=len(s), a=a, room=float(med([r['room_mean'] for r in s]) * a), bz=float(med([r['bz_mean'] for r in s]) * a), c=float(max(r['check18'] for r in s) * a),
                                 c_rated=(float(min(r['check18'] for r in s)), float(max(r['check18'] for r in s))), room_rated=float(med([r['room_mean'] for r in s])),
                                 c19=float(max(r.get('check19', 0) for r in s) * a)))
            best = max(rows, key=lambda d: d['room']); b30 = [d for d in rows if d['t'] == 120][0]
            print(f"   {z} m ({rows[0]['n']} rooms) | best: {NAME[best['t']]} {best['a'] * RATED:.0f} mW {best['room']:.2f} | 30 up: {b30['a'] * RATED:.0f} mW, whole room {b30['room']:.2f} ({100 * b30['room'] / best['room']:.0f}% of the best row), "
                  f"breathing zone {b30['bz']:.3f}, check x{b30['c']:.2f} at 1.8 m and x{b30['c19']:.2f} at 1.9 m; at rated output the check is x{b30['c_rated'][0]:.2f} to x{b30['c_rated'][1]:.2f}")
            print('          every aim: ' + '; '.join(f"{NAME[d['t']]} " + (f"{d['a'] * RATED:.0f} mW {d['room']:.2f}" if d['a'] else 'none') for d in rows))
    d60 = {(r['key']): r for r in R if r['tilt'] == 60}
    for t in (105, 115, 120):
        s = [r for r in R if r['tilt'] == t]
        print(f"\n{NAME[t]} against the default aim, same room, both at rated output: whole-room fluence rate x{med([r['room_mean'] / d60[r['key']]['room_mean'] for r in s]):.2f}, "
              f"breathing zone x{med([r['bz_mean'] / d60[r['key']]['bz_mean'] for r in s]):.2f}, above 1.8 m x{med([r['up_mean'] / d60[r['key']]['up_mean'] for r in s]):.2f} (median room)")


def main():
    import tilt_people as tp
    keys = tp.wall_keys(); C = json.load(open(OUT)) if os.path.exists(OUT) else {}
    todo = [(k, t) for k in keys for t in NEW if f'{k}|{t}' not in C]; t0 = time.time(); print(f'{len(keys)} rooms x {len(NEW)} aims; {len(C)} stored, {len(todo)} to do', flush=True)
    with Pool(6, initializer=be_gentle.apply, initargs=(14, True, False, 1)) as p:
        for i, (k, d) in enumerate(p.imap_unordered(one, sorted(todo, key=lambda a: -tp.ROOMS[a[0]]['n_fix']), chunksize=1)):
            C[k] = d
            if (i + 1) % 100 == 0 or i + 1 == len(todo):
                json.dump(C, open(OUT, 'w')); print(f'   {i + 1} of {len(todo)}, {time.time() - t0:.0f} s', flush=True)
    json.dump(C, open(OUT, 'w')); print('wrote', OUT, len(C))


if __name__ == '__main__':
    if 'tell' in sys.argv: tell()
    elif 'test' in sys.argv:
        S = {(r['key'], r['tilt']): r for r in stored()}; t0 = time.time()
        for k in ('v2o05_H27__wall__aerolamp', 'v2w09_H27__wall__aerolamp', 'v2o05_H33__wall__aerolamp'):
            if (k, 110) not in S: print(k, 'not in the stored run'); continue
            _, d = one((k, 110)); r = S[(k, 110)]
            print(k, 'tilt 110: check', f"{d['check18']:.5f} here, {r['check18']:.5f} stored; whole room {d['room_mean']:.5f} here, {r['room_mean']:.5f} stored; {time.time() - t0:.1f} s")
    else: main()
