"""Air disinfection with TWICE the lamps, aimed upward (2026-12-20).

His words 12-20 11:02: "how much pathogen reduction do we get at twice the lamps? please sim it in detail".
The particle model of effect_tilt.py (same OpenFOAM diffuser air, people, days and particles) in the three hand-built
rooms with 2.7 m ceilings, Aerolamps 0.1 m under the ceiling:
  base    the layout of every earlier run: office and classroom four corners, waiting room two corners
  double  twice that: office and classroom four corners + the middle of each wall (aimed square off the wall),
          waiting room all four corners
Conditions of ONE run, so every condition sees the same particles:
  lamps off
  base layout at 15 degrees above level, rated output (draft r12's row; must give effect_tilt.py's result again)
  double layout at 10, 15, 20 and 25 degrees above level, each at the highest output that passes today's check
          (guv-calcs' own planes at 1.8 m with every lamp in the one room, never above rated: 'today') and at the
          highest of the lamp's four settings that passes ('step': 20, 39, 69 or 98 mW), where that differs

py cfd/effect_double.py ROOM [--test SECONDS]   ROOM office | classroom | waiting
   -> results/effect_double_<room>.json, cache/fields_double_<room>.npz;  --test runs the first SECONDS only and writes nothing
py cfd/effect_double.py tell                    tables from the result files
py cfd/effect_double.py fields ROOM             the fields and checks only (CPU)
"""
import os, sys, json, time, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import be_gentle
be_gentle.apply()
import numpy as np
from scenarios import SCENARIOS, corner_lamps, WALL_INSET, LAMP_Z_BELOW_CEILING
from effect_batch import PATHOGENS, KS, DEP
from effect_tilt import BASE, KEY60, SEEDS, DX

STEPS = (0.2, 0.4, 0.7, 1.0); TILTS2 = (100, 105, 110, 115); FIELDS = [('base', 105)] + [('double', t) for t in TILTS2]


def lamps_of(room, layout, tilt):
    s = BASE[room](tilt)
    if layout == 'base': return s, s['lamps']
    if room == 'waiting': return s, corner_lamps(s['LX'], s['LY'], s['LZ'], ['sw', 'ne', 'se', 'nw'], tilt)
    LX, LY, z, t = s['LX'], s['LY'], s['LZ'] - LAMP_Z_BELOW_CEILING, math.radians(tilt); mid = []
    for nm, x, y, ux, uy in (('s', LX / 2, WALL_INSET, 0, 1), ('n', LX / 2, LY - WALL_INSET, 0, -1), ('w', WALL_INSET, LY / 2, 1, 0), ('e', LX - WALL_INSET, LY / 2, -1, 0)):
        mid.append(dict(name=nm, x=x, y=y, z=z, aimx=x + ux * math.sin(t), aimy=y + uy * math.sin(t), aimz=z - math.cos(t)))
    return s, s['lamps'] + mid


def fields(room):
    """per (layout, tilt): all lamps' fluence volume at rated output [nx, ny, nz] uW/cm2, guv-calcs' own check at 1.8 m, means"""
    path = os.path.join(ROOT, 'cache', f'fields_double_{room}.npz')
    if os.path.exists(path): return dict(np.load(path))
    import warnings
    warnings.filterwarnings('ignore')
    from fields import one_lamp_room
    from guv_calcs import Room, Lamp
    from guv_calcs.safety import PhotStandard
    s0 = BASE[room](60); nx, ny, nz = round(s0['LX'] / DX), round(s0['LY'] / DX), round(s0['LZ'] / DX); vols = []; c18 = []; skin = []; eye = []; nl = []
    for layout, tilt in FIELDS:
        s, lamps = lamps_of(room, layout, tilt); tot = np.zeros((nx, ny, nz))
        for lamp in lamps:
            r, L = one_lamp_room(s, lamp); r.add_standard_zones(); Z = r.calc_zones['WholeRoomFluence']; Z.set_num_points(nx, ny, nz); r.calculate()
            v = np.asarray(Z.get_values(), float); assert v.shape == (nx, ny, nz), v.shape; tot += v
        lim = [float(x) for x in L.get_tlvs(PhotStandard.ICNIRP)]
        R = Room(x=s['LX'], y=s['LY'], z=s['LZ'], units='meters', enable_reflectance=False)                # every lamp in the one room: guv-calcs' own skin and eye planes
        for i, l in enumerate(lamps): R.add_lamp(Lamp.from_keyword('aerolamp', lamp_id=f'L{i}', x=l['x'], y=l['y'], z=l['z'], aimx=l['aimx'], aimy=l['aimy'], aimz=l['aimz']))
        R.add_standard_zones(); R.remove_calc_zone('WholeRoomFluence'); R.calculate()
        sk = float(np.asarray(R.calc_zones['SkinLimits'].get_values(), float).max()) / lim[0]; ey = float(np.asarray(R.calc_zones['EyeLimits'].get_values(), float).max()) / lim[1]
        vols.append(tot.astype(np.float32)); c18.append(max(sk, ey)); skin.append(sk); eye.append(ey); nl.append(len(lamps))
    vols = np.stack(vols); x = (np.arange(nx) + 0.5) * DX; y = (np.arange(ny) + 0.5) * DX; z = (np.arange(nz) + 0.5) * DX
    mx = (x > 0.6) & (x < s0['LX'] - 0.6); my = (y > 0.6) & (y < s0['LY'] - 0.6); mz = (z > 0.075 + DX / 2) & (z < 1.8)          # ASHRAE 62.1 breathing zone
    old = np.load(os.path.join(ROOT, 'cache', f'fields_tilt_{room}.npz')); i105 = list(old['tilts']).index(105)
    assert np.abs(vols[0] - old['vols'][i105]).max() < 1e-3 * old['vols'][i105].max() and abs(c18[0] - float(old['check18'][i105])) < 1e-6, 'the base layout at 15 up differs from effect_tilt.py'
    out = dict(vols=vols, check18=np.array(c18), skin18=np.array(skin), eye18=np.array(eye), n_lamps=np.array(nl), room_mean=vols.mean((1, 2, 3)), bz_mean=np.array([v[mx][:, my][:, :, mz].mean() for v in vols]),
               up_mean=np.array([v[:, :, z > 1.8].mean() for v in vols]), power_mw=float(L.get_total_power()))
    np.savez_compressed(path, **out)
    return out


def conditions(F):
    conds = [dict(layout=None, tilt=None, level=0.0, what='off', field=-1), dict(layout='base', tilt=105, level=1.0, what='rated', field=0)]
    assert F['check18'][0] <= 1, 'the base layout at 15 up must pass at rated output'
    for i, (layout, tilt) in enumerate(FIELDS):
        if layout != 'double': continue
        c = float(F['check18'][i]); today = min(1.0, 1 / c); st = max([s for s in STEPS if s * c <= 1 + 1e-9], default=0.0)
        conds.append(dict(layout=layout, tilt=tilt, level=today, what='today', field=i))
        if st and abs(st - today) > 1e-9: conds.append(dict(layout=layout, tilt=tilt, level=st, what='step', field=i))
    for c in conds: c['mw'] = c['level'] * float(F['power_mw']); c['lamps'] = int(F['n_lamps'][c['field']]) if c['field'] >= 0 else 0
    return conds


def show_fields(room, F):
    print(f"{room}: fields at rated output ({float(F['power_mw']):.1f} mW a lamp)")
    for i, (layout, tilt) in enumerate(FIELDS):
        print(f"   {layout:6s} {int(F['n_lamps'][i])} lamps, {tilt - 90:2d} up | check x{F['check18'][i]:.2f} (skin plane x{F['skin18'][i]:.2f}, eye plane x{F['eye18'][i]:.2f}) | "
              f"whole room {F['room_mean'][i]:.3f}, breathing zone {F['bz_mean'][i]:.3f}, above 1.8 m {F['up_mean'][i]:.3f} uW/cm2")


def main():
    room = sys.argv[1]; test = int(sys.argv[sys.argv.index('--test') + 1]) if '--test' in sys.argv else 0
    import torch
    from transport import transport_days
    from agents import make_day
    from flow_faces import faces_from_centred
    from gpu_room import build
    scn = SCENARIOS[KEY60[room]]; F = fields(room); vols = F['vols']; conds = conditions(F); show_fields(room, F)
    g = np.load(os.path.join(ROOT, 'cache', f'gpuflow_{room}_diff_of.npz')); sct = float(g['sct']) if 'sct' in g.files else 0.7
    flow = dict(U=g['U'], D=1.57e-5 + g['nut'] / sct, outlet=tuple(g['outlet']), dx=float(g['dx']) if 'dx' in g.files else 0.1)
    flow['faces'] = faces_from_centred(room, 'diff', g['U'], flow['dx'], build(room, 'diff', flow['dx'])[0])[0]
    seeds = SEEDS[room]; days = [make_day(scn, s) for s in seeds]; T = test or days[0]['present'].shape[0]
    S = np.zeros((len(conds), T, len(FIELDS)), np.float32)
    for ci, c in enumerate(conds):
        if c['field'] >= 0: S[ci, :, c['field']] = c['level']
    print(f"{room}: {len(seeds)} days, {len(conds)} conditions, {T} s of the day: " + '; '.join(f"{c['layout'] or 'off'}{'' if c['tilt'] is None else ' %d up %s %.0f mW' % (c['tilt'] - 90, c['what'], c['mw'])}" for c in conds), flush=True)
    t0 = time.time(); inhs, airs = transport_days(scn, vols, S, days, KS, DEP, flow, seed=seeds[0]); dt = time.time() - t0
    print(f'{room}: {dt:.0f} s for {T} s of room time ({1000 * dt / T:.0f} ms a step; a whole day would take {dt / T * days[0]["present"].shape[0] / 60:.0f} min), GPU memory peak {torch.cuda.max_memory_allocated() / 2 ** 30:.1f} GB', flush=True)
    if test: return
    res = dict(room=room, fields=[list(f) for f in FIELDS], conds=conds, ks=KS, pathogens=PATHOGENS, power_mw=float(F['power_mw']), vent_ach=scn['vent_ach'], dep=DEP, volume_m3=scn['LX'] * scn['LY'] * scn['LZ'],
               floor_m2=scn['LX'] * scn['LY'], **{k: F[k].tolist() for k in ('check18', 'skin18', 'eye18', 'n_lamps', 'room_mean', 'bz_mean', 'up_mean')}, seeds={})
    for seed, day, inh, air in zip(seeds, days, inhs, airs):
        res['seeds'][str(seed)] = dict(inhaled=inh.sum(-1).tolist(), air=air.tolist(), worst_person=inh.max(-1).tolist(), infectors=int(day['infector'].sum()), people=int(len(day['label'])))
    json.dump(res, open(os.path.join(ROOT, 'results', f'effect_double_{room}.json'), 'w'))
    tell([room])


def tell(rooms=('office', 'classroom', 'waiting')):
    KSHOW = (0.41, 2.62, 5.9, 20.8)
    for room in rooms:
        p = os.path.join(ROOT, 'results', f'effect_double_{room}.json')
        if not os.path.exists(p): continue
        r = json.load(open(p)); M = np.array([d['inhaled'] for d in r['seeds'].values()]); A = np.array([d['air'] for d in r['seeds'].values()])       # [days, K, C]
        cut = 100 * (1 - M / M[:, :, :1]); cuta = 100 * (1 - A / A[:, :, :1]); lam = r['vent_ach'] + r['dep']; ks = r['ks']; i262 = ks.index(2.62)
        print(f"\n{room}: {len(r['seeds'])} days, {r['floor_m2']:.0f} m2, OpenFOAM diffuser air, {r['vent_ach']:g} air changes per hour (deposition {r['dep']:.2f} per hour), 2.7 m ceiling, lamps 0.1 m below it. No reflection.")
        old = os.path.join(ROOT, 'results', f'effect_tilt_{room}.json')
        if os.path.exists(old):
            o = json.load(open(old)); Mo = np.array([o['seeds'][s]['inhaled'] for s in r['seeds']]); co = 100 * (1 - Mo / Mo[:, :, :1]); ci = [i for i, c in enumerate(o['conds']) if c['tilt'] == 105 and c['level'] == 1.0][0]
            print(f"   check against effect_tilt.py (same lamps, 15 up, rated, same days): inhaled cut for SARS-CoV-2 {cut[:, i262, 1].mean():.2f}% here, {co[:, o['ks'].index(2.62), ci].mean():.2f}% there")
        print('   layout | lamps | floor per lamp | aim | output | mW per lamp | check | fluence rate uW/cm2: whole room, breathing zone, above 1.8 m | mW per m3 | inhaled dose cut, mean of days (lowest to highest day): '
              + ', '.join(f'k {k:g}' for k in KSHOW) + ' | room-air virus cut, k 2.62 | equivalent air changes per hour, k 2.62: run, well-mixed formula | against the base layout')
        e0 = None
        for ci, c in enumerate(r['conds']):
            if c['field'] < 0: continue
            f = c['field']; lv = c['level']; x = cut[:, i262, ci].mean() / 100; e_run = lam * x / (1 - x); e_f = 3.6 * 2.62 * r['room_mean'][f] * lv; e0 = e_run if e0 is None else e0
            cells = ', '.join(f"{cut[:, ks.index(k), ci].mean():3.0f}% ({cut[:, ks.index(k), ci].min():.0f}-{cut[:, ks.index(k), ci].max():.0f})" for k in KSHOW)
            print(f"   {c['layout']:6s} | {c['lamps']} | {r['floor_m2'] / c['lamps']:4.1f} m2 | {c['tilt'] - 90:2d} up | {c['what']:5s} | {c['mw']:5.1f} | x{r['check18'][f] * lv:.2f} | {r['room_mean'][f] * lv:.3f}, {r['bz_mean'][f] * lv:.3f}, {r['up_mean'][f] * lv:.3f} | "
                  f"{c['lamps'] * c['mw'] / r['volume_m3']:4.1f} | {cells} | {cuta[:, i262, ci].mean():3.0f}% | {e_run:4.1f}, {e_f:4.1f} | x{e_run / e0:.2f}")


if __name__ == '__main__':
    if sys.argv[1:2] == ['tell']: tell()
    elif sys.argv[1:2] == ['fields']: show_fields(sys.argv[2], fields(sys.argv[2]))
    else: main()
