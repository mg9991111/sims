"""Which tilt of a full-output lamp matches each dimming step of the default aim (his question, 2026-12-21 20:14):
"can you set tilts of a non-dimmed lamp that are equivalent to all the different dimming levels?"

The three hand-built rooms (2.7 m ceiling, lamps at 2.6 m), no reflection. Light fields on the CPU plus the STORED particle runs; no new particle run.
    py cfd/tilt_for_dim.py          -> results/tilt_for_dim.json and the tables
    py cfd/tilt_for_dim.py tell
    py cfd/tilt_for_dim.py fig      -> paper/fig_r13/tilt_vs_dim_<room>.png

Light:  guv-calcs' own skin and eye planes at 1.8 m with every lamp on, at every degree of tilt from 60 to 120; whole-room fluence rate every 5 degrees.
Dimmed default aim: a lamp at level L and rate constant k inactivates exactly like a full-output lamp at rate constant k x L, and the stored runs carry
        twelve rate constants, so the tilt 60 full-output run read at k = 2.62 x L IS the dimmed run (checked against the stored "passes today" rows).
Tilted full output: particle runs exist at 60, 75, 90, 105 (waiting room also 110, 115, 120). In between, equivalent air changes = whole-room fluence
        rate at that tilt x (air changes per unit fluence, interpolated between the runs either side). Past the last run the last ratio is held.

TWO ways to call a tilt "the same dose" as a dimming step, and they differ (found 20:20 the same evening, after I had called the first one "eye dose"):
    check   today's ICNIRP check = the larger of the skin plane and the eye plane (one limit for both). At tilt 60 to 68 the SKIN plane (top of the
            head) sets it; from about tilt 69 up the eye plane does.
    eye     the eye plane alone. Under ACGIH the eye limit (146 mJ/cm2 for this lamp) binds at every tilt, so this is also "the same ACGIH check".
"""
import os, sys, json, math, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
import be_gentle
be_gentle.apply(cores=8, quiet=True)
import warnings
warnings.filterwarnings('ignore')
import numpy as np
import effect_tilt as et

OUT = os.path.join(ROOT, 'results', 'tilt_for_dim.json'); ROOMS = ('office', 'classroom', 'waiting'); STEPS = (0.7, 0.4, 0.2); K = 2.62; DX = 0.1
T_PLANE = list(range(60, 121)); T_VOL = list(range(60, 121, 5)); TS = np.arange(60, 120.001, 0.1)
ABOUT = dict(office='Office, 6 x 10 m, four lamps', classroom='Classroom, 9 x 7 m, four lamps', waiting='Waiting room, 5 x 8 m, two lamps')


def room_with(s):
    from guv_calcs import Room, Lamp
    R = Room(x=s['LX'], y=s['LY'], z=s['LZ'], units='meters', enable_reflectance=False)
    for i, l in enumerate(s['lamps']):
        L = Lamp.from_keyword('aerolamp', lamp_id=f'L{i}', x=l['x'], y=l['y'], z=l['z'], aimx=l['aimx'], aimy=l['aimy'], aimz=l['aimz']); R.add_lamp(L)
    R.add_standard_zones(); return R, L


def fields():
    from guv_calcs.safety import PhotStandard
    t0 = time.time(); out = {}
    for room in ROOMS:
        d = dict(check={}, eye={}, skin={}, mean={})
        for t in T_PLANE:
            R, L = room_with(et.BASE[room](t)); R.remove_calc_zone('WholeRoomFluence'); R.calculate()
            ic = [float(v) for v in L.get_tlvs(PhotStandard.ICNIRP)]; ac = [float(v) for v in L.get_tlvs(PhotStandard.ACGIH)]
            sk = float(np.asarray(R.calc_zones['SkinLimits'].get_values(), float).max()); ey = float(np.asarray(R.calc_zones['EyeLimits'].get_values(), float).max())
            d['check'][t] = max(sk / ic[0], ey / ic[1]); d['eye'][t] = ey; d['skin'][t] = sk; d['icnirp'] = ic; d['acgih'] = ac; d['mw'] = float(L.get_total_power())
        for t in T_VOL:
            s = et.BASE[room](t); R, L = room_with(s); n = (round(s['LX'] / DX), round(s['LY'] / DX), round(s['LZ'] / DX)); Z = R.calc_zones['WholeRoomFluence']; Z.set_num_points(*n)
            R.calculate(); v = np.asarray(Z.get_values(), float); assert v.shape == n, v.shape; d['mean'][t] = float(v.mean())
        out[room] = d; print(room, f'{time.time() - t0:.0f} s', flush=True)
    json.dump(out, open(OUT, 'w'), indent=1); print('wrote', OUT)


def ach_curve(r, ci):
    """equivalent air changes per hour against rate constant for one stored condition (mean of days), with the point (0, 0)"""
    M = np.array([d['inhaled'] for d in r['seeds'].values()]); x = (1 - M[:, :, ci] / M[:, :, 0]).mean(0); lam = r['vent_ach'] + r['dep']
    return np.array([0.0] + list(r['ks'])), np.array([0.0] + list(lam * x / (1 - x))), lam


def cut_of(e, lam): return 100 * e / (e + lam)


def model(room):
    f = json.load(open(OUT))[room]; eye = np.array([f['eye'][str(t)] for t in T_PLANE]); skin = np.array([f['skin'][str(t)] for t in T_PLANE]); ic, ac = f['icnirp'], f['acgih']
    chk = np.maximum(skin / ic[0], eye / ic[1]); mean = {int(k): v for k, v in f['mean'].items()}
    r = json.load(open(os.path.join(ROOT, 'results', f'effect_tilt_{room}.json'))); conds = r['conds']
    full = {c['tilt']: i for i, c in enumerate(conds) if c['tilt'] is not None and c['level'] == 1.0}; today = {c['tilt']: (i, c['level']) for i, c in enumerate(conds) if c.get('what') == 'today'}
    ks, e60, lam = ach_curve(r, full[60]); e_run = {t: float(np.interp(K, *ach_curve(r, i)[:2])) for t, i in full.items()}
    p30 = os.path.join(ROOT, 'results', f'effect_aim30_{room}.json')
    if os.path.exists(p30):
        q = json.load(open(p30))
        for i, c in enumerate(q['conds']):
            if c['tilt'] is not None and c['tilt'] not in e_run: e_run[c['tilt']] = float(np.interp(K, *ach_curve(q, i)[:2]))
    for t in (60, 105):                                                           # the fields here must be the particle runs' fields
        j = r['tilts'].index(t); assert abs(chk[t - 60] - r['check18'][j]) < 2e-3 * r['check18'][j], (room, t); assert abs(mean[t] - r['room_mean'][j]) < 5e-3 * mean[t], (room, t)
    from scipy.interpolate import PchipInterpolator                                # shape-preserving: no corners at the 5-degree points, no overshoot
    tr = sorted(e_run); ratio = [e_run[t] / mean[t] for t in tr]
    ef = PchipInterpolator(T_VOL, [mean[v] for v in T_VOL])(TS) * PchipInterpolator(tr, ratio)(np.clip(TS, tr[0], tr[-1]))
    lamps = et.BASE[room](60)['lamps']
    return dict(f=f, eye=eye, skin=skin, chk=chk, mean=mean, r=r, today=today, ks=ks, e60=e60, lam=lam, e_run=e_run, ef=ef, ic=ic, ac=ac, mw=f['mw'], z=lamps[0]['z'], n=len(lamps),
                eye_ts=np.exp(np.interp(TS, T_PLANE, np.log(eye))), chk_ts=np.exp(np.interp(TS, T_PLANE, np.log(chk))))


def matches(m, basis):
    """per dimming step: the dimmed lamp's dose and air changes; the full-output tilt with the same dose; the full-output tilt with the same air changes"""
    d_ts = m['eye_ts'] if basis == 'eye' else m['chk_ts']; out = []
    for st in STEPS:
        e_dim = float(np.interp(K * st, m['ks'], m['e60'])); d_dim = float(d_ts[0] * st); ia = int(np.argmax(d_ts <= d_dim)); ib = int(np.argmax(m['ef'] <= e_dim))
        out.append(dict(step=st, mw=st * m['mw'], e_dim=e_dim, d_dim=d_dim, t_dose=float(TS[ia]), e_at_dose=float(m['ef'][ia]), t_path=float(TS[ib]), d_at_path=float(d_ts[ib])))
    return out


def tell():
    S = {b: {} for b in ('eye', 'check')}
    for room in ROOMS:
        m = model(room); lam = m['lam']; i_t, lv = m['today'][60]; kk, ee, _ = ach_curve(m['r'], i_t)
        print(f"\n{room}: lamps at {m['z']:.2f} m, {m['n']} lamps, {m['mw']:.1f} mW rated, ventilation + deposition {lam:.2f} per hour")
        print('   scaling check, tilt 60 at %.1f mW: equivalent air changes from its own run / from the full-output run read at k x level: ' % (lv * m['mw'])
              + ', '.join(f"k {k:g}: {float(np.interp(k, kk, ee)):.2f} / {float(np.interp(k * lv, m['ks'], m['e60'])):.2f}" for k in (2.62, 8.4, 20.8)))
        print('   full output by tilt: eye plane mJ/cm2 per 8 h | skin plane | ICNIRP check x limit (plane that sets it) | whole-room uW/cm2 | equivalent air changes (run = particle run, else interpolated)')
        for t in T_VOL:
            i = t - 60; j = int(round((t - 60) * 10))
            print(f"      tilt {t:3d}: {m['eye'][i]:6.1f} | {m['skin'][i]:6.1f} | x{m['chk'][i]:5.2f} ({'eye' if m['eye'][i] / m['ic'][1] >= m['skin'][i] / m['ic'][0] else 'skin'}) | {m['mean'][t]:.3f} | {m['ef'][j]:5.2f} {'run' if t in m['e_run'] else ''}")
        print(f"   tilt 60 at full output: ACGIH eye x{m['eye'][0] / m['ac'][1]:.2f}, skin x{m['skin'][0] / m['ac'][0]:.2f} (limits {m['ac'][1]:.0f} and {m['ac'][0]:.0f} mJ/cm2)")
        for basis, name in (('eye', 'same EYE-plane dose (= same ACGIH check)'), ('check', "same ICNIRP check (larger of skin and eye planes)")):
            S[basis][room] = matches(m, basis); print(f'   {name}:')
            for x in S[basis][room]:
                print(f"      tilt 60 at {x['mw']:4.1f} mW: {cut_of(x['e_dim'], lam):.0f}% inhaled cut, {x['e_dim']:.2f} air changes | same dose at full output: tilt {x['t_dose']:.1f} -> {x['e_at_dose']:.2f} air changes"
                      f" ({cut_of(x['e_at_dose'], lam):.0f}%), x{x['e_at_dose'] / x['e_dim']:.2f} | same air changes at full output: tilt {x['t_path']:.1f} -> {100 * x['d_at_path'] / x['d_dim']:.0f}% of the dimmed lamp's dose")
    for basis in ('eye', 'check'):
        print(f"\nsummary, matched on the {'eye plane' if basis == 'eye' else 'ICNIRP check'} (office / classroom / waiting, then the median)")
        for i, st in enumerate(STEPS):
            R = [S[basis][room][i] for room in ROOMS]; g = [x['e_at_dose'] / x['e_dim'] for x in R]; p = [100 * x['d_at_path'] / x['d_dim'] for x in R]
            print(f"   {R[0]['mw']:4.1f} mW | same dose: tilt " + ' / '.join(f"{x['t_dose']:.0f}" for x in R) + f" (median {np.median([x['t_dose'] for x in R]):.0f}) | air changes x" + ' / '.join(f'{v:.2f}' for v in g) + f' (median {np.median(g):.2f})'
                  + ' | same air changes: tilt ' + ' / '.join(f"{x['t_path']:.0f}" for x in R) + f" (median {np.median([x['t_path'] for x in R]):.0f}) | dose there, % of the dimmed lamp: " + ' / '.join(f'{v:.0f}' for v in p) + f' (median {np.median(p):.0f})')


def fig(rooms=ROOMS):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    INK, INK2, GRID, AXIS, REF = '#191919', '#666666', '#e7e7e7', '#c2c2c2', '#9a9a9a'; BLUE, ORANGE = '#257de0', '#f47230'       # paper/figures.py's palette, same order
    plt.rcParams.update({'font.family': 'Segoe UI', 'font.size': 10.5, 'text.color': INK, 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2,
                         'axes.edgecolor': AXIS, 'axes.titlesize': 12, 'axes.titlecolor': INK, 'axes.titlelocation': 'left'})
    D = os.path.join(ROOT, 'paper', 'fig_r13'); os.makedirs(D, exist_ok=True)
    for room in rooms:
        m = model(room); M = matches(m, 'eye'); ex, ey = m['eye_ts'], m['ef']; top = 1.17 * ey.max(); WB = dict(facecolor='white', edgecolor='none', pad=1.6)
        fig_, ax = plt.subplots(figsize=(9.0, 5.9), dpi=200)
        for s in ('top', 'right'): ax.spines[s].set_visible(False)
        ax.grid(axis='y', color=GRID, linewidth=0.8); ax.set_axisbelow(True); ax.tick_params(length=0)
        for v, lab in ((m['ic'][1], f"ICNIRP limit, {m['ic'][1]:.0f}"), (m['ac'][1], f"ACGIH eye limit, {m['ac'][1]:.0f}")):
            ax.plot([v, v], [0, top * 0.965], color=REF, linewidth=1, linestyle=(0, (4, 3)), zorder=1); ax.text(v, top * 0.975, lab, color=INK2, fontsize=8.8, ha='center', va='bottom', zorder=7)
        lv = np.linspace(0.06, 1.0, 200); dx = m['eye'][0] * lv; dy = np.interp(K * lv, m['ks'], m['e60'])
        ax.plot(dx, dy, color=ORANGE, linewidth=2, zorder=3); ax.plot(ex, ey, color=BLUE, linewidth=2, zorder=3)
        for i, x in enumerate(M):                                                 # connectors: up = same eye dose, left = same air changes
            j = int(np.argmin(np.abs(TS - x['t_dose']))); k = int(np.argmin(np.abs(TS - x['t_path'])))
            ax.plot([x['d_dim'], x['d_dim']], [x['e_dim'], ey[j]], color=REF, linewidth=1, zorder=2); ax.plot([ex[k], x['d_dim']], [x['e_dim'], x['e_dim']], color=REF, linewidth=1, zorder=2)
            ax.plot([x['d_dim']], [x['e_dim']], 'o', color=ORANGE, markersize=8, markeredgecolor='white', markeredgewidth=1.4, zorder=5)
            for q in (j, k): ax.plot([ex[q]], [ey[q]], 'o', color='white', markersize=7.5, markeredgecolor=BLUE, markeredgewidth=1.8, zorder=5)
            ax.annotate(f"{x['mw']:.0f} mW", (x['d_dim'], x['e_dim']), xytext=(8, -14), textcoords='offset points', fontsize=10, color=INK, ha='left')
            ax.annotate(f"Tilt {x['t_dose']:.0f}", (ex[j], ey[j]), xytext=(-9, 9), textcoords='offset points', fontsize=10, color=INK, ha='right', bbox=WB, zorder=4)
            near = any(abs(x['t_path'] - y['t_dose']) < 3.5 for y in M)            # two open circles side by side: this label goes beside its circle, the other one above
            ax.annotate(f"Tilt {x['t_path']:.0f}", (ex[k], ey[k]), xytext=((-10, -3) if near else (-9, 9)), textcoords='offset points', fontsize=10, color=INK, ha='right', bbox=(None if near else WB), zorder=4)
            fv = (0.62, 0.30, 0.30)[i]; fh = (0.60, 0.25, 0.50)[i]                 # where each label sits along its connector, clear of the other connectors that cross it
            ax.text(x['d_dim'], x['e_dim'] + fv * (ey[j] - x['e_dim']), f"{x['e_at_dose'] / x['e_dim']:.1f}×", fontsize=9.5, color=INK2, ha='center', va='center', bbox=WB, zorder=4)
            ax.text(ex[k] * (x['d_dim'] / ex[k]) ** fh, x['e_dim'], f"{100 * x['d_at_path'] / x['d_dim']:.0f}%", fontsize=9.5, color=INK2, ha='center', va='center', bbox=WB, zorder=4)
        ax.plot([ex[0]], [ey[0]], 'o', color=INK, markersize=8, markeredgecolor='white', markeredgewidth=1.4, zorder=6)
        ax.annotate(f"Tilt 60 at {m['mw']:.0f} mW", (ex[0], ey[0]), xytext=(30, -22), textcoords='offset points', fontsize=10, color=INK, ha='left', va='center',
                    arrowprops=dict(arrowstyle='-', color=REF, linewidth=1, shrinkB=5))
        ax.plot([ex[-1]], [ey[-1]], 'o', color=BLUE, markersize=6, markeredgecolor='white', markeredgewidth=1.2, zorder=5)
        ax.annotate('Tilt 120', (ex[-1], ey[-1]), xytext=(-7, 2), textcoords='offset points', fontsize=10, color=INK, ha='right')
        a = int(np.argmin(np.abs(TS - 111))); ax.annotate(f"Tilted up at {m['mw']:.0f} mW", (ex[a], ey[a]), xytext=(-30, 46), textcoords='offset points', fontsize=10.5, color=INK, fontweight='bold', ha='right',
                                                            arrowprops=dict(arrowstyle='-', color=BLUE, linewidth=1.2, shrinkB=3))
        b = int(np.argmin(np.abs(lv - 0.14))); ax.annotate('Dimmed at Tilt 60', (dx[b], dy[b]), xytext=(60, -26), textcoords='offset points', fontsize=10.5, color=INK, fontweight='bold', ha='left', va='center',
                                                            arrowprops=dict(arrowstyle='-', color=ORANGE, linewidth=1.2, shrinkB=3))
        ax.text(0.015, 0.975, 'From each dimming step (orange dot):\nup = the tilt with the same eye dose, and how many times the air changes\nleft = the tilt with the same air changes, and the share of the eye dose left',
                transform=ax.transAxes, fontsize=9, color=INK2, ha='left', va='top', linespacing=1.5, bbox=WB, zorder=4)
        ax.set_xscale('log'); ax.set_xlim(ex[-1] / 2.6, 330); ax.set_ylim(0, top * 1.04); tk = [v for v in (1, 2, 5, 10, 20, 50, 100, 200) if v >= ex[-1] / 2.6]; ax.set_xticks(tk); ax.set_xticklabels([str(v) for v in tk]); ax.minorticks_off()
        ax.set_xlabel('Eye dose at the worst spot in the room, mJ/cm² over 8 hours (log scale)'); ax.set_ylabel('Equivalent air changes per hour, SARS-CoV-2')
        ax.set_title(f"Tilting a full-output lamp up against dimming it at Tilt 60\n{ABOUT[room]} at 8.5 ft", linespacing=1.35)
        import textwrap
        note = ("2.7 m ceiling, no reflection. Dimmed points come from the stored particle runs. The tilted curve passes through particle runs at Tilt " + ', '.join(str(t) for t in sorted(m['e_run']))
                + " and is interpolated between them on the light computed at each tilt. At Tilt 60 the top of the head receives more than the eyes, so the dimmed lamp passes ICNIRP only at "
                + f"{m['mw'] * m['today'][60][1]:.0f} mW.")
        fig_.text(0.012, 0.012, textwrap.fill(note, 150), color=INK2, fontsize=7.8, linespacing=1.4)
        fig_.tight_layout(rect=(0, 0.085, 1, 1)); p = os.path.join(D, f'tilt_vs_dim_{room}.png'); fig_.savefig(p); plt.close(fig_); print('wrote', p)


if __name__ == '__main__':
    if sys.argv[1:] == ['fig']: fig()
    else:
        if sys.argv[1:] != ['tell']: fields()
        tell()
