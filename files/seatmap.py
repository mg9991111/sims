"""Controllers that need no tracking radar: a seat map entered at installation plus a range-only presence sensor
on each lamp (LD2410C style: distance to the nearest target in 0.75 m gates, moving and still reported separately).

Sensor as modelled (ASSUMED perfect on still people): each lamp reports the 0.75 m gate of the nearest person's torso
within 6 m and +/-60 deg of its aim, one second late; and the same for the nearest person moving faster than 0.3 m/s.

Controllers (all per-lamp linear programs, paced over the rest of the day):
  range_only      no map. Unknown people, standing or seated, anywhere not ruled out by the lamps' readings
                  (nobody is nearer a lamp than its reading). One ledger for the room. Provable from the sensor alone.
  map_guard       map: every mapped seat holds a seated person and the mapped standing zone holds a standing person
                  whenever the room is occupied. Guard: a reading nearer than the nearest mapped point means an
                  unmapped person in that range gate, standing or seated. One ledger for the room.
                  People standing off the map beyond the guard are NOT covered (true doses are checked afterwards).
  map_guard_seat  the same, one ledger per seat (students keep their seats), one for the zone, one for the guard.
  map_motion      map_guard, plus: while a lamp reports a moving target, a standing person may be anywhere not
                  ruled out by the moving-target readings.

py seatmap.py KEY [seed] [--air]   -> results_seatmap/<key>_s<seed>.npz + printed table (--air adds the aerosol run)
"""
import os, sys, time
import numpy as np
from scipy.optimize import linprog
from scenarios import SCENARIOS, ICNIRP_MJ, STAND_Z, SEAT_Z
from agents import make_day
from control import sample, head_metrics, B_UJ, CNAMES

HERE = os.path.dirname(os.path.abspath(__file__))
GATE, RANGE_M, FOV = 0.75, 6.0, np.radians(60)
NAMES = ['range_only', 'map_guard', 'map_keepout', 'map_keepout_motion']


def pareto(A):
    """Rows not dominated componentwise by another row (dominated rows are redundant under one shared budget)."""
    if len(A) == 0: return A
    A = A[np.argsort(-A.sum(1))]; keep = [A[0]]
    for a in A[1:]:
        if not (np.asarray(keep) >= a - 1e-9).all(1).any(): keep.append(a)
    return np.asarray(keep)


def lamp_geom(scn, x, y, zt):
    """slant distance to a torso point and whether it is inside each lamp's sensor view -> [N,L], [N,L]"""
    sl, vis = [], []
    for l in scn['lamps']:
        ax, ay, az = l['aimx'] - l['x'], l['aimy'] - l['y'], l['aimz'] - l['z']
        head0, pitch = np.arctan2(ay, ax), np.arcsin(az / np.sqrt(ax * ax + ay * ay + az * az))
        dx, dy, dz = x - l['x'], y - l['y'], zt - l['z']
        d = np.sqrt(dx * dx + dy * dy + dz * dz)
        el = np.arcsin(dz / np.maximum(d, 1e-6)) - pitch
        daz = (np.arctan2(dy, dx) - head0 + np.pi) % (2 * np.pi) - np.pi
        sl.append(d); vis.append((d <= RANGE_M) & (np.abs(daz) <= FOV) & (np.abs(el) <= FOV))
    return np.stack(sl, -1), np.stack(vis, -1)


def readings(scn, day):
    """-> r [T,L] gate of the nearest person, rm [T,L] gate of the nearest moving person (RANGE_M if none), 1 s late"""
    xy, zh, present = day['xy'], day['z'], day['present']; T, J = present.shape
    sl, vis = lamp_geom(scn, xy[..., 0], xy[..., 1], zh - 0.5)                    # [T,J,L]
    v = np.zeros((T, J), np.float32); v[1:] = np.hypot(*(xy[1:] - xy[:-1]).transpose(2, 0, 1))
    out = []
    for m in (present, present & (v > 0.3)):
        d = np.where(vis & m[:, :, None], sl, np.inf).min(1)                      # [T,L]
        g = np.where(np.isfinite(d), np.floor(d / GATE) * GATE, RANGE_M)
        g = np.roll(g, 1, 0); g[0] = RANGE_M; out.append(np.minimum(g, RANGE_M))
    return out[0], out[1]


def build(scn, vols):
    L = len(vols); lz = scn['lamps'][0]['z']
    gx = np.arange(0.15, scn['LX'] - 0.1, 0.2); gy = np.arange(0.15, scn['LY'] - 0.1, 0.2)
    X, Y = [a.ravel().astype(np.float32) for a in np.meshgrid(gx, gy, indexing='ij')]
    P = len(X); xy = np.stack([X, Y], 1)
    A = np.concatenate([sample(vols, xy, np.full(P, STAND_Z, np.float32)).T, sample(vols, xy, np.full(P, SEAT_Z, np.float32)).T])
    stand = np.arange(2 * P) < P
    sl, vis = lamp_geom(scn, np.tile(X, 2), np.tile(Y, 2), np.where(stand, STAND_Z, SEAT_Z) - 0.5)
    g = dict(A=A.astype(np.float64), sl=sl, vis=vis, stand=stand, L=L)
    # ---- the map: seats (seated), standing zones
    seats = [(s['x'], s['y']) for s in scn['seats']] + ([(scn['desk']['x'], scn['desk']['y'])] if 'desk' in scn else [])
    off = np.array([(0, 0), (0.3, 0), (-0.3, 0), (0, 0.3), (0, -0.3)], np.float32)
    g['seat_rows'] = [sample(vols, np.clip(np.array(s, np.float32) + off, 0.05, [scn['LX'] - 0.05, scn['LY'] - 0.05]).astype(np.float32),
                             np.full(5, SEAT_Z, np.float32)).T.astype(np.float64) for s in seats]
    zones = [scn['teacher_zone']] if 'teacher_zone' in scn else [(s['x'] - .5, s['x'] + .5, s['y'] - .5, s['y'] + .5) for s in scn.get('spots', [])]
    zm = np.zeros(P, bool)
    for x0, x1, y0, y1 in zones: zm |= (X >= x0 - 0.3) & (X <= x1 + 0.3) & (Y >= y0 - 0.3) & (Y <= y1 + 0.3)
    g['zone_rows'] = pareto(g['A'][:P][zm])
    near = [lamp_geom(scn, np.array([s[0] for s in seats]), np.array([s[1] for s in seats]), SEAT_Z - 0.5)[0].min(0)]
    g['R_seat'] = np.floor(near[0] / GATE) * GATE                                # gate of the nearest mapped seat, per lamp
    if zm.any(): near.append(sl[:P][zm].min(0))
    g['R_g'] = np.floor(np.min(near, 0) / GATE) * GATE                           # gate of the nearest mapped point, per lamp
    # keep-out version: the standing zone only counts beyond the nearest-seat gate; nearer than that is the guard's job
    far = (~vis[:P][zm] | (sl[:P][zm] >= g['R_seat'] - 1e-6)).all(1)
    g['zone_rows_keep'] = pareto(g['A'][:P][zm][far])
    return g


def consistent(g, r):
    """points where an unseen person could be, given that nobody visible is nearer lamp l than r[l]"""
    return (~g['vis'] | (g['sl'] >= np.asarray(r) - 1e-6)).all(1)


def rows_for(name, g, r, rm, occ):
    """-> list of (ledger id, rows [n,L])"""
    if name == 'range_only':
        a = pareto(g['A'][consistent(g, r)]); return [(0, a)] if len(a) else []
    if not occ: return []
    keep = name.startswith('map_keepout')
    trip = np.asarray(r) < (g['R_seat'] if keep else g['R_g']) - 1e-6; guard = np.zeros((0, g['L']))
    if trip.any():
        ok = consistent(g, r); m = np.zeros(len(ok), bool)
        for l in np.flatnonzero(trip): m |= ok & g['vis'][:, l] & (g['sl'][:, l] < r[l] + GATE)
        guard = g['A'][m]
    if name == 'map_guard_seat':
        out = [(i, a) for i, a in enumerate(g['seat_rows'])]; n = len(out)
        if len(g['zone_rows']): out.append((n, g['zone_rows']))
        if len(guard): out.append((n + 1, pareto(guard)))
        return out
    parts = g['seat_rows'] + [g['zone_rows_keep'] if keep else g['zone_rows'], guard]
    if name.endswith('motion') and (np.asarray(rm) < RANGE_M).any():
        parts.append(g['A'][consistent(g, rm) & g['stand']])
    return [(0, pareto(np.concatenate(parts)))]


def run(name, g, r, rm, occ, V, lp_every=5):
    T, L = r.shape; S = np.ones((T, L), np.float32); D = np.zeros(len(g['seat_rows']) + 2)
    cache = {}; last = None; s_lp = np.ones(L); nlp = 0
    for t in range(T):
        key = (r[t].tobytes(), rm[t].tobytes() if name.endswith('motion') else b'', bool(occ[t]))
        if key not in cache: cache[key] = rows_for(name, g, r[t], rm[t], occ[t])
        rows = cache[key]
        if not rows:
            last = None; continue
        rem = max(T - t, 60)
        A = np.concatenate([a for _, a in rows]); b = np.concatenate([np.full(len(a), max(B_UJ - D[i], 0) / rem) for i, a in rows])
        if t % lp_every == 0 or key != last:
            if (A.sum(1) <= b).all(): s_lp = np.ones(L)
            else:
                res = linprog(-V, A_ub=A, b_ub=b, bounds=[(0, 1)] * L, method='highs'); nlp += 1
                s_lp = np.clip(res.x, 0, 1) if res.status == 0 else np.zeros(L)
            last = key
        rate = A @ s_lp
        s = s_lp * min(1.0, np.where(rate > 1e-12, b / np.maximum(rate, 1e-12), np.inf).min()); S[t] = s
        for i, a in rows: D[i] += (a @ s).max()
    return S, D / 1000.0, len(cache)


def main(key, seed=1, air=False):
    scn = SCENARIOS[key]; fields = np.load(os.path.join(HERE, 'cache', f'fields_{key}.npz'))
    vols = fields['vols'].astype(np.float32); L = len(vols); day = make_day(scn, seed)
    present = day['present']; T, J = present.shape; anyone = present.any(1)
    V = vols.reshape(L, -1).mean(1).astype(np.float64)
    E = head_metrics(scn, vols, day['xy'], day['z'], day['gaze'], present)
    g = build(scn, vols); r, rm = readings(scn, day)
    seen = (r < RANGE_M).any(1).astype(np.int32); c = np.concatenate([[0], np.cumsum(seen)])
    occ = (c[1:] - c[np.clip(np.arange(T) - 60, 0, None)]) > 0                    # anyone reported in the last minute
    old = np.load(os.path.join(HERE, 'cache', f'ctrl_{key}_s{seed}.npz'), allow_pickle=True)
    names = ['none', 'static', 'track_uniform', 'lp_anon', 'lp_ideal']; S = [old['S'][CNAMES.index(n)] for n in names]
    info = {}
    for n in NAMES:
        t0 = time.time(); s, led, nk = run(n, g, r, rm, occ, V); S.append(s); names.append(n)
        info[n] = f'ledger max {led.max():.1f} mJ, {nk} sensor states, {time.time() - t0:.0f} s'; print('  done', n, info[n], flush=True)
    S = np.stack(S)
    dose = np.einsum('ctl,mtlj->mcj', S.astype(np.float64), E.astype(np.float64)) / 1000.0
    F_occ = (S @ V)[:, anyone].mean(1); cut = None
    if air:
        from transport import transport
        from run import KS, DEP_DECAY_H
        inh, _ = transport(scn, vols, S, day, KS, scn['vent_ach'] + DEP_DECAY_H, seed=seed)
        I = inh[1][:, ~day['infector']].sum(1); cut = 100 * (1 - I / I[0])
    os.makedirs(os.path.join(HERE, 'results_seatmap'), exist_ok=True)
    np.savez_compressed(os.path.join(HERE, 'results_seatmap', f'{key}_s{seed}.npz'), names=np.array(names), dose=dose, F_occ=F_occ,
                        V=V, S_occ=S[:, anyone].mean(1), cut=np.array(cut if cut is not None else []), R_g=g['R_g'])
    occ_true = anyone.mean(); trip = ((r < g['R_seat'] - 1e-6).any(1) & anyone).sum() / anyone.sum()
    print(f"\n{key} seed {seed}: full-output room mean {V.sum():.2f} uW/cm2, {J} people; nearest-seat gate per lamp {g['R_seat']} m "
          f"(nearest mapped point {g['R_g']}); keep-out guard tripped {100 * trip:.0f}% of occupied time; "
          f"sensor says occupied {100 * occ.mean():.0f}% of day (true {100 * occ_true:.0f}%)")
    print(f"{'controller':16s} {'F_occ':>6s} {'%full':>5s} {'dose cut':>8s} | worst person % of ICNIRP: facing (who) / top of head | over limit | mean lamp levels while occupied")
    for ci, n in enumerate(names):
        w = int(dose[0, ci].argmax())
        print(f"{n:16s} {F_occ[ci]:6.3f} {100 * F_occ[ci] / V.sum():5.0f} {(f'{cut[ci]:7.0f}%' if cut is not None else '       -')} | "
              f"{100 * dose[0, ci].max() / ICNIRP_MJ:5.0f} ({day['label'][w]} {w}) / {100 * dose[1, ci].max() / ICNIRP_MJ:3.0f} | "
              f"{int((dose[0, ci] > ICNIRP_MJ * 1.001).sum()):2d} | {np.round(S[ci][anyone].mean(0), 2)}  {info.get(n, '')}")


if __name__ == '__main__':
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    main(a[0], int(a[1]) if len(a) > 1 else 1, '--air' in sys.argv)
