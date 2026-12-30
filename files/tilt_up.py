"""His question 2026-12-19 12:34: "What if we tilt Aerolamps at 90 degrees or even aimed upward?"
Fields only, no people: the second set's 84 floor plans with Aerolamps on the walls (same positions and heights as
rooms2.py), re-aimed to 60, 75, 90, 105 and 120 degrees from straight down (90 = level, 120 = 30 degrees above level),
under 2.4, 2.7 and 3.0 m ceilings. No reflectance, as everywhere here: light sent at the ceiling is counted as lost.

Per configuration (all fixtures in one room, guv-calcs, Illuminate's Aerolamp file at rated output):
  check18, check13   guv-calcs' skin and eye planes at 1.8 m and at 1.3 m, the larger reading against its ICNIRP limit
  room_mean          mean fluence rate of the whole room, uW/cm2 (0.1 m grid)
  bz_mean            mean fluence rate in the breathing zone (ASHRAE 62.1: 0.075 to 1.8 m up, more than 0.6 m from walls)
  up_mean            mean fluence rate above 1.8 m

py tilt_up.py run    -> results/tilt_up.json (resumes), progress in logs/tilt_up.log
py tilt_up.py        -> tables (logs/tilt_up.txt when redirected)
"""
import be_gentle
be_gentle.apply(quiet=__name__ != '__main__', threads=None if __name__ == '__main__' else 1)
import os, sys, json, time, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'results', 'tilt_up.json')
TILTS = (60, 75, 90, 105, 120); CEILINGS = (2.4, 2.7, 3.0); DX = 0.1; WORKERS = 8
_R = None


def rooms():
    global _R
    if _R is None:
        import rooms2
        _R = rooms2.register()
    return _R


def worker(a):
    import warnings
    warnings.filterwarnings('ignore')
    from guv_calcs import Room, Lamp
    from guv_calcs.safety import PhotStandard
    key, tilt = a; s = rooms()[key]; t = math.radians(tilt)
    room = Room(x=s['LX'], y=s['LY'], z=s['LZ'], units='meters', enable_reflectance=False)
    for i, l in enumerate(s['lamps']):
        ux, uy = l['aimx'] - l['x'], l['aimy'] - l['y']; n = math.hypot(ux, uy); ux, uy = ux / n, uy / n          # the way it faces, seen from above
        L = Lamp.from_keyword('aerolamp', lamp_id=f'L{i}', x=l['x'], y=l['y'], z=l['z'], aimx=l['x'] + ux * math.sin(t), aimy=l['y'] + uy * math.sin(t), aimz=l['z'] - math.cos(t)); room.add_lamp(L)
    lim = [float(v) for v in L.get_tlvs(PhotStandard.ICNIRP)]; nx, ny, nz = round(s['LX'] / DX), round(s['LY'] / DX), round(s['LZ'] / DX)
    room.add_standard_zones(); Z = room.calc_zones['WholeRoomFluence']; Z.set_num_points(nx, ny, nz); room.calculate()
    v = np.asarray(Z.get_values(), float); assert v.shape == (nx, ny, nz), (key, v.shape)
    x = (np.arange(nx) + 0.5) * DX; y = (np.arange(ny) + 0.5) * DX; z = (np.arange(nz) + 0.5) * DX
    mx = (x > 0.6) & (x < s['LX'] - 0.6); my = (y > 0.6) & (y < s['LY'] - 0.6); mz = (z > 0.075 + DX / 2) & (z < 1.8)
    out = dict(key=key, tilt=tilt, plan=s['plan'], kind=s['kind'], LZ=s['LZ'], fix_z=s['fix_z'], n_fix=len(s['lamps']), m2=s['LX'] * s['LY'], mw=float(L.get_total_power()), base_tilt=s['tilt'],
               room_mean=float(v.mean()), bz_mean=float(v[mx][:, my][:, :, mz].mean()), up_mean=float(v[:, :, z > 1.8].mean()))
    def planes(): return [float(np.asarray(room.calc_zones[nm].get_values(), float).max()) for nm in ('SkinLimits', 'EyeLimits')]
    p18 = planes(); room.remove_calc_zone('WholeRoomFluence')
    for nm in ('SkinLimits', 'EyeLimits'): room.calc_zones[nm].set_height(1.3)
    room.calculate(); p13 = planes()
    out.update(skin18=p18[0], eye18=p18[1], skin13=p13[0], eye13=p13[1], check18=max(p18[0] / lim[0], p18[1] / lim[1]), check13=max(p13[0] / lim[0], p13[1] / lim[1]))
    return out


def run():
    from multiprocessing import Pool
    log = open(os.path.join(HERE, 'logs', 'tilt_up.log'), 'a')
    def say(t):
        print(t, flush=True); log.write(t + '\n'); log.flush()
    done = json.load(open(OUT)) if os.path.exists(OUT) else {}
    keys = [k for k, s in rooms().items() if s['layout'] == 'wall' and s['lamp_key'] == 'aerolamp' and s['LZ'] in CEILINGS]
    todo = [(k, t) for k in keys for t in TILTS if f'{k}|{t}' not in done]
    say(f"\n=== {time.strftime('%Y-%m-%d %H:%M')} tilt_up.py: {len(keys)} rooms x {len(TILTS)} tilts, {len(todo)} to do"); t0 = time.time()
    with Pool(WORKERS) as pool:
        for i, r in enumerate(pool.imap_unordered(worker, todo, chunksize=2)):
            done[f"{r['key']}|{r['tilt']}"] = r
            if (i + 1) % 100 == 0 or i + 1 == len(todo): json.dump(done, open(OUT, 'w')); say(f"{time.strftime('%H:%M')} {i + 1} of {len(todo)}, {time.time() - t0:.0f} s")
    say(f"=== {time.strftime('%Y-%m-%d %H:%M')} TILT_UP_DONE {len(done)}")


def tell():
    D = list(json.load(open(OUT)).values()); med = np.median
    stored = {x['key']: x for x in json.load(open(os.path.join(HERE, 'results', 'score2.json')))}
    same = [d['check18'] / stored[d['key']]['top'] * 0 + d['check18'] for d in D if d['tilt'] == d['base_tilt']]
    print(f"{len(D)} configurations ({len({d['plan'] for d in D})} floor plans). Aerolamp, rated {D[0]['mw']:.0f} mW, on the walls 0.15 m under the ceiling; {len(same)} of them are at the tilt the second set already ran.")
    print('\nMEDIANS over the floor plans. conforms = mW per fixture at which the check passes (capped at the rated output); fluence rates in uW/cm2 at that output.')
    print(' ceiling tilt | check at rated: today x, seated x | conforms today, seated mW | breathing zone at rated | breathing zone at the output that conforms today, seated | whole room today, seated | above 1.8 m / breathing zone')
    for z in CEILINGS:
        for t in TILTS:
            s = [d for d in D if d['LZ'] == z and d['tilt'] == t]; mw = s[0]['mw']
            c18 = np.array([d['check18'] for d in s]); c13 = np.array([d['check13'] for d in s]); bz = np.array([d['bz_mean'] for d in s]); rm = np.array([d['room_mean'] for d in s]); up = np.array([d['up_mean'] for d in s])
            f18 = np.minimum(1, 1 / c18); f13 = np.minimum(1, 1 / c13)
            print(f"   {z} m  {t:3d} | x{med(c18):5.2f}, x{med(c13):5.2f} | {med(mw * f18):5.1f}, {med(mw * f13):5.1f} | {med(bz):.3f} | {med(bz * f18):.3f}, {med(bz * f13):.3f} | {med(rm * f18):.3f}, {med(rm * f13):.3f} | {med(up / bz):.1f}"
                  f" | passes at rated output: today {100 * (c18 <= 1).mean():3.0f}%, seated {100 * (c13 <= 1).mean():3.0f}% | eye plane sets the check in {100 * np.mean([d['eye18'] > d['skin18'] for d in s]):3.0f}%")
        print()
    print('SAME ROOM, tilt against tilt 60 (median of the per-room ratios): breathing-zone fluence rate at the output that conforms today / seated')
    by = {(d['key'], d['tilt']): d for d in D}
    for z in CEILINGS:
        for t in TILTS[1:]:
            a = []; b = []
            for (k, tt), d in by.items():
                if tt != t or d['LZ'] != z: continue
                d0 = by[(k, 60)]; a.append(d['bz_mean'] * min(1, 1 / d['check18']) / (d0['bz_mean'] * min(1, 1 / d0['check18']))); b.append(d['bz_mean'] * min(1, 1 / d['check13']) / (d0['bz_mean'] * min(1, 1 / d0['check13'])))
            print(f"   {z} m, tilt {t:3d}: today x{med(a):.2f} ({min(a):.2f} to {max(a):.2f}), seated x{med(b):.2f} ({min(b):.2f} to {max(b):.2f})")


if __name__ == '__main__':
    run() if sys.argv[1:] == ['run'] else tell()
