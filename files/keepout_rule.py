"""The simplest rule: no seat map, no dose ledger. Each lamp has a keep-out circle of radius R in x/y.
A lamp runs at its 'clear' level while nobody is inside its circle and drops to its 'occupied' level while somebody is.

Levels are set once, so that the dose RATE at every point a person could be (standing or seated head height) never
exceeds limit / 8 h: with a circle empty, people can only be outside it; with it occupied, anywhere in it too.
One linear program per combination of occupied circles. Any path through the room then stays under the 8 h limit.

Sensor as modelled: a lamp knows whether anyone is within R + 0.3 m of it in x/y, one second late (an LD2450 gives
x/y; assumes the nearest person is always among its three targets). Lamps go to full when the room has been empty 60 s.

py keepout_rule.py KEY [seed]
"""
import itertools, os, sys
import numpy as np
from scipy.optimize import linprog
from scenarios import SCENARIOS, ICNIRP_MJ, DAY_S, STAND_Z, SEAT_Z
from agents import make_day
from control import sample, head_metrics, B_UJ
from seatmap import pareto

HERE = os.path.dirname(os.path.abspath(__file__))


def main(key, seed=1):
    scn = SCENARIOS[key]; vols = np.load(os.path.join(HERE, 'cache', f'fields_{key}.npz'))['vols'].astype(np.float32)
    L = len(vols); day = make_day(scn, seed); xy, present = day['xy'], day['present']; T, J = present.shape
    anyone = present.any(1); V = vols.reshape(L, -1).mean(1).astype(np.float64)
    E = head_metrics(scn, vols, xy, day['z'], day['gaze'], present)[:2].astype(np.float64)
    gx = np.arange(0.15, scn['LX'] - 0.1, 0.2); gy = np.arange(0.15, scn['LY'] - 0.1, 0.2)
    X, Y = [a.ravel().astype(np.float32) for a in np.meshgrid(gx, gy, indexing='ij')]; P = len(X); g = np.stack([X, Y], 1)
    A = np.concatenate([sample(vols, g, np.full(P, STAND_Z, np.float32)).T, sample(vols, g, np.full(P, SEAT_Z, np.float32)).T]).astype(np.float64)
    lx = np.array([l['x'] for l in scn['lamps']]); ly = np.array([l['y'] for l in scn['lamps']])
    dh = np.tile(np.hypot(X[:, None] - lx, Y[:, None] - ly), (2, 1))                       # [2P,L]
    dpp = np.hypot(xy[:, :, 0, None] - lx, xy[:, :, 1, None] - ly)                         # [T,J,L]
    b = B_UJ / DAY_S
    c = np.concatenate([[0], np.cumsum(anyone.astype(np.int32))]); occ_room = (c[1:] - c[np.clip(np.arange(T) - 60, 0, None)]) > 0
    print(f"\n{key} seed {seed}: full-output room mean {V.sum():.2f} uW/cm2, {J} people, rate cap {b:.3f} uW/cm2")
    print(f"{'R m':>4s} {'F_occ':>6s} {'%full':>5s} | worst person % of ICNIRP (facing / top of head) | over | clear levels | circle occupied, share of occupied time | mean levels while occupied")
    for R in (0.0, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0):
        inz = dh < R; lev = {}
        for st in itertools.product([False, True], repeat=L):
            rows = pareto(A[~(inz & ~np.array(st)).any(1)])
            r = linprog(-V, A_ub=rows, b_ub=np.full(len(rows), b), bounds=[(0, 1)] * L, method='highs')
            lev[st] = np.clip(r.x, 0, 1)
        zo = (present[:, :, None] & (dpp < R + 0.3)).any(1); zo = np.roll(zo, 1, 0); zo[0] = False      # [T,L]
        code = zo @ (1 << np.arange(L)); table = np.zeros((1 << L, L))
        for st, s in lev.items(): table[int(np.array(st) @ (1 << np.arange(L)))] = s
        S = table[code]; S[~occ_room] = 1.0
        dose = np.einsum('tl,mtlj->mj', S, E) / 1000.0
        print(f"{R:4.1f} {(S @ V)[anyone].mean():6.3f} {100 * (S @ V)[anyone].mean() / V.sum():5.0f} | {100 * dose[0].max() / ICNIRP_MJ:5.0f} / {100 * dose[1].max() / ICNIRP_MJ:3.0f} "
              f"| {int((dose[0] > ICNIRP_MJ * 1.001).sum()):2d} | {np.round(lev[(False,) * L], 2)} | {np.round(zo[anyone].mean(0), 2)} | {np.round(S[anyone].mean(0), 2)}")


if __name__ == '__main__':
    for k in sys.argv[1:] or ['classroom_4L_T60', 'office_4L_T60', 'waiting_2L_T60']:
        main(k)
