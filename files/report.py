"""Summarise results/*.npz -> printed tables + results/summary.json.   py report.py [k_index]"""
import glob, json, os, sys
import numpy as np
from scenarios import SCENARIOS, ICNIRP_MJ

HERE = os.path.dirname(os.path.abspath(__file__))
KI = int(sys.argv[1]) if len(sys.argv) > 1 else 1
Q = 46.0   # quanta/h, SARS-CoV-2 typical emitter figure used in the July model (Mikszewski 2022)
STEPS = [0.2, 0.4, 0.7, 1.0]


def summarise(path, ki=KI):
    z = np.load(path, allow_pickle=True)
    cn = list(z['cnames']); k = float(z['ks'][ki]); lam0 = float(z['lam0'])
    sus = ~z['infector']
    inh = z['inh'][ki][:, sus]                     # [C,Jsus] quanta inhaled per (quantum/h emitted)
    I = inh.sum(1); A = z['air'][ki].mean(1)
    Vfull = float(z['V'].sum())
    rows = []
    for ci, name in enumerate(cn):
        rows.append(dict(
            name=name, F_occ=float(z['F_occ'][ci]), F_all=float(z['F_all'][ci]), pct_full=float(100 * z['F_occ'][ci] / Vfull),
            each_fluence=float(k * 3.6 * z['F_occ'][ci]),
            each_inhaled=float(lam0 * (I[0] / I[ci] - 1)), each_air=float(lam0 * (A[0] / A[ci] - 1)),
            each_wellmixed=float(lam0 * (z['wm_inh'][ki][0] / z['wm_inh'][ki][ci] - 1)),
            dose_cut_pct=float(100 * (1 - I[ci] / I[0])),
            risk_pct=float(100 * np.mean(1 - np.exp(-Q * inh[ci]))),
            max_facing_pct=float(100 * z['dose'][0, ci].max() / ICNIRP_MJ), max_skin_pct=float(100 * z['dose'][1, ci].max() / ICNIRP_MJ),
            max_eyeworst_pct=float(100 * z['dose'][2, ci].max() / ICNIRP_MJ), max_eyegaze_pct=float(100 * z['dose'][3, ci].max() / ICNIRP_MJ),
            ledger_max=float(np.max(z['led_' + name])) if 'led_' + name in z.files else None))
    s0 = float(z['s0'])
    return dict(file=os.path.basename(path), k=k, lam0=lam0, s0=s0, step=max([s for s in STEPS if s <= s0 + 1e-9], default=0.0),
                F_full=Vfull, n_people=int(len(sus)), hours_median=float(np.median(z['hours'])), hours_max=float(z['hours'].max()),
                empty_share=float(1 - z['anyone'].mean()), rows=rows)


if __name__ == '__main__':
    allr = {}
    for p in sorted(glob.glob(os.path.join(HERE, 'results', '*.npz'))):
        r = summarise(p); allr[r['file']] = r
        print(f"\n{r['file']}  k={r['k']}  base removal {r['lam0']:.2f}/h  full-output room mean {r['F_full']:.2f} uW/cm2  "
              f"static ICNIRP level {100 * r['s0']:.1f}% (lamp step that passes: {int(100 * r['step'])}%)  "
              f"people {r['n_people']}, in room median {r['hours_median']:.1f} h max {r['hours_max']:.1f} h, room empty {100 * r['empty_share']:.0f}% of day")
        print(f"{'controller':14s} {'F_occ':>6s} {'%full':>5s} | eACH: {'k*F':>5s} {'mixed':>5s} {'air':>5s} {'inhal':>5s} | {'dose cut':>8s} {'risk%':>6s} | worst person, % of ICNIRP: facing skin_h eyeW eyeGaze")
        for w in r['rows']:
            print(f"{w['name']:14s} {w['F_occ']:6.3f} {w['pct_full']:5.0f} |       {w['each_fluence']:5.1f} {w['each_wellmixed']:5.1f} {w['each_air']:5.1f} {w['each_inhaled']:5.1f} | "
                  f"{w['dose_cut_pct']:7.0f}% {w['risk_pct']:6.2f} | {w['max_facing_pct']:27.0f} {w['max_skin_pct']:6.0f} {w['max_eyeworst_pct']:4.0f} {w['max_eyegaze_pct']:7.0f}")
    json.dump(allr, open(os.path.join(HERE, 'results', 'summary.json'), 'w'), indent=1)
