"""Figures for draft r12 (a wall-mounted 222 nm fixture aimed level or upward under the ICNIRP limit).
py r12_figures.py [f1 f2 f3]   -> paper/fig_r12/fig1_aim.png, fig2_pathogen.png, fig3_occupants.png
Needs results/r12_numbers.json (r12_numbers.py). Reads stored results only.
"""
import os, sys, json, glob
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from figures import C, INK, INK2, GRID, AXIS, clean, ROOT, R

FIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fig_r12'); os.makedirs(FIG, exist_ok=True)
NOTE = dict(color=INK2, fontsize=7.8); TILTS = (60, 75, 90, 95, 100, 105, 110); STEPS = (0.2, 0.4, 0.7, 1.0)
TICK = {60: '60°', 75: '75°', 90: 'level', 95: '5° up', 100: '10° up', 105: '15° up', 110: '20° up'}


def save(fig, name): fig.savefig(os.path.join(FIG, name)); plt.close(fig)


def f1():
    """Whole-room fluence rate against aim at each ceiling height: at rated output (grey; conforms only from the aim where the two lines meet) and at the highest output that conforms (blue)."""
    N = R('r12_numbers.json'); hs = sorted({d['ceiling'] for d in N['by_aim']})
    fig, axs = plt.subplots(1, len(hs), figsize=(12.4, 4.5), dpi=200, sharey=True); x = np.arange(len(TILTS))
    for ax, h in zip(axs, hs):
        D = [[d for d in N['by_aim'] if d['ceiling'] == h and d['tilt'] == t][0] for t in TILTS]
        rated = np.array([d['room_rated'] for d in D]); ok = np.array([d['room_at_output'] for d in D]); best = int(np.argmax(ok))
        ax.plot(x, rated, color=INK2, linewidth=1.6, linestyle=(0, (4, 2.5)), zorder=2)
        ax.plot(x, ok, color=C[0], linewidth=2, marker='o', markersize=5.5, markeredgecolor='white', markeredgewidth=1.0, zorder=3)
        ax.scatter([x[best]], [ok[best]], s=120, facecolor='none', edgecolor=INK, linewidth=1.3, zorder=4)
        last = best == len(TILTS) - 1                                                    # the label goes under the circled point, where neither line runs
        ax.annotate(f"{TICK[TILTS[best]]}\n{D[best]['mw_median']:.0f} mW", xy=(x[best], ok[best]), xytext=(x[best] + (0.2 if last else 0), ok[best] - 0.13), ha='right' if last else 'center', va='top', fontsize=8.8, color=INK, linespacing=1.15)
        ax.set_title(f'{h:.1f} m ceiling'); ax.set_xticks(x); ax.set_xticklabels([TICK[t] for t in TILTS], rotation=90, fontsize=8.6); ax.set_ylim(0, 1.05); clean(ax)
    axs[0].set_ylabel('whole-room fluence rate (µW/cm²), median room')
    hd = [Line2D([], [], color=C[0], linewidth=2, marker='o', markersize=5.5, markeredgecolor='white', label='at the highest output that conforms'),
          Line2D([], [], color=INK2, linewidth=1.6, linestyle=(0, (4, 2.5)), label='at rated output, 98 mW (conforms only from the aim where the lines meet)'),
          Line2D([], [], marker='o', ls='', markerfacecolor='none', markeredgecolor=INK, markersize=9, label='best aim, with the output per fixture that conforms there')]
    fig.legend(handles=hd, frameon=False, fontsize=8.8, loc='upper left', bbox_to_anchor=(0.045, 0.905), ncol=3, columnspacing=2.0)
    fig.text(0.008, 0.955, 'The higher the ceiling, the lower the best aim: 20° above level under 2.4 m, level under 3.3 m and above', fontsize=12.2, color=INK, fontweight='semibold')
    fig.text(0.008, 0.012, 'Aim is the tilt from straight down; 60° is the fixture’s default. One kind of wall-mounted fixture (rated 98 mW, beam angle 62°), 0.15 m below the ceiling and never above 3.2 m;\n'
                           '324 rooms from 84 floor plans; median over the rooms at each ceiling height. Conforms: eight hours at the brightest point at 1.8 m does not exceed the ICNIRP limit (guv-calcs, no wall reflection).', **NOTE)
    fig.subplots_adjust(left=0.055, right=0.99, top=0.79, bottom=0.25, wspace=0.08); save(fig, 'fig1_aim.png')


def f2():
    """Equivalent air changes against aim in the three rooms where particles were tracked: at the highest output that conforms (blue) and at rated output (grey)."""
    N = R('r12_numbers.json')['pathogen']; T4 = (60, 75, 90, 105); x = np.arange(4)
    fig, axs = plt.subplots(1, 3, figsize=(9.6, 4.4), dpi=200, sharey=True)
    for ax, (room, ttl) in zip(axs, (('office', 'Office, 6 × 10 m, four fixtures'), ('classroom', 'Classroom, 9 × 7 m, four fixtures'), ('waiting', 'Waiting room, 5 × 8 m, two fixtures'))):
        P = N[room]; today = [[d for d in P['conds'] if d['tilt'] == t and d['what'] == 'today'][0] for t in T4]; full = [[d for d in P['conds'] if d['tilt'] == t and d['what'] == 'full'][0] for t in T4]
        ax.plot(x, [d['each'] for d in full], color=INK2, linewidth=1.6, linestyle=(0, (4, 2.5)), zorder=2)
        ax.plot(x, [d['each'] for d in today], color=C[0], linewidth=2, marker='o', markersize=6, markeredgecolor='white', markeredgewidth=1.0, zorder=3)
        ax.axhline(P['vent_ach'], color=C[1], linewidth=1.2, zorder=1)
        ax.set_title(f"{ttl}\nventilation {P['vent_ach']:g} air changes per hour", fontsize=9.8, linespacing=1.25); ax.set_xticks(x)
        ax.set_xticklabels([f"{TICK[t]}\n{d['mw']:.0f} mW" for t, d in zip(T4, today)], linespacing=1.3); ax.set_xlim(-0.35, 3.35); ax.set_ylim(0, 14); clean(ax)
    axs[0].set_ylabel('equivalent air changes per hour, SARS-CoV-2')
    h = [Line2D([], [], color=C[0], linewidth=2, marker='o', markersize=6, markeredgecolor='white', label='fixtures at the highest output that conforms (given under each aim)'),
         Line2D([], [], color=INK2, linewidth=1.6, linestyle=(0, (4, 2.5)), label='fixtures at rated output, 98 mW (conforms only at 15° up)'),
         Line2D([], [], color=C[1], linewidth=1.2, label='the room’s ventilation')]
    fig.legend(handles=h, frameon=False, fontsize=8.4, loc='upper left', bbox_to_anchor=(0.04, 0.915), ncol=3, columnspacing=1.2, handlelength=1.8)
    fig.text(0.01, 0.955, 'Aimed 15° above level, the fixtures clean about three times as much air as at their default aim', fontsize=12.2, color=INK, fontweight='semibold')
    fig.text(0.01, 0.012, 'Particles tracked in OpenFOAM air with a ceiling diffuser, 2.7 m ceilings, fixtures in the corners; rate constant 2.62 cm²/mJ; means of 10 or 20 simulated days.\n'
                          'Equivalent air changes: the extra ventilation that would cut the inhaled dose by as much as the fixtures did.', **NOTE)
    fig.subplots_adjust(left=0.07, right=0.99, top=0.76, bottom=0.21, wspace=0.08); save(fig, 'fig2_pathogen.png')


def f3():
    """Every room at its mounting-table row: the most exposed person's worst day in 250 as a percentage of the ICNIRP limit."""
    N = R('r12_numbers.json'); U = {}; rng = np.random.default_rng(12)
    for f in glob.glob(os.path.join(ROOT, 'results', 'v2_up', '*.json')): U.update(json.load(open(f)))
    hs = sorted({float(k.split('|')[1]) for k in N['table'] if k.startswith('few')})
    fig, ax = plt.subplots(figsize=(8.6, 5.2), dpi=200); xl = (-0.6, len(hs) - 0.4); top = 0
    for i, h in enumerate(hs):
        for grp, col, off in (('few', C[0], -0.17), ('many', C[1], 0.2)):
            T = N['table'][f'{grp}|{h}']; row = [d for d in T['rows'] if d['tilt'] == T['best']][0]
            v = np.array([100 * max(r['worst_by_day']['share']) * r['check18'] * row['setting'] for r in U.values() if 'meta' in r and abs(r['LZ'] - h) < 0.05 and r['tilt'] == row['tilt'] and ((r['n_fix'] <= 4) == (grp == 'few'))])
            assert len(v) == row['n'] and abs(v.max() - 100 * row['limit_high']) < 0.01, (h, grp, len(v), v.max())
            half = 0.14 if grp == 'few' else 0.07
            ax.scatter(i + off + rng.uniform(-half, half, len(v)), v, s=13, color=col, alpha=0.75, edgecolor='white', linewidth=0.3, zorder=3); top = max(top, v.max())
            ax.text(i + off, -6.5, f"{TICK[row['tilt']]}\n{row['mw']:.0f} mW", ha='center', va='top', fontsize=8.2, color=INK, linespacing=1.15)
    ax.plot(xl, [100, 100], color=INK, linewidth=2.0, zorder=2, solid_capstyle='butt'); ax.text(xl[0], 102.2, 'ICNIRP limit', fontsize=10, color=INK, fontweight='semibold')
    ax.set_xlim(*xl); ax.set_ylim(-3, 111); ax.set_yticks([0, 25, 50, 75, 100]); ax.set_yticklabels(['0%', '25%', '50%', '75%', '100%'])
    ax.set_xticks(range(len(hs))); ax.set_xticklabels([f'{h:.1f} m ceiling' for h in hs], fontsize=9.6, color=INK)
    for s in ('top', 'right', 'left'): ax.spines[s].set_visible(False)
    ax.grid(axis='y', color=GRID, linewidth=0.8); ax.set_axisbelow(True); ax.tick_params(length=0); ax.tick_params(axis='x', pad=38)
    h = [Line2D([], [], marker='o', ls='', color=C[0], markersize=5.5, label='rooms with up to four fixtures'), Line2D([], [], marker='o', ls='', color=C[1], markersize=5.5, label='rooms with five or more fixtures')]
    fig.legend(handles=h, frameon=False, fontsize=8.8, loc='upper left', bbox_to_anchor=(0.065, 0.885), ncol=2, columnspacing=1.6, handletextpad=0.4)
    fig.text(0.012, 0.955, f'At the aims and outputs of Table 1, no simulated occupant received more than {top:.0f}% of the ICNIRP limit', fontsize=12.2, color=INK, fontweight='semibold')
    fig.text(0.012, 0.917, 'Most exposed person’s worst day in 250, as a percentage of the limit. One dot per room; below each group, its aim and output per fixture.', fontsize=9.3, color=INK2)
    fig.text(0.012, 0.012, '324 rooms from 84 floor plans of eleven kinds; dose over the whole day (9 to 12 hours open) on the skin plane or the eye plane, whichever is closer to its limit; no wall reflection.', **NOTE)
    fig.subplots_adjust(left=0.07, right=0.985, top=0.83, bottom=0.22); save(fig, 'fig3_occupants.png')


if __name__ == '__main__':
    for n in (sys.argv[1:] or ['f1', 'f2', 'f3']):
        globals()[n](); print(n, 'written')
