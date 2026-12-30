"""Steady-state ozone added by the lamps at each output considered in the paper (review finding 22).

py ozone_check.py
Method and constants are guv-calcs' own (guv_calcs/ozone.py and Room.estimate_ozone_increase):
  ozone production [ppb/h] = C x room-mean fluence rate [uW/cm2], with C from the lamp's spectrum and the O2
  absorption cross-sections (Yoshino 1992; MPI-Mainz atlas; JPL evaluation 12);
  added ozone [ppb] = production / (air changes per hour + 2.7), 2.7 per hour being guv-calcs' default loss of ozone
  to room surfaces.
Room-mean fluence rates and the outputs are those of results/badge_multi_var.json (250 variable-schedule days).
Outputs: the ICNIRP room-check level, the highest output with no simulated person over ICNIRP, and full.
"""
import os, json
import numpy as np
if not hasattr(np, 'trapz'): np.trapz = np.trapezoid            # guv-calcs 0.7.1 still calls the name NumPy 2 removed
from guv_calcs import Lamp
from guv_calcs.ozone import ozone_generation_constant
from scenarios import LAMP_KEYS

HERE = os.path.dirname(os.path.abspath(__file__)); DECAY = 2.7; ACH = {'office': 2.0, 'classroom': 3.0, 'waiting': 2.0}
B = json.load(open(os.path.join(HERE, 'results', 'badge_multi_var.json')))
C = {k: float(ozone_generation_constant(Lamp.from_keyword(k).spectrum)) for k in LAMP_KEYS}
print('ozone constant C, ppb/h per uW/cm2, by lamp file: ' + ', '.join(f"{k} {v:.1f}" for k, v in C.items()))
out = {}
for room in ('office', 'classroom', 'waiting'):
    for layout in ('T60', 'down'):
        for lamp in LAMP_KEYS:
            r = B[f'{room}__{layout}__{lamp}']; m = r['meta']; E = m['room_mean_fluence']
            worst = max(r['skin_h']['worst_mj']['max'] / m['icnirp'][0], r['eye_worst']['worst_mj']['max'] / m['icnirp'][1])
            lv = dict(check=min(1, 1 / r['check_icnirp']), safe=min(1, 1 / worst), full=1.0)
            out[f'{room}__{layout}__{lamp}'] = {n: dict(output=s, ozone_ppb=C[lamp] * E * s / (ACH[room] + DECAY)) for n, s in lv.items()}
json.dump(dict(C=C, decay=DECAY, cases=out), open(os.path.join(HERE, 'results', 'ozone_check.json'), 'w'), indent=1)
print('added ozone, ppb, at the ICNIRP room-check output / highest output with nobody over ICNIRP / full output')
for room in ('office', 'classroom', 'waiting'):
    a = out[f'{room}__T60__aerolamp']; print(f"  {room:9s} Aerolamp in corners: " + ' / '.join(f"{a[n]['ozone_ppb']:.1f} (at {100 * a[n]['output']:.0f}%)" for n in ('check', 'safe', 'full')))
for layout in ('T60', 'down'):
    v = {n: np.array([out[k][n]['ozone_ppb'] for k in out if f'__{layout}__' in k]) for n in ('check', 'safe', 'full')}
    print(f"  all 33 set-ups, {layout}: " + ' / '.join(f"{v[n].min():.1f}-{v[n].max():.1f} (median {np.median(v[n]):.1f})" for n in ('check', 'safe', 'full')))
