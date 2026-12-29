# Does a wind forecast warn of large power outages one or two days before, in many cities?

Written on December 29, 2026, for [Geowatch issue 66](https://github.com/Tokens4Humanity/geowatch/issues/66), by patrickpassosb. The [first study](https://github.com/patrickpassosb/santo-andre-energy) tested one city, Santo André, and found a tie between a wind rule and larger models. It asks for the same test in more cities. Published before any outage file was opened. What I had read: the first study, its results for Santo André, and its notes on the columns and traps of the files.

## Data

- ANEEL, power interruptions of Brazil's distribution networks, 2024, 2025 and 2026 (to October). Repeated rows are removed, because the first study found every row of 2025 twice.
- ANEEL, list of cities in each electrical set ("conjunto").
- Open-Meteo, archive of real past forecasts, model GFS: wind gusts, rain and storm energy (CAPE), as forecast one day (24 h) and two days (48 h) before. From January 20, 2024.

## Cities

The files up to 2025 have no city, only the electrical set. So a city is the group of sets that ANEEL lists for that city **only**. Cities with at least 50,000 customers in these sets, the 60 largest, at most 5 for each distributor, so that one company does not decide the result. Santo André is not one of the 60. It is computed apart, to compare my numbers with the first study.

## A large outage day

Unplanned interruptions, emergency days included. For each city and day of start: customers hit times hours, divided by the customers of the city. **A day is large if it is above the level that the city passed on 2% of the days of 2024.** 2024 only sets this level and the alert level. The test is on January 2025 to October 2026.

## Rules compared, all with the same number of alerts

Each rule has a level for each city, set with 2024 so that it gives 10 alerts a year, as in the first study.

1. **Wind**: the highest gust forecast for the day.
2. **Rain**: the total rain forecast for the day.
3. **Wind, rain and storm energy together**: one logistic regression for all cities, fitted with 2024 only, each value measured against the city's own year.
4. **Chance**: the same number of alerts on any day.

## What is measured

- Share of large outage days that had an alert (found), and share of alerts followed by a large outage day (right).
- **Main result: found, with 24 hours, for wind against chance, and for the three together against wind.** 48 hours is reported too.
- Storms hit many cities on the same day. So the intervals (95%) draw whole weeks again, for all cities at once, 2,000 times.
- **Wind works** if the interval of its difference to chance is all above zero. **The larger model is better than wind** if the interval of that difference is all above zero.
- By region of Brazil, only to look.

An alert in one year may come more or less often than 10 times, because the level is set in 2024. The real number is reported, and chance uses the same number.

## What it cannot say

The model uses fewer weather sources than the first study: no ICON, no soil moisture. A global forecast does not see small local storms. The hour of start decides the day, so a storm at night counts on the day the power went out. An outage caused by a failure with clear sky cannot be foreseen by weather, and it stays in the count.

## Added on December 29 after opening the outage files, before joining any forecast to them

The files have gaps, so a city is left out when its years cannot be compared:

- interruptions a day in one year are more than 5 times those of another year (Brasília goes from 3 to 275; Manaus and Boa Vista have none from 2025 on; Poços de Caldas has none in 2026);
- the customers of its sets change by more than 1.3 times between years, because sets were replaced (Maceió, João Pessoa, Palmas, Campina Grande).

That leaves 52 cities. The other cities are not replaced. The result with only the cities without rows left out is reported beside it.

2024 has the flood of Porto Alegre. Its level for a large day is therefore high (4.6 hours per customer, the middle city has 0.14).

## Corrections after an independent review

- 17 of the 52 cities have one or two whole months without any row (checks.txt has the list). The test counted them as months without outages. Leaving them out gives the same table.
- Porto Alegre's level for a large day is 1.8 hours per customer in the test, which starts on January 20, 2024. The 4.6 written above used the whole year.
- The worst days ("5 times the level"), the hours without power and the grouping "South and Southeast" against the others were looked at after the first result.
