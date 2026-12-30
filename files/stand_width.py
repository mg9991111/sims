"""How wide must the keep-clear strip be for a STANDING post? (2026-12-19, after the audit agent's test, review_1219/a3_audit/t2)

The sentence under test: keep all-day seats and posts `half` m clear of each lamp and of the line it points along (seen from
above; the strip starts 0.3 m behind the lamp and runs to the far wall), and check the dose at seated head height (1.3 m).
Here nobody is simulated. A person is put at EVERY point of the floor the sentence allows (0.1 m lattice, 0.25 m in from the
walls), standing (head 1.8 m) or seated (1.3 m), for eight hours, and the worst such point is reported as a share of what the
1.3 m check allows. Readings as the simulation's (skin on a level surface, guv-calcs' eye rule), fields straight from
guv-calcs' intensity distribution (no grid, no reflection), check at 1.3 m as stored in results/v2_tilt.
Aerolamp on the walls, all 60 floor plans with ceilings up to 3.0 m, tilt 60 / 75 / 90 (degrees from straight down).

py stand_width.py        -> results/stand_width.json, printed tables (logs/stand_width.txt when redirected)
"""
import be_gentle
be_gentle.apply()
import os, sys, math, json, glob, time, warnings
warnings.filterwarnings('ignore')
import numpy as np
import rooms2

HERE = os.path.dirname(os.path.abspath(__file__)); TAN40 = math.tan(math.radians(40)); HALF_VIEW = math.radians(60) + 1e-6
HALVES = (1.0, 1.25, 1.5, 2.0, 2.5, 3.0); TILTS = (60, 75, 90)
_CALC = None


def fluence(lamp, pts):
    """one lamp's fluence rate at the points [N, 3], uW/cm2"""
    global _CALC
    from guv_calcs.calc_manager import LightingCalculator
    if _CALC is None: _CALC = LightingCalculator()
    v, _ = _CALC._irradiance_at(lamp, np.asarray(pts, float))
    return np.asarray(v, float) * lamp.intensity_units.factor


def readings(L, pts):
    """skin on a level surface and guv-calcs' eye rule (fixtures within 60 degrees of one another, worst group; more than 40 degrees up not counted), uW/cm2"""
    F = np.stack([fluence(l, pts) for l in L]); P = np.array([np.asarray(l.surface.position, float) for l in L])
    dx = P[:, None, 0] - pts[None, :, 0]; dy = P[:, None, 1] - pts[None, :, 1]; dz = P[:, None, 2] - pts[None, :, 2]; dh = np.hypot(dx, dy); d = np.sqrt(dh ** 2 + dz ** 2)
    skin = (F * np.clip(dz, 0, None) / d).sum(0); E = F * (dh / d) * ((dz / np.maximum(dh, 1e-6)) <= TAN40); az = np.arctan2(dy, dx); best = np.zeros(pts.shape[0])
    for m in range(len(L)):
        dd = np.abs(az - az[m][None]); dd = np.minimum(dd, 2 * math.pi - dd); best = np.maximum(best, (E * (dd <= HALF_VIEW)).sum(0))
    return skin, best


def main():
    from guv_calcs import Lamp
    ROOMS = {s['key']: s for s in rooms2.rooms()}; R = {}
    for f in glob.glob(os.path.join(HERE, 'results', 'v2_tilt', '*.json')): R.update(json.load(open(f)))
    keys = [k for k, s in ROOMS.items() if s['layout'] == 'wall' and s['lamp_key'] == 'aerolamp' and s['LZ'] <= 3.0 + 1e-6]; out = []; t0 = time.time()
    for key in keys:
        s = ROOMS[key]; x = np.arange(0.25, s['LX'] - 0.25 + 1e-9, 0.1); y = np.arange(0.25, s['LY'] - 0.25 + 1e-9, 0.1); X, Y = np.meshgrid(x, y, indexing='ij'); X = X.ravel(); Y = Y.ravel(); n = X.size
        for tilt in TILTS:
            r = R[f'{key}|{tilt}']; lim = r['meta']['icnirp']; lamps = rooms2.wall_lamps(s['wall_spots'], s['n_fix'], s['fix_z'], tilt)
            L = [Lamp.from_keyword(s['lamp_key'], lamp_id=f'L{i}', x=l['x'], y=l['y'], z=l['z'], aimx=l['aimx'], aimy=l['aimy'], aimz=l['aimz'], scaling_factor=s.get('lamp_scale', 1.0)) for i, l in enumerate(lamps)]
            side = np.full(n, np.inf)                       # floor distance to the nearest lamp's line (inf behind every lamp)
            for l in lamps:
                ax, ay = l['aimx'] - l['x'], l['aimy'] - l['y']; ah = math.hypot(ax, ay); dx = X - l['x']; dy = Y - l['y']; al = (dx * ax + dy * ay) / ah; pe = np.abs(dx * ay - dy * ax) / ah
                side = np.minimum(side, np.where(al >= -0.3, pe, np.inf))
            row = dict(key=key, plan=s['plan'], kind=s['kind'], LZ=s['LZ'], tilt=tilt, n_fix=len(lamps), fix_z=s['fix_z'], check18=r['check18'], check13=r['check13'], floor_m2=round(n * 0.01, 1))
            for z0, nm in ((1.8, 'stand'), (1.3, 'seat')):
                sk, ef = readings(L, np.column_stack([X, Y, np.full(n, z0)])); v = np.maximum(sk * 28.8 / lim[0], ef * 28.8 / lim[1]) / r['check13']        # 8 h there, share of what the 1.3 m check allows
                row[nm + '_peak'] = float(v.max())
                for h in HALVES:
                    ok = side >= h - 1e-6; row[f'{nm}_{h}'] = float(v[ok].max()) if ok.any() else 0.0; row[f'floor_{h}'] = float(ok.mean())
                over = v > 1
                row[nm + '_need'] = float(side[over & np.isfinite(side)].max() + 0.1) if (over & np.isfinite(side)).any() else 0.0        # narrowest strip (to 0.1 m) that keeps every over-limit point inside it
                row[nm + '_behind'] = bool((over & ~np.isfinite(side)).any())                                                       # an over-limit point no strip covers (behind every lamp)
            out.append(row)
        print(f'{key} {time.time() - t0:.0f} s', file=sys.stderr, flush=True)
    json.dump(out, open(os.path.join(HERE, 'results', 'stand_width.json'), 'w'))
    tell(out)


def tell(out):
    med = np.median
    print(f'{len(out)} configurations: Aerolamp on the walls, {len({r["plan"] for r in out})} floor plans, ceilings up to 3.0 m. Nobody simulated: a person for eight hours at the worst point of the floor the sentence allows.')
    print('Share of what the check at 1.3 m allows (100% = at the ICNIRP limit when the lamps are set by the seated check).')
    for nm, word in (('stand', 'STANDING (head 1.8 m)'), ('seat', 'SEATED (head 1.3 m)')):
        print(f'\n{word}: median, highest, rooms over / all, by half-width of the strip (m to each side of the line the lamp points along)')
        print('   ceiling tilt |   n | ' + ' | '.join(f'{h:4.2f} m          ' for h in HALVES) + ' | narrowest strip that covers every over-limit point: median, widest | hours one may stand at the worst spot 1 m beside the line')
        for z in sorted({r['LZ'] for r in out}):
            for t in TILTS:
                s = [r for r in out if r['LZ'] == z and r['tilt'] == t]; a = lambda k: np.array([r[k] for r in s])
                cells = ' | '.join(f"{100 * med(a(f'{nm}_{h}')):3.0f}% {100 * a(f'{nm}_{h}').max():3.0f}% {int((a(f'{nm}_{h}') > 1).sum()):2d}/{len(s)}" for h in HALVES)
                print(f"   {z} m {t:3d} | {len(s):3d} | {cells} | {med(a(nm + '_need')):.1f} m, {a(nm + '_need').max():.1f} m{' (some over-limit points are behind every lamp)' if a(nm + '_behind').any() else ''} | {8 / med(a(f'{nm}_1.0')):.1f} h median, {8 / a(f'{nm}_1.0').max():.1f} h at worst")
    print('\nFloor left outside the strips (share of the floor a head can be over), median by half-width')
    for z in sorted({r['LZ'] for r in out}):
        s = [r for r in out if r['LZ'] == z and r['tilt'] == 60]; print(f"   {z} m | " + ' | '.join(f"{h:4.2f} m {100 * med([r[f'floor_{h}'] for r in s]):3.0f}%" for h in HALVES))


if __name__ == '__main__':
    if sys.argv[1:] == ['tell']: tell(json.load(open(os.path.join(HERE, 'results', 'stand_width.json'))))
    else: main()
