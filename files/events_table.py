"""Event list for events_wellmixed.py. Emission rates (SARS-CoV-2, ancestral strain, quanta/h):
  0.55  resting, oral breathing        Mikszewski 2022 Table 2 median (README, read 12-08)
  2.7   standing, speaking             Mikszewski 2022 abstract (read 12-09 via NCBI efetch)
  46    light activity, speaking loudly  Mikszewski 2022 Table 2 median (README) - the classroom-teacher figure
  970   Skagit Valley Chorale index case (singing), Miller et al. 2021 abstract, 970 +- 390
Rooms, air change rates and durations are my assumptions for a typical case of each event.
"""
#        name,                                   floor m2, height, ACH, hours, Q,    breathing m3/h
EVENTS = [
    ('Classroom, sick teacher (ABM: 1 in 9 / 1 in 128)', 63, 2.7, 3.0, 5.2, 46, 0.5),
    ('Open office day, sick coworker talking',        60, 2.7, 2.0, 8.0, 2.7, 0.5),
    ('1 h meeting, small room',                       20, 2.7, 2.0, 1.0, 2.7, 0.5),
    ('Doctor waiting room, 45 min, quiet',            40, 2.7, 2.0, 0.75, 0.55, 0.5),
    ('Dinner party at home, 3 h, loud talk',          30, 2.5, 0.5, 3.0, 46, 0.5),
    ('Restaurant, 90 min, loud talk',                150, 3.0, 4.0, 1.5, 46, 0.5),
    ('House party / bar, 4 h, loud talk',             60, 2.7, 1.0, 4.0, 46, 0.5),
    ('Choir rehearsal, 2.5 h (Skagit-type singer)',  180, 4.5, 1.0, 2.5, 970, 0.5),
]
