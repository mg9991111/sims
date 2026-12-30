# Sources for the classroom simulations (compiled 2026-12-10)

## Lamp light and exposure limits
1. **guv-calcs** 0.7.1, OSLUV (V. Belenky), MIT licence. https://github.com/jvbelenky/guv-calcs
   Lamp fluence fields, the Aerolamp photometry (`lamp_data/aerolamp.ies` + spectrum `aerolamp.csv`, 97.9 mW),
   the 8 h limits for that spectrum, and the k table below (`data/UVC Inactivation Constants.csv`).
2. **ICNIRP** (2004). Guidelines on limits of exposure to ultraviolet radiation of wavelengths between 180 nm and
   400 nm (incoherent optical radiation). *Health Physics* 87(2):171-186. (23.4 mJ/cm2 per 8 h, computed by guv-calcs)
3. **ACGIH** Threshold Limit Values for ultraviolet radiation (as built into guv-calcs: 424 mJ/cm2 skin, 146 eye).

## How fast 222 nm kills airborne virus (k)
4. **Kitagawa H.** SARS-CoV-2 aerosol, k = 2.62 cm2/mJ. Talk at the 1st International Congress on Far-UVC Science
   and Technology (conference talk, not a paper; via the guv-calcs table).
5. **OSLUV Illuminate** default coronavirus value, k = 8.4 cm2/mJ. https://illuminate.osluv.org
6. **Welch D, Buonanno M, Buchan AG, et al.** (2022). Inactivation rates for airborne human coronavirus by low doses
   of 222 nm far-UVC radiation. *Viruses* 14(4):684. doi:10.3390/v14040684. (HCoV-OC43, k = 12.4)

## Virus shedding (quanta per hour)
7. **Mikszewski A, Stabile L, Buonanno G, Morawska L** (2022). The airborne contagiousness of respiratory viruses:
   a comparative analysis and implications for mitigation. *Geoscience Frontiers* 13(6):101285.
   doi:10.1016/j.gsf.2021.101285. Table 2, SARS-CoV-2 original strain medians: 46 (light activity, speaking
   loudly; the classroom teacher), 2.7 (standing, speaking), 0.55 (resting, oral breathing).
8. **Miller SL, Nazaroff WW, Jimenez JL, et al.** (2021). Transmission of SARS-CoV-2 by inhalation of respiratory
   aerosol in the Skagit Valley Chorale superspreading event. *Indoor Air* 31(2):314-323. doi:10.1111/ina.12751.
   (970 quanta/h, choir row of the events table)

## Removal and dose-response
9. **Buonanno G, Stabile L, Morawska L** (2020). Estimation of airborne viral emission: quanta emission rate of
   SARS-CoV-2 for infection risk assessment. *Environment International* 141:105794.
   doi:10.1016/j.envint.2020.105794. (deposition 0.24 /h + viral decay 0.63 /h)
10. **Riley EC, Murphy G, Riley RL** (1978). Airborne spread of measles in a suburban elementary school.
    *American Journal of Epidemiology* 107(5):421-432. doi:10.1093/oxfordjournals.aje.a112560.
    (Wells-Riley model: chance of infection = 1 - exp(-quanta inhaled))

## Our own assumptions (no source)
- Room 7 x 4.3 x 3.0 m, read off the drawing with the door as the scale; 13 pupils as drawn.
- 3 air changes per hour; breathing 0.5 m3/h; lamps 0.1 m below the ceiling, full output, TILT 60 at the opposite corner.
- Airflow: rising warm air over each seat (0.15 m/s) plus random mixing (eddy diffusivity 0.02 m2/s; 0.005 and
  0.08 also run). Inhaled air sampled from a 0.4 m sphere at the mouth. Walls reflect no UV.
