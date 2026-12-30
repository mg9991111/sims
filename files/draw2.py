"""Plan view of a second-generation room (rooms2.py) with one simulated day (people2.py) drawn on it, so the room and
the movement can be judged by eye. 2026-12-18.

py draw2.py plan [plan ...] [--seed N]  ->  out/v2_plans/<plan>_<kind>.png   (the kind is in the name because Windows
                                            file names ignore capitals: v2W00, a ward, and v2w00, a waiting room, would be one file)
Drawn: walls, door, seats, the places listed as all-day places, the room's fixed standing spots, the wall fixtures with
the line to where each beam's centre comes down to seated head height (1.3 m) at a 2.7 m ceiling (3.3 m in the tall
rooms), the ceiling fixtures of the other mounting, and for every person in the room ten minutes or more: a disc at
each place they stayed (area = time there) and faint lines where they walked.
Colours: slots 1 to 3 of the validated default palette (blue staff, orange fixtures, aqua everyone else).
"""
import os, sys, math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import rooms2
from people2 import make_day2

BLUE, ORANGE, AQUA, INK, MUTED, GRID = '#257de0', '#f47230', '#00b894', '#222222', '#6b6b6b', '#d9d9d9'
NAMES = dict(office='Open office', classroom='Classroom', waiting='Waiting room', lobby='Lobby', shop='Shop', restaurant='Restaurant', hall='Hall', exam='Consulting room',
             ward='Ward bay', dental='Dental bays', infusion='Infusion bays')


def draw(plan, seed=2000):
    R = [s for s in rooms2.rooms() if s['plan'] == plan]; want = 3.3 if R[0]['kind'] in ('lobby', 'shop', 'restaurant', 'hall') else 2.7
    s = next(x for x in R if x['layout'] == 'wall' and x['lamp_key'] == 'aerolamp' and x['LZ'] == want); c = next(x for x in R if x['layout'] == 'ceiling' and x['LZ'] == want)
    LX, LY = s['LX'], s['LY']; d = make_day2(s, seed); pr = d['present']; lab = d['label']; keep = np.flatnonzero(pr.sum(0) >= 600)
    w = 9.0; fig, ax = plt.subplots(figsize=(w + 3.4, max(4.2, w * LY / LX * 0.98 + 1.1)), dpi=130)
    ax.add_patch(plt.Rectangle((0, 0), LX, LY, fill=False, ec=INK, lw=2.2, zorder=5))
    for q in s.get('seats', []): ax.add_patch(plt.Rectangle((q['x'] - 0.2, q['y'] - 0.2), 0.4, 0.4, fc='#eeeeee', ec='#b5b5b5', lw=0.6, zorder=1))
    for b in s.get('beds', []): ax.add_patch(plt.Rectangle((b['x'] - (0.3 if b['gaze'][0] > 0 else 1.7), b['y'] - 0.45), 2.0, 0.9, fc='#f3f3f3', ec='#b5b5b5', lw=0.6, zorder=1))
    for b in s.get('chairs', []): ax.add_patch(plt.Rectangle((b['x'] - (0.3 if b['gaze'][0] > 0 else 1.5), b['y'] - 0.35), 1.8, 0.7, fc='#f3f3f3', ec='#b5b5b5', lw=0.6, zorder=1))
    if s.get('couch'):
        cc = s['couch']; y0 = cc['y'] - 0.3 if cc['along'] > 0 else cc['y'] - 1.6; ax.add_patch(plt.Rectangle((cc['x'] - 0.33, y0), 0.65, 1.9, fc='#f3f3f3', ec='#b5b5b5', lw=0.6, zorder=1))
        ax.annotate('couch', (cc['x'], y0 + 0.95), fontsize=7.5, color=MUTED, ha='center', va='center', rotation=90)
    for nm in ('desk', 'desk2', 'tech', 'teacher_desk'):
        if s.get(nm): ax.add_patch(plt.Rectangle((s[nm]['x'] - 0.2, s[nm]['y'] - 0.2), 0.4, 0.4, fc='#eeeeee', ec='#b5b5b5', lw=0.6, zorder=1))
    for t in s.get('tables', []): ax.add_patch(plt.Circle((t['x'], t['y']), 0.38, fc='#f6f6f6', ec='#c9c9c9', lw=0.6, zorder=0))
    if s.get('counter'): ax.plot([s['counter']['x0'], s['counter']['x1']], [s['counter']['y'] - 0.45] * 2, color='#b5b5b5', lw=5, solid_capstyle='butt', zorder=1)
    for x0, y0, wd, ln in s.get('shelving', []): ax.add_patch(plt.Rectangle((x0, y0), wd, ln, fc='#ececec', ec='#b5b5b5', lw=0.6, zorder=1))
    for sp in s.get('spots', []):
        ax.plot(sp['x'], sp['y'], marker='x', color=MUTED, ms=5, mew=1.0, zorder=2)
        if not sp['name'].startswith('shelf'): ax.annotate(sp['name'], (sp['x'], sp['y']), xytext=(5, 4), textcoords='offset points', fontsize=7.5, color=MUTED, zorder=2)
    P = rooms2.all_day_places(s)
    ring = [p for p in P if p[2] != 'stand' or len(P) <= 60]; dots = [p for p in P if not (p[2] != 'stand' or len(P) <= 60)]          # areas (guard, stage, teacher) as small dots
    if ring: ax.scatter([p[0] for p in ring], [p[1] for p in ring], s=150, facecolors='none', edgecolors=INK, linewidths=1.1, zorder=6)
    if dots: ax.scatter([p[0] for p in dots], [p[1] for p in dots], s=5, color=INK, alpha=0.30, linewidths=0, zorder=2)
    ax.plot(*s['door'], marker='s', color=INK, ms=7, zorder=6); ax.annotate('door', s['door'], xytext=(7, 7), textcoords='offset points', fontsize=8, color=INK)
    for l in c['lamps']: ax.plot(l['x'], l['y'], marker='o', mfc='white', mec=ORANGE, mew=1.6, ms=9, zorder=7)
    for l in s['lamps']:
        ax_, ay_ = l['aimx'] - l['x'], l['aimy'] - l['y']; ah = math.hypot(ax_, ay_); Ld = (l['z'] - 1.3) * ah / max(l['z'] - l['aimz'], 1e-6)
        ex, ey = l['x'] + ax_ / ah * Ld, l['y'] + ay_ / ah * Ld
        ax.plot([l['x'], ex], [l['y'], ey], color=ORANGE, lw=1.4, ls=(0, (4, 3)), zorder=7); ax.plot(l['x'], l['y'], marker='^', color=ORANGE, ms=11, mec='white', mew=1.0, zorder=8)
    n_staff = 0
    for j in keep:
        staff = lab[j].startswith('staff') or lab[j] in ('worker', 'worker, standing desk', 'teacher'); n_staff += staff; col = BLUE if staff else AQUA
        xy = d['xy'][pr[:, j], j]; step = np.hypot(*(xy[1:] - xy[:-1]).T); mv = np.concatenate([[False], step > 0.3])
        if staff or len(keep) < 60: ax.plot(xy[:, 0], xy[:, 1], color=col, lw=0.5, alpha=0.10 if staff else 0.05, zorder=3)
        q = np.round(xy[~mv] / 0.25).astype(int); cells, cnt = np.unique(q, axis=0, return_counts=True); m = cnt / 60.0; big = m >= 1.0
        ax.scatter(cells[big, 0] * 0.25, cells[big, 1] * 0.25, s=3 + 2.2 * m[big], color=col, alpha=0.45 if staff else 0.30, linewidths=0, zorder=4 if staff else 3)
    ax.set_xlim(-0.35, LX + 0.35); ax.set_ylim(-0.35, LY + 0.35); ax.set_aspect('equal'); ax.tick_params(labelsize=8, colors=MUTED, length=0)
    for sp in ax.spines.values(): sp.set_visible(False)
    ax.set_xlabel('metres', fontsize=8.5, color=MUTED)
    hrs = pr[:, keep].sum(0) / 3600
    ax.set_title(f"{NAMES[s['kind']]} {plan}, {LX} x {LY} m, open {s['day_h']} hours: one simulated day", fontsize=12, color=INK, loc='left', pad=26)
    ax.annotate(f"{len(keep)} people were in the room ten minutes or more, {n_staff} of them staff or workers; the longest stay was {hrs.max():.1f} h. "
                f"{len(s['lamps'])} wall or {len(c['lamps'])} ceiling fixtures ({s['m2_per_fixture']} m2 of floor each).", xy=(0, 1), xycoords='axes fraction', xytext=(0, 7), textcoords='offset points',
                fontsize=8.5, color=MUTED, va='bottom')
    H = [Line2D([], [], marker='o', ls='', color=BLUE, alpha=0.6, ms=11, label='staff or workers: a disc where\nthey stayed, bigger = longer'),
         Line2D([], [], marker='o', ls='', color=AQUA, alpha=0.5, ms=11, label='everyone else'),
         Line2D([], [], marker='^', ls=(0, (4, 3)), color=ORANGE, ms=10, mec='white', label=f"wall fixture, tilt {s['tilt']}; the line ends\nwhere the beam centre reaches\nseated head height"),
         Line2D([], [], marker='o', ls='', mfc='white', mec=ORANGE, mew=1.6, ms=9, label='ceiling fixture (the other\nmounting that was run)'),
         Line2D([], [], marker='o', ls='', mfc='none', mec=INK, mew=1.1, ms=11, label='listed as an all-day place\n(small dots: an all-day area)'),
         Line2D([], [], marker='s', ls='', mfc='#eeeeee', mec='#b5b5b5', ms=8, label='seat, bed or chair'),
         Line2D([], [], marker='x', ls='', color=MUTED, ms=6, label='fixed place to stand')]
    ax.legend(handles=H, loc='upper left', bbox_to_anchor=(1.01, 1.0), frameon=False, fontsize=8.5, labelcolor=INK, handletextpad=0.8, labelspacing=1.0)
    os.makedirs('out/v2_plans', exist_ok=True); fn = f"out/v2_plans/{plan}_{s['kind']}.png"; fig.savefig(fn, bbox_inches='tight', facecolor='white'); plt.close(fig); return fn


if __name__ == '__main__':
    a = sys.argv[1:]; seed = 2000
    if '--seed' in a: i = a.index('--seed'); seed = int(a[i + 1]); a = a[:i] + a[i + 2:]
    for p in a: print(draw(p, seed))
