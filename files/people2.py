"""People in the second generation of rooms (rooms2.py), 2026-12-18. Same output format as agents_var.make_day_var.
Every range is still ASSUMED. Nothing here was fitted to measured tracks: there are none for these rooms. The changes
below answer the audit of the first generation (README 12-18 10:40, logs/audit_movement.txt).

What changed against agents_var.py, agents_tall.py and agents_health.py
  Day length  The room is open scn['day_h'] hours (9 to 12) and each person keeps their own hours inside that:
              full-time staff 8 to 9.5 h on site including lunch (BLS time-use survey 2024: 8.4 h of work on a weekday
              worked), part-timers 4 to 6 h, nurses 12 h shifts in two cases of three (Stimpfel 2012: 65% of hospital
              nurses), guards 8 or 12 h, shop and restaurant staff 4 to 9 h with the next person taking over.
              Before, everybody's day was 8 h with lunch inside it.
  Office      Each worker spends 15 to 65% of the day in meetings or working elsewhere, and 20% are part-time. Measured
              on 72 simulated days: 4.2 h at the own desk at the median, 22% of workers three hours or less, 31% five
              hours or more, the longest 7.6 h (XY Sense desk sensors, 2023: of desks in use on a day, 29% are
              occupied three hours or less and 14% five hours or more; so this still leans to long desk days).
              Colleague visits stand beside the desk, not on it.
  Classroom   A 6.3 to 7 h school day (NCES: 6.64 h) with lunch and two recesses mostly outside and up to two lessons
              elsewhere (gym, music); the teacher is at the desk before and after. Pupils have a seat from the room's
              own list.
  Posts       Seated staff (reception, technician, clinician at a desk) sit 8 to 50 min at a time (was 20 to 110).
              Standing staff move: a cashier within 0.4 m of the till, counter staff along the counter, a guard within
              2 m of the post with rounds of the room, a host at the stand only at peak times and walking parties to
              tables. Before, each stood on one point all shift.
  Standing    Places to stand are the room's fixed spots, along a wall or the open floor, never within 0.5 m of a seat.
              The first generation sent up to 30% of standing stops to within 0.6 to 2.2 m of a fixture on purpose;
              that is gone, because people do not know where the fixtures are.
  Consulting  In half the rooms the clinician comes in for each appointment and leaves (US practice).
Walking is still in straight lines at 1.2 m/s through furniture (it is 1 to 2% of anyone's time in the room).
Head point: 1.8 m standing, 1.3 m seated, 1.0 m lying, as before (the heights the standards assess at).
"""
import numpy as np
from agents import Track

H = 3600.0
BED_Z = 1.0


def _clip(scn, p, m=0.25): return (float(np.clip(p[0], m, scn['LX'] - m)), float(np.clip(p[1], m, scn['LY'] - m)))


def _g(rng):
    v = rng.normal(size=2); return (float(v[0]), float(v[1])) if np.hypot(*v) > 1e-3 else (1.0, 0.0)


def _furniture(scn):
    if '_furn' not in scn:
        P = [(q['x'], q['y']) for q in scn.get('seats', [])]
        for nm in ('desk', 'desk2', 'tech', 'teacher_desk'):
            if scn.get(nm): P.append((scn[nm]['x'], scn[nm]['y']))
        P += [(t['x'], t['y']) for t in scn.get('tills', [])] + [(b['x'], b['y']) for b in scn.get('beds', [])] + [(c['x'], c['y']) for c in scn.get('chairs', [])]
        scn['_furn'] = np.array(P, float).reshape(-1, 2)
    return scn['_furn']


def floor_spot(scn, rng):
    """A place to stand: one of the room's fixed spots, along a wall, or the open floor; not on a seat."""
    F = _furniture(scn); LX, LY = scn['LX'], scn['LY']; sp = scn.get('spots'); p = (LX / 2, LY / 2)
    for _ in range(30):
        u = rng.random()
        if sp and u < 0.45:
            s = sp[int(rng.integers(len(sp)))]; p = (s['x'] + rng.uniform(-0.3, 0.3), s['y'] + rng.uniform(-0.3, 0.3))
        elif u < 0.70:
            w = int(rng.integers(4)); d = rng.uniform(0.4, 0.9)
            p = (d if w == 0 else LX - d if w == 1 else rng.uniform(0.5, LX - 0.5), rng.uniform(0.5, LY - 0.5) if w < 2 else d if w == 2 else LY - d)
        else: p = (rng.uniform(0.6, LX - 0.6), rng.uniform(0.6, LY - 0.6))
        p = _clip(scn, p)
        if any(x0 <= p[0] <= x0 + w and y0 <= p[1] <= y0 + l for x0, y0, w, l in scn.get('shelving', ())): continue       # not inside a shelf unit
        if len(F) == 0 or float(np.hypot(F[:, 0] - p[0], F[:, 1] - p[1]).min()) >= 0.5: return p
    return p if not scn.get('shelving') else (scn['spots'][0]['x'], scn['spots'][0]['y'])


def beside(scn, seat, rng, d=0.9):
    """Standing next to somebody's seat: to one side of it and a little behind."""
    g = seat['gaze']; s = float(rng.choice([-1, 1]))
    return _clip(scn, (seat['x'] - g[1] * s * d - 0.2 * g[0] + rng.uniform(-0.15, 0.15), seat['y'] + g[0] * s * d - 0.2 * g[1] + rng.uniform(-0.15, 0.15)))


def lie(k, dur, gaze):
    a = k.t; k.stay(dur, True, gaze); k.z[a:k.t] = BED_Z


def cover(rng, T, lo, hi, first=None):
    """Shifts one after another that keep a post staffed over the opening hours: [(t0, t1), ...] in seconds."""
    out = []; t = rng.uniform(0, 600)
    while t < T - 1800:
        ln = (first if (first and not out) else rng.uniform(lo, hi)) * H; out.append((t, min(T, t + ln))); t = t + ln - 300
    return out


def seated_post(scn, rng, T, post, door, t0, t1, stand_share=0.10):
    """Staff with a seat: 8 to 50 min at it, then out of the room, an errand in the room, or round the desk to help someone."""
    k = Track(T); p = (post['x'], post['y']); gz = post['gaze']; k.away(t0); k.enter(door); k.walk(p)
    lunch_at = t0 + (t1 - t0) * rng.uniform(0.4, 0.6) if t1 - t0 > 5.5 * H else None
    while k.t < t1:
        dur = rng.uniform(8, 50) * 60
        if lunch_at is not None and k.t + dur > lunch_at:
            k.stay(max(1, lunch_at - k.t), True, gz); k.leave(door, rng.uniform(30, 45) * 60); k.enter(door); k.walk(p); lunch_at = None; continue
        k.stay(max(1, min(dur, t1 - k.t)), rng.random() >= stand_share, gz)
        if k.t >= t1: break
        u = rng.random()
        if u < 0.35: k.leave(door, rng.uniform(3, 10) * 60); k.enter(door)
        elif u < 0.80: k.walk(floor_spot(scn, rng)); k.stay(rng.uniform(30, 180), False, _g(rng))
        else:
            k.walk(_clip(scn, (p[0] + gz[0] * 0.9 + rng.uniform(-0.5, 0.5), p[1] + gz[1] * 0.9 + rng.uniform(-0.5, 0.5)))); k.stay(rng.uniform(60, 240), False, (-gz[0], -gz[1] + 1e-3))
        k.walk(p)
    k.leave(door, T); return k


def standing_post(scn, rng, T, where, door, t0, t1, gaze, hop, p_break=0.07, out_door=None, p_out=0.0, errand=None, p_errand=0.0):
    """Staff who work standing in an area: where() draws a point in it, and the person moves to a new one every hop seconds."""
    k = Track(T); k.away(t0); k.enter(door); k.walk(where()); lunch_at = t0 + (t1 - t0) * rng.uniform(0.4, 0.6) if t1 - t0 > 5.5 * H else None
    for _ in range(20000):
        if k.t >= t1: break
        if lunch_at is not None and k.t > lunch_at:
            k.leave(door, rng.uniform(30, 45) * 60); k.enter(door); lunch_at = None; continue
        u = rng.random()
        if u < p_break: k.leave(door, rng.uniform(3, 10) * 60); k.enter(door)
        elif out_door is not None and u < p_break + p_out: k.leave(out_door, rng.uniform(20, 150)); k.enter(out_door)
        elif errand is not None and u < p_break + p_out + p_errand: errand(k)
        else: k.walk(where()); k.stay(max(1, min(rng.uniform(*hop), t1 - k.t)), False, gaze)
    k.leave(door, T); return k


def walker(scn, rng, T, door, dest, dwell, t0, t1, home=None, p_home=0.0, out_door=None, p_out=0.0):
    """Staff on their feet all shift (shop floor, waiters, nurses use their own loop)."""
    k = Track(T); k.away(t0); k.enter(door); lunch_at = t0 + (t1 - t0) * rng.uniform(0.4, 0.6) if t1 - t0 > 5.5 * H else None
    for _ in range(20000):
        if k.t >= t1: break
        if lunch_at is not None and k.t > lunch_at:
            k.leave(door, rng.uniform(30, 40) * 60); k.enter(door); lunch_at = None; continue
        u = rng.random()
        if home is not None and u < p_home: k.walk(home()); k.stay(max(1, min(rng.uniform(30, 180), t1 - k.t)), False, _g(rng))
        elif out_door is not None and u < p_home + p_out: k.leave(out_door, rng.uniform(30, 180)); k.enter(out_door)
        else: k.walk(dest()); k.stay(max(1, min(rng.uniform(*dwell), t1 - k.t)), False, _g(rng))
    k.leave(door, T); return k


# ------------------------------------------------------------------ office
def _office_day(scn, rng, T):
    seats = scn['seats']; door = scn['door']; n = int(np.clip(round(len(seats) * rng.uniform(0.4, 0.95)), 2, len(seats))); order = rng.permutation(len(seats))[:n]
    tracks = []; labels = []; huddle = None
    if rng.random() < 0.5:
        m0 = rng.uniform(1.0, 3.0) * H; huddle = (m0, m0 + rng.uniform(10, 20) * 60, floor_spot(scn, rng))
    for si in order:
        seat = seats[si]; sp = (seat['x'], seat['y']); gz = seat['gaze']; k = Track(T)
        full = rng.random() < 0.80; span = (rng.uniform(8.0, 9.5) if full else rng.uniform(4.0, 6.0)) * H
        start = rng.uniform(0, min(1.5 * H, T - span) if full else T - span); end = start + span
        bout_mean = rng.uniform(10, 45) * 60; sdesk = rng.random() < 0.2; stand_share = rng.uniform(0.2, 0.4); away_share = rng.uniform(0.15, 0.65)
        p_meet = min(0.9, away_share * (bout_mean + 440) / (3450 * (1 - away_share) + 320 * away_share))      # so that meetings (57 min on average) take that share of the day
        lunch_at = start + span * rng.uniform(0.4, 0.6) if span > 5.5 * H and rng.random() < 0.85 else None; met = huddle is None
        k.away(start); k.enter(door); k.walk(sp)

        def desk(dur):
            k.stay(max(0, dur), not (sdesk and rng.random() < stand_share), gz)
        for _ in range(5000):
            if k.t >= end: break
            nxt = k.t + rng.exponential(bout_mean) + 120
            te, what = min([(end, 'end')] + ([(huddle[0], 'huddle')] if not met else []) + ([(lunch_at, 'lunch')] if lunch_at is not None else []))
            if nxt > te:
                desk(te - k.t)
                if what == 'end': break
                if what == 'huddle':
                    met = True
                    if k.t < huddle[1]:
                        k.walk(_clip(scn, (huddle[2][0] + rng.uniform(-0.7, 0.7), huddle[2][1] + rng.uniform(-0.7, 0.7)))); k.stay(max(1, huddle[1] - k.t), False, _g(rng)); k.walk(sp)
                else:
                    lunch_at = None; k.leave(door, rng.uniform(30, 60) * 60); k.enter(door); k.walk(sp)
                continue
            desk(nxt - k.t)
            if rng.random() < p_meet: k.leave(door, rng.uniform(25, 90) * 60); k.enter(door)          # a meeting or work somewhere else
            else:
                v = rng.random()
                if v < 0.40: k.leave(door, rng.uniform(3, 10) * 60); k.enter(door)
                elif v < 0.65 and n > 1:
                    o = seats[int(rng.choice([j for j in order if j != si]))]; tgt = beside(scn, o, rng)
                    k.walk(tgt); k.stay(rng.uniform(2, 8) * 60, False, (o['x'] - tgt[0] + 1e-3, o['y'] - tgt[1]))
                elif v < 0.93: k.walk(floor_spot(scn, rng)); k.stay(rng.uniform(1, 6) * 60, False, _g(rng))
                else:                                                                                 # a phone call, pacing between two places
                    p1 = floor_spot(scn, rng); p2 = floor_spot(scn, rng); stop = min(k.t + rng.uniform(3, 10) * 60, end)
                    for _ in range(200):
                        if k.t >= stop: break
                        k.walk(p1); k.stay(rng.uniform(10, 60), False, _g(rng)); k.walk(p2); k.stay(rng.uniform(10, 60), False, _g(rng))
            k.walk(sp)
        k.leave(door, T); tracks.append(k); labels.append('worker, standing desk' if sdesk else 'worker')
    free = [s for i, s in enumerate(seats) if i not in set(order.tolist())]
    for _ in range(int(rng.integers(0, 4))):
        k = Track(T); k.away(rng.uniform(0.5, T / H - 1.5) * H); k.enter(door); dur = rng.uniform(10, 60) * 60
        if free and rng.random() < 0.5:
            s = free[int(rng.integers(len(free)))]; k.walk((s['x'], s['y'])); k.stay(dur, True, s['gaze'])
        else:
            o = seats[int(order[rng.integers(n)])]; k.walk(beside(scn, o, rng)); k.stay(dur, False, _g(rng))
        k.leave(door, T); tracks.append(k); labels.append('visitor')
    return tracks, labels


# ------------------------------------------------------------------ classroom
def _class_day(scn, rng, T):
    seats = scn['seats']; door = scn['door']; td = scn['teacher_desk']; tdp = (td['x'], td['y']); x0, x1, y0, y1 = scn['teacher_zone']
    n = int(np.clip(round(len(seats) * rng.uniform(0.8, 1.0)), 1, len(seats))); order = rng.permutation(len(seats))[:n]
    t_open = rng.uniform(30, 50) * 60; t_close = t_open + rng.uniform(6.3, 7.0) * H; lunch_idx = int(rng.integers(2, 4)); rec = {int(rng.integers(0, 2)), lunch_idx + 1}
    lessons = []; gaps = []; t = t_open + rng.uniform(60, 300)
    for i in range(12):
        dur = rng.uniform(40, 75) * 60
        if t + 40 * 60 > t_close: break
        b = min(t + dur, t_close); lessons.append([int(t), int(b), str(rng.choice(['lecture', 'lecture', 'test', 'group', 'present', 'activity']))])
        gap = rng.uniform(35, 50) * 60 if i == lunch_idx else rng.uniform(15, 20) * 60 if i in rec else rng.uniform(3, 8) * 60
        gaps.append(('lunch' if i == lunch_idx else 'recess' if i in rec else 'short', gap)); t = b + gap
    NL = len(lessons)
    for j in rng.permutation(NL)[:int(rng.choice([0, 1, 1, 1, 2]))]: lessons[int(j)][2] = 'elsewhere'       # gym, music, library: the class leaves
    centers = {i: [seats[int(j)] for j in rng.choice(order, max(2, n // 4), replace=False)] for i, l in enumerate(lessons) if l[2] == 'group'} if n >= 2 else {}
    p_out = rng.uniform(0.7, 1.0); tracks = []; labels = []
    for si in order:
        seat = seats[int(si)]; sp = (seat['x'], seat['y']); gz = seat['gaze']; k = Track(T); first, last = 0, NL - 1; u = rng.random()
        if u < 0.05: first = int(rng.integers(0, NL))
        elif u < 0.10: last = int(rng.integers(0, NL))
        k.away(max(0, (t_open if first == 0 else lessons[first][0]) + rng.uniform(-600, 300))); k.enter(door); k.walk(sp)
        for i in range(first, last + 1):
            a, b, style = lessons[i]
            if style == 'elsewhere':
                k.stay(max(0, a + rng.uniform(0, 120) - k.t), True, gz); k.leave(door, max(0, b - rng.uniform(0, 120) - k.t)); k.enter(door); k.walk(sp)
            elif style in ('lecture', 'test') and rng.random() < 0.08:
                k.stay(max(0, rng.uniform(a + 300, max(a + 301, b - 600)) - k.t), True, gz)
                if rng.random() < 0.6: k.leave(door, rng.uniform(120, 360)); k.enter(door)
                else: k.walk((rng.uniform(x0, x1), rng.uniform(y0, y1))); k.stay(rng.uniform(20, 120), False, (-1, 0))
                k.walk(sp)
            elif style == 'group' and i in centers:
                k.stay(max(0, a + rng.uniform(180, 480) - k.t), True, gz); c = centers[i][int(rng.integers(len(centers[i])))]
                k.walk(beside(scn, c, rng, 0.7)); k.stay(max(0, b - 120 - k.t), rng.random() > 0.2, _g(rng)); k.walk(sp)
            elif style == 'present' and rng.random() < 0.4:
                k.stay(max(0, rng.uniform(a + 120, max(a + 121, b - 480)) - k.t), True, gz)
                k.walk((rng.uniform(x0, x1), rng.uniform(y0, y1))); k.stay(rng.uniform(180, 360), False, (1, 0)); k.walk(sp)
            elif style == 'activity':
                t0 = a + rng.uniform(120, 600); t1 = min(t0 + (b - a) * rng.uniform(0.3, 0.7), b - 60); k.stay(max(0, t0 - k.t), True, gz)
                for _ in range(200):
                    if k.t >= t1: break
                    k.walk(floor_spot(scn, rng)); k.stay(min(rng.uniform(60, 300), max(1, t1 - k.t)), False, _g(rng))
                k.walk(sp)
            k.stay(max(0, b - k.t), True, gz)
            if i == last: break
            kind, gap = gaps[i]
            if kind == 'lunch' or (kind == 'recess' and rng.random() < p_out): k.leave(door, max(0, gap - rng.uniform(20, 90))); k.enter(door); k.walk(sp)
            elif kind == 'recess' or rng.random() < 0.2: k.walk(floor_spot(scn, rng)); k.stay(gap * rng.uniform(0.4, 0.8), False, _g(rng)); k.walk(sp)
        if last == NL - 1: k.stay(max(0, t_close + rng.uniform(0, 300) - k.t), True, gz)
        k.leave(door, T); tracks.append(k); labels.append('student')
    k = Track(T); k.away(rng.uniform(0, max(1, t_open - 900))); k.enter(door); k.walk(tdp); p_roam = float(rng.choice([0.0, 0.2, 0.5]))       # teacher
    for i, (a, b, style) in enumerate(lessons):
        k.stay(max(0, a - k.t), True, td['gaze'])
        if style == 'elsewhere':
            if rng.random() < 0.5: k.leave(door, max(0, b - k.t)); k.enter(door); k.walk(tdp)
            else: k.stay(max(0, b - k.t), True, td['gaze'])
        for _ in range(500):
            if k.t >= b: break
            u = rng.random(); seated = False; dur = rng.uniform(60, 420)
            if style == 'test': dest, seated, dur = (tdp, True, rng.uniform(300, 900)) if u < 0.6 else (floor_spot(scn, rng), False, rng.uniform(30, 180))
            elif style in ('group', 'activity'): dest, dur = floor_spot(scn, rng), rng.uniform(60, 240)
            elif style == 'present': dest, dur = floor_spot(scn, rng), rng.uniform(300, 900)
            elif u < p_roam: dest = floor_spot(scn, rng)
            elif u < p_roam + 0.15: dest, seated = tdp, True
            else: dest = (rng.uniform(x0, x1), rng.uniform(y0, y1))
            k.walk(dest); k.stay(min(dur, max(1, b - k.t)), seated, (1, rng.normal(0, 0.3)), jitter=0.0 if seated else 0.02, rng=rng)
        if i < NL - 1:
            kind, gap = gaps[i]
            if kind != 'short' and rng.random() < 0.7: k.leave(door, max(0, gap - 120)); k.enter(door)
            k.walk(tdp)
    k.walk(tdp); k.stay(rng.uniform(15, 60) * 60, True, td['gaze']); k.leave(door, T); tracks.append(k); labels.append('teacher')
    for _ in range(int(rng.choice([0, 0, 0, 1, 1, 2]))) if NL else []:                                   # aides, observers
        k = Track(T); i0 = int(rng.integers(0, NL)); i1 = min(NL - 1, i0 + int(rng.integers(0, 3))); k.away(max(0, lessons[i0][0] - 60)); k.enter(door)
        for _ in range(200):
            if k.t >= lessons[i1][1]: break
            k.walk(floor_spot(scn, rng)); k.stay(min(rng.uniform(300, 900), max(1, lessons[i1][1] - k.t)), rng.random() < 0.5, _g(rng))
        k.leave(door, T); tracks.append(k); labels.append('other adult')
    return tracks, labels


# ------------------------------------------------------------------ waiting room
def _waiting_day(scn, rng, T):
    door = scn['door']; d = scn['desk']; seats = scn['seats']; tracks = []; labels = []
    visit_mean = rng.uniform(10, 40) * 60; p_stand = rng.uniform(0.03, 0.15)
    rate = max(2.0, rng.uniform(0.15, 0.9) * len(seats) / (visit_mean / H) / 1.4)     # arrivals an hour sized to the seats: 15 to 90% of them taken on average (1.4 people per arrival)
    sh = rng.uniform(8.0, 8.75) * H; t0 = rng.uniform(0, T - sh); tracks.append(seated_post(scn, rng, T, d, door, t0, t0 + sh)); labels.append('staff: receptionist')
    if rng.random() < 0.25:
        s2 = rng.uniform(4.0, 8.5) * H; a = rng.uniform(0, T - s2); tracks.append(seated_post(scn, rng, T, scn['desk2'], door, a, a + s2)); labels.append('staff: receptionist')
    free_at = np.zeros(len(seats)); t = t0 + 300
    while True:
        t += rng.exponential(3600 / rate)
        if t > t0 + sh - 900: break
        for gi in range(int(rng.choice([1, 1, 1, 1, 1, 1, 1, 2, 2, 3]))):
            dwell = 180 + rng.exponential(max(60.0, visit_mean - 180)); v = Track(T); v.away(t + 2 * gi); v.enter(door); r = rng.uniform(0.9, 1.5); lat = rng.uniform(-0.5, 0.5)
            v.walk(_clip(scn, (d['x'] + d['gaze'][0] * r - d['gaze'][1] * lat, d['y'] + d['gaze'][1] * r + d['gaze'][0] * lat))); v.stay(rng.uniform(30, 240), False, (-d['gaze'][0], -d['gaze'][1] + 1e-3))
            free = np.flatnonzero(free_at <= v.t)
            if len(free) == 0 or rng.random() < p_stand:
                stop = min(v.t + dwell, T)
                for _ in range(200):
                    if v.t >= stop: break
                    v.walk(floor_spot(scn, rng)); v.stay(min(rng.uniform(120, 900), max(1, stop - v.t)), False, _g(rng))
                lab = 'visitor, standing'
            else:
                si = int(rng.choice(free)); free_at[si] = v.t + dwell + 30; s = seats[si]; v.walk((s['x'], s['y'])); v.stay(dwell, True, s['gaze']); lab = 'visitor'
            v.leave(door, T); tracks.append(v); labels.append(lab)
    return tracks, labels


# ------------------------------------------------------------------ lobby
def _lobby_day(scn, rng, T):
    door, door2 = scn['door'], scn['door2']; desk = scn['desk']; seats = scn['seats']; tracks = []; labels = []
    rate = float(np.clip(25 * np.exp(rng.normal(0, 0.5)), 10, 50)); p_desk = rng.uniform(0.2, 0.6); p_wait = rng.uniform(0.05, 0.3)
    front = (desk['x'] + 0.9 * desk['gaze'][0], desk['y'] + 0.9 * desk['gaze'][1])
    sh = rng.uniform(8.0, 9.0) * H; a = rng.uniform(0, 1.5 * H); tracks.append(seated_post(scn, rng, T, desk, door2, a, a + sh)); labels.append('staff: receptionist')
    if rng.random() < 0.5: tracks.append(seated_post(scn, rng, T, desk, door2, a + sh - 300, T)); labels.append('staff: receptionist')         # evening cover
    if rng.random() < 0.3:
        s2 = rng.uniform(4.0, 8.5) * H; b = rng.uniform(0, T - s2); tracks.append(seated_post(scn, rng, T, scn['desk2'], door2, b, b + s2)); labels.append('staff: receptionist')
    if scn['guard']:
        g = scn['guard']

        def post():
            r = g['radius'] * np.sqrt(rng.random()); th = rng.uniform(0, 2 * np.pi); return _clip(scn, (g['x'] + r * np.cos(th), g['y'] + r * np.sin(th)))

        def rounds(k):
            for _ in range(int(rng.integers(3, 7))): k.walk(floor_spot(scn, rng)); k.stay(rng.uniform(10, 40), False, _g(rng))
        for t0, t1 in cover(rng, T, 8.0, 8.0, first=12.0 if rng.random() < 0.5 else 8.0):
            tracks.append(standing_post(scn, rng, T, post, door2, t0, t1, g['gaze'], (300, 1800), p_break=0.15, errand=rounds, p_errand=0.2)); labels.append('staff: guard')
    free_at = np.zeros(len(seats)); t = 0.0
    while True:
        t += rng.exponential(3600 / rate)
        if t > T - 120: break
        v = Track(T); v.away(t); inward = rng.random() < 0.5; p0, p1 = (door, door2) if inward else (door2, door); v.enter(p0); lab = 'visitor'
        if inward and rng.random() < p_desk:
            v.walk(_clip(scn, (front[0] + rng.uniform(-0.5, 0.5), front[1] + rng.uniform(-0.5, 0.5)))); v.stay(rng.uniform(20, 120), False, (-desk['gaze'][0], -desk['gaze'][1] + 1e-3))
            if rng.random() < p_wait:
                dwell = rng.uniform(2, 15) * 60; free = np.flatnonzero(free_at <= v.t)
                if len(free) and rng.random() < 0.7:
                    si = int(rng.choice(free)); free_at[si] = v.t + dwell + 30; s = seats[si]; v.walk((s['x'], s['y'])); v.stay(dwell, True, s['gaze'])
                else: v.walk(floor_spot(scn, rng)); v.stay(dwell, False, _g(rng)); lab = 'visitor, waits standing'
        v.leave(p1, T); tracks.append(v); labels.append(lab)
    return tracks, labels


# ------------------------------------------------------------------ shop
def _shop_day(scn, rng, T):
    door = scn['door']; tills = scn['tills']; spots = scn['spots']; tracks = []; labels = []
    rate = float(np.clip(18 * np.exp(rng.normal(0, 0.5)), 8, 40)); p_buy = rng.uniform(0.5, 0.9); n_open = int(rng.integers(1, len(tills) + 1))

    def shelf():
        if rng.random() < 0.8:
            s = spots[int(rng.integers(len(spots)))]; return _clip(scn, (s['x'] + rng.uniform(-0.4, 0.4), s['y'] + rng.uniform(-0.4, 0.4)))
        return floor_spot(scn, rng)
    for p in tills[:n_open]:
        def at(p=p):
            r = p['radius'] * np.sqrt(rng.random()); th = rng.uniform(0, 2 * np.pi); return _clip(scn, (p['x'] + r * np.cos(th), p['y'] + r * np.sin(th)))

        def help_out(k):
            k.walk(shelf()); k.stay(rng.uniform(30, 180), False, _g(rng))
        for t0, t1 in cover(rng, T, 4.0, 8.5):
            tracks.append(standing_post(scn, rng, T, at, door, t0, t1, p['gaze'], (120, 600), p_break=0.07, errand=help_out, p_errand=0.05)); labels.append('staff: cashier')
    for _ in range(scn['n_floor']):
        for t0, t1 in cover(rng, T, 4.0, 8.5): tracks.append(walker(scn, rng, T, door, shelf, (60, 600), t0, t1)); labels.append('staff: floor')
    t = 0.0
    while True:
        t += rng.exponential(3600 / rate)
        if t > T - 120: break
        for gi in range(int(rng.choice([1, 1, 1, 2]))):
            v = Track(T); v.away(t + 2 * gi); v.enter(door)
            for _ in range(int(rng.integers(2, 9))): v.walk(shelf()); v.stay(rng.uniform(20, 180), False, _g(rng))
            if rng.random() < p_buy:
                p = tills[int(rng.integers(n_open))]
                v.walk(_clip(scn, (p['x'] + 0.9 * p['gaze'][0] + rng.uniform(-0.2, 0.2), p['y'] + rng.uniform(-0.3, 1.5)))); v.stay(rng.uniform(30, 180), False, (-p['gaze'][0], 1e-3))
            v.leave(door, T); tracks.append(v); labels.append('customer')
    return tracks, labels


# ------------------------------------------------------------------ restaurant
def _restaurant_day(scn, rng, T):
    door, kitchen = scn['door'], scn['door2']; c = scn['counter']; seats = scn['seats']; tables = scn['tables']; tracks = []; labels = []
    l0 = rng.uniform(0.5, 1.5) * H; l1 = l0 + rng.uniform(1.5, 2.5) * H; d0 = rng.uniform(6.0, 7.0) * H; d1 = min(T - 1800, d0 + rng.uniform(2.0, 3.0) * H)
    r_peak = rng.uniform(6, 20); r_off = rng.uniform(1, 6); peak = lambda t: l0 <= t <= l1 or d0 <= t <= d1

    def along(): return _clip(scn, (rng.uniform(c['x0'], c['x1']), c['y'] + rng.uniform(-0.2, 0.2)))

    def table():
        tb = tables[int(rng.integers(len(tables)))]; return _clip(scn, (tb['x'] + rng.uniform(-0.3, 0.3), tb['y'] + float(rng.choice([-0.8, 0.8]))))
    for t0, t1 in cover(rng, T, 5.0, 9.0):
        tracks.append(standing_post(scn, rng, T, along, kitchen, t0, t1, c['gaze'], (20, 240), p_break=0.02, out_door=kitchen, p_out=0.15)); labels.append('staff: counter')
    for wi in range(int(rng.integers(1, scn['n_waiters'] + 1))):
        spans = cover(rng, T, 4.0, 8.0) if wi == 0 else [(lambda a, ln: (a, min(T, a + ln)))(rng.uniform(0, T - 4 * H), rng.uniform(4.0, 8.0) * H)]
        for t0, t1 in spans:
            home = lambda: _clip(scn, (rng.uniform(c['x0'], c['x1']), c['y'] - 0.9))
            tracks.append(walker(scn, rng, T, kitchen, table, (20, 90), t0, t1, home=home, p_home=0.2, out_door=kitchen, p_out=0.35)); labels.append('staff: waiter')
    if scn['host']:
        h = scn['host']

        def at():
            r = h['radius'] * np.sqrt(rng.random()); th = rng.uniform(0, 2 * np.pi); return _clip(scn, (h['x'] + r * np.cos(th), h['y'] + r * np.sin(th)))

        def seat_party(k):
            k.walk(table()); k.stay(rng.uniform(20, 60), False, _g(rng))
        for t0, t1 in ((max(0, l0 - 900), l1 + 900), (d0 - 900, min(T, d1 + 900))):
            tracks.append(standing_post(scn, rng, T, at, door, t0, t1, h['gaze'], (60, 360), p_break=0.04, errand=seat_party, p_errand=0.35)); labels.append('staff: host')
    table_free = np.zeros(len(tables)); t = 0.0
    while True:
        t += rng.exponential(3600 / (r_peak if peak(t) else r_off))
        if t > T - 1500: break
        free = np.flatnonzero(table_free <= t)
        if len(free) == 0: continue
        ti = int(rng.choice(free)); tb = tables[ti]; n = int(min(len(tb['seats']), rng.integers(1, 5))); dwell = rng.uniform(25, 90) * 60; table_free[ti] = t + dwell + 300
        for gi, si in enumerate(rng.permutation(tb['seats'])[:n]):
            s = seats[int(si)]; v = Track(T); v.away(t + 2 * gi); v.enter(door)
            if scn['host'] and peak(t):
                h = scn['host']; v.walk(_clip(scn, (h['x'] + rng.uniform(-0.4, 0.4), h['y'] + rng.uniform(-0.9, -0.5)))); v.stay(rng.uniform(10, 60), False, (0, 1))
            v.walk((s['x'], s['y'])); v.stay(dwell, True, s['gaze']); v.leave(door, T); tracks.append(v); labels.append('patron')
    return tracks, labels


# ------------------------------------------------------------------ hall
def _hall_day(scn, rng, T):
    door = scn['door']; seats = scn['seats']; x0, x1, y0, y1 = scn['stage']; tracks = []; labels = []; sessions = []; t = rng.uniform(0.3, 1.0) * H
    for _ in range(int(rng.integers(2, 5))):
        dur = rng.uniform(45, 100) * 60
        if t + dur > T - 900: break
        sessions.append((int(t), int(t + dur))); t += dur + rng.uniform(15, 60) * 60
    if not sessions: sessions = [(1800, 1800 + 3600)]
    NS = len(sessions); stay_all = float(rng.choice([0.0, 0.3, 1.0])); same_speaker = rng.random() < 0.3
    if scn['tech']:
        sh = rng.uniform(8.0, 8.75) * H; a = rng.uniform(0, T - sh); tracks.append(seated_post(scn, rng, T, scn['tech'], door, a, a + sh, stand_share=0.05)); labels.append('staff: technician')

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
            if i == 0: k.away(max(0, a + rng.uniform(-300, 120))); k.enter(door); k.walk(sp)
            k.stay(max(0, b - k.t), True, s['gaze'])
            if i == NS - 1: break
            gap = sessions[i + 1][0] - b
            if rng.random() < 0.5: k.leave(door, max(0, gap - rng.uniform(20, 90))); k.enter(door); k.walk(sp)
            else: k.walk(floor_spot(scn, rng)); k.stay(gap * rng.uniform(0.4, 0.8), False, _g(rng)); k.walk(sp)
        k.leave(door, T); tracks.append(k); labels.append('attendee, all sessions')
    for i, (a, b) in enumerate(sessions):
        for si in order[n_core:n_att[i]]:
            s = seats[int(si)]; k = Track(T); k.away(max(0, a + rng.uniform(-300, 120))); k.enter(door); k.walk((s['x'], s['y']))
            end = b - (rng.uniform(60, 900) if rng.random() < 0.05 else 0); k.stay(max(1, end - k.t), True, s['gaze']); k.leave(door, T); tracks.append(k); labels.append('attendee')
    return tracks, labels


# ------------------------------------------------------------------ clinic and hospital
def _sessions(rng, T):
    a0 = rng.uniform(0.3, 0.8) * H; b0 = a0 + rng.uniform(3.2, 3.8) * H; a1 = b0 + rng.uniform(40, 70) * 60
    return (a0, b0), (a1, min(T - 600, a1 + rng.uniform(3.2, 3.9) * H))


def _appointments(rng, blocks, dur_min, gap_s):
    out = []
    for a, b in blocks:
        t = a + rng.uniform(60, 300)
        for _ in range(200):
            dur = rng.uniform(*dur_min) * 60
            if t + dur > b: break
            out.append((t, dur)); t += dur + rng.uniform(*gap_s)
    return out


def _exam_day(scn, rng, T):
    door = scn['door']; desk = scn['desk']; dp = (desk['x'], desk['y']); ch, ch2, couch = scn['chair'], scn['chair2'], scn['couch']; tracks = []; labels = []
    stays = scn['clinician_stays']; appts = _appointments(rng, _sessions(rng, T), (10, 30) if stays else (20, 40), (60, 300) if stays else (300, 1500))
    c = Track(T); c.away(max(0, (appts[0][0] if appts else 600) - (rng.uniform(300, 900) if stays else 0))); c.enter(door)
    if stays: c.walk(dp)
    for t0, dur in appts:
        t_end = t0 + dur; exam = rng.random() < 0.5
        p = Track(T); p.away(t0); p.enter(door); p.walk((ch['x'], ch['y']))
        if stays:
            if t0 - c.t > 1500: c.leave(door, max(0, t0 - c.t - 240)); c.enter(door); c.walk(dp)
            c_in, c_out = c.t, t_end
        else:                                                              # the patient is roomed first and waits; the clinician comes in for part of the visit
            c_in = t0 + rng.uniform(3, 15) * 60; c_out = min(t_end - 60, c_in + rng.uniform(8, 20) * 60)
            m = Track(T); m.away(t0 + 5); m.enter(door); m.walk(beside(scn, ch, rng, 0.8)); m.stay(rng.uniform(120, 240), False, _g(rng)); m.leave(door, T); tracks.append(m); labels.append('staff: assistant')
            c.away(max(0, c_in - c.t)); c.enter(door); c.walk(dp)
        t_ex0 = c_in + 10 + (c_out - c_in) * rng.uniform(0.3, 0.6); t_ex1 = min(t_ex0 + rng.uniform(3, 10) * 60, c_out - 60)
        if exam and t_ex1 > t_ex0 + 60:
            p.stay(max(1, t_ex0 - p.t), True, ch['gaze']); p.walk((couch['x'], couch['y']))
            if rng.random() < 0.7: lie(p, max(1, t_ex1 - p.t), (0, -1))
            else: p.stay(max(1, t_ex1 - p.t), True, (1, 0))
            p.walk((ch['x'], ch['y']))
            c.stay(max(0, t_ex0 - c.t), True, desk['gaze']); c.walk(couch['stand']); c.stay(max(1, t_ex1 - c.t), False, (-1, 0.3)); c.walk(dp)
        p.stay(max(1, t_end - p.t), True, ch['gaze']); p.leave(door, T); tracks.append(p); labels.append('patient')
        c.stay(max(0, c_out - c.t), True, desk['gaze'])
        if not stays: c.leave(door, 0)
        if rng.random() < 0.25:
            q = Track(T); q.away(t0 + 3); q.enter(door); q.walk((ch2['x'], ch2['y'])); q.stay(max(1, t_end - q.t), True, ch2['gaze']); q.leave(door, T); tracks.append(q); labels.append('companion')
    if stays: c.stay(min(rng.uniform(5, 20) * 60, max(0, T - c.t)), True, desk['gaze'])
    c.leave(door, T); tracks.insert(0, c); labels.insert(0, 'staff: clinician' if stays else 'staff: clinician, visiting')
    return tracks, labels


def _nurse(scn, rng, T, door, t0, t1, bedside, desk):
    k = Track(T); k.away(t0); k.enter(door); lunch_at = t0 + (t1 - t0) * rng.uniform(0.4, 0.6); lunched = False
    for _ in range(20000):
        if k.t >= t1: break
        if not lunched and k.t > lunch_at:
            k.leave(door, rng.uniform(30, 40) * 60); k.enter(door); lunched = True; continue
        u = rng.random()
        if u < 0.55:
            pos, gz = bedside(); k.walk(pos); k.stay(max(1, min(rng.uniform(60, 480), t1 - k.t)), False, gz)
        elif u < 0.77 and desk is not None:
            k.walk(_clip(scn, (desk['x'] + rng.uniform(-0.6, 0.6), desk['y']))); k.stay(max(1, min(rng.uniform(120, 900), t1 - k.t)), rng.random() < 0.6, desk['gaze'])
        elif u < 0.87: k.walk(floor_spot(scn, rng)); k.stay(max(1, min(rng.uniform(30, 180), t1 - k.t)), False, _g(rng))
        else: k.leave(door, rng.uniform(3, 20) * 60); k.enter(door)
    k.leave(door, T); return k


def _ward_day(scn, rng, T):
    door = scn['door']; beds = scn['beds']; tracks = []; labels = []
    occ_rate = rng.uniform(0.7, 1.0); occ = [b for b in beds if rng.random() < occ_rate] or [beds[int(rng.integers(len(beds)))]]
    for b in occ:
        k = Track(T); hp = (b['x'], b['y']); cp = (b['chair']['x'], b['chair']['y']); start, end = 0.0, float(T); u = rng.random()
        if u < 0.08: start = rng.uniform(1, T / H - 3) * H
        elif u < 0.16: end = rng.uniform(2, T / H - 1) * H
        mobile = rng.random() < 0.7; chair_share = rng.uniform(0, 0.4) if mobile else 0.0
        if start > 0: k.away(start); k.enter(door)
        k.walk(hp)
        for _ in range(600):
            if k.t >= end: break
            bout = min(rng.uniform(20, 120) * 60, max(1, end - k.t)); u = rng.random()
            if u < chair_share: k.walk(cp); k.stay(bout, True, b['chair']['gaze']); k.walk(hp)
            elif u < chair_share + 0.3: k.stay(bout, True, b['gaze'])
            else: lie(k, bout, b['gaze'])
            if k.t >= end: break
            v = rng.random()
            if mobile and v < 0.35: k.leave(door, rng.uniform(4, 12) * 60); k.enter(door); k.walk(hp)
            elif v < 0.40: k.leave(door, rng.uniform(30, 120) * 60); k.enter(door); k.walk(hp)
        if end < T: k.leave(door, T)
        tracks.append(k); labels.append('in-patient')

    def bedside():
        b = occ[int(rng.integers(len(occ)))]; return _clip(scn, (b['side'][0] + rng.uniform(-0.2, 0.2), b['side'][1] + rng.uniform(-0.2, 0.2))), (-b['gaze'][0], 0.3)
    for _ in range(int(rng.integers(1, 3))):
        if rng.random() < 0.65: spans = [(rng.uniform(0, 300), T)]                      # a 12 hour shift
        else: spans = [(rng.uniform(0, 300), 8 * H), (8 * H - 600, T)]                    # an 8 hour shift, then the next nurse
        for t0, t1 in spans: tracks.append(_nurse(scn, rng, T, door, t0, t1, bedside, scn['desk'])); labels.append('staff: nurse')
    t_round = rng.uniform(0.5, 2.5) * H; order = rng.permutation(len(occ)); stops = [rng.uniform(3, 8) * 60 for _ in order]
    for di in range(int(rng.integers(2, 5))):
        k = Track(T); k.away(t_round + 2 * di); k.enter(door)
        for j, bi in enumerate(order):
            b = occ[int(bi)]; k.walk(_clip(scn, (b['side'][0] + rng.uniform(-0.5, 0.5), b['side'][1] + rng.uniform(-0.6, 0.2)))); k.stay(stops[j], False, (-b['gaze'][0], 0.3))
        k.leave(door, T); tracks.append(k); labels.append('staff: doctor')
    for b in occ:
        for _ in range(int(rng.choice([0, 0, 1, 1, 2]))):
            k = Track(T); k.away(rng.uniform(3.5, T / H - 1.2) * H); k.enter(door); dur = rng.uniform(30, 120) * 60
            if rng.random() < 0.7: k.walk((b['chair']['x'], b['chair']['y'])); k.stay(dur, True, b['chair']['gaze'])
            else: k.walk(_clip(scn, (b['side'][0] + rng.uniform(-0.3, 0.3), b['side'][1] + rng.uniform(-0.3, 0.3)))); k.stay(dur, False, (-b['gaze'][0], 0.3))
            k.leave(door, T); tracks.append(k); labels.append('visitor')
    if rng.random() < 0.6:
        k = Track(T); k.away(rng.uniform(0.5, T / H - 1) * H); k.enter(door); stop = k.t + rng.uniform(10, 20) * 60
        for _ in range(60):
            if k.t >= min(stop, T): break
            k.walk(floor_spot(scn, rng)); k.stay(rng.uniform(40, 120), False, _g(rng))
        k.leave(door, T); tracks.append(k); labels.append('staff: cleaner')
    return tracks, labels


def _dental_day(scn, rng, T):
    door = scn['door']; chairs = scn['chairs']; tracks = []; labels = []
    blocks = _sessions(rng, T); used = rng.permutation(len(chairs))[:int(rng.integers(max(2, len(chairs) // 2), len(chairs) + 1))]
    for ci in used:
        ch = chairs[int(ci)]; hp = (ch['x'], ch['y']); appts = _appointments(rng, blocks, (20, 60), (120, 600))
        for lab, base in [('staff: clinician', ch['clinician'])] + ([('staff: assistant', ch['assistant'])] if rng.random() < 0.8 else []):
            k = Track(T); k.away(max(0, (appts[0][0] if appts else 600) - rng.uniform(300, 900))); k.enter(door); k.walk(base)
            for t0, dur in appts:
                if t0 - k.t > 1500: k.leave(door, max(0, t0 - k.t - 240)); k.enter(door); k.walk(base)
                elif t0 - k.t > 180 and rng.random() < 0.5: k.walk(floor_spot(scn, rng)); k.stay(max(1, t0 - k.t - 30), False, _g(rng))     # notes, hand wash between patients
                for _ in range(400):                                                    # beside the chair, shifting around the patient's head
                    if k.t >= t0 + dur: break
                    pos = _clip(scn, (base[0] + rng.uniform(-0.3, 0.3), base[1] + rng.uniform(-0.3, 0.3))); k.walk(pos)
                    k.stay(max(1, min(rng.uniform(120, 600), t0 + dur - k.t)), rng.random() < 0.7, (ch['x'] - pos[0] + 1e-3, ch['y'] - pos[1]))
                    if k.t < t0 + dur - 120 and rng.random() < 0.15: k.walk(floor_spot(scn, rng)); k.stay(rng.uniform(30, 120), False, _g(rng))
            k.stay(min(rng.uniform(5, 20) * 60, max(0, T - k.t)), True, (ch['x'] - base[0] + 1e-3, ch['y'] - base[1])); k.leave(door, T); tracks.append(k); labels.append(lab)
        for t0, dur in appts:
            p = Track(T); p.away(t0); p.enter(door); p.walk(hp); lie(p, max(1, dur - 120), ch['gaze']); p.stay(60, True, ch['gaze']); p.leave(door, T); tracks.append(p); labels.append('patient')
    return tracks, labels


def _infusion_day(scn, rng, T):
    door = scn['door']; chairs = scn['chairs']; desk = scn['desk']; tracks = []; labels = []; taken = []
    for ch in chairs:
        hp = (ch['x'], ch['y']); t = rng.uniform(0.2, 1.0) * H
        for _ in range(6):
            dur = rng.uniform(2.5, 4.5) * H
            if t + dur > T - 600: break
            if rng.random() < 0.8:
                taken.append(ch); p = Track(T); p.away(t); p.enter(door); p.walk(hp); end = t + dur
                for _ in range(200):
                    if p.t >= end: break
                    bout = min(rng.uniform(15, 60) * 60, max(1, end - p.t))
                    if rng.random() < 0.7: lie(p, bout, ch['gaze'])
                    else: p.stay(bout, True, ch['gaze'])
                    if p.t < end - 900 and rng.random() < 0.15: p.leave(door, rng.uniform(4, 10) * 60); p.enter(door); p.walk(hp)
                p.leave(door, T); tracks.append(p); labels.append('day patient')
            t += dur + rng.uniform(10, 30) * 60
    targets = taken or chairs

    def bedside():
        ch = targets[int(rng.integers(len(targets)))]; pos = ch['clinician'] if rng.random() < 0.5 else ch['assistant']
        pos = _clip(scn, (pos[0] + rng.uniform(-0.2, 0.2), pos[1] + rng.uniform(-0.2, 0.2))); return pos, (ch['x'] - pos[0] + 1e-3, ch['y'] - pos[1])
    for _ in range(int(rng.integers(1, 4))):
        sh = T if rng.random() < 0.35 else rng.uniform(8.0, 9.0) * H; a = rng.uniform(0, max(1, T - sh))
        tracks.append(_nurse(scn, rng, T, door, a, min(T, a + sh), bedside, desk)); labels.append('staff: nurse')
    return tracks, labels


KINDS = dict(office=_office_day, classroom=_class_day, waiting=_waiting_day, lobby=_lobby_day, shop=_shop_day, restaurant=_restaurant_day, hall=_hall_day,
             exam=_exam_day, ward=_ward_day, dental=_dental_day, infusion=_infusion_day)


def make_day2(scn, seed, light=False, min_present=0):
    """light: leave out where people look and whether they sit (the dose run needs neither); min_present: drop people in the room fewer seconds than this."""
    rng = np.random.default_rng(seed); T = int(round(scn['day_h'] * 3600))
    tracks, labels = KINDS[scn['kind']](scn, rng, T)
    if min_present:
        keep = [i for i, k in enumerate(tracks) if int(k.present.sum()) >= min_present]; tracks = [tracks[i] for i in keep]; labels = [labels[i] for i in keep]
    for k in tracks:
        k.xy[:, 0] = np.clip(k.xy[:, 0], 0.15, scn['LX'] - 0.15); k.xy[:, 1] = np.clip(k.xy[:, 1], 0.15, scn['LY'] - 0.15)
        if not light:
            nrm = np.hypot(k.gaze[:, 0], k.gaze[:, 1]); k.gaze /= np.maximum(nrm, 1e-6)[:, None]
    st = lambda a: np.stack([getattr(k, a) for k in tracks], 1) if tracks else np.zeros((T, 0) + ((2,) if a in ('xy', 'gaze') else ()), np.float32 if a in ('xy', 'z', 'gaze') else bool)
    d = dict(xy=st('xy'), z=st('z'), present=st('present'), infector=np.zeros(len(tracks), bool), label=np.array(labels, dtype=str))
    if not light: d.update(seated=st('seated'), gaze=st('gaze'))
    return d


if __name__ == '__main__':
    import time
    from rooms2 import plans
    for b in plans():
        if not b['plan'].endswith('00'): continue
        from rooms2 import wall_lamps
        b = dict(b); b['lamps'] = wall_lamps(b['wall_spots'], b['n_fix'], 2.55, b['wall_tilt'])
        for seed in (2000, 2001):
            t0 = time.time(); d = make_day2(b, seed); pr = d['present']; hrs = pr.sum(0) / 3600; lab = d['label']
            by = {l: f"{(lab == l).sum()} x median {np.median(hrs[lab == l]):.1f} h max {hrs[lab == l].max():.1f} h" for l in sorted(set(lab.tolist()))}
            print(f"{b['plan']} {b['kind']:10s} seed {seed}: people {pr.shape[1]:3d}, in room mean {pr.sum(1).mean():5.1f} max {pr.sum(1).max():3d}, {time.time() - t0:.1f} s | {by}")
