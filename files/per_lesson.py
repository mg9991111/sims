"""One class period instead of a whole day, in the goose-picture classroom (goosepic_T60), sick teacher.

Same model as check_picture.py, but the inhaled dose is split by time: bins 0-5 = the six 50 min lessons
(agents._class_day: start 300 s, 10 min breaks, 45 min lunch after lesson 3), bin 6 = breaks, lunch, arrival.
Lesson 1 starts with clean air; the teacher is out of the room between lessons.

py per_lesson.py [days=10]  -> logs/per_lesson.log, results/per_lesson.json      (added 12-10)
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

lessons = []; t = 300
for n in range(6):
    lessons.append((t, t + 50 * 60)); t += 50 * 60 + (45 * 60 if n == 2 else 10 * 60)

if __name__ == '__main__':
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    log = open(os.path.join(HERE, 'logs', 'per_lesson.log'), 'w')

    def say(s):
        print(s, flush=True); log.write(s + '\n'); log.flush()
    scn = SCENARIOS[KEY]
    vols = np.load(os.path.join(HERE, 'cache', f'fields_{KEY}.npz'))['vols'].astype(np.float32)
    L = len(vols); lam0 = scn['vent_ach'] + DEP_DECAY_H; out = []
    DAYS = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    for seed in range(1, DAYS + 1):
        t0 = time.time(); day = make_day(scn, seed); T = day['present'].shape[0]
        day['infector'] = day['label'] == 'teacher'
        tbin = np.full(T, 6)
        for i, (a, b) in enumerate(lessons): tbin[a:b] = i
        S = np.zeros((len(CASES), T, L), np.float32)
        for ci, (_, on) in enumerate(CASES): S[ci][:, on] = 1.0
        inh, _ = transport(scn, vols, S, day, KS, lam0, seed=seed, tbin=tbin)      # [K,C,J,7]
        sus = ~day['infector']
        lesson_p = 100 * (1 - np.exp(-Q * inh[:, :, sus, :6])).mean(2)                 # [K,C,6]
        day_p = 100 * (1 - np.exp(-Q * inh[:, :, sus].sum(-1))).mean(2)               # [K,C]
        out.append(dict(seed=seed, lesson=lesson_p.tolist(), day=day_p.tolist()))
        say(f"day {seed:2d} ({time.time() - t0:.0f} s) k=8.4: " + '; '.join(
            f"{n}: lessons " + ' '.join(f"{100 / x:.0f}" for x in lesson_p[1, ci]) + f" | day 1 in {100 / day_p[1, ci]:.0f}"
            for ci, (n, _) in enumerate(CASES)))
    Lp = np.array([o['lesson'] for o in out]); Dp = np.array([o['day'] for o in out])       # [days,K,C,6], [days,K,C]
    say('\nmean chance per pupil, "1 in N": lesson 1 (clean start) / lessons 1-6 / average lesson / whole day')
    for ki, k in enumerate(KS):
        say(f"k {k}: " + '; '.join(
            f"{n}: L1 {100 / Lp[:, ki, ci, 0].mean():.0f}, by lesson " + '/'.join(f"{100 / Lp[:, ki, ci, i].mean():.0f}" for i in range(6))
            + f", avg {100 / Lp[:, ki, ci].mean():.0f}, day {100 / Dp[:, ki, ci].mean():.0f}"
            for ci, (n, _) in enumerate(CASES)))
    json.dump(dict(Q=Q, ks=KS, cases=[c[0] for c in CASES], lessons=lessons, days=out),
              open(os.path.join(HERE, 'results', 'per_lesson.json'), 'w'))
    say('done')
