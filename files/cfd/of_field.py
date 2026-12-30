"""OpenFOAM room case -> air field file for the particle code.

py of_field.py ROOM VENT [CASE_SUFFIX] [TAG]     defaults _rng and _of
  reads C:/Users/dreth/OpenFOAM_cases/abm_<room>_<vent><CASE_SUFFIX> at its last iteration and writes
  cache/gpuflow_<room>_<vent><TAG>.npz (U [nz,ny,nx,3], nut, T, outlet, dx, sct) as cfd/effect_batch.py reads it.
From 2026-12-13 OpenFOAM (buoyantSimpleFoam, RNG k-epsilon) is the air model of record; the PyTorch solver in
gpu_flow.py is kept for reference only. Turbulent Schmidt number 0.7 for the particles.
"""
import os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
from flow import load_flow
from fds_case import layout

room, vent = sys.argv[1], sys.argv[2]; suf = sys.argv[3] if len(sys.argv) > 3 else '_rng'; tag = sys.argv[4] if len(sys.argv) > 4 else '_of'
case = f"C:/Users/dreth/OpenFOAM_cases/abm_{room}_{vent}{suf}"
t, U, nut, T = load_flow(case); L = layout(room, vent); nz = U.shape[0]
log = open(f"{case}/log.run", errors='replace').read()
res = {f: float(x) for f, x in re.findall(r"Solving for (\w+), Initial residual = ([\d.e+-]+)", log[-6000:])}
conv = 'SIMPLE solution converged' in log
model = re.search(r"model (\w+);", open(f"{case}/constant/turbulenceProperties").read()).group(1)
sp = np.linalg.norm(U, axis=-1); D = 1.57e-5 + nut / 0.7
app = re.search(r"application (\w+);", open(f"{case}/system/controlDict").read()).group(1)
if app == 'buoyantPimpleFoam': print(f"{room} {vent}: time-stepping run, time mean written at {t} s, {model}")
else: print(f"{room} {vent}: iteration {t} ({'converged' if conv else 'stopped at the iteration cap'}), {model}; last residuals " + ', '.join(f"{k} {v:.1e}" for k, v in res.items()))
ox0, oy0, ox1, oy1 = L['outlet']; o = (slice(round(oy0 / 0.1), round(oy1 / 0.1)), slice(round(ox0 / 0.1), round(ox1 / 0.1)))
wo = np.clip(U[-1][o][..., 2], 0, None); Tout = float((T[-1][o] * wo).sum() / wo.sum()) - 273.15; gain = 1.18 * L['Q'] * 1005 * (297.5 - 291.15)
print(f"   heat balance: {1.18 * L['Q'] * 1005 * (Tout - 18):.0f} W leaves with the exhaust at {Tout:.2f} C, {gain:.0f} W put in")
print(f"   speed mean {sp.mean():.3f} m/s, occupied zone {sp[1:18].mean():.3f}; under 0.05 m/s {100 * (sp[1:18] < 0.05).mean():.0f}%; diffusivity mean {D.mean():.4f}, median {np.median(D):.4f} m2/s")
print('   mean temperature by height, C: ' + ', '.join(f"{(k + 0.5) / 10:.2f} m {T[k].mean() - 273.15:.1f}" for k in (0, 5, 10, 15, 20, nz - 1)) + f"; room mean {T.mean() - 273.15:.2f}")
np.savez_compressed(os.path.join(ROOT, 'cache', f'gpuflow_{room}_{vent}{tag}.npz'), U=U.astype(np.float32), nut=nut.astype(np.float32), T=T.astype(np.float32),
                    outlet=np.array(L['outlet']), dx=0.1, sct=0.7, iteration=int(t), source=f'OpenFOAM v2606 {app} {model}')
