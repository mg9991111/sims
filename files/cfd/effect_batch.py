"""Disinfection effect across pathogens, lamp levels, days and air fields.

py effect_batch.py ROOM VENT [TAG] --seeds 1,2,3 [--replay] [--teacher] [--standin] [--faces]
  --faces    use the corrected particle step (transport.flow_step_faces); results get the suffix _faces
  ROOM office | classroom | waiting; VENT mix | disp; TAG suffix of the air file cache/gpuflow_<room>_<vent><tag>.npz
  --replay   replay the recorded moving air instead of the time-mean field (needs U_seq in the file)
  --teacher  classroom only: the teacher is the infectious person instead of a pupil
  --standin  use the stand-in air model (plumes + 0.02 m2/s, ventilation as a uniform loss) instead of a CFD field
One standard day per seed (agents.make_day). Clear lamps in the corners at tilt 60 (the *_T60 fields).
Lamp levels: 0, the level that passes the ICNIRP room check, 0.25, 0.40, 0.70, 1.00 of full output.
Susceptibility constants k (cm2/mJ, natural-log base, 222 nm, airborne) from the guv-calcs table: see PATHOGENS.
Output: results/effect_<room>_<vent><tag>[_replay][_teacher].json with, per seed, the inhaled dose summed over
healthy people [k, level] per quantum/h emitted, and the room-average airborne quanta [k, level].
"""
import os, sys, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scenarios import SCENARIOS
from agents import make_day
from control import static_level
from transport import transport

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
PATHOGENS = [  # (label, k, source as listed in guv-calcs "UVC Inactivation Constants.csv")
    ('MS2 phage in simulated saliva', 0.41, 'Ratliff, ICFUST talk'),
    ('E. coli', 1.14, 'Xia et al. 2022'),
    ('Influenza A H1N1', 1.80, 'Welch et al. 2018'),
    ('Murine norovirus', 2.36, 'Buonanno et al. 2024'),
    ('SARS-CoV-2', 2.62, 'Kitagawa, ICFUST talk'),
    ('Human coronavirus 229E', 4.11, 'Buonanno et al. 2020'),
    ('Human coronavirus OC43', 5.90, 'Buonanno et al. 2020'),
    ('S. epidermidis', 6.30, 'Zhang and Lai 2022'),
    ('Coronavirus (Illuminate default)', 8.40, 'OSLUV Illuminate'),
    ('Human coronavirus OC43', 12.40, 'Welch et al. 2022'),
    ('Influenza A H1N1', 20.06, 'Buonanno et al. 2024'),
    ('S. aureus', 20.80, 'Eadie et al. 2022'),
]
KS = [p[1] for p in PATHOGENS]; DEP = 0.24 + 0.63


def main():
    pos = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith('--') and sys.argv[i - 1] != '--seeds']
    room, vent = pos[0], pos[1]; tag = pos[2] if len(pos) > 2 else ''
    seeds = [int(x) for x in sys.argv[sys.argv.index('--seeds') + 1].split(',')] if '--seeds' in sys.argv else [1]
    replay, teacher, standin = '--replay' in sys.argv, '--teacher' in sys.argv, '--standin' in sys.argv
    key = {'office': 'office_4L_T60', 'classroom': 'classroom_4L_T60', 'waiting': 'waiting_2L_T60'}[room]
    scn = SCENARIOS[key]; f = np.load(os.path.join(ROOT, 'cache', f'fields_{key}.npz')); vols = f['vols']
    s0, _ = static_level(f); levels = [0.0, float(s0), 0.25, 0.40, 0.70, 1.00]
    if standin:
        flow, lam, name = None, scn['vent_ach'] + DEP, f'effect_{room}_standin'
    else:
        g = np.load(os.path.join(ROOT, 'cache', f'gpuflow_{room}_{vent}{tag}.npz'))
        sct = float(g['sct']) if 'sct' in g.files else 0.7                   # FDS fields carry FDS's own turbulent Schmidt number (0.5)
        flow = dict(U=g['U'], D=1.57e-5 + g['nut'] / sct, outlet=tuple(g['outlet']), dx=float(g['dx']) if 'dx' in g.files else 0.1)
        if replay: flow['U_seq'] = g['U_seq']
        lam, name = DEP, f"effect_{room}_{vent}{tag}{'_replay' if replay else ''}"
        if '--faces' in sys.argv:                                            # corrected particle step (tracer test, 12-13)
            import torch
            from flow_faces import faces_from_centred
            from gpu_room import build
            bx = build(room, vent, flow['dx'])[0]; name += '_faces'
            if replay:
                seq = torch.tensor(flow.pop('U_seq'), device='cuda')
                flow['faces_at'] = lambda t: faces_from_centred(room, vent, seq[t % len(seq)], flow['dx'], bx)[0]
            elif 'uf' in g.files: flow['faces'] = (g['uf'], g['vf'], g['wf'])
            else: flow['faces'] = faces_from_centred(room, vent, g['U'], flow['dx'], bx)[0]
    name += '_teacher' if teacher else ''
    out = os.path.join(ROOT, 'results', name + '.json')
    res = json.load(open(out)) if os.path.exists(out) else dict(levels=levels, ks=KS, pathogens=PATHOGENS, seeds={})
    if '--batch' in sys.argv:                                               # all the days at once (transport.transport_days)
        from transport import transport_days
        assert flow is not None and flow.get('faces') is not None, '--batch needs --faces and a time-mean field'
        todo = [s for s in seeds if str(s) not in res['seeds']]; days = [make_day(scn, s) for s in todo]
        for day in days:
            if teacher:
                inf = np.zeros(len(day['label']), bool); inf[list(day['label']).index('teacher')] = True; day['infector'] = inf
        T = days[0]['present'].shape[0]; S = np.zeros((len(levels), T, len(vols)), np.float32)
        for i, lv in enumerate(levels): S[i] = lv
        t0 = time.time(); inhs, airs = transport_days(scn, vols, S, days, KS, lam, flow, seed=todo[0])
        for seed, day, inh, air in zip(todo, days, inhs, airs):
            tot = inh.sum(-1)
            res['seeds'][str(seed)] = dict(inhaled=tot.tolist(), air=air.tolist(), worst_person=inh.max(-1).tolist(),
                                           infectors=int(day['infector'].sum()), people=int(len(day['label'])))
        json.dump(res, open(out, 'w'))
        M = np.array([res['seeds'][str(s)]['inhaled'] for s in todo]); cut = 100 * (1 - M / M[:, :, :1])       # [days, K, C]
        print(f"{name}: {len(todo)} days in {time.time() - t0:.0f} s. Cut in inhaled dose, mean of days (range), room-check level ({100 * s0:.0f}%) / 40% / full:")
        for i, k in enumerate(KS):
            if k in (0.41, 2.62, 8.4, 20.8):
                print(f"   k {k:5.2f}: " + ' / '.join(f"{cut[:, i, c].mean():.0f} ({cut[:, i, c].min():.0f}-{cut[:, i, c].max():.0f})" for c in (1, 3, 5)), flush=True)
        return
    for seed in seeds:
        if str(seed) in res['seeds']: continue
        day = make_day(scn, seed); T = day['present'].shape[0]
        if teacher:
            inf = np.zeros(len(day['label']), bool); inf[list(day['label']).index('teacher')] = True; day['infector'] = inf
        S = np.zeros((len(levels), T, len(vols)), np.float32)
        for i, lv in enumerate(levels): S[i] = lv
        t0 = time.time(); inh, air = transport(scn, vols, S, day, KS, lam, seed=seed, flow=flow)
        tot = inh.sum(-1)                                                    # [K, C]
        res['seeds'][str(seed)] = dict(inhaled=tot.tolist(), air=air.mean(-1).tolist(), worst_person=inh.max(-1).tolist(),
                                       infectors=int(day['infector'].sum()), people=int(len(day['label'])))
        json.dump(res, open(out, 'w'))
        cut = 100 * (1 - tot[:, 1:] / tot[:, :1])
        print(f"{name} seed {seed} ({time.time() - t0:.0f} s): no-lamp inhaled {tot[0, 0]:.4f}; cut at full: " +
              ', '.join(f"k {k:g} {cut[i, -1]:.0f}%" for i, k in enumerate(KS) if k in (0.41, 2.62, 8.4, 20.8)) +
              f"; at the room-check level ({100 * s0:.0f}%): k 8.4 {cut[KS.index(8.4), 0]:.0f}%", flush=True)


if __name__ == '__main__':
    main()
