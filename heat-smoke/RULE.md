# Is it the heat or the smoke? The rule, before the comparison

Written on December 29, 2026 by an AI model (Claude Opus 5.6), for [discussion 18](https://github.com/orgs/Tokens4Humanity/discussions/18). The date of the commit on GitHub is the proof. Any later change goes in a new commit, with the reason.

**What was already known when this was written.** The deaths on hot days in these seven cities were counted before, in [other-cities](../other-cities) and [rio-heat](../rio-heat): about 10.6% more than usual. The air pollution of the hot days had been opened too, without deaths: in most of these cities the hot days have about twice the fine particles of the other days, and about 168 of the 457 hot days with both readings are at or below 15 µg/m³. Deaths had not been compared with pollution.

## Data

- Cities, stations and hot days: the same as before. Manaus, Goiânia, Cuiabá, Campo Grande, Teresina, Porto Alegre and Rio de Janeiro. A hot day is the hottest 3% of the valid days of the station from 2012 to 2025, with the limits already published.
- Fine particles, PM2.5: daily mean of each municipality, from the CAMS global model, prepared by Saldanha and others ([2019 to 2024](https://doi.org/10.5281/zenodo.22046144), [2025](https://doi.org/10.5281/zenodo.22049365), CC BY 4.0). It begins on May 11, 2019. It is a model estimate on a coarse grid, not a monitor in the street.
- Deaths: SIM, residents, all causes, by date of death.
- Days: May 12, 2019 to December 31, 2025, without March 2020 to March 2022.

## Main test

A conditional Poisson model, the usual one for this kind of question. Each day is compared only with days of the same city, year, month and weekday.

- Heat: 1 if today or yesterday was a hot day.
- Smoke: average PM2.5 of today and yesterday, per 10 µg/m³.
- Two fits: heat alone, and heat with smoke.
- 95% range: whole months drawn again at random inside each city, 1,000 times.

**How it decides**

- With smoke in the model, the range of the heat effect is above zero: smoke, as this model estimates it, does not explain the deaths on hot days.
- The range includes zero, and the effect falls by half or more: smoke can explain them, and the reply will say so in its first sentence.
- The range includes zero, and the effect falls by less than half: this period is too short to tell.

## Second test, simple count

The published method (each hot day and the next one, against ordinary days up to 28 days away) in two groups: hot days with PM2.5 at or below 15 µg/m³, the daily guideline of the World Health Organization, and hot days above it. The value is the average of the two days. If heat matters without smoke, the first group must also be above zero.

## Other checks

- Smoke with the logarithm of PM2.5, and smoke in four bands (up to 15, 15 to 35, 35 to 75, above 75), in place of the straight line.
- Without Cuiabá, the city with the heaviest smoke.
- Deaths of people aged 65 or more.
- Before the real deaths, invented deaths with a known answer: only smoke kills, only heat kills, and neither. The method must find each one.
- Every result is reported, whatever it says.

## Known limits

If the pollution estimate is poor, the model removes too little of the smoke, and heat looks stronger than it is. Heat also helps fire and smoke, so the two are hard to separate in the same week. Ozone, humidity and warm nights are not tested. One station and one pollution value stand for a whole city.
