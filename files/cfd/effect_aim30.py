"""Air disinfection with the lamps aimed 15, 20, 25 and 30 degrees above level (2026-12-21).

His question 12-21 10:46: the end-swivel wall mount turned upside down holds the lamp 30 degrees above level; how
effective would that be? The particle model of effect_tilt.py (same OpenFOAM diffuser air, people, days and
particles) in the three hand-built rooms with 2.7 m ceilings, Aerolamps in the corners 0.1 m under the ceiling, the
earlier runs' own layout (office and classroom four lamps, waiting room two).

Conditions of ONE run, so every aim sees the same particles:
  lamps off
  tilt 105, 110, 115 and 120 (15, 20, 25 and 30 degrees above level), each at the highest of the lamp's four
  settings (20, 39, 69, 98 mW) that passes today's check (guv-calcs' own planes at 1.8 m, every lamp in the one room)
Tilt 105 must give effect_tilt.py's stored result again.

py cfd/effect_aim30.py fields ROOM              the fields and checks only (CPU)
py cfd/effect_aim30.py ROOM [--test SECONDS]    ROOM office | classroom | waiting  (GPU)
   -> results/effect_aim30_<room>.json, cache/fields_aim30_<room>.npz;  --test runs the first SECONDS only and writes nothing
py cfd/effect_aim30.py tell                     tables from the result files
"""
import os, sys, json, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import be_gentle
be_gentle.apply()
import numpy as np
from scenarios import SCENARIOS
from effect_batch import PATHOGENS, KS, DEP
from effect_tilt import BASE, KEY60, SEEDS, DX

TILTS = (105, 110, 115, 120); STEPS = (0.2, 0.4, 0.7, 1.0)
UP = {105: '15 up', 110: '20 up', 115: '25 up', 120: '30 up'}


def fields(room):
    """per tilt: all fixtures' fluence volume at rated output [nx, ny, nz] uW/cm2, guv-calcs' own check at 1.8 and 1.9 m, means"""
    path = os.path.join(ROOT, 'cache', f'fields_aim30_{room}.npz')
    if os.path.exists(path): return dict(np.load(path))
    import warnings
    warnings.filterwarnings('ignore')
    from fields import one_lamp_room
    from guv_calcs import Room, Lamp
    from guv_calcs.safety import PhotStandard
    s0 = BASE[room](60); nx, ny, nz = round(s0['LX'] / DX), round(s0['LY'] / DX), round(s0['LZ'] / DX); vols = []; c18 = []; c19 = []
    for tilt in TILTS:
        s = BASE[room](tilt); tot = np.zeros((nx, ny, nz))
        for lamp in s['lamps']:
            r, L = one_lamp_room(s, lamp); r.add_standard_zones(); Z = r.calc_zones['WholeRoomFluence']; Z.set_num_points(nx, ny, nz); r.calculate()
            v = np.asarray(Z.get_values(), float); assert v.shape == (nx, ny, nz), v.shape; tot += v
        lim = [float(x) for x in L.get_tlvs(PhotStandard.ICNIRP)]
        R = Room(x=s['LX'], y=s['LY'], z=s['LZ'], units='meters', enable_reflectance=False)                # every fixture in the one room: guv-calcs' own skin and eye planes
        for i, l in enumerate(s['lamps']): R.add_lamp(Lamp.from_keyword('aerolamp', lamp_id=f'L{i}', x=l['x'], y=l['y'], z=l['z'], aimx=l['aimx'], aimy=l['aimy'], aimz=l['aimz']))
        R.add_standard_zones(); R.remove_calc_zone('WholeRoomFluence'); chk = []
        for h in (1.8, 1.9):
            if h != 1.8:
                for nm in ('SkinLimits', 'EyeLimits'): R.calc_zones[nm].set_height(h)
            R.calculate(); chk.append(max(float(np.asarray(R.calc_zones['SkinLimits'].get_values(), float).max()) / lim[0], float(np.asarray(R.calc_zones['EyeLimits'].get_values(), float).max()) / lim[1]))
        vols.append(tot.astype(np.float32)); c18.append(chk[0]); c19.append(chk[1])
    vols = np.stack(vols); x = (np.arange(nx) + 0.5) * DX; y = (np.arange(ny) + 0.5) * DX; z = (np.arange(nz) + 0.5) * DX
    mx = (x > 0.6) & (x < s0['LX'] - 0.6); my = (y > 0.6) & (y < s0['LY'] - 0.6); mz = (z > 0.075 + DX / 2) & (z < 1.8)          # ASHRAE 62.1 breathing zone
    old = dict(np.load(os.path.join(ROOT, 'cache', f'fields_tilt_{room}.npz')))                             # effect_tilt.py's fields: its last tilt is 105
    assert int(old['tilts'][-1]) == 105 and np.abs(vols[0] - old['vols'][-1]).max() < 1e-3 * old['vols'][-1].max(), 'tilt 105 differs from effect_tilt.py\'s field'
    out = dict(vols=vols, check18=np.array(c18), check19=np.array(c19), room_mean=vols.mean((1, 2, 3)), bz_mean=np.array([v[mx][:, my][:, :, mz].mean() for v in vols]),
               up_mean=np.array([v[:, :, z > 1.8].mean() for v in vols]), power_mw=float(L.get_total_power()), tilts=np.array(TILTS))
    np.savez_compressed(path, **out)
    return out


def setting(c):
    ok = [s for s in STEPS if s * c <= 1 + 1e-9]; return max(ok) if ok else 0.0


def main():
    room = sys.argv[1]; test = int(sys.argv[sys.argv.index('--test') + 1]) if '--test' in sys.argv else 0
    import torch
    from transport import transport_days
    from agents import make_day
    from flow_faces import faces_from_centred
    from gpu_room import build
    scn = SCENARIOS[KEY60[room]]; F = fields(room); vols = F['vols']
    conds = [dict(tilt=None, level=0.0)] + [dict(tilt=t, level=float(setting(F['check18'][i]))) for i, t in enumerate(TILTS)]
    for c in conds: c['mw'] = c['level'] * float(F['power_mw'])
    g = np.load(os.path.join(ROOT, 'cache', f'gpuflow_{room}_diff_of.npz')); sct = float(g['sct']) if 'sct' in g.files else 0.7
    flow = dict(U=g['U'], D=1.57e-5 + g['nut'] / sct, outlet=tuple(g['outlet']), dx=float(g['dx']) if 'dx' in g.files else 0.1)
    flow['faces'] = faces_from_centred(room, 'diff', g['U'], flow['dx'], build(room, 'diff', flow['dx'])[0])[0]
    seeds = SEEDS[room]; days = [make_day(scn, s) for s in seeds]; T = test or days[0]['present'].shape[0]
    S = np.zeros((len(conds), T, len(TILTS)), np.float32)
    for ci, c in enumerate(conds):
        if c['tilt'] is not None: S[ci, :, TILTS.index(c['tilt'])] = c['level']
    print(f"{room}: {len(seeds)} days, {len(conds)} conditions, {T} s of the day; check at 1.8 m by tilt {dict(zip(TILTS, np.round(F['check18'], 2).tolist()))}; "
          f"setting that passes: {[round(c['mw'], 1) for c in conds if c['tilt']]} mW per fixture", flush=True)
    t0 = time.time(); inhs, airs = transport_days(scn, vols, S, days, KS, DEP, flow, seed=seeds[0]); dt = time.time() - t0
    print(f'{room}: {dt:.0f} s for {T} s of room time ({1000 * dt / T:.0f} ms a step; a whole day would take {dt / T * days[0]["present"].shape[0] / 60:.0f} min), GPU memory peak {torch.cuda.max_memory_allocated() / 2 ** 30:.1f} GB', flush=True)
    if test: return
    res = dict(room=room, tilts=list(TILTS), conds=conds, ks=KS, pathogens=PATHOGENS, power_mw=float(F['power_mw']), vent_ach=scn['vent_ach'], dep=DEP,
               volume_m3=scn['LX'] * scn['LY'] * scn['LZ'], n_lamps=len(BASE[room](105)['lamps']),
               **{k: F[k].tolist() for k in ('check18', 'check19', 'room_mean', 'bz_mean', 'up_mean')}, seeds={})
    for seed, day, inh, air in zip(seeds, days, inhs, airs):
        res['seeds'][str(seed)] = dict(inhaled=inh.sum(-1).tolist(), air=air.tolist(), worst_person=inh.max(-1).tolist(), infectors=int(day['infector'].sum()), people=int(len(day['label'])))
    json.dump(res, open(os.path.join(ROOT, 'results', f'effect_aim30_{room}.json'), 'w'))
    tell([room])


def tell(rooms=('waiting', 'office', 'classroom')):
    for room in rooms:
        p = os.path.join(ROOT, 'results', f'effect_aim30_{room}.json')
        if not os.path.exists(p): continue
        r = json.load(open(p)); M = np.array([d['inhaled'] for d in r['seeds'].values()])                   # [days, K, C]
        cut = 100 * (1 - M / M[:, :, :1]); lam = r['vent_ach'] + r['dep']; ks = r['ks']; i262 = ks.index(2.62)
        print(f"\n{room}: {len(r['seeds'])} days, {r['n_lamps']} lamps, {r['volume_m3']:.0f} m3, OpenFOAM diffuser air, {r['vent_ach']:g} air changes per hour (deposition {r['dep']:.2f}), 2.7 m ceiling. No reflection.")
        old = os.path.join(ROOT, 'results', f'effect_tilt_{room}.json')
        if os.path.exists(old):
            o = json.load(open(old)); Mo = np.array([o['seeds'][s]['inhaled'] for s in r['seeds']]); co = 100 * (1 - Mo / Mo[:, :, :1])
            oi = [i for i, c in enumerate(o['conds']) if c['tilt'] == 105 and c['level'] == 1.0][0]; ci = [i for i, c in enumerate(r['conds']) if c['tilt'] == 105][0]
            print(f"   check against effect_tilt.py (15 up, {r['conds'][ci]['mw']:.0f} mW, same days): inhaled cut for SARS-CoV-2 {cut[:, i262, ci].mean():.2f}% here, {co[:, o['ks'].index(2.62), oi].mean():.2f}% stored")
        print('   aim   | mW per fixture | check at 1.8 m, 1.9 m at that setting | fluence rate uW/cm2: whole room, breathing zone, above 1.8 m | SARS-CoV-2 (k 2.62): inhaled cut, mean (lowest to highest day); equivalent air changes; cfm per lamp | cut at k 0.41, 8.4, 20.8')
        for ci, c in enumerate(r['conds']):
            if c['tilt'] is None: continue
            ti = r['tilts'].index(c['tilt']); lv = c['level']; x = cut[:, i262, ci].mean() / 100; e = lam * x / (1 - x); cfm = e * r['volume_m3'] / r['n_lamps'] / 1.699
            print(f"   {UP[c['tilt']]:5s} | {c['mw']:5.1f} | x{r['check18'][ti] * lv:.2f}, x{r['check19'][ti] * lv:.2f} | {r['room_mean'][ti] * lv:.3f}, {r['bz_mean'][ti] * lv:.3f}, {r['up_mean'][ti] * lv:.3f} | "
                  f"{cut[:, i262, ci].mean():.1f}% ({cut[:, i262, ci].min():.0f}-{cut[:, i262, ci].max():.0f}); {e:.2f}; {cfm:.0f} | " + ', '.join(f"{cut[:, ks.index(k), ci].mean():.0f}%" for k in (0.41, 8.4, 20.8)))


if __name__ == '__main__':
    if sys.argv[1:] == ['tell']: tell()
    elif sys.argv[1] == 'fields':
        F = fields(sys.argv[2])
        for i, t in enumerate(TILTS):
            print(f"{sys.argv[2]} {UP[t]}: check at rated x{F['check18'][i]:.3f} (1.8 m), x{F['check19'][i]:.3f} (1.9 m); setting {setting(F['check18'][i]) * float(F['power_mw']):.0f} mW; "
                  f"whole room {F['room_mean'][i]:.3f}, breathing zone {F['bz_mean'][i]:.3f}, above 1.8 m {F['up_mean'][i]:.3f} uW/cm2 at rated")
    else: main()
