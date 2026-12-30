"""The same day and the same lamps under three air models: does the choice of air model change the disinfection result?

py compare_air.py ROOM [seed]         ROOM: office | classroom | waiting
Air models:
  stand-in   body plumes over the seats + uniform random mixing 0.02 m2/s, ventilation as a uniform removal rate
  CFD k-eps  the room case at iteration 3000 (standard k-epsilon; the October notes found it over-mixes)
  CFD buoy   the same case at its last iteration (buoyancy-corrected k-epsilon; not tightly converged)
In the CFD runs the particles ride the computed air and leave through the ceiling return; deposition and natural
decay (0.87 per hour) stay as a uniform rate. Lamps: none, full output, and the fixed level that passes the room check.
Reported: inhaled infectious dose summed over the healthy people, and the cut against no lamps, for each k.
"""
import os, sys, re, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import torch
from scenarios import SCENARIOS
from agents import make_day
from control import static_level
from transport import transport
from flow import load_flow

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
_pos = [a for a in sys.argv[1:] if not a.startswith('--')]
ROOM = _pos[0]; SEED = int(_pos[1]) if len(_pos) > 1 else 1
KEY = {'office': 'office_4L_T60', 'classroom': 'classroom_4L_T60', 'waiting': 'waiting_2L_T60'}[ROOM]
CASE = f"C:/Users/dreth/OpenFOAM_cases/abm_{ROOM}_mix"
KS = [2.62, 8.4, 12.4]; DEP = 0.24 + 0.63
scn = SCENARIOS[KEY]; f = np.load(os.path.join(ROOT, 'cache', f'fields_{KEY}.npz')); vols = f['vols']
day = make_day(scn, SEED); T = day['present'].shape[0]; L = len(vols)
s0, _ = static_level(f)
S = np.zeros((3, T, L), np.float32); S[1] = 1.0; S[2] = s0                    # none, full, fixed room-check level
ox, oy = round(scn['LX'] / 2, 1), round(3 * scn['LY'] / 4, 1); outlet = (ox - 0.3, oy - 0.3, ox + 0.3, oy + 0.3)
times = sorted(int(d) for d in os.listdir(CASE) if re.fullmatch(r"\d+", d) and d != '0')
models = [('stand-in (plumes + 0.02 m2/s)', None, scn['vent_ach'] + DEP)]
for label, t in (('CFD k-epsilon', 3000), ('CFD buoyancy-corrected', times[-1])):
    if t in times:
        _, U, nut, _T = load_flow(CASE, t)
        models.append((f'{label}, iteration {t}', dict(U=U, D=1.57e-5 + nut / 0.7, outlet=outlet), DEP))
gp = os.path.join(ROOT, 'cache', f'gpuflow_{ROOM}_mix.npz')
if os.path.exists(gp):                                                        # the GPU time-stepping solver (cfd/gpu_room.py)
    g = np.load(gp); Dg = 1.57e-5 + g['nut'] / 0.7
    models.append(('GPU solver, time-mean air', dict(U=g['U'], D=Dg, outlet=tuple(g['outlet'])), DEP))
    models.append(('GPU solver, moving air replayed', dict(U=g['U'], D=Dg, outlet=tuple(g['outlet']), U_seq=g['U_seq']), DEP))
if '--gpu-only' in sys.argv:
    models = [m for m in models if m[0].startswith('GPU')]
res = {}
print(f"{KEY}, seed {SEED}: fixed room-check level {100 * s0:.0f}% of full; {int(day['infector'].sum())} infector(s), {day['present'].shape[1]} people")
for name, flow, lam in models:
    t0 = time.time()
    inh, air = transport(scn, vols, S, day, KS, lam, seed=SEED, flow=flow)     # inh [K, C, J]
    tot = inh.sum(-1)                                                          # [K, C]
    res[name] = dict(inhaled=tot.tolist(), air_mean=air.mean(-1).tolist())
    print(f"  {name:38s} ({time.time() - t0:.0f} s): inhaled quanta per quantum/h emitted, no lamps {tot[1, 0]:.4f}; "
          + '; '.join(f"k {k}: cut at full {100 * (1 - tot[i, 1] / tot[i, 0]):.0f}%, at the fixed level {100 * (1 - tot[i, 2] / tot[i, 0]):.0f}%" for i, k in enumerate(KS)), flush=True)
out = os.path.join(ROOT, 'results', f'compare_air_{ROOM}_s{SEED}.json')
old = json.load(open(out)) if os.path.exists(out) else {}
old.update(res); json.dump(old, open(out, 'w'), indent=1)
