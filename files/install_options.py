"""Which lamp layout for the goose-picture classroom (scenario goosepic_T60, 7 x 4.3 x 3.0 m, 13 pupils + teacher)?

Lamps: 0 sw, 1 nw (board wall, x = 0), 2 se, 3 ne (back wall, x = 7), all TILT 60 aimed at the opposite corner,
full output. Two infector cases per day: the teacher, and one pupil (pupil index = day - 1, so 13 days = each seat once).
Also each layout's 8 h head dose from control.head_metrics (skin_h, eye_worst, eye_gaze), worst person of the day.

py install_options.py [days=13]  -> logs/install_options.log, results/install_options.json      (added 12-10)
"""
import json, os, sys, time
import numpy as np
from scenarios import SCENARIOS, ICNIRP_MJ
from agents import make_day
from transport import transport
from run import KS, DEP_DECAY_H
from control import head_metrics

HERE = os.path.dirname(os.path.abspath(__file__))
Q = 46.0
KEY = 'goosepic_T60'
ACGIH_SKIN, ACGIH_EYE = 423.58, 146.12          # mJ/cm2, from logs/fields_goosepic.log (guv-calcs, Aerolamp spectrum)
CASES = [('no lamp', []), ('2 at the board (as drawn)', [0, 1]), ('2 on the back wall', [2, 3]),
         ('2 diagonal, sw + ne', [0, 3]), ('2 diagonal, nw + se', [1, 2]), ('4, all corners', [0, 1, 2, 3])]

if __name__ == '__main__':
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    log = open(os.path.join(HERE, 'logs', 'install_options.log'), 'w')

    def say(s):
        print(s, flush=True); log.write(s + '\n'); log.flush()
    scn = SCENARIOS[KEY]
    vols = np.load(os.path.join(HERE, 'cache', f'fields_{KEY}.npz'))['vols'].astype(np.float32)
    L = len(vols); lam0 = scn['vent_ach'] + DEP_DECAY_H; out = []
    DAYS = int(sys.argv[1]) if len(sys.argv) > 1 else 13
    for seed in range(1, DAYS + 1):
        t0 = time.time(); day = make_day(scn, seed); T = day['present'].shape[0]
        teacher = day['label'] == 'teacher'; pupils = np.flatnonzero(~teacher)
        S = np.zeros((len(CASES), T, L), np.float32)
        for ci, (_, on) in enumerate(CASES): S[ci][:, on] = 1.0
        rec = dict(seed=seed)
        for who, inf in (('teacher', teacher), ('pupil', np.isin(np.arange(len(teacher)), pupils[(seed - 1) % len(pupils)]))):
            day['infector'] = inf
            inh, _ = transport(scn, vols, S, day, KS, lam0, seed=seed)
            p = 1 - np.exp(-Q * inh[:, :, ~inf])                                     # [K,C,J]
            rec[who] = (100 * p.mean(2)).tolist()
        E = head_metrics(scn, vols, day['xy'], day['z'], day['gaze'], day['present']).sum(1) / 1000   # [M,L,J] mJ/cm2, 8 h
        rec['dose'] = {n: {m: E[mi][on].sum(0).tolist() for mi, m in enumerate(['facing', 'skin_h', 'eye_worst', 'eye_gaze'])}
                       for n, on in CASES[1:]}
        out.append(rec)
        say(f"day {seed:2d} ({time.time() - t0:.0f} s) k=8.4 teacher sick / pupil sick: " + ', '.join(
            f"{n} 1 in {100 / rec['teacher'][1][ci]:.0f} / 1 in {100 / rec['pupil'][1][ci]:.0f}" for ci, (n, _) in enumerate(CASES)))
    say('')
    for ki, k in enumerate(KS):
        for who in ('teacher', 'pupil'):
            R = np.array([o[who][ki] for o in out])
            say(f"k {k}, {who} sick: " + '; '.join(f"{n} 1 in {100 / R[:, ci].mean():.0f}" for ci, (n, _) in enumerate(CASES)))
    say('\nworst person, 8 h dose (max over days), % of ICNIRP (skin and eye 23.4 mJ) / % of ACGIH (skin 424, eye 146):')
    lab = np.array(make_day(scn, 1)['label'])
    for n, _ in CASES[1:]:
        parts = []
        for m, acg in (('skin_h', ACGIH_SKIN), ('eye_worst', ACGIH_EYE), ('eye_gaze', ACGIH_EYE)):
            D = np.array([o['dose'][n][m] for o in out])                                 # [days, J]
            pu, te = D[:, lab != 'teacher'].max(), D[:, lab == 'teacher'].max()
            parts.append(f"{m} pupils {100 * pu / ICNIRP_MJ:.0f}%/{100 * pu / acg:.0f}%, teacher {100 * te / ICNIRP_MJ:.0f}%/{100 * te / acg:.0f}%")
        say(f"  {n}: " + '; '.join(parts))
    json.dump(dict(Q=Q, ks=KS, cases=CASES, days=out), open(os.path.join(HERE, 'results', 'install_options.json'), 'w'))
    say('done')
