"""His question 2026-12-20 10:53: "could we add lamps to approach the fluence of upper-room systems in 254 without
compromising icnirp safety?"

Fields only, no people, no reflection, CPU. Plain rectangular rooms with Aerolamps (98 mW, the guv-calcs file) evenly
spaced round the walls, 0.15 m below the ceiling, each aimed square off its wall at one tilt from straight down
(90 = level). For every room, ceiling, number of lamps and aim: today's check (guv-calcs' own skin and eye planes at
1.8 m with every lamp on, eight hours, ICNIRP) and the whole-room fluence rate. Then, per room, ceiling and number of
lamps, the aim that gives the most whole-room fluence at an output that conforms.

The 254 nm figures it is compared with: 15 to 20 mW of fixture output per m3 of room, or a whole-room fluence rate of
5 to 7 uW/cm2 (Mphaphlele et al. 2015, abstract).

py dense_lamps.py          -> results/dense_lamps.json (a configuration already there is kept), then the tables
py dense_lamps.py tell     -> the tables only
py dense_lamps.py test     -> one room, to time it and to compare with the stored rooms (2.7 m, 15 up, sparse: about 0.76 times the limit)
"""
import be_gentle; be_gentle.apply()
import os, sys, json, math, time, warnings
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'results', 'dense_lamps.json')
ROOMS = ((5.0, 6.0), (7.0, 9.0), (10.0, 12.0)); CEILINGS = (2.4, 2.7, 3.0, 3.3); M2_PER_LAMP = (21, 10, 6, 4, 3, 2); TILTS = (90, 95, 100, 105, 110, 115, 120, 130, 140)
STEPS = (0.2, 0.4, 0.7, 1.0); WORKERS = 6; OZ_C, OZ_LOSS = 7.115575815172183, 2.7          # ozone constant for this lamp's spectrum and surface loss, as results/ozone_check.json


def perimeter_lamps(LX, LY, n, z, tilt, inset=0.1):
    """n lamps evenly spaced along the walls (the first half a spacing from a corner), each aimed square off its wall."""
    per = 2 * (LX + LY); t = math.radians(tilt); out = []
    for i in range(n):
        s = (i + 0.5) * per / n
        if s < LX: x, y, ux, uy = s, inset, 0, 1
        elif s < LX + LY: x, y, ux, uy = LX - inset, s - LX, -1, 0
        elif s < 2 * LX + LY: x, y, ux, uy = LX - (s - LX - LY), LY - inset, 0, -1
        else: x, y, ux, uy = inset, LY - (s - 2 * LX - LY), 1, 0
        x = min(max(x, inset), LX - inset); y = min(max(y, inset), LY - inset)
        out.append(dict(x=x, y=y, z=z, aimx=x + ux * math.sin(t), aimy=y + uy * math.sin(t), aimz=z - math.cos(t)))
    return out


def one(a):
    warnings.filterwarnings('ignore')
    from guv_calcs import Room, Lamp
    from guv_calcs.safety import PhotStandard
    LX, LY, LZ, n, tilt = a[:5]; refl = a[5] if len(a) > 5 else 0.0; room = Room(x=LX, y=LY, z=LZ, units='meters', enable_reflectance=bool(refl))
    if refl:
        room.set_reflectance(refl); assert all(abs(v.R - refl) < 1e-9 for v in room.surfaces.values())
    for i, l in enumerate(perimeter_lamps(LX, LY, n, LZ - 0.15, tilt)):
        L = Lamp.from_keyword('aerolamp', lamp_id=f'L{i}', **l); room.add_lamp(L)
    room.add_standard_zones(); room.calculate(); lim = [float(x) for x in L.get_tlvs(PhotStandard.ICNIRP)]
    skin = float(np.asarray(room.calc_zones['SkinLimits'].get_values(), float).max()); eye = float(np.asarray(room.calc_zones['EyeLimits'].get_values(), float).max())
    Z = room.calc_zones['WholeRoomFluence']; v = np.asarray(Z.get_values(), float); zc = np.unique(np.round(np.asarray(Z.geometry.coords, float).reshape(-1, 3)[:, 2], 6)); assert v.shape[2] == len(zc)
    return dict(LX=LX, LY=LY, LZ=LZ, n=n, tilt=tilt, mw=float(L.get_total_power()), skin=skin / lim[0], eye=eye / lim[1], check=max(skin / lim[0], eye / lim[1]),
                room=float(v.mean()), up=float(v[:, :, zc > 1.8].mean()), low=float(v[:, :, zc <= 1.8].mean()))


def key(a): return f'{a[0]:g}x{a[1]:g}_H{a[2]:g}_n{a[3]}_t{a[4]}'


def jobs():
    out = []
    for LX, LY in ROOMS:
        for LZ in CEILINGS:
            for n in sorted({max(1, round(LX * LY / d)) for d in M2_PER_LAMP}):
                out += [(LX, LY, LZ, n, t) for t in TILTS]
    return out


def run():
    from multiprocessing import Pool
    D = json.load(open(OUT)) if os.path.exists(OUT) else {}; todo = [a for a in jobs() if key(a) not in D]; t0 = time.time()
    print(f'{len(todo)} configurations to compute, {len(D)} stored', flush=True)
    if todo:
        with Pool(WORKERS, initializer=be_gentle.apply, initargs=(14, True, False, 1)) as p:
            for i, r in enumerate(p.imap_unordered(one, sorted(todo, key=lambda a: -a[3]), chunksize=1)):
                D[key((r['LX'], r['LY'], r['LZ'], r['n'], r['tilt']))] = r
                if i % 40 == 39: json.dump(D, open(OUT, 'w')); print(f'   {i + 1} of {len(todo)}, {time.time() - t0:.0f} s', flush=True)
        json.dump(D, open(OUT, 'w')); print(f'done in {time.time() - t0:.0f} s')


def best(rows, steps=True):
    """the aim with the most whole-room fluence at an output that conforms: one of the four settings (steps) or any output up to rated"""
    out = None
    for r in rows:
        f = (max([s for s in STEPS if s * r['check'] <= 1 + 1e-9], default=0.0) if steps else min(1.0, 1 / r['check']))
        if out is None or f * r['room'] > out[1] * out[0]['room']: out = (r, f)
    return out


def tell():
    D = list(json.load(open(OUT)).values()); NAME = {90: 'level'}
    aim = lambda t: NAME.get(t, f'{t - 90} up')
    print("Aerolamps evenly round the walls, 0.15 m below the ceiling, no reflection. Best aim = most whole-room fluence at a setting that conforms (20, 39, 69 or 98 mW).")
    print("254 nm upper-room guideline for comparison: 15 to 20 mW/m3, or 5 to 7 uW/cm2 whole-room (Mphaphlele 2015).")
    for LX, LY in ROOMS:
        for LZ in CEILINGS:
            print(f"\n{LX:g} x {LY:g} m ({LX * LY:.0f} m2), {LZ} m ceiling")
            print("   lamps | floor per lamp | spacing along the walls | best aim | output per lamp | check there | whole-room fluence uW/cm2 | above 1.8 m | below | mW/m3 | ozone at 2 air changes, ppb | at any output: aim, mW, whole-room | level-to-20-up only: aim, mW, whole-room")
            for n in sorted({r['n'] for r in D if r['LX'] == LX and r['LY'] == LY and r['LZ'] == LZ}):
                rows = [r for r in D if r['LX'] == LX and r['LY'] == LY and r['LZ'] == LZ and r['n'] == n]; r, f = best(rows); rc, fc = best(rows, steps=False); r2, f2 = best([q for q in rows if q['tilt'] <= 110])
                if not f: print(f"   {n:3d} | {LX * LY / n:4.1f} m2 | {2 * (LX + LY) / n:4.1f} m | no setting conforms at any aim up to 50 up (lowest check x{min(q['check'] for q in rows):.2f})"); continue
                print(f"   {n:3d} | {LX * LY / n:4.1f} m2 | {2 * (LX + LY) / n:4.1f} m | {aim(r['tilt']):6s} | {f * r['mw']:4.0f} mW | x{r['check'] * f:.2f} | {r['room'] * f:5.2f} | {r['up'] * f:5.2f} | {r['low'] * f:5.2f} | "
                      f"{n * r['mw'] * f / (LX * LY * LZ):5.1f} | {OZ_C * r['room'] * f / (2 + OZ_LOSS):4.1f} | {aim(rc['tilt'])}, {fc * rc['mw']:.0f} mW, {rc['room'] * fc:.2f} | "
                      + (f"{aim(r2['tilt'])}, {f2 * r2['mw']:.0f} mW, {r2['room'] * f2:.2f}" if f2 else 'none conforms'))
    print("\nWhole-room fluence at the best aim and setting, by floor per lamp (median of the three rooms):")
    for LZ in CEILINGS:
        cells = []
        for d in M2_PER_LAMP:
            v = []
            for LX, LY in ROOMS:
                n = max(1, round(LX * LY / d)); rows = [r for r in D if r['LX'] == LX and r['LY'] == LY and r['LZ'] == LZ and r['n'] == n]; r, f = best(rows); v.append(r['room'] * f)
            cells.append(f"{d} m2: {np.median(v):.2f}")
        print(f"   {LZ} m ceiling | " + ' | '.join(cells))


def refl(R=0.078):
    """Side check: the best row of every room, ceiling and number of lamps again with reflectance R on every surface (guv-calcs' reflection model).
    -> results/dense_lamps_refl.json and how far the check and the whole-room fluence rise."""
    from multiprocessing import Pool
    D = list(json.load(open(OUT)).values()); todo = []; base = {}
    for LX, LY in ROOMS:
        for LZ in CEILINGS:
            for n in sorted({r['n'] for r in D if r['LX'] == LX and r['LY'] == LY and r['LZ'] == LZ}):
                r, f = best([r for r in D if r['LX'] == LX and r['LY'] == LY and r['LZ'] == LZ and r['n'] == n])
                if f: todo.append((LX, LY, LZ, n, r['tilt'], R)); base[key(todo[-1])] = (r, f)
    with Pool(WORKERS, initializer=be_gentle.apply, initargs=(14, True, False, 1)) as p: res = p.map(one, todo, chunksize=1)
    out = []; print(f"\nSIDE CHECK: the best rows again with {100 * R:.1f}% reflectance on every surface")
    print("   room, ceiling | lamps | aim | output | check without -> with reflection | whole-room fluence without -> with")
    for a, q in zip(todo, res):
        r, f = base[key(a)]; out.append(dict(q, setting=f, check0=r['check'], room0=r['room'], refl=R))
        print(f"   {a[0]:g} x {a[1]:g} m, {a[2]} m | {a[3]:3d} | {a[4] - 90:2d} up | {f * r['mw']:3.0f} mW | x{r['check'] * f:.2f} -> x{q['check'] * f:.2f} (+{100 * (q['check'] / r['check'] - 1):.0f}%)"
              f"{'  OVER' if q['check'] * f > 1 + 1e-9 else ''} | {r['room'] * f:.2f} -> {q['room'] * f:.2f}")
    json.dump(out, open(os.path.join(HERE, 'results', 'dense_lamps_refl.json'), 'w'))
    for d in M2_PER_LAMP:
        v = [o for o in out if max(1, round(o['LX'] * o['LY'] / d)) == o['n']]
        print(f"   one lamp per {d} m2: check rises by a median of {100 * np.median([o['check'] / o['check0'] - 1 for o in v]):.0f}% (highest {100 * max(o['check'] / o['check0'] - 1 for o in v):.0f}%); "
              f"{sum(o['check'] * o['setting'] > 1 + 1e-9 for o in v)} of {len(v)} rows then over the limit")


if __name__ == '__main__':
    if sys.argv[1:] == ['refl']: refl()
    elif sys.argv[1:] == ['test']:
        for a in ((7.0, 9.0, 2.7, 3, 105), (7.0, 9.0, 2.7, 32, 120)):
            t0 = time.time(); r = one(a); print(a, {k: round(v, 3) if isinstance(v, float) else v for k, v in r.items()}, f'{time.time() - t0:.1f} s')
    elif sys.argv[1:] == ['tell']: tell()
    else: run(); tell()
