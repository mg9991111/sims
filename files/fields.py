"""Per-lamp fluence-rate volumes at full output from guv-calcs (Aerolamp IES file), cached per scenario.

Usage: py fields.py [scenario_key ...]     (no args = all)
Also prints the guv-calcs standard skin / eye checks so the dose geometry used later can be compared.
"""
import os, sys, warnings
import numpy as np

warnings.filterwarnings('ignore')
from guv_calcs import Room, Lamp, CalcVol, CalcPlane
from guv_calcs.safety import PhotStandard
from scenarios import SCENARIOS, ICNIRP_MJ

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'cache')
os.makedirs(CACHE, exist_ok=True)
DX = 0.1


def one_lamp_room(s, lamp):
    room = Room(x=s['LX'], y=s['LY'], z=s['LZ'], units='meters', enable_reflectance=False)
    L = Lamp.from_keyword(s.get('lamp_key', 'aerolamp'), x=lamp['x'], y=lamp['y'], z=lamp['z'],
                          aimx=lamp['aimx'], aimy=lamp['aimy'], aimz=lamp['aimz'], scaling_factor=s.get('lamp_scale', 1.0))
    room.add_lamp(L)
    return room, L


def build(key):
    s = SCENARIOS[key]
    nx, ny, nz = round(s['LX'] / DX), round(s['LY'] / DX), round(s['LZ'] / DX)
    vols, skin, eye = [], [], []
    for lamp in s['lamps']:
        room, L = one_lamp_room(s, lamp)
        room.add_standard_zones()
        Z = room.calc_zones['WholeRoomFluence']
        Z.set_num_points(nx, ny, nz)
        room.calculate()
        v = np.asarray(Z.get_values(), float)
        assert v.shape == (nx, ny, nz), v.shape
        axes = [np.unique(np.round(Z.geometry.coords[:, d], 6)) for d in range(3)]
        for d, (n, Ld) in enumerate(zip((nx, ny, nz), (s['LX'], s['LY'], s['LZ']))):
            # cell-centred grid is assumed by the sampler; fail loudly if guv-calcs laid it out differently
            assert len(axes[d]) == n and abs(axes[d][0] - Ld / n / 2) < 1e-3 and abs(axes[d][-1] - (Ld - Ld / n / 2)) < 1e-3, (d, axes[d][:2], axes[d][-1])
        vols.append(v)
        skin.append(np.asarray(room.calc_zones['SkinLimits'].get_values(), float))   # mJ/cm2 over 8 h
        eye.append(np.asarray(room.calc_zones['EyeLimits'].get_values(), float))
        tl = L.get_tlvs(PhotStandard.ICNIRP)
        ta = L.get_tlvs(PhotStandard.ACGIH)
    vols = np.stack(vols)
    skin = np.stack(skin); eye = np.stack(eye)
    sk_xy = np.unique(room.calc_zones['SkinLimits'].coords[:, 0]), np.unique(room.calc_zones['SkinLimits'].coords[:, 1])
    print(f'{key}: grid {nx}x{ny}x{nz}, lamp power {L.get_total_power():.1f} mW, '
          f'TLV ICNIRP skin/eye {tl}, ACGIH {ta}')
    for i, lamp in enumerate(s['lamps']):
        print(f'  lamp {lamp["name"]}: room-mean {vols[i].mean():.3f} uW/cm2, max {vols[i].max():.1f}; '
              f'guv-calcs 8 h check at 1.8 m alone: skin max {skin[i].max():.1f} mJ ({100 * skin[i].max() / ICNIRP_MJ:.0f}% ICNIRP), '
              f'eye max {eye[i].max():.1f} mJ ({100 * eye[i].max() / ICNIRP_MJ:.0f}%)')
    tot_s, tot_e = skin.sum(0).max(), eye.sum(0).max()
    print(f'  all lamps full: room-mean {vols.sum(0).mean():.3f} uW/cm2; skin {100 * tot_s / ICNIRP_MJ:.0f}% / eye {100 * tot_e / ICNIRP_MJ:.0f}% of ICNIRP; '
          f'ACGIH skin {100 * tot_s / ta[0] if ta[0] > ta[1] else 100 * tot_s / ta[1]:.0f}% eye {100 * tot_e / min(ta):.0f}%')
    np.savez_compressed(os.path.join(CACHE, f'fields_{key}.npz'), vols=vols.astype(np.float32),
                        skin8h=skin.astype(np.float32), eye8h=eye.astype(np.float32),
                        skin_x=sk_xy[0], skin_y=sk_xy[1], tlv_icnirp=np.array(tl, float), tlv_acgih=np.array(ta, float),
                        power_mw=L.get_total_power())


if __name__ == '__main__':
    for k in (sys.argv[1:] or list(SCENARIOS)):
        build(k)
