"""Infection odds for other events, whole-room (well-mixed) Wells-Riley, same inputs as the classroom ABM.

Per lamp: the cached guv-calcs fields give mean fluence x room volume of 49 to 55 uW/cm2 m3 per clear Aerolamp
(full output, TILT 60, 2.7 m rooms). Lamp removal rate = 3.6 x k x mean fluence per hour (k in cm2/mJ, fluence
uW/cm2). Base removal = ventilation + 0.87/h deposition and decay (run.py). Breathing 0.5 m3/h at rest (transport.py),
more for activity. One infectious person present the whole event. Lamps: same density as the classroom
(4 lamps in 63 m2), at least one.

Risk per healthy person = 1 - exp(-dose), dose = integral of concentration x breathing rate, with the start-up
transient (room starts clean).

py events_wellmixed.py
"""
import math, sys

FV = 53.0               # uW/cm2 m3 per lamp (mean of the classroom / office fields)
DEP = 0.87              # /h
KS = [2.62, 8.4, 12.4]
M2_PER_LAMP = 63.0 / 4


def dose(Q, V, lam, t_h, B):
    # concentration from clean start: C(t) = Q/(V lam) (1 - e^{-lam t}); integral over 0..T
    ss = Q / (V * lam)
    return B * ss * (t_h - (1 - math.exp(-lam * t_h)) / lam)


def odds(p):
    return f"1 in {1 / p:,.0f}" if p > 0 else '-'


# name, floor m2, height m, ventilation ACH, hours, sick person's quanta/h, healthy person's breathing m3/h, note
EVENTS = [l for l in []]


def run(events, k=8.4, lamps_override=None):
    rows = []
    for e in events:
        name, A, H, ach, t, Q, B = e[:7]
        V = A * H
        n = lamps_override if lamps_override is not None else max(1, round(A / M2_PER_LAMP))
        lam0 = ach + DEP
        lam_uv = n * 3.6 * k * FV / V
        p0 = 1 - math.exp(-dose(Q, V, lam0, t, B))
        p1 = 1 - math.exp(-dose(Q, V, lam0 + lam_uv, t, B))
        rows.append((name, V, n, lam0, lam_uv, p0, p1))
    return rows


if __name__ == '__main__':
    from events_table import EVENTS as EV
    for k in ([8.4] if 'all' not in sys.argv else KS):
        print(f"\nk = {k} cm2/mJ")
        for name, V, n, lam0, lam_uv, p0, p1 in run(EV, k):
            print(f"{name:42s} V {V:6.0f} m3  lamps {n:3d}  base {lam0:4.1f}/h  +UV {lam_uv:5.1f}/h  "
                  f"no lamp {100 * p0:6.2f}% ({odds(p0):>10s})  lamps {100 * p1:6.3f}% ({odds(p1):>10s})  cut x{p0 / p1:4.1f}")
