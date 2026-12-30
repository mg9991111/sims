"""The classroom in his favourite illustration (corner view, dice_comic final/t2_d4_corner_*.png), sick goose teacher.

Room 'goosepic_T60' in scenarios.py: 7 x 4.3 x 3.0 m read off the drawing (door + transom as the scale), 13 pupils
as drawn, 3 air changes (the model's classroom value; the drawing shows closed windows).
- TWO lamps, both high at the board end (the 'sw' and 'nw' corners, TILT 60, aimed at the opposite corners).
Fields: py fields.py goosepic_T60 first.

py check_picture.py [days=10]  -> results/check_picture.json + logs/check_picture.log
"""
import json, os, sys, time
import numpy as np
from scenarios import SCENARIOS
from agents import make_day
from transport import transport
from run import KS, DEP_DECAY_H

HERE = os.path.dirname(os.path.abspath(__file__))
Q = 46.0
KEY = 'goosepic_T60'
CASES = [('no lamp', []), ('2 lamps at the board (as drawn)', [0, 1]), ('4 lamps, all corners', [0, 1, 2, 3])]

if __name__ == '__main__':
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    log = open(os.path.join(HERE, 'logs', 'check_picture.log'), 'w')

    def say(s):
        print(s, flush=True); log.write(s + '\n'); log.flush()
    scn = SCENARIOS[KEY]; SEATS = scn['seats']
    vols = np.load(os.path.join(HERE, 'cache', f'fields_{KEY}.npz'))['vols'].astype(np.float32)
    L = len(vols); lam0 = scn['vent_ach'] + DEP_DECAY_H; out = []
    say(f"lamps {[l['name'] for l in scn['lamps']]}; {len(SEATS)} pupils + teacher; base removal {lam0:.2f}/h")
    DAYS = int(sys.argv[1]) if len(sys.argv) > 1 else 10                             # 12-09: he asked for 100
    for seed in range(1, DAYS + 1):
        t0 = time.time(); day = make_day(scn, seed); T = day['present'].shape[0]
        day['infector'] = day['label'] == 'teacher'
        S = np.zeros((len(CASES), T, L), np.float32)
        for ci, (_, on) in enumerate(CASES): S[ci][:, on] = 1.0
        inh, _ = transport(scn, vols, S, day, KS, lam0, seed=seed)
        sus = ~day['infector']
        p = 1 - np.exp(-Q * inh[:, :, sus])                                          # [K,C,J]
        risk = 100 * p.mean(2); worst = 100 * p.max(2); best = 100 * p.min(2)
        out.append(dict(seed=seed, risk=risk.tolist(), worst=worst.tolist(), best=best.tolist(),
                        teacher_hours=float(day['present'][:, ~sus].sum() / 3600)))
        say(f"seed {seed:2d} ({time.time() - t0:.0f} s) k=8.4: " + ', '.join(
            f"{n} {risk[1, ci]:.2f}% (1 in {100 / risk[1, ci]:.0f}; pupils 1 in {100 / worst[1, ci]:.0f} to 1 in {100 / best[1, ci]:.0f})"
            for ci, (n, _) in enumerate(CASES)))
    R = np.array([o['risk'] for o in out]); Wst = np.array([o['worst'] for o in out]); Bst = np.array([o['best'] for o in out])
    say('')
    for ki, k in enumerate(KS):
        say(f"k = {k} cm2/mJ: " + '; '.join(
            f"{n}: mean {R[:, ki, ci].mean():.2f}% = 1 in {100 / R[:, ki, ci].mean():.0f} "
            f"(days 1 in {100 / R[:, ki, ci].max():.0f} to 1 in {100 / R[:, ki, ci].min():.0f}; "
            f"nearest pupil 1 in {100 / Wst[:, ki, ci].mean():.0f}, farthest 1 in {100 / Bst[:, ki, ci].mean():.0f})"
            for ci, (n, _) in enumerate(CASES)))
    json.dump(dict(Q=Q, ks=KS, cases=[c[0] for c in CASES], seats=SEATS, days=out),
              open(os.path.join(HERE, 'results', 'check_picture.json'), 'w'), indent=1)
    say('done')
