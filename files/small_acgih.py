"""Small rooms and low ceilings under ACGIH (his question, 2026-12-22 11:51): today's advice is to dim the lamp at tilt 60; does tilting a brighter
lamp up do better there too?

Light fields only, CPU, about a minute. No reflection (numbers of record never use it).
    py small_acgih.py          -> results/small_acgih.json and the tables
    py small_acgih.py tell     -> the tables again

One lamp per room. Lamp heights 7, 7.5, 8, 8.5 ft (Aerolamp's published table: 20 %, 40 %, 70 %, full), ceiling 6 in above the lamp.
Rooms 6 x 8.5, 10 x 10, 12 x 14, 15 x 20 ft. Two mounts: a corner aimed along the floor diagonal, and the middle of a short wall aimed down the room.
Tilt 60 to 120 every 5 degrees. guv-calcs' own skin and eye planes at 1.8 m (0.05 m grid), 8 h, against ACGIH's limits for this lamp's spectrum;
whole-room fluence rate on a 0.1 m grid. Dose and light both scale with the dimming step, so every (tilt, step) pair comes from the full-output field.

Pathogen control: whole-room fluence rate x (air changes per unit of light at that tilt, relative to tilt 60, median of the three rooms' stored
particle runs). Those runs were under 2.7 m ceilings in rooms of 40 to 63 m2; for these smaller, lower rooms the factor is carried over, not measured.
"""
import be_gentle; be_gentle.apply(cores=8, quiet=True)
import os, sys, json, math, time, warnings
warnings.filterwarnings('ignore')
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'results', 'small_acgih.json')
FT = 0.3048; LAMP_FT = (7.0, 7.5, 8.0, 8.5); GAP_FT = 0.5; ROOMS_FT = ((6.0, 8.5), (10.0, 10.0), (12.0, 14.0), (15.0, 20.0)); TILTS = list(range(60, 121, 5))
STEPS = (1.0, 0.7, 0.4, 0.2); K = 2.62; INSET = 0.10; MOUNTS = ('corner', 'wall')
PUBLISHED = {7.0: 0.2, 7.5: 0.4, 8.0: 0.7, 8.5: 1.0}                                # Aerolamp's published minimum heights: 7 ft at 20 %, 7 ft 6 in at 40 %, 8 ft at 70 %, 8 ft 6 in at full


def lamp_at(x, y, z, ux, uy, tilt):
    t = math.radians(tilt); n = math.hypot(ux, uy); ux, uy = ux / n, uy / n
    return dict(x=x, y=y, z=z, aimx=x + ux * math.sin(t), aimy=y + uy * math.sin(t), aimz=z - math.cos(t))


def mount(kind, LX, LY, z, tilt):
    if kind == 'corner': return lamp_at(INSET, INSET, z, LX - 2 * INSET, LY - 2 * INSET, tilt)
    return lamp_at(LX / 2, INSET, z, 0, 1, tilt)                                   # middle of a short wall (LX <= LY), aimed down the room


def calc(LX, LY, LZ, lamp, dxp=0.05, dxv=0.1):
    from guv_calcs import Room, Lamp
    from guv_calcs.safety import PhotStandard
    R = Room(x=LX, y=LY, z=LZ, units='meters', enable_reflectance=False); L = Lamp.from_keyword('aerolamp', **lamp); R.add_lamp(L); R.add_standard_zones()
    for nm in ('SkinLimits', 'EyeLimits'): R.calc_zones[nm].set_num_points(round(LX / dxp), round(LY / dxp))
    V = R.calc_zones['WholeRoomFluence']; n = (round(LX / dxv), round(LY / dxv), round(LZ / dxv)); V.set_num_points(*n); R.calculate()
    v = np.asarray(V.get_values(), float); assert v.shape == n, (v.shape, n)
    out = dict(mean=float(v.mean()), mw=float(L.get_total_power()), acgih=[float(a) for a in L.get_tlvs(PhotStandard.ACGIH)], icnirp=[float(a) for a in L.get_tlvs(PhotStandard.ICNIRP)])
    for nm, key in (('SkinLimits', 'skin'), ('EyeLimits', 'eye')):
        Z = R.calc_zones[nm]; a = np.asarray(Z.get_values(), float).reshape(-1); c = np.asarray(Z.geometry.coords, float).reshape(-1, 3); i = int(np.argmax(a))
        out[key] = float(a[i]); out[key + '_at'] = [float(c[i][0]), float(c[i][1])]; out['h'] = float(c[i][2])
    return out


def run():
    t0 = time.time(); rows = []
    for hf in LAMP_FT:
        z = hf * FT; LZ = (hf + GAP_FT) * FT
        for a, b in ROOMS_FT:
            LX, LY = a * FT, b * FT
            for m in MOUNTS:
                for t in TILTS:
                    d = calc(LX, LY, LZ, mount(m, LX, LY, z, t)); d.update(lamp_ft=hf, room=[a, b], mount=m, tilt=t, LX=LX, LY=LY, LZ=LZ); rows.append(d)
        print(f'lamp at {hf} ft done, {time.time() - t0:.0f} s', flush=True)
    json.dump(rows, open(OUT, 'w'), indent=1); print('wrote', OUT, f'{time.time() - t0:.0f} s')


def per_light():
    """air changes per unit of whole-room light at each tilt, relative to tilt 60: median of the three rooms' stored particle runs"""
    sys.path.insert(0, os.path.join(HERE, 'cfd'))
    import tilt_for_dim as tf
    from scipy.interpolate import PchipInterpolator
    cur = []
    for room in tf.ROOMS:
        m = tf.model(room); tr = sorted(m['e_run']); r = np.array([m['e_run'][t] / m['mean'][t] for t in tr]) / (m['e_run'][60] / m['mean'][60])
        cur.append(PchipInterpolator(tr, r)(np.clip(TILTS, tr[0], tr[-1])))
    return dict(zip(TILTS, np.median(np.array(cur), 0)))


def tell():
    rows = json.load(open(OUT)); rel = per_light(); ac = rows[0]['acgih']; mw = rows[0]['mw']
    print(f"\nACGIH limits for this lamp: skin {ac[0]:.0f}, eye {ac[1]:.0f} mJ/cm2 per 8 h. Planes at {rows[0]['h']:.2f} m. Rated {mw:.1f} mW.")
    print('air changes per unit of light, relative to tilt 60 (stored particle runs): ' + '  '.join(f'{t}: {rel[t]:.2f}' for t in TILTS))
    key = lambda d: (d['lamp_ft'], tuple(d['room']), d['mount']); cases = {}
    for d in rows: cases.setdefault(key(d), {})[d['tilt']] = d
    summ = []
    for (hf, room, m), by in cases.items():
        chk = {t: max(by[t]['skin'] / ac[0], by[t]['eye'] / ac[1]) for t in TILTS}; eff = {t: by[t]['mean'] * rel[t] for t in TILTS}
        today = PUBLISHED[hf]                                                        # today's advice: tilt 60 at the published step for this height (7 ft reads x0.98 to x1.03)
        opts = [(eff[t] * s, t, s) for t in TILTS for s in STEPS if chk[t] * s <= 1.0]
        best = max(opts); full = next(((eff[t], t) for t in TILTS if chk[t] <= 1.0), None)
        lowest = {s: next((t for t in TILTS if chk[t] * s <= 1.0), None) for s in STEPS}
        V = by[60]['LX'] * by[60]['LY'] * by[60]['LZ']; e_today = eff[60] * today if today else 0.0
        summ.append(dict(hf=hf, room=room, m=m, chk60=chk[60], today=today, e_today=e_today, best=best, full=full, lowest=lowest, V=V, chk=chk, eff=eff, mean={t: by[t]['mean'] for t in TILTS},
                         skin_sets=[t for t in TILTS if by[t]['skin'] / ac[0] > by[t]['eye'] / ac[1]]))
    ach = lambda e: 3.6 * K * e                                                     # per hour, for a fluence rate in uW/cm2
    for m in MOUNTS:
        print(f"\n=== {'corner mount, aimed along the diagonal' if m == 'corner' else 'middle of a short wall, aimed down the room'} ===")
        print('lamp    room ft   | tilt 60: check   step that passes  air changes | full output passes from        air changes  gain | best pair               air changes  gain')
        for s in summ:
            if s['m'] != m: continue
            f = s['full']; b = s['best']; g = lambda e: (f'x{e / s["e_today"]:.2f}' if s['e_today'] else '  -  ')
            print(f"{s['hf']:3.1f} ft  {s['room'][0]:4.1f}x{s['room'][1]:4.1f} |          x{s['chk60']:.2f}   {s['today'] * mw:3.0f} mW (x{s['chk60'] * s['today']:.2f})   {ach(s['e_today']):6.1f}      | "
                  + (f"tilt {f[1]:3d} (x{s['chk'][f[1]]:.2f})        {ach(f[0]):6.1f}    {g(f[0])}" if f else 'never' + ' ' * 36)
                  + f" | tilt {b[1]:3d} at {b[2] * mw:3.0f} mW (x{s['chk'][b[1]] * b[2]:.2f})  {ach(b[0]):6.1f}    {g(b[0])}")
    print('\nlowest passing tilt for each step (98 / 69 / 39 / 20 mW), corner mount:')
    for s in summ:
        if s['m'] == 'corner': print(f"   {s['hf']:3.1f} ft  {s['room'][0]:4.1f}x{s['room'][1]:4.1f}: " + ' / '.join(str(s['lowest'][x]) for x in STEPS) + (f"   (skin plane sets the check at tilt {s['skin_sets']})" if s['skin_sets'] else ''))
    print('\nfull output at its lowest passing tilt against today, all four rooms and both mounts: tilt, share of the limit, gain median (lowest to highest), and the same one 5-degree step higher')
    for hf in LAMP_FT:
        q = [s for s in summ if s['hf'] == hf]; g = [s['full'][0] / s['e_today'] for s in q]; t = q[0]['full'][1]; assert all(s['full'][1] == t for s in q)
        t2 = min(t + 5, 120); g2 = [s['eff'][t2] / s['e_today'] for s in q]
        print(f"   lamp at {hf} ft: tilt {t}, x{np.median([s['chk'][t] for s in q]):.2f}, gain {np.median(g):.2f} ({min(g):.2f} to {max(g):.2f})"
              f"   | tilt {t2}, x{np.median([s['chk'][t2] for s in q]):.2f}, gain {np.median(g2):.2f}   | tilt {t - 5 if t > 60 else t} reads x{np.median([s['chk'][max(t - 5, 60)] for s in q]):.2f}")
    print('\nwhole-room light only (no particle factor), full output, corner mount, uW/cm2 by tilt:')
    for s in summ:
        if s['m'] == 'corner': print(f"   {s['hf']:3.1f} ft  {s['room'][0]:4.1f}x{s['room'][1]:4.1f}: " + ' '.join(f'{s["mean"][t]:.2f}' for t in TILTS) + '   check: ' + ' '.join(f'{s["chk"][t]:.2f}' for t in TILTS))


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'tell': tell()
    else: run(); tell()
