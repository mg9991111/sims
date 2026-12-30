"""Varied days: headcount and behaviour change from day to day. Same output format as agents.make_day.

Every day draws its own settings. All of these are ASSUMED ranges, not measured behaviour.

Classroom: 12 to 30 students (extra chairs added at random free spots above 24), random seats, 40 to 90 min lessons
  of five styles (lecture, test, group work, presentations at the front, standing activity), 5 to 20 min breaks with
  20 to 80% staying in, late arrivals and early leavers, a teacher who may roam the whole room or sit at a desk,
  0 to 2 extra adults.
Office: 3 to 8 workers at random desks, 0 to 3 visitors, part days, restless and settled people, standing desks
  (20% of workers, standing 30 to 50% of their desk time), phone pacing, an optional stand-up meeting anywhere.
Waiting room: 3 to 30 arrivals per hour in groups of 1 to 3, 10 to 40 min mean stay, check-in standing at the desk,
  5 to 30% prefer to stand, people stand when the seats are full, one or two receptionists who also stand and walk.
Standing spots: each day a share (0 to 30%) of standing destinations is within 0.6 to 2.2 m of a lamp corner.
"""
import numpy as np
from scenarios import DAY_S
from agents import Track


def _clip(scn, p):
    return (float(np.clip(p[0], 0.2, scn['LX'] - 0.2)), float(np.clip(p[1], 0.2, scn['LY'] - 0.2)))


def stand_dest(scn, rng, p_corner):
    u = rng.random()
    if u < p_corner:                                   # near a lamp corner
        l = scn['lamps'][rng.integers(len(scn['lamps']))]; r = rng.uniform(0.6, 2.2); a = rng.uniform(0, np.pi / 2)
        sx = 1 if l['x'] < scn['LX'] / 2 else -1; sy = 1 if l['y'] < scn['LY'] / 2 else -1
        return _clip(scn, (l['x'] + sx * r * np.cos(a), l['y'] + sy * r * np.sin(a)))
    if u < p_corner + 0.35:                            # along a wall
        w = rng.integers(4); d = rng.uniform(0.4, 0.8)
        if w < 2: return _clip(scn, (d if w == 0 else scn['LX'] - d, rng.uniform(0.4, scn['LY'] - 0.4)))
        return _clip(scn, (rng.uniform(0.4, scn['LX'] - 0.4), d if w == 2 else scn['LY'] - d))
    return _clip(scn, (rng.uniform(0.5, scn['LX'] - 0.5), rng.uniform(0.5, scn['LY'] - 0.5)))


def _g(rng):
    v = rng.normal(size=2); return v if np.hypot(*v) > 1e-3 else (1.0, 0.0)


# ------------------------------------------------------------------ classroom
def _class_day(scn, rng, T):
    seats = [dict(s) for s in scn['seats']]; n = int(rng.integers(12, 31)); door = scn['door']
    tries = 0
    while len(seats) < n and tries < 2000:
        tries += 1; p = (rng.uniform(2.2, scn['LX'] - 0.4), rng.uniform(0.8, scn['LY'] - 0.8))
        if min(np.hypot(p[0] - s['x'], p[1] - s['y']) for s in seats) > 0.7: seats.append(dict(x=p[0], y=p[1], gaze=(-1, 0)))
    order = rng.permutation(len(seats))[:n]; p_corner = rng.uniform(0, 0.3); stay_in = rng.uniform(0.2, 0.8)
    p_roam = rng.choice([0.0, 0.2, 0.5]); lunch_idx = int(rng.integers(1, 4))
    lessons = []; t = rng.uniform(0, 900)
    while True:
        dur = rng.uniform(40, 90) * 60
        if t + dur > T - 600: break
        lessons.append((int(t), int(t + dur), str(rng.choice(['lecture', 'lecture', 'test', 'group', 'present', 'activity']))))
        t += dur + (rng.uniform(30, 60) * 60 if len(lessons) - 1 == lunch_idx else rng.uniform(5, 20) * 60)
    NL = len(lessons); x0, x1, y0, y1 = scn['teacher_zone']; tracks = []; labels = []
    centers = {i: [seats[j] for j in rng.choice(order, max(2, n // 4), replace=False)] for i, l in enumerate(lessons) if l[2] == 'group'}
    for si in order:
        seat = seats[si]; sp = (seat['x'], seat['y']); gz = seat['gaze']; k = Track(T)
        first, last = 0, NL - 1; u = rng.random()
        if u < 0.07: first = int(rng.integers(0, NL))                      # arrives for a later lesson
        elif u < 0.14: last = int(rng.integers(0, NL))                     # goes home early
        k.away(max(0, lessons[first][0] + rng.uniform(-240, 400))); k.enter(door); k.walk(sp)
        for i in range(first, last + 1):
            a, b, style = lessons[i]
            if style in ('lecture', 'test') and rng.random() < 0.08:        # toilet trip or a word with the teacher
                k.stay(max(0, rng.uniform(a + 300, max(a + 301, b - 600)) - k.t), True, gz)
                if rng.random() < 0.6: k.leave(door, rng.uniform(120, 360)); k.enter(door)
                else: k.walk((rng.uniform(x0, x1), rng.uniform(y0, y1))); k.stay(rng.uniform(20, 120), False, (-1, 0))
                k.walk(sp)
            elif style == 'group':
                k.stay(max(0, a + rng.uniform(180, 480) - k.t), True, gz); c = centers[i][rng.integers(len(centers[i]))]
                k.walk(_clip(scn, (c['x'] + rng.uniform(-0.6, 0.6), c['y'] + rng.uniform(-0.6, 0.6))))
                k.stay(max(0, b - 120 - k.t), rng.random() > 0.2, _g(rng)); k.walk(sp)
            elif style == 'present' and rng.random() < 0.4:
                k.stay(max(0, rng.uniform(a + 120, max(a + 121, b - 480)) - k.t), True, gz)
                k.walk((rng.uniform(x0, x1), rng.uniform(y0, y1))); k.stay(rng.uniform(180, 360), False, (1, 0)); k.walk(sp)
            elif style == 'activity':
                t0 = a + rng.uniform(120, 600); t1 = min(t0 + (b - a) * rng.uniform(0.3, 0.7), b - 60)
                k.stay(max(0, t0 - k.t), True, gz)
                while k.t < t1:
                    k.walk(stand_dest(scn, rng, p_corner)); k.stay(min(rng.uniform(60, 300), max(1, t1 - k.t)), False, _g(rng))
                k.walk(sp)
            k.stay(max(0, b - k.t), True, gz)
            if i == last:
                k.leave(door, T); break
            gap = lessons[i + 1][0] - b
            if i == lunch_idx or rng.random() > stay_in:
                k.leave(door, max(0, gap - rng.uniform(20, 90))); k.enter(door); k.walk(sp)
            else:
                k.walk(stand_dest(scn, rng, p_corner)); k.stay(gap * rng.uniform(0.4, 0.8), False, _g(rng)); k.walk(sp)
        tracks.append(k); labels.append('student')
    k = Track(T); desk = (1.0, 5.5); k.enter(door)                         # teacher
    for a, b, style in lessons:
        k.away(max(0, a - 120 - k.t)); k.enter(door)
        while k.t < b:
            u = rng.random(); seated = False; dur = rng.uniform(60, 420)
            if style == 'test': dest, seated, dur = (desk, True, rng.uniform(300, 900)) if u < 0.6 else (stand_dest(scn, rng, 0.0), False, rng.uniform(30, 180))
            elif style in ('group', 'activity'): dest, dur = stand_dest(scn, rng, 0.0), rng.uniform(60, 240)
            elif style == 'present': dest, dur = stand_dest(scn, rng, p_corner), rng.uniform(300, 900)
            elif u < p_roam: dest = stand_dest(scn, rng, 0.0)
            elif u < p_roam + 0.15: dest, seated = desk, True
            else: dest = (rng.uniform(x0, x1), rng.uniform(y0, y1))
            k.walk(dest); k.stay(min(dur, max(1, b - k.t)), seated, (1, rng.normal(0, 0.3)), jitter=0.0 if seated else 0.02, rng=rng)
        k.leave(door, 0)
    tracks.append(k); labels.append('teacher')
    for _ in range(int(rng.choice([0, 0, 0, 1, 1, 2]))):                   # aides, observers
        k = Track(T); i0 = int(rng.integers(0, NL)); i1 = min(NL - 1, i0 + int(rng.integers(0, 3)))
        k.away(max(0, lessons[i0][0] - 60)); k.enter(door)
        while k.t < lessons[i1][1]:
            k.walk(stand_dest(scn, rng, p_corner)); k.stay(min(rng.uniform(300, 900), max(1, lessons[i1][1] - k.t)), rng.random() < 0.5, _g(rng))
        k.leave(door, T); tracks.append(k); labels.append('other adult')
    return tracks, labels


# ------------------------------------------------------------------ office
def _office_day(scn, rng, T):
    seats = scn['seats']; door = scn['door']; n = int(rng.integers(3, 9)); order = rng.permutation(len(seats))[:n]
    p_corner = rng.uniform(0, 0.3); tracks = []; labels = []
    meet = None
    if rng.random() < 0.7:
        m0 = rng.uniform(0.5, 3.5) * 3600; meet = (m0, m0 + rng.uniform(10, 20) * 60, stand_dest(scn, rng, p_corner))
    for si in order:
        seat = seats[si]; sp = (seat['x'], seat['y']); gz = seat['gaze']; k = Track(T)
        bout_mean = rng.uniform(10, 60) * 60; sdesk = rng.random() < 0.2; stand_share = rng.uniform(0.3, 0.5)
        start = rng.uniform(0, 600) + (rng.uniform(0, 2) * 3600 if rng.random() < 0.2 else 0)
        end = T - rng.uniform(0, 600) - (rng.uniform(0, 2) * 3600 if rng.random() < 0.2 else 0)
        u = rng.random()
        if u < 0.05: end = min(end, T / 2)
        elif u < 0.10: start = max(start, T / 2)
        lunch_at = rng.uniform(3.4, 4.6) * 3600; lunched = lunch_at < start; met = meet is None
        k.away(start); k.enter(door); k.walk(sp)

        def desk(dur):
            standing = sdesk and rng.random() < stand_share
            k.stay(max(0, dur), not standing, gz)
        while k.t < end:
            bout = rng.exponential(bout_mean) + 120; nxt = k.t + bout
            if not met and nxt > meet[0]:
                desk(meet[0] - k.t); met = True
                if k.t < meet[1]:
                    k.walk(_clip(scn, (meet[2][0] + rng.uniform(-0.6, 0.6), meet[2][1] + rng.uniform(-0.6, 0.6))))
                    k.stay(max(1, meet[1] - k.t), False, _g(rng)); k.walk(sp)
                continue
            if not lunched and nxt > lunch_at:
                desk(lunch_at - k.t); k.leave(door, rng.uniform(30, 60) * 60); k.enter(door); k.walk(sp); lunched = True; continue
            if nxt > end:
                desk(end - k.t); break
            desk(bout); u = rng.random()
            if u < 0.35: k.leave(door, rng.uniform(4, 12) * 60); k.enter(door)
            elif u < 0.60:
                o = seats[rng.integers(len(seats))]
                tgt = _clip(scn, (o['x'] - 0.8 * o['gaze'][0] + rng.uniform(-0.3, 0.3), o['y'] + rng.uniform(-0.5, 0.5)))
                k.walk(tgt); k.stay(rng.uniform(2, 8) * 60, False, _g(rng))
            elif u < 0.80:
                s = scn['spots'][rng.integers(len(scn['spots']))] if rng.random() < 0.6 else None
                d = _clip(scn, (s['x'] + rng.uniform(-0.3, 0.3), s['y'] + rng.uniform(-0.3, 0.3))) if s else stand_dest(scn, rng, p_corner)
                k.walk(d); k.stay(rng.uniform(1, 6) * 60, False, _g(rng))
            else:                                                           # phone call, pacing between two spots
                p1 = stand_dest(scn, rng, p_corner); p2 = _clip(scn, (p1[0] + rng.uniform(-3, 3), p1[1] + rng.uniform(-3, 3)))
                stop = min(k.t + rng.uniform(5, 15) * 60, T - 1)       # k.t cannot pass T, so an uncapped stop never ends
                while k.t < stop:
                    k.walk(p1); k.stay(rng.uniform(10, 60), False, _g(rng)); k.walk(p2); k.stay(rng.uniform(10, 60), False, _g(rng))
            k.walk(sp)
        k.leave(door, T); tracks.append(k); labels.append('worker, standing desk' if sdesk else 'worker')
    free = [s for i, s in enumerate(seats) if i not in set(order.tolist())]
    for _ in range(int(rng.integers(0, 4))):
        k = Track(T); k.away(rng.uniform(0.3, 7) * 3600); k.enter(door); dur = rng.uniform(10, 60) * 60
        if free and rng.random() < 0.5:
            s = free[rng.integers(len(free))]; k.walk((s['x'], s['y'])); k.stay(dur, True, s['gaze'])
        else:
            o = seats[order[rng.integers(n)]]
            k.walk(_clip(scn, (o['x'] - 0.8 * o['gaze'][0], o['y'] + rng.uniform(-0.5, 0.5)))); k.stay(dur, False, _g(rng))
        k.leave(door, T); tracks.append(k); labels.append('visitor')
    return tracks, labels


# ------------------------------------------------------------------ waiting room
def _waiting_day(scn, rng, T):
    door = scn['door']; d = scn['desk']; seats = scn['seats']; tracks = []; labels = []
    rate = float(np.clip(12 * np.exp(rng.normal(0, 0.6)), 3, 30)); visit_mean = rng.uniform(10, 40) * 60
    p_stand = rng.uniform(0.05, 0.30); p_corner = rng.uniform(0, 0.3)
    for ri in range(2 if rng.random() < 0.25 else 1):
        desk = (d['x'] - 0.9 * ri, d['y']); k = Track(T); k.away(rng.uniform(0, 300)); k.enter(door); k.walk(desk); lunched = False
        while k.t < T:
            standing = rng.random() < 0.15
            k.stay(min(rng.uniform(20, 110) * 60, max(1, T - k.t)), not standing, d['gaze'])
            if k.t >= T: break
            u = rng.random()
            if u < 0.5:
                out = rng.uniform(30, 40) * 60 if (not lunched and k.t > 3.5 * 3600) else rng.uniform(5, 10) * 60
                lunched = lunched or k.t > 3.5 * 3600; k.leave(door, out); k.enter(door)
            else:
                k.walk(stand_dest(scn, rng, p_corner)); k.stay(rng.uniform(1, 5) * 60, False, _g(rng))
            k.walk(desk)
        tracks.append(k); labels.append('receptionist')
    free_at = np.zeros(len(seats)); t = 0.0
    while True:
        t += rng.exponential(3600 / rate)
        if t > T - 300: break
        for gi in range(int(rng.choice([1, 1, 1, 1, 1, 1, 1, 2, 2, 3]))):
            dwell = 180 + rng.exponential(max(60.0, visit_mean - 180)); v = Track(T); v.away(t + 2 * gi); v.enter(door)
            v.walk(_clip(scn, (d['x'] + rng.uniform(-0.6, 0.6), d['y'] - rng.uniform(0.8, 1.6)))); v.stay(rng.uniform(30, 240), False, (0, 1))
            free = np.flatnonzero(free_at <= v.t)
            if len(free) == 0 or rng.random() < p_stand:
                stop = v.t + dwell
                while v.t < min(stop, T):
                    v.walk(stand_dest(scn, rng, p_corner)); v.stay(min(rng.uniform(120, 900), max(1, stop - v.t)), False, _g(rng))
                lab = 'visitor, standing'
            else:
                si = int(rng.choice(free)); free_at[si] = v.t + dwell + 30; s = seats[si]
                v.walk((s['x'], s['y'])); v.stay(dwell, True, s['gaze']); lab = 'visitor'
            v.leave(door, T); tracks.append(v); labels.append(lab)
    return tracks, labels


def make_day_var(scn, seed):
    rng = np.random.default_rng(seed); T = DAY_S
    tracks, labels = {'office': _office_day, 'classroom': _class_day, 'waiting': _waiting_day}[scn['kind']](scn, rng, T)
    for k in tracks:
        k.xy[:, 0] = np.clip(k.xy[:, 0], 0.15, scn['LX'] - 0.15); k.xy[:, 1] = np.clip(k.xy[:, 1], 0.15, scn['LY'] - 0.15)
        nrm = np.hypot(k.gaze[:, 0], k.gaze[:, 1]); k.gaze /= np.maximum(nrm, 1e-6)[:, None]
    st = lambda a: np.stack([getattr(k, a) for k in tracks], 1)
    inf = np.zeros(len(tracks), bool); inf[0] = True
    return dict(xy=st('xy'), z=st('z'), present=st('present'), seated=st('seated'), gaze=st('gaze'), infector=inf, label=np.array(labels))


if __name__ == '__main__':
    from scenarios import SCENARIOS
    for key in ('classroom_4L_T60', 'office_4L_T60', 'waiting_2L_T60'):
        for seed in range(2000, 2008):
            d = make_day_var(SCENARIOS[key], seed); pr = d['present']; hrs = pr.sum(0) / 3600
            lab, cnt = np.unique(d['label'], return_counts=True)
            print(f"{key} {seed}: people {pr.shape[1]:3d}, in room mean {pr.sum(1).mean():5.1f} max {pr.sum(1).max():2d}, hours per person median {np.median(hrs):.1f} max {hrs.max():.1f}, "
                  f"seated {100 * d['seated'][pr].mean():3.0f}%, occupied {100 * pr.any(1).mean():3.0f}% of day, {dict(zip(lab.tolist(), cnt.tolist()))}")
