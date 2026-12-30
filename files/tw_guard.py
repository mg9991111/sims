"""Time-weighted default level plus a guard that only acts when someone lingers in a hot zone.

Default level: one fixed level for all lamps, set from a SURVEY day (seed 1): the level at which the worst-off person
on that day just reaches the limit (fluence rate at the head, the strict metric). The guarded versions hold back a
reserve RHO of the limit and run at (1 - RHO) of that level.

Guard: while someone is detected in a guard zone the controller adds the worst-case dose rate there to one reserve
ledger for the room. Lamps stay at the default until the reserve (RHO x limit) is spent. After that, whenever someone
is in a guard zone the lamps drop just enough to hold the worst-case rate there to (1 - RHO) x limit / 8 h.

  tw_fixed   default level only, no guard, no reserve
  tw_range   guard = range reading (LD2410C style, 0.75 m gates) nearer than the nearest mapped seat; the worst case
             is a standing or seated person anywhere in that range gate
  tw_xy      guard = x/y position (LD2450 style, 0.2 m noise) more than 0.5 m from every mapped seat, at a spot where
             a standing head at the default level would exceed (1 - RHO) x limit / 8 h; the worst case is a standing
             head within 0.3 m of the reported spot. ASSUMES every such person is among the radar's targets.

Test days: the survey day, two fresh days (seeds 2, 3), and seed 2 with two added people who each stand for three
hours at the hottest standing point in front of lamp 0 and lamp 1.

py tw_guard.py [KEY ...]
"""
import os, sys
import numpy as np
from scipy.optimize import linprog
from scenarios import SCENARIOS, ICNIRP_MJ, DAY_S, STAND_Z
from agents import make_day
from control import sample, head_metrics, B_UJ
from seatmap import build, readings, consistent, pareto, GATE

HERE = os.path.dirname(os.path.abspath(__file__))
RHO = 0.10
CAP = B_UJ / DAY_S


def add_person(day, x, y, t0, t1, label):
    T = day['present'].shape[0]; d = dict(day)
    xy = np.zeros((T, 1, 2), np.float32); xy[:, 0] = (x, y); pres = np.zeros((T, 1), bool); pres[t0:t1] = True
    gz = np.zeros((T, 1, 2), np.float32); gz[..., 0] = 1
    d['xy'] = np.concatenate([day['xy'], xy], 1); d['z'] = np.concatenate([day['z'], np.full((T, 1), STAND_Z, np.float32)], 1)
    d['present'] = np.concatenate([day['present'], pres], 1); d['seated'] = np.concatenate([day['seated'], np.zeros((T, 1), bool)], 1)
    d['gaze'] = np.concatenate([day['gaze'], gz], 1)
    d['infector'] = np.append(day['infector'], False); d['label'] = np.append(day['label'], label)
    return d


def guard_loop(T, L, s0, V, rows_at, key_at=None):
    """rows_at(t) -> worst-case rate rows [n,L] for the guard zones occupied at t (or None).
    key_at(t): optional hashable that identifies the rows at t; the cut-back levels are then solved once per key."""
    S = np.tile(s0, (T, 1)).astype(np.float32); G = 0.0; spent_at = None; trip = 0; cut = 0; lim = (1 - RHO) * CAP; memo = {}
    for t in range(T):
        rows = rows_at(t)
        if rows is None or len(rows) == 0: continue
        trip += 1; k = key_at(t) if key_at else None
        if k is None or k not in memo:
            worst = float((rows @ s0).max()); sol = None
            if worst > lim:
                r = linprog(-V, A_ub=rows, b_ub=np.full(len(rows), lim), bounds=[(0, float(a)) for a in s0], method='highs')
                sol = np.clip(r.x, 0, s0) if r.status == 0 else np.zeros(L)
            if k is not None: memo[k] = (worst, sol)
        else:
            worst, sol = memo[k]
        if G < RHO * B_UJ:
            G += worst
            if G >= RHO * B_UJ: spent_at = t
        elif sol is not None:
            S[t] = sol; cut += 1
    return S, dict(trip=trip, cut=cut, spent_at=spent_at, G=G / B_UJ)


def run_day(scn, vols, g, day, L0, V, seats):
    L = len(vols); present = day['present']; T, J = present.shape; anyone = present.any(1)
    E = head_metrics(scn, vols, day['xy'], day['z'], day['gaze'], present)[0].astype(np.float64)       # [T,L,J]
    out = {}
    s_fixed = np.full(L, L0); s0 = np.full(L, L0 * (1 - RHO))
    out['tw_fixed'] = (np.tile(s_fixed, (T, 1)), None)
    # ---- range guard
    r, _ = readings(scn, day); cache = {}

    def rows_range(t):
        tr = r[t] < g['R_seat'] - 1e-6
        if not tr.any(): return None
        k = r[t].tobytes()
        if k not in cache:
            ok = consistent(g, r[t]); m = np.zeros(len(ok), bool)
            for l in np.flatnonzero(tr): m |= ok & g['vis'][:, l] & (g['sl'][:, l] < r[t, l] + GATE)
            cache[k] = pareto(g['A'][m])
        return cache[k]
    out['tw_range'] = guard_loop(T, L, s0, V, rows_range)
    # ---- x/y guard
    rng = np.random.default_rng(4242)
    xy_r = np.roll(day['xy'], 1, 0) + rng.normal(0, 0.2, day['xy'].shape).astype(np.float32); xy_r[0] = day['xy'][0]
    seen = np.roll(present, 1, 0); seen[0] = False
    F2 = np.zeros((T, L, J), np.float32)
    for ox, oy in ((0, 0), (0.3, 0), (-0.3, 0), (0, 0.3), (0, -0.3)):
        p = xy_r + np.array([ox, oy], np.float32)
        p[..., 0] = np.clip(p[..., 0], 0.05, scn['LX'] - 0.05); p[..., 1] = np.clip(p[..., 1], 0.05, scn['LY'] - 0.05)
        F2 = np.maximum(F2, sample(vols, p, np.full(p.shape[:2], STAND_Z, np.float32)).transpose(1, 0, 2))
    dseat = np.min([np.hypot(xy_r[..., 0] - sx, xy_r[..., 1] - sy) for sx, sy in seats], 0)
    ing = seen & (dseat > 0.5) & (np.einsum('tlj,l->tj', F2, s0) > (1 - RHO) * CAP)
    F2 = F2.astype(np.float64)
    out['tw_xy'] = guard_loop(T, L, s0, V, lambda t: F2[t][:, ing[t]].T if ing[t].any() else None)
    res = {}
    for n, (S, st) in out.items():
        dose = np.einsum('tl,tlj->j', np.asarray(S, np.float64), E) / B_UJ * 100; w = int(dose.argmax())
        res[n] = dict(F=float((np.asarray(S, np.float64) @ V)[anyone].mean()), worst=float(dose.max()), who=f"{day['label'][w]} {w}",
                      over=int((dose > 100.1).sum()), dose=dose, st=st, occ=int(anyone.sum()))
    return res


def main(key):
    scn = SCENARIOS[key]; vols = np.load(os.path.join(HERE, 'cache', f'fields_{key}.npz'))['vols'].astype(np.float32)
    L = len(vols); V = vols.reshape(L, -1).mean(1).astype(np.float64); g = build(scn, vols)
    seats = [(s['x'], s['y']) for s in scn['seats']] + ([(scn['desk']['x'], scn['desk']['y'])] if 'desk' in scn else [])
    survey = make_day(scn, 1)
    E = head_metrics(scn, vols, survey['xy'], survey['z'], survey['gaze'], survey['present'])[0].sum(1)      # [T,J] at full
    L0 = min(1.0, B_UJ / E.sum(0).max())
    # hottest standing point in front of lamps 0 and 1
    gx = np.arange(0.15, scn['LX'] - 0.1, 0.2); gy = np.arange(0.15, scn['LY'] - 0.1, 0.2)
    X, Y = [a.ravel() for a in np.meshgrid(gx, gy, indexing='ij')]; P = len(X); tot = g['A'][:P].sum(1); hot = []
    for l in scn['lamps'][:2]:
        i = int(np.argmax(np.where(np.hypot(X - l['x'], Y - l['y']) < 3.0, tot, -1))); hot.append((float(X[i]), float(Y[i]), float(tot[i])))
    d2 = make_day(scn, 2)
    stress = add_person(add_person(d2, hot[0][0], hot[0][1], 3600, 3600 + 3 * 3600, 'loiterer A (lamp 0)'),
                        hot[1][0], hot[1][1], int(4.2 * 3600), int(7.2 * 3600), 'loiterer B (lamp 1)')
    print(f"\n{key}: survey-day level {100 * L0:.0f}% of full (guarded versions run at {100 * L0 * (1 - RHO):.0f}%); full-output room mean {V.sum():.2f} uW/cm2; "
          f"nearest-seat range gate per lamp {g['R_seat']} m; hot points lamp 0 / 1: " + ' / '.join(f'({x:.1f}, {y:.1f}) {r / CAP:.1f} x cap at full' for x, y, r in hot))
    print(f"{'day':22s} {'controller':9s} {'F_occ':>6s} | worst person % of limit (who) | over | guard on, % of occupied time | reserve spent at | lamps cut, % of occupied time")
    for name, day in (('survey day (seed 1)', survey), ('fresh day (seed 2)', d2), ('fresh day (seed 3)', make_day(scn, 3)), ('seed 2 + two loiterers', stress)):
        res = run_day(scn, vols, g, day, L0, V, seats)
        for n, r in res.items():
            st = r['st']
            extra = '' if st is None else (f"{100 * st['trip'] / r['occ']:5.1f} | " + (f"{st['spent_at'] / 3600:.1f} h" if st['spent_at'] is not None else f"never ({100 * st['G'] / RHO:.0f}% used)")
                                           + f" | {100 * st['cut'] / r['occ']:.1f}")
            print(f"{name:22s} {n:9s} {r['F']:6.3f} | {r['worst']:5.0f} ({r['who']}) | {r['over']:2d} | {extra}")
            if 'loiterer' in name:
                print(f"{'':32s} loiterer A {r['dose'][-2]:.0f}%, loiterer B {r['dose'][-1]:.0f}% of limit; worst other person {r['dose'][:-2].max():.0f}%")


if __name__ == '__main__':
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    for k in sys.argv[1:] or ['classroom_4L_T60', 'office_4L_T60', 'waiting_2L_T60']:
        main(k)
