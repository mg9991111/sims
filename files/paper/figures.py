"""Figures for the paper draft, from the saved results. py figures.py [1 2 3 4 5 6]   -> paper/fig/figN_*.png
Colours: the dataviz reference palette in its fixed order (blue, orange, aqua, yellow); grey for reference marks.
"""
import os, sys, json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); FIG = os.path.join(HERE, 'fig'); os.makedirs(FIG, exist_ok=True)
INK, INK2, GRID, AXIS = '#191919', '#666666', '#e7e7e7', '#c2c2c2'
C = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac']
plt.rcParams.update({'font.family': 'Segoe UI', 'font.size': 10.5, 'text.color': INK, 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2,
                     'axes.edgecolor': AXIS, 'axes.titlesize': 11.5, 'axes.titlecolor': INK, 'axes.titlelocation': 'left'})
R = lambda *p: json.load(open(os.path.join(ROOT, 'results', *p)))


def clean(ax, grid='y'):
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    ax.grid(axis=grid, color=GRID, linewidth=0.8); ax.set_axisbelow(True); ax.tick_params(length=0)


def fig1():
    rows = R('sweep.json'); mounts = ['corner level', 'corner tilt 60', 'ceiling down', 'corner tilt 30']
    names = {'corner level': 'corner, level aim', 'corner tilt 60': 'corner, tilted 60° from down', 'ceiling down': 'ceiling, straight down', 'corner tilt 30': 'corner, tilted 30° from down'}
    fig, ax = plt.subplots(figsize=(7.2, 4.4), dpi=200); hs = [2.4, 2.7, 3.0, 3.6]
    for i, m in enumerate(mounts):
        v = [[100 * r['fp_stand_shoulder'] for r in rows if r['mount'] == m and r['ceiling'] == h] for h in hs]
        med = [np.median(x) for x in v]; lo = [np.min(x) for x in v]; hi = [np.max(x) for x in v]
        ax.fill_between(hs, lo, hi, color=C[i], alpha=0.10, linewidth=0)
        ax.plot(hs, med, color=C[i], linewidth=2, marker='o', markersize=6, markeredgecolor='white', markeredgewidth=1.2)
        ax.text(3.63, med[-1], names[m], color=INK, va='center', fontsize=9.5)
    ax.set_yscale('log'); ax.set_yticks([1, 2, 5, 10, 20, 50]); ax.set_yticklabels(['1%', '2%', '5%', '10%', '20%', '50%'])
    ax.set_xticks(hs); ax.set_xticklabels([f'{h} m' for h in hs]); ax.set_xlim(2.33, 4.55); ax.set_ylim(0.7, 60)
    ax.set_xlabel('ceiling height'); ax.set_ylabel('floor-average reading as a share of the peak')
    clean(ax); ax.set_title('Floor-average horizontal irradiance as a share of the peak, 6 x 10 m room')
    fig.text(0.01, 0.005, '6 x 10 m room, 352 layouts: 11 lamp files, 2 or 4 lamps. Line = median, band = full range. Horizontal irradiance at 1.5 m over the peak at 1.8 m.', color=INK2, fontsize=7.8)
    fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(os.path.join(FIG, 'fig1_layout_sweep.png')); plt.close(fig)


def fig2():
    fig, axs = plt.subplots(1, 2, figsize=(9.6, 4.5), dpi=200, sharey=True)
    for ax, tag, ttl in zip(axs, ('std', 'var'), ('Ordinary days', 'Varied days')):
        D = R(f'badge_multi_{tag}.json'); groups = {'T60': ('corners, tilt 60', C[0]), 'down': ('ceiling, straight down', C[1])}
        for lay, (lab, col) in groups.items():
            x = [100 * v['meta']['floor_over_peak'] for k, v in D.items() if f'__{lay}__' in k]; y = [100 * v['badge']['rate']['mean'] for k, v in D.items() if f'__{lay}__' in k]
            ax.scatter(x, y, s=34, color=col, edgecolor='white', linewidth=0.8, label=lab, zorder=3)
        ax.plot([0, 14], [0, 14], color=AXIS, linewidth=1.2, zorder=1); ax.text(12.3, 13.0, 'equal', color=INK2, fontsize=8.5, rotation=40)
        wx = [100 * v['meta']['floor_over_peak'] for k, v in D.items() if k.startswith('waiting__down')]; wy = [100 * v['badge']['rate']['mean'] for k, v in D.items() if k.startswith('waiting__down')]
        wx, wy = np.array(wx), np.array(wy); lo = wx < 6
        ax.text(9.2, 0.75, 'waiting room under two\ncentre-line downlights:\npeople sit outside the beams', fontsize=8.3, color=INK2, va='center')
        for sel in (lo, ~lo):
            ax.plot([wx[sel].mean() + 0.35, 9.05], [wy[sel].mean() - 0.05, 0.9 if sel is lo else 1.35], color=AXIS, linewidth=0.9, zorder=1)
        ax.set_xlim(0, 14); ax.set_ylim(0, 14); ax.set_xlabel('floor average / peak, no people (%)'); clean(ax, 'both'); ax.set_title(ttl)
    axs[0].set_ylabel('mean badge reading / peak, with people (%)'); axs[0].legend(frameon=False, loc='upper left', fontsize=9)
    fig.suptitle('Mean shoulder-badge ratio of the simulated people against the floor-average ratio of the same set-up', x=0.01, ha='left', fontsize=11.5, color=INK)
    fig.text(0.01, 0.005, '66 set-ups (3 rooms x 2 layouts x 11 lamp files), 200 simulated days each.', color=INK2, fontsize=7.8)
    fig.tight_layout(rect=(0, 0.03, 1, 0.94)); fig.savefig(os.path.join(FIG, 'fig2_badge_vs_floor_average.png')); plt.close(fig)


def fig3():
    D = {t: R(f'badge_multi_{t}.json') for t in ('std', 'var')}
    fig, ax = plt.subplots(figsize=(7.4, 4.3), dpi=200); rooms = ['office', 'classroom', 'waiting']; x0 = 0
    for ri, room in enumerate(rooms):
        for ti, (t, col) in enumerate((('std', C[0]), ('var', C[1]))):
            v = []
            for k, r in D[t].items():
                if not k.startswith(room + '__T60'): continue
                m = r['meta']; w = max(r['skin_h']['worst_mj']['max'] / m['icnirp'][0], r['eye_worst']['worst_mj']['max'] / m['icnirp'][1]) / r['check_icnirp']
                v.append(100 * w)
            xs = ri + (ti - 0.5) * 0.32 + np.linspace(-0.09, 0.09, len(v))
            ax.scatter(xs, sorted(v), s=30, color=col, edgecolor='white', linewidth=0.8, zorder=3, label=('ordinary days' if t == 'std' else 'varied days') if ri == 0 else None)
    ax.axhline(100, color=INK, linewidth=1.2); ax.text(2.46, 101.5, 'the room check itself', ha='right', fontsize=8.8, color=INK)
    ax.set_xticks(range(3)); ax.set_xticklabels(['office', 'classroom', 'waiting room']); ax.set_ylim(0, 108); ax.set_yticks([0, 20, 40, 60, 80, 100]); ax.set_yticklabels([f'{y}%' for y in (0, 20, 40, 60, 80, 100)])
    ax.set_ylabel('worst person-day in 200 days,\nas a share of the room-check dose'); clean(ax); ax.legend(frameon=False, loc='upper left', fontsize=9, bbox_to_anchor=(0, 0.93))
    ax.set_title('Most exposed person-day as a share of the room-check dose (corner lamps, tilted 60°)')
    fig.text(0.01, 0.005, 'Corner lamps tilted 60°, one dot per lamp file (11). Standard planes at the head: horizontal, and vertical toward the lamps.', color=INK2, fontsize=7.8)
    fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(os.path.join(FIG, 'fig3_worst_person.png')); plt.close(fig)


def fig4():
    fig, ax = plt.subplots(figsize=(7.6, 3.9), dpi=200)
    rows = [('All 24 chair bays', 0.31, 0.37), ('Two central rows of chairs', 0.53, 0.64)]
    rows2 = [('All 24 chair bays', 0.37, 0.41), ('Two central rows of chairs', 0.63, 0.69)]   # welch_clinic/clinic_ies_more.py, seated 1.1 m to standing 1.4 m
    y = 0; ticks = []
    for lab, lo, hi in rows:
        if lo == hi: ax.scatter([lo], [y], s=60, color=C[0], zorder=3)
        else: ax.plot([lo, hi], [y, y], color=C[0], linewidth=7, solid_capstyle='round')
        ticks.append((y, lab + "\n(authors' maps)")); y += 1
    for lab, lo, hi in rows2:
        ax.plot([lo, hi], [y, y], color=C[1], linewidth=7, solid_capstyle='round'); ticks.append((y, lab + "\n(recomputed from the authors' fixture file)")); y += 1
    ax.plot([0.33, 1.42], [y, y], color=INK2, linewidth=2); ax.scatter([0.88], [y], s=70, color=INK, zorder=3); ticks.append((y, 'Shoulder badges measured\n(17 films: range and mean)'))
    ax.set_yticks([t[0] for t in ticks]); ax.set_yticklabels([t[1] for t in ticks], fontsize=8.8); ax.invert_yaxis(); ax.set_xlim(0, 1.5)
    ax.set_xlabel('reading at shoulder height, µW/cm² (models tied to the measured peak of 3.98)'); clean(ax, 'x')
    fig.suptitle('Dental clinic: shoulder-height irradiance from two models and from the badges', x=0.01, ha='left', fontsize=11.5, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.95)); fig.savefig(os.path.join(FIG, 'fig4_clinic.png')); plt.close(fig)


def fig5():
    P = None; fig, axs = plt.subplots(1, 3, figsize=(10.4, 4.0), dpi=200, sharey=True)
    for ax, room, ttl in zip(axs, ('office', 'classroom', 'waiting'), ('Office, 4 lamps', 'Classroom, 4 lamps', 'Waiting room, 2 lamps')):
        D = R(f'effect_{room}_mix.json'); ks = np.array(D['ks']); lv = D['levels']; P = D['pathogens']
        inh = np.mean([np.array(s['inhaled']) for s in D['seeds'].values()], 0)          # [K, C]
        for ci, (i, lab) in enumerate(((5, 'full output'), (3, '40% of full'), (1, 'ICNIRP room-check level (13 to 14%)'))):
            cut = 100 * (1 - inh[:, i] / inh[:, 0]); o = np.argsort(ks)
            ax.plot(ks[o], cut[o], color=C[ci], linewidth=2, marker='o', markersize=5, markeredgecolor='white', markeredgewidth=1)
            if room == 'waiting': ax.text(ks[o][-1] * 1.08, cut[o][-1], lab, fontsize=8.6, va='center', color=INK)
        ax.set_xscale('log'); ax.set_xticks([0.5, 1, 2, 5, 10, 20]); ax.set_xticklabels(['0.5', '1', '2', '5', '10', '20']); ax.set_ylim(0, 100)
        ax.set_xlabel('susceptibility k, cm²/mJ'); clean(ax); ax.set_title(ttl)
        if room == 'waiting': ax.set_xlim(0.33, 120)
    axs[0].set_ylabel('cut in inhaled dose against no lamps (%)')
    fig.suptitle('Cut in inhaled pathogen dose against lamps off, by susceptibility and lamp level', x=0.01, ha='left', fontsize=11.5, color=INK)
    fig.text(0.01, 0.005, 'GPU-solver air, ceiling supply and return, mean of the simulated days. k from 0.41 (MS2 phage in saliva) to 20.8 (S. aureus); SARS-CoV-2 2.62; OC43 5.9 to 12.4.', color=INK2, fontsize=7.8)
    fig.tight_layout(rect=(0, 0.03, 1, 0.93)); fig.savefig(os.path.join(FIG, 'fig5_effect_by_pathogen.png')); plt.close(fig)


def fig6():
    rooms = [('office', 'Office, 4 lamps'), ('classroom', 'Classroom, 4 lamps'), ('waiting', 'Waiting room, 2 lamps')]
    models = [('standin', 'Stand-in air (plumes + diffusion)'), ('mix', 'Our solver, ceiling supply'), ('mix_replay', '  same, moving air replayed'), ('mix_dx05', '  same, 0.05 m cells'),
              ('mix_long', '  same, 90 min spin-up'), ('mix_fds', 'FDS, ceiling supply'), ('disp', 'Our solver, floor supply')]
    fig, axs = plt.subplots(1, 3, figsize=(10.6, 3.9), dpi=200, sharey=True)
    for ax, (r, ttl) in zip(axs, rooms):
        for mi, (m, lab) in enumerate(models):
            p = os.path.join(ROOT, 'results', f'effect_{r}_{m}.json')
            if not os.path.exists(p):
                ax.text(50, mi, 'not run', ha='center', va='center', fontsize=8, color=AXIS); continue
            D = json.load(open(p)); ki = D['ks'].index(8.4); inh = np.array([s['inhaled'] for s in D['seeds'].values()])[:, ki, :]
            for ci, (lv, lab2) in enumerate(((5, 'full output'), (1, 'room-check level'))):
                per = 100 * (1 - inh[:, lv] / inh[:, 0]); mean = 100 * (1 - inh[:, lv].mean() / inh[:, 0].mean())
                ax.plot([per.min(), per.max()], [mi, mi], color=C[ci], linewidth=2.2, alpha=0.35, solid_capstyle='round', zorder=2)
                ax.scatter([mean], [mi], s=42, color=C[ci], edgecolor='white', linewidth=1, zorder=3, label=lab2 if mi == 0 else None)
                ax.text(mean, mi - 0.33, f'{mean:.0f}', ha='center', fontsize=7.6, color=INK)
        ax.set_xlim(0, 104); ax.set_xticks([0, 25, 50, 75, 100]); ax.set_title(ttl); clean(ax, 'x'); ax.set_xlabel('cut in inhaled dose (%)')
    axs[0].set_yticks(range(len(models))); axs[0].set_yticklabels([m[1] for m in models], fontsize=9, ha='left'); axs[0].tick_params(axis='y', pad=150)
    axs[0].set_ylim(len(models) - 0.5, -0.85)
    h, l = axs[0].get_legend_handles_labels(); fig.legend(h, l, frameon=False, fontsize=9, loc='upper right', bbox_to_anchor=(0.995, 0.935), ncol=2)
    fig.suptitle('Cut in inhaled pathogen dose under each air model (k = 8.4 cm²/mJ)', x=0.01, ha='left', fontsize=11.5, color=INK)
    fig.text(0.01, 0.005, 'k = 8.4 cm²/mJ. Dot = mean of the simulated days, faint bar = range over days (one day for the replay).', color=INK2, fontsize=7.8)
    fig.tight_layout(rect=(0, 0.03, 1, 0.93)); fig.savefig(os.path.join(FIG, 'fig6_air_models.png')); plt.close(fig)


def fig7():
    """Room size next to ceiling height: the layout number in three footprints."""
    fig, axs = plt.subplots(1, 3, figsize=(10.2, 3.9), dpi=200, sharey=True); hs = [2.4, 2.7, 3.0, 3.6]
    mounts = [('corner level', 'corner, level aim'), ('corner tilt 60', 'corner, tilted 60°'), ('ceiling down', 'ceiling, straight down'), ('corner tilt 30', 'corner, tilted 30°')]
    for ax, (f, ttl) in zip(axs, (('sweep_4x5.json', '4 x 5 m room'), ('sweep.json', '6 x 10 m room'), ('sweep_12x15.json', '12 x 15 m room'))):
        rows = R(f)
        for i, (m, lab) in enumerate(mounts):
            med = [100 * np.median([r['fp_stand_shoulder'] for r in rows if r['mount'] == m and r['ceiling'] == h]) for h in hs]
            ax.plot(hs, med, color=C[i], linewidth=2, marker='o', markersize=5.5, markeredgecolor='white', markeredgewidth=1.1, label=lab)
        ax.set_yscale('log'); ax.set_yticks([0.5, 1, 2, 5, 10, 20, 50]); ax.set_yticklabels(['0.5%', '1%', '2%', '5%', '10%', '20%', '50%']); ax.set_ylim(0.4, 70)
        ax.set_xticks(hs); ax.set_xticklabels([f'{h}' for h in hs]); ax.set_xlabel('ceiling height, m'); clean(ax); ax.set_title(ttl)
    axs[0].set_ylabel('floor average / peak'); axs[2].legend(frameon=False, fontsize=8.6, loc='lower right')
    fig.suptitle('Floor-average ratio in three room sizes, with the same two or four lamps', x=0.01, ha='left', fontsize=11.5, color=INK)
    fig.text(0.01, 0.005, 'Median over 11 lamp files and both lamp counts (2 and 4); 352 layouts per room size.', color=INK2, fontsize=7.8)
    fig.tight_layout(rect=(0, 0.03, 1, 0.93)); fig.savefig(os.path.join(FIG, 'fig7_room_size.png')); plt.close(fig)


if __name__ == '__main__':
    which = sys.argv[1:] or ['1', '2', '3', '4']
    for n in which:
        globals()[f'fig{n}'](); print('figure', n, 'written')
