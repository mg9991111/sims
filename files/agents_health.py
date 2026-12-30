"""Days in clinic and hospital rooms: consulting room, ward bay, treatment bays (rooms in scenarios_health.py).
Same output format as agents_var.make_day_var. Every range below is ASSUMED, not measured behaviour.

Head point: 1.8 m standing, 1.3 m seated (also sitting up in bed), 1.0 m lying on a bed, couch or reclined chair.
A person lying down faces the ceiling; the head-plane dose (horizontal, facing up) is then the dose to the face.

Consulting room: two clinic sessions with a 40 to 70 min lunch between; appointments of 10 to 30 min, one to five
  minutes apart; half include 3 to 10 min on the couch (lying 70%, sitting 30%) with the clinician standing beside it;
  a quarter of patients bring someone who sits on the second chair. The clinician is at the desk the rest of the time.
Ward bay: 70 to 100% of beds occupied; 8% of patients arrive during the day and 8% leave; each spends the day in bouts
  of 20 to 120 min lying (the rest), sitting up in bed (30%) or, if able to walk (70% of patients), in the chair
  (0 to 40%); walks out to the toilet; 5% chance per bout of 30 to 120 min away for a test. One or two nurses on their
  feet all day: bedside 1 to 8 min at a time (55%), at the staff desk if the bay has one, out of the bay 3 to 20 min.
  A ward round of two to four doctors, 3 to 8 min per bed. Visitors in the second half of the day, 30 to 120 min,
  seated by the bed (70%) or standing. A cleaner for 10 to 20 min on 60% of days.
Treatment bays, dental: half to all of the chairs in use, appointments of 20 to 60 min, two to ten minutes apart, in
  two sessions; the patient lies in the chair; a clinician stays beside it all day, on a stool 70% of the time and
  standing 30%, and 80% of clinicians have an assistant on the other side.
Treatment bays, infusion: sessions of 2.5 to 4.5 h, 80% of slots taken, the patient reclined (70% of bouts) or upright;
  one to three nurses walking between the chairs and the desk all day.
As in agents_var, up to 30% of the other places where people stand are within 0.6 to 2.2 m of a fixture.
"""
import numpy as np
from scenarios import DAY_S
from agents import Track
from agents_var import _clip, stand_dest, _g
from scenarios_health import BED_Z


def lie(k, dur, gaze):
    a = k.t; k.stay(dur, True, gaze); k.z[a:k.t] = BED_Z


def _sessions(rng, T):
    a0 = rng.uniform(0, 900); b0 = rng.uniform(3.3, 3.9) * 3600; a1 = b0 + rng.uniform(40, 70) * 60
    return (a0, b0), (a1, T - rng.uniform(0, 1200))


def _appointments(rng, blocks, dur_min, gap_s):
    out = []
    for a, b in blocks:
        t = a + rng.uniform(60, 300)
        for _ in range(200):
            dur = rng.uniform(*dur_min) * 60
            if t + dur > b: break
            out.append((t, dur)); t += dur + rng.uniform(*gap_s)
    return out


# ------------------------------------------------------------------ consulting room
def _exam_day(scn, rng, T):
    door = scn['door']; desk = scn['posts'][0]; dp = (desk['x'], desk['y']); ch, ch2, couch = scn['chair'], scn['chair2'], scn['couch']; tracks = []; labels = []
    appts = _appointments(rng, _sessions(rng, T), (10, 30), (60, 300))
    c = Track(T); c.away(max(0, (appts[0][0] if appts else 600) - rng.uniform(300, 900))); c.enter(door); c.walk(dp)
    for t0, dur in appts:
        if t0 - c.t > 1500:                                              # lunch, or a long gap
            c.leave(door, max(0, t0 - c.t - 240)); c.enter(door); c.walk(dp)
        exam = rng.random() < 0.5; t_end = t0 + dur; t_ex0 = t0 + 10 + dur * rng.uniform(0.3, 0.6); t_ex1 = min(t_ex0 + rng.uniform(3, 10) * 60, t_end - 60)
        p = Track(T); p.away(t0); p.enter(door); p.walk((ch['x'], ch['y']))
        if exam and t_ex1 > t_ex0 + 60:
            p.stay(max(1, t_ex0 - p.t), True, ch['gaze']); p.walk((couch['x'], couch['y']))
            if rng.random() < 0.7: lie(p, max(1, t_ex1 - p.t), (0, -1))
            else: p.stay(max(1, t_ex1 - p.t), True, (1, 0))
            p.walk((ch['x'], ch['y']))
            c.stay(max(0, t_ex0 - c.t), True, desk['gaze']); c.walk(couch['stand']); c.stay(max(1, t_ex1 - c.t), False, (-1, 0.3)); c.walk(dp)
        p.stay(max(1, t_end - p.t), True, ch['gaze']); p.leave(door, T); tracks.append(p); labels.append('patient')
        c.stay(max(0, t_end - c.t), True, desk['gaze'])
        if rng.random() < 0.25:
            q = Track(T); q.away(t0 + 3); q.enter(door); q.walk((ch2['x'], ch2['y'])); q.stay(max(1, t_end - q.t), True, ch2['gaze']); q.leave(door, T)
            tracks.append(q); labels.append('companion')
    c.stay(min(rng.uniform(5, 20) * 60, max(0, T - c.t)), True, desk['gaze']); c.leave(door, T)
    tracks.insert(0, c); labels.insert(0, 'staff: clinician')
    return tracks, labels


# ------------------------------------------------------------------ ward bay
def _ward_day(scn, rng, T):
    door = scn['door']; beds = scn['beds']; posts = scn['posts']; tracks = []; labels = []; p_corner = rng.uniform(0, 0.3)
    occ_rate = rng.uniform(0.7, 1.0); occ = [b for b in beds if rng.random() < occ_rate] or [beds[int(rng.integers(len(beds)))]]
    for b in occ:
        k = Track(T); hp = (b['x'], b['y']); cp = (b['chair']['x'], b['chair']['y']); start, end = 0.0, float(T); u = rng.random()
        if u < 0.08: start = rng.uniform(1, 6) * 3600
        elif u < 0.16: end = rng.uniform(2, 7) * 3600
        mobile = rng.random() < 0.7; chair_share = rng.uniform(0, 0.4) if mobile else 0.0
        if start > 0:
            k.away(start); k.enter(door)
        k.walk(hp)
        for _ in range(600):
            if k.t >= end: break
            bout = min(rng.uniform(20, 120) * 60, max(1, end - k.t)); u = rng.random()
            if u < chair_share:
                k.walk(cp); k.stay(bout, True, b['chair']['gaze']); k.walk(hp)
            elif u < chair_share + 0.3: k.stay(bout, True, b['gaze'])
            else: lie(k, bout, b['gaze'])
            if k.t >= end: break
            v = rng.random()
            if mobile and v < 0.35:
                k.leave(door, rng.uniform(4, 12) * 60); k.enter(door); k.walk(hp)
            elif v < 0.40:
                k.leave(door, rng.uniform(30, 120) * 60); k.enter(door); k.walk(hp)
        if end < T: k.leave(door, T)
        tracks.append(k); labels.append('in-patient')
    base = posts[0] if posts else None
    for _ in range(int(rng.integers(1, 3))):
        k = Track(T); k.away(rng.uniform(0, 300)); k.enter(door); lunch_at = rng.uniform(3.4, 4.6) * 3600; lunched = False
        for _ in range(6000):
            if k.t >= T: break
            if not lunched and k.t > lunch_at:
                k.leave(door, rng.uniform(30, 40) * 60); k.enter(door); lunched = True; continue
            u = rng.random()
            if u < 0.55:
                b = occ[int(rng.integers(len(occ)))]; k.walk(_clip(scn, (b['side'][0] + rng.uniform(-0.2, 0.2), b['side'][1] + rng.uniform(-0.2, 0.2))))
                k.stay(min(rng.uniform(60, 480), max(1, T - k.t)), False, (-b['gaze'][0], 0.3))
            elif u < 0.75 and base is not None:
                k.walk(_clip(scn, (base['x'] + rng.uniform(-0.5, 0.5), base['y']))); k.stay(min(rng.uniform(120, 900), max(1, T - k.t)), rng.random() < 0.6, base['gaze'])
            elif u < 0.85:
                k.walk(stand_dest(scn, rng, p_corner)); k.stay(min(rng.uniform(30, 180), max(1, T - k.t)), False, _g(rng))
            else:
                k.leave(door, rng.uniform(3, 20) * 60); k.enter(door)
        tracks.append(k); labels.append('staff: nurse')
    t_round = rng.uniform(0.5, 2.5) * 3600; order = rng.permutation(len(occ)); stops = [rng.uniform(3, 8) * 60 for _ in order]
    for di in range(int(rng.integers(2, 5))):
        k = Track(T); k.away(t_round + 2 * di); k.enter(door)
        for j, bi in enumerate(order):
            b = occ[int(bi)]; k.walk(_clip(scn, (b['side'][0] + rng.uniform(-0.5, 0.5), b['side'][1] + rng.uniform(-0.6, 0.2)))); k.stay(stops[j], False, (-b['gaze'][0], 0.3))
        k.leave(door, T); tracks.append(k); labels.append('staff: doctor')
    for b in occ:
        for _ in range(int(rng.choice([0, 0, 1, 1, 2]))):
            k = Track(T); k.away(rng.uniform(3.5, 7.2) * 3600); k.enter(door); dur = rng.uniform(30, 120) * 60
            if rng.random() < 0.7:
                k.walk((b['chair']['x'], b['chair']['y'])); k.stay(dur, True, b['chair']['gaze'])
            else:
                k.walk(_clip(scn, (b['side'][0] + rng.uniform(-0.3, 0.3), b['side'][1] + rng.uniform(-0.3, 0.3)))); k.stay(dur, False, (-b['gaze'][0], 0.3))
            k.leave(door, T); tracks.append(k); labels.append('visitor')
    if rng.random() < 0.6:
        k = Track(T); k.away(rng.uniform(0.5, 7) * 3600); k.enter(door); stop = k.t + rng.uniform(10, 20) * 60
        for _ in range(60):
            if k.t >= min(stop, T): break
            k.walk(stand_dest(scn, rng, p_corner)); k.stay(rng.uniform(40, 120), False, _g(rng))
        k.leave(door, T); tracks.append(k); labels.append('staff: cleaner')
    return tracks, labels


# ------------------------------------------------------------------ treatment bays
def _beside(k, rng, T, scn, pos, t_end, gaze, p_corner):
    """A clinician or assistant beside a chair until t_end: on a stool 70% of the bouts, standing 30%, now and then fetching something."""
    for _ in range(400):
        if k.t >= min(t_end, T): break
        k.stay(min(rng.uniform(120, 600), max(1, t_end - k.t)), rng.random() < 0.7, gaze)
        if k.t < t_end - 120 and rng.random() < 0.15:
            k.walk(stand_dest(scn, rng, p_corner)); k.stay(rng.uniform(30, 120), False, _g(rng)); k.walk(pos)


def _treatment_day(scn, rng, T):
    door = scn['door']; chairs = scn['chairs']; tracks = []; labels = []; p_corner = rng.uniform(0, 0.3)
    if scn['mode'] == 'dental':
        blocks = _sessions(rng, T); used = rng.permutation(len(chairs))[:int(rng.integers(max(2, len(chairs) // 2), len(chairs) + 1))]
        for ci in used:
            ch = chairs[int(ci)]; hp = (ch['x'], ch['y']); appts = _appointments(rng, blocks, (20, 60), (120, 600)); gz = (ch['x'] - ch['clinician'][0] + 1e-3, ch['y'] - ch['clinician'][1])
            staff = [('staff: clinician', ch['clinician'])] + ([('staff: assistant', ch['assistant'])] if rng.random() < 0.8 else [])
            for lab, pos in staff:
                k = Track(T); k.away(max(0, (appts[0][0] if appts else 600) - rng.uniform(300, 900))); k.enter(door); k.walk(pos)
                g = (ch['x'] - pos[0] + 1e-3, ch['y'] - pos[1])
                for t0, dur in appts:
                    if t0 - k.t > 1500:
                        k.leave(door, max(0, t0 - k.t - 240)); k.enter(door); k.walk(pos)
                    k.stay(max(0, t0 + 60 - k.t), True, g); _beside(k, rng, T, scn, pos, t0 + dur, g, p_corner)
                k.stay(min(rng.uniform(5, 20) * 60, max(0, T - k.t)), True, g); k.leave(door, T); tracks.append(k); labels.append(lab)
            for t0, dur in appts:
                p = Track(T); p.away(t0); p.enter(door); p.walk(hp); lie(p, max(1, dur - 120), ch['gaze']); p.stay(60, True, ch['gaze']); p.leave(door, T)
                tracks.append(p); labels.append('patient')
    else:
        desk = scn['posts'][0]; taken = []
        for ch in chairs:
            hp = (ch['x'], ch['y']); t = rng.uniform(0, 1800)
            for _ in range(6):
                dur = rng.uniform(2.5, 4.5) * 3600
                if t + dur > T: break
                if rng.random() < 0.8:
                    taken.append(ch); p = Track(T); p.away(t); p.enter(door); p.walk(hp); end = t + dur
                    for _ in range(200):
                        if p.t >= end: break
                        bout = min(rng.uniform(15, 60) * 60, max(1, end - p.t))
                        if rng.random() < 0.7: lie(p, bout, ch['gaze'])
                        else: p.stay(bout, True, ch['gaze'])
                        if p.t < end - 900 and rng.random() < 0.15:
                            p.leave(door, rng.uniform(4, 10) * 60); p.enter(door); p.walk(hp)
                    p.leave(door, T); tracks.append(p); labels.append('day patient')
                t += dur + rng.uniform(10, 30) * 60
        targets = taken or chairs
        for _ in range(int(rng.integers(1, 4))):
            k = Track(T); k.away(rng.uniform(0, 300)); k.enter(door); lunch_at = rng.uniform(3.4, 4.6) * 3600; lunched = False
            for _ in range(6000):
                if k.t >= T: break
                if not lunched and k.t > lunch_at:
                    k.leave(door, rng.uniform(30, 40) * 60); k.enter(door); lunched = True; continue
                u = rng.random()
                if u < 0.55:
                    ch = targets[int(rng.integers(len(targets)))]; pos = ch['clinician'] if rng.random() < 0.5 else ch['assistant']
                    k.walk(_clip(scn, (pos[0] + rng.uniform(-0.2, 0.2), pos[1] + rng.uniform(-0.2, 0.2)))); k.stay(min(rng.uniform(60, 480), max(1, T - k.t)), False, (ch['x'] - pos[0] + 1e-3, ch['y'] - pos[1]))
                elif u < 0.80:
                    k.walk(_clip(scn, (desk['x'] + rng.uniform(-0.6, 0.6), desk['y']))); k.stay(min(rng.uniform(120, 900), max(1, T - k.t)), rng.random() < 0.6, desk['gaze'])
                elif u < 0.90:
                    k.walk(stand_dest(scn, rng, p_corner)); k.stay(min(rng.uniform(30, 180), max(1, T - k.t)), False, _g(rng))
                else:
                    k.leave(door, rng.uniform(3, 15) * 60); k.enter(door)
            tracks.append(k); labels.append('staff: nurse')
    return tracks, labels


KINDS = {'exam': _exam_day, 'ward': _ward_day, 'treatment': _treatment_day}


def make_day_health(scn, seed):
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
    from scenarios_health import health_rooms
    rooms = {s['key']: s for s in health_rooms(['aerolamp'])}
    for key in [k for k in rooms if '_H27__T60__' in k]:
        scn = rooms[key]
        for seed in (2000, 2001):
            t0 = time.time(); d = make_day_health(scn, seed); pr = d['present']; hrs = pr.sum(0) / 3600; lab = d['label']; z = d['z']
            by = {l: f"{(lab == l).sum()} x median {np.median(hrs[lab == l]):.1f} h max {hrs[lab == l].max():.1f} h, lying {100 * (z[:, lab == l][pr[:, lab == l]] < 1.1).mean():.0f}% standing {100 * (z[:, lab == l][pr[:, lab == l]] > 1.7).mean():.0f}%" for l in sorted(set(lab.tolist()))}
            print(f"{key[:7]} {scn['kind']:9s} {scn.get('mode', ''):8s} seed {seed}: people {pr.shape[1]:3d}, in room mean {pr.sum(1).mean():5.1f} max {pr.sum(1).max():3d}, {time.time() - t0:.1f} s | {by}")
