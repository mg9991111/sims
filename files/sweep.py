"""Layout sweep with no people: how uneven is the field where people can be, by lamp, mounting, ceiling and count.

One 6 x 10 m room. For every combination the whole installation is calculated by guv-calcs itself (its own planes,
not our point-source cosine): horizontal irradiance at standing head 1.8, standing shoulder 1.5, seated head 1.3
and seated shoulder 1.0 m, the standard eye plane at 1.8 m, and a coarse whole-room fluence volume.

Per combination:
  peak        highest horizontal reading at 1.8 m, uW/cm2, and as % of the 8 h rate for ICNIRP and ACGIH (skin)
  check       the room check: worst of the skin and eye planes, % of each limit
  floor/peak  floor average over peak at each height = badge ratio of a person equally likely to be anywhere
  eye f/p     the same for the eye plane
  fluence     room-mean fluence at full output, and at the level that passes the ICNIRP room check
py sweep.py            -> results/sweep.json, logs/sweep.log (CPU only: guv-calcs is a numpy library)
"""
import os, sys, json, time, math, warnings, itertools
import numpy as np
warnings.filterwarnings('ignore')
from guv_calcs import Room, Lamp, CalcPlane
from guv_calcs.safety import PhotStandard
import guv_calcs.lamp as LM
from scenarios import corner_lamps, LAMP_Z_BELOW_CEILING

HERE = os.path.dirname(os.path.abspath(__file__))
LX, LY = 6.0, 10.0
if '--room' in sys.argv:                                     # py sweep.py --room 4 5  -> results/sweep_4x5.json
    _i = sys.argv.index('--room'); LX, LY = float(sys.argv[_i + 1]), float(sys.argv[_i + 2]); del sys.argv[_i:_i + 3]
CEILINGS = [2.4, 2.7, 3.0, 3.6]
COUNTS = [2, 4]
MOUNTS = ['corner tilt 30', 'corner tilt 60', 'corner level', 'ceiling down']
PLANES = [('stand_shoulder', 1.5), ('seat_head', 1.3), ('seat_shoulder', 1.0)]
DAY_S = 8 * 3600


def lamps_for(mount, n, LZ):
    if mount.startswith('corner'):
        tilt = 90 if mount.endswith('level') else int(mount.split()[-1])
        return corner_lamps(LX, LY, LZ, ['sw', 'ne', 'se', 'nw'][:n], tilt)
    z = LZ - LAMP_Z_BELOW_CEILING
    pts = [(LX / 2, LY / 4), (LX / 2, 3 * LY / 4)] if n == 2 else [(LX / 4, LY / 4), (3 * LX / 4, 3 * LY / 4), (3 * LX / 4, LY / 4), (LX / 4, 3 * LY / 4)]
    return [dict(name=f'c{i}', x=x, y=y, z=z, aimx=x, aimy=y, aimz=z - 1.0) for i, (x, y) in enumerate(pts)]


def one(key, mount, n, LZ):
    room = Room(x=LX, y=LY, z=LZ, units='meters', enable_reflectance=False)
    for l in lamps_for(mount, n, LZ):
        L = Lamp.from_keyword(key, x=l['x'], y=l['y'], z=l['z'], aimx=l['aimx'], aimy=l['aimy'], aimz=l['aimz'])
        room.add_lamp(L)
    room.add_standard_zones()
    skin = room.calc_zones['SkinLimits']; npts = (60, 100)
    skin.set_num_points(*npts); room.calc_zones['EyeLimits'].set_num_points(*npts)
    for zid, h in PLANES:
        room.add_calc_zone(CalcPlane.from_face(dims=room.dim, wall='floor', normal_offset=h, zone_id=zid, name=zid,
                                               calc_mode=skin.calc_mode, dose=True, hours=8, num_points=npts))
    room.calculate()
    v = {zid: np.asarray(room.calc_zones[zid].get_values(), float) for zid in ['SkinLimits', 'EyeLimits'] + [p[0] for p in PLANES]}
    F = np.asarray(room.calc_zones['WholeRoomFluence'].get_values(), float)
    icn = L.get_tlvs(PhotStandard.ICNIRP); acg = L.get_tlvs(PhotStandard.ACGIH)          # (skin, eye) mJ/cm2 per 8 h
    sk = v['SkinLimits']; ey = v['EyeLimits']; peak = sk.max()
    check_icn = max(sk.max() / icn[0], ey.max() / icn[1]); check_acg = max(sk.max() / acg[0], ey.max() / acg[1])
    row = dict(lamp=key, mount=mount, n=n, ceiling=LZ, power_mw=float(L.get_total_power()),
               peak_uw=float(peak * 1000 / DAY_S), peak_pct_icnirp=float(100 * peak / icn[0]), peak_pct_acgih=float(100 * peak / acg[0]),
               check_pct_icnirp=float(100 * check_icn), check_pct_acgih=float(100 * check_acg),
               eye_peak_pct_icnirp=float(100 * ey.max() / icn[1]),
               fp_stand_head=float(sk.mean() / peak), med_stand_head=float(np.median(sk) / peak),
               area_over_cap_stand_head=float((sk > icn[0]).mean()),
               fp_eye=float(ey.mean() / ey.max()) if ey.max() > 0 else None,
               fluence_full=float(F.mean()), fluence_at_check=float(F.mean() * min(1.0, 1 / check_icn)),
               minutes_to_limit=float(480 * icn[0] / peak))
    for zid, _ in PLANES:
        row[f'fp_{zid}'] = float(v[zid].mean() / peak); row[f'area_over_cap_{zid}'] = float((v[zid] > icn[0]).mean())
    return row


def main():
    keys = [a for a in sys.argv[1:]] or LM.get_valid_keys()
    os.makedirs(os.path.join(HERE, 'logs'), exist_ok=True)
    log = open(os.path.join(HERE, 'logs', 'sweep.log'), 'a')
    def say(s):
        print(s, flush=True); log.write(s + '\n'); log.flush()
    combos = list(itertools.product(keys, MOUNTS, COUNTS, CEILINGS))
    say(f"=== {time.strftime('%Y-%m-%d %H:%M')} sweep.py {len(combos)} combinations")
    rows = []; t0 = time.time(); fn = os.path.join(HERE, 'results', 'sweep.json' if (LX, LY) == (6.0, 10.0) else f'sweep_{LX:g}x{LY:g}.json')
    for i, (key, mount, n, LZ) in enumerate(combos):
        try:
            r = one(key, mount, n, LZ); rows.append(r)
            say(f"{i + 1:3d}/{len(combos)} {key:14s} {mount:14s} n{n} {LZ:.1f} m: peak {r['peak_uw']:6.2f} uW/cm2, check {r['check_pct_icnirp']:5.0f}% ICNIRP {r['check_pct_acgih']:4.0f}% ACGIH, "
                f"floor/peak stand {100 * r['fp_stand_head']:3.0f}% shoulder {100 * r['fp_stand_shoulder']:3.0f}% seated {100 * r['fp_seat_head']:3.0f}%, eye {100 * (r['fp_eye'] or 0):3.0f}%, "
                f"fluence {r['fluence_full']:.2f} -> {r['fluence_at_check']:.2f} at the check level  [{time.time() - t0:.0f} s]")
        except Exception as e:
            say(f"{i + 1:3d}/{len(combos)} {key} {mount} n{n} {LZ}: FAILED {type(e).__name__}: {str(e)[:200]}")
        if (i + 1) % 10 == 0:
            json.dump(rows, open(fn, 'w'), indent=1)
    json.dump(rows, open(fn, 'w'), indent=1); say(f"saved {fn}, {len(rows)} rows, {time.time() - t0:.0f} s")


if __name__ == '__main__':
    main()
