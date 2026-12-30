# Aimed level or upward, a wall-mounted 222 nm far-UVC fixture conforms to the ICNIRP limit at rated output

*Draft r13, 20 December 2026. A shorter rewrite of r12 with the same results. Detail is in the supplement
(`r12_supplement.md`).*

## Abstract

Where the ICNIRP exposure limit applies, a 222 nm far-UVC fixture aimed down into a room has to be dimmed to a
fraction of its output, because the limit is checked at the brightest point at head height. We simulated one
wall-mounted fixture (rated 98 mW) at seven aims in 84 floor plans with ceilings of 2.4 to 3.6 m, and followed every
occupant for 250 days. At its default aim the fixture conformed only at 11 mW under a 2.7 m ceiling. Aimed 15° above
level under that ceiling, 5° above level under 3.0 m, or level under 3.3 m and above, it conformed at its rated 98 mW
in rooms with up to four fixtures, and put two to four times as much light into the room. In three rooms where
airborne particles were tracked, fixtures aimed 15° above level added 2.8 to 5.2 equivalent air changes per hour for
SARS-CoV-2, about three times what they added at the default aim. No simulated occupant received more than 76% of the
limit. Used this way, far-UVC can achieve useful levels of pathogen control while being cost-effective and easy to
install.

## 1. Introduction

The ICNIRP (2004) limit for 222 nm, which applies in the EU and UK, is a daily dose of about 23 mJ/cm². Standards
apply such limits to the room: ASHRAE Standard 241 checks at 1.8 m and below, and UL 8802 takes the highest reading
on a plane 1.9 m above the floor. An installation therefore conforms only if a person could spend eight hours at the
brightest point at head height. A fixture aimed down into the room makes that point bright, and has to be dimmed
until it conforms. (Under the higher ACGIH limits that ASHRAE 241 adopts, the fixture studied here conforms at rated
output at its default aim under ceilings of 3.0 m and above.)

Upper-room germicidal ultraviolet at 254 nm has lived with a stricter limit (6 mJ/cm²) for decades by keeping the
light above people's heads. Louvred fixtures make an intense zone under the ceiling, and the room's air carries
pathogens through it. It works: in a hospital ward it cut tuberculosis transmission to guinea pigs by about 80%
(Mphaphlele et al. 2015). But its safety depends on the installation. NIOSH (2009) asks for a trained professional
to be consulted, for qualified technicians to install the system, and for readings at eye level with a calibrated
meter. In a trial in 14 shelters, the one definite eye injury followed a bunk bed being put where a single bed had
stood (Nardell et al. 2008).

At 222 nm the limit is about four times higher, and the fixture studied here emits a tenth of a watt, so the light
that spills below a fixture aimed upward may already be within the limit. We asked how much output conforms when a
wall-mounted 222 nm fixture is aimed level or upward, how much air disinfection that gives, and what dose the
occupants receive.

## 2. Methods

**Rooms and fixtures.** We generated 84 floor plans of eleven kinds, from offices and classrooms to hospital wards,
shops and restaurants, with floors of 15 to 172 m², and simulated them with ceilings of 2.4 to 3.6 m: 324 rooms
(Supplement S1). Each had one fixture per 15 to 46 m² of floor (median 21 m²), in the corners or at the middle of
walls, 0.15 m below the ceiling. The fixture was the Aerolamp DevKit as described by its photometric file in
guv-calcs 0.7.1 (OSLUV 2026): rated 98 mW of 222 nm output, with settings of 20, 39, 69 and 98 mW.

**Aim.** All fixtures in a room had the same aim, one of seven: the maker's default (60° from straight down), 75°,
level, and 5°, 10°, 15° and 20° above level. Their number and positions did not change with the aim.

**Conforming.** Irradiance was computed with guv-calcs, without wall reflection. As the standards do, we took the
highest irradiance at 1.8 m on a horizontal plane (skin) and on a vertical plane (eye, counting the fixtures within a
120° field of view), with every fixture on, and assumed eight hours there. A room conforms if that dose is within the
ICNIRP limit on both planes.

**Occupants.** Each person's position was simulated every second for 250 days of 9 to 12 hours (3.9 million
person-days), with heads at 1.8 m standing, 1.3 m seated and 1.0 m lying. We report the most exposed person's worst
day as a share of the limit.

**Airborne pathogens.** In three further rooms with 2.7 m ceilings (an office and a classroom with four fixtures and
a waiting room with two, each with a ceiling diffuser supplying 2 to 3 air changes per hour), we tracked airborne
particles through air computed with OpenFOAM. A particle survives with probability exp(−k·dose), with
k = 2.62 cm²/mJ for SARS-CoV-2. Equivalent air changes are the extra ventilation that would cut the occupants'
inhaled dose by as much as the fixtures did (Supplement S6).

## 3. Results

### 3.1 Aimed down, the fixture has to be dimmed

At its default aim and rated output, the dose at the brightest point was a median of 8.6 times the limit under a
2.7 m ceiling and 4.5 times under 3.0 m. The output that conformed was 4, 11, 22, 36 and 39 mW per fixture under
ceilings of 2.4, 2.7, 3.0, 3.3 and 3.6 m. None of the fixture's settings conformed under 2.4 or 2.7 m, and only the
lowest, 20 mW, under 3.0 m and above, where it gave 0.15 to 0.24 µW/cm² averaged over the room.

### 3.2 Aimed level or upward, it conforms at rated output

Raising the aim moves the brightest point at head height away from the fixture and out to the edge of the beam. The
output that conforms rises faster than the light in the room falls (Figure 1), so a room gets the most light at the
lowest aim at which its fixtures can run at rated output. Table 1 gives that aim for each ceiling.

| Ceiling | Aim | Output per fixture | Whole-room fluence rate | Most exposed person, share of the limit |
|---|---|---|---|---|
| **Up to four fixtures** | | | | |
| 2.4 m | 20° above level | 69 mW | 0.25 µW/cm² | 41% |
| 2.7 m | 15° above level | 98 mW | 0.43 µW/cm² | 47% |
| 3.0 m | 5° above level | 98 mW | 0.58 µW/cm² | 73% |
| 3.3 m | level | 98 mW | 0.61 µW/cm² | 76% |
| 3.6 m | level | 98 mW | 0.67 µW/cm² | 53% |
| **Five or more fixtures** | | | | |
| 2.4 m | 20° above level | 69 mW | 0.41 µW/cm² | 54% |
| 2.7 m | 20° above level | 98 mW | 0.52 µW/cm² | 57% |
| 3.0 m | 15° above level | 98 mW | 0.64 µW/cm² | 63% |
| 3.3 m | 10° above level | 98 mW | 0.69 µW/cm² | 68% |
| 3.6 m | 10° above level | 98 mW | 0.76 µW/cm² | 65% |

*Table 1. The aim that put the most light in the room at a setting that conforms in every room of the group, without
wall reflection. Fluence rates are medians. Last column: the highest dose any simulated person received on their
worst day in 250.*

At these aims the fixtures work as an upper-room system: the air above 1.8 m received three to six times the fluence
rate of the breathing zone (0.075 to 1.8 m above the floor and more than 0.6 m from the walls, as in ASHRAE Standard
62.1), against 1.2 to 1.4 times at the default aim.

Under ceilings of 2.7 m and above, rooms with five or more fixtures need the aim 5° to 10° higher, because the edges
of several beams reach the same place at head height. In one office with seven fixtures aimed level, the brightest
point was 1.76 times the limit, against 1.34 times for each fixture alone (Supplement S4).

Three rows of Table 1 conform narrowly: 3.0 m and 3.3 m with up to four fixtures, and 3.3 m with five or more. In
their least favourable room, a rise of less than 10% in the dose at the brightest point would reach the limit. For
each, the next aim up allows a rise of 35% or more and gives up a little of the light (Supplement S3).

The height of the check matters too. UL 8802 reads 10 cm higher, at 1.9 m, and there the dose at the brightest point
is higher at every aim, the default included: by a median of 33% under a 2.7 m ceiling and 22% under 3.0 m. If a room
must conform on both planes, the upper half of Table 1 moves one aim up under 2.7, 3.0 and 3.3 m (to 20°, 10° and 5°
above level, still at 98 mW) and keeps 75%, 85% and 88% of the light. Under 2.4 m the setting drops to 39 mW. The
rows for five or more fixtures keep their aim and output from 2.7 m up. At the default aim no setting then conforms
under ceilings of 3.0 m and below.

### 3.3 Aimed 15° above level, the fixtures added three to five equivalent air changes

| Aim | Output per fixture | Office | Classroom | Waiting room |
|---|---|---|---|---|
| Default, 60° | 13 mW | 1.6 (36%) | 1.5 (28%) | 1.0 (26%) |
| 75° | 22 mW | 2.7 (49%) | 2.5 (39%) | 1.6 (36%) |
| Level | 42 mW | 4.1 (59%) | 3.7 (49%) | 2.3 (45%) |
| 15° above level | 98 mW | 5.2 (64%) | 4.5 (54%) | 2.8 (50%) |

*Table 2. Equivalent air changes per hour for SARS-CoV-2, with the reduction in inhaled dose in brackets, at the
highest output that conforms at each aim. Tracked particles under 2.7 m ceilings; the rooms' ventilation was 2, 3
and 2 air changes per hour.*

Aimed 15° above level, the fixtures added about three times the equivalent air changes they added at the default aim,
and more than the rooms' own ventilation supplied (Table 2, Figure 2). They cut the inhaled dose of SARS-CoV-2 by
half to two thirds. The benefit followed the whole-room fluence rate, and at this aim came to 76% to 89% of what
perfectly mixed air would give. The added ozone at the aims of Table 1 is estimated at 0.4 to 1.2 ppb with 2 air
changes per hour.

### 3.4 No occupant received more than 76% of the limit

In all 2,268 combinations of room and aim, the most exposed occupant received less than the dose at the brightest
point, at most 93% of it. At the aims and outputs of Table 1, the most exposed person's worst day was a median of 20%
to 35% of the limit in rooms with up to four fixtures, and never more than 76% (Figure 3). The highest doses went to
in-patients, who are in the room for most of a 12-hour day, and to office workers at standing desks, whose heads are
at the height where the limit is checked.

These results leave out reflection from walls and ceilings, which is poorly known at 222 nm. With 7.8% reflectance
on every surface, the dose at the brightest point rose by a median of 0.2% at the default aim and 5.6% at 20° above
level. One row of Table 1 then failed: 5° above level under 3.0 m exceeded the limit at the brightest point in 15 of
54 rooms. No occupant exceeded the limit at any row, and the highest dose was 82% of it (Supplement S5).

## 4. Discussion

Under the ICNIRP limit, a wall-mounted 222 nm fixture does the most when it is used as an upper-room system: aimed
just high enough to run at rated output, which under ceilings up to 3.0 m means above level. Most of its light then
passes over the occupants, and the room's air carries pathogens through it.

It is a weak upper-room system. The rooms held 1.2 to 2.0 mW of 222 nm output per cubic metre, about a tenth of the
15 to 20 mW/m³ recommended for 254 nm (Mphaphlele et al. 2015), and the tracked particles gave 2.8 to 5.2 equivalent
air changes per hour where 254 nm systems are credited with 10 to 20 or more (Nardell 2021). That is still more than
the ventilation of the rooms we modelled.

What it offers in return is safety that does not rest on the installer. A 254 nm system is safe only while its
louvres, mounting height and surroundings keep the occupied zone below the limit, which is why NIOSH asks for trained
designers, qualified installers and meter readings. Here the brightest point at head height is within the limit by
the same calculation the standards already use, so an installer needs only the ceiling height, the number of
fixtures, the aim and the output setting, all of which a maker can print in a table. The one condition is that the
aim stays where the table puts it. A mount that cannot be tilted below the tabulated aim keeps the installation
conforming after the installer has left.

It also costs less to put in than a 254 nm system once installation is counted. A 254 nm system has to be designed
for the room, wired by an electrician to its own lockable circuit, and surveyed with a meter at eye height at
handover and after every lamp change (Signify, undated). Published installed costs come to US$1,600 to US$1,700 per
fixture: a US school paid about US$1,700 for the one fixture in a classroom and US$8,500 for the five in its
cafeteria, equipment and labour together (Abboushi et al. 2026), and a tuberculosis programme's example budget puts
ten fixtures at US$15,600 with shipping, installation, acceptance testing and a meter (Stop TB Partnership 2019). At
12 mW of UV-C per cubic metre (Nardell 2021), the 60 m² office needs six louvred fixtures of 0.375 W each (Signify
2025), or about US$10,000 installed. The four 222 nm fixtures in that office cost US$2,000 (US$500 each, rated for
10,000 hours of use; the maker's figures); they plug into a wall socket and need neither a design nor a survey. Run
day and night, the two then cost about the same to keep going: about US$1,500 a year for the six 254 nm fixtures in
the same budget (lamps, cleaning, electricity and meter calibration) and about US$1,800 a year to replace the 222 nm
fixtures every 10,000 hours. The 254 nm system is credited with two to four times the equivalent air changes, and
under a higher ceiling it can need far fewer fixtures: the school's 90 m² classroom, with a 3.0 m ceiling, has one.
In the three rooms where particles were tracked, each 222 nm fixture had a clean air delivery rate (CADR) for
SARS-CoV-2 of 90 to 125 cfm (150 to 210 m³/h).

Such a table belongs to one fixture and one mounting height, and each maker would have to compute its own. Where a
row has little to spare, pale surfaces could take the brightest point over the limit, and the next aim up should be
used. Like all upper-room systems, this one relies on air movement. We simulated one kind of fixture and no aim above
20°, so a better aim may exist under a 2.4 m ceiling. Particles were tracked in three rooms with one ventilation
layout, published rate constants for the same organism differ severalfold, and nothing here has been checked against
measurement. Readings in real rooms at the aims of Table 1 are the most useful next step.

## 5. Conclusion

Where the ICNIRP limit applies, a wall-mounted 222 nm fixture aimed down into the room can use only a fraction of its
output. Aimed level or a little above, the fixture studied here conformed at its rated 98 mW, put two to four times
as much light into the room, and added three to five equivalent air changes per hour for SARS-CoV-2, with no
simulated occupant above 76% of the limit. Used this way, far-UVC can achieve useful levels of pathogen control while
being cost-effective and easy to install.

## Declarations

The author founded Aerolamp, which sells the fixture studied and would benefit if it were installed as described. The
simulations, code and text were produced with an AI assistant (Claude, Anthropic). Code and data: [repository].

## Figures

![Whole-room fluence rate against aim, by ceiling height](fig_r12/fig1_aim.png)

*Figure 1. Whole-room fluence rate against aim at each ceiling height, median over the rooms. Solid line: at the
highest output that conforms. Dashed line: at rated output, which conforms only from the aim where the two lines
meet. Circled: the best aim, with the output per fixture that conforms there (any output, so 87 mW under 2.4 m where
Table 1 has the 69 mW setting).*

![Equivalent air changes against aim in three rooms](fig_r12/fig2_pathogen.png)

*Figure 2. Equivalent air changes per hour for SARS-CoV-2 against aim in the three rooms where particles were
tracked. Solid line: fixtures at the highest output that conforms. Dashed line: fixtures at rated output, which
conforms only at 15° above level. Horizontal line: the room's ventilation.*

![Most exposed person's dose at the aims and outputs of Table 1](fig_r12/fig3_occupants.png)

*Figure 3. The most exposed person's worst day in 250 as a percentage of the ICNIRP limit, at the aims and outputs
of Table 1. One dot per room (324).*

## References

- Abboushi B, McNulty M, Holland V, Rodriguez-Feo Bermudez E, Arnold G, Clark M, Arvelo I (2026). Assessing
  germicidal ultraviolet systems. ASHRAE Journal, November 2026, 38-47.
- ACGIH (2022). TLVs and BEIs. Cincinnati: ACGIH.
- ANSI/CAN/UL 8802:2023. Ultraviolet (UV) Germicidal Equipment and Systems.
- ASHRAE (2022). Standard 62.1, Ventilation and acceptable indoor air quality.
- ASHRAE (2023). Standard 241, Control of infectious aerosols, with errata of 1 July 2024.
- ICNIRP (2004). Guidelines on limits of exposure to ultraviolet radiation. Health Phys 87:171-186.
- Mphaphlele M et al. (2015). Institutional tuberculosis transmission: controlled trial of upper room ultraviolet air
  disinfection: a basis for new dosing guidelines. Am J Respir Crit Care Med 192:477-484.
  doi:10.1164/rccm.201501-0060OC
- Nardell EA et al. (2008). Safety of upper-room ultraviolet germicidal air disinfection for room occupants: results
  from the Tuberculosis Ultraviolet Shelter Study. Public Health Rep 123:52-60. doi:10.1177/003335490812300108
- Nardell EA (2021). Air disinfection for airborne infection control with a focus on COVID-19: why germicidal UV is
  essential. Photochem Photobiol 97:493-497. doi:10.1111/php.13421
- NIOSH (2009). Environmental control for tuberculosis: basic upper-room ultraviolet germicidal irradiation
  guidelines for healthcare settings. DHHS (NIOSH) Publication No. 2009-105.
- OSLUV (2026). guv-calcs 0.7.1.
- Signify (2025). Philips UV-C disinfection upper air wall mounted, WL345W 1xTUV T5 25W HFS. Product datasheet,
  12 December 2025.
- Signify (undated). UV-C disinfection upper air wall mounted: mounting and user manual.
- Stop TB Partnership, End TB Transmission Initiative (2019). Disinfecting room air with upper-room (UR) germicidal UV
  (GUV) systems. Technical information sheet.

---

## Notes before submission (not part of the paper)

- **What changed from r12** (his word, 20 December 16:21: shorter and more pleasant to read). Same results, same
  figures, same supplement. Table 1 keeps five of r12's eight columns (the default aim's setting, the perfectly mixed
  air changes and the margin are now in the text or the supplement). Table 2 is one row per aim. r12's sections 3.3
  (many fixtures) and 3.6 (reflection) are folded into 3.2 and 3.4. The Methods lose the room-by-room ceiling list
  and the 3.2 m cap on fixture height, both of which are in the supplement (S1); the breathing-zone definition moved
  to where it is used, in 3.2.
- **Length:** about 1,950 words of prose to the end of the conclusion, against 2,950 for r12 by the same count.
- **Every number** is one that r12 states, except the paragraph on the 1.9 m plane in 3.2, which is new (20 December
  17:48, `check19.py`, printed by `py check19.py tell`; its 1.8 m column reproduces Table 1 row for row). r12's
  numbers are printed by `r12_numbers.py`. r12's notes before submission still apply and are not repeated here.
- **Table 1 is still the 1.8 m check.** Checked at 1.9 m as well, the rows for up to four fixtures would be: 2.4 m,
  20° above level, 39 mW, 0.14 µW/cm²; 2.7 m, 20° above level, 98 mW, 0.32; 3.0 m, 10° above level, 98 mW, 0.49;
  3.3 m, 5° above level, 98 mW, 0.54; 3.6 m, level, 98 mW, 0.67 (1% from the limit). The particle runs tested 15°
  above level under 2.7 m, which is the 1.8 m row. Which check the table should use is his call.
- **"Margin"** was mis-described in r12 as how far the dose is below the limit. It is how much the dose could rise
  before reaching the limit (a dose of 0.76 times the limit prints as 31%). Wording corrected in r12, the supplement
  and here on 20 December; no number changed.
- **Not added:** the twice-the-lamps particle runs of 20 December (`cfd/effect_double.py`), on his word.
- **Cost paragraph in the Discussion (20 December, his words: US$500 a lamp, 10,000 hours, use CADR, compare with an
  upper-room install in the UK).** Sources and their weak points:
  - CADR per fixture = Table 2's row for 15° above level x room volume / fixtures (office 5.2 x 162 / 4 = 211 m³/h;
    classroom 4.5 x 170.1 / 4 = 191; waiting room 2.8 x 108 / 2 = 151).
  - Six 254 nm fixtures = 162 m³ x 12 mW/m³ / 375 mW. At Mphaphlele's 15 to 20 mW/m³ it is seven to nine.
  - **Installation is now counted (21 December, his word: leaving it out is a big issue).** Installed costs read on
    the page on 21 December:
    - Abboushi et al. 2026 (ASHRAE Journal, November, Table 4; "equipment and labor", from the fixture maker): a US
      elementary school with mercury-lamp upper-room fixtures, US$1.8 per ft² in a 968 ft² classroom with one fixture
      (US$1,742) and US$3.2 per ft² in a 2,662 ft² cafeteria with five (US$8,518, so US$1,704 each). Both rooms have
      ceilings of 10 ft or more. The same table gives US$0.2 to US$2.6 per cfm for the school depending on the
      organism assumed, US$3.2 to US$5.3 per cfm (HCoV-OC43) for an office with LED upper-room and 222 nm fixtures,
      and US$1.4 per cfm as the first cost of 36 consumer air purifiers. Ours is US$4.0 to US$5.6 per cfm.
    - Stop TB Partnership 2019, Table 1 (an example budget, read in an archived copy): fixture US$1,000, shipping
      20%, fans US$30, layout design US$0, installation 20% of the fixture price (range 10 to 40%), acceptance
      testing 7.5%, one meter US$2,000. Total initial cost US$3,505 for one fixture, US$15,575 for ten, US$62,500
      for fifty. Yearly: maintenance US$100 a fixture, electricity US$66 (30 W, day and night, US$0.25/kWh), meter
      calibration US$500. For six fixtures that is US$600 + US$396 + US$500 = US$1,496 a year.
    - **NIOSH's US$3.30 per ft² is not in the paper (his word, 21 December: the page has no source).** The page
      (published 9 October 2024, reviewed 3 October 2024, "updated" 28 October 2026) cites nothing. Archived copies
      of the CDC page it came from show the figure changing with no source at any step: "$1500 (approximately)"
      for adding upper-room UV (15 December 2020), "$1500 to $2500" (23 March 2021), "< $1500 (approx. per
      fixture)" with "typical classroom requires 2-3 fixtures" (12 May 2023), then "roughly $3.30 per sq-ft"
      (NIOSH page, November 2024). Two fixtures at US$1,500 over a 900 ft² classroom is US$3.33 per ft², which is
      probably where it comes from (my inference). So its price per fixture agrees with the two sourced figures
      and only its fixture count is lower. CDC's archived fact sheet (US$1,500 to US$2,500 for a 500 ft² room with
      two to three fixtures) is equally unsourced.
    - A US seller of far-UVC lamps (Nukit) puts fixtures at US$1,000 to US$2,000 "and at least that much" for
      professional installation; a 254 nm maker's guide (UV Resources) says US$4.00 to US$4.50 per ft² installed.
  - **The fixture count is what a referee can dispute**, since the price per fixture agrees across sources. Six is
    the count for louvred 0.375 W fixtures under 2.7 m at 12 mW/m³ (seven to nine at Mphaphlele's 15 to 20). The
    school has one fixture in a 90 m² classroom under a 10 ft ceiling, and by floor area its cost (US$1.8 to
    US$3.2 per ft²) would put the 60 m² office at US$1,200 to US$2,100. The paragraph says so in its last sentence
    but one.
  - 222 nm fixtures per year, run day and night: US$2,000 x 8,760 / 10,000 = US$1,752, plus 456 kWh (US$82 at
    18¢/kWh). At 50 hours a week the same lamps cost about US$520 a year, if they are switched off when the room is
    empty; the paragraph does not say this.
  - **UK:** still no published installed cost (three more searches on 21 December). The only UK price is the
    Philips WL345W at about £1,560 before VAT, from a distributor's listing (Dakro) that survives only in a search
    index (page 404 on 20 December; Signify's UK site marks the fixture discontinued). Six of them are £9,360; with
    Stop TB's 27.5% for installation and testing that is about £12,000 (US$15,000 at £1 = US$1.2775, x-rates.com,
    21 December). US list prices: Hygeaire LIND24-EVO US$919; others US$1,100 to 1,510. The UK figures were taken
    out of the paragraph on 21 December because the installed US figures are stronger. Get a UK distributor's quote
    before submission if the paper should carry a UK price.
  - **"Cost-effective" in the abstract and Conclusion is his wording.** What the figures show for the office: to put
    in, US$2,000 against about US$10,000, which is US$385 per equivalent air change against US$500 to US$1,000 (254
    nm credited with 10 to 20). To keep going day and night, about the same per year, so 254 nm costs a quarter to a
    half as much per air change. Over 15 years of continuous running the totals are about US$27,500 (222 nm) and
    US$32,400 (254 nm). Against a high-ceilinged room served by one or two 254 nm fixtures, and against portable air
    purifiers (about twice the cost per cfm at their quiet speed; README, 20 December 21:36), the 222 nm fixtures
    are not the cheaper choice.
