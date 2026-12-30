# Handoff: 222 nm far-UVC aimed level or upward under the ICNIRP limit

*Revision r1, 23 December 2026. I am the AI assistant (Claude) that did the simulation and drafting work with Misha, founder of Aerolamp, between 3 and 23 December 2026. This is written for the AI assistant working with his cofounder, who maintains guv-calcs.*

## 0. How to use this

Misha's request, in his words (23 December): "can you make a handoff doc to feed to my cofounder's claude so they can write a paper that will be less AI'd?"

So the job is a new paper, written by you and your user from the facts below. The existing drafts are a record of what was found. Their sentences are mine and are what he wants replaced. Section 10 has what he said about them.

Before you rely on anything here:

1. All of it is simulation. No reading has been taken in a room. I wrote the code, the numbers and the drafts, and no person has checked the code. Section 8 lists what I know to be weak, wrong, unread or untested.
2. "A checker run" or "a research run" below means another run of the same AI model, which I started and briefed. None is a person.
3. Section 3 lists questions for the authors. Several results change with the answers.
4. You can write from this file alone. The folder `files/` beside it in this repository holds the current draft, its supplement, the scripts and the stored results, and section 11 says what is where. My working log, two essay drafts and the older drafts are not in this repository. Paths below are relative to that folder unless they start with `guv_calcs/`.

Labels used in this document. They are for this handoff only. Misha dislikes invented terms, so do not take them as wording for the paper.

- **Aim** is given as degrees above level, or as "Tilt": degrees from straight down, which is the number the lamp's own screen shows. Tilt 60 is the maker's default aim, Tilt 90 is level, Tilt 105 is 15° above level. "Up" always means above level.
- **Output** is mW of 222 nm radiation per fixture.
- **The limit** is ICNIRP's unless ACGIH is named.
- **The check** is the calculation in section 5.3. **Passes** and **conforms** both mean the check is at most 1.
- **Brightest point**: the point of highest dose in the check.
- **The mounting table** is Table 1 of the current draft, reproduced in section 6.2.
- **The 324 rooms** are the generated rooms of section 5.1. **The three particle rooms** are the hand-built rooms of section 5.5. Their fixtures are at different heights, so some numbers that look as if they should agree do not.

## 1. What was found

- **The assumption underneath.** The drafts assume the ICNIRP limit (about 23 mJ/cm² in 8 hours at 222 nm) is applied the way guv-calcs' standard zones apply it: at the highest point at head height, as if someone spent eight hours there. The drafts cite ASHRAE 241 and UL 8802 for that. I have not read either standard, and your user will know better than I do whether the assumption is right.
- **Default aim.** The fixture is the Aerolamp DevKit, rated 98 mW. At Tilt 60 in the 60 generated rooms with 2.7 m ceilings (fixtures at 2.55 m), the check at rated output is a median 8.6 times the limit. The output that passes is a median 11 mW, and under 2.4 and 2.7 m no setting of the lamp passes (its lowest is 20 mW).
- **Aimed level or up.** In every generated room with up to four fixtures, the fixture passes at 98 mW when aimed 15° up under a 2.7 m ceiling, 5° up under 3.0 m, and level under 3.3 and 3.6 m. Under 2.4 m it passes at 69 mW at 20° up. With five or more fixtures the row is the same under 2.4 m, 5° higher under 2.7 m and 10° higher under 3.0 to 3.6 m.
- **Radiation in the room.** For up to four fixtures those rows hold a whole-room fluence rate of 0.43 to 0.67 µW/cm² under 2.7 to 3.6 m, and 0.25 under 2.4 m. Taking all rooms at a ceiling and any output that passes, the best aim gives 4.2, 3.1, 2.1 and 2.1 times the default aim's whole-room fluence rate under 2.7, 3.0, 3.3 and 3.6 m, and 1.9, 1.8, 1.3 and 1.2 times its breathing-zone fluence rate.
- **Airborne pathogens.** In the three particle rooms (2.7 m ceilings, fixtures at 2.60 m), 15° up at 98 mW added 2.8, 4.5 and 5.2 equivalent air changes per hour for SARS-CoV-2 at k = 2.62 cm²/mJ. The default aim at the 13 mW that passes there added 1.0, 1.5 and 1.6. Only the rows of the mounting table for a 2.7 m ceiling have particle runs behind them.
- **Occupants.** At the rows of the mounting table the most exposed simulated person received at most 76% of the limit on their worst day (heads at or below 1.8 m, days of at most 12 hours, no wall reflection).
- **At equal output** aiming up gives less: both at 98 mW, 15° up gives about 42% of the default aim's equivalent air changes in the three particle rooms (section 7.6).

## 2. What Misha concluded and decided

### His conclusion, in his words

- 20 December, 09:41: "so is our conclusion that under ICNIRP 222nm is best used as a safer and easier to install upper-room GUV system?"
- 20 December, 09:57, after I had said it is a weaker upper-room system than 254 nm: "right, it's not as powerful but doesn't require professional installers to prevent eye injury, and still gets you a lot of pathogen control"
- 20 December, 20:42, the sentence he wrote to end the abstract, and then asked to end the Conclusion too: "Used this way, far-UVC can achieve useful levels of pathogen control while being cost-effective and easy to install."

### What the paper is about

He does not want the equal-output comparison listed as a limitation. The paper's premise, in his words, is "how to design a system that fits within a regulatory guideline".

### Decisions he has made

These are his replies to me. Rows dated before 19 December were said about earlier drafts, before the aim-up work began. Your user may see some of them differently.

| Decision | His words | Date |
|---|---|---|
| The main numbers have no wall reflection | "I think reflectance is too unreliable for it to be on by default" | 19 Dec |
| Output is stated in mW per fixture | "no one cares about output as a percentage of lamp output. What matters is the output as an absolute figure, because that's what impacts both dose to humans and effectiveness on pathogens." | 16 Dec |
| No invented terms | "STOP COINING THINGS" | 16 Dec |
| Any rule for installers must work without reading irradiance | "installers are basically never going to read irradiance" | 17 Dec |
| Air model is OpenFOAM | "so we stay coherent with the field" | 13 Dec |
| Lamp model names out of the paper body. Said when the paper compared eleven lamp files; the current draft names the Aerolamp DevKit (question 6) | "yeah, take the model names out please." | 16 Dec |
| The twice-the-fixtures runs stay out of the paper | "nah it seems not super worth it" | 20 Dec |
| Paper should be shorter and pleasant to read | "can you rewrite the paper to be shorter and more pleasant to read please" | 20 Dec |
| Bunk beds are not to be raised as a weakness | "the top bunk thing seems like something you're over-fixated on since bunks are involved in like zero of these applications" | 20 Dec |
| Cost figures: US$500 a lamp, 10,000 hours, use CADR | "for cost you can say 500$ per lamp for 10,000 hours lifespan"; "also you should use CADR" | 20 Dec |
| A cost comparison with 254 nm must be installed cost | "not having installation is a big issue for price comparison with upper room" | 21 Dec |
| The NIOSH cost figure is out | "that niosh page has no actual source" | 21 Dec |
| The remaining particle runs at 20° to 30° up were stopped | "I think we can just stop these runs, it's clear it'll be a lot worse" | 21 Dec |
| Aims are set on the lamp's own Tilt read-out | "aerolamps have a built in tilt-sensor, you don't need to use your phone" | 21 Dec |

## 3. Questions for the authors

1. **What kind of paper, and where?** Who the authors are, how AI use is disclosed, and what people have checked.
2. **Do Misha's decisions in section 2 stand for both authors?**
3. **Which check builds the table: 1.8 m only, or 1.8 and 1.9 m?** He has not decided. With both, the row under 2.7 m moves from 15° up to 20° up (0.32 µW/cm² in place of 0.43). Section 6.4.
4. **Print the rows with 3%, 6% and 9% of margin, or the next aim up?** The next aim up keeps 80% to 88% of the whole-room fluence rate. Section 6.2.
5. **Rank aims by whole-room or by breathing-zone fluence rate?** I chose whole-room without asking him. Section 6.2.
6. **Name the product, or report by output and beam?**
7. **Should the table be keyed on mounting height?** The check follows the fixture's height closely: 5 cm changes it by about 12%. The drafts key the table on ceiling height, with the fixture 0.15 m below the ceiling and never above 3.2 m. Aerolamp's published table is by lamp height.
8. **Is there an aim tolerance?** How far a mount can drift, and whether it can be stopped from tilting below the tabulated aim. A drop of 5° takes the 2.7 m row from 0.76 to 1.27 times the limit.
9. **Does "cost-effective" stay, and does the cost paragraph belong in the paper?** He wrote the sentence. I suggested "low cost to put in and easy to install" and he has not answered. The figures are in sections 6.9 and 7.7.
10. **Does the US case (section 7.8) belong?** It would widen the paper to both limits.
11. **Can a reading be taken in a real room before submission?**
12. **Which rate constant, with what citation?** The runs carry twelve, so a range can be reported.
13. **Are hospital wards inside the claim?** The 76% is an in-patient on a 12-hour simulated day.
14. **Can the Welch clinic comparison (section 8.3) be used?** It rests on a model file its author sent Misha privately.
15. **Lamp facts**: where the photometric file came from, unit-to-unit spread, ageing, electrical power, and whether US$500 and 10,000 hours are the figures to print.

## 4. The fixture, the software and the limits

**Fixture.** Aerolamp DevKit as described by the photometric file bundled with guv-calcs 0.7.1 (`Lamp.from_keyword('aerolamp')`; inside the package, `guv_calcs/data/lamp_data/aerolamp.ies` and `aerolamp.csv`). My log dates the measurement "OSLUV 2025-06-11".

- Rated output 97.94 mW.
- Four settings (the lamp's INTENSITY steps of 20%, 40%, 70% and full): 19.6, 39.2, 68.6 and 97.9 mW. The drafts print 20, 39, 69, 98.
- Default aim 60° from straight down. The lamp shows its aim as a Tilt number on its screen.
- Beam angle 62°, as my log has it. A checker run read the photometric file as half intensity at 31° off axis in one plane and about 34° in the other. I did not determine which plane is vertical on a wall mount.
- US$500 and 10,000 hours are Misha's figures. I used 13 W of electrical power, from the lamp's user guide.

**Limits, as guv-calcs computes them for this lamp's spectrum.**

- ICNIRP: 23.438 mJ/cm² per 8 hours, the same for eye and skin.
- ACGIH: 146.1 mJ/cm² eye, 423.6 mJ/cm² skin. (At 222 nm alone guv-calcs gives about 161 and 479.)
- For 254 nm the drafts use 6 mJ/cm², from NIOSH's 0.2 µW/cm² for 8 hours.

**Things your user, as the maintainer, can confirm or correct.** The work leans on each.

1. `Room.add_standard_zones()` makes `SkinLimits` and `EyeLimits` as horizontal planes 1.8 m above the floor with 50 × 50 points whatever the room's size.
2. `EyeLimits` reads irradiance on a vertical surface with a field of view of 80° vertically and 120° horizontally (`eye_worst_case`). With several fixtures it counts, at each point, only fixtures within 60° of one another as seen from that point, and takes the worst such group (`calc_manager.calculate_horizontal_fov`).
3. A checker run found that a 120° window placed wherever it catches the most gives up to 27% more at the plane's highest point than that rule does (0.2% to 1% more for the most exposed person). I have not followed this up. It is larger than most of the mounting table's margins. If the rule in item 2 is the intended definition, it does not matter.
4. Default reflectance is zero, and Illuminate starts with reflection off.
5. With reflection on, reflected radiation is added to the eye zone from every surface patch within 40° of level, without the 120° window. If so, eye-zone figures with reflection are upper bounds.
6. Is 7.8% guv-calcs' usual reflectance for 222 nm on painted walls? A code comment of mine says so. I have not verified it.
7. guv-calcs 0.7.1's ozone code calls `np.trapz`, which the installed NumPy 2.4.6 no longer has. `ozone_check.py` patches it.
8. The rate-constant table (`guv_calcs/data/UVC Inactivation Constants.csv`) has seven airborne 222 nm rows for human coronaviruses, from 2.62 to 15.9 cm²/mJ. The 2.62 the drafts use for SARS-CoV-2 is the lowest and is listed from a conference talk (Kitagawa).
9. The check at 1.9 m in section 6.4 is the two 1.8 m zones moved up 10 cm. It is not guv-calcs' own UL 8802 zones, which use other calculation modes.

## 5. What was done

### 5.1 Rooms and fixtures (the 324 rooms)

- 84 floor plans of eleven kinds, generated by `rooms2.py` from a fixed seed: 12 each of office, classroom and waiting room; 6 each of lobby, shop, restaurant, hall, consulting room, hospital ward, dental surgery and infusion room. Floors 15 to 172 m² (median 67 m²). Table A1.
- Each plan was simulated at two to five ceiling heights from 2.4 to 3.6 m, which gives 324 rooms: 60, 60, 60, 84 and 60 at 2.4, 2.7, 3.0, 3.3 and 3.6 m.
- Fixtures on the walls. Each plan fills corners first (drawn with probability two in three) or the middle of walls first. A corner fixture faces the opposite corner. A wall fixture faces straight out from its wall. The number was drawn at one per 16 to 33 m² of floor; what resulted is one per 15 to 46 m² (median 21 m²). Positions were chosen without regard to where people are. The number and positions do not change with the aim.
- Fixture height: 0.15 m below the ceiling, and never above 3.2 m. So 2.25, 2.55, 2.85, 3.15 and 3.2 m under the five ceilings. Under 3.6 m the fixture is 0.4 m below the ceiling.
- 270 of the 324 rooms have up to four fixtures (54, 54, 54, 66, 42 by ceiling). 54 have five or more (6, 6, 6, 18, 18). The split at four and five is mine. I made it after seeing that the check with up to four fixtures is close to one fixture's own.
- Everything about the rooms is assumed. The mix of kinds is my choice and is not a survey of buildings.

### 5.2 Aims

Seven: Tilt 60 (default), 75, 90 (level), and 5°, 10°, 15°, 20° up. All fixtures in a room share the tilt. Tilt 115 and 120 (25° and 30° up) were run later in the 324 rooms without people (section 7.2).

### 5.3 The check

- One guv-calcs `Room` with every fixture in it, reflectance off.
- guv-calcs' standard zones at 1.8 m: `SkinLimits` reads irradiance on an upward-facing surface, `EyeLimits` on a vertical surface with the field-of-view rule of section 4.
- Dose over 8 hours at each zone's highest point, divided by the ICNIRP limit for the lamp's spectrum (23.438 mJ/cm² for both). The check is the larger of the two ratios. A room passes at an output if the check, scaled by output, is at most 1.
- At the default aim the skin zone (top of the head) sets the check in every room. From Tilt 75 upward the eye zone does, in all rooms under ceilings up to 3.0 m and nearly all under 3.3 and 3.6 m.

### 5.4 Occupants

- `people2.py`. Each person has a position every second, walks at 1.2 m/s in straight lines (furniture ignored), and has the head at 1.8 m standing, 1.3 m seated, 1.0 m lying.
- 250 days per floor plan, each 9 to 12 hours depending on the kind of room. Seats, headcount, timetable and behaviour are redrawn each day. The same 250 days are scored at each of the plan's ceilings and under every aim. That is 1,144,275 distinct person-days. The drafts' "3.9 million" (3,873,611) counts each person-day once per ceiling. People in the room for under 10 minutes of a day are left out.
- A person's dose each second: irradiance on an upward-facing surface at the head (skin), and on a vertical surface at the head with the same field-of-view rule as guv-calcs (eye). The person's share is the larger of the two daily doses over the limit, over the whole day.
- The drafts report the most exposed person's worst day in 250.
- Shift lengths, time at the desk and the like are in `paper/r12_supplement.md` section S1, under its table (Appendix A1 copies the table alone). All of it is assumed. Four published sources set some ranges and are listed in the header of `people2.py`: US time-use figures for hours worked, a sensor survey of desk use, a US schools survey for the school day, and one study of nurses' shift lengths. I did not re-check them for the draft.

### 5.5 Airborne particles (the three particle rooms)

Three hand-built rooms from the first weeks of the project.

| | Office | Classroom | Waiting room |
|---|---|---|---|
| Floor, ceiling | 6 × 10 m, 2.7 m | 9 × 7 m, 2.7 m | 5 × 8 m, 2.7 m |
| Volume | 162 m³ | 170.1 m³ | 108 m³ |
| Fixtures | 4, in the corners | 4, in the corners | 2, in corners |
| Fixture position | 0.1 m below the ceiling (2.60 m), 0.1 m off each wall, facing the opposite corner | same | same |
| Ventilation | 2 air changes per hour | 3 | 2 |
| People | 8 desk workers | 24 pupils and a teacher | a receptionist, 12 visitors an hour |
| Infectious | one worker at random | one pupil at random | every sixth visitor, 15 to 19 a day |
| Days simulated | 20 | 20 | 10 |

- **Air.** OpenFOAM v2606, buoyantPimpleFoam, RNG k-ε, 0.1 m cells, second-order convection for velocity and enthalpy (first order for k and ε, Euler in time). A four-way ceiling diffuser by the momentum method of Srebric and Chen (2002), 3 m/s discharge, supply at 18 °C, a ceiling return. Each person is a 0.4 × 0.4 m column releasing 39.6 W (the convective share; surfaces take the radiant 60%). Heat loss through the envelope is set so each room settles near 24.4 °C. The field used is a 10-minute time average after 5 minutes of settling. Supply and return positions are assumed. Heat leaving at the return, of the heat put in: office 670 of 678 W, classroom 988 of 1,067 W, waiting room 445 of 452 W.
- **Particles.** `transport.py`, on the GPU. 16 particles a second per infectious person, each kept for two hours, released 0.15 m below the head point. They follow the mean air velocity with a random step from the model's turbulent diffusivity (ν + ν_t / 0.7; two-stage step of LaBolle et al. 2000; four substeps per 1 s step) and leave at the ceiling return.
- **Inactivation.** Each particle's weight is exp(−k × UV dose received) × exp(−0.87/h × age). The 0.87 per hour is deposition 0.24 plus natural viral decay 0.63, both from Buonanno G, Stabile L and Morawska L (2020). The supplement calls all of it "deposition", and it is applied to every organism.
- **Inhalation.** Every 5 s each healthy person inhales the surviving weight within 0.4 m of the mouth, at 0.5 m³/h. Neither figure has a source.
- **People** in these rooms come from the first model of the project (`agents.py`), with 8-hour days.
- **Conditions.** One run per room holds every condition, so all aims see the same people, days and particles: fixtures off; then Tilt 60, 75, 90 and 105, each at the highest output that passes the check and at rated output.
- **Rate constants.** Twelve. Eleven are from the guv-calcs table, with the sources it lists: MS2 0.41 (Ratliff, conference talk); E. coli 1.14 (Xia 2022); influenza A H1N1 1.80 (Welch 2018); murine norovirus 2.36 (Buonanno 2024); SARS-CoV-2 2.62 (Kitagawa, conference talk); HCoV-229E 4.11 and HCoV-OC43 5.90 (Buonanno M et al. 2020); S. epidermidis 6.30 (Zhang and Lai 2022); HCoV-OC43 12.40 (Welch 2022); influenza A H1N1 20.06 (Buonanno 2024); S. aureus 20.80 (Eadie 2022). The twelfth is 8.40, which my notes give as Illuminate's default for coronavirus.
- **Outcome.** The cut in the healthy occupants' inhaled dose against fixtures off, mean of the daily cuts.

### 5.6 Quantities, as defined in the code

- **Whole-room fluence rate**: mean of guv-calcs' `WholeRoomFluence` zone over the room's volume on a 0.1 m grid, µW/cm².
- **Breathing zone**: 0.075 to 1.8 m above the floor and more than 0.6 m from the walls, which the drafts attribute to ASHRAE 62.1 (not checked). On the 0.1 m grid it is the cells centred 0.15 to 1.75 m above the floor.
- **Equivalent air changes per hour**: (ventilation + 0.87) × c / (1 − c), where c is the cut in inhaled dose.
- **Perfectly mixed**: the fixtures act as 3.6 × k × (whole-room fluence rate) air changes per hour, k in cm²/mJ and fluence rate in µW/cm². For k = 2.62 that is 9.43 per µW/cm².
- **CADR per fixture**: equivalent air changes × room volume / number of fixtures.
- **Margin**: how much the dose at the brightest point could rise before reaching the limit. A check of 0.763 (printed 0.76) is a margin of 31%.
- **Two different shares.** "Share of the limit" is a person's dose over the limit at the tabulated output. "Share of the dose at the brightest point" is a person's dose over the dose the check assumes. They are equal only at the output that just passes. The supplement's section S5 and Appendix A5 use the second. The mounting table uses the first.

### 5.7 Software

Python 3.14.5 on Windows 11. guv-calcs 0.7.1, numpy 2.4.6, scipy 1.17.1, torch 2.12.0+cu126 on an RTX 3080 Ti laptop GPU. OpenFOAM v2606, a native Windows build run on MS-MPI. No requirements file and no git repository. The floor plans exist only as code plus a seed.

## 6. Results that are in the current draft

The current journal draft is `paper/r13_short.md` (about 2,350 words) with supplement `paper/r12_supplement.md`. On 23 December a checker run traced each number in its abstract, results and tables to a stored result (`logs/r12_numbers.txt`, `results/r12_numbers.json`, `logs/check19_tell.txt`, `logs/effect_tilt_tell.txt`). What did not match is in section 8.1. No script checks r13's typed tables. The numbers below are the draft's, on guv-calcs' own 50 × 50 grid. Section 7.1 has the finer grid.

Its three figures (`paper/fig_r12/`): whole-room fluence rate against aim at each ceiling; equivalent air changes against aim in the three particle rooms; the most exposed person's worst day at the mounting table's rows, one dot per room.

### 6.1 Default aim

Check at rated output, median over the rooms at each ceiling: 22.95, 8.61, 4.45, 2.71, 2.53 times the limit under 2.4, 2.7, 3.0, 3.3, 3.6 m.

Output that passes, median over the rooms: 4.3, 11.4, 22.0, 36.1, 38.8 mW. Under 2.4 and 2.7 m none of the four settings passes. Under 3.0 m and above the highest setting that passes in every room is the lowest, 19.6 mW, and it gives 0.15 to 0.24 µW/cm² averaged over the room.

Under ACGIH the default aim at rated output passes in every room from 3.0 m up (median check 0.51, 0.31, 0.29 of the ACGIH limit), in 32 of 60 rooms under 2.7 m (1.00) and in none under 2.4 m (2.68).

Table A2 has every ceiling and aim.

### 6.2 The mounting table (Table 1 of the draft)

The rule that builds it: for each ceiling and group of rooms, take at each aim the highest of the four settings that passes in every room of the group; then pick the aim that gives the most whole-room fluence rate.

| Ceiling | Aim | Setting | Check at rated output, lowest to highest room | Margin, least favourable room | Whole-room fluence rate, median | Breathing-zone fluence rate, median | Most exposed person: median room, highest room |
|---|---|---|---|---|---|---|---|
| **Up to four fixtures** | | | | | | | |
| 2.4 m | 20° up | 69 mW | 1.11 to 1.13 | 27% | 0.25 µW/cm² | 0.12 | 20%, 41% |
| 2.7 m | 15° up | 98 mW | 0.76 to 0.76 | 31% | 0.43 | 0.19 | 26%, 47% |
| 3.0 m | 5° up | 98 mW | 0.96 to 0.97 | 3% | 0.58 | 0.31 | 35%, 73% |
| 3.3 m | level | 98 mW | 0.81 to 0.94 | 6% | 0.61 | 0.34 | 34%, 76% |
| 3.6 m | level | 98 mW | 0.75 to 0.89 | 12% | 0.67 | 0.34 | 32%, 53% |
| **Five or more fixtures** | | | | | | | |
| 2.4 m | 20° up | 69 mW | 1.12 to 1.26 | 13% | 0.41 | 0.24 | 39%, 54% |
| 2.7 m | 20° up | 98 mW | 0.61 to 0.81 | 24% | 0.52 | 0.24 | 38%, 57% |
| 3.0 m | 15° up | 98 mW | 0.64 to 0.87 | 14% | 0.64 | 0.30 | 45%, 63% |
| 3.3 m | 10° up | 98 mW | 0.62 to 0.92 | 9% | 0.69 | 0.33 | 44%, 68% |
| 3.6 m | 10° up | 98 mW | 0.60 to 0.88 | 14% | 0.76 | 0.32 | 42%, 65% |

The "most exposed person" columns are shares of the limit, worst day in 250. The 73% and 76% are in-patients in a ward on a 12-hour day. The other eight highest figures are office workers at standing desks, whose heads are at the height of the check.

What the table does not show:

- **"Passes in every room" is close to one case.** With up to four fixtures the check is nearly the same number in every room at a ceiling (0.76 to 0.76 under 2.7 m), because it is one fixture's own dose at one mounting height. The rows were chosen on the same rooms they are reported for, and no room was held out.
- **The rows hold for these fixture heights and this spacing.** The fixture is 0.15 m below the ceiling (0.4 m under 3.6 m), one per 15 to 46 m² of floor. Under 2.7 m, 15° up reads 0.76 with the fixture at 2.55 m and 0.67 at 2.60 m. The hand-built office with eight fixtures in 60 m² reads 1.06 at the five-or-more row for 2.7 m.
- **Three rows pass with little to spare**: 3%, 6% and 9% of margin. The next aim up has 37%, 35% and 56% and keeps about 85%, 88% and 80% of the whole-room fluence rate (Table A3).
- **The five-or-more rows rest on few rooms**: six offices at each of 2.4, 2.7 and 3.0 m, 18 rooms at 3.3 and 3.6 m.
- **Ranking is by whole-room fluence rate.** Ranked by the breathing zone's, the best aim is lower in 5 of the 10 groups. I chose whole-room because, in the particle runs at the outputs that pass, equivalent air changes were 76% to 97% of the perfectly mixed figure computed from whole-room fluence rate, and 93% to 179% of the same figure computed from the breathing zone's. On 19 December, before the aim-up work and about an earlier rule for the default aim, Misha had asked for "the most fluence in the breathing zone while staying within icnirp". He has not been asked which he wants here.
- **Under 2.4 m the fixture does not reach rated output at 20° up.** At 25° up it does (section 7.2).

### 6.3 Why the number of fixtures matters

In most rooms with up to four fixtures the dose at the brightest point is one fixture's own. At the table's level-aim rows under 3.3 and 3.6 m some of those rooms read 16% to 19% higher. With five or more, the edges of several beams reach the same place at head height inside one field of view, and the eye zone adds them. In an office of 10.5 × 10.3 m with seven fixtures aimed level under 3.0 m, the check is 1.76 with all on and 1.34 with each alone (Table A4).

Table A4 also shows where the brightest point is, for one fixture in one 5.9 × 6.2 m room. From level upward the eye zone's brightest point is 27° to 34° off the beam axis and 0.9 to 5.8 m from the fixture along the floor, further out as the aim and the ceiling rise. At the largest distances it is at the far wall of that room. At the rows of the mounting table for up to four fixtures it is 1.8 to 2.8 m out. At 15° and 20° up it is 31° to 34° off axis, which is about the half-intensity edge of the beam. The supplement says the result does not rest on the far skirt of the photometric file. For the 15° and 20° rows, five of the ten, the result does depend on how well the file describes the beam at its half-intensity edge.

### 6.4 The check at 1.9 m (in the draft's text, not in its table)

`check19.py` repeats the check at 1.9 and 2.0 m in all 324 rooms. Printout in Appendix B1.

- At the default aim the check is higher at 1.9 m than at 1.8 m by a median 1.62, 1.33, 1.22, 1.16 and 1.15 times under the five ceilings. The other aims are close to that: 1.64 to 1.65 under 2.4 m, 1.33 under 2.7 m, 1.21 to 1.22 under 3.0 m, 1.11 to 1.17 under 3.3 m, 1.10 to 1.16 under 3.6 m.
- If a row must pass at both heights, the rows for up to four fixtures become, among the seven aims that script covers: 2.4 m, 20° up, 39 mW, 0.14 µW/cm²; 2.7 m, 20° up, 98 mW, 0.32; 3.0 m, 10° up, 98 mW, 0.49; 3.3 m, 5° up, 98 mW, 0.54; 3.6 m, level, 98 mW, 0.67 with 1% of margin.
- Under 2.4 m a better row exists outside those seven aims: 25° up at 98 mW passes at both heights with 0.25 µW/cm² (section 7.2).
- The rows for five or more fixtures keep their aim and output from 2.7 m up, with margins of 8%, 4%, 1% and 5% at 1.9 m.
- At the default aim, with 1.9 m included, no setting passes under 3.0 m and below.
- The mounting table's row under 2.7 m (15° up, 98 mW) reads 0.76 at 1.8 m and up to 1.01 at 1.9 m in the 54 generated rooms. The waiting room among the particle rooms reads 0.67 and 0.87.
- One fixture, the 2.7 m row, at 1.8, 1.9, 2.0, 2.1, 2.2 m: 0.76, 1.01, 1.41, 2.11, 3.47 times the limit.

### 6.5 Particle runs (Table 2 of the draft)

Equivalent air changes per hour for SARS-CoV-2 (k = 2.62), with the cut in inhaled dose in brackets. Three values in a cell are office / classroom / waiting room. Printout in Appendix B4.

| Aim | Output per fixture | Check at rated output | Office | Classroom | Waiting room |
|---|---|---|---|---|---|
| Tilt 60, at the output that passes | 13.4 / 12.9 / 12.8 mW | 7.30 / 7.57 / 7.63 | 1.62 (36.1%) | 1.49 (27.8%) | 0.99 (25.6%) |
| Tilt 75, at the output that passes | 22.1 / 21.9 / 21.9 mW | 4.42 / 4.48 / 4.47 | 2.71 (48.6%) | 2.48 (39.1%) | 1.62 (36.1%) |
| Level, at the output that passes | 42.5 / 42.4 / 42.4 mW | 2.31 | 4.11 (58.9%) | 3.70 (48.9%) | 2.35 (45.0%) |
| 15° up, rated | 97.9 mW | 0.67 | 5.19 (64.4%) | 4.54 (54.0%) | 2.84 (49.8%) |
| Tilt 60, rated (does not pass ICNIRP) | 97.9 mW | 7.30 / 7.57 / 7.63 | 12.5 (81%) | 10.6 (73%) | 6.7 (70%) |
| Tilt 75, rated (does not pass) | 97.9 mW | 4.42 / 4.48 / 4.47 | 12.6 | 10.6 | 6.5 |
| Level, rated (does not pass) | 97.9 mW | 2.31 | 9.6 (77%) | 8.2 (68%) | 5.1 (64%) |

- At 15° up the particle-run figure is 89%, 80% and 76% of the perfectly mixed one (office, classroom, waiting room).
- Whole-room fluence rate at 15° up and 98 mW: 0.62, 0.60, 0.40 µW/cm². At Tilt 60 and 98 mW: 1.30, 1.29, 0.91.
- CADR per fixture at 15° up: 210, 193 and 153 m³/h from the unrounded air changes, which is 124, 114 and 90 cfm. The draft says 90 to 125 cfm.
- The "output that passes" in the first three rows is any output, so about 13, 22 and 42 mW. None of those is a setting of the lamp.
- These rooms have their fixtures at 2.60 m and the generated rooms under the same ceiling at 2.55 m. I take that to be why the default aim passes at 13 mW here and 11 mW there. At 15° up the same 5 cm moves the check from 0.76 to 0.67, and a one-lamp calculation at 2.59 m gives 0.68 (section 7.4).
- **Which rows of the mounting table have a particle run.** Only those under 2.7 m, all in hand-built rooms: 15° up at 98 mW with up to four fixtures (this table), and 20° up at 98 mW with five or more (the classroom with eight fixtures in the twice-the-fixtures runs of section 7.3: 6.1 equivalent air changes). There is none at 5° up, none under another ceiling and none in the 324 rooms. For the other rows the pathogen figure is the perfectly mixed estimate in Table A3.

### 6.6 Occupants

- In all 2,268 combinations of room and aim the most exposed person received less than the dose at the brightest point: at most 93% of it (an in-patient in a ward under 3.3 m at level aim, present for nearly all of the 12-hour day).
- At the rows of the mounting table the most exposed person's worst day was at most 76% of the limit. The median room is 20% to 35% for up to four fixtures and 38% to 45% for five or more.
- Appendix A5 gives every ceiling and aim and a breakdown by kind of room, as shares of the dose at the brightest point.

### 6.7 Wall reflection (side check only)

With 7.8% reflectance on every surface the check rose by a median 0.2% at the default aim and 5.6% at 20° up (highest room 27%). One row of the mounting table then fails at the brightest point: 3.0 m, 5° up, 98 mW, in 15 of 54 rooms. No occupant exceeded the limit, and the highest was 82%. In a checker run of nine rooms without people, 20% reflectance raised the check at 20° up by 7% to 19% in eight and by 55% in one small consulting room.

### 6.8 Ozone

By guv-calcs' own method (7.1 ppb/h per µW/cm² of whole-room fluence rate for this spectrum, removed by ventilation and a surface loss of 2.7 per hour): 0.4 to 1.2 ppb added at the rows of the mounting table with 2 air changes per hour. One sentence in the draft.

### 6.9 The cost paragraph

It is in the Discussion of r13, and its working is in the notes at the end of that file (lines 274 to 324).

- 222 nm: four fixtures in the 60 m² office, US$2,000, with no installation cost counted because they plug into a socket. Replaced every 10,000 hours and run day and night, US$1,752 a year, plus about US$82 of electricity at 18 cents per kWh (a price I took from a search summary).
- 254 nm upper-room: at 12 mW of UV-C per m³ the same office needs six louvred fixtures of 0.375 W. Installed cost per fixture is US$1,704 and US$1,742 for a US school (Abboushi et al. 2026) and US$1,558 in an example budget for ten fixtures with shipping, testing and one meter (Stop TB Partnership 2019; the same budget gives US$3,505 for one fixture alone). So about US$10,000. About US$1,500 a year to run, which is my construction from that budget's line items at 25 cents per kWh.
- CADR per 222 nm fixture: section 6.5.
- My reading: lower cost to put in than six installed 254 nm fixtures; US$1,834 against about US$1,500 a year to run, at those two electricity prices; for a quarter to a half of the 10 to 20 equivalent air changes 254 nm is credited with (the office's 5.2 over 10 to 20).
- The count of six can be disputed. At the 15 to 20 mW/m³ of Mphaphlele et al. (2015) it is seven to nine, and the school in Abboushi et al. has one fixture in a 90 m² classroom.
- He said yes to a UK comparison. I found no published UK installed cost.

## 7. Results that are not in any draft

Done after r12 was written, mostly as answers to quick questions from Misha. Appendix B has the printouts for 7.1 and 7.2. The rest are in `logs/`, except the first bullet of 7.6 and all of 7.7, which are only in my working log (not in this repository).

### 7.1 Finer grid for the check (23 December)

On 19 December a checker run said guv-calcs' 50 × 50 points can miss the highest point at 1.8 m by up to 1.22 times for this lamp. Three rows of the mounting table have under 10% of margin, and I had not followed it up. `grid_check.py` repeats the check on a 0.05 m grid in all 324 rooms at all 7 aims (Appendix B2).

- Fine grid over stored check: median 1.002. Above 1.02 in 281 of 2,268, above 1.05 in 81, highest 1.35. The large ratios are at the default aim under 2.4 m (median 1.056, up to 1.23) and at steep upward aims.
- **The mounting table does not change.** Same aim and setting in all ten rows. Two margins move by a point (3.3 m, up to four fixtures: 6% becomes 5%; 2.4 m, five or more: 13% becomes 12%).
- Output that passes at the default aim, median over the rooms: 4.0, 11.2, 21.9, 36.0, 38.6 mW in place of 4.3, 11.4, 22.0, 36.1, 38.8.

### 7.2 Aims of 25° and 30° up

`aim30.py`, all 324 rooms, no people (Appendix B3). Misha's question was about a wall mount turned upside down, which gives 30° up.

- At 30° up the fixture passes at 98 mW in every room (check at most 0.20 with up to four fixtures, 0.37 with five or more). Whole-room fluence rate is 0.12 to 0.20 µW/cm² with up to four fixtures and 0.18 to 0.28 with five or more, which is 20% to 64% of the mounting table's rows.
- On the 1.8 m check no aim above 20° gives more whole-room fluence rate than the mounting table. Under 2.4 m, 25° up at 98 mW ties with 20° up at 69 mW for up to four fixtures (0.25 against 0.25; my log gives its check as 0.52 at 1.8 m and 0.85 at 1.9 m) and is just under it for five or more (0.40 against 0.41; a checker run read the stored results as 0.76 and 0.91).
- Waiting-room particle run at 15°, 20°, 25°, 30° up, all at 98 mW (Appendix B5): cut in inhaled dose 49.8%, 41.9%, 32.4%, 22.3%; equivalent air changes 2.84, 2.07, 1.38, 0.83; CADR per fixture 90, 66, 44, 26 cfm. The office run was stopped a minute in on his word and the classroom run was never started. Neither is pending.

### 7.3 More fixtures

- **Twice the fixtures, particle runs** (`cfd/effect_double.py`, `logs/effect_double_<room>.txt`). Best row at one of the lamp's four settings: waiting room, 2 to 4 fixtures, 2.8 to 5.5 equivalent air changes (15° up, 98 mW); office, 4 to 8, 5.2 to 5.1 (10° up, 39 mW); classroom, 4 to 8, 4.5 to 6.1 (20° up, 98 mW). More fixtures force a higher aim or a lower setting, which I think is why the office gains nothing. Asked whether these runs should go in the paper, he said "nah it seems not super worth it".
- **Dense layouts, no people** (`dense_lamps.py`, `logs/dense_lamps.txt`): at one fixture per 2 m² of floor the whole-room fluence rate is 1.6 to 2.4 µW/cm² (medians of three rooms at four ceilings), and with 7.8% reflection some rows go over the limit.

### 7.4 Fixtures on temporary stands

His question: for emergencies, lamps on stands, "8.5 feet but aimed upward 15 degrees?" `stand_check.py`, one lamp in open floor, check at 1.8 m on a 0.1 m grid (`logs/stand_check.txt`).

- At 8.5 ft (2.59 m): 15° up reads 0.68 of the limit, 20° up 0.36. A stand that droops 5° from 15° up reads 1.14. The answer I gave was 8.5 ft or higher, Tilt 110, full output.
- Pairs, squares and rows of stands read the same as one. Sixteen round a 20 × 15 m hall read 1.03 at 15° up and 0.64 at 20° up.
- Perfectly mixed CADR of one stand in a 20 × 15 m hall at 20° up: 168, 330, 521, 734 cfm under ceilings of 2.7, 3.5, 5.0, 7.5 m. No particle run was made for a hall. In the particle rooms the particle-run figure was 76% to 89% of the perfectly mixed one at 15° up, and 75% at 20° up in the one room run.

### 7.5 Tilting a full-output lamp in place of dimming it

`cfd/tilt_for_dim.py`, the three particle rooms (`logs/tilt_for_dim.txt`). Charts in `paper/fig_r13/tilt_vs_dim_<room>.png`.

- For each dimming step of Tilt 60 there is a full-output tilt with the same eye-zone dose and more equivalent air changes. Medians of the three rooms: 69 mW matches Tilt 80 with 1.3 times the air changes; 39 mW matches Tilt 91 with 1.8 times; 20 mW matches Tilt 100 with 2.6 times.
- Only Tilt 60, 75, 90 and 105 have particle runs (the waiting room also 110, 115, 120). In between, air changes are the computed whole-room fluence rate times a ratio interpolated between the runs.
- **A mistake of mine to know about.** I first matched tilts on the ICNIRP check and called it "eye dose". At Tilt 60 the skin zone sets that check (office: skin 171 mJ/cm², eye 129). The figures above are the corrected eye-zone match, which is also the ACGIH match because ACGIH's eye limit binds at every tilt.

### 7.6 The same output at different aims

- In the three particle rooms, Tilt 105 at 98 mW gives about 42% of the equivalent air changes of Tilt 60 at 98 mW (5.2 against 12.5, 4.5 against 10.6, 2.8 against 6.7). It matches Tilt 60 dimmed to about 40 mW.
- In the 324 rooms, both at rated output, median room (Appendix B3): against the default aim, 15° up has 0.49 times the whole-room fluence rate, 0.18 times the breathing zone's and 0.83 times the fluence rate above 1.8 m.

### 7.7 Portable air purifiers

On 20 December I read three makers' pages, and a research run brought figures from two review sites. Some inputs are weak: one model's wattages are from a forum post, and the electricity price is from a search summary. Per 10,000 hours the lamp costs about US$4 to 6 per cfm of clean air, about twice a purifier at its quiet speed (1.2 to 3 times) and 2.3 to 5 times a purifier at top speed. Misha corrected my first accounting: "purifiers don't wear out in 10,000 hours, but you have to buy and change filters a lot more often than that". Not in the paper.

### 7.8 Small rooms and low ceilings under ACGIH (US)

His question, 22 December: "for small rooms or low ceilings in America, we have been recommending dimmable aero lamps to stay within ACGIH, would upward tilts work better there as well?" `small_acgih.py`, one lamp, ceiling 6 in above it, four rooms from 6 × 8.5 ft to 15 × 20 ft, corner and mid-wall mounts, tilts in 5° steps, check at 1.8 m on a 0.05 m grid against ACGIH (`logs/small_acgih.txt`).

| Lamp height | Published setting at Tilt 60 | Lowest tilt (in 5° steps) that passes at full output | Share of the ACGIH limit there | Whole-room fluence rate × carried-over factor, against the published setting |
|---|---|---|---|---|
| 8 ft 6 in | 98 mW | Tilt 60 | 91% | same |
| 8 ft | 69 mW | Tilt 80 | 95% | 1.21 times (1.15 to 1.31) |
| 7 ft 6 in | 39 mW | Tilt 95 | 72% | 1.44 times (1.35 to 1.63) |
| 7 ft | 20 mW | Tilt 105 | 62% | 2.02 times (1.88 to 2.25) |

- One step lower (Tilt 75, 90, 100) reads 1.13, 1.01 and 1.03.
- At Tilt 60 the calculation agrees with Aerolamp's published height table (8 ft 6 in at full, 8 ft at 70%, 7 ft 6 in at 40%, 7 ft at 20%), except that 7 ft at 20 mW reads 0.97 to 1.03 of the limit and is over in two of the eight cases.
- The check follows lamp height. At Tilt 60, across room sizes and mounts, it is the same to within about 2% from 7 ft 6 in up and within 6% at 7 ft.
- The last column is not a particle result. It is whole-room fluence rate times a factor (0.92 to 0.99: air changes per unit of whole-room fluence rate at that tilt, relative to Tilt 60) carried over from the three particle rooms, which are 40 to 63 m² under 2.7 m. These rooms are 4.7 to 28 m² under 7.5 to 9 ft.
- The gains differ from section 7.5's because the comparison differs: 7.5 matches the eye-zone dose of a dimmed lamp at 2.60 m, and this takes the lowest 5° step that passes at each lamp height.

## 8. What is weak, wrong, unread or untested

### 8.1 Errors and stale statements in the current draft (`paper/r13_short.md`)

In what I take to be their order of importance.

1. **"3.9 million person-days" (line 57).** There are 1,144,275 distinct person-days. The larger number counts each once per ceiling height (section 5.4).
2. **The title says "at rated output".** Under 2.4 m the table has 69 mW. Lines 79 to 80 ("Table 1 gives that aim for each ceiling") are untrue for both 2.4 m rows.
3. **Table 2's 13, 22 and 42 mW are not settings of the lamp**, and the draft itself says no setting passes at the default aim under 2.7 m. "About three times what they added at the default aim" compares 98 mW with an output the lamp cannot be set to.
4. **11 mW in the abstract against 13 mW in Table 2**, both for the default aim under 2.7 m, with no explanation (section 6.5).
5. **"0.15 m below the ceiling" (line 46)** leaves out the 3.2 m cap. Under 3.6 m the fixture is 0.4 m below. This touches 60 rooms and both 3.6 m rows.
6. **"on a vertical plane (eye ...)" (line 53).** Both zones are horizontal planes at 1.8 m. The eye zone reads a vertical surface.
7. **"12 mW of UV-C per cubic metre (Nardell 2021)" (line 177).** I have no record of reading this in Nardell 2021. It first appears in a research run's report. Elsewhere the draft uses 15 to 20 mW/m³ from Mphaphlele 2015.
8. **The school classroom "with a 3.0 m ceiling" (line 183).** My own notes say "ceilings of 10 ft or more". The source PDF was not kept. The text also says the school "paid" about US$1,700 and US$8,500. Those are the source's rounded US$ per ft² times floor area, and the source says the figures came from the fixture maker.
9. **"a better aim may exist under a 2.4 m ceiling" (line 190)** is settled by section 7.2.
10. **"1.2 to 2.0 mW of 222 nm output per cubic metre" (line 158)** is the range of the ten group medians of the mounting table. The three particle rooms named in the same sentence hold 2.4, 2.3 and 1.8 mW/m³.
11. **The supplement's sentence about the "far skirt"** (section 6.3).
12. **The supplement's "Movement as simulated" paragraph** quotes an audit made before the rooms were resized. A later one gives: cashier 86% of the time within 0.5 m of the till, median in-patient 10.4 of 12 hours, ward nurse 6.4 hours in the bay, receptionist leaving the desk 2.0 times an hour. Its office-worker figures come from a separate check whose printout I did not keep.
13. **The supplement's "worst eight hours in a row"** (section S5, in brackets) is a maximum taken separately over people, days and rooms. It may not belong to the person, or the room, named beside it.
14. **The stored figures in `paper/fig_r12/`** were drawn a few minutes before the final numbers file was written. Redraw before using them.
15. Smaller: "4.5 times under 3.0 m" (line 72) is 4.448, printed 4.45 in the supplement. "Three to six times" (line 101) is 3.0 to 6.2 by fixture group, and the supplement's all-room table prints 2.8 at 3.3 and 3.6 m. Line 150 points to supplement S5 for "15 of 54" and "82%", which are in S3. The draft is dated 20 December and its cost paragraph is from the 21st. The repository link is a placeholder.

### 8.2 Mixed bases in the draft

- **Settings against any output.** The mounting table uses the lamp's four settings. Figure 1, the "4, 11, 22, 36 and 39 mW", the "two to four times as much light" and Table 2 allow any output.
- **"Two to four times as much light"** is whole-room, for 2.7 to 3.6 m. Under 2.4 m it is 7.9 at 87 mW, or about 6 at the table's 69 mW.
- **Medians.** "Conformed only at 11 mW" is a median over 60 rooms. "0.15 to 0.24" and "20% to 35%" are ranges of group medians, and the second covers up-to-four-fixture groups only.

### 8.3 Nothing is measured

No reading has been taken with this fixture at any aim.

The nearest thing in the project is a different installation: a dental clinic with sixteen pole-mounted fixtures of another make at 2.9 m (film badges in Welch et al. 2025; the clinic and the authors' model in Welch et al. 2026). I rebuilt the clinic's radiation field from the authors' own model file, without partitions or reflection, using the one fixture orientation of eight that matched their published map. It gives a mean of 0.27 to 0.29 µW/cm² over the chair bays, or 0.37 to 0.41 if scaled to the measured peak, which was 1.41 times the model's. Seventeen film badges worn in the clinic averaged 0.88 µW/cm², which is 2.1 to 3.3 times as much. Where the wearers stood is not recorded, and the gap is unexplained. For air cleaning, the same rebuilt field with k = 6.3 for S. epidermidis gave 7.8 equivalent air changes (11.1 scaled) against 6.5 measured. None of this tests the Aerolamp or the aimed-up result. The model file was sent to Misha privately, whether its author agrees to its use is open, and it is not in `files/`.

Earlier in the project I also compared against the venue badges of Welch et al. (2025), with the fixture inferred, and reproduced a published chamber experiment (Eadie et al. 2022) with the first stand-in air model and a rate constant that had been fitted to the same chamber. The paper uses neither.

### 8.4 Assumptions in the model

- **Occupants.** Every range is assumed. Nothing was fitted to or checked against measured tracks. Against the desk-use survey the simulated office workers lean to long desk days. Every floor plan uses the same day seeds. The worst day is not converged: going from 125 to 250 days raised it by more than 9% in one configuration in ten, and an earlier run found 39% in 250 days against 42% in 1,000.
- **No simulated person stands all day or is taller than 1.8 m.** A checker run found a worker standing 8 hours at the most exposed desk would get 91% to 97% of the dose the check assumes at Tilt 75 to 90 under 2.7 to 3.0 m (62% to 63% as simulated), and that heads at 1.9 m raise the top person 7% to 12%. Neither was run at the mounting table's rows.
- **Wards are 12-hour days** with no night.
- **Skin** is read on an upward-facing surface. A patch turned to the lamp gets 0.92 to 1.45 times as much.
- **One photometric file.** Nothing on unit-to-unit spread, ageing or tolerance on the aim.
- **Air.** Three hand-built rooms, one turbulence model. With a plain ceiling opening in place of the diffuser, the office's cuts at Tilt 60 were 37%, 64% and 84% (at the output that passes, at 39 mW, at rated) against 36%, 63% and 81%. On the one measured benchmark I ran (the IEA Annex 20 room, against velocity profiles from Aalborg University's benchmark spreadsheet; I did not check the specification, Nielsen 1990), standard k-ε on 0.05 m cells was closer and converged, and the RNG model the paper uses, on 0.1 m cells, had not converged after 20,000 iterations. Swapping RNG for standard k-ε in the three rooms moved the cut in inhaled dose by at most 2 points, tested at Tilt 60 only. No mesh test with OpenFOAM for any of the three rooms. Walking people do not disturb the air.
- **Rate constant.** Section 4, item 8. MS2's 0.41 is also from a conference talk.
- **Who emits** is in section 5.5 and in neither draft.

### 8.5 Faults I found during the project

| Fault | Fixed | Do current numbers depend on it |
|---|---|---|
| Eye-zone check built by adding the planes of one-fixture rooms. Too high where the fixtures lighting a point cannot all be in one field of view. Found 19 December | Yes, for everything r12 and r13 use: one Room with every fixture | No. `results/v2/` (not in `files/`) and drafts r9 to r11 still carry it |
| The same fault under ACGIH made earlier pass and fail counts wrong | r13's ACGIH sentence uses guv-calcs' own zones | No |
| Particle step piled particles up at walls (found by a uniform-tracer test, 13 December) | Yes. In the three OpenFOAM fields an even tracer now stays within 0.95 to 1.05, 0.93 to 1.12 and 0.96 to 1.05 of the mean in 0.3 m blocks | No |
| My own GPU flow solver had a wrong viscous term | Yes, and the solver was then dropped for OpenFOAM | No |
| "Margin" described wrongly in r12 | Wording fixed | No number changed |
| "Same eye dose" matched on the wrong zone (section 7.5) | Yes | Not in any draft |
| Windows file names differing only by letter case made a run skip six waiting rooms | Yes | No |

### 8.6 Self-consistency checks that passed

These are the project checking itself.

- The check at 1.8 m recomputed by `check19.py` equals the stored check to one part in a million in all 2,268 combinations.
- The particle runs at four aims reproduce the earlier stored runs at Tilt 60 and full output (81.3%, 73.3%, 70.0%). The twice-the-fixtures runs reproduce the four-aim runs at 15° up (64.41%, 54.00%, 49.76%), and the waiting-room run at 15° to 30° up reproduces 49.76%.
- A checker run recomputed five stored person-days straight from guv-calcs' intensity distribution with no grid: within 0.1% for this lamp.
- The finer grid of section 7.1.

### 8.7 Other objections a referee might raise

From a run briefed to read r13 as a hostile referee, leaving out what is covered above.

1. The margins are thinner than the uncertainties in reflection, lamp output and meter calibration. One paper the project read (Holland et al. 2026) gives radiometer calibration uncertainty at 222 nm as ±26%.
2. "Safety that does not rest on the installer" still needs the ceiling height, the count, the aim, the setting and the mounting height right, and the lamp left where it was aimed. On 11 December, in another conversation about a wall bracket, Misha wrote that an any-angle mount "can be knocked of position or a pull on the cable can change the angle. this has been a problem with our ball head installations".
3. Whether ICNIRP's limit is applied at the highest point at head height in the EU and UK is not shown. The drafts cite two US standards for it. An earlier draft cited Directive 2006/25/EC, Article 4, for the employer's duty to assess exposure, and I read the Directive's Annex I and the GB regulations at source.
4. Two sentences say more than the results: "aimed level or a little above" (2.7 m needs 15°, or 20° with five or more fixtures) and "need neither a design nor a survey" (asserted, not tested).
5. The reference list has no study of far-UVC exposure or efficacy (section 9).

## 9. Sources

### How each source behind the current draft was read

| Source | What the draft rests on it | How it was read |
|---|---|---|
| NIOSH (2009), Publication No. 2009-105 | 254 nm limit and installation requirements | at source, pages viii, ix, 6, 34, 38 to 40. PDF in `paper/sources_r12/` |
| Mphaphlele M et al. (2015), Am J Respir Crit Care Med 192:477-484, doi:10.1164/rccm.201501-0060OC | 254 nm cut TB transmission "about 80%"; 15 to 20 mW/m³ | PubMed abstract only |
| Nardell EA et al. (2008), Public Health Rep 123:52-60, doi:10.1177/003335490812300108 | one eye injury, a bunk bed, 14 shelters | abstract only; "14 shelters" is not in my record of it |
| Nardell EA (2021), Photochem Photobiol 97:493-497, doi:10.1111/php.13421 | 10 to 20 or more equivalent air changes; 12 mW/m³ | abstract only; no record for 12 mW/m³ |
| ICNIRP (2004), Health Phys 87:171-186 | the limit | not read; the value is guv-calcs' |
| ACGIH (2022), TLVs and BEIs | the US limits | not read; the values are guv-calcs' |
| ASHRAE Standard 241 (2023) | limits not exceeded at 1.8 m or below | one clause read by research runs on 12 December; my drafts disagree on the date of its errata |
| ANSI/CAN/UL 8802:2023 | highest reading on a plane at 1.9 m | an earlier draft says clause 8.6 was checked; I have no record of when or how |
| ASHRAE Standard 62.1 (2022) | breathing-zone definition | not checked |
| Signify (2025) datasheet, WL345W; Signify (undated) mounting and user manual | 0.375 W per fixture; design, circuit and survey requirements | supplied by a research run; the product is marked discontinued in the UK |
| Stop TB Partnership (2019), technical information sheet on upper-room GUV | example budget | archived copy |
| Abboushi B et al. (2026), ASHRAE Journal, November, 38-47 | a school's installed cost | read on the page 21 December; PDF not kept |
| OSLUV (2026), guv-calcs 0.7.1, https://github.com/jvbelenky/guv-calcs | fields, limits, rate constants, ozone | used directly |
| LaBolle EM et al. (2000), Water Resour Res 36:651-662 | particle step | not checked against the original |
| Srebric J, Chen Q (2002), HVAC&R Research | diffuser model | title and authors confirmed from the author's copy; volume and pages not |
| Buonanno G, Stabile L, Morawska L (2020), Environ Int 141:105794 | deposition 0.24 and viral decay 0.63 per hour | how it was read is not recorded |
| Kitagawa (conference talk) | k = 2.62 for SARS-CoV-2 | via the guv-calcs table; I found no published source |
| Sources behind the occupants' ranges | time at desks, shifts | not re-checked |

The draft's own reference list is at `paper/r13_short.md` lines 229 to 250. Citations for the other rate constants are in the guv-calcs table.

### Far-UVC literature the earlier drafts used and r13 dropped

Their reference lists are in older drafts that are not in this repository.

- Welch D et al. (2025), doi:10.1111/php.13960. Film badges on occupants read a mean 22% (clinic) and 49% (venue) of the stationary worst case. Full text is on PMC.
- Welch D et al. (2026), J Hosp Infect, doi:10.1016/j.jhin.2025.11.015. Read in full on 12 December. 39.5% fewer airborne bacteria, 6.5 equivalent air changes. Its floor plan and model are what the 2025 badges were compared with in section 8.3.
- First M et al. (2005), doi:10.1080/15459620590952224. Measured occupant exposure under 254 nm upper-room fixtures. Abstract only.
- Duncan MA et al. (2023), doi:10.1111/php.13671. Eye dose 5.8% at one manikin position.
- Buonanno M, Welch D, Shuryak I, Brenner DJ (2020), Sci Rep 10:10285 (229E and OC43 rate constants). Welch D et al. (2022), Viruses 14:684, doi:10.3390/v14040684 (OC43, k = 12.4). Eadie E et al. (2022), chamber study, S. aureus. Link MF et al. (2023), ozone. Zhang and Lai (2022). Park and Rim (2024).
- Holland et al. (2026), Photochem Photobiol 102:1123, doi:10.1111/php.70080: one far-UVC fixture of another make measured in a test room against a lighting simulation.
- ICNIRP (2010); how I read it is not recorded. Directive 2006/25/EC, Annex I read at source. NCRP Report 147 and IEC 62471-6:2022 on time-weighted assessment, read only in summary or preview.
- Ceiling heights by country, read at source: `paper/ceiling_heights_by_country.md`.

On 14 December a PubMed check confirmed that eleven of the journal articles cited up to then exist. It did not confirm what they say.

### Used for costs, not cited

NIOSH and archived CDC pages on upper-room cost (unsourced, removed). Nukit and UV Resources pages on installation cost. Purifier makers' pages (Levoit, Coway, Blueair), RTINGS, HouseFresh. A UK distributor listing for the Philips fixture that now returns 404. What was read on the page and what was seen only in a search summary is recorded in the notes at the end of `paper/r13_short.md` and in my working log (not in this repository).

## 10. Why the drafts read as machine-written

### What Misha said

- Of an essay draft I wrote in his voice (not in this repository): "this doesn't sound like me or like any other person sorry". He did not say what was wrong with it.
- Of r12: "can you rewrite the paper to be shorter and more pleasant to read please".
- Of the sentence that then ended the abstract ("Used this way, far-UVC is a weaker upper-room system than 254 nm, and one that can be installed from a table, without louvres or a meter."): "this is a bad line to end the abstract on". His replacement is in section 2.
- Of a line in one of my replies to him, "It comes from the check, not the physics": "stop talking nonsense claudeslop".
- Of an earlier draft's abstract (16 December): "why are all these ranges?"

Those, with "STOP COINING THINGS" and the request at the top of this document, are his remarks on the writing that I know of.

### My own diagnosis, which he has not seen

Things to look for in `paper/r13_short.md`. You are the same model I am and may have the same habits.

1. The same result restated in nearly the same words: the 76% figure is at lines 15, 88, 139, 143 and 199, and the Conclusion repeats the abstract.
2. One sentence shape, condition first and claim second, in the title, most headings and most of the abstract.
3. Long phrases repeated whole where "it" or "there" would do: "conform" 20 times, "brightest point" 13. This handoff does it too.
4. Discussion paragraphs that open on a short verdict.
5. Every Results sentence carries figures and none says which matter.
6. Ozone, CADR and cost were added one at a time into paragraphs about something else. The cost paragraph is the longest in the paper, and cost is in neither Methods nor Results.
7. "The maker's default" and "the author" beside "we".

In that essay, my guess at what he reacted to: roman-numeral sections, one-sentence paragraphs for effect, rhetorical questions as transitions, staged objections in bold with one-word answers, and "I tested" for work an AI did.

### His preferences on wording that the table in section 2 does not cover

- Medians in place of ranges when the spread is only across rooms.
- No lines built as "X, not Y", and no caveats that restate the premise of the question.
- No em dashes.

## 11. Files

The folder `files/` is laid out as the project is. It also holds every top-level `*.py` and everything in `cfd/`, whether or not it is listed here.

| Path | What it is |
|---|---|
| `paper/r13_short.md` | Current journal draft, with notes before submission at its end |
| `paper/r12_supplement.md` | The supplement. It was written for the longer draft r12, which is not in this repository. r13 is r12 shortened, plus a paragraph on the 1.9 m check and the cost paragraph |
| `paper/r12_supplement_src.md` | The supplement's text before `paper/r12_tables.py` fills in its tables |
| `SOURCES.md`, `paper/ceiling_heights_by_country.md` | Notes on sources |
| `paper/fig_r12/`, `paper/fig_r13/` | Figures 1 to 3; side views of one room at the default aim and at 15° up; charts of tilt against dimming |
| `paper/r12_tables.py`, `paper/r12_figures.py`, `paper/figures.py`, `paper/r13_essay_fig.py` | Build the supplement and the figures. `r12_tables.py` also checks the tables typed into the r12 draft, which is not here, and fails at that step |
| `paper/sources_r12/niosh_2009_105.pdf` | The only source document in the folder |
| `r12_numbers.py` | Prints every number in r12 from stored results; `logs/r12_numbers.txt` is its saved output |
| `rooms2.py`, `people2.py`, `run2.py`, `tilt_people.py`, `up_people.py`, `fields.py`, `scenarios.py`, `agents.py` | Rooms, people, radiation fields and occupant doses |
| `check19.py`, `grid_check.py`, `aim30.py`, `stand_check.py`, `small_acgih.py`, `dense_lamps.py`, `ozone_check.py` | Checks at 1.9 m and on a fine grid; 25° and 30° up; stands; US small rooms; dense layouts; ozone |
| `cfd/effect_tilt.py`, `cfd/effect_batch.py`, `cfd/effect_double.py`, `cfd/effect_aim30.py`, `cfd/tilt_for_dim.py`, `transport.py` and the other `cfd/*.py` | Particle runs and the OpenFOAM case builders |
| `results/v2_tilt/`, `results/v2_up/` | Occupant runs: per room and aim, the check, fluence rates, and each day's most exposed person |
| `results/effect_tilt_*.json`, `effect_double_*.json`, `effect_aim30_waiting.json` | Particle runs, all twelve rate constants |
| `results/check19.json`, `grid_check.json`, `aim30.json`, `stand_check.json`, `small_acgih.json`, `tilt_for_dim.json`, `dense_lamps.json`, `r12_geometry.json`, `ozone_check.json` | The other stored results |
| `logs/` | Printouts of the above |
| `cache/gpuflow_<room>_diff_of.npz`, `cache/fields_*.npz` | The three OpenFOAM air fields and the radiation fields the particle runs read |

To reprint stored results: `py r12_numbers.py`, `py check19.py tell`, `py grid_check.py tell`, `py aim30.py tell`, `py cfd/effect_tilt.py tell`, `py cfd/effect_aim30.py tell`, `py stand_check.py tell`, `py cfd/tilt_for_dim.py tell`, `py small_acgih.py tell`. The same printouts are already in `logs/`. `r12_numbers.py` also rewrites `results/r12_numbers.json` with the same values.

If anything is re-run:

- Without `tell`, `grid_check.py`, `stand_check.py`, `small_acgih.py` and `cfd/tilt_for_dim.py` recompute and overwrite their stored results (minutes on a CPU). `py cfd/effect_tilt.py ROOM` starts a GPU particle run of one to two hours (56, 76 and 115 minutes were logged).
- Some `tell` modes import torch and scipy even though they use no GPU.
- Everything rests on guv-calcs 0.7.1's bundled `aerolamp` file. The limit and the rated power are hard-coded from it in several scripts. A newer library or lamp file changes every number.
- Scripts call `be_gentle.apply()` on import, which sets Windows process priority and core affinity. Paths to OpenFOAM are absolute and Windows-specific. The OpenFOAM case folders are not included.
- Particle runs draw from a CUDA random generator and will not repeat digit for digit on another GPU.
- `py check19.py test` recomputes the check for one room at two aims and prints the stored value beside it. `tilt_people.py check` and `fov2.py check` need `results/v2/`, which is not in the folder. Room keys `v2W00` (ward) and `v2w00` (waiting room) differ only by letter case.
- Not stored anywhere: the radiation-field volumes of the 324 rooms, people's tracks, per-person doses (only each day's most exposed person and summary statistics). All are remade from seeds.
- Adding up the logged run times, the whole chain is roughly 14 hours on the original machine.

## 12. What was tried before and dropped

So you do not redo it, and so you know what else is in the log.

- **Radar control (3 to 4 December).** The project began as: can a lamp with a presence radar run to the ICNIRP limit by dimming when someone is in the bright spot. An ideal tracker held 0.60 to 0.75 µW/cm² room mean against 0.12 to 0.18 at a fixed passing level. It was never in a paper draft.
- **Occupant dose against the check (drafts r1 to r8).** How much of the dose the check assumes do occupants receive. Eleven lamp files. One result of that stage is my finding, and he has not commented on it: at the default aim in corner mounts the output that passes followed beam width more than rated power (13 to 14 mW for beams of 31° to 65°, 23 to 25 mW for 89° to 110°).
- **Rules about time and distance (drafts r9 to r11, 16 to 19 December).** Proposals to change the eight-hour assumption: four or six hours at the brightest point, rules scoped by ceiling height, keep-clear distances, and his own suggestion, "What if we just tell people not to aim a lamp directly at where someone stands all day". Tested in about 13,000 generated configurations. He turned down some outright ("'Ordinary height' is not a standard we can propose") and asked for others to be simplified ("seems complex"). Six hours was his choice for r11 and then failed in tall rooms. None was adopted, and none is in r12 or r13.
- **Aiming up (from 19 December, 12:34).** His question: "What if we tilt Aerolamps at 90 degrees or even aimed upward?" Sections 1 to 7 follow from it.

---

# Appendix A. Tables copied from the supplement

Copied by script from `paper/r12_supplement.md`, which `paper/r12_tables.py` writes from `results/r12_numbers.json`. No wall reflection unless a column says so. Aims: 60° is the default, level is Tilt 90. Where a heading says "eye plane" or "skin plane" it means the eye and skin zones of section 5.3.

## A1. Rooms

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

## A2. Every ceiling height and aim, all rooms at that ceiling, any output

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

The same rooms at rated output, and under ACGIH (copied by script from `logs/r12_numbers.txt`, section A):

| Ceiling | Aim | Rooms | Output that conforms under ICNIRP, mW per fixture (median) | Whole-room fluence rate at rated output, µW/cm² (median) | ACGIH check at rated output, multiple of the ACGIH limit (median) | Rooms that conform under ACGIH at rated output |
|---|---|---|---|---|---|---|
| 2.4 m | 60 (default) | 60 | 4.3 | 0.934 | 2.68 | 0 of 60 |
| 2.4 m | 75 | 60 | 7.0 | 0.930 | 2.23 | 0 of 60 |
| 2.4 m | level | 60 | 13.6 | 0.768 | 1.16 | 0 of 60 |
| 2.4 m | 5 up | 60 | 18.7 | 0.684 | 0.84 | 60 of 60 |
| 2.4 m | 10 up | 60 | 27.9 | 0.586 | 0.56 | 60 of 60 |
| 2.4 m | 15 up | 60 | 46.5 | 0.478 | 0.34 | 60 of 60 |
| 2.4 m | 20 up | 60 | 87.1 | 0.362 | 0.18 | 60 of 60 |
| 2.7 m | 60 (default) | 60 | 11.4 | 0.884 | 1.00 | 32 of 60 |
| 2.7 m | 75 | 60 | 19.2 | 0.879 | 0.82 | 60 of 60 |
| 2.7 m | level | 60 | 37.2 | 0.712 | 0.42 | 60 of 60 |
| 2.7 m | 5 up | 60 | 51.7 | 0.630 | 0.30 | 60 of 60 |
| 2.7 m | 10 up | 60 | 77.4 | 0.535 | 0.20 | 60 of 60 |
| 2.7 m | 15 up | 60 | 97.9 | 0.432 | 0.12 | 60 of 60 |
| 2.7 m | 20 up | 60 | 97.9 | 0.326 | 0.07 | 60 of 60 |
| 3.0 m | 60 (default) | 60 | 22.0 | 0.833 | 0.51 | 60 of 60 |
| 3.0 m | 75 | 60 | 37.6 | 0.832 | 0.42 | 60 of 60 |
| 3.0 m | level | 60 | 72.8 | 0.663 | 0.22 | 60 of 60 |
| 3.0 m | 5 up | 60 | 97.9 | 0.583 | 0.16 | 60 of 60 |
| 3.0 m | 10 up | 60 | 97.9 | 0.491 | 0.10 | 60 of 60 |
| 3.0 m | 15 up | 60 | 97.9 | 0.394 | 0.06 | 60 of 60 |
| 3.0 m | 20 up | 60 | 97.9 | 0.296 | 0.03 | 60 of 60 |
| 3.3 m | 60 (default) | 84 | 36.1 | 0.858 | 0.31 | 84 of 84 |
| 3.3 m | 75 | 84 | 61.9 | 0.835 | 0.25 | 84 of 84 |
| 3.3 m | level | 84 | 97.9 | 0.652 | 0.13 | 84 of 84 |
| 3.3 m | 5 up | 84 | 97.9 | 0.569 | 0.09 | 84 of 84 |
| 3.3 m | 10 up | 84 | 97.9 | 0.476 | 0.06 | 84 of 84 |
| 3.3 m | 15 up | 84 | 97.9 | 0.380 | 0.04 | 84 of 84 |
| 3.3 m | 20 up | 84 | 97.9 | 0.286 | 0.03 | 84 of 84 |
| 3.6 m | 60 (default) | 60 | 38.8 | 0.854 | 0.29 | 60 of 60 |
| 3.6 m | 75 | 60 | 66.6 | 0.892 | 0.24 | 60 of 60 |
| 3.6 m | level | 60 | 97.9 | 0.744 | 0.12 | 60 of 60 |
| 3.6 m | 5 up | 60 | 97.9 | 0.669 | 0.09 | 60 of 60 |
| 3.6 m | 10 up | 60 | 97.9 | 0.586 | 0.06 | 60 of 60 |
| 3.6 m | 15 up | 60 | 97.9 | 0.494 | 0.04 | 60 of 60 |
| 3.6 m | 20 up | 60 | 97.9 | 0.399 | 0.03 | 60 of 60 |

## A3. Every row behind the mounting table, at the lamp's four settings

Bold aim = the row in the mounting table. Rooms with up to four fixtures (54, 54, 54, 66, 42 rooms at the five ceilings):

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

Rooms with five or more fixtures (6, 6, 6, 18, 18 rooms):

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

The last column is the side check with 7.8% reflectance: rooms over the limit at the brightest point at the setting chosen without reflection; then the highest occupant dose in a reflecting room. "Equivalent air changes per hour if well mixed" is for k = 2.62.

## A4. Where the brightest point is

One fixture at the middle of a wall of a 5.9 × 6.2 m room, zones at 1.8 m:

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

Rooms with seven fixtures, every fixture on against each alone:

| Room | Aim | Fixtures | All fixtures on, multiple of the limit | Each fixture alone |
|---|---|---|---|---|
| Office, 10.5 × 10.3 m, 3.0 m ceiling | level | 7 | 1.76 | 1.34 |
| Lobby, 8.8 × 13.0 m, 3.3 m ceiling | level | 7 | 1.44 | 0.81 |
| Office, 10.5 × 10.3 m, 2.7 m ceiling | 10° above level | 7 | 1.61 | 1.26 to 1.27 |

## A5. Occupants

The most exposed person's worst day in 250 as a share of the dose from eight hours at the brightest point. This is not a share of the limit. In brackets, the worst eight hours in a row (section 8.1, item 13).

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

By kind of room, all ceilings (median room, highest room), same basis:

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

Rise in the check with 7.8% reflectance on every surface:

| Aim | Median room | Highest room |
|---|---|---|
| 60° (default) | +0.2% | +1% |
| 75° | +0.9% | +3% |
| level | +2.0% | +5% |
| 5° above level | +2.7% | +8% |
| 10° above level | +3.5% | +18% |
| 15° above level | +4.3% | +22% |
| 20° above level | +5.6% | +27% |

## A6. Particle runs, four of the twelve rate constants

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

# Appendix B. Printouts, verbatim

The scripts' own output, copied by script from `logs/`. "x0.76" means 0.76 times the ICNIRP limit. "passes today" and "today" mean the highest output, at any level, that passes the check.

## B1. Check at 1.9 m (`py check19.py tell`)

```text
Dose at the brightest point, 8 h, every fixture on, no reflection: how much higher on the 1.9 m and 2.0 m planes than on the 1.8 m plane (median over the rooms; lowest to highest)
   ceiling 2.4 m: 60 (default) x1.62 / x3.02; 75 x1.64 / x3.06; level x1.65 / x3.16; 5 up x1.64 / x3.15; 10 up x1.65 / x3.19; 15 up x1.65 / x3.21; 20 up x1.65 / x3.23
   ceiling 2.7 m: 60 (default) x1.33 / x1.83; 75 x1.33 / x1.85; level x1.33 / x1.85; 5 up x1.33 / x1.86; 10 up x1.33 / x1.85; 15 up x1.33 / x1.86; 20 up x1.33 / x1.86
   ceiling 3.0 m: 60 (default) x1.22 / x1.51; 75 x1.22 / x1.52; level x1.22 / x1.52; 5 up x1.22 / x1.52; 10 up x1.22 / x1.52; 15 up x1.22 / x1.53; 20 up x1.21 / x1.49
   ceiling 3.3 m: 60 (default) x1.16 / x1.37; 75 x1.16 / x1.38; level x1.17 / x1.38; 5 up x1.17 / x1.38; 10 up x1.17 / x1.38; 15 up x1.11 / x1.26; 20 up x1.14 / x1.29
   ceiling 3.6 m: 60 (default) x1.15 / x1.34; 75 x1.16 / x1.36; level x1.16 / x1.36; 5 up x1.16 / x1.36; 10 up x1.16 / x1.36; 15 up x1.10 / x1.23; 20 up x1.13 / x1.28

UP TO FOUR FIXTURES. Best row = the aim with the most whole-room fluence rate at a setting that conforms in every room of the group.
   ceiling | checked at 1.8 m only (r12's table): aim, mW per fixture, whole-room uW/cm2, margin, most exposed person | that row on the 1.9 m and 2.0 m planes, multiple of the limit (highest room) || checked at 1.8 and 1.9 m: aim, mW, whole-room, margin, most exposed person, on the 2.0 m plane | whole-room kept
   2.4 m | 20 up   69 mW  0.25   27%   41% | x1.30, x2.56 || 20 up   39 mW  0.14   34%   23%  x1.46 |  57%
          every aim with 1.9 m included: 60 (default) none; 75 none; level none; 5 up none; 10 up none; 15 up 20 mW 0.09; 20 up 39 mW 0.14
   2.7 m | 15 up   98 mW  0.43   31%   47% | x1.01, x1.42 || 20 up   98 mW  0.32   85%   30%  x0.75 |  75%
          every aim with 1.9 m included: 60 (default) none; 75 none; level 20 mW 0.14; 5 up 20 mW 0.12; 10 up 39 mW 0.21; 15 up 69 mW 0.30; 20 up 98 mW 0.32
   3.0 m | 5 up    98 mW  0.58    3%   73% | x1.18, x1.48 || 10 up   98 mW  0.49   26%   53%  x0.99 |  85%
          every aim with 1.9 m included: 60 (default) none; 75 20 mW 0.16; level 39 mW 0.26; 5 up 69 mW 0.40; 10 up 98 mW 0.49; 15 up 98 mW 0.39; 20 up 98 mW 0.29
   3.3 m | level   98 mW  0.61    6%   76% | x1.04, x1.12 || 5 up    98 mW  0.54   28%   59%  x0.81 |  88%
          every aim with 1.9 m included: 60 (default) 20 mW 0.16; 75 39 mW 0.31; level 69 mW 0.43; 5 up 98 mW 0.54; 10 up 98 mW 0.45; 15 up 98 mW 0.36; 20 up 98 mW 0.27
   3.6 m | level   98 mW  0.67   12%   53% | x0.99, x1.07 || level   98 mW  0.67    1%   53%  x1.07 | 100%
          every aim with 1.9 m included: 60 (default) 20 mW 0.15; 75 39 mW 0.32; level 98 mW 0.67; 5 up 98 mW 0.60; 10 up 98 mW 0.53; 15 up 98 mW 0.45; 20 up 98 mW 0.36

FIVE OR MORE FIXTURES. Best row = the aim with the most whole-room fluence rate at a setting that conforms in every room of the group.
   ceiling | checked at 1.8 m only (r12's table): aim, mW per fixture, whole-room uW/cm2, margin, most exposed person | that row on the 1.9 m and 2.0 m planes, multiple of the limit (highest room) || checked at 1.8 and 1.9 m: aim, mW, whole-room, margin, most exposed person, on the 2.0 m plane | whole-room kept
   2.4 m | 20 up   69 mW  0.41   13%   54% | x1.30, x2.54 || 20 up   39 mW  0.23   34%   31%  x1.45 |  57%
          every aim with 1.9 m included: 60 (default) none; 75 none; level none; 5 up none; 10 up none; 15 up 20 mW 0.15; 20 up 39 mW 0.23
   2.7 m | 20 up   98 mW  0.52   24%   57% | x0.92, x1.07 || 20 up   98 mW  0.52    8%   57%  x1.07 | 100%
          every aim with 1.9 m included: 60 (default) none; 75 none; level 20 mW 0.22; 5 up 20 mW 0.20; 10 up 39 mW 0.34; 15 up 69 mW 0.49; 20 up 98 mW 0.52
   3.0 m | 15 up   98 mW  0.64   14%   63% | x0.96, x1.06 || 15 up   98 mW  0.64    4%   63%  x1.06 | 100%
          every aim with 1.9 m included: 60 (default) none; 75 20 mW 0.25; level 39 mW 0.42; 5 up 39 mW 0.37; 10 up 69 mW 0.56; 15 up 98 mW 0.64; 20 up 98 mW 0.48
   3.3 m | 10 up   98 mW  0.69    9%   68% | x0.99, x1.11 || 10 up   98 mW  0.69    1%   68%  x1.11 | 100%
          every aim with 1.9 m included: 60 (default) 20 mW 0.23; 75 39 mW 0.46; level 39 mW 0.37; 5 up 69 mW 0.57; 10 up 98 mW 0.69; 15 up 98 mW 0.55; 20 up 98 mW 0.41
   3.6 m | 10 up   98 mW  0.76   14%   65% | x0.95, x1.05 || 10 up   98 mW  0.76    5%   65%  x1.05 | 100%
          every aim with 1.9 m included: 60 (default) 20 mW 0.21; 75 39 mW 0.45; level 39 mW 0.39; 5 up 69 mW 0.61; 10 up 98 mW 0.76; 15 up 98 mW 0.64; 20 up 98 mW 0.51
```

## B2. Finer grid (`py grid_check.py tell`)

```text
Check at 1.8 m on a 0.05 m grid over the stored check (50 x 50 points; 0.08 to 0.35 m apart on the longer side): median (lowest to highest room)
   ceiling 2.4 m: 60 (default) x1.056 (0.996 to 1.227); 75 x1.020 (0.996 to 1.116); level x1.015 (1.000 to 1.070); 5 up x1.007 (0.999 to 1.038); 10 up x1.005 (1.000 to 1.055); 15 up x1.003 (0.999 to 1.022); 20 up x1.003 (0.999 to 1.023)
   ceiling 2.7 m: 60 (default) x1.015 (0.997 to 1.078); 75 x1.005 (0.999 to 1.037); level x1.003 (0.999 to 1.019); 5 up x1.003 (1.000 to 1.061); 10 up x1.003 (0.999 to 1.060); 15 up x1.001 (1.000 to 1.049); 20 up x1.001 (0.996 to 1.018)
   ceiling 3.0 m: 60 (default) x1.008 (0.998 to 1.051); 75 x1.004 (1.000 to 1.058); level x1.001 (1.000 to 1.061); 5 up x1.001 (1.000 to 1.076); 10 up x1.002 (0.996 to 1.036); 15 up x1.001 (1.000 to 1.141); 20 up x1.001 (0.998 to 1.352)
   ceiling 3.3 m: 60 (default) x1.006 (1.000 to 1.036); 75 x1.003 (0.999 to 1.080); level x1.002 (0.999 to 1.061); 5 up x1.001 (0.997 to 1.026); 10 up x1.001 (0.999 to 1.198); 15 up x1.001 (1.000 to 1.321); 20 up x1.001 (0.997 to 1.328)
   ceiling 3.6 m: 60 (default) x1.008 (0.999 to 1.040); 75 x1.003 (1.000 to 1.082); level x1.001 (1.000 to 1.054); 5 up x1.001 (1.000 to 1.027); 10 up x1.001 (0.999 to 1.243); 15 up x1.001 (0.999 to 1.322); 20 up x1.001 (0.999 to 1.317)
   all 2,268: median x1.0023, highest x1.3518, lowest x0.9957; above x1.02 in 281, above x1.05 in 81

Output that conforms at the default aim, median over the rooms, mW per fixture: stored grid -> fine grid
   2.4 m 4.3 -> 4.0; 2.7 m 11.4 -> 11.2; 3.0 m 22.0 -> 21.9; 3.3 m 36.1 -> 36.0; 3.6 m 38.8 -> 38.6

UP TO FOUR FIXTURES. r12 rule (highest setting that conforms in every room; the aim with the most whole-room fluence rate). stored grid || fine grid: aim, mW, whole-room uW/cm2, margin, highest room x limit
   2.4 m | 20 up    69 mW 0.25 margin  27% || same row on the fine grid: highest room x0.789, setting that conforms  69 mW || best row on the fine grid: 20 up    69 mW 0.25 margin  27%
   2.7 m | 15 up    98 mW 0.43 margin  31% || same row on the fine grid: highest room x0.762, setting that conforms  98 mW || best row on the fine grid: 15 up    98 mW 0.43 margin  31%
   3.0 m | 5 up     98 mW 0.58 margin   3% || same row on the fine grid: highest room x0.969, setting that conforms  98 mW || best row on the fine grid: 5 up     98 mW 0.58 margin   3%
   3.3 m | level    98 mW 0.61 margin   6% || same row on the fine grid: highest room x0.948, setting that conforms  98 mW || best row on the fine grid: level    98 mW 0.61 margin   5%
   3.6 m | level    98 mW 0.67 margin  12% || same row on the fine grid: highest room x0.893, setting that conforms  98 mW || best row on the fine grid: level    98 mW 0.67 margin  12%

FIVE OR MORE FIXTURES. r12 rule (highest setting that conforms in every room; the aim with the most whole-room fluence rate). stored grid || fine grid: aim, mW, whole-room uW/cm2, margin, highest room x limit
   2.4 m | 20 up    69 mW 0.41 margin  13% || same row on the fine grid: highest room x0.894, setting that conforms  69 mW || best row on the fine grid: 20 up    69 mW 0.41 margin  12%
   2.7 m | 20 up    98 mW 0.52 margin  24% || same row on the fine grid: highest room x0.807, setting that conforms  98 mW || best row on the fine grid: 20 up    98 mW 0.52 margin  24%
   3.0 m | 15 up    98 mW 0.64 margin  14% || same row on the fine grid: highest room x0.874, setting that conforms  98 mW || best row on the fine grid: 15 up    98 mW 0.64 margin  14%
   3.3 m | 10 up    98 mW 0.69 margin   9% || same row on the fine grid: highest room x0.915, setting that conforms  98 mW || best row on the fine grid: 10 up    98 mW 0.69 margin   9%
   3.6 m | 10 up    98 mW 0.76 margin  14% || same row on the fine grid: highest room x0.879, setting that conforms  98 mW || best row on the fine grid: 10 up    98 mW 0.76 margin  14%
```

## B3. 25° and 30° above level, no people (`py aim30.py tell`)

```text
2916 configurations (324 rooms x 9 aims). Setting = the highest of 20/39/69/98 mW at which the 1.8 m check conforms in EVERY room of the group.

UP TO FOUR FIXTURES
   ceiling | aim: mW per fixture, whole-room fluence rate uW/cm2 (median room), breathing zone, check at that setting in the highest room
   2.4 m (54 rooms) | best: 20 up 69 mW 0.25 | 30 up: 98 mW, whole room 0.16 (64% of the best row), breathing zone 0.037, check x0.20 at 1.8 m and x0.32 at 1.9 m; at rated output the check is x0.19 to x0.20
          every aim: default (60) none; 75 none; level none; 5 up none; 10 up 20 mW 0.12; 15 up 39 mW 0.19; 20 up 69 mW 0.25; 25 up 98 mW 0.25; 30 up 98 mW 0.16
   2.7 m (54 rooms) | best: 15 up 98 mW 0.43 | 30 up: 98 mW, whole room 0.15 (34% of the best row), breathing zone 0.020, check x0.13 at 1.8 m and x0.15 at 1.9 m; at rated output the check is x0.07 to x0.13
          every aim: default (60) none; 75 none; level 20 mW 0.14; 5 up 39 mW 0.25; 10 up 69 mW 0.37; 15 up 98 mW 0.43; 20 up 98 mW 0.32; 25 up 98 mW 0.23; 30 up 98 mW 0.15
   3.0 m (54 rooms) | best: 5 up 98 mW 0.58 | 30 up: 98 mW, whole room 0.13 (23% of the best row), breathing zone 0.011, check x0.07 at 1.8 m and x0.09 at 1.9 m; at rated output the check is x0.03 to x0.07
          every aim: default (60) 20 mW 0.16; 75 20 mW 0.16; level 69 mW 0.46; 5 up 98 mW 0.58; 10 up 98 mW 0.49; 15 up 98 mW 0.39; 20 up 98 mW 0.29; 25 up 98 mW 0.20; 30 up 98 mW 0.13
   3.3 m (66 rooms) | best: level 98 mW 0.61 | 30 up: 98 mW, whole room 0.12 (20% of the best row), breathing zone 0.009, check x0.04 at 1.8 m and x0.05 at 1.9 m; at rated output the check is x0.01 to x0.04
          every aim: default (60) 20 mW 0.16; 75 39 mW 0.31; level 98 mW 0.61; 5 up 98 mW 0.54; 10 up 98 mW 0.45; 15 up 98 mW 0.36; 20 up 98 mW 0.27; 25 up 98 mW 0.19; 30 up 98 mW 0.12
   3.6 m (42 rooms) | best: level 98 mW 0.67 | 30 up: 98 mW, whole room 0.20 (30% of the best row), breathing zone 0.010, check x0.04 at 1.8 m and x0.04 at 1.9 m; at rated output the check is x0.01 to x0.04
          every aim: default (60) 20 mW 0.15; 75 39 mW 0.32; level 98 mW 0.67; 5 up 98 mW 0.60; 10 up 98 mW 0.53; 15 up 98 mW 0.45; 20 up 98 mW 0.36; 25 up 98 mW 0.27; 30 up 98 mW 0.20

FIVE OR MORE FIXTURES
   ceiling | aim: mW per fixture, whole-room fluence rate uW/cm2 (median room), breathing zone, check at that setting in the highest room
   2.4 m (6 rooms) | best: 20 up 69 mW 0.41 | 30 up: 98 mW, whole room 0.25 (61% of the best row), breathing zone 0.083, check x0.37 at 1.8 m and x0.46 at 1.9 m; at rated output the check is x0.29 to x0.37
          every aim: default (60) none; 75 none; level none; 5 up none; 10 up 20 mW 0.19; 15 up 39 mW 0.30; 20 up 69 mW 0.41; 25 up 98 mW 0.40; 30 up 98 mW 0.25
   2.7 m (6 rooms) | best: 20 up 98 mW 0.52 | 30 up: 98 mW, whole room 0.22 (42% of the best row), breathing zone 0.052, check x0.20 at 1.8 m and x0.24 at 1.9 m; at rated output the check is x0.16 to x0.20
          every aim: default (60) none; 75 none; level 20 mW 0.22; 5 up 39 mW 0.40; 10 up 39 mW 0.34; 15 up 69 mW 0.49; 20 up 98 mW 0.52; 25 up 98 mW 0.36; 30 up 98 mW 0.22
   3.0 m (6 rooms) | best: 15 up 98 mW 0.64 | 30 up: 98 mW, whole room 0.20 (31% of the best row), breathing zone 0.035, check x0.12 at 1.8 m and x0.13 at 1.9 m; at rated output the check is x0.09 to x0.12
          every aim: default (60) 20 mW 0.24; 75 20 mW 0.25; level 39 mW 0.42; 5 up 39 mW 0.37; 10 up 69 mW 0.56; 15 up 98 mW 0.64; 20 up 98 mW 0.48; 25 up 98 mW 0.33; 30 up 98 mW 0.20
   3.3 m (18 rooms) | best: 10 up 98 mW 0.69 | 30 up: 98 mW, whole room 0.18 (26% of the best row), breathing zone 0.024, check x0.08 at 1.8 m and x0.09 at 1.9 m; at rated output the check is x0.05 to x0.08
          every aim: default (60) 20 mW 0.23; 75 39 mW 0.46; level 39 mW 0.37; 5 up 69 mW 0.57; 10 up 98 mW 0.69; 15 up 98 mW 0.55; 20 up 98 mW 0.41; 25 up 98 mW 0.28; 30 up 98 mW 0.18
   3.6 m (18 rooms) | best: 10 up 98 mW 0.76 | 30 up: 98 mW, whole room 0.28 (37% of the best row), breathing zone 0.022, check x0.07 at 1.8 m and x0.08 at 1.9 m; at rated output the check is x0.05 to x0.07
          every aim: default (60) 20 mW 0.21; 75 39 mW 0.45; level 69 mW 0.68; 5 up 69 mW 0.61; 10 up 98 mW 0.76; 15 up 98 mW 0.64; 20 up 98 mW 0.51; 25 up 98 mW 0.39; 30 up 98 mW 0.28

15 up against the default aim, same room, both at rated output: whole-room fluence rate x0.49, breathing zone x0.18, above 1.8 m x0.83 (median room)

25 up against the default aim, same room, both at rated output: whole-room fluence rate x0.26, breathing zone x0.04, above 1.8 m x0.52 (median room)

30 up against the default aim, same room, both at rated output: whole-room fluence rate x0.17, breathing zone x0.02, above 1.8 m x0.35 (median room)
```

## B4. Particle runs at four aims (`py cfd/effect_tilt.py tell`)

```text
office: 20 days, OpenFOAM diffuser air, 2 air changes per hour, Aerolamp 98 mW in the corners, 2.7 m ceiling. No reflection.
   check against the stored run (tilt 60, full output, same days): inhaled cut for SARS-CoV-2 81.3% here, 81.3% stored
   tilt | output      | mW per fixture | fluence rate uW/cm2: whole room, breathing zone, above 1.8 m | inhaled dose cut, mean of days (lowest to highest day): k 0.41, k 2.62, k 8.4, k 20.8 | room-air virus cut, k 2.62 | well-mixed formula, k 2.62 | equivalent air changes per hour, k 2.62: from the run, from the formula
     60 | passes today |  13.4 | 0.179, 0.167, 0.234 |   8% (8-8),  36% (34-38),  65% (61-68),  83% (79-86) |  35% |  37% |  1.6,  1.7
     60 | full output  |  97.9 | 1.304, 1.217, 1.706 |  39% (37-41),  81% (77-84),  94% (91-96),  98% (96-99) |  79% |  81% | 12.5, 12.3
     75 | passes today |  22.1 | 0.297, 0.249, 0.467 |  13% (12-13),  49% (46-50),  76% (72-78),  89% (86-92) |  48% |  49% |  2.7,  2.8
     75 | full output  |  97.9 | 1.316, 1.103, 2.066 |  39% (37-41),  81% (78-84),  94% (91-96),  98% (96-99) |  80% |  81% | 12.6, 12.4
     90 | passes today |  42.5 | 0.456, 0.335, 0.818 |  18% (17-19),  59% (56-60),  82% (79-84),  93% (89-94) |  58% |  60% |  4.1,  4.3
     90 | full output  |  97.9 | 1.051, 0.772, 1.887 |  34% (32-35),  77% (73-79),  92% (88-94),  97% (94-98) |  75% |  78% |  9.6,  9.9
    105 | passes today |  97.9 | 0.620, 0.310, 1.357 |  23% (22-24),  64% (61-67),  85% (80-88),  93% (89-96) |  63% |  67% |  5.2,  5.8
    105 | full output  |  97.9 | 0.620, 0.310, 1.357 |  23% (22-24),  64% (61-67),  85% (80-88),  93% (89-96) |  63% |  67% |  5.2,  5.8

classroom: 20 days, OpenFOAM diffuser air, 3 air changes per hour, Aerolamp 98 mW in the corners, 2.7 m ceiling. No reflection.
   check against the stored run (tilt 60, full output, same days): inhaled cut for SARS-CoV-2 73.3% here, 73.3% stored
   tilt | output      | mW per fixture | fluence rate uW/cm2: whole room, breathing zone, above 1.8 m | inhaled dose cut, mean of days (lowest to highest day): k 0.41, k 2.62, k 8.4, k 20.8 | room-air virus cut, k 2.62 | well-mixed formula, k 2.62 | equivalent air changes per hour, k 2.62: from the run, from the formula
     60 | passes today |  12.9 | 0.171, 0.163, 0.221 |   6% (5-6),  28% (26-30),  55% (51-58),  74% (69-79) |  30% |  29% |  1.5,  1.6
     60 | full output  |  97.9 | 1.294, 1.236, 1.672 |  31% (29-34),  73% (69-78),  89% (85-93),  95% (92-98) |  76% |  76% | 10.6, 12.2
     75 | passes today |  21.9 | 0.290, 0.254, 0.453 |   9% (9-10),  39% (36-42),  66% (61-71),  82% (77-87) |  42% |  41% |  2.5,  2.7
     75 | full output  |  97.9 | 1.301, 1.137, 2.030 |  31% (29-34),  73% (68-78),  89% (84-93),  95% (91-98) |  76% |  76% | 10.6, 12.3
     90 | passes today |  42.4 | 0.446, 0.338, 0.803 |  14% (12-15),  49% (45-53),  74% (68-80),  87% (81-92) |  52% |  52% |  3.7,  4.2
     90 | full output  |  97.9 | 1.031, 0.781, 1.855 |  26% (24-29),  68% (62-73),  86% (80-91),  94% (88-97) |  71% |  72% |  8.2,  9.7
    105 | passes today |  97.9 | 0.601, 0.298, 1.323 |  17% (15-18),  54% (49-59),  77% (71-84),  88% (81-94) |  58% |  59% |  4.5,  5.7
    105 | full output  |  97.9 | 0.601, 0.298, 1.323 |  17% (15-18),  54% (49-59),  77% (71-84),  88% (81-94) |  58% |  59% |  4.5,  5.7

waiting: 10 days, OpenFOAM diffuser air, 2 air changes per hour, Aerolamp 98 mW in the corners, 2.7 m ceiling. No reflection.
   check against the stored run (tilt 60, full output, same days): inhaled cut for SARS-CoV-2 70.0% here, 70.0% stored
   tilt | output      | mW per fixture | fluence rate uW/cm2: whole room, breathing zone, above 1.8 m | inhaled dose cut, mean of days (lowest to highest day): k 0.41, k 2.62, k 8.4, k 20.8 | room-air virus cut, k 2.62 | well-mixed formula, k 2.62 | equivalent air changes per hour, k 2.62: from the run, from the formula
     60 | passes today |  12.8 | 0.119, 0.113, 0.161 |   5% (5-5),  26% (24-26),  51% (49-53),  71% (68-73) |  26% |  28% |  1.0,  1.1
     60 | full output  |  97.9 | 0.906, 0.860, 1.229 |  29% (27-30),  70% (67-72),  87% (84-88),  94% (92-95) |  71% |  75% |  6.7,  8.5
     75 | passes today |  21.9 | 0.199, 0.167, 0.326 |   8% (8-9),  36% (34-37),  63% (60-65),  79% (77-81) |  37% |  40% |  1.6,  1.9
     75 | full output  |  97.9 | 0.889, 0.746, 1.457 |  29% (27-29),  70% (67-71),  86% (84-88),  93% (92-95) |  71% |  75% |  6.5,  8.4
     90 | passes today |  42.4 | 0.300, 0.211, 0.569 |  12% (11-12),  45% (43-46),  70% (68-72),  84% (81-86) |  47% |  50% |  2.3,  2.8
     90 | full output  |  97.9 | 0.693, 0.488, 1.314 |  24% (22-24),  64% (61-66),  83% (80-85),  91% (89-93) |  66% |  69% |  5.1,  6.5
    105 | passes today |  97.9 | 0.399, 0.168, 0.930 |  15% (14-15),  50% (47-51),  73% (70-75),  84% (82-87) |  52% |  57% |  2.8,  3.8
    105 | full output  |  97.9 | 0.399, 0.168, 0.930 |  15% (14-15),  50% (47-51),  73% (70-75),  84% (82-87) |  52% |  57% |  2.8,  3.8
```

## B5. Waiting room at 15° to 30° above level (`py cfd/effect_aim30.py tell`)

```text
waiting: 10 days, 2 lamps, 108 m3, OpenFOAM diffuser air, 2 air changes per hour (deposition 0.87), 2.7 m ceiling. No reflection.
   check against effect_tilt.py (15 up, 98 mW, same days): inhaled cut for SARS-CoV-2 49.76% here, 49.76% stored
   aim   | mW per fixture | check at 1.8 m, 1.9 m at that setting | fluence rate uW/cm2: whole room, breathing zone, above 1.8 m | SARS-CoV-2 (k 2.62): inhaled cut, mean (lowest to highest day); equivalent air changes; cfm per lamp | cut at k 0.41, 8.4, 20.8
   15 up |  97.9 | x0.67, x0.87 | 0.399, 0.168, 0.930 | 49.8% (47-51); 2.84; 90 | 15%, 73%, 84%
   20 up |  97.9 | x0.36, x0.47 | 0.294, 0.090, 0.737 | 41.9% (39-43); 2.07; 66 | 11%, 66%, 80%
   25 up |  97.9 | x0.16, x0.21 | 0.200, 0.041, 0.532 | 32.4% (30-33); 1.38; 44 | 8%, 57%, 73%
   30 up |  97.9 | x0.06, x0.08 | 0.124, 0.017, 0.343 | 22.3% (21-23); 0.83; 26 | 5%, 44%, 62%
```
