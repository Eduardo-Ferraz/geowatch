# Can a weather forecast warn of large power outages 24 to 48 hours ahead?

Only in part, and mainly in the South and Southeast of Brazil: there, a plain wind forecast found 26% of large outage days one day ahead (4% by chance), and only 14% of its alerts were right.

## Question

patrickpassosb asked this in [issue 66](https://github.com/Tokens4Humanity/geowatch/issues/66). Their [first study](https://github.com/patrickpassosb/santo-andre-energy), in Santo André, found a tie between a wind rule and larger models. This test covers 52 other cities, with ANEEL outage records and archived GFS forecasts ([published result](https://github.com/Tokens4Humanity/geowatch/issues/66#issuecomment-8195876436)).

An AI model (Claude Opus 5.6) did the analysis and wrote this. No person has checked it.

A day is large when hours without power per customer pass the level that the city exceeded on 2% of days in 2024. Alert levels were also set on 2024, for about 10 alerts a year per city. The test covers January 2025 to October 2026.

## Experiments

Run `python test.py cities.json daily.csv forecasts.csv` (needs numpy) in the [evidence folder](https://github.com/Eduardo-Ferraz/geowatch/tree/48fe6382c5a2cd8d42bcdd6d6e309296d57d97ba/outage-warning). [Results](https://github.com/Eduardo-Ferraz/geowatch/blob/48fe6382c5a2cd8d42bcdd6d6e309296d57d97ba/outage-warning/output.txt) for all 52 cities, 24 hours ahead (48 in brackets):

| Approach | Large days found | Alerts right | Decision |
| --- | ---: | ---: | --- |
| Highest wind gust of the day | 19% (19%) | 11% (11%) | Keep |
| Total rain of the day | 9% (11%) | 8% (8%) | Drop, but retest in the Northeast (found 16%, wind 7%) |
| Wind, rain and storm energy (logistic regression) | 21% (18%) | 14% (13%) | No clear gain: +1 point found (−2 to +5) |

- **Where wind fails:** in the 19 other cities it found 4% (3% by chance).
- **Worst days:** above five times the level, in the South and Southeast, 24 of 46 had an alert, 16 of them in three stormy weeks. This figure and the regional grouping were looked at after the result: treat both as leads.
- **Cities removed for holes in the ANEEL records:** Manaus, Boa Vista, Poços de Caldas (years without rows), Brasília (3 interruptions a day became 275), Maceió, João Pessoa, Campina Grande and Palmas (electrical sets replaced).
- **Holes that remain:** 17 of the 52 cities lack one or two whole months, counted as no outage. [Without those months](without_empty_months.txt) every figure in the table stays within one point.

## Recommendation

- Use the wind rule, only in the South and Southeast, with a level per city: 31 to 67 km/h in those 33 cities.
- Never show a day without an alert as safe: three in four large outage days there had none.
- Do not retry GFS rain and storm energy on these data. Revisit if new data put the whole interval of the gain above zero.
- Not tested: other weather models, such as ICON.
