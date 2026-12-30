"""Does the range-only metering rule hold on the varied days where the time-weighted level failed worst?
py check_var_range.py
"""
import os
import numpy as np
from scenarios import SCENARIOS
from agents_var import make_day_var
from control import sample, B_UJ
import seatmap as sm

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = [('classroom_4L_T60', 2081), ('classroom_4L_T60', 2068), ('office_4L_T60', 2067), ('office_4L_T60', 2021),
         ('waiting_2L_T60', 2052), ('waiting_2L_T60', 2006)]
cache = {}
for key, seed in CASES:
    scn = SCENARIOS[key]
    if key not in cache:
        vols = np.load(os.path.join(HERE, 'cache', f'fields_{key}.npz'))['vols'].astype(np.float32)
        cache[key] = (vols, vols.reshape(len(vols), -1).mean(1).astype(np.float64), sm.build(scn, vols))
    vols, V, g = cache[key]; day = make_day_var(scn, seed); present = day['present']; T, J = present.shape; anyone = present.any(1)
    E = sample(vols, day['xy'], day['z']).transpose(1, 0, 2) * present[:, None, :]
    r, rm = sm.readings(scn, day)
    S, led, nk = sm.run('range_only', g, r, rm, np.ones(T, bool), V)
    dose = np.einsum('tl,tlj->j', S.astype(np.float64), E.astype(np.float64)) / B_UJ * 100; w = int(dose.argmax())
    print(f"{key} seed {seed}: {J} people, range-only rule fluence {(S.astype(np.float64) @ V)[anyone].mean():.3f} uW/cm2, worst person {dose.max():.0f}% of limit "
          f"({day['label'][w]}), people over {int((dose > 100.1).sum())}, controller's own worst-case ledger {100 * led.max() * 1000 / B_UJ:.0f}%", flush=True)
