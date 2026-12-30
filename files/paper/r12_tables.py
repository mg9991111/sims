"""Supplement tables for draft r12, from results/r12_numbers.json (r12_numbers.py).
py r12_tables.py   -> paper/r12_supplement.md, built from paper/r12_supplement_src.md by replacing each {{name}} marker with its table
"""
import os, re, json

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
N = json.load(open(os.path.join(ROOT, 'results', 'r12_numbers.json')))
AIM = {60: '60° (default)', 75: '75°', 90: 'level', 95: '5° above level', 100: '10° above level', 105: '15° above level', 110: '20° above level'}
KIND = dict(classroom='Classroom', dental='Dental surgery', exam='Consulting room', hall='Hall', infusion='Infusion room', lobby='Lobby', office='Office', restaurant='Restaurant', shop='Shop',
            waiting='Waiting room', ward='Hospital ward')
WHO = {'worker, standing desk': 'office worker at a standing desk', 'worker': 'office worker', 'in-patient': 'in-patient', 'staff: nurse': 'nurse', 'staff: cashier': 'cashier', 'staff: counter': 'counter staff',
       'staff: receptionist': 'receptionist', 'staff: guard': 'guard'}
CEIL = ('2.4', '2.7', '3.0', '3.3', '3.6')


def who(w): return WHO.get(w, w.replace('staff: ', ''))
def pct(x): return f'{100 * x:.0f}%'
def md(head, rows): return '\n'.join(['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)] + ['| ' + ' | '.join(str(c) for c in r) + ' |' for r in rows])


def kinds():
    rows = []
    for k, d in sorted(N['kinds'].items(), key=lambda kv: KIND[kv[0]]):
        rows.append([KIND[k], d['plans'], f"{d['area_m2'][0]:.0f} to {d['area_m2'][1]:.0f}", f"{d['fixtures'][0]} to {d['fixtures'][1]}" if d['fixtures'][0] != d['fixtures'][1] else d['fixtures'][0],
                     ', '.join(f'{c:.1f}' for c in d['ceilings']), ', '.join(str(h) for h in d['day_h'])])
    return md(['Kind of room', 'Floor plans', 'Floor, m²', 'Fixtures', 'Ceilings simulated, m', 'Hours open'], rows)


def by_aim():
    rows = []
    for d in N['by_aim']:
        rows.append([f"{d['ceiling']:.1f} m", AIM[d['tilt']], f"{d['check_median']:.2f} ({d['check_low']:.2f} to {d['check_high']:.2f})", f"{d['conform_rated']} of {d['n']}", f"{d['mw_median']:.0f}",
                     f"{d['room_at_output']:.2f}", f"{d['bz_at_output']:.2f}", f"{d['up_over_bz']:.1f}", f"{d['eye_sets']} of {d['n']}"])
    return md(['Ceiling', 'Aim', 'Dose at the brightest point at rated output, multiple of the limit: median (lowest to highest room)', 'Rooms that conform at rated output', 'Output that conforms, mW per fixture (median)',
               'Whole-room fluence rate at that output, µW/cm²', 'Breathing-zone fluence rate at that output, µW/cm²', 'Fluence rate above 1.8 m over the breathing zone’s', 'Rooms where the eye plane sets the dose'], rows)


def table(grp):
    rows = []
    for z in CEIL:
        T = N['table'][f'{grp}|{z}']
        for d in T['rows']:
            if not d['setting']:
                rows.append([f'{z} m', AIM[d['tilt']], 'none conforms', f"{d['check_low']:.2f} to {d['check_high']:.2f}", '', '', '', '', '', '']); continue
            rows.append([f'{z} m', ('**' + AIM[d['tilt']] + '**') if d['tilt'] == T['best'] else AIM[d['tilt']], f"{d['mw']:.0f} mW", f"{d['check_low']:.2f} to {d['check_high']:.2f}", pct(d['margin'] - 1), f"{d['room']:.2f}", f"{d['bz']:.2f}",
                         f"{d['each_well_mixed']:.1f}", f"{pct(d['limit_median'])}, {pct(d['limit_high'])} ({who(d['limit_high_who'])})",
                         (f"{d['fail_with_reflection']} of {d['n']}; {pct(d['limit_high_reflecting_room'])}" if 'limit_high_reflecting_room' in d else 'not run')])
    return md(['Ceiling', 'Aim', 'Highest setting that conforms in every room', 'Dose at the brightest point at rated output, multiple of the limit (lowest to highest room)', 'Margin at that setting: rise in the dose at the brightest point that would reach the limit, least favourable room',
               'Whole-room fluence rate, µW/cm²', 'Breathing-zone fluence rate, µW/cm²', 'Equivalent air changes per hour if well mixed', 'Most exposed person, share of the limit: median room, highest (who)',
               'With 7.8% reflection: rooms over the limit at the brightest point; highest occupant'], rows)


def geometry():
    rows = [[f"{d['LZ']:.1f} m", f"{d['fix_z']:.2f} m", AIM[d['tilt']], f"{d['eye']['floor_m']:.1f} m", f"{d['eye']['line_m']:.1f} m", f"{d['eye']['off_axis_deg']:.0f}°", f"{d['skin']['floor_m']:.1f} m", f"{d['skin']['off_axis_deg']:.0f}°"] for d in N['geometry']]
    return md(['Ceiling', 'Fixture height', 'Aim', 'Eye plane: distance along the floor', 'Eye plane: straight-line distance', 'Eye plane: angle off the beam axis', 'Skin plane: distance along the floor', 'Skin plane: angle off the beam axis'], rows)


def many():
    kind = {'o': 'Office', 'L': 'Lobby'}
    rows = [[f"{kind[d['key'][2]]}, {d['LX']:.1f} × {d['LY']:.1f} m, {int(d['key'].split('_H')[1][:2]) / 10:.1f} m ceiling", AIM[d['tilt']], d['n_fix'], f"{d['all']:.2f}",
             f"{d['alone_low']:.2f}" + ('' if round(d['alone_low'], 2) == round(d['alone_high'], 2) else f" to {d['alone_high']:.2f}")] for d in N['many_fixtures']]
    return md(['Room', 'Aim', 'Fixtures', 'All fixtures on, multiple of the limit', 'Each fixture alone'], rows)


def occupants():
    rows = [[f"{d['ceiling']:.1f} m", AIM[d['tilt']], f"{pct(d['median'])} ({pct(d['median8'])})", f"{pct(d['highest'])} ({pct(d['highest8'])})", f"{who(d['who'])}, {KIND[d['kind']].lower()}",
             f"{100 * d['typical_person_day']:.1f}%" if 'typical_person_day' in d else 'not kept'] for d in N['occupants']]
    return md(['Ceiling', 'Aim', 'Median room (worst eight hours in a row)', 'Highest room (worst eight hours in a row)', 'Who, in the highest room', 'Median person-day'], rows)


def by_kind():
    T = (60, 90, 105, 110)
    rows = [[KIND[k]] + [f"{pct(d[str(t)]['median'])}, {pct(d[str(t)]['highest'])}" for t in T] for k, d in sorted(N['by_kind'].items(), key=lambda kv: KIND[kv[0]])]
    return md(['Kind of room'] + [AIM[t] for t in T], rows)


def reflection():
    rows = [[AIM[int(t)], f"+{100 * d['median']:.1f}%", f"+{100 * d['highest']:.0f}%"] for t, d in N['reflection_by_tilt'].items()]
    return md(['Aim', 'Median room', 'Highest room'], rows)


def pathogen():
    rows = []; KS = (('0.41', 'MS2 phage'), ('2.62', 'SARS-CoV-2'), ('5.9', 'Coronavirus OC43'), ('20.8', 'S. aureus'))
    for room, name in (('office', 'Office'), ('classroom', 'Classroom'), ('waiting', 'Waiting room')):
        for d in N['pathogen'][room]['conds']:
            if d['what'] == 'full' and d['tilt'] == 105: continue                  # the same condition as 'conforms' at this aim
            rows.append([name, AIM[d['tilt']], f"{d['mw']:.0f} mW" + ('' if d['what'] == 'today' else ' (rated, does not conform)'), f"{d['room_mean']:.2f}", f"{d['bz']:.2f}"]
                        + [pct(d['cut_by_k'][k]) for k, _ in KS] + [f"{d['each']:.1f}", f"{d['each_formula']:.1f}"])
    return md(['Room', 'Aim', 'Output per fixture', 'Whole-room fluence rate, µW/cm²', 'Breathing-zone fluence rate, µW/cm²'] + [f'{n} ({k})' for k, n in KS]
              + ['Equivalent air changes per hour, SARS-CoV-2', 'The same if well mixed'], rows)


def check_short():
    """The two tables typed into r12_short.md, rebuilt from the stored numbers: every row must be in the file as typed."""
    txt = open(os.path.join(HERE, 'r12_short.md'), encoding='utf-8').read(); rows = []; UP = {90: 'level', 95: '5° above level', 100: '10° above level', 105: '15° above level', 110: '20° above level'}
    for grp in ('few', 'many'):
        for z in CEIL:
            T = N['table'][f'{grp}|{z}']; R = {d['tilt']: d for d in T['rows']}; b = R[T['best']]; d0 = R[60]
            rows.append(f"| {z} m | {'no setting conforms' if not d0['setting'] else '%.0f mW, %.2f µW/cm²' % (d0['mw'], d0['room'])} | {UP[b['tilt']]} | {b['mw']:.0f} mW | {b['room']:.2f} | {b['each_well_mixed']:.1f} | "
                        f"{pct(b['margin'] - 1)} | {pct(b['limit_median'])}, {pct(b['limit_high'])} |")
    P = N['pathogen']; rooms = ('office', 'classroom', 'waiting')
    for t in (60, 75, 90, 105):
        c = [[d for d in P[r]['conds'] if d['tilt'] == t and d['what'] == 'today'][0] for r in rooms]
        rows.append('| Output that conforms, mW per fixture | ' + ' | '.join(f"{d['mw']:.0f}" for d in c) + ' |'); rows.append('| Reduction in inhaled SARS-CoV-2 dose | ' + ' | '.join(pct(d['cut']) for d in c) + ' |')
        rows.append('| Equivalent air changes per hour | ' + ' | '.join(f"{d['each']:.1f}" for d in c) + ' |')
    bad = [r for r in rows if r not in txt]
    print(f'r12_short.md tables: {len(rows) - len(bad)} of {len(rows)} rows match the stored numbers'); [print('   NOT FOUND:', r) for r in bad]
    return not bad


if __name__ == '__main__':
    src = open(os.path.join(HERE, 'r12_supplement_src.md'), encoding='utf-8').read()
    T = dict(kinds=kinds(), by_aim=by_aim(), table_few=table('few'), table_many=table('many'), geometry=geometry(), many=many(), occupants=occupants(), by_kind=by_kind(), reflection=reflection(), pathogen=pathogen())
    used = set(re.findall(r'\{\{(\w+)\}\}', src)); assert used == set(T), (used ^ set(T))
    for k, v in T.items(): src = src.replace('{{' + k + '}}', v)
    open(os.path.join(HERE, 'r12_supplement.md'), 'w', encoding='utf-8').write(src); print('wrote r12_supplement.md,', len(src.split()), 'words')
    check_short()
