"""His question, 2026-12-18 09:33: "So the 4 hour rule works in what percentage of rooms?"

The rule (aim_rule.py, README 12-18 04:10): assume four hours where nobody is stationed all day within 1 x h (floor
distance) of the fixture's line, h = fixture height above standing head height (1.8 m), ceilings up to 3.6 m.

Three counts, all on rooms whose fixtures were placed WITHOUT regard to people (hand-built, generated 1 and 2, tall,
clinics; the keep-clear rooms are left out because their fixtures were placed to a clearance):
  as built     the fixtures where the room generator put them: how many configurations and rooms meet the clearance
  held anyway  how many stayed at or under four hours whether or not they meet it
  could meet   geometry only, no dose run: is there ANY ceiling spot (0.25 m grid, 0.5 m in from the walls) at least
               1 x h on the floor from every all-day place, and does ANY of the eight usual wall positions (four
               corners, four wall midpoints, tilted 60 degrees, aimed as the generators aim them) have its floor line
               at least 1 x h from every all-day place
A "room" here is one floor plan at one ceiling height.
Importing aim_rule runs it (its printing is discarded; it rewrites results/aim_rule.json with the same content).
py aim_room_share.py -> printed tables, results/aim_room_share.json
"""
import io, json, math, contextlib, collections
import numpy as np

with contextlib.redirect_stdout(io.StringIO()):
    import aim_rule as A
S = A.S
ROWS = [x for x in A.rows + A.HEALTH_ROWS + A.RANDOM2_ROWS if x['set'] != 'keep-clear' and x['LZ'] <= 3.6]
WHERE = {'hand-built': S.SCENARIOS, 'generated': S.SCENARIOS, 'generated 2': S.SCENARIOS, 'tall': A.TALL, 'health': A.HR}


def pct(a, b): return f'{a:5d} of {b:5d} = {100 * a / b:3.0f}%' if b else '    0 of     0'


def could_meet(s):
    """(ceiling spot exists, share of the ceiling grid that qualifies, usual wall position exists)"""
    P = A.stationed(s); z = s['lamps'][0]['z']; h = z - 1.8; LX, LY = s['LX'], s['LY']
    gx, gy = np.meshgrid(np.arange(0.5, LX - 0.49, 0.25), np.arange(0.5, LY - 0.49, 0.25))
    d = np.hypot(gx[..., None] - P[:, 0], gy[..., None] - P[:, 1]).min(axis=2)
    ok = d >= h
    L = (z - 1.3) * math.tan(math.radians(60)); I = 0.10; wall = False
    pts = {'sw': (I, I), 'se': (LX - I, I), 'nw': (I, LY - I), 'ne': (LX - I, LY - I), 'w': (I, LY / 2), 'e': (LX - I, LY / 2), 's': (LX / 2, I), 'n': (LX / 2, LY - I)}
    for name, (x, y) in pts.items():
        tx, ty = (LX - x, LY - y) if len(name) == 2 else (LX / 2, LY / 2)
        n = math.hypot(tx - x, ty - y); ux, uy = (tx - x) / n, (ty - y) / n
        dx, dy = P[:, 0] - x, P[:, 1] - y; t = np.clip(dx * ux + dy * uy, 0, L)
        if float(np.hypot(dx - t * ux, dy - t * uy).min()) >= h: wall = True
    return bool(ok.any()), float(ok.mean()), wall


rooms = collections.OrderedDict()                                   # room (plan x ceiling) -> its configurations
for x in ROWS: rooms.setdefault((x['set'], x['room']), []).append(x)
geo = {}
for (st, room), v in rooms.items():
    geo[(st, room)] = could_meet(WHERE[st][v[0]['key']])


def tell(name, sel):
    rr = [x for x in ROWS if sel(x)]; rm = {k: [x for x in v if sel(x)] for k, v in rooms.items()}; rm = {k: v for k, v in rm.items() if v}
    if not rr: return None
    meet = [x for x in rr if x['path_x'] >= 1.0]; N = len(rm)
    out = dict(name=name, configurations=len(rr), meet=len(meet), meet_over_four=sum(x['top'] > 0.5 for x in meet),
               held=sum(x['top'] <= 0.5 for x in rr), rooms=N,
               rooms_ceiling_built=sum(any(x['path_x'] >= 1.0 and x['layout'] == 'down' for x in v) for v in rm.values()),
               rooms_wall_built=sum(any(x['path_x'] >= 1.0 and x['layout'] == 'T60' for x in v) for v in rm.values()),
               rooms_either_built=sum(any(x['path_x'] >= 1.0 for x in v) for v in rm.values()),
               rooms_ceiling_could=sum(geo[k][0] for k in rm), rooms_wall_could=sum(geo[k][2] for k in rm),
               rooms_either_could=sum(geo[k][0] or geo[k][2] for k in rm),
               ceiling_area_median=float(np.median([geo[k][1] for k in rm])))
    print(f"{name}\n   configurations: meet the clearance as built {pct(out['meet'], out['configurations'])} (over four hours among them: {out['meet_over_four']})"
          f" | at or under four hours with no condition {pct(out['held'], out['configurations'])}")
    print(f"   rooms as built:  ceiling fixtures meet {pct(out['rooms_ceiling_built'], N)} | wall fixtures meet {pct(out['rooms_wall_built'], N)} | either {pct(out['rooms_either_built'], N)}")
    print(f"   rooms that could: a ceiling spot exists {pct(out['rooms_ceiling_could'], N)} | a usual wall position works {pct(out['rooms_wall_could'], N)} | either {pct(out['rooms_either_could'], N)}"
          f" | share of the ceiling that qualifies, median {100 * out['ceiling_area_median']:.0f}%")
    return out


OUT = [tell('ALL ROOMS placed without regard to people, ceilings up to 3.6 m', lambda x: True)]
print()
for label, lo, hi in (('2.4 to 2.7 m', 0, 2.75), ('2.8 to 3.0 m', 2.75, 3.05), ('3.2 to 3.4 m', 3.05, 3.45), ('3.6 m', 3.45, 3.7)):
    OUT.append(tell('ceilings ' + label, lambda x, lo=lo, hi=hi: lo < x['LZ'] <= hi))
print()
for k in ('office', 'classroom', 'waiting', 'exam', 'ward', 'treatment, dental', 'treatment, infusion', 'restaurant', 'shop', 'lobby', 'hall'):
    OUT.append(tell('room type: ' + k, lambda x, k=k: x['kind'] == k))
print()
for st in ('hand-built', 'generated', 'generated 2', 'tall', 'health'):
    OUT.append(tell('set: ' + st, lambda x, st=st: x['set'] == st))
json.dump([o for o in OUT if o], open('results/aim_room_share.json', 'w'), indent=1)
