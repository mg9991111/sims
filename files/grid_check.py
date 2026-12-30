"""Does the grid of the check planes change the mounting table of r12 / r13? 2026-12-23, for the handoff document.

Why: the stored check (tilt_people.all_in_one) uses guv-calcs' standard planes as add_standard_zones makes them, 50 x 50 points whatever the
room's size (0.3 m apart in the largest room). The audit of 12-19 (README, a3_audit item 7) said that grid can miss the peak at 1.8 m by up to
1.22 times for this lamp, and three rows of Table 1 conform with 3 to 9% to spare. Nobody had followed it up.

py grid_check.py        CPU, guv-calcs' own skin and eye planes at 1.8 m on a 0.05 m grid, every fixture on, no reflection:
                        324 rooms x 7 aims -> results/grid_check.json
py grid_check.py tell   fine grid over stored check by ceiling and aim, then the table by r12's rule with the fine-grid check
"""
import be_gentle; be_gentle.apply(quiet=__name__ != '__main__')
import os, sys, json, time
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'results', 'grid_check.json')
TILTS = (60, 75, 90, 95, 100, 105, 110); LIM = 23.438433760337755; DX = 0.05


def one(a):
    import warnings
    warnings.filterwarnings('ignore')
    import tilt_people as tp
    from guv_calcs import Room, Lamp
    key, tilt = a; s = tp.ROOMS[key]; lamps = tp.lamps_at(s, tilt)
    room = Room(x=s['LX'], y=s['LY'], z=s['LZ'], units='meters', enable_reflectance=False)
    for i, l in enumerate(lamps):
        room.add_lamp(Lamp.from_keyword(s['lamp_key'], lamp_id=f'L{i}', x=l['x'], y=l['y'], z=l['z'], aimx=l['aimx'], aimy=l['aimy'], aimz=l['aimz'], scaling_factor=s.get('lamp_scale', 1.0)))
    room.add_standard_zones(); room.remove_calc_zone('WholeRoomFluence')
    for nm in ('SkinLimits', 'EyeLimits'): room.calc_zones[nm].set_num_points(round(s['LX'] / DX), round(s['LY'] / DX))
    room.calculate(); sk, ey = (float(np.asarray(room.calc_zones[nm].get_values(), float).max()) for nm in ('SkinLimits', 'EyeLimits'))
    return f'{key}|{tilt}', dict(skin=sk / LIM, eye=ey / LIM, coarse=max(s['LX'], s['LY']) / 50)


def run():
    import tilt_people as tp
    todo = [(k, t) for k in tp.wall_keys() for t in TILTS]; t0 = time.time(); out = {}
    print(f'{len(todo)} to do on a {DX} m grid', flush=True)
    with Pool(6, initializer=be_gentle.apply, initargs=(14, True, False, 1)) as p:
        for i, (k, v) in enumerate(p.imap_unordered(one, todo, chunksize=4), 1):
            out[k] = v
            if i % 400 == 0: print(f'   {i} of {len(todo)}, {time.time() - t0:.0f} s', flush=True)
    json.dump(out, open(OUT, 'w'), indent=0); print('wrote', OUT, len(out), f'{time.time() - t0:.0f} s')


def tell():
    import check19 as c
    G = json.load(open(OUT)); R = c.rows()
    for r in R:
        g = G[f"{r['key']}|{r['tilt']}"]; r['cf'] = max(g['skin'], g['eye']); r['ratio'] = r['cf'] / r['c18']; r['coarse'] = g['coarse']
    CEIL = sorted({r['LZ'] for r in R}); med = np.median
    print(f'\nCheck at 1.8 m on a {DX} m grid over the stored check (50 x 50 points; {min(r["coarse"] for r in R):.2f} to {max(r["coarse"] for r in R):.2f} m apart on the longer side): median (lowest to highest room)')
    for z in CEIL:
        print(f'   ceiling {z:.1f} m: ' + '; '.join(f'{c.NAME[t]} x{med(q):.3f} ({min(q):.3f} to {max(q):.3f})' for t in TILTS for q in [[r['ratio'] for r in R if r['tilt'] == t and abs(r['LZ'] - z) < 0.05]]))
    allq = [r['ratio'] for r in R]; print(f'   all 2,268: median x{med(allq):.4f}, highest x{max(allq):.4f}, lowest x{min(allq):.4f}; above x1.02 in {sum(q > 1.02 for q in allq)}, above x1.05 in {sum(q > 1.05 for q in allq)}')
    print('\nOutput that conforms at the default aim, median over the rooms, mW per fixture: stored grid -> fine grid')
    print('   ' + '; '.join(f'{z:.1f} m {97.9362688821651 / med([r["c18"] for r in R if r["tilt"] == 60 and abs(r["LZ"] - z) < 0.05]):.1f} -> {97.9362688821651 / med([r["cf"] for r in R if r["tilt"] == 60 and abs(r["LZ"] - z) < 0.05]):.1f}' for z in CEIL))
    for title, grp in (('UP TO FOUR FIXTURES', lambda n: n <= 4), ('FIVE OR MORE FIXTURES', lambda n: n >= 5)):
        print(f'\n{title}. r12 rule (highest setting that conforms in every room; the aim with the most whole-room fluence rate). stored grid || fine grid: aim, mW, whole-room uW/cm2, margin, highest room x limit')
        for z in CEIL:
            a, ba = c.table(R, grp, z, lambda r: r['c18']); b, bb = c.table(R, grp, z, lambda r: r['cf'])
            row = next(d for d in b if d['tilt'] == ba['tilt'])                                    # the stored table's aim, judged on the fine grid
            worst = max(r['cf'] * ba['setting'] for r in R if r['tilt'] == ba['tilt'] and abs(r['LZ'] - z) < 0.05 and grp(r['nfix']))
            print(f"   {z:.1f} m | {c.NAME[ba['tilt']]:7s} {ba['setting'] * 97.9362688821651:3.0f} mW {ba['room']:.2f} margin {100 * ba['margin']:3.0f}% || same row on the fine grid: highest room x{worst:.3f}, setting that conforms {row['setting'] * 97.9362688821651:3.0f} mW"
                  f" || best row on the fine grid: {c.NAME[bb['tilt']]:7s} {bb['setting'] * 97.9362688821651:3.0f} mW {bb['room']:.2f} margin {100 * bb['margin']:3.0f}%")


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'tell': tell()
    else: run(); tell()
