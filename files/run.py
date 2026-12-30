"""Run scenarios end to end: people -> controllers -> aerosol particles. One job at a time, below-normal priority.

py run.py KEY[:seed[:D_eddy]] ...      results/<key>_s<seed>_D<d>.npz
"""
import ctypes, os, sys, time
import numpy as np

ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)   # below normal
os.environ.setdefault('OMP_NUM_THREADS', '6')
import torch
torch.set_num_threads(6)
from scenarios import SCENARIOS
from agents import make_day
from control import run_controllers, CONTROLLERS, CNAMES, METRICS
from transport import transport, well_mixed

HERE = os.path.dirname(os.path.abspath(__file__))
KS = [2.62, 8.4, 12.4]          # cm2/mJ: SARS-CoV-2 aerosol (Kitagawa), Illuminate's coronavirus figure, HCoV-OC43 (Welch 2022)
DEP_DECAY_H = 0.24 + 0.63       # deposition + natural decay, per hour (Buonanno 2020 values)


def one(key, seed=1, D=0.02):
    out_path = os.path.join(HERE, 'results', f'{key}_s{seed}_D{D:g}.npz')
    if os.path.exists(out_path):
        print('have', out_path); return
    scn = SCENARIOS[key]
    fields = np.load(os.path.join(HERE, 'cache', f'fields_{key}.npz'))
    day = make_day(scn, seed)
    cpath = os.path.join(HERE, 'cache', f'ctrl_{key}_s{seed}.npz')
    t0 = time.time()
    if os.path.exists(cpath):
        z = np.load(cpath, allow_pickle=True); ctl = {k: z[k] for k in z.files if not k.startswith('led_')}
        led = {k[4:]: z[k] for k in z.files if k.startswith('led_')}
    else:
        ctl, led = run_controllers(scn, fields, day, seed)
        np.savez_compressed(cpath, **ctl, **{'led_' + k: v for k, v in led.items()})
    t1 = time.time()
    lam0 = scn['vent_ach'] + DEP_DECAY_H
    assert torch.cuda.is_available()
    inh, air = transport(scn, fields['vols'], ctl['S'], day, KS, lam0, D_eddy=D, seed=seed)
    t2 = time.time()
    wm_inh, wm_air = well_mixed(ctl['S'], ctl['V'], day, KS, lam0, scn['LX'] * scn['LY'] * scn['LZ'])
    np.savez_compressed(out_path, inh=inh, air=air, wm_inh=wm_inh, wm_air=wm_air, lam0=lam0, ks=np.array(KS),
                        infector=day['infector'], label=day['label'], cnames=np.array(CNAMES), metrics=np.array(METRICS),
                        **{k: v for k, v in ctl.items() if k != 'S'}, S_min=ctl['S'].reshape(len(CNAMES), -1, 60, ctl['S'].shape[2]).mean(2),
                        **{'led_' + k: v for k, v in led.items()})
    print(f'{key} seed {seed} D {D}: control {t1 - t0:.0f} s, particles {t2 - t1:.0f} s, peak VRAM {torch.cuda.max_memory_allocated() / 2**20:.0f} MiB', flush=True)


if __name__ == '__main__':
    os.makedirs(os.path.join(HERE, 'results'), exist_ok=True)
    for a in sys.argv[1:]:
        p = a.split(':')
        one(p[0], int(p[1]) if len(p) > 1 else 1, float(p[2]) if len(p) > 2 else 0.02)
