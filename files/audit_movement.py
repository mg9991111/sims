"""How people move in the simulated days, measured from the days themselves (he asked 2026-12-18 09:43 to recheck the
parameters, "especially important is whether human movement in the simulations is actually plausible").

One configuration per floor plan (wall layout, aerolamp, the lowest ceiling of its set: the people do not depend on the
lamp file, and only the "stand near a fixture" share depends on the layout). N varied days each, the same generators
the dose runs used (agents_var, agents_tall, agents_health; seeds 2000 on, as in the dose runs).

Per person-day of 10 minutes or more, by role:
  hours in the room
  share of that time seated / lying / standing still / walking
  "own place" = the 0.25 m cell where the person spent the most time; share of in-room time within 0.5 m of it
  longest unbroken stretch at the own place (minutes)
  times per hour the person leaves the own place
  times a day the person goes out of the room and comes back
  metres walked per hour in the room
  share of standing-still time away from the own place that is within 2.2 m (floor) of a fixture
  share of standing-still time away from the own place that is within 0.4 m of a seat (standing on a chair: an artefact)
py audit_movement.py [days per room, default 6] -> printed table, results/audit_movement.json
"""
import sys, json, collections
import numpy as np
import scenarios as S
import scenarios_tall, scenarios_health
from agents_var import make_day_var
from agents_tall import make_day_tall
from agents_health import make_day_health

scenarios_tall.register(); scenarios_health.register()
N = int(sys.argv[1]) if len(sys.argv) > 1 else 6
V2 = 'v2' in sys.argv[2:]                       # py audit_movement.py 4 v2: the second generation (rooms2.py, people2.py) -> results/audit_movement_v2.json
GEN = dict(office=make_day_var, classroom=make_day_var, waiting=make_day_var, lobby=make_day_tall, shop=make_day_tall, restaurant=make_day_tall,
           hall=make_day_tall, exam=make_day_health, ward=make_day_health, treatment=make_day_health)
WANT = ('office__T60__aerolamp', 'classroom__T60__aerolamp', 'waiting__T60__aerolamp')
if V2:
    import rooms2
    from people2 import make_day2
    R2 = rooms2.rooms(); GEN = {k: make_day2 for k in rooms2.N_PLANS}


def plans():
    out = []
    if V2:
        seen = set()
        for s in R2:
            if s['layout'] == 'wall' and s['lamp_key'] == 'aerolamp' and s['plan'] not in seen: seen.add(s['plan']); out.append(s)
        return out
    for k, s in S.SCENARIOS.items():
        if not k.endswith('__T60__aerolamp'): continue
        r = k.split('__')[0]
        if k in WANT or (r[:3] in ('rnd', 'rnv') and r.endswith('_H27')) or (r[:4] == 'tall' and r.endswith('_H33')) or (r[:4] == 'hlth' and r.endswith('_H27')): out.append(s)
    return out


def runs(mask):
    """lengths of the True runs of a boolean array"""
    m = np.concatenate([[False], mask, [False]]); d = np.diff(m.astype(np.int8))
    return np.flatnonzero(d == -1) - np.flatnonzero(d == 1)


def person(d, j, scn):
    pr = d['present'][:, j]; n = int(pr.sum())
    if n < 600: return None
    xy = d['xy'][:, j].astype(np.float64); z = d['z'][:, j]
    step = np.zeros(len(pr)); step[1:] = np.hypot(xy[1:, 0] - xy[:-1, 0], xy[1:, 1] - xy[:-1, 1])
    both = np.zeros(len(pr), bool); both[1:] = pr[1:] & pr[:-1]
    moving = both & (step > 0.3)
    still = pr & ~moving
    q = np.round(xy[still] / 0.25).astype(int); cells, cnt = np.unique(q, axis=0, return_counts=True); home = cells[cnt.argmax()] * 0.25
    at_home = pr & (np.hypot(xy[:, 0] - home[0], xy[:, 1] - home[1]) <= 0.5)
    lying = pr & (z < 1.1); sit = pr & (z >= 1.1) & (z < 1.5); stand = still & (z >= 1.5)
    away_stand = stand & ~at_home
    L = np.array([[l['x'], l['y']] for l in scn['lamps']]); SE = np.array([[q_['x'], q_['y']] for q_ in scn.get('seats', [])] or [[-9.0, -9.0]])
    if away_stand.any():
        p = xy[away_stand]
        near_l = float((np.hypot(p[:, None, 0] - L[None, :, 0], p[:, None, 1] - L[None, :, 1]).min(1) <= 2.2).mean())
        on_seat = float((np.hypot(p[:, None, 0] - SE[None, :, 0], p[:, None, 1] - SE[None, :, 1]).min(1) <= 0.4).mean())
    else: near_l = on_seat = np.nan
    hr = n / 3600; rh = runs(at_home)
    return dict(hours=hr, seated=sit.sum() / n, lying=lying.sum() / n, standing=stand.sum() / n, walking=moving.sum() / n, at_home=at_home.sum() / n,
                longest_min=float(rh.max()) / 60 if len(rh) else 0.0, leaves_per_h=len(rh) / hr, back_in=int((~pr[:-1] & pr[1:]).sum()) - (0 if pr[0] else 1),
                walk_m_per_h=float(step[both & (step > 0.05)].sum()) / hr, away_stand=away_stand.sum() / n, near_lamp=near_l, on_seat=on_seat)


rows = collections.defaultdict(list); rooms = collections.defaultdict(list)
for s in plans():
    for seed in range(2000, 2000 + N):
        d = GEN[s['kind']](s, seed); pr = d['present']; kind = s['kind'] + (', ' + s['mode'] if s['kind'] == 'treatment' else '')
        rooms[kind].append(dict(area=s['LX'] * s['LY'], mean=float(pr.sum(1).mean()), peak=int(pr.sum(1).max()), people=int((pr.sum(0) >= 600).sum()), empty=float((pr.sum(1) == 0).mean())))
        for j in range(pr.shape[1]):
            m = person(d, j, s)
            if m: rows[(kind, str(d['label'][j]))].append(m)

med = lambda v: float(np.nanmedian(v)) if len(v) and not np.all(np.isnan(v)) else float('nan')
print(f'{N} days per floor plan; medians over person-days unless marked\n')
print('ROOMS: floor area, people in the room at once (mean over the day / peak), floor area per person at the peak, share of the day the room is empty')
for k, v in rooms.items():
    print(f"  {k:20s} {len(v):4d} days | area {med([x['area'] for x in v]):5.0f} m2 | in the room {med([x['mean'] for x in v]):5.1f} mean, {med([x['peak'] for x in v]):4.0f} peak"
          f" | {med([x['area'] / max(1, x['peak']) for x in v]):5.1f} m2 per person at the peak | {med([x['people'] for x in v]):4.0f} different people a day | empty {100 * med([x['empty'] for x in v]):3.0f}%")
print('\nPEOPLE, by role')
print(f"  {'room':20s} {'role':24s} {'n':>6s} | {'hours':>5s} {'(max)':>6s} | {'seat':>4s} {'lie':>4s} {'stand':>5s} {'walk':>4s} | {'own place':>9s} {'longest':>8s} {'leaves/h':>8s} | {'out+back':>8s} {'m/h':>5s} | {'stands elsewhere':>16s} {'near fixture':>12s} {'on a seat':>9s}")
OUT = []
for (k, lab), v in rows.items():
    g = lambda a: [x[a] for x in v]
    o = dict(room=k, role=lab, n=len(v), hours=med(g('hours')), hours_max=max(g('hours')), seated=float(np.mean(g('seated'))), lying=float(np.mean(g('lying'))), standing=float(np.mean(g('standing'))),
             walking=float(np.mean(g('walking'))), at_home=med(g('at_home')), longest_min=med(g('longest_min')), leaves_per_h=med(g('leaves_per_h')), back_in=med(g('back_in')),
             walk_m_per_h=med(g('walk_m_per_h')), away_stand=float(np.mean(g('away_stand'))), near_lamp=float(np.nanmean(g('near_lamp'))) if not np.all(np.isnan(g('near_lamp'))) else float('nan'),
             on_seat=float(np.nanmean(g('on_seat'))) if not np.all(np.isnan(g('on_seat'))) else float('nan'))
    OUT.append(o)
    print(f"  {k:20s} {lab:24s} {o['n']:6d} | {o['hours']:5.1f} {o['hours_max']:6.1f} | {100 * o['seated']:3.0f}% {100 * o['lying']:3.0f}% {100 * o['standing']:4.0f}% {100 * o['walking']:3.0f}% |"
          f" {100 * o['at_home']:8.0f}% {o['longest_min']:7.0f}m {o['leaves_per_h']:8.1f} | {o['back_in']:8.0f} {o['walk_m_per_h']:5.0f} | {100 * o['away_stand']:15.0f}% {100 * o['near_lamp']:11.0f}% {100 * o['on_seat']:8.0f}%")
json.dump(dict(days_per_plan=N, rooms={k: v for k, v in rooms.items()}, roles=OUT), open('results/audit_movement_v2.json' if V2 else 'results/audit_movement.json', 'w'), indent=1)
