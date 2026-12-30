# Supplement to draft r12

*20 December 2026. Tables are written by `paper/r12_tables.py` from `results/r12_numbers.json`; this file is built
from `r12_supplement_src.md`. Aim is the tilt of the beam axis from straight down; 60° is the fixture's default and
90° is level. No wall reflection unless stated.*

## S1. Rooms and occupants (all assumed)

| Kind of room | Floor plans | Floor, m² | Fixtures | Ceilings simulated, m | Hours open |
|---|---|---|---|---|---|
| Classroom | 12 | 48 to 89 | 2 to 4 | 2.4, 2.7, 3.0, 3.3, 3.6 | 9 |
| Consulting room | 6 | 15 to 19 | 1 | 2.4, 2.7, 3.0, 3.3 | 9 |
| Dental surgery | 6 | 55 to 83 | 2 to 3 | 2.4, 2.7, 3.0, 3.3 | 9 |
| Hall | 6 | 80 to 148 | 3 to 8 | 3.3, 3.6 | 9 |
| Hospital ward | 6 | 51 to 77 | 2 to 3 | 2.4, 2.7, 3.0, 3.3 | 12 |
| Infusion room | 6 | 52 to 76 | 2 to 4 | 2.4, 2.7, 3.0, 3.3 | 10 |
| Lobby | 6 | 92 to 172 | 3 to 10 | 3.3, 3.6 | 12 |
| Office | 12 | 46 to 153 | 1 to 8 | 2.4, 2.7, 3.0, 3.3, 3.6 | 10 |
| Restaurant | 6 | 49 to 77 | 2 to 4 | 3.3, 3.6 | 10 |
| Shop | 6 | 96 to 144 | 3 to 8 | 3.3, 3.6 | 10 |
| Waiting room | 12 | 21 to 40 | 1 to 2 | 2.4, 2.7, 3.0, 3.3, 3.6 | 9 |

- **Floor plans** (`rooms2.py`, fixed seeds, the same 84 every time). Offices have desks in face-to-face rows, one
  per 7 to 12 m² of floor, with a printer, coffee point and the like at fixed spots. Classrooms have 20 to 32 desks in
  rows and a teacher's desk. Waiting rooms have a chair per 1.6 to 2.6 m² in unbroken rows along the walls and a
  reception desk with one or two seats. Lobbies have a reception desk and a guard. Shops have a till, restaurants a
  counter 2 to 4 m long, a host stand and one waiter per 20 seats, halls chairs in rows at 1.3 to 1.8 m² a seat.
  Consulting rooms have three desk arrangements; in half of them the clinician comes in for each appointment and
  leaves, in half the clinician sits there all day. Wards, dental surgeries and infusion rooms have beds or chairs
  with the staff who attend them.
- **Fixtures.** One per 15 to 46 m² of floor (median 21 m²), drawn per floor plan. Corners are filled first in two
  floor plans of three and the middle of walls first in the others, then the remaining wall positions as the number
  grows. Positions were chosen without regard to where people are. Height: 0.15 m below the ceiling and never above
  3.2 m, so 2.25, 2.55, 2.85, 3.15 and 3.2 m under the five ceiling heights.
- **Days.** Each kind of room is open 9 to 12 hours and people keep their own hours within that: full-time staff 8
  to 9.5 hours on site, part-timers 4 to 6, nurses 12-hour shifts in two cases of three, guards 8 or 12, shop and
  restaurant staff 4 to 9 with the next person taking over. Office workers spend 15% to 65% of the day away from the
  desk. A school day is 6.3 to 7 hours with lunch and two recesses mostly outside. Seated staff sit 8 to 50 minutes
  at a time; standing staff move within an area (a cashier within 0.4 m of the till, counter staff along the counter,
  a guard within 2 m of the post). Nobody is sent to stand near a fixture on purpose. Seats, headcount, timetable and
  behaviour are redrawn each day (`people2.py`; its header lists the surveys each range was set against, which were
  not re-checked for this draft).
- **Movement as simulated:** an office worker spends a median of 4.2 hours at the own desk and at most 7.6; a pupil
  5.2 hours in the room; a receptionist 7.3 hours in the room, leaving the desk 2.2 times an hour; a cashier 4.7
  hours, 87% of it within 0.5 m of the till; an in-patient 9.8 of 12 hours; a ward nurse 7.5 hours in the bay.
- **Common:** one position per second; walking at 1.2 m/s in straight lines; furniture ignored; heads at 1.8 m
  standing, 1.3 m seated and 1.0 m lying.
- **Dose.** For each person and second: irradiance on a horizontal surface at the head (the standards' skin plane)
  and on a vertical surface at the head, counting the worst group of fixtures within a 120° field of view (the eye
  plane). A person's share is the larger of the two daily doses, each over its ICNIRP limit, over the whole day.
  The same people and days were scored under every aim.

## S2. Every ceiling height and aim

| Ceiling | Aim | Dose at the brightest point at rated output, multiple of the limit: median (lowest to highest room) | Rooms that conform at rated output | Output that conforms, mW per fixture (median) | Whole-room fluence rate at that output, µW/cm² | Breathing-zone fluence rate at that output, µW/cm² | Fluence rate above 1.8 m over the breathing zone’s | Rooms where the eye plane sets the dose |
|---|---|---|---|---|---|---|---|---|
| 2.4 m | 60° (default) | 22.95 (19.75 to 24.30) | 0 of 60 | 4 | 0.04 | 0.04 | 1.2 | 0 of 60 |
| 2.4 m | 75° | 13.93 (12.74 to 14.24) | 0 of 60 | 7 | 0.07 | 0.06 | 1.7 | 60 of 60 |
| 2.4 m | level | 7.22 (6.85 to 7.33) | 0 of 60 | 14 | 0.11 | 0.09 | 2.4 | 60 of 60 |
| 2.4 m | 5° above level | 5.23 (5.07 to 5.27) | 0 of 60 | 19 | 0.13 | 0.10 | 2.7 | 60 of 60 |
| 2.4 m | 10° above level | 3.51 (3.34 to 3.53) | 0 of 60 | 28 | 0.17 | 0.12 | 3.3 | 60 of 60 |
| 2.4 m | 15° above level | 2.11 (2.07 to 2.12) | 0 of 60 | 46 | 0.23 | 0.14 | 4.3 | 60 of 60 |
| 2.4 m | 20° above level | 1.12 (1.11 to 1.26) | 0 of 60 | 87 | 0.32 | 0.16 | 6.0 | 60 of 60 |
| 2.7 m | 60° (default) | 8.61 (8.17 to 8.75) | 0 of 60 | 11 | 0.10 | 0.10 | 1.3 | 0 of 60 |
| 2.7 m | 75° | 5.10 (4.95 to 5.13) | 0 of 60 | 19 | 0.17 | 0.15 | 1.8 | 60 of 60 |
| 2.7 m | level | 2.63 (2.59 to 2.64) | 0 of 60 | 37 | 0.27 | 0.20 | 2.5 | 60 of 60 |
| 2.7 m | 5° above level | 1.89 (1.87 to 2.03) | 0 of 60 | 52 | 0.33 | 0.22 | 2.9 | 60 of 60 |
| 2.7 m | 10° above level | 1.27 (1.26 to 1.61) | 0 of 60 | 77 | 0.42 | 0.24 | 3.7 | 60 of 60 |
| 2.7 m | 15° above level | 0.76 (0.76 to 1.19) | 56 of 60 | 98 | 0.43 | 0.19 | 5.0 | 60 of 60 |
| 2.7 m | 20° above level | 0.41 (0.40 to 0.81) | 60 of 60 | 98 | 0.33 | 0.11 | 7.4 | 60 of 60 |
| 3.0 m | 60° (default) | 4.45 (4.30 to 4.55) | 0 of 60 | 22 | 0.19 | 0.18 | 1.3 | 0 of 60 |
| 3.0 m | 75° | 2.61 (2.57 to 2.62) | 0 of 60 | 38 | 0.32 | 0.26 | 1.8 | 60 of 60 |
| 3.0 m | level | 1.34 (1.34 to 1.76) | 0 of 60 | 73 | 0.49 | 0.32 | 2.7 | 60 of 60 |
| 3.0 m | 5° above level | 0.97 (0.96 to 1.46) | 54 of 60 | 98 | 0.58 | 0.32 | 3.3 | 60 of 60 |
| 3.0 m | 10° above level | 0.65 (0.64 to 1.17) | 56 of 60 | 98 | 0.49 | 0.21 | 4.3 | 60 of 60 |
| 3.0 m | 15° above level | 0.39 (0.39 to 0.87) | 60 of 60 | 98 | 0.39 | 0.13 | 6.1 | 60 of 60 |
| 3.0 m | 20° above level | 0.21 (0.21 to 0.55) | 60 of 60 | 98 | 0.30 | 0.06 | 9.4 | 60 of 60 |
| 3.3 m | 60° (default) | 2.71 (2.65 to 2.92) | 0 of 84 | 36 | 0.32 | 0.28 | 1.4 | 0 of 84 |
| 3.3 m | 75° | 1.58 (1.57 to 2.02) | 0 of 84 | 62 | 0.52 | 0.39 | 1.9 | 80 of 84 |
| 3.3 m | level | 0.81 (0.81 to 1.44) | 68 of 84 | 98 | 0.65 | 0.37 | 2.8 | 81 of 84 |
| 3.3 m | 5° above level | 0.59 (0.58 to 1.19) | 72 of 84 | 98 | 0.57 | 0.28 | 3.5 | 83 of 84 |
| 3.3 m | 10° above level | 0.39 (0.39 to 0.92) | 84 of 84 | 98 | 0.48 | 0.20 | 4.6 | 84 of 84 |
| 3.3 m | 15° above level | 0.27 (0.23 to 0.64) | 84 of 84 | 98 | 0.38 | 0.11 | 6.6 | 84 of 84 |
| 3.3 m | 20° above level | 0.17 (0.11 to 0.39) | 84 of 84 | 98 | 0.29 | 0.06 | 10.4 | 84 of 84 |
| 3.6 m | 60° (default) | 2.53 (2.48 to 2.77) | 0 of 60 | 39 | 0.34 | 0.32 | 1.2 | 0 of 60 |
| 3.6 m | 75° | 1.47 (1.46 to 1.90) | 0 of 60 | 67 | 0.60 | 0.44 | 1.8 | 57 of 60 |
| 3.6 m | level | 0.76 (0.75 to 1.38) | 44 of 60 | 98 | 0.72 | 0.39 | 2.8 | 57 of 60 |
| 3.6 m | 5° above level | 0.54 (0.54 to 1.13) | 49 of 60 | 98 | 0.67 | 0.29 | 3.6 | 59 of 60 |
| 3.6 m | 10° above level | 0.37 (0.36 to 0.88) | 60 of 60 | 98 | 0.59 | 0.19 | 4.9 | 59 of 60 |
| 3.6 m | 15° above level | 0.27 (0.22 to 0.61) | 60 of 60 | 98 | 0.49 | 0.11 | 7.3 | 60 of 60 |
| 3.6 m | 20° above level | 0.17 (0.10 to 0.37) | 60 of 60 | 98 | 0.40 | 0.06 | 12.2 | 60 of 60 |

At the default aim the horizontal (skin) plane sets the dose at the brightest point in every room; from 75° upward
the vertical (eye) plane does, in all rooms under ceilings up to 3.0 m and in nearly all under 3.3 and 3.6 m.

## S3. Every row behind Table 1

Rooms with up to four fixtures (54, 54, 54, 66 and 42 rooms at the five ceiling heights). The row in bold is the one
in Table 1: the most whole-room light at a setting that conforms in every room.

| Ceiling | Aim | Highest setting that conforms in every room | Dose at the brightest point at rated output, multiple of the limit (lowest to highest room) | Margin at that setting: rise in the dose at the brightest point that would reach the limit, least favourable room | Whole-room fluence rate, µW/cm² | Breathing-zone fluence rate, µW/cm² | Equivalent air changes per hour if well mixed | Most exposed person, share of the limit: median room, highest (who) | With 7.8% reflection: rooms over the limit at the brightest point; highest occupant |
|---|---|---|---|---|---|---|---|---|---|
| 2.4 m | 60° (default) | none conforms | 19.75 to 24.30 |  |  |  |  |  |  |
| 2.4 m | 75° | none conforms | 12.95 to 14.24 |  |  |  |  |  |  |
| 2.4 m | level | none conforms | 6.85 to 7.33 |  |  |  |  |  |  |
| 2.4 m | 5° above level | none conforms | 5.07 to 5.27 |  |  |  |  |  |  |
| 2.4 m | 10° above level | 20 mW | 3.39 to 3.53 | 42% | 0.12 | 0.08 | 1.1 | 14%, 37% (office worker at a standing desk) | 0 of 54; 37% |
| 2.4 m | 15° above level | 39 mW | 2.07 to 2.12 | 18% | 0.19 | 0.11 | 1.8 | 19%, 48% (office worker at a standing desk) | 0 of 54; 49% |
| 2.4 m | **20° above level** | 69 mW | 1.11 to 1.13 | 27% | 0.25 | 0.12 | 2.4 | 20%, 41% (office worker at a standing desk) | 0 of 54; 42% |
| 2.7 m | 60° (default) | none conforms | 8.19 to 8.75 |  |  |  |  |  |  |
| 2.7 m | 75° | none conforms | 4.95 to 5.13 |  |  |  |  |  |  |
| 2.7 m | level | 20 mW | 2.60 to 2.64 | 89% | 0.14 | 0.10 | 1.3 | 14%, 33% (office worker at a standing desk) | 0 of 54; 34% |
| 2.7 m | 5° above level | 39 mW | 1.88 to 1.90 | 32% | 0.25 | 0.16 | 2.3 | 21%, 46% (office worker at a standing desk) | 0 of 54; 48% |
| 2.7 m | 10° above level | 69 mW | 1.26 to 1.27 | 12% | 0.37 | 0.21 | 3.5 | 27%, 50% (nurse) | 0 of 54; 52% |
| 2.7 m | **15° above level** | 98 mW | 0.76 to 0.76 | 31% | 0.43 | 0.19 | 4.0 | 26%, 47% (office worker at a standing desk) | 0 of 54; 51% |
| 2.7 m | 20° above level | 98 mW | 0.40 to 0.47 | 112% | 0.32 | 0.10 | 3.0 | 15%, 30% (nurse) | 0 of 54; 33% |
| 3.0 m | 60° (default) | 20 mW | 4.35 to 4.55 | 10% | 0.16 | 0.15 | 1.5 | 26%, 47% (in-patient) | not run |
| 3.0 m | 75° | 20 mW | 2.58 to 2.62 | 91% | 0.16 | 0.13 | 1.5 | 16%, 33% (office worker at a standing desk) | not run |
| 3.0 m | level | 69 mW | 1.34 to 1.35 | 6% | 0.46 | 0.29 | 4.3 | 33%, 62% (in-patient) | 0 of 54; 67% |
| 3.0 m | **5° above level** | 98 mW | 0.96 to 0.97 | 3% | 0.58 | 0.31 | 5.4 | 35%, 73% (in-patient) | 15 of 54; 79% |
| 3.0 m | 10° above level | 98 mW | 0.64 to 0.73 | 37% | 0.49 | 0.21 | 4.6 | 25%, 53% (in-patient) | 0 of 54; 59% |
| 3.0 m | 15° above level | 98 mW | 0.39 to 0.53 | 90% | 0.39 | 0.12 | 3.7 | 17%, 34% (nurse) | 0 of 54; 38% |
| 3.0 m | 20° above level | 98 mW | 0.21 to 0.34 | 197% | 0.29 | 0.06 | 2.8 | 11%, 21% (nurse) | 0 of 54; 24% |
| 3.3 m | 60° (default) | 20 mW | 2.65 to 2.92 | 71% | 0.16 | 0.14 | 1.5 | 18%, 35% (in-patient) | not run |
| 3.3 m | 75° | 39 mW | 1.57 to 1.71 | 46% | 0.31 | 0.23 | 2.9 | 24%, 49% (office worker at a standing desk) | not run |
| 3.3 m | **level** | 98 mW | 0.81 to 0.94 | 6% | 0.61 | 0.34 | 5.8 | 34%, 76% (in-patient) | 0 of 66; 82% |
| 3.3 m | 5° above level | 98 mW | 0.58 to 0.74 | 35% | 0.54 | 0.24 | 5.1 | 25%, 59% (in-patient) | 0 of 66; 65% |
| 3.3 m | 10° above level | 98 mW | 0.39 to 0.60 | 66% | 0.45 | 0.15 | 4.3 | 19%, 38% (in-patient) | 0 of 66; 43% |
| 3.3 m | 15° above level | 98 mW | 0.23 to 0.44 | 125% | 0.36 | 0.09 | 3.4 | 14%, 25% (nurse) | 0 of 66; 29% |
| 3.3 m | 20° above level | 98 mW | 0.11 to 0.25 | 300% | 0.27 | 0.04 | 2.5 | 8%, 13% (nurse) | 0 of 66; 16% |
| 3.6 m | 60° (default) | 20 mW | 2.48 to 2.77 | 81% | 0.15 | 0.15 | 1.4 | 18%, 33% (office worker at a standing desk) | not run |
| 3.6 m | 75° | 39 mW | 1.46 to 1.65 | 52% | 0.32 | 0.24 | 3.0 | 23%, 47% (office worker at a standing desk) | not run |
| 3.6 m | **level** | 98 mW | 0.75 to 0.89 | 12% | 0.67 | 0.34 | 6.3 | 32%, 53% (office worker at a standing desk) | 0 of 42; 58% |
| 3.6 m | 5° above level | 98 mW | 0.54 to 0.72 | 39% | 0.60 | 0.26 | 5.7 | 24%, 39% (office worker at a standing desk) | 0 of 42; 43% |
| 3.6 m | 10° above level | 98 mW | 0.36 to 0.58 | 71% | 0.53 | 0.18 | 5.0 | 19%, 28% (office worker at a standing desk) | 0 of 42; 31% |
| 3.6 m | 15° above level | 98 mW | 0.22 to 0.42 | 136% | 0.45 | 0.10 | 4.2 | 13%, 20% (office worker at a standing desk) | 0 of 42; 22% |
| 3.6 m | 20° above level | 98 mW | 0.10 to 0.23 | 330% | 0.36 | 0.05 | 3.4 | 8%, 12% (counter staff) | 0 of 42; 15% |

Rooms with five or more fixtures (6, 6, 6, 18 and 18 rooms).

| Ceiling | Aim | Highest setting that conforms in every room | Dose at the brightest point at rated output, multiple of the limit (lowest to highest room) | Margin at that setting: rise in the dose at the brightest point that would reach the limit, least favourable room | Whole-room fluence rate, µW/cm² | Breathing-zone fluence rate, µW/cm² | Equivalent air changes per hour if well mixed | Most exposed person, share of the limit: median room, highest (who) | With 7.8% reflection: rooms over the limit at the brightest point; highest occupant |
|---|---|---|---|---|---|---|---|---|---|
| 2.4 m | 60° (default) | none conforms | 20.82 to 24.26 |  |  |  |  |  |  |
| 2.4 m | 75° | none conforms | 12.74 to 14.23 |  |  |  |  |  |  |
| 2.4 m | level | none conforms | 6.99 to 7.32 |  |  |  |  |  |  |
| 2.4 m | 5° above level | none conforms | 5.11 to 5.23 |  |  |  |  |  |  |
| 2.4 m | 10° above level | 20 mW | 3.34 to 3.51 | 42% | 0.19 | 0.14 | 1.8 | 22%, 26% (office worker at a standing desk) | 0 of 6; 26% |
| 2.4 m | 15° above level | 39 mW | 2.10 to 2.11 | 19% | 0.30 | 0.21 | 2.9 | 33%, 39% (office worker at a standing desk) | 0 of 6; 40% |
| 2.4 m | **20° above level** | 69 mW | 1.12 to 1.26 | 13% | 0.41 | 0.24 | 3.8 | 39%, 54% (office worker at a standing desk) | 0 of 6; 55% |
| 2.7 m | 60° (default) | none conforms | 8.17 to 8.61 |  |  |  |  |  |  |
| 2.7 m | 75° | none conforms | 4.95 to 5.12 |  |  |  |  |  |  |
| 2.7 m | level | 20 mW | 2.59 to 2.64 | 90% | 0.22 | 0.17 | 2.1 | 23%, 25% (office worker at a standing desk) | 0 of 6; 26% |
| 2.7 m | 5° above level | 39 mW | 1.87 to 2.03 | 23% | 0.40 | 0.29 | 3.8 | 38%, 43% (office worker at a standing desk) | 0 of 6; 44% |
| 2.7 m | 10° above level | 39 mW | 1.27 to 1.61 | 55% | 0.34 | 0.23 | 3.2 | 30%, 39% (office worker at a standing desk) | 0 of 6; 40% |
| 2.7 m | 15° above level | 69 mW | 0.90 to 1.19 | 20% | 0.49 | 0.28 | 4.6 | 40%, 57% (office worker at a standing desk) | 0 of 6; 58% |
| 2.7 m | **20° above level** | 98 mW | 0.61 to 0.81 | 24% | 0.52 | 0.24 | 4.9 | 38%, 57% (office worker at a standing desk) | 0 of 6; 59% |
| 3.0 m | 60° (default) | 20 mW | 4.30 to 4.46 | 12% | 0.24 | 0.24 | 2.3 | 26%, 34% (office worker) | not run |
| 3.0 m | 75° | 20 mW | 2.57 to 2.60 | 92% | 0.25 | 0.21 | 2.4 | 24%, 30% (office worker at a standing desk) | not run |
| 3.0 m | level | 39 mW | 1.34 to 1.76 | 42% | 0.42 | 0.30 | 4.0 | 34%, 41% (office worker at a standing desk) | 0 of 6; 42% |
| 3.0 m | 5° above level | 39 mW | 1.04 to 1.46 | 71% | 0.37 | 0.24 | 3.5 | 30%, 39% (office worker at a standing desk) | 0 of 6; 40% |
| 3.0 m | 10° above level | 69 mW | 0.87 to 1.17 | 23% | 0.56 | 0.32 | 5.2 | 43%, 59% (office worker at a standing desk) | 0 of 6; 60% |
| 3.0 m | **15° above level** | 98 mW | 0.64 to 0.87 | 14% | 0.64 | 0.30 | 6.0 | 45%, 63% (office worker at a standing desk) | 0 of 6; 65% |
| 3.0 m | 20° above level | 98 mW | 0.43 to 0.55 | 82% | 0.48 | 0.17 | 4.5 | 28%, 39% (office worker at a standing desk) | 0 of 6; 40% |
| 3.3 m | 60° (default) | 20 mW | 2.69 to 2.92 | 71% | 0.23 | 0.22 | 2.1 | 24%, 33% (receptionist) | not run |
| 3.3 m | 75° | 39 mW | 1.57 to 2.02 | 23% | 0.46 | 0.36 | 4.3 | 40%, 54% (cashier) | not run |
| 3.3 m | level | 39 mW | 0.94 to 1.44 | 74% | 0.37 | 0.23 | 3.5 | 29%, 38% (office worker at a standing desk) | 0 of 18; 39% |
| 3.3 m | 5° above level | 69 mW | 0.79 to 1.19 | 20% | 0.57 | 0.31 | 5.4 | 41%, 60% (office worker at a standing desk) | 0 of 18; 61% |
| 3.3 m | **10° above level** | 98 mW | 0.62 to 0.92 | 9% | 0.69 | 0.33 | 6.5 | 44%, 68% (office worker at a standing desk) | 0 of 18; 70% |
| 3.3 m | 15° above level | 98 mW | 0.47 to 0.64 | 56% | 0.55 | 0.21 | 5.2 | 31%, 46% (office worker at a standing desk) | 0 of 18; 47% |
| 3.3 m | 20° above level | 98 mW | 0.30 to 0.39 | 155% | 0.41 | 0.12 | 3.9 | 19%, 25% (office worker at a standing desk) | 0 of 18; 27% |
| 3.6 m | 60° (default) | 20 mW | 2.50 to 2.75 | 82% | 0.21 | 0.21 | 2.0 | 23%, 31% (receptionist) | not run |
| 3.6 m | 75° | 39 mW | 1.46 to 1.90 | 31% | 0.45 | 0.35 | 4.3 | 39%, 51% (cashier) | not run |
| 3.6 m | level | 69 mW | 0.91 to 1.38 | 3% | 0.68 | 0.39 | 6.4 | 49%, 65% (office worker at a standing desk) | 0 of 18; 68% |
| 3.6 m | 5° above level | 69 mW | 0.76 to 1.13 | 27% | 0.61 | 0.30 | 5.8 | 39%, 58% (office worker at a standing desk) | 0 of 18; 60% |
| 3.6 m | **10° above level** | 98 mW | 0.60 to 0.88 | 14% | 0.76 | 0.32 | 7.2 | 42%, 65% (office worker at a standing desk) | 0 of 18; 68% |
| 3.6 m | 15° above level | 98 mW | 0.45 to 0.61 | 64% | 0.64 | 0.21 | 6.0 | 30%, 43% (office worker at a standing desk) | 0 of 18; 46% |
| 3.6 m | 20° above level | 98 mW | 0.29 to 0.37 | 168% | 0.51 | 0.11 | 4.8 | 18%, 23% (guard) | 0 of 18; 27% |

The last column is a side check with 7.8% reflectance on every surface (section S5). Its first figure counts rooms
where the dose at the brightest point, with reflection, exceeds the limit at the setting chosen without reflection.
Its second is the highest occupant dose in a reflecting room at that setting. It was not run with people at 60° and
75°.

## S4. Where the brightest point is, and why rooms with many fixtures differ

One fixture at the middle of a wall of a 5.9 × 6.2 m room. The brightest point of each plane at 1.8 m:

| Ceiling | Fixture height | Aim | Eye plane: distance along the floor | Eye plane: straight-line distance | Eye plane: angle off the beam axis | Skin plane: distance along the floor | Skin plane: angle off the beam axis |
|---|---|---|---|---|---|---|---|
| 2.4 m | 2.25 m | 60° (default) | 0.5 m | 0.7 m | 12° | 0.3 m | 28° |
| 2.4 m | 2.25 m | 75° | 0.6 m | 0.8 m | 21° | 0.5 m | 30° |
| 2.4 m | 2.25 m | level | 0.9 m | 1.0 m | 27° | 0.8 m | 29° |
| 2.4 m | 2.25 m | 5° above level | 1.0 m | 1.1 m | 30° | 1.0 m | 30° |
| 2.4 m | 2.25 m | 10° above level | 1.3 m | 1.4 m | 29° | 1.1 m | 31° |
| 2.4 m | 2.25 m | 15° above level | 1.5 m | 1.6 m | 32° | 1.3 m | 34° |
| 2.4 m | 2.25 m | 20° above level | 1.8 m | 1.9 m | 34° | 1.6 m | 36° |
| 2.7 m | 2.55 m | 60° (default) | 0.9 m | 1.2 m | 11° | 0.5 m | 25° |
| 2.7 m | 2.55 m | 75° | 1.0 m | 1.2 m | 23° | 0.8 m | 28° |
| 2.7 m | 2.55 m | level | 1.5 m | 1.7 m | 27° | 1.3 m | 30° |
| 2.7 m | 2.55 m | 5° above level | 1.7 m | 1.9 m | 28° | 1.6 m | 31° |
| 2.7 m | 2.55 m | 10° above level | 2.1 m | 2.2 m | 30° | 1.8 m | 32° |
| 2.7 m | 2.55 m | 15° above level | 2.6 m | 2.7 m | 31° | 2.2 m | 34° |
| 2.7 m | 2.55 m | 20° above level | 3.1 m | 3.2 m | 34° | 2.6 m | 36° |
| 3.0 m | 2.85 m | 60° (default) | 1.3 m | 1.6 m | 14° | 0.8 m | 23° |
| 3.0 m | 2.85 m | 75° | 1.4 m | 1.8 m | 22° | 1.1 m | 28° |
| 3.0 m | 2.85 m | level | 2.0 m | 2.3 m | 28° | 1.8 m | 30° |
| 3.0 m | 2.85 m | 5° above level | 2.4 m | 2.6 m | 28° | 2.2 m | 31° |
| 3.0 m | 2.85 m | 10° above level | 2.9 m | 3.1 m | 30° | 2.5 m | 33° |
| 3.0 m | 2.85 m | 15° above level | 3.6 m | 3.8 m | 31° | 3.0 m | 34° |
| 3.0 m | 2.85 m | 20° above level | 4.3 m | 4.4 m | 34° | 3.6 m | 36° |
| 3.3 m | 3.15 m | 60° (default) | 1.7 m | 2.1 m | 9° | 1.0 m | 24° |
| 3.3 m | 3.15 m | 75° | 1.7 m | 2.2 m | 23° | 1.5 m | 27° |
| 3.3 m | 3.15 m | level | 2.6 m | 2.9 m | 28° | 2.3 m | 30° |
| 3.3 m | 3.15 m | 5° above level | 3.1 m | 3.4 m | 29° | 2.8 m | 31° |
| 3.3 m | 3.15 m | 10° above level | 3.7 m | 3.9 m | 30° | 3.3 m | 32° |
| 3.3 m | 3.15 m | 15° above level | 4.6 m | 4.8 m | 31° | 4.0 m | 34° |
| 3.3 m | 3.15 m | 20° above level | 5.5 m | 5.7 m | 34° | 4.6 m | 36° |
| 3.6 m | 3.20 m | 60° (default) | 1.7 m | 2.2 m | 11° | 1.1 m | 23° |
| 3.6 m | 3.20 m | 75° | 1.8 m | 2.3 m | 22° | 1.6 m | 27° |
| 3.6 m | 3.20 m | level | 2.8 m | 3.1 m | 27° | 2.4 m | 30° |
| 3.6 m | 3.20 m | 5° above level | 3.3 m | 3.6 m | 28° | 2.9 m | 31° |
| 3.6 m | 3.20 m | 10° above level | 3.8 m | 4.1 m | 30° | 3.4 m | 33° |
| 3.6 m | 3.20 m | 15° above level | 4.8 m | 5.0 m | 31° | 4.0 m | 34° |
| 3.6 m | 3.20 m | 20° above level | 5.8 m | 6.0 m | 33° | 4.8 m | 36° |

At the default aim the brightest point of the eye plane is near the beam axis, 0.5 to 1.7 m from the fixture along
the floor. From level upward it is 27° to 34° off the axis, which is the edge of a beam whose angle is 62°, and it
moves away from the fixture as the aim and the ceiling rise. The result therefore rests on the part of the
photometric file between the axis and the half-intensity edge, not on its far skirt.

Rooms with seven fixtures, the dose at the brightest point with every fixture on and with each fixture alone:

| Room | Aim | Fixtures | All fixtures on, multiple of the limit | Each fixture alone |
|---|---|---|---|---|
| Office, 10.5 × 10.3 m, 3.0 m ceiling | level | 7 | 1.76 | 1.34 |
| Lobby, 8.8 × 13.0 m, 3.3 m ceiling | level | 7 | 1.44 | 0.81 |
| Office, 10.5 × 10.3 m, 2.7 m ceiling | 10° above level | 7 | 1.61 | 1.26 to 1.27 |

With each fixture alone the figure is the one found in rooms with up to four fixtures. With all of them on, the edges
of several beams reach the same place at head height within one field of view, and the eye plane adds them.

## S5. Occupants, and wall reflection

The most exposed person's worst day in 250, as a share of the dose from eight hours at the brightest point (the dose
the check assumes). Whole day's dose; in brackets, the worst eight hours in a row. The median person-day was kept
only for 60°, 75°, level and 15° above level.

| Ceiling | Aim | Median room (worst eight hours in a row) | Highest room (worst eight hours in a row) | Who, in the highest room | Median person-day |
|---|---|---|---|---|---|
| 2.4 m | 60° (default) | 10% (10%) | 23% (18%) | nurse, hospital ward | 0.8% |
| 2.4 m | 75° | 16% (15%) | 32% (26%) | nurse, hospital ward | 1.4% |
| 2.4 m | level | 19% (18%) | 38% (35%) | office worker at a standing desk, office | 2.2% |
| 2.4 m | 5° above level | 20% (19%) | 43% (41%) | office worker at a standing desk, office | not kept |
| 2.4 m | 10° above level | 20% (20%) | 54% (52%) | office worker at a standing desk, office | not kept |
| 2.4 m | 15° above level | 24% (22%) | 58% (55%) | office worker at a standing desk, office | 3.2% |
| 2.4 m | 20° above level | 26% (26%) | 65% (61%) | office worker at a standing desk, office | not kept |
| 2.7 m | 60° (default) | 21% (19%) | 36% (28%) | nurse, hospital ward | 2.0% |
| 2.7 m | 75° | 26% (24%) | 48% (44%) | office worker at a standing desk, office | 3.6% |
| 2.7 m | level | 28% (26%) | 63% (60%) | office worker at a standing desk, office | 4.8% |
| 2.7 m | 5° above level | 30% (28%) | 61% (57%) | office worker at a standing desk, office | not kept |
| 2.7 m | 10° above level | 32% (32%) | 64% (61%) | office worker at a standing desk, office | not kept |
| 2.7 m | 15° above level | 35% (34%) | 73% (70%) | office worker at a standing desk, office | 7.0% |
| 2.7 m | 20° above level | 39% (38%) | 76% (72%) | office worker at a standing desk, office | not kept |
| 3.0 m | 60° (default) | 29% (27%) | 53% (38%) | in-patient, hospital ward | 3.7% |
| 3.0 m | 75° | 32% (32%) | 63% (60%) | office worker at a standing desk, office | 6.2% |
| 3.0 m | level | 36% (36%) | 66% (59%) | in-patient, hospital ward | 6.9% |
| 3.0 m | 5° above level | 38% (37%) | 75% (68%) | in-patient, hospital ward | not kept |
| 3.0 m | 10° above level | 39% (38%) | 79% (72%) | in-patient, hospital ward | not kept |
| 3.0 m | 15° above level | 46% (44%) | 77% (73%) | office worker at a standing desk, office | 8.9% |
| 3.0 m | 20° above level | 46% (42%) | 80% (69%) | nurse, infusion room | not kept |
| 3.3 m | 60° (default) | 36% (33%) | 65% (54%) | in-patient, hospital ward | 2.7% |
| 3.3 m | 75° | 41% (39%) | 84% (81%) | cashier, shop | 4.2% |
| 3.3 m | level | 43% (42%) | 93% (71%) | in-patient, hospital ward | 5.2% |
| 3.3 m | 5° above level | 45% (43%) | 90% (75%) | in-patient, hospital ward | not kept |
| 3.3 m | 10° above level | 49% (47%) | 90% (74%) | in-patient, hospital ward | not kept |
| 3.3 m | 15° above level | 50% (47%) | 86% (71%) | nurse, infusion room | 4.8% |
| 3.3 m | 20° above level | 50% (47%) | 86% (70%) | nurse, hospital ward | not kept |
| 3.6 m | 60° (default) | 38% (37%) | 60% (54%) | office worker at a standing desk, office | 2.9% |
| 3.6 m | 75° | 43% (41%) | 86% (81%) | cashier, shop | 4.6% |
| 3.6 m | level | 45% (44%) | 76% (72%) | office worker at a standing desk, office | 5.2% |
| 3.6 m | 5° above level | 47% (46%) | 79% (75%) | office worker at a standing desk, office | not kept |
| 3.6 m | 10° above level | 52% (50%) | 78% (74%) | office worker at a standing desk, office | not kept |
| 3.6 m | 15° above level | 51% (49%) | 74% (70%) | office worker at a standing desk, office | 4.9% |
| 3.6 m | 20° above level | 52% (49%) | 73% (68%) | counter staff, restaurant | not kept |

By kind of room, all ceilings (median room, highest room):

| Kind of room | 60° (default) | level | 15° above level | 20° above level |
|---|---|---|---|---|
| Classroom | 31%, 49% | 34%, 52% | 43%, 56% | 41%, 55% |
| Consulting room | 8%, 34% | 11%, 25% | 10%, 20% | 10%, 22% |
| Dental surgery | 25%, 41% | 42%, 52% | 39%, 65% | 40%, 60% |
| Hall | 36%, 52% | 51%, 65% | 52%, 71% | 52%, 58% |
| Hospital ward | 32%, 65% | 47%, 93% | 52%, 85% | 54%, 86% |
| Infusion room | 19%, 35% | 28%, 56% | 37%, 86% | 46%, 84% |
| Lobby | 33%, 56% | 39%, 63% | 48%, 58% | 42%, 68% |
| Office | 30%, 60% | 54%, 76% | 58%, 77% | 58%, 77% |
| Restaurant | 30%, 37% | 34%, 37% | 40%, 68% | 51%, 73% |
| Shop | 54%, 57% | 46%, 68% | 54%, 66% | 55%, 72% |
| Waiting room | 22%, 52% | 25%, 47% | 29%, 61% | 28%, 65% |

**Wall reflection (side check).** guv-calcs' default reflectance is zero and the Illuminate design tool starts with
reflection off. With 7.8% reflectance on every surface, the dose at the brightest point rose by:

| Aim | Median room | Highest room |
|---|---|---|
| 60° (default) | +0.2% | +1% |
| 75° | +0.9% | +3% |
| level | +2.0% | +5% |
| 5° above level | +2.7% | +8% |
| 10° above level | +3.5% | +18% |
| 15° above level | +4.3% | +22% |
| 20° above level | +5.6% | +27% |

The breathing-zone fluence rate rose by a median of 6% to 7% at the default aim and 11% to 45% at 20° above level,
depending on the ceiling. guv-calcs adds reflected light to the eye plane from every surface patch within 40° of
level, without the 120° field of view, so the eye-plane figures with reflection are upper bounds. The effect on
Table 1 is in the last column of the tables in S3.

## S6. Air, particles and ozone

- **Rooms.** Three hand-built rooms with 2.7 m ceilings: an office of 6 × 10 m and a classroom of 9 × 7 m with four
  fixtures in the corners, a waiting room of 5 × 8 m with two, the fixtures 0.1 m below the ceiling. These are not
  among the 84 floor plans.
- **Air.** OpenFOAM v2606, RNG k-ε, 0.1 m cells, second-order schemes; a four-way ceiling diffuser by the momentum
  method of Srebric and Chen (2002); a ceiling return; 2 air changes per hour in the office and waiting room and 3
  in the classroom; each field a 10-minute time average of a time-stepping run. Particles follow the mean velocity
  with the model's turbulent diffusivity (two-stage diffusion step of LaBolle et al. 2000, turbulent Schmidt number
  0.7) and deposit at 0.87 per hour.
- **Runs.** One run per room holds every condition, so all aims see the same people, days and particles: fixtures
  off, then each of four aims at the highest output that conforms and at rated output, for twelve rate constants.
  Means of 20 simulated days (10 in the waiting room). The default aim at rated output reproduces the earlier stored
  run exactly (81.3%, 73.3% and 70.0% reduction in inhaled SARS-CoV-2 dose).
- **Equivalent air changes** are (ventilation + deposition) × c / (1 − c), where c is the reduction in the
  occupants' inhaled dose. In perfectly mixed air the fixtures act as 3.6 k Ē equivalent air changes per hour, where
  Ē is the whole-room fluence rate (k in cm²/mJ, Ē in µW/cm²).

Reduction in inhaled dose for four organisms (rate constants, cm²/mJ, from the guv-calcs table):

| Room | Aim | Output per fixture | Whole-room fluence rate, µW/cm² | Breathing-zone fluence rate, µW/cm² | MS2 phage (0.41) | SARS-CoV-2 (2.62) | Coronavirus OC43 (5.9) | S. aureus (20.8) | Equivalent air changes per hour, SARS-CoV-2 | The same if well mixed |
|---|---|---|---|---|---|---|---|---|---|---|
| Office | 60° (default) | 13 mW | 0.18 | 0.17 | 8% | 36% | 56% | 83% | 1.6 | 1.7 |
| Office | 60° (default) | 98 mW (rated, does not conform) | 1.30 | 1.22 | 39% | 81% | 91% | 98% | 12.5 | 12.3 |
| Office | 75° | 22 mW | 0.30 | 0.25 | 13% | 49% | 68% | 89% | 2.7 | 2.8 |
| Office | 75° | 98 mW (rated, does not conform) | 1.32 | 1.10 | 39% | 81% | 91% | 98% | 12.6 | 12.4 |
| Office | level | 42 mW | 0.46 | 0.34 | 18% | 59% | 77% | 93% | 4.1 | 4.3 |
| Office | level | 98 mW (rated, does not conform) | 1.05 | 0.77 | 34% | 77% | 89% | 97% | 9.6 | 9.9 |
| Office | 15° above level | 98 mW | 0.62 | 0.31 | 23% | 64% | 80% | 93% | 5.2 | 5.8 |
| Classroom | 60° (default) | 13 mW | 0.17 | 0.16 | 6% | 28% | 46% | 74% | 1.5 | 1.6 |
| Classroom | 60° (default) | 98 mW (rated, does not conform) | 1.29 | 1.24 | 31% | 73% | 86% | 95% | 10.6 | 12.2 |
| Classroom | 75° | 22 mW | 0.29 | 0.25 | 9% | 39% | 59% | 82% | 2.5 | 2.7 |
| Classroom | 75° | 98 mW (rated, does not conform) | 1.30 | 1.14 | 31% | 73% | 86% | 95% | 10.6 | 12.3 |
| Classroom | level | 42 mW | 0.45 | 0.34 | 14% | 49% | 68% | 87% | 3.7 | 4.2 |
| Classroom | level | 98 mW (rated, does not conform) | 1.03 | 0.78 | 26% | 68% | 82% | 94% | 8.2 | 9.7 |
| Classroom | 15° above level | 98 mW | 0.60 | 0.30 | 17% | 54% | 71% | 88% | 4.5 | 5.7 |
| Waiting room | 60° (default) | 13 mW | 0.12 | 0.11 | 5% | 26% | 43% | 71% | 1.0 | 1.1 |
| Waiting room | 60° (default) | 98 mW (rated, does not conform) | 0.91 | 0.86 | 29% | 70% | 83% | 94% | 6.7 | 8.5 |
| Waiting room | 75° | 22 mW | 0.20 | 0.17 | 8% | 36% | 55% | 79% | 1.6 | 1.9 |
| Waiting room | 75° | 98 mW (rated, does not conform) | 0.89 | 0.75 | 29% | 70% | 82% | 93% | 6.5 | 8.4 |
| Waiting room | level | 42 mW | 0.30 | 0.21 | 12% | 45% | 63% | 84% | 2.3 | 2.8 |
| Waiting room | level | 98 mW (rated, does not conform) | 0.69 | 0.49 | 24% | 64% | 78% | 91% | 5.1 | 6.5 |
| Waiting room | 15° above level | 98 mW | 0.40 | 0.17 | 15% | 50% | 67% | 84% | 2.8 | 3.8 |

- **Ozone:** estimated as in guv-calcs: production of 7.1 ppb/h per µW/cm² of whole-room fluence rate for this
  fixture's spectrum, removed by ventilation and a surface loss of 2.7 per hour. At the aims and outputs of Table 1,
  with 2 air changes per hour, the fixtures would add 0.4 to 1.2 ppb.

## References used only in the supplement

- LaBolle EM, Quastel J, Fogg GE, Gravner J (2000). Diffusion processes in composite porous media and their numerical
  integration by random walks. Water Resour Res 36:651-662. (Not checked against the original.)
- Srebric J, Chen Q (2002). Simplified numerical models for complex air supply diffusers. HVAC&R Research. (Volume
  and pages not confirmed.)
