"""Air disinfection at four aims in the same air, with the same people, days and particles (2026-12-19).

He asked what aiming the lamps 15 degrees above level does to airborne pathogens. The fluence figures say about four
times the whole-room light of the default aim under today's check, but most of it sits above head height, so the answer
depends on how the room's air mixes. This runs the particle model (as effect_batch.py --faces --batch) in the three
hand-built rooms' OpenFOAM diffuser air (cache/gpuflow_<room>_diff_of.npz, 2.7 m ceiling, Aerolamps in the corners 0.1 m
under the ceiling), with the lamps at tilt 60, 75, 90 and 105 degrees from straight down (90 = level, 105 = 15 degrees up).
Every aim is a condition of ONE run, so all aims see the same particles: the differences are the light's alone.

Conditions: lamps off; then for each tilt the output that just passes today's check (guv-calcs' own planes at 1.8 m with
every fixture in the one room, never above rated output) and full output. Survival depends on rate constant x output
only, so the twelve rate constants at two outputs trace each aim's whole curve.

py cfd/effect_tilt.py ROOM [--test SECONDS]   ROOM office | classroom | waiting
   -> results/effect_tilt_<room>.json, cache/fields_tilt_<room>.npz;  --test runs the first SECONDS of the day only and writes nothing
py cfd/effect_tilt.py tell                    tables from the result files
"""
import os, sys, json, time, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import be_gentle
be_gentle.apply()
import numpy as np
from scenarios import SCENARIOS, _office, _classroom, _waiting
from effect_batch import PATHOGENS, KS, DEP

TILTS = (60, 75, 90, 105); DX = 0.1
BASE = dict(office=lambda t: _office(4, t), classroom=_classroom, waiting=_waiting)
KEY60 = dict(office='office_4L_T60', classroom='classroom_4L_T60', waiting='waiting_2L_T60')
SEEDS = dict(office=list(range(1, 21)), classroom=list(range(1, 21)), waiting=list(range(1, 11)))      # the days of results/effect_<room>_diff_of_faces.json


def tilt_fields(room):
    """per tilt: all fixtures' fluence volume at rated output [nx, ny, nz] uW/cm2, guv-calcs' own check at 1.8 and 1.3 m, means"""
    path = os.path.join(ROOT, 'cache', f'fields_tilt_{room}.npz')
    if os.path.exists(path): return dict(np.load(path))
    import warnings
    warnings.filterwarnings('ignore')
    from fields import one_lamp_room
    from guv_calcs import Room, Lamp
    from guv_calcs.safety import PhotStandard
    s0 = BASE[room](60); nx, ny, nz = round(s0['LX'] / DX), round(s0['LY'] / DX), round(s0['LZ'] / DX); vols = []; c18 = []; c13 = []
    for tilt in TILTS:
        s = BASE[room](tilt); tot = np.zeros((nx, ny, nz))
        for lamp in s['lamps']:
            r, L = one_lamp_room(s, lamp); r.add_standard_zones(); Z = r.calc_zones['WholeRoomFluence']; Z.set_num_points(nx, ny, nz); r.calculate()
            v = np.asarray(Z.get_values(), float); assert v.shape == (nx, ny, nz), v.shape; tot += v
        lim = [float(x) for x in L.get_tlvs(PhotStandard.ICNIRP)]
        R = Room(x=s['LX'], y=s['LY'], z=s['LZ'], units='meters', enable_reflectance=False)                # every fixture in the one room: guv-calcs' own skin and eye planes
        for i, l in enumerate(s['lamps']): R.add_lamp(Lamp.from_keyword('aerolamp', lamp_id=f'L{i}', x=l['x'], y=l['y'], z=l['z'], aimx=l['aimx'], aimy=l['aimy'], aimz=l['aimz']))
        R.add_standard_zones(); R.remove_calc_zone('WholeRoomFluence'); chk = []
        for h in (1.8, 1.3):
            if h != 1.8:
                for nm in ('SkinLimits', 'EyeLimits'): R.calc_zones[nm].set_height(h)
            R.calculate(); chk.append(max(float(np.asarray(R.calc_zones['SkinLimits'].get_values(), float).max()) / lim[0], float(np.asarray(R.calc_zones['EyeLimits'].get_values(), float).max()) / lim[1]))
        vols.append(tot.astype(np.float32)); c18.append(chk[0]); c13.append(chk[1])
    vols = np.stack(vols); x = (np.arange(nx) + 0.5) * DX; y = (np.arange(ny) + 0.5) * DX; z = (np.arange(nz) + 0.5) * DX
    mx = (x > 0.6) & (x < s0['LX'] - 0.6); my = (y > 0.6) & (y < s0['LY'] - 0.6); mz = (z > 0.075 + DX / 2) & (z < 1.8)          # ASHRAE 62.1 breathing zone
    old = np.load(os.path.join(ROOT, 'cache', f'fields_{KEY60[room]}.npz'))['vols'].sum(0)
    assert np.abs(vols[0] - old).max() < 1e-3 * old.max(), ('tilt 60 differs from the cached field', float(np.abs(vols[0] - old).max()))
    out = dict(vols=vols, check18=np.array(c18), check13=np.array(c13), room_mean=vols.mean((1, 2, 3)), bz_mean=np.array([v[mx][:, my][:, :, mz].mean() for v in vols]),
               up_mean=np.array([v[:, :, z > 1.8].mean() for v in vols]), power_mw=float(L.get_total_power()), tilts=np.array(TILTS))
    np.savez_compressed(path, **out)
    return out


def main():
    room = sys.argv[1]; test = int(sys.argv[sys.argv.index('--test') + 1]) if '--test' in sys.argv else 0
    import torch
    from transport import transport_days
    from agents import make_day
    from flow_faces import faces_from_centred
    from gpu_room import build
    scn = SCENARIOS[KEY60[room]]; F = tilt_fields(room); vols = F['vols']
    conds = [dict(tilt=None, level=0.0)]
    for i, t in enumerate(TILTS): conds += [dict(tilt=t, level=float(min(1.0, 1 / F['check18'][i])), what='today'), dict(tilt=t, level=1.0, what='full')]
    for c in conds: c['mw'] = c['level'] * float(F['power_mw'])
    g = np.load(os.path.join(ROOT, 'cache', f'gpuflow_{room}_diff_of.npz')); sct = float(g['sct']) if 'sct' in g.files else 0.7
    flow = dict(U=g['U'], D=1.57e-5 + g['nut'] / sct, outlet=tuple(g['outlet']), dx=float(g['dx']) if 'dx' in g.files else 0.1)
    flow['faces'] = faces_from_centred(room, 'diff', g['U'], flow['dx'], build(room, 'diff', flow['dx'])[0])[0]
    seeds = SEEDS[room]; days = [make_day(scn, s) for s in seeds]; T = test or days[0]['present'].shape[0]
    S = np.zeros((len(conds), T, len(TILTS)), np.float32)
    for ci, c in enumerate(conds):
        if c['tilt'] is not None: S[ci, :, TILTS.index(c['tilt'])] = c['level']
    print(f"{room}: {len(seeds)} days, {len(conds)} conditions, {T} s of the day; check at 1.8 m by tilt {dict(zip(TILTS, np.round(F['check18'], 2).tolist()))}; "
          f"output that passes: {[round(c['mw'], 1) for c in conds if c.get('what') == 'today']} mW per fixture", flush=True)
    t0 = time.time(); inhs, airs = transport_days(scn, vols, S, days, KS, DEP, flow, seed=seeds[0]); dt = time.time() - t0
    print(f'{room}: {dt:.0f} s for {T} s of room time ({1000 * dt / T:.0f} ms a step; a whole day would take {dt / T * days[0]["present"].shape[0] / 60:.0f} min), GPU memory peak {torch.cuda.max_memory_allocated() / 2 ** 30:.1f} GB', flush=True)
    if test: return
    res = dict(room=room, tilts=list(TILTS), conds=conds, ks=KS, pathogens=PATHOGENS, power_mw=float(F['power_mw']), vent_ach=scn['vent_ach'], dep=DEP,
               volume_m3=scn['LX'] * scn['LY'] * scn['LZ'], **{k: F[k].tolist() for k in ('check18', 'check13', 'room_mean', 'bz_mean', 'up_mean')}, seeds={})
    for seed, day, inh, air in zip(seeds, days, inhs, airs):
        res['seeds'][str(seed)] = dict(inhaled=inh.sum(-1).tolist(), air=air.tolist(), worst_person=inh.max(-1).tolist(), infectors=int(day['infector'].sum()), people=int(len(day['label'])))
    json.dump(res, open(os.path.join(ROOT, 'results', f'effect_tilt_{room}.json'), 'w'))
    tell([room])


def tell(rooms=('office', 'classroom', 'waiting')):
    for room in rooms:
        p = os.path.join(ROOT, 'results', f'effect_tilt_{room}.json')
        if not os.path.exists(p): continue
        r = json.load(open(p)); M = np.array([d['inhaled'] for d in r['seeds'].values()]); A = np.array([d['air'] for d in r['seeds'].values()])       # [days, K, C]
        cut = 100 * (1 - M / M[:, :, :1]); cuta = 100 * (1 - A / A[:, :, :1]); lam = r['vent_ach'] + r['dep']
        print(f"\n{room}: {len(r['seeds'])} days, OpenFOAM diffuser air, {r['vent_ach']:g} air changes per hour, Aerolamp {r['power_mw']:.0f} mW in the corners, 2.7 m ceiling. No reflection.")
        old = os.path.join(ROOT, 'results', f'effect_{room}_diff_of_faces.json')
        if os.path.exists(old):
            o = json.load(open(old)); Mo = np.array([o['seeds'][s]['inhaled'] for s in r['seeds'] if s in o['seeds']]); co = 100 * (1 - Mo / Mo[:, :, :1]); ci = [i for i, c in enumerate(r['conds']) if c['tilt'] == 60 and c['level'] == 1.0][0]
            print(f"   check against the stored run (tilt 60, full output, same days): inhaled cut for SARS-CoV-2 {cut[:, r['ks'].index(2.62), ci].mean():.1f}% here, {co[:, o['ks'].index(2.62), -1].mean():.1f}% stored")
        print('   tilt | output      | mW per fixture | fluence rate uW/cm2: whole room, breathing zone, above 1.8 m | inhaled dose cut, mean of days (lowest to highest day): ' + ', '.join(f'k {k:g}' for k in (0.41, 2.62, 8.4, 20.8)) + ' | room-air virus cut, k 2.62 | well-mixed formula, k 2.62 | equivalent air changes per hour, k 2.62: from the run, from the formula')
        for ci, c in enumerate(r['conds']):
            if c['tilt'] is None: continue
            ti = r['tilts'].index(c['tilt']); lv = c['level']; ks = r['ks']; i262 = ks.index(2.62)
            e_f = 3.6 * 2.62 * r['room_mean'][ti] * lv; wm = 100 * e_f / (e_f + lam); x = cut[:, i262, ci].mean() / 100; e_run = lam * x / (1 - x)
            cells = ', '.join(f"{cut[:, ks.index(k), ci].mean():3.0f}% ({cut[:, ks.index(k), ci].min():.0f}-{cut[:, ks.index(k), ci].max():.0f})" for k in (0.41, 2.62, 8.4, 20.8))
            print(f"   {c['tilt']:4d} | {'passes today' if c['what'] == 'today' else 'full output '} | {c['mw']:5.1f} | {r['room_mean'][ti] * lv:.3f}, {r['bz_mean'][ti] * lv:.3f}, {r['up_mean'][ti] * lv:.3f} | {cells} | {cuta[:, i262, ci].mean():3.0f}% | {wm:3.0f}% | {e_run:4.1f}, {e_f:4.1f}")


if __name__ == '__main__':
    tell() if sys.argv[1:] == ['tell'] else main()
