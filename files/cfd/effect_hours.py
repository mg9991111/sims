"""Inhaled pathogen dose at the output that conforms if N hours at the brightest point are assumed instead of eight.

py effect_hours.py ROOM [--hours 6] [--seeds 1,2,...,10]
Draft r11 (2026-12-17) proposes six hours. Output allowed = output_that_conforms_today x 8 / N, capped at rated output.
Conditions per fixture and mounting: check_icnirp (today's conforming output, repeated here so the pairing with
effect_rule.py and effect_lamps.py can be checked: the numbers must match theirs) and hours. Same days, particles and
OpenFOAM air field as effect_rule.py. Output: results/effect_hours<N>_<room>.json.
"""
import os, sys, json, time
if os.path.exists(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'logs', f'HOLD_effect_hours_{sys.argv[1]}')):
    print('effect_hours', sys.argv[1:], f'held: logs/HOLD_effect_hours_{sys.argv[1]} exists (remove it to run)', flush=True); sys.exit(0)
try:
    import psutil; psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS); print('priority class now', psutil.Process().nice(), flush=True)
except Exception as e: print('priority not changed:', e, flush=True)
import numpy as np, torch
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
from scenarios import SCENARIOS, LAMP_KEYS
from agents import make_day
from transport import transport_days
from flow_faces import faces_from_centred
from gpu_room import build
KS = [0.41, 1.14, 2.62, 5.9, 8.4, 20.8]; DEP = 0.24 + 0.63

room = sys.argv[1]; seeds = [int(x) for x in sys.argv[sys.argv.index('--seeds') + 1].split(',')] if '--seeds' in sys.argv else list(range(1, 11))
HOURS = float(sys.argv[sys.argv.index('--hours') + 1]) if '--hours' in sys.argv else 6.0
B = json.load(open(os.path.join(ROOT, 'results', 'badge_multi_var.json')))
conds = [dict(lamp=None, layout=None, level='off', output=0.0)]; fields = []
for layout in ('T60', 'down'):
    for lamp in LAMP_KEYS:
        key = f'{room}__{layout}__{lamp}'; r = B[key]; m = r['meta']
        F = np.load(os.path.join(ROOT, 'cache', f'fields_{key}.npz'))['vols'].sum(0)                    # rated-output fluence rate [nx, ny, nz]
        conform = min(1, 1 / r['check_icnirp'])
        for name, out in (('check_icnirp', conform), ('hours', min(1, (1 / r['check_icnirp']) * 8 / HOURS))):
            conds.append(dict(lamp=lamp, layout=layout, level=name, output=float(out), check_icnirp=r['check_icnirp'], hours=HOURS,
                              power_mw=m['power_mw'], room_mean_fluence=float(F.mean() * out)))
            fields.append((F * out).astype(np.float32))
vols = np.stack([np.zeros_like(fields[0])] + fields)
scn = SCENARIOS[{'office': 'office_4L_T60', 'classroom': 'classroom_4L_T60', 'waiting': 'waiting_2L_T60'}[room]]
g = np.load(os.path.join(ROOT, 'cache', f'gpuflow_{room}_diff_of.npz')); bx = build(room, 'diff', float(g['dx']))[0]
flow = dict(D=1.57e-5 + g['nut'] / float(g['sct']), outlet=tuple(g['outlet']), dx=float(g['dx']), faces=faces_from_centred(room, 'diff', g['U'], float(g['dx']), bx)[0])
out = os.path.join(ROOT, 'results', f'effect_hours{HOURS:g}_{room}.json')
res = json.load(open(out)) if os.path.exists(out) else dict(ks=KS, conditions=conds, seeds={})
todo = [s for s in seeds if str(s) not in res['seeds']]
if todo:
    days = [make_day(scn, s) for s in todo]; t0 = time.time(); print(f'effect_hours {room}: starting {len(todo)} days, {len(conds)} conditions', flush=True)
    inhs, airs = transport_days(scn, vols, None, days, KS, DEP, flow, seed=1000 + todo[0])
    for s, inh in zip(todo, inhs): res['seeds'][str(s)] = dict(inhaled=inh.sum(-1).tolist())
    json.dump(res, open(out, 'w')); print(f"effect_hours {room}: {len(todo)} days, {len(conds)} conditions in {time.time() - t0:.0f} s", flush=True)
M = np.array([s['inhaled'] for s in res['seeds'].values()]); cut = 100 * (1 - M / M[:, :, :1]); k = KS.index(2.62)
print(f"{room}, SARS-CoV-2 (k 2.62), mean of {len(M)} days: cut in inhaled dose at today's conforming output and with {HOURS:g} hours assumed")
for i in range(1, len(conds), 2):
    c = conds[i:i + 2]; v = cut[:, k, i:i + 2].mean(0)
    print(f"  {c[0]['layout']:5s} {c[0]['lamp']:16s} {c[0]['power_mw']:5.0f} mW | conforms {c[0]['output'] * c[0]['power_mw']:5.1f} mW {v[0]:3.0f}% | {HOURS:g} h {c[1]['output'] * c[1]['power_mw']:5.1f} mW {v[1]:3.0f}%", flush=True)
