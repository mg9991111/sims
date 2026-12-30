"""results/summary.json -> results/radar_icnirp_fluence.png (three rooms side by side)."""
import json, os
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, 'results', 'summary.json')))
ROOMS = [('office_4L_T60_s1_D0.02.npz', 'Open office, 8 people\n4 lamps, TILT 60'),
         ('classroom_4L_T60_s1_D0.02.npz', 'Classroom, 24 + teacher\n4 lamps, TILT 60'),
         ('waiting_2L_T60_s1_D0.02.npz', 'Waiting room, receptionist + visitors\n2 lamps, TILT 60')]
BARS = [('static', 'Fixed dim level\n(ICNIRP room check)'), ('lp_2d_anon', '2D radar,\nno identities'),
        ('lp_2d', '2D radar,\nidentities kept'), ('lp_ideal', 'Ideal radar'), ('full', 'Full output\n(over ICNIRP)')]
BLUE, GREY, INK, MUTED = '#257de0', '#b5b5b5', '#191919', '#666666'

fig, axes = plt.subplots(1, 3, figsize=(15, 5.2), dpi=130, sharex=True)
for ax, (f, title) in zip(axes, ROOMS):
    rows = {w['name']: w for w in R[f]['rows']}
    ys = range(len(BARS))[::-1]
    for y, (name, lab) in zip(ys, BARS):
        w = rows[name]
        ax.barh(y, w['F_occ'], height=0.58, color=GREY if name == 'full' else BLUE)
        ax.text(w['F_occ'] + 0.03, y, f"{w['F_occ']:.2f}   ({w['dose_cut_pct']:.0f}% less inhaled)", va='center', fontsize=10.5, color=INK)
    ax.set_yticks(list(ys)); ax.set_yticklabels([b[1] for b in BARS] if ax is axes[0] else [''] * len(BARS), fontsize=10.5, color=INK)
    ax.set_title(title, fontsize=11.5, color=INK, loc='left')
    ax.set_xlim(0, 2.25); ax.set_xlabel('Room-mean fluence rate while occupied, µW/cm²', fontsize=10, color=MUTED)
    for s in ('top', 'right', 'left'): ax.spines[s].set_visible(False)
    ax.spines['bottom'].set_color('#cccccc'); ax.tick_params(axis='y', length=0); ax.tick_params(axis='x', colors=MUTED, labelsize=9)
    ax.xaxis.grid(True, color='#eeeeee'); ax.set_axisbelow(True)
fig.suptitle('Far-UVC fluence a room keeps when every occupant stays inside the ICNIRP 8 h limit (Aerolamp at 2.6 m, 2.7 m ceiling)',
             fontsize=13, color=INK, x=0.01, ha='left')
fig.text(0.01, 0.005, 'Simulation, one 8 h day per room. Lamp field: guv-calcs Aerolamp file, 97.9 mW. "Less inhaled" = cut in infectious dose breathed by the '
         'susceptible occupants vs no far-UVC, particle model, susceptibility 8.4 cm²/mJ (Illuminate\'s coronavirus figure).', fontsize=8.5, color=MUTED)
fig.tight_layout(rect=(0, 0.035, 1, 0.94))
out = os.path.join(HERE, 'results', 'radar_icnirp_fluence.png'); fig.savefig(out, facecolor='white'); print(out)
