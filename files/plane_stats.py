"""Field figures no run kept, for choosing the rule (his words 2026-12-19 10:29: "a rule that's the best combination of
simple and effective ... the most fluence in the breathing zone while staying within icnirp"). No people, no doses.

For every configuration of both sets, from the per-fixture fluence-rate volumes (0.1 m grid, full output):
  bz_mean     mean fluence rate in the breathing zone as ASHRAE 62.1 defines it: 0.075 to 1.8 m above the floor and more
              than 0.6 m from the walls (here the grid cells centred 0.15 to 1.75 m up)
  room_mean   mean fluence rate of the whole room (the figure the runs stored; printed as a check on the rebuilt field)
  peaks       for the planes at 1.0, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7 and 1.8 m: the largest reading on the plane of
                skin  a horizontal surface facing up
                eye   a vertical surface turned toward each fixture, fixtures more than 40 degrees above level left out
              worked out EXACTLY as the occupant doses were (run2.doses2, badge_multi.doses: each fixture's fluence rate
              times the cosine from that fixture's position), so a person whose head stays at the brightest point of a
              plane gets that plane's figure. The 1.8 m figures are compared with guv-calcs' own skin and eye planes,
              which the stored checks used.
First set: the volumes are in cache/fields_<key>.npz. Second set: no volumes were kept (disk), so each is calculated
again with run2.field_worker, about 47 minutes of processor time on four processes when the doses were run.

py plane_stats.py v1            first set   -> results/plane_stats_v1.json
py plane_stats.py v2            second set  -> results/plane_stats_v2.json  (resumes: a finished plan is skipped)
py plane_stats.py guv1 | guv2   guv-calcs' own skin and eye planes at 1.8, 1.5, 1.4, 1.3 and 1.2 m (no volumes needed, minutes)
                                -> results/plane_guv1.json, plane_guv2.json. These are the figures of record for "eight hours
                                at the brightest point at Z": on its default grid guv-calcs reads a narrow beam's peak up to
                                48% lower than the 0.1 m volumes do (lumenizer_zone in large rooms), and today's check was
                                read the same way.
Progress: logs/plane_stats.log
"""
import be_gentle
be_gentle.apply(quiet=__name__ != '__main__', threads=None if __name__ == '__main__' else 1)
import os, sys, json, time, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DX = 0.1; TAN40 = math.tan(math.radians(40)); HEIGHTS = (1.0, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8); EIGHT = 28800.0
WORKERS = 8


def figures(vols, lamps, LX, LY):
    """vols [L, nx, ny, nz] uW/cm2 at full output, lamps [(x, y, z)] -> dict (fluence rates uW/cm2; peaks in mJ/cm2 per eight hours)"""
    vols = np.asarray(vols, np.float64); L, nx, ny, nz = vols.shape
    x = (np.arange(nx) + 0.5) * DX; y = (np.arange(ny) + 0.5) * DX; z = (np.arange(nz) + 0.5) * DX
    tot = vols.sum(0); mx = (x > 0.6) & (x < LX - 0.6); my = (y > 0.6) & (y < LY - 0.6); mz = (z > 0.075 + DX / 2) & (z < 1.8)
    out = dict(room_mean=float(tot.mean()), bz_mean=float(tot[mx][:, my][:, :, mz].mean()), bz_cells=int(mx.sum() * my.sum() * mz.sum()), peaks={})
    X, Y = np.meshgrid(x, y, indexing='ij')
    for z0 in HEIGHTS:
        k = z0 / DX - 0.5; k0 = int(math.floor(k + 1e-9)); w = k - k0; sk = 0.0; ey = 0.0
        for l, (lx, ly, lz) in enumerate(lamps):
            F = (1 - w) * vols[l, :, :, k0] + (w * vols[l, :, :, k0 + 1] if w > 1e-9 else 0.0)
            dh = np.hypot(lx - X, ly - Y); dz = lz - z0; d = np.sqrt(dh ** 2 + dz ** 2)
            sk = sk + F * max(dz, 0.0) / d; ey = ey + F * (dh / d) * ((dz / np.maximum(dh, 1e-6)) <= TAN40)
        out['peaks'][f'{z0:.1f}'] = [float(sk.max()) * EIGHT / 1000, float(ey.max()) * EIGHT / 1000, float(sk.mean()) * EIGHT / 1000]
    return out


_V1 = None


def v1_rooms():
    """the first set's rooms, as simple_rule.py gathers them"""
    global _V1
    if _V1 is None:
        import scenarios as S, scenarios_tall, scenarios_health
        _V1 = dict(S.SCENARIOS); _V1.update(scenarios_tall.register()); _V1.update(scenarios_health.register())
    return _V1


def v1_worker(key):
    s = v1_rooms()[key]; f = np.load(os.path.join(HERE, 'cache', f'fields_{key}.npz'))
    r = figures(f['vols'], [(l['x'], l['y'], l['z']) for l in s['lamps']], s['LX'], s['LY'])
    r.update(key=key, power_mw=float(f['power_mw']), icnirp=[float(v) for v in f['tlv_icnirp']], guv_skin=float(f['skin8h'].sum(0).max()), guv_eye=float(f['eye8h'].sum(0).max()),
             LZ=s['LZ'], n_fix=len(s['lamps']), m2=s['LX'] * s['LY'])
    return r


def v2_worker(key):
    import run2
    s = run2.ROOMS[key]; _, vols, meta = run2.field_worker(key)
    r = figures(vols, [(l['x'], l['y'], l['z']) for l in s['lamps']], s['LX'], s['LY'])
    r.update(key=key, plan=s['plan'], power_mw=meta['power_mw'], icnirp=meta['icnirp'], guv_skin=meta['peak_h'] / 1000, guv_eye=meta['peak_eye'] / 1000, stored_room_mean=meta['room_mean_fluence'],
             LZ=s['LZ'], n_fix=len(s['lamps']), m2=s['LX'] * s['LY'])
    return r


GUV_HEIGHTS = (1.8, 1.5, 1.4, 1.3, 1.2)


def guv_worker(a):
    """guv-calcs' own skin and eye planes (its standard zones, default spacing) moved to other heights, every fixture of the
    configuration in one room: what a designer would read off Illuminate for 'eight hours at the brightest point at Z'.
    mJ/cm2 per eight hours at full output."""
    import warnings
    warnings.filterwarnings('ignore')
    from guv_calcs import Room, Lamp
    which, key = a
    if which == 'guv1': s = v1_rooms()[key]
    else:
        import rooms2
        global _V2
        if _V2 is None: _V2 = rooms2.register()
        s = _V2[key]
    room = Room(x=s['LX'], y=s['LY'], z=s['LZ'], units='meters', enable_reflectance=False)
    for i, l in enumerate(s['lamps']):
        room.add_lamp(Lamp.from_keyword(s.get('lamp_key', 'aerolamp'), lamp_id=f'L{i}', x=l['x'], y=l['y'], z=l['z'], aimx=l['aimx'], aimy=l['aimy'], aimz=l['aimz'], scaling_factor=s.get('lamp_scale', 1.0)))
    room.add_standard_zones(); room.remove_calc_zone('WholeRoomFluence'); out = {}
    for z0 in GUV_HEIGHTS:
        for nm in ('SkinLimits', 'EyeLimits'): room.calc_zones[nm].set_height(z0)
        room.calculate()
        out[f'{z0:.1f}'] = [float(np.asarray(room.calc_zones['SkinLimits'].get_values(), float).max()), float(np.asarray(room.calc_zones['EyeLimits'].get_values(), float).max())]
    return dict(key=key, planes=out)


_V2 = None


def main_guv(which):
    from multiprocessing import Pool
    out = os.path.join(HERE, 'results', f'plane_{which}.json'); log = open(os.path.join(HERE, 'logs', 'plane_stats.log'), 'a')
    def say(t):
        print(t, flush=True); log.write(t + '\n'); log.flush()
    if which == 'guv1': keys = [x['key'] for x in json.load(open(os.path.join(HERE, 'results', 'aim_rule.json')))]
    else: keys = [x['key'] for x in json.load(open(os.path.join(HERE, 'results', 'score2.json')))]
    say(f"\n=== {time.strftime('%Y-%m-%d %H:%M')} plane_stats.py {which}: guv-calcs planes at {GUV_HEIGHTS} m for {len(keys)} configurations"); t0 = time.time(); done = {}
    with Pool(WORKERS) as pool:
        for i, r in enumerate(pool.imap_unordered(guv_worker, [(which, k) for k in keys], chunksize=16)):
            done[r['key']] = r['planes']
            if (i + 1) % 1000 == 0: say(f"{time.strftime('%H:%M')} {i + 1} of {len(keys)}, {time.time() - t0:.0f} s")
    json.dump(done, open(out, 'w')); say(f"=== {time.strftime('%Y-%m-%d %H:%M')} PLANE_GUV_DONE {which}: {len(done)} configurations, {time.time() - t0:.0f} s")


def main():
    from multiprocessing import Pool
    if sys.argv[1] in ('guv1', 'guv2'): return main_guv(sys.argv[1])
    which = sys.argv[1]; out = os.path.join(HERE, 'results', f'plane_stats_{which}.json'); log = open(os.path.join(HERE, 'logs', 'plane_stats.log'), 'a')
    def say(t):
        print(t, flush=True); log.write(t + '\n'); log.flush()
    done = json.load(open(out)) if os.path.exists(out) else {}
    say(f"\n=== {time.strftime('%Y-%m-%d %H:%M')} plane_stats.py {which}, {len(done)} configurations already in {os.path.basename(out)}")
    if which == 'v1':
        keys =[x['key'] for x in json.load(open(os.path.join(HERE, 'results', 'aim_rule.json'))) if x['key'] not in done]; groups = [keys[i:i + 500] for i in range(0, len(keys), 500)]; worker = v1_worker
    else:
        import run2
        plans = {}
        for k, s in run2.ROOMS.items():
            if k not in done: plans.setdefault(s['plan'], []).append(k)
        groups = list(plans.values()); worker = v2_worker
    t0 = time.time()
    with Pool(WORKERS) as pool:
        for gi, ks in enumerate(groups):
            t1 = time.time(); worst = 0.0
            for r in pool.imap_unordered(worker, ks, chunksize=8 if which == 'v1' else 1):
                done[r['key']] = r; worst = max(worst, abs(r['peaks']['1.8'][0] / max(r['guv_skin'], 1e-12) - 1))
            json.dump(done, open(out, 'w'))
            say(f"{time.strftime('%H:%M')} group {gi + 1}/{len(groups)} ({ks[0]} ...): {len(ks)} configurations in {time.time() - t1:.0f} s; 1.8 m skin peak here against guv-calcs, largest difference {100 * worst:.1f}%; {len(done)} done, {time.time() - t0:.0f} s so far")
    say(f"=== {time.strftime('%Y-%m-%d %H:%M')} PLANE_STATS_DONE {which}: {len(done)} configurations")


if __name__ == '__main__':
    main()
