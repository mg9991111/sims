"""Disinfection across all lamp files and both mountings in one room, each lamp at its own permitted outputs.

py effect_lamps.py ROOM [--seeds 1,2,...,10]
Review finding 3 (12-13): the r3 pathogen results used one lamp (the author's) in the mounting where the ICNIRP room
check bites hardest. Here every one of the 22 set-ups of a room (11 lamp files x corners at tilt 60 / ceiling
straight down) is run at four outputs, on the same days, particles and OpenFOAM air field (cache/gpuflow_<room>_
diff_of.npz), so every comparison is paired:
  check_icnirp   the output at which the ICNIRP room check is 100% (1 if it passes at full output)
  safe_icnirp    the highest output at which no simulated person exceeded the ICNIRP limit on 200 varied days
                 (from results/badge_multi_var.json; standard planes at the head)
  check_acgih    the output at which the ACGIH room check is 100%
  full           full output
Six rate constants (0.41, 1.14, 2.62, 5.9, 8.4, 20.8 cm2/mJ). Output: results/effect_lamps_<room>.json with, per
seed, inhaled dose [k, condition]; condition 0 is lamps off; "conditions" lists the rest.
"""
import os, sys, json, time
import numpy as np, torch
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
from scenarios import SCENARIOS, LAMP_KEYS
from agents import make_day
from transport import transport_days
from flow_faces import faces_from_centred
from gpu_room import build
KS = [0.41, 1.14, 2.62, 5.9, 8.4, 20.8]; DEP = 0.24 + 0.63

room = sys.argv[1]; seeds = [int(x) for x in sys.argv[sys.argv.index('--seeds') + 1].split(',')] if '--seeds' in sys.argv else list(range(1, 11))
B = json.load(open(os.path.join(ROOT, 'results', 'badge_multi_var.json')))
conds = [dict(lamp=None, layout=None, level='off', output=0.0)]; fields = []
for layout in ('T60', 'down'):
    for lamp in LAMP_KEYS:
        key = f'{room}__{layout}__{lamp}'; r = B[key]; m = r['meta']
        F = np.load(os.path.join(ROOT, 'cache', f'fields_{key}.npz'))['vols'].sum(0)                    # full-output fluence rate [nx, ny, nz]
        worst = max(r['skin_h']['worst_mj']['max'] / m['icnirp'][0], r['eye_worst']['worst_mj']['max'] / m['icnirp'][1])
        for name, out in (('check_icnirp', min(1, 1 / r['check_icnirp'])), ('safe_icnirp', min(1, 1 / worst)), ('check_acgih', min(1, 1 / r['check_acgih'])), ('full', 1.0)):
            conds.append(dict(lamp=lamp, layout=layout, level=name, output=float(out), check_icnirp=r['check_icnirp'], check_acgih=r['check_acgih'],
                              power_mw=m['power_mw'], room_mean_fluence=float(F.mean() * out)))
            fields.append((F * out).astype(np.float32))
vols = np.stack([np.zeros_like(fields[0])] + fields)                                                   # one field per condition
scn = SCENARIOS[{'office': 'office_4L_T60', 'classroom': 'classroom_4L_T60', 'waiting': 'waiting_2L_T60'}[room]]
g = np.load(os.path.join(ROOT, 'cache', f'gpuflow_{room}_diff_of.npz')); bx = build(room, 'diff', float(g['dx']))[0]
flow = dict(D=1.57e-5 + g['nut'] / float(g['sct']), outlet=tuple(g['outlet']), dx=float(g['dx']), faces=faces_from_centred(room, 'diff', g['U'], float(g['dx']), bx)[0])
out = os.path.join(ROOT, 'results', f'effect_lamps_{room}.json')
res = json.load(open(out)) if os.path.exists(out) else dict(ks=KS, conditions=conds, seeds={})
todo = [s for s in seeds if str(s) not in res['seeds']]
if todo:
    days = [make_day(scn, s) for s in todo]; t0 = time.time()
    inhs, airs = transport_days(scn, vols, None, days, KS, DEP, flow, seed=1000 + todo[0])
    for s, inh in zip(todo, inhs): res['seeds'][str(s)] = dict(inhaled=inh.sum(-1).tolist())
    json.dump(res, open(out, 'w')); print(f"effect_lamps {room}: {len(todo)} days, {len(conds)} conditions in {time.time() - t0:.0f} s", flush=True)
M = np.array([s['inhaled'] for s in res['seeds'].values()]); cut = 100 * (1 - M / M[:, :, :1]); k = KS.index(2.62)       # [days, K, C]
print(f"{room}, SARS-CoV-2 (k 2.62), mean of {len(M)} days: cut in inhaled dose at each lamp's own outputs")
print(f"  {'mounting':8s} {'lamp':16s} {'mW':>5s} | ICNIRP check: output, cut | nobody over ICNIRP: output, cut | ACGIH check: output, cut | full: cut")
for i in range(1, len(conds), 4):
    c = conds[i:i + 4]; v = cut[:, k, i:i + 4].mean(0)
    print(f"  {c[0]['layout']:8s} {c[0]['lamp']:16s} {c[0]['power_mw']:5.0f} | {100 * c[0]['output']:4.0f}% {v[0]:3.0f}% | {100 * c[1]['output']:4.0f}% {v[1]:3.0f}% | {100 * c[2]['output']:4.0f}% {v[2]:3.0f}% | {v[3]:3.0f}%")
