"""The range-only rule with sensors that miss people, one sensor per lamp against two, with and without a hold time.

Sensor model: a moving person (over 0.3 m/s) is always detected. A still person is detected in bursts: detected for an
exponential time of mean ON_S, then missed for an exponential time of mean OFF_S, independently for every sensor and
person. A lamp's reading is the nearest person any of its sensors detects (two sensors: the nearer of the two).
Hold: a reading may only move farther away after HOLD seconds without anything nearer (the controller uses the
nearest reading of the last HOLD seconds).

py range_redundancy.py KEY [seed]
"""
import os, sys, time
import numpy as np
from scenarios import SCENARIOS, ICNIRP_MJ
from agents import make_day
from control import sample, B_UJ
import seatmap as sm

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = [  # (label, sensors per lamp, on_s, off_s, hold_s)
    ('perfect sensor', 1, None, None, 0),
    ('1 sensor, still people seen 20% of the time, no hold', 1, 10, 40, 0),
    ('2 sensors, seen 20%, no hold', 2, 10, 40, 0),
    ('1 sensor, seen 20%, hold 5 min', 1, 10, 40, 300),
    ('2 sensors, seen 20%, hold 5 min', 2, 10, 40, 300),
    ('1 sensor, seen 75%, hold 1 min', 1, 60, 20, 60),
    ('2 sensors, seen 75%, hold 1 min', 2, 60, 20, 60),
]


def detect_mask(still, on_s, off_s, rng):
    """[T,J] True where a sensor detects the person (still people in bursts, movers always)."""
    T, J = still.shape; out = np.ones((T, J), bool); state = rng.random(J) < on_s / (on_s + off_s); u = rng.random((T, J))
    for t in range(T):
        state = np.where(state, u[t] > 1.0 / on_s, u[t] < 1.0 / off_s); out[t] = state
    return out | ~still


def main(key, seed=1):
    scn = SCENARIOS[key]; vols = np.load(os.path.join(HERE, 'cache', f'fields_{key}.npz'))['vols'].astype(np.float32)
    L = len(vols); V = vols.reshape(L, -1).mean(1).astype(np.float64); g = sm.build(scn, vols); day = make_day(scn, seed)
    xy, present = day['xy'], day['present']; T, J = present.shape; anyone = present.any(1)
    E = sample(vols, xy, day['z']).transpose(1, 0, 2) * present[:, None, :]
    sl, vis = sm.lamp_geom(scn, xy[..., 0], xy[..., 1], day['z'] - 0.5)                    # [T,J,L]
    v = np.zeros((T, J), np.float32); v[1:] = np.hypot(*(xy[1:] - xy[:-1]).transpose(2, 0, 1)); still = v <= 0.3
    rng = np.random.default_rng(31337 + seed); dummy = np.full((T, L), sm.RANGE_M); occ = np.ones(T, bool)
    print(f"\n{key} seed {seed}: full-output room mean {V.sum():.2f} uW/cm2, {J} people")
    print(f"{'sensor case':52s} {'F_occ':>6s} | worst person % of limit | people over | person-time undetected by every sensor of the nearest lamp")
    for label, n, on_s, off_s, hold in CASES:
        t0 = time.time(); r = np.full((T, L), sm.RANGE_M); seen_any = np.zeros((T, J), bool)
        for l in range(L):
            det_l = np.zeros((T, J), bool)
            for _ in range(n):
                det = np.ones((T, J), bool) if on_s is None else detect_mask(still, on_s, off_s, rng)
                det_l |= det
            d = np.where(vis[..., l] & present & det_l, sl[..., l], np.inf).min(1)
            r[:, l] = np.where(np.isfinite(d), np.floor(d / sm.GATE) * sm.GATE, sm.RANGE_M)
            seen_any |= det_l & vis[..., l]
        r = np.roll(r, 1, 0); r[0] = sm.RANGE_M
        if hold:
            rr = r.copy()
            for k in range(1, hold + 1): rr[k:] = np.minimum(rr[k:], r[:-k])
            r = rr
        S, led, _ = sm.run('range_only', g, r, dummy, occ, V)
        dose = np.einsum('tl,tlj->j', S.astype(np.float64), E.astype(np.float64)) / B_UJ * 100
        miss = float((present & ~seen_any).sum() / max(1, present.sum()))
        print(f"{label:52s} {(S.astype(np.float64) @ V)[anyone].mean():6.3f} | {dose.max():5.0f} ({day['label'][int(dose.argmax())]}) | {int((dose > 100.1).sum()):2d} | "
              f"{100 * miss:.0f}%   ({time.time() - t0:.0f} s)", flush=True)


if __name__ == '__main__':
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1)
