"""Aerolamps on temporary stands (his question, 2026-12-21 19:41): what height and aim pass today's check, and how much light stays in the air.

Light fields only, CPU, a few minutes. No reflection (numbers of record never use it).
    py stand_check.py          -> results/stand_check.json and the tables
    py stand_check.py tell     -> the tables again

Part 1  one stand in open floor: lamp height (7 to 10 ft) x aim (level to 30 deg above level), guv-calcs' own skin and eye planes at 1.8 m on a
        0.1 m grid, 8 h, rated output. People can be on every side of the stand.
Part 2  several stands at 8.5 ft: facing pairs, a square aimed at its centre, a row aimed the same way, a ring round a hall.
Part 3  one stand at 8.5 ft against the long wall of a 20 x 15 m hall: fluence rate summed over the whole air volume, by ceiling height and aim.
        Well-mixed CADR = k x (mean fluence rate) x volume, k = 2.62 cm2/mJ (SARS-CoV-2, as the particle runs).
"""
import be_gentle; be_gentle.apply(cores=8, quiet=True)
import os, sys, json, math, time, warnings
warnings.filterwarnings('ignore')
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'results', 'stand_check.json')
FT = 0.3048; HEIGHTS_FT = (7.0, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0); UPS = (0, 5, 10, 15, 20, 25, 30); STEPS = (97.94, 69.0, 39.0, 20.0); K = 2.62


def lamp_at(x, y, z, ux, uy, up):
    t = math.radians(90 + up); n = math.hypot(ux, uy); ux, uy = ux / n, uy / n
    return dict(x=x, y=y, z=z, aimx=x + ux * math.sin(t), aimy=y + uy * math.sin(t), aimz=z - math.cos(t))


def planes(LX, LY, LZ, lamps, dx=0.1, h=1.8):
    """-> check (multiple of the ICNIRP limit, 8 h, rated output), which plane sets it, where the peak is, rated mW"""
    from guv_calcs import Room, Lamp
    from guv_calcs.safety import PhotStandard
    room = Room(x=LX, y=LY, z=LZ, units='meters', enable_reflectance=False)
    for i, l in enumerate(lamps):
        L = Lamp.from_keyword('aerolamp', lamp_id=f'L{i}', **l); room.add_lamp(L)
    room.add_standard_zones(); room.remove_calc_zone('WholeRoomFluence'); out = {}
    for nm in ('SkinLimits', 'EyeLimits'):
        Z = room.calc_zones[nm]; Z.set_num_points(round(LX / dx), round(LY / dx))
        if h != 1.8: Z.set_height(h)
    room.calculate(); lim = [float(v) for v in L.get_tlvs(PhotStandard.ICNIRP)]
    for nm, lm in zip(('SkinLimits', 'EyeLimits'), lim):
        Z = room.calc_zones[nm]; v = np.asarray(Z.get_values(), float).reshape(-1); c = np.asarray(Z.geometry.coords, float).reshape(-1, 3); i = int(np.argmax(v))
        out[nm] = dict(x=float(v[i] / lm), at=[float(c[i][0]), float(c[i][1])], spacing=float(Z.x_spacing))
    w = max(out, key=lambda k: out[k]['x'])
    return dict(check=out[w]['x'], by='eye' if w == 'EyeLimits' else 'skin', at=out[w]['at'], skin=out['SkinLimits']['x'], eye=out['EyeLimits']['x'], mw=float(L.get_total_power()), spacing=out[w]['spacing'])


def volume(LX, LY, LZ, lamp, dx=0.2):
    from guv_calcs import Room, Lamp
    room = Room(x=LX, y=LY, z=LZ, units='meters', enable_reflectance=False); room.add_lamp(Lamp.from_keyword('aerolamp', **lamp)); room.add_standard_zones()
    Z = room.calc_zones['WholeRoomFluence']; n = (round(LX / dx), round(LY / dx), round(LZ / dx)); Z.set_num_points(*n); room.calculate()
    v = np.asarray(Z.get_values(), float); assert v.shape == n, v.shape
    z = np.unique(np.round(np.asarray(Z.geometry.coords, float)[:, 2], 6)); assert len(z) == n[2]
    V = LX * LY * LZ; mean = float(v.mean())                                      # uW/cm2
    return dict(mean_uW=mean, V=V, cadr_m3h=K * mean * 1e-3 * V * 3600, below18=float(v[:, :, z < 1.8].mean()), above18=float(v[:, :, z >= 1.8].mean()))


def step_for(check):
    for s in STEPS:
        if check * s / STEPS[0] <= 1.0: return s
    return None


def run():
    t0 = time.time(); R = dict(one=[], many=[], vol=[])
    LX, LY = 16.0, 10.0                                                            # open floor: 4 m behind the stand, 12 m ahead, 5 m to each side
    for hf in HEIGHTS_FT:
        for up in UPS:
            d = planes(LX, LY, 8.0, [lamp_at(4.0, 5.0, hf * FT, 1, 0, up)]); d.update(ft=hf, z=hf * FT, up=up, ahead=d['at'][0] - 4.0, side=d['at'][1] - 5.0); R['one'].append(d)
        print(f'{hf} ft done, {time.time() - t0:.0f} s', flush=True)
    z = 8.5 * FT
    LAY = {
        'two stands facing, 6 m apart': (14, 10, [(4, 5, 1, 0), (10, 5, -1, 0)]),
        'two stands facing, 10 m apart': (18, 10, [(4, 5, 1, 0), (14, 5, -1, 0)]),
        'four at the corners of an 8 m square, aimed at its centre': (14, 14, [(3, 3, 1, 1), (11, 3, -1, 1), (3, 11, 1, -1), (11, 11, -1, -1)]),
        'row of four, 4 m apart, aimed the same way': (16, 18, [(3, 3 + 4 * i, 1, 0) for i in range(4)]),
        'eight round a 20 x 15 m hall, aimed in': (20, 15, [(0.5, 3.75, 1, 0), (0.5, 11.25, 1, 0), (19.5, 3.75, -1, 0), (19.5, 11.25, -1, 0), (5, 0.5, 0, 1), (15, 0.5, 0, 1), (5, 14.5, 0, -1), (15, 14.5, 0, -1)]),
        'sixteen round a 20 x 15 m hall, aimed in': (20, 15, [(0.5, 1.875 + 3.75 * i, 1, 0) for i in range(4)] + [(19.5, 1.875 + 3.75 * i, -1, 0) for i in range(4)]
                                                             + [(2.5 + 5 * i, 0.5, 0, 1) for i in range(4)] + [(2.5 + 5 * i, 14.5, 0, -1) for i in range(4)]),
    }
    for name, (lx, ly, spots) in LAY.items():
        for up in (10, 15, 20, 25):
            d = planes(lx, ly, 8.0, [lamp_at(x, y, z, ux, uy, up) for x, y, ux, uy in spots]); d.update(layout=name, n=len(spots), up=up); R['many'].append(d)
        print(name, f'{time.time() - t0:.0f} s', flush=True)
    for LZ in (2.7, 3.5, 5.0, 7.5):
        for up in (0, 10, 15, 20, 25, 30):
            if z > LZ - 0.1: continue
            d = volume(20.0, 15.0, LZ, lamp_at(0.5, 7.5, z, 1, 0, up)); d.update(LZ=LZ, up=up); R['vol'].append(d)
        print('ceiling', LZ, f'{time.time() - t0:.0f} s', flush=True)
    json.dump(R, open(OUT, 'w'), indent=1); print('wrote', OUT, f'{time.time() - t0:.0f} s')


def tell():
    R = json.load(open(OUT)); one = {(d['ft'], d['up']): d for d in R['one']}
    print('\nONE STAND, open floor. Check at 1.8 m, 8 h, rated %.0f mW: multiple of the ICNIRP limit (highest setting that passes, mW)' % R['one'][0]['mw'])
    print('height        ' + ''.join(f'{("level" if u == 0 else str(u) + " up"):>16}' for u in UPS))
    for hf in HEIGHTS_FT:
        print(f'{hf:4.1f} ft {hf * FT:4.2f} m' + ''.join(f'{one[hf, u]["check"]:9.2f} ({(step_for(one[hf, u]["check"]) or 0):3.0f})' for u in UPS))
    print('\nwhere the peak is at 8.5 ft (m ahead of the stand, m to the side, plane that sets it):')
    for u in UPS:
        d = one[8.5, u]; print(f'   {u:2d} up: x{d["check"]:.2f}  {d["ahead"]:.1f} ahead, {d["side"]:+.1f} side, {d["by"]} (skin x{d["skin"]:.2f}, eye x{d["eye"]:.2f}), grid {d["spacing"]:.2f} m')
    print('\nSEVERAL STANDS at 8.5 ft, rated output: check at 10 / 15 / 20 / 25 up')
    for name in dict.fromkeys(d['layout'] for d in R['many']):
        r = {d['up']: d for d in R['many'] if d['layout'] == name}; print(f'   {name:58s}' + '  '.join(f'x{r[u]["check"]:.2f}' for u in (10, 15, 20, 25)))
    print('\nONE STAND at 8.5 ft by the long wall of a 20 x 15 m hall: well-mixed CADR for SARS-CoV-2, cfm (share of the light above 1.8 m)')
    cs = sorted({d['LZ'] for d in R['vol']}); us = sorted({d['up'] for d in R['vol']})
    print('ceiling   ' + ''.join(f'{("level" if u == 0 else str(u) + " up"):>14}' for u in us))
    for LZ in cs:
        row = {d['up']: d for d in R['vol'] if d['LZ'] == LZ}
        print(f'{LZ:4.1f} m   ' + ''.join((f'{row[u]["cadr_m3h"] / 1.699:8.0f} ({100 * row[u]["above18"] * (LZ - 1.8) / (row[u]["mean_uW"] * LZ):3.0f}%)' if u in row else ' ' * 14) for u in us))


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'tell': tell()
    else: run(); tell()
