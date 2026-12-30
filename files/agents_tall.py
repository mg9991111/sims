"""Days in tall rooms where most people stay briefly: lobby, shop, restaurant, hall (rooms in scenarios_tall.py).
Same output format as agents_var.make_day_var. Every range below is ASSUMED, not measured behaviour.

Staff who are there all day:
  stationed  (receptionist, guard, cashier, person behind the counter, host, technician): at the post in bouts of 20 to
             110 min, seated posts standing 15% of the bouts; between bouts a break out of the room (5 to 10 min, once
             30 to 40 min for lunch) or a one to five minute walk to somewhere in the room.
  walking    (shop floor staff, waiters): on their feet all day, moving between shelves or tables with short stops;
             waiters go in and out of the kitchen door. One 30 to 40 min lunch break.
Lobby: 10 to 50 people an hour cross between the entrance and the inner door; 20 to 60% of those coming in stop at the
  desk for 20 to 120 s, and 5 to 30% of those then wait 2 to 15 min, seated if a seat is free.
Shop: 8 to 40 arrivals an hour, alone or in pairs, two to eight stops of 20 to 180 s at shelves, 50 to 90% then queue
  30 to 180 s at a till.
Restaurant: 1 to 6 groups an hour off peak and 6 to 20 in a lunch peak of 1.5 to 2.5 h, groups of one to four at a free
  table for 25 to 90 min; a group that finds no free table leaves.
Hall: two to four sessions of 45 to 100 min with 15 to 60 min between; 40 to 100% of the seats taken; none, 30% or all
  of the regular audience stay for every session (a full-day event) and the rest are new people each time; the speaker
  is the same person all day on 30% of days. Between sessions those who stay either leave the room or stand about.
As in agents_var, up to 30% of the places where people stand are within 0.6 to 2.2 m of a fixture.
"""
import numpy as np
from scenarios import DAY_S
from agents import Track
from agents_var import _clip, stand_dest, _g


def _post_staff(scn, rng, T, post, door, p_corner, offset=(0.0, 0.0)):
    p = _clip(scn, (post['x'] + offset[0], post['y'] + offset[1])); k = Track(T); k.away(rng.uniform(0, 300)); k.enter(door); k.walk(p); lunched = False
    for _ in range(400):
        if k.t >= T: break
        seated = bool(post.get('seated', False)) and rng.random() > 0.15
        k.stay(min(rng.uniform(20, 110) * 60, max(1, T - k.t)), seated, post['gaze'])
        if k.t >= T: break
        if rng.random() < 0.5:
            out = rng.uniform(30, 40) * 60 if (not lunched and k.t > 3.5 * 3600) else rng.uniform(5, 10) * 60
            lunched = lunched or k.t > 3.5 * 3600; k.leave(door, out); k.enter(door)
        else:
            k.walk(stand_dest(scn, rng, p_corner)); k.stay(rng.uniform(1, 5) * 60, False, _g(rng))
        k.walk(p)
    return k


def _walker(scn, rng, T, door, dest, dwell, home=None, p_home=0.0, out_door=None, p_out=0.0):
    k = Track(T); k.away(rng.uniform(0, 300)); k.enter(door); lunch_at = rng.uniform(3.4, 4.6) * 3600; lunched = False
    for _ in range(6000):
        if k.t >= T: break
        if not lunched and k.t > lunch_at:
            k.leave(door, rng.uniform(30, 40) * 60); k.enter(door); lunched = True; continue
        u = rng.random()
        if home is not None and u < p_home:
            k.walk(home); k.stay(min(rng.uniform(30, 180), max(1, T - k.t)), False, _g(rng))
        elif out_door is not None and u < p_home + p_out:
            k.leave(out_door, rng.uniform(30, 180)); k.enter(out_door)
        else:
            k.walk(dest()); k.stay(min(rng.uniform(*dwell), max(1, T - k.t)), False, _g(rng))
    return k


# ------------------------------------------------------------------ lobby
def _lobby_day(scn, rng, T):
    door, door2 = scn['door'], scn['door2']; posts = scn['posts']; seats = scn['seats']; tracks = []; labels = []
    p_corner = rng.uniform(0, 0.3); rate = float(np.clip(25 * np.exp(rng.normal(0, 0.5)), 10, 50)); p_desk = rng.uniform(0.2, 0.6); p_wait = rng.uniform(0.05, 0.3)
    desk = posts[0]; front = (desk['x'] + 0.9 * desk['gaze'][0], desk['y'] + 0.9 * desk['gaze'][1])
    for ri in range(2 if rng.random() < 0.3 else 1):
        tracks.append(_post_staff(scn, rng, T, desk, door2, p_corner, offset=(0.0, -0.9 * ri))); labels.append('staff: receptionist')
    for p in posts[1:]:
        tracks.append(_post_staff(scn, rng, T, p, door2, p_corner)); labels.append('staff: guard')
    free_at = np.zeros(len(seats)); t = 0.0
    while True:
        t += rng.exponential(3600 / rate)
        if t > T - 120: break
        v = Track(T); v.away(t); inward = rng.random() < 0.5; a, b = (door, door2) if inward else (door2, door); v.enter(a); lab = 'visitor'
        if inward and rng.random() < p_desk:
            v.walk(_clip(scn, (front[0] + rng.uniform(-0.5, 0.5), front[1] + rng.uniform(-0.5, 0.5)))); v.stay(rng.uniform(20, 120), False, (-desk['gaze'][0], -desk['gaze'][1] + 1e-3))
            if rng.random() < p_wait:
                dwell = rng.uniform(2, 15) * 60; free = np.flatnonzero(free_at <= v.t)
                if len(free) and rng.random() < 0.7:
                    si = int(rng.choice(free)); free_at[si] = v.t + dwell + 30; s = seats[si]; v.walk((s['x'], s['y'])); v.stay(dwell, True, s['gaze'])
                else:
                    v.walk(stand_dest(scn, rng, p_corner)); v.stay(dwell, False, _g(rng)); lab = 'visitor, waits standing'
        v.leave(b, T); tracks.append(v); labels.append(lab)
    return tracks, labels


# ------------------------------------------------------------------ shop
def _shop_day(scn, rng, T):
    door = scn['door']; posts = scn['posts']; spots = scn['spots']; tracks = []; labels = []
    p_corner = rng.uniform(0, 0.3); rate = float(np.clip(18 * np.exp(rng.normal(0, 0.5)), 8, 40)); p_buy = rng.uniform(0.5, 0.9)
    n_open = int(rng.integers(1, len(posts) + 1))

    def shelf():
        if rng.random() < 0.8:
            s = spots[rng.integers(len(spots))]; return _clip(scn, (s['x'] + rng.uniform(-0.4, 0.4), s['y'] + rng.uniform(-0.4, 0.4)))
        return stand_dest(scn, rng, p_corner)
    for p in posts[:n_open]:
        tracks.append(_post_staff(scn, rng, T, p, door, p_corner)); labels.append('staff: cashier')
    for _ in range(scn['n_floor']):
        tracks.append(_walker(scn, rng, T, door, shelf, (60, 600))); labels.append('staff: floor')
    t = 0.0
    while True:
        t += rng.exponential(3600 / rate)
        if t > T - 120: break
        for gi in range(int(rng.choice([1, 1, 1, 2]))):
            v = Track(T); v.away(t + 2 * gi); v.enter(door)
            for _ in range(int(rng.integers(2, 9))):
                v.walk(shelf()); v.stay(rng.uniform(20, 180), False, _g(rng))
            if rng.random() < p_buy:
                p = posts[rng.integers(n_open)]
                v.walk(_clip(scn, (p['x'] + 0.9 * p['gaze'][0] + rng.uniform(-0.2, 0.2), p['y'] + rng.uniform(-0.3, 1.5)))); v.stay(rng.uniform(30, 180), False, (-p['gaze'][0], 1e-3))
            v.leave(door, T); tracks.append(v); labels.append('customer')
    return tracks, labels


# ------------------------------------------------------------------ restaurant
def _restaurant_day(scn, rng, T):
    door, kitchen = scn['door'], scn['door2']; posts = scn['posts']; seats = scn['seats']; tables = scn['tables']; tracks = []; labels = []
    p_corner = rng.uniform(0, 0.3); c = posts[0]
    tracks.append(_post_staff(scn, rng, T, c, kitchen, p_corner)); labels.append('staff: counter')
    for p in posts[1:]:
        tracks.append(_post_staff(scn, rng, T, p, door, p_corner)); labels.append('staff: host')

    def table():
        tb = tables[rng.integers(len(tables))]; return _clip(scn, (tb['x'] + rng.uniform(-0.3, 0.3), tb['y'] + float(rng.choice([-0.8, 0.8]))))
    for _ in range(int(rng.integers(1, scn['n_waiters'] + 1))):
        home = _clip(scn, (c['x'] + rng.uniform(-1.0, 1.0), c['y'] - 0.9))
        tracks.append(_walker(scn, rng, T, kitchen, table, (20, 90), home=home, p_home=0.2, out_door=kitchen, p_out=0.35)); labels.append('staff: waiter')
    peak0 = rng.uniform(1.5, 3.0) * 3600; peak1 = peak0 + rng.uniform(1.5, 2.5) * 3600; r_peak = rng.uniform(6, 20); r_off = rng.uniform(1, 6)
    table_free = np.zeros(len(tables)); t = 0.0
    while True:
        t += rng.exponential(3600 / (r_peak if peak0 <= t <= peak1 else r_off))
        if t > T - 900: break
        free = np.flatnonzero(table_free <= t)
        if len(free) == 0: continue                                   # full: the group goes elsewhere
        ti = int(rng.choice(free)); tb = tables[ti]; n = int(min(len(tb['seats']), rng.integers(1, 5))); dwell = rng.uniform(25, 90) * 60
        table_free[ti] = t + dwell + 300
        for gi, si in enumerate(rng.permutation(tb['seats'])[:n]):
            s = seats[int(si)]; v = Track(T); v.away(t + 2 * gi); v.enter(door)
            if len(posts) > 1:
                h = posts[1]; v.walk(_clip(scn, (h['x'] + rng.uniform(-0.4, 0.4), h['y'] + rng.uniform(-0.7, -0.3)))); v.stay(rng.uniform(10, 60), False, (0, 1))
            v.walk((s['x'], s['y'])); v.stay(dwell, True, s['gaze']); v.leave(door, T); tracks.append(v); labels.append('patron')
    return tracks, labels


# ------------------------------------------------------------------ hall
def _hall_day(scn, rng, T):
    door = scn['door']; seats = scn['seats']; posts = scn['posts']; x0, x1, y0, y1 = scn['stage']; tracks = []; labels = []
    p_corner = rng.uniform(0, 0.3); sessions = []; t = rng.uniform(0, 1800)
    for _ in range(int(rng.integers(2, 5))):
        dur = rng.uniform(45, 100) * 60
        if t + dur > T - 300: break
        sessions.append((int(t), int(t + dur))); t += dur + rng.uniform(15, 60) * 60
    if not sessions: sessions = [(600, 600 + 3600)]
    NS = len(sessions); stay_all = float(rng.choice([0.0, 0.3, 1.0])); same_speaker = rng.random() < 0.3
    for p in posts[1:]:
        tracks.append(_post_staff(scn, rng, T, p, door, p_corner)); labels.append('staff: technician')

    def speak(k, a, b):
        k.away(max(0, a - 300 - k.t)); k.enter(door)
        for _ in range(2000):
            if k.t >= b: break
            k.walk((rng.uniform(x0, x1), rng.uniform(y0, y1))); k.stay(min(rng.uniform(60, 420), max(1, b - k.t)), False, (1, rng.normal(0, 0.3)), jitter=0.02, rng=rng)
        k.leave(door, 0)
    if same_speaker:
        k = Track(T)
        for a, b in sessions: speak(k, a, b)
        tracks.append(k); labels.append('speaker, all sessions')
    else:
        for a, b in sessions:
            k = Track(T); speak(k, a, b); tracks.append(k); labels.append('speaker')
    n_att = [int(len(seats) * rng.uniform(0.4, 1.0)) for _ in sessions]; n_core = int(stay_all * min(n_att)); order = rng.permutation(len(seats))
    for si in order[:n_core]:
        s = seats[int(si)]; sp = (s['x'], s['y']); k = Track(T)
        for i, (a, b) in enumerate(sessions):
            if i == 0:
                k.away(max(0, a + rng.uniform(-300, 120))); k.enter(door); k.walk(sp)
            k.stay(max(0, b - k.t), True, s['gaze'])
            if i == NS - 1:
                k.leave(door, T); break
            gap = sessions[i + 1][0] - b
            if rng.random() < 0.5:
                k.leave(door, max(0, gap - rng.uniform(20, 90))); k.enter(door); k.walk(sp)
            else:
                k.walk(stand_dest(scn, rng, p_corner)); k.stay(gap * rng.uniform(0.4, 0.8), False, _g(rng)); k.walk(sp)
        tracks.append(k); labels.append('attendee, all sessions')
    for i, (a, b) in enumerate(sessions):
        for si in order[n_core:n_att[i]]:
            s = seats[int(si)]; k = Track(T); k.away(max(0, a + rng.uniform(-300, 120))); k.enter(door); k.walk((s['x'], s['y']))
            end = b - (rng.uniform(60, 900) if rng.random() < 0.05 else 0)
            k.stay(max(1, end - k.t), True, s['gaze']); k.leave(door, T); tracks.append(k); labels.append('attendee')
    return tracks, labels


KINDS = {'lobby': _lobby_day, 'shop': _shop_day, 'restaurant': _restaurant_day, 'hall': _hall_day}


def make_day_tall(scn, seed):
    rng = np.random.default_rng(seed); T = DAY_S
    tracks, labels = KINDS[scn['kind']](scn, rng, T)
    for k in tracks:
        k.xy[:, 0] = np.clip(k.xy[:, 0], 0.15, scn['LX'] - 0.15); k.xy[:, 1] = np.clip(k.xy[:, 1], 0.15, scn['LY'] - 0.15)
        nrm = np.hypot(k.gaze[:, 0], k.gaze[:, 1]); k.gaze /= np.maximum(nrm, 1e-6)[:, None]
    st = lambda a: np.stack([getattr(k, a) for k in tracks], 1)
    inf = np.zeros(len(tracks), bool); inf[0] = True
    return dict(xy=st('xy'), z=st('z'), present=st('present'), seated=st('seated'), gaze=st('gaze'), infector=inf, label=np.array(labels))


if __name__ == '__main__':
    import time
    from scenarios_tall import tall_rooms
    rooms = {s['key']: s for s in tall_rooms(['aerolamp'])}
    for key in [k for k in rooms if '_H33__T60__' in k]:
        scn = rooms[key]
        for seed in (2000, 2001, 2002):
            t0 = time.time(); d = make_day_tall(scn, seed); pr = d['present']; hrs = pr.sum(0) / 3600; lab = d['label']
            by = {l: f"{(lab == l).sum()} x median {np.median(hrs[lab == l]):.1f} h max {hrs[lab == l].max():.1f} h, standing {100 * (1 - d['seated'][:, lab == l][pr[:, lab == l]].mean()):.0f}%" for l in sorted(set(lab.tolist()))}
            print(f"{key[:7]} {scn['kind']:10s} seed {seed}: people {pr.shape[1]:3d}, in room mean {pr.sum(1).mean():5.1f} max {pr.sum(1).max():3d}, {time.time() - t0:.1f} s | {by}")
