"""Re-check the classroom numbers behind the planned post ("1 in 7 with nothing, 1 in 71 with an Aerolamp").

Classroom 9 x 7 x 2.7 m, 24 students + teacher, one infectious student, 3 air changes per hour, clear Aerolamp
(guv-calcs file) at full output, TILT 60, 2.6 m. Ten different days (seeds 1..10: different infectious student,
different break behaviour), each with no lamp and with 1, 2 and 4 lamps, for three UV susceptibilities.

Risk = mean over the 24 susceptible people of 1 - exp(-Q x quanta inhaled), Q = 46 quanta/h (report.py).

py check_claim.py   -> results/check_claim.json + logs/check_claim.log
"""
import json, os, sys, time
import numpy as np
from scenarios import SCENARIOS
from agents import make_day
from transport import transport, well_mixed
from run import KS, DEP_DECAY_H

HERE = os.path.dirname(os.path.abspath(__file__))
Q = 46.0
KEY = 'classroom_4L_T60'
CASES = [('no lamp', []), ('1 lamp', [0]), ('2 lamps', [0, 1]), ('4 lamps', [0, 1, 2, 3]), ('1 lamp far corner', [1]), ('2 lamps teacher end', [0, 3])]

if __name__ == '__main__':
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    os.makedirs(os.path.join(HERE, 'logs'), exist_ok=True)
    TEACHER = 'teacher' in sys.argv[1:]; TWO = 'two' in sys.argv[1:]                # two: a second sick pupil (added 12-09)
    TAG = ('_teacher' if TEACHER else '') + ('_two' if TWO else '')
    log = open(os.path.join(HERE, 'logs', f'check_claim{TAG}.log'), 'w')

    def say(s):
        print(s, flush=True); log.write(s + '\n'); log.flush()
    scn = SCENARIOS[KEY]; vols = np.load(os.path.join(HERE, 'cache', f'fields_{KEY}.npz'))['vols'].astype(np.float32)
    L = len(vols); lam0 = scn['vent_ach'] + DEP_DECAY_H; out = []
    say(f"lamps in order: {[l['name'] for l in scn['lamps']]}; base removal {lam0:.2f}/h; room {scn['LX'] * scn['LY'] * scn['LZ']:.0f} m3")
    for seed in range(1, 11):
        t0 = time.time(); day = make_day(scn, seed); T = day['present'].shape[0]
        if TEACHER:                                                                  # the teacher is the infectious one
            first = day['infector'].copy(); day['infector'] = day['label'] == 'teacher'
            if TWO: day['infector'] |= first                                           # teacher + the day's sick pupil
        elif TWO:                                                                      # a second pupil, random, seeded
            pupils = np.flatnonzero((day['label'] == 'student') & ~day['infector'])
            day['infector'][np.random.default_rng(100 + seed).choice(pupils)] = True
        S =np.zeros((len(CASES), T, L), np.float32)
        for ci, (_, on) in enumerate(CASES): S[ci][:, on] = 1.0
        inh, _ = transport(scn, vols, S, day, KS, lam0, seed=seed)                  # [K,C,J] quanta per (quantum/h)
        sus = ~day['infector']; inf_i = int(np.flatnonzero(day['infector'])[-1])
        seat = scn['seats'][inf_i] if inf_i < len(scn['seats']) else None
        risk = 100 * (1 - np.exp(-Q * inh[:, :, sus])).mean(2)                      # [K,C] %
        worst = 100 * (1 - np.exp(-Q * inh[:, :, sus])).max(2)
        out.append(dict(seed=seed, infector=inf_i, seat=seat and (seat['x'], seat['y']), risk=risk.tolist(), worst=worst.tolist(),
                        infector_hours=float(day['present'][:, inf_i].sum() / 3600)))
        say(f"seed {seed:2d} infectious {day['label'][inf_i]} {inf_i:2d} at {seat and (seat['x'], seat['y'])}, {out[-1]['infector_hours']:.1f} h in room | k=8.4: " +
            ', '.join(f"{n} {risk[1, ci]:.2f}% (1 in {100 / risk[1, ci]:.0f})" for ci, (n, _) in enumerate(CASES)) + f"   ({time.time() - t0:.0f} s)")
    R = np.array([o['risk'] for o in out])                                           # [seed,K,C]
    say('')
    for ki, k in enumerate(KS):
        say(f"k = {k} cm2/mJ: " + '; '.join(
            f"{n}: mean {R[:, ki, ci].mean():.2f}% = 1 in {100 / R[:, ki, ci].mean():.0f} (days range 1 in {100 / R[:, ki, ci].max():.0f} to 1 in {100 / R[:, ki, ci].min():.0f})"
            for ci, (n, _) in enumerate(CASES)))
    json.dump(dict(Q=Q, ks=KS, cases=[c[0] for c in CASES], days=out), open(os.path.join(HERE, 'results', f'check_claim{TAG}.json'), 'w'), indent=1)
    say('done')
