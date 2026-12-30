"""People as agents: one 8 h day at 1 s resolution.

make_day(scn, seed) -> dict of arrays, T = 28800:
  xy [T,J,2] float32, z [T,J] head point (1.8 standing / 1.3 seated), present [T,J] bool,
  seated [T,J] bool, gaze [T,J,2] unit vector (horizontal), infector [J] bool, label [J]
Movement is straight-line at walking pace; furniture is ignored.
"""
import numpy as np
from scenarios import DAY_S, STAND_Z, SEAT_Z

WALK = 1.2  # m/s


class Track:
    """Builds one person's day as a sequence of segments."""

    def __init__(self, T):
        self.xy = np.zeros((T, 2), np.float32); self.z = np.full(T, STAND_Z, np.float32)
        self.present = np.zeros(T, bool); self.seated = np.zeros(T, bool)
        self.gaze = np.zeros((T, 2), np.float32); self.gaze[:, 0] = 1
        self.T = T; self.t = 0; self.p = None

    def away(self, dur):
        self.t = min(self.T, self.t + int(round(dur)))

    def walk(self, to):
        to = np.asarray(to, np.float32)
        if self.p is None:
            self.p = to.copy(); return
        d = float(np.hypot(*(to - self.p)))
        n = max(1, int(np.ceil(d / WALK)))
        a, b = self.t, min(self.T, self.t + n)
        if b > a:
            f = (np.arange(1, b - a + 1) / n)[:, None]
            self.xy[a:b] = self.p + f * (to - self.p)
            self.z[a:b] = STAND_Z; self.present[a:b] = True; self.seated[a:b] = False
            g = (to - self.p) / max(d, 1e-6)
            self.gaze[a:b] = g
        self.t = b; self.p = to.copy()

    def stay(self, dur, seated, gaze=None, jitter=0.0, rng=None):
        a, b = self.t, min(self.T, self.t + int(round(dur)))
        if b > a:
            self.xy[a:b] = self.p
            if jitter and rng is not None:      # slow wander around the spot (teacher at the board)
                n = b - a
                steps = rng.normal(0, jitter, (n, 2)).astype(np.float32)
                w = np.cumsum(steps, 0); w -= np.linspace(0, 1, n)[:, None] * w[-1]
                self.xy[a:b] += np.clip(w, -1.5, 1.5)
            self.z[a:b] = SEAT_Z if seated else STAND_Z
            self.present[a:b] = True; self.seated[a:b] = seated
            if gaze is not None:
                self.gaze[a:b] = np.asarray(gaze, np.float32) / np.hypot(*gaze)
        self.t = b

    def leave(self, door, dur):
        self.walk(door); self.p = np.asarray(door, np.float32); self.away(dur)

    def enter(self, door):
        self.p = np.asarray(door, np.float32)


def _office_person(scn, i, rng, T):
    k = Track(T); seat = scn['seats'][i]; sp = (seat['x'], seat['y']); door = scn['door']
    k.away(rng.uniform(0, 600)); k.enter(door); k.walk(sp)
    lunch_at = rng.uniform(3.4, 4.6) * 3600; lunched = False
    leave_at = T - rng.uniform(0, 600)
    while k.t < T:
        bout = rng.exponential(30 * 60) + 120
        if not lunched and k.t + bout > lunch_at:
            k.stay(max(0, lunch_at - k.t), True, seat['gaze'])
            k.leave(door, rng.uniform(30, 60) * 60); k.enter(door); k.walk(sp); lunched = True; continue
        if k.t + bout > leave_at:
            k.stay(max(0, leave_at - k.t), True, seat['gaze']); k.leave(door, T); break
        k.stay(bout, True, seat['gaze'])
        u = rng.random()
        if u < 0.45:                                   # out of the room
            k.leave(door, rng.uniform(4, 12) * 60); k.enter(door)
        elif u < 0.75:                                 # stand at a colleague's desk and talk
            o = scn['seats'][rng.choice([j for j in range(len(scn['seats'])) if j != i])]
            tgt = (o['x'] + 0.8 * o['gaze'][0] * -1 + rng.uniform(-0.3, 0.3), o['y'] + rng.uniform(-0.5, 0.5))
            k.walk(tgt); k.stay(rng.uniform(2, 8) * 60, False, (o['x'] - tgt[0], o['y'] - tgt[1] + 1e-3))
        else:                                          # printer / coffee / aisle
            s = scn['spots'][rng.integers(len(scn['spots']))]
            k.walk((s['x'] + rng.uniform(-0.3, 0.3), s['y'] + rng.uniform(-0.3, 0.3)))
            k.stay(rng.uniform(1, 4) * 60, False, rng.normal(size=2))
        k.walk(sp)
    return k


def _class_day(scn, rng, T):
    """Six 50 min lessons, 10 min breaks, 45 min lunch after the third lesson."""
    seats = scn['seats']; door = scn['door']; tracks = []
    lessons = []; t = 300
    for n in range(6):
        lessons.append((t, t + 50 * 60)); t += 50 * 60 + (45 * 60 if n == 2 else 10 * 60)
    for i, seat in enumerate(seats):
        k = Track(T); sp = (seat['x'], seat['y'])
        k.away(rng.uniform(0, 240)); k.enter(door); k.walk(sp)
        for n, (a, b) in enumerate(lessons):
            k.stay(max(0, b - k.t), True, seat['gaze'])
            if n == len(lessons) - 1:
                k.leave(door, T); break
            gap = lessons[n + 1][0] - b
            if n == 2 or rng.random() < 0.5:           # lunch: everybody out; other breaks: half go out
                k.leave(door, gap - rng.uniform(30, 90)); k.enter(door); k.walk(sp)
            else:                                      # mill about inside
                o = seats[rng.integers(len(seats))]
                k.walk((o['x'] + 0.5, o['y'] + rng.uniform(-0.4, 0.4))); k.stay(gap * rng.uniform(0.4, 0.8), False, rng.normal(size=2)); k.walk(sp)
        tracks.append(k)
    k = Track(T); x0, x1, y0, y1 = scn['teacher_zone']; k.enter(door)
    for n, (a, b) in enumerate(lessons):
        k.away(max(0, a - 120 - k.t)); k.enter(door)
        while k.t < b:
            k.walk((rng.uniform(x0, x1), rng.uniform(y0, y1)))
            k.stay(min(rng.uniform(60, 420), max(1, b - k.t)), False, (1, rng.normal(0, 0.3)), jitter=0.02, rng=rng)
        k.leave(door, 0)
    tracks.append(k)
    return tracks


def _waiting_day(scn, rng, T):
    door = scn['door']; d = scn['desk']; tracks = []; labels = []
    k = Track(T); k.away(0); k.enter(door); k.walk((d['x'], d['y'])); nxt = rng.uniform(70, 110) * 60; lunched = False
    while k.t < T:
        k.stay(max(1, min(nxt, T) - k.t), True, d['gaze'])
        if k.t >= T: break
        out = rng.uniform(30, 40) * 60 if (not lunched and k.t > 3.5 * 3600) else rng.uniform(5, 10) * 60
        lunched = lunched or k.t > 3.5 * 3600
        k.leave(door, out); k.enter(door); k.walk((d['x'], d['y'])); nxt = k.t + rng.uniform(70, 110) * 60
    tracks.append(k); labels.append('receptionist')
    free_at = np.zeros(len(scn['seats'])); t = 0.0
    while True:
        t += rng.exponential(3600 / scn['arrivals_per_h'])
        if t > T - 300: break
        free = np.flatnonzero(free_at <= t)
        if len(free) == 0: continue
        si = rng.choice(free); seat = scn['seats'][si]
        dwell = 180 + rng.exponential(scn['visit_mean_s'] - 180)
        v = Track(T); v.away(t); v.enter(door); v.walk((seat['x'], seat['y'])); v.stay(dwell, True, seat['gaze']); v.leave(door, T)
        free_at[si] = v.t if v.t < T else T
        free_at[si] = t + dwell + 30
        tracks.append(v); labels.append('visitor')
    return tracks, labels


def make_day(scn, seed=0):
    rng = np.random.default_rng(seed); T = DAY_S
    if scn['kind'] == 'office':
        tracks = [_office_person(scn, i, rng, T) for i in range(len(scn['seats']))]
        labels = ['worker'] * len(tracks); inf = np.zeros(len(tracks), bool); inf[rng.integers(len(tracks))] = True
    elif scn['kind'] == 'classroom':
        tracks = _class_day(scn, rng, T); labels = ['student'] * (len(tracks) - 1) + ['teacher']
        inf = np.zeros(len(tracks), bool); inf[rng.integers(len(tracks) - 1)] = True
    else:
        tracks, labels = _waiting_day(scn, rng, T)
        inf = np.zeros(len(tracks), bool); inf[1::6] = True            # every sixth visitor is infectious
    for k in tracks:                                                    # keep everybody inside the walls
        k.xy[:, 0] = np.clip(k.xy[:, 0], 0.15, scn['LX'] - 0.15); k.xy[:, 1] = np.clip(k.xy[:, 1], 0.15, scn['LY'] - 0.15)
        n = np.hypot(k.gaze[:, 0], k.gaze[:, 1]); k.gaze /= np.maximum(n, 1e-6)[:, None]
    st = lambda a: np.stack([getattr(k, a) for k in tracks], 1)
    return dict(xy=st('xy'), z=st('z'), present=st('present'), seated=st('seated'), gaze=st('gaze'),
                infector=inf, label=np.array(labels))


if __name__ == '__main__':
    from scenarios import SCENARIOS
    for key in ('office_4L_T60', 'classroom_4L_T60', 'waiting_2L_T60'):
        d = make_day(SCENARIOS[key], 1)
        pr = d['present']
        print(key, 'people', pr.shape[1], 'mean present', pr.sum(1).mean().round(2), 'max', pr.sum(1).max(),
              'hours in room per person: min %.2f median %.2f max %.2f' % tuple(np.percentile(pr.sum(0) / 3600, [0, 50, 100])),
              'seated share %.2f' % (d['seated'][pr].mean()), 'infectors', int(d['infector'].sum()),
              'empty-room share %.2f' % (pr.sum(1) == 0).mean())
