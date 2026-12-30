"""The two pictures for the essay version of r13: a side view of a 2.7 m room through one wall-mounted fixture,
aimed at its default (60 degrees from straight down, dimmed until it conforms) and aimed 15 degrees above level at
rated output. 2026-12-20.

py paper/r13_essay_fig.py   (CPU, guv-calcs, well under a minute) -> paper/fig_r13/aim_down.png, aim_up.png, and
                            results/r13_essay_fig.json with the numbers the captions quote

Colour: the fluence rate in the air (guv-calcs' whole-room volume, 0.05 m cells along the beam and in height),
one hue, light to dark, the same scale in both pictures.
Line: where eight hours would reach the ICNIRP limit, by guv-calcs' own skin and eye planes moved to every height
from 0.05 to 2.5 m (the same planes the check uses at 1.8 m). No reflection.
"""
import os, sys, json, math, warnings
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import be_gentle; be_gentle.apply(quiet=True)
warnings.filterwarnings('ignore')
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LogNorm
from figures import INK, INK2, AXIS, ROOT

FIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fig_r13'); os.makedirs(FIG, exist_ok=True)
LX, LY, LZ = 6.0, 5.0, 2.7; X0, Y0, Z0 = 0.1, 2.5, 2.55; LIM = 23.438433760337755; RATED = 97.9362688821651
HS = [round(0.05 * i, 2) for i in range(1, 54)]                                  # plane heights, 0.05 to 2.65 m
CMAP = LinearSegmentedColormap.from_list('one_blue', ['#f4f8fd', '#bcd8f6', '#6faae9', '#257de0', '#14509c', '#0a2a57'])


def room_with(tilt):
    from guv_calcs import Room, Lamp
    t = math.radians(tilt); room = Room(x=LX, y=LY, z=LZ, units='meters', enable_reflectance=False)
    room.add_lamp(Lamp.from_keyword('aerolamp', lamp_id='L0', x=X0, y=Y0, z=Z0, aimx=X0 + math.sin(t), aimy=Y0, aimz=Z0 - math.cos(t)))
    room.add_standard_zones(); return room


def fields(tilt):
    """fluence rate in the vertical slice through the fixture (uW/cm2 at rated output) and the 8 h dose over the limit by the planes at every height"""
    room = room_with(tilt); V = room.calc_zones['WholeRoomFluence']; nx, ny, nz = round(LX / 0.05), round(LY / 0.1), round(LZ / 0.05); V.set_num_points(nx, ny, nz)
    for nm in ('SkinLimits', 'EyeLimits'): room.remove_calc_zone(nm)
    room.calculate(); v = np.asarray(V.get_values(), float); assert v.shape == (nx, ny, nz), v.shape
    c = np.asarray(V.geometry.coords, float).reshape(-1, 3); ys = np.unique(np.round(c[:, 1], 6)); j = np.argsort(np.abs(ys - Y0))[:2]
    assert abs(abs(ys[j[0]] - Y0) - abs(ys[j[1]] - Y0)) < 1e-6, ys[j]           # the two cells either side of the fixture's own plane
    F = v[:, j, :].mean(axis=1)                                                   # (x, z)
    room = room_with(tilt); room.remove_calc_zone('WholeRoomFluence'); D = []; px = None
    for h in HS:
        for nm in ('SkinLimits', 'EyeLimits'): room.calc_zones[nm].set_height(h)
        room.calculate(); row = None
        for nm in ('SkinLimits', 'EyeLimits'):
            Z = room.calc_zones[nm]; val = np.asarray(Z.get_values(), float).reshape(-1); cc = np.asarray(Z.geometry.coords, float).reshape(-1, 3)
            yy = np.unique(np.round(cc[:, 1], 6)); jj = yy[np.argsort(np.abs(yy - Y0))[:2]]; m = np.isin(np.round(cc[:, 1], 6), jj)
            xs = np.unique(np.round(cc[m, 0], 6)); line = np.array([val[m][np.round(cc[m, 0], 6) == x].mean() for x in xs]) / LIM
            row = line if row is None else np.maximum(row, line); px = xs
        D.append(row)
        if h == 1.8: at18 = (float(row.max()), float(px[int(np.argmax(row))]))
    return F, np.array(D).T, px, at18                                             # D: (x, height)


def draw(name, title, F, D, px, scale, tilt, note):
    fig = plt.figure(figsize=(8.6, 4.55), dpi=200); ax = fig.add_axes([0.075, 0.25, 0.89, 0.63])
    im = ax.imshow(np.clip(F * scale, 0.02, None).T, origin='lower', extent=(0, LX, 0, LZ), cmap=CMAP, norm=LogNorm(0.02, 20), interpolation='bilinear', aspect='equal')   # below 0.02 (outside the beam) is drawn as 0.02
    cs = ax.contour(px, HS, (D * scale).T, levels=[1.0], colors=[INK], linewidths=1.5)
    ax.plot([0, LX], [1.8, 1.8], color=INK, linewidth=1.0, linestyle=(0, (5, 3)))
    ax.text(LX - 0.06, 1.74, 'head height, 1.8 m', ha='right', va='top', fontsize=9, color=INK)
    t = math.radians(tilt); ux, uz = math.sin(t), -math.cos(t)
    ax.add_patch(plt.Rectangle((0.0, Z0 - 0.07), 0.16, 0.14, facecolor=INK, edgecolor='white', linewidth=0.8, zorder=5))
    ax.annotate('', xy=(X0 + 0.52 * ux, Z0 + 0.52 * uz), xytext=(X0 + 0.1 * ux, Z0 + 0.1 * uz), arrowprops=dict(arrowstyle='-|>', color='white', linewidth=1.6), zorder=6)   # the tip stays inside the axes at both aims (an arrow whose tip is outside is not drawn)
    ax.text(note[0], note[1], note[2], fontsize=9, color=INK, ha='left', va='center', bbox=dict(facecolor='white', edgecolor='none', alpha=0.78, pad=1.5))
    ax.set_xlim(0, LX); ax.set_ylim(0, LZ); ax.set_xticks(range(0, 7)); ax.set_yticks([0, 1, 1.8, 2.7]); ax.set_yticklabels(['0', '1', '1.8', '2.7'])
    ax.set_xlabel('distance from the wall the fixture is on, m'); ax.set_ylabel('height, m'); ax.tick_params(length=0)
    for s in ax.spines.values(): s.set_edgecolor(AXIS)
    ax.set_title(title, loc='left', fontsize=11.5, color=INK, pad=8)
    cax = fig.add_axes([0.33, 0.085, 0.38, 0.028]); cb = fig.colorbar(im, cax=cax, orientation='horizontal'); cb.set_ticks([0.03, 0.1, 0.3, 1, 3, 10]); cb.set_ticklabels(['0.03', '0.1', '0.3', '1', '3', '10'])
    cb.outline.set_edgecolor(AXIS); cax.tick_params(length=0, labelsize=8.5, colors=INK2); fig.text(0.32, 0.098, '222 nm fluence rate in the air, µW/cm²', ha='right', va='center', fontsize=9, color=INK2)
    fig.savefig(os.path.join(FIG, name)); plt.close(fig)


if __name__ == '__main__':
    out = {}
    Fd, Dd, px, (c60, x60) = fields(60); Fu, Du, _, (c105, x105) = fields(105)
    s60 = 1 / c60; s105 = 1.0; assert c105 <= 1, c105
    cell = lambda F: (float(F[:, :36].mean()), float(F[:, 36:].mean()))          # below and above 1.8 m in the slice
    out = dict(room=[LX, LY, LZ], fixture_z=Z0, default=dict(check_at_rated=c60, mw=RATED * s60, brightest_x=x60, slice_below_above=[v * s60 for v in cell(Fd)]),
               up15=dict(check_at_rated=c105, mw=RATED, brightest_x=x105, slice_below_above=list(cell(Fu))))
    json.dump(out, open(os.path.join(ROOT, 'results', 'r13_essay_fig.json'), 'w'), indent=1); print(json.dumps(out, indent=1))
    draw('aim_down.png', f'Aimed down (the default), dimmed to {RATED * s60:.0f} mW so the brightest spot at head height passes', Fd, Dd, px, s60, 60,
         (1.45, 2.2, 'inside this line, eight hours\nwould exceed the limit'))
    draw('aim_up.png', 'Aimed 15° above level, at its rated 98 mW', Fu, Du, px, s105, 105, (3.85, 2.2, 'inside this line, eight hours\nwould exceed the limit'))
    print('wrote', FIG)
