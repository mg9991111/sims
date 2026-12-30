"""100 random days per room at the time-weighted level with a 10% dose margin.

Level: set once from the survey day (seed 1) so that day's worst person just reaches the limit (strict metric:
fluence rate at the head). Each random day (seeds 1000..1099) is then scored three ways:
  no margin      lamps at the survey level
  10% margin     lamps at 90% of the survey level, nothing else
  margin + guard 90% level plus the range guard of tw_guard.py (the 10% is the guard's reserve)

py days100.py [N] [WORKERS] [--var]   -> results_days100/<key>[_var].npz + printed summary
--var: days from agents_var.py (seeds 2000..), headcount and behaviour differ every day; the level is still the one
set from the standard survey day.
"""
import os, sys, time
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
KEYS = ['classroom_4L_T60', 'office_4L_T60', 'waiting_2L_T60']
_G = {}


def setup(key):
    if key not in _G:
        from scenarios import SCENARIOS
        from agents import make_day
        from control import head_metrics, B_UJ
        from seatmap import build
        scn = SCENARIOS[key]; vols = np.load(os.path.join(HERE, 'cache', f'fields_{key}.npz'))['vols'].astype(np.float32)
        V = vols.reshape(len(vols), -1).mean(1).astype(np.float64); g = build(scn, vols); d = make_day(scn, 1)
        E = head_metrics(scn, vols, d['xy'], d['z'], d['gaze'], d['present'])[0].sum(1)
        _G[key] = (scn, vols, V, g, min(1.0, B_UJ / E.sum(0).max()))
    return _G[key]


def work(a):
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    from agents import make_day
    from control import head_metrics, B_UJ
    from seatmap import readings, consistent, pareto, GATE
    from tw_guard import guard_loop, RHO
    from control import sample
    key, seed, var = a; scn, vols, V, g, L0 = setup(key); L = len(vols)
    if var:
        from agents_var import make_day_var
        day = make_day_var(scn, seed)
    else:
        day = make_day(scn, seed)
    present = day['present']; T, J = present.shape; anyone = present.any(1)
    E = sample(vols, day['xy'], day['z']).transpose(1, 0, 2) * present[:, None, :]                    # [T,L,J] fluence rate at the head
    full = E.sum(1, dtype=np.float64).sum(0) / B_UJ * 100                                             # % of limit at full output
    was_in = present.any(0); w = int(full.argmax())
    r, _ = readings(scn, day); cache = {}

    def rows(t):
        tr = r[t] < g['R_seat'] - 1e-6
        if not tr.any(): return None
        k = r[t].tobytes()
        if k not in cache:
            ok = consistent(g, r[t]); m = np.zeros(len(ok), bool)
            for l in np.flatnonzero(tr): m |= ok & g['vis'][:, l] & (g['sl'][:, l] < r[t, l] + GATE)
            cache[k] = pareto(g['A'][m])
        return cache[k]
    S, st = guard_loop(T, L, np.full(L, L0 * (1 - RHO)), V, rows, key_at=lambda t: r[t].tobytes())
    dg = np.einsum('tl,tlj->j', S.astype(np.float64), E) / B_UJ * 100
    wp = present[:, w]
    return dict(key=key, seed=seed, L0=L0, Vsum=float(V.sum()), people=int(was_in.sum()), full=full[was_in], guard=dg[was_in],
                labels=day['label'][was_in], peak=int(present.sum(1).max()), who=str(day['label'][w]),
                who_hours=float(wp.sum() / 3600), who_standing=float(1 - day['seated'][wp, w].mean()),
                F_guard=float((S.astype(np.float64) @ V)[anyone].mean()),
                trip=st['trip'] / max(1, int(anyone.sum())), spent=-1.0 if st['spent_at'] is None else st['spent_at'] / 3600)


def summarise(key, res):
    L0 = res[0]['L0']; Vs = res[0]['Vsum']; n = len(res)
    print(f"\n{key}: {n} random days, survey level {100 * L0:.0f}% of full ({L0 * Vs:.2f} uW/cm2 room mean), {sum(r['people'] for r in res)} person-days")
    print(f"{'case':16s} {'fluence':>7s} | worst person per day, % of limit: median / 95th pct / highest | days with anyone over | person-days over | highest person-day")
    for name, f, get in (('no margin', L0 * Vs, lambda r: r['full'] * L0), ('10% margin', 0.9 * L0 * Vs, lambda r: r['full'] * L0 * 0.9),
                         ('margin + guard', float(np.mean([r['F_guard'] for r in res])), lambda r: r['guard'])):
        worst = np.array([get(r).max() for r in res]); allp = np.concatenate([get(r) for r in res])
        print(f"{name:16s} {f:7.3f} | {np.median(worst):5.0f} / {np.percentile(worst, 95):5.0f} / {worst.max():5.0f} | "
              f"{int((worst > 100.05).sum()):3d} of {n} | {int((allp > 100.05).sum()):4d} of {len(allp)} | {allp.max():.0f}%")
    worst = np.array([(r['full'] * L0).max() for r in res])
    who = {}
    for r in res: who[r['who']] = who.get(r['who'], 0) + 1
    print(f"  margin that would have kept every one of these days under the limit: {100 * (1 - 100 / worst.max()):.0f}%; worst person was: {who}")
    sp = np.array([r['spent'] for r in res])
    print(f"  guard: active {100 * np.mean([r['trip'] for r in res]):.0f}% of occupied time on average; reserve fully spent on {int((sp >= 0).sum())} of {n} days")
    pk = np.array([r['peak'] for r in res]); print(f"  most people in the room at once, per day: {pk.min()} to {pk.max()} (median {np.median(pk):.0f})")
    lab = np.concatenate([r['labels'] for r in res])
    for name, get in (('10% margin', lambda r: r['full'] * L0 * 0.9), ('margin + guard', lambda r: r['guard'])):
        allp = np.concatenate([get(r) for r in res]); over = allp > 100.05
        kinds = {str(k): f"{int((over & (lab == k)).sum())} of {int((lab == k).sum())}" for k in np.unique(lab)}
        print(f"  {name}: person-days over the limit by kind of person: {kinds}")
    top = sorted(res, key=lambda r: -(r['full'].max()))[:5]
    print('  five highest days (10% margin, no guard): ' + '; '.join(
        f"seed {r['seed']} {r['full'].max() * L0 * 0.9:.0f}% {r['who']}, {r['who_hours']:.1f} h in room, {100 * r['who_standing']:.0f}% standing, guard {r['guard'].max():.0f}%" for r in top))


if __name__ == '__main__':
    arg = [x for x in sys.argv[1:] if not x.startswith('--')]; var = '--var' in sys.argv
    for x in sys.argv[1:]:
        if x.startswith('--keys='): KEYS[:] = x[7:].split(',')
    N = int(arg[0]) if len(arg) > 0 else 100; W = int(arg[1]) if len(arg) > 1 else 4
    os.makedirs(os.path.join(HERE, 'results_days100'), exist_ok=True); t0 = time.time()
    jobs = [(k, (2000 if var else 1000) + i, var) for k in KEYS for i in range(N)]; out = {k: [] for k in KEYS}
    with Pool(W) as p:
        for i, r in enumerate(p.imap_unordered(work, jobs)):
            out[r['key']].append(r)
            if (i + 1) % 10 == 0:
                print(f'{i + 1}/{len(jobs)} days, {time.time() - t0:.0f} s', flush=True)
                open(os.path.join(HERE, 'results_days100', 'progress.txt'), 'w').write(f'{i + 1}/{len(jobs)} days, {time.time() - t0:.0f} s\n')
    for k in KEYS:
        res = sorted(out[k], key=lambda r: r['seed'])
        np.savez_compressed(os.path.join(HERE, 'results_days100', f"{k}{'_var' if var else ''}.npz"), seeds=np.array([r['seed'] for r in res]), L0=res[0]['L0'],
                            worst_full=np.array([r['full'].max() for r in res]), worst_guard=np.array([r['guard'].max() for r in res]),
                            F_guard=np.array([r['F_guard'] for r in res]), all_full=np.concatenate([r['full'] for r in res]),
                            all_guard=np.concatenate([r['guard'] for r in res]))
        summarise(k, res)
