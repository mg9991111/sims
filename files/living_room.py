"""Two people sitting across a living room (3 m apart), one sick, one Aerolamp in a corner (added 12-10).

Scenarios living_244 / living_274 in scenarios.py: 5 x 4 m, 8 ft or 9 ft ceiling, 0.5 air changes/h (home).
Lamp 0.1 m under the ceiling, TILT 60 at the opposite corner, at the step Aerolamp's height table allows:
lamp at 7'8" (8 ft room) -> 40% (min 7'6"); 8'8" (9 ft room) -> full (min 8'6").
Corner sw = behind the sick person (beam crosses toward the healthy one); se = behind the healthy person.
3 h evening, both seated the whole time, facing each other. Dose split by hour. 3 particle seeds.
Shedding: 2.7 quanta/h (talking, Mikszewski 2022 median) and 46 (loud talking, light activity).

py living_room.py  -> logs/living_room.log, results/living_room.json
"""
import json, math, os, time
import numpy as np
from scenarios import SCENARIOS, ICNIRP_MJ, SEAT_Z
from transport import transport
from run import KS, DEP_DECAY_H
from control import head_metrics

HERE = os.path.dirname(os.path.abspath(__file__))
QS = [2.7, 46.0]
H = 3
ROOMS = [('living_240', 0.4, "2.4 m (about 8 ft) ceiling, lamp at 7'7\", 40% step"),
         ('living_270', 1.0, "2.7 m (about 9 ft) ceiling, lamp at 8'6\", full")]
CASES = [('no lamp', None), ('lamp behind the sick person', 0), ('lamp behind the healthy person', 2)]   # lamp index: sw, se


def make_evening(scn):
    T = H * 3600; J = len(scn['seats'])
    xy = np.zeros((T, J, 2), np.float32); gaze = np.zeros((T, J, 2), np.float32)
    for j, s in enumerate(scn['seats']):
        xy[:, j] = (s['x'], s['y']); gaze[:, j] = s['gaze']
    return dict(xy=xy, z=np.full((T, J), SEAT_Z, np.float32), present=np.ones((T, J), bool),
                seated=np.ones((T, J), bool), gaze=gaze, infector=np.array([True, False]), label=np.array(['sick', 'healthy']))


if __name__ == '__main__':
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    log = open(os.path.join(HERE, 'logs', 'living_room.log'), 'w')

    def say(s):
        print(s, flush=True); log.write(s + '\n'); log.flush()
    res = {}
    for key, level, note in ROOMS:
        scn = SCENARIOS[key]
        z = np.load(os.path.join(HERE, 'cache', f'fields_{key}.npz')); vols = z['vols'].astype(np.float32)
        tl_ic = float(z['tlv_icnirp'][1]); tl_ac = float(min(z['tlv_acgih']))
        day = make_evening(scn); T = H * 3600; L = len(vols)
        lam0 = scn['vent_ach'] + DEP_DECAY_H; V = scn['LX'] * scn['LY'] * scn['LZ']
        S = np.zeros((len(CASES), T, L), np.float32)
        for ci, (_, li) in enumerate(CASES):
            if li is not None: S[ci][:, li] = level
        tbin = np.repeat(np.arange(H), 3600)
        inh = []
        for seed in (1, 2, 3):
            t0 = time.time()
            i_, _ = transport(scn, vols, S, day, KS, lam0, seed=seed, tbin=tbin, tcap=4 * 3600)
            inh.append(i_[:, :, 1]); say(f"{key} seed {seed}: {time.time() - t0:.0f} s")
        inh = np.mean(inh, 0)                                                            # [K,C,H] quanta per unit Q
        E = head_metrics(scn, vols, day['xy'], day['z'], day['gaze'], day['present'])     # [M,T,L,J]
        say(f"\n{scn['title']}; {note}; base removal {lam0:.2f}/h; room-mean fluence from each lamp at that level "
            f"{level * vols[0].mean():.2f} uW/cm2 (sw) / {level * vols[2].mean():.2f} (se)")
        for ci, (n, li) in enumerate(CASES[1:], 1):
            for who, j in (('healthy', 1), ('sick', 0)):
                eye = level * E[3, :, li, j].sum() / 1000 * 8 / H; fac = level * E[0, :, li, j].sum() / 1000 * 8 / H
                say(f"  {n}: {who} person, eyes along gaze {100 * eye / tl_ic:.0f}% ICNIRP / {100 * eye / tl_ac:.0f}% ACGIH "
                    f"if they sat there 8 h (surface facing the lamp {100 * fac / tl_ic:.0f}% ICNIRP)")
        out = {}
        for Q in QS:
            for ki, k in enumerate(KS):
                row = []
                for ci, (n, _) in enumerate(CASES):
                    p1 = 1 - math.exp(-Q * inh[ki, ci, 0]); p3 = 1 - math.exp(-Q * inh[ki, ci].sum())
                    row.append((n, p1, p3))
                # well-mixed comparison (same room, same lamp level, k, Q), 3 h
                lam_uv = 3.6 * k * level * vols[0].mean()                               # /h: k cm2/mJ x uW/cm2 x 3.6
                wm = [1 - math.exp(-0.5 * Q / (V * l) * (H - (1 - math.exp(-l * H)) / l)) for l in (lam0, lam0 + lam_uv)]
                say(f"  Q {Q} q/h, k {k}: " + '; '.join(f"{n} 1st hour 1 in {1 / p1:,.0f}, 3 h 1 in {1 / p3:,.0f}" for n, p1, p3 in row)
                    + f" | well-mixed 3 h: no lamp 1 in {1 / wm[0]:,.0f}, lamp 1 in {1 / wm[1]:,.0f}")
                out[f'Q{Q}_k{k}'] = row
        res[key] = out
    json.dump(res, open(os.path.join(HERE, 'results', 'living_room.json'), 'w'))
    say('done')
