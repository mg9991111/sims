"""Every number draft r11 quotes (proposal: assume six hours at the brightest point instead of eight). 2026-12-17.

py r11_numbers.py        (CPU, under a minute) -> results/r11_numbers.json and a printed summary

Occupant numbers come from results/rule_test.json (rule_test.py: all 2,772 configurations, 250 variable-schedule days)
and the raw exposure files. Pathogen numbers at the six-hour output come from results/effect_hours6_<room>.json
(cfd/effect_hours.py) when those runs exist; until then they are interpolated from the runs at today's conforming
output, at twice that, at the no-occupant-over output and at rated output, using the fact that a particle's survival
depends only on (rate constant x output): the inhaled fraction f is read off the same fixture's own curve of 1/f
against k x output. The script prints which source it used and the interpolation's error on points left out.
"""
import os, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, 'results')
def R(n): return json.load(open(os.path.join(RES, n)))
NARROW = {'nukit_torch', 'uvpro222_b1', 'ushio_b1', 'aerolamp', 'nukit_lantern', 'lumenizer_zone'}
HOURS = 6.0; UP = 8 / HOURS
out = {}

# ---------------------------------------------------------------- occupants, all 2,772 configurations
rows = R('rule_test.json'); w = np.array([r['worst'] for r in rows]); LZ = np.array([r['LZ'] for r in rows])
gen = np.array([r['set'] == 'generated' for r in rows])
print(f"{len(rows)} configurations: {int((~gen).sum())} hand-built, {int(gen.sum())} generated")
out['by_ceiling'] = []
for c in sorted(set(LZ)):
    m = LZ == c
    d = dict(ceiling=float(c), n=int(m.sum()), n_generated=int((m & gen).sum()), median=float(np.median(w[m])), p95=float(np.percentile(w[m], 95)), highest=float(w[m].max()),
             over={str(h): int((w[m] > h / 8).sum()) for h in (4, 5, 6, 7)})
    out['by_ceiling'].append(d)
    print(f"  ceiling {c:.1f} m: n {d['n']:4d} ({d['n_generated']:3d} generated) | median {100 * d['median']:4.1f}% | highest {100 * d['highest']:4.1f}% | over 4/5/6/7 h: {d['over']['4']:3d} {d['over']['5']:3d} {d['over']['6']:3d} {d['over']['7']:3d}")
out['bands'] = {}
for name, m in (('up to 3.2 m', LZ <= 3.2), ('3.3 to 3.8 m', LZ > 3.2), ('all', LZ > 0)):
    d = dict(n=int(m.sum()), median=float(np.median(w[m])), highest=float(w[m].max()), over={str(h): int((w[m] > h / 8).sum()) for h in (4, 5, 6, 6.5, 7)},
             worst_overshoot_6h=float(max(0, w[m].max() / 0.75 - 1)))
    out['bands'][name] = d
    print(f"  {name:13s}: n {d['n']:4d} | median {100 * d['median']:.1f}% | highest {100 * d['highest']:.1f}% | over 4/5/6/6.5/7 h: {list(d['over'].values())} | most over six hours: {100 * d['worst_overshoot_6h']:.0f}%")
for nm, m in (('generated', gen), ('hand-built', ~gen)):
    print(f"  {nm}: over six hours {int((w[m] > 0.75).sum())} of {int(m.sum())}; ceilings of those: {sorted(set(LZ[m & (w > 0.75)]))}")

# typical person-day (median over person-days) and the 1,000-day check
def share(r, stat):
    m = r['meta']; sc_h = (m['peak_h'] / 1000 / m['icnirp'][0]) / r['check_icnirp']; sc_e = (m['peak_eye'] / 1000 / m['icnirp'][1]) / r['check_icnirp']
    return max(r['skin_h']['day'][stat] * sc_h, r['eye_worst']['day'][stat] * sc_e)
B = R('badge_multi_var.json'); ALL = dict(B)
for f in ('badge_multi_var_heights.json', 'badge_multi_var_heights2.json', 'badge_multi_var_random.json'): ALL.update(R(f))
typ = np.array([share(r, 'median') for r in ALL.values()])
out['typical_person_day'] = dict(median=float(np.median(typ)), p95=float(np.percentile(typ, 95)), highest=float(typ.max()))
print(f"typical person-day (median over person-days), all configurations: median {100 * np.median(typ):.1f}%, 95th pct {100 * np.percentile(typ, 95):.1f}%, highest {100 * typ.max():.1f}%")
K = R('badge_multi_var_1000.json'); w1000 = np.array([share(r, 'max') for r in K.values()]); w250 = np.array([share(B[k], 'max') for k in K])
out['base_1000_days'] = dict(median=float(np.median(w1000)), highest=float(w1000.max()), highest_250=float(w250.max()))
print(f"66 base configurations: 250 days median {100 * np.median(w250):.1f}% highest {100 * w250.max():.1f}%; 1,000 days median {100 * np.median(w1000):.1f}% highest {100 * w1000.max():.1f}%")

# ---------------------------------------------------------------- conformance and output, 66 base configurations (2.7 m)
ci = np.array([r['check_icnirp'] for r in B.values()]); ca = np.array([r['check_acgih'] for r in B.values()])
out['conform_at_rated'] = dict(icnirp_today=int((ci <= 1).sum()), icnirp_six_hours=int((ci <= UP).sum()), acgih_today=int((ca <= 1).sum()))
print('conform at rated output: ICNIRP today', out['conform_at_rated']['icnirp_today'], '| six hours', out['conform_at_rated']['icnirp_six_hours'], '| ACGIH today', out['conform_at_rated']['acgih_today'])
out['output_mw'] = {}
for lay in ('T60', 'down'):
    for beam, names in (('narrow', NARROW), ('wide', None)):
        v = np.array([r['meta']['power_mw'] / r['check_icnirp'] for k, r in B.items() if k.split('__')[1] == lay and ((k.split('__')[2] in NARROW) == (beam == 'narrow')) and r['check_icnirp'] > 1])
        d = dict(today_median=float(np.median(v)), today_min=float(v.min()), today_max=float(v.max()), six_median=float(np.median(v) * UP), six_min=float(v.min() * UP), six_max=float(v.max() * UP), n=len(v))
        out['output_mw'][f'{lay}_{beam}'] = d
        print(f"  output that conforms, {lay:4s} {beam:6s} (n {len(v)} not conforming at rated): today median {d['today_median']:.1f} mW ({d['today_min']:.1f} to {d['today_max']:.1f}) -> six hours {d['six_median']:.1f} ({d['six_min']:.1f} to {d['six_max']:.1f})")

# ---------------------------------------------------------------- pathogen dose at the six-hour output
def curves(room):
    """For each (layout, lamp): arrays of x = k * output_mW and f = inhaled / inhaled with fixtures off, from every run that exists."""
    P = {}
    for fn, levels in ((f'effect_lamps_{room}.json', None), (f'effect_rule_{room}.json', None)):
        D = R(fn); M = np.array([s['inhaled'] for s in D['seeds'].values()]); f = (M / M[:, :, :1]).mean(0)          # [k, cond]
        pw = {q['lamp']: q['power_mw'] for q in D['conditions'] if q.get('power_mw')}
        for i, q in enumerate(D['conditions']):
            if q['lamp'] is None: continue
            for j, k in enumerate(D['ks']):
                P.setdefault((q['layout'], q['lamp']), []).append((k * q['output'] * pw[q['lamp']], float(f[j, i]), k, q['level'], fn))
    return P, pw


def interp(pts, x):
    xs = np.array([p[0] for p in pts]); ys = 1 / np.array([p[1] for p in pts]); o = np.argsort(xs); xs, ys = xs[o], ys[o]
    xs = np.concatenate([[0.0], xs]); ys = np.concatenate([[1.0], ys])
    return 1 / np.interp(x, xs, ys)


KS = [0.41, 2.62, 5.9, 20.8]; six = {}; src = {}; loo = []
for room in ('office', 'classroom', 'waiting'):
    P, pw = curves(room); fn6 = os.path.join(RES, f'effect_hours6_{room}.json'); have = os.path.exists(fn6) and len(R(f'effect_hours6_{room}.json')['seeds']) >= 10
    src[room] = 'runs' if have else 'interpolated'
    if have:
        E = R(f'effect_hours6_{room}.json'); M = np.array([s['inhaled'] for s in E['seeds'].values()]); f6 = (M / M[:, :, :1]).mean(0)
    Bm = {k: r for k, r in B.items() if k.startswith(room + '__')}
    for (lay, lamp), pts in P.items():
        r = Bm[f'{room}__{lay}__{lamp}']; conform = min(pw[lamp], pw[lamp] / r['check_icnirp']); sixmw = min(pw[lamp], conform * UP)
        d = dict(rated=pw[lamp], conform_mw=conform, six_mw=sixmw, narrow=lamp in NARROW)
        for k in KS:
            d[f'today_{k}'] = 100 * (1 - interp([p for p in pts], k * conform))             # an exact point exists at today's output; interp returns it
            if have:
                i = [n for n, q in enumerate(E['conditions']) if q['layout'] == lay and q['lamp'] == lamp and q['level'] == 'hours'][0]
                d[f'six_{k}'] = 100 * (1 - float(f6[E['ks'].index(k), i]))
            else: d[f'six_{k}'] = 100 * (1 - interp(pts, k * sixmw))
        d['rated_2.62'] = 100 * (1 - interp(pts, 2.62 * pw[lamp]))
        six[f'{room}__{lay}__{lamp}'] = d
        for p in pts:                                                                   # leave one run out and predict it from the rest
            if p[2] == 2.62 and p[3] in ('rule', 'check_icnirp'):
                rest = [q for q in pts if not (q[3] == p[3] and q[4] == p[4])]
                loo.append(100 * abs((1 - interp(rest, p[0])) - (1 - p[1])))
out['pathogen_source'] = src; out['six'] = six
out['interpolation_check'] = dict(n=len(loo), median_points=float(np.median(loo)), max_points=float(max(loo)))
print('pathogen numbers at the six-hour output:', src, f"| leave-one-run-out error of the interpolation, SARS-CoV-2: median {np.median(loo):.2f} points, max {max(loo):.2f} (n {len(loo)})")
out['table1'] = {}
for lay in ('T60', 'down'):
    allt, alls = [], []
    for room in ('office', 'classroom', 'waiting'):
        v = [d for k, d in six.items() if k.startswith(f'{room}__{lay}__') and d['rated'] >= 95]
        t = np.array([d['today_2.62'] for d in v]); s = np.array([d['six_2.62'] for d in v]); allt += list(t); alls += list(s)
        e = dict(n=len(v), mw_today=float(np.median([d['conform_mw'] for d in v])), mw_six=float(np.median([d['six_mw'] for d in v])),
                 today=[float(t.min()), float(t.max())], six=[float(s.min()), float(s.max())])
        out['table1'][f'{room}_{lay}'] = e
        print(f"  {room:9s} {lay:4s}: output {e['mw_today']:.0f} -> {e['mw_six']:.0f} mW | SARS-CoV-2 reduction {t.min():.0f} to {t.max():.0f}% -> {s.min():.0f} to {s.max():.0f}%")
    out['table1'][f'median_{lay}'] = dict(today=float(np.median(allt)), six=float(np.median(alls)))
    print(f"  {lay}: median over the 15 (five kinds, three rooms): {np.median(allt):.1f}% -> {np.median(alls):.1f}%")
# ---------------------------------------------------------------- what six hours leaves unclaimed (the other two rungs)
T2 = {r['key']: r for r in R('rule_test2.json')}; w2 = np.array([r['worst'] for r in T2.values()]); st2 = np.array([r['usedp'] for r in T2.values()]); LZ2 = np.array([r['LZ'] for r in T2.values()])
half = 1 / np.minimum(1, 0.5 + 0.5 * st2); own = 1 / w2
out['rungs'] = dict(half_fails=int((w2 > np.minimum(1, 0.5 + 0.5 * st2) + 1e-9).sum()), half_closest=float((w2 / np.minimum(1, 0.5 + 0.5 * st2)).max()),
                    by_ceiling={f'{c:.1f}': dict(half=float(np.median(half[LZ2 == c])), own=float(np.median(own[LZ2 == c]))) for c in (2.7, 3.0, 3.3, 3.6)},
                    all=dict(half=float(np.median(half)), half_p5=float(np.percentile(half, 5)), half_p95=float(np.percentile(half, 95)), own=float(np.median(own))))
print(f"half and half: fails {out['rungs']['half_fails']}, closest {100 * out['rungs']['half_closest']:.0f}% of its dose; output x median {np.median(half):.2f}; own occupants x median {np.median(own):.1f}")
print('  by ceiling (half and half / own occupants):', {c: (round(d['half'], 2), round(d['own'], 1)) for c, d in out['rungs']['by_ceiling'].items()})
EL = {room: R(f'effect_lamps_{room}.json') for room in ('office', 'classroom', 'waiting')}
out['table_rungs'] = {}
for lay in ('T60', 'down'):
    acc = {n: [] for n in ('today', 'six', 'half', 'own')}; mw = {n: [] for n in ('today', 'six', 'half', 'own')}
    for room in ('office', 'classroom', 'waiting'):
        P, pw = curves(room); D = EL[room]; rr = {}
        for lamp in pw:
            if pw[lamp] < 95: continue
            key = f'{room}__{lay}__{lamp}'; d = six[key]; mult = 1 / min(1, 0.5 + 0.5 * T2[key]['usedp']); hm = min(pw[lamp], d['conform_mw'] * mult)
            sm = [q['output'] * pw[lamp] for q in D['conditions'] if q['layout'] == lay and q['lamp'] == lamp and q['level'] == 'safe_icnirp'][0]
            vals = dict(today=(d['conform_mw'], d['today_2.62']), six=(d['six_mw'], d['six_2.62']), half=(hm, 100 * (1 - interp(P[(lay, lamp)], 2.62 * hm))), own=(sm, 100 * (1 - interp(P[(lay, lamp)], 2.62 * sm))))
            for n, (a, b) in vals.items(): rr.setdefault(n, []).append((a, b)); acc[n].append(b); mw[n].append(a)
        out['table_rungs'][f'{room}_{lay}'] = {n: dict(mw=float(np.median([a for a, _ in v])), cut=[float(min(b for _, b in v)), float(max(b for _, b in v))]) for n, v in rr.items()}
        print(f"  {room:9s} {lay:4s}: " + ' | '.join(f"{n} {np.median([a for a, _ in v]):.0f} mW {min(b for _, b in v):.0f}-{max(b for _, b in v):.0f}%" for n, v in rr.items()))
    out['table_rungs'][f'median_{lay}'] = {n: dict(mw=float(np.median(mw[n])), cut=float(np.median(acc[n]))) for n in acc}
    print(f"  {lay} medians over the 15: " + ' | '.join(f"{n} {np.median(mw[n]):.1f} mW {np.median(acc[n]):.1f}%" for n in acc))
out['organisms_98mw_corners'] = {}
for room in ('office', 'classroom', 'waiting'):
    d = six[f'{room}__T60__aerolamp']; P, pw = curves(room); pts = P[('T60', 'aerolamp')]
    e = {str(k): [round(d[f'today_{k}']), round(d[f'six_{k}']), round(100 * (1 - interp(pts, k * pw['aerolamp'])))] for k in KS}
    out['organisms_98mw_corners'][room] = dict(mw=[d['conform_mw'], d['six_mw'], d['rated']], cut=e)
    print(f"  98 mW fixture, corners, {room}: {d['conform_mw']:.1f} / {d['six_mw']:.1f} / {d['rated']:.0f} mW:", e)
json.dump(out, open(os.path.join(RES, 'r11_numbers.json'), 'w'), indent=1)
