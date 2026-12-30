# Supplement to draft r12

*20 December 2026. Tables are written by `paper/r12_tables.py` from `results/r12_numbers.json`; this file is built
from `r12_supplement_src.md`. Aim is the tilt of the beam axis from straight down; 60° is the fixture's default and
90° is level. No wall reflection unless stated.*

## S1. Rooms and occupants (all assumed)

{{kinds}}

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

{{by_aim}}

At the default aim the horizontal (skin) plane sets the dose at the brightest point in every room; from 75° upward
the vertical (eye) plane does, in all rooms under ceilings up to 3.0 m and in nearly all under 3.3 and 3.6 m.

## S3. Every row behind Table 1

Rooms with up to four fixtures (54, 54, 54, 66 and 42 rooms at the five ceiling heights). The row in bold is the one
in Table 1: the most whole-room light at a setting that conforms in every room.

{{table_few}}

Rooms with five or more fixtures (6, 6, 6, 18 and 18 rooms).

{{table_many}}

The last column is a side check with 7.8% reflectance on every surface (section S5). Its first figure counts rooms
where the dose at the brightest point, with reflection, exceeds the limit at the setting chosen without reflection.
Its second is the highest occupant dose in a reflecting room at that setting. It was not run with people at 60° and
75°.

## S4. Where the brightest point is, and why rooms with many fixtures differ

One fixture at the middle of a wall of a 5.9 × 6.2 m room. The brightest point of each plane at 1.8 m:

{{geometry}}

At the default aim the brightest point of the eye plane is near the beam axis, 0.5 to 1.7 m from the fixture along
the floor. From level upward it is 27° to 34° off the axis, which is the edge of a beam whose angle is 62°, and it
moves away from the fixture as the aim and the ceiling rise. The result therefore rests on the part of the
photometric file between the axis and the half-intensity edge, not on its far skirt.

Rooms with seven fixtures, the dose at the brightest point with every fixture on and with each fixture alone:

{{many}}

With each fixture alone the figure is the one found in rooms with up to four fixtures. With all of them on, the edges
of several beams reach the same place at head height within one field of view, and the eye plane adds them.

## S5. Occupants, and wall reflection

The most exposed person's worst day in 250, as a share of the dose from eight hours at the brightest point (the dose
the check assumes). Whole day's dose; in brackets, the worst eight hours in a row. The median person-day was kept
only for 60°, 75°, level and 15° above level.

{{occupants}}

By kind of room, all ceilings (median room, highest room):

{{by_kind}}

**Wall reflection (side check).** guv-calcs' default reflectance is zero and the Illuminate design tool starts with
reflection off. With 7.8% reflectance on every surface, the dose at the brightest point rose by:

{{reflection}}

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

{{pathogen}}

- **Ozone:** estimated as in guv-calcs: production of 7.1 ppb/h per µW/cm² of whole-room fluence rate for this
  fixture's spectrum, removed by ventilation and a surface loss of 2.7 per hour. At the aims and outputs of Table 1,
  with 2 air changes per hour, the fixtures would add 0.4 to 1.2 ppb.

## References used only in the supplement

- LaBolle EM, Quastel J, Fogg GE, Gravner J (2000). Diffusion processes in composite porous media and their numerical
  integration by random walks. Water Resour Res 36:651-662. (Not checked against the original.)
- Srebric J, Chen Q (2002). Simplified numerical models for complex air supply diffusers. HVAC&R Research. (Volume
  and pages not confirmed.)
