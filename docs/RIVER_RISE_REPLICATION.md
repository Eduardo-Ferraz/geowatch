# River rate of rise: the same rule on three more years

[RIVER_RISE.md](RIVER_RISE.md) chose the projection rule on the same download that scored it, and says to expect worse results on new data.
It also says when the projection should go: a new sample in which fewer than half of the episodes are confirmed or fewer than two thirds of the crossings are preceded.
This note tests that on readings from 2023, 2024 and 2025.

## Protocol

This section was committed before any gauge of the main sample was scored.
Two of its series had been downloaded by then, Itaperuna in 2023 to see how the service answers and Passo Carreiro in 2024 during the trial below. Neither was scored.
A later change to it is listed under "Changes to the protocol".

**What was already known.**
A trial scored three yearly series before this protocol existed: Muçum in 2024 and 2025 and Linha José Júlio in 2025.
It confirmed 49 of 114 episodes (43%) and preceded 29 of 43 crossings (67%).
Because of that, those two gauges are kept out of the main sample and reported apart.

**Gauges.**
The candidates are all the gauges in the bundled allowlist that meet these three conditions.

* SACE lists them under Guaíba, Taquari, Caí, Uruguai, Muriaé or Pomba. These are the four basins that hold 78 of the 84 crossings in the first study; Taquari and Caí are part of Guaíba.
* Their SACE report showed at least one official threshold on 2026-12-30.
* The station name on SACE carries an ANA code that exists in ANA's list of telemetric stations.

That gives 71 gauges, listed with their thresholds in [river-rise-gauges.csv](river-rise-gauges.csv).
None was picked or dropped for its score.
A candidate enters the main sample when both of these hold.

* At least 75% of the hours in each of the three years have a level reading.
* In December 2026, at least 95% of the readings that ANA and SACE share are within 1 cm. This shows that both are the same sensor.

The test needs at least five such gauges in at least two basins. Otherwise there is no result.

**Readings.**
They come from ANA's [telemetry service](http://telemetriaws1.ana.gov.br/ServiceANA.asmx), 1 January 2023 to 31 December 2025.
Stamps are read as UTC−3, as the app does. Brazil had no daylight saving time in these years.
Blank levels are left out. Nothing else is removed, because the app would have used the same readings.

**Rule and scores.**
Both are the functions in [river_rise.py](../scripts/river_rise.py), unchanged: a six-hour window, a six-hour horizon, the last-hour conditions and a reader who sees each reading one hour late.
The three years of a gauge are one series.
An event belongs to the year in which it starts.

**Verdict.**
It uses the pooled counts of the main sample against the two limits quoted above, one half and two thirds.
The interval does not change the verdict. It says how firm the verdict is.

**Interval.**
Crossings from one storm are not independent.
Within a region, South (Guaíba and Uruguai) or Southeast (Muriaé and Pomba), events are one storm while no more than 48 hours pass between the end of one and the start of the next, at any gauge.
The 95% interval resamples whole storms 10,000 times and takes the 2.5% and 97.5% points.
Below ten storms no interval is given.
The range of the shares when one gauge is left out is also reported.

**Cuts.**
Threshold (attention, alert, flood), year, basin and gauge.

**Checks that cannot change the verdict.**

* Sensor steps: leave out events with a change of more than 100 cm between two readings within 24 hours of them.
* Sensor drift and datum changes: ANA also publishes what an observer read on the staff gauge at 07:00 and 17:00. Keep only the events in months where the median difference from the telemetry is at most 10 cm, from ten or more readings.
* Time zone: find the shift, from −3 to +3 hours, at which telemetry and staff gauge agree best.
* Today's thresholds on past years: move every threshold 50 cm down and 50 cm up.
* Sample: add the two gauges from the trial, and separately use every candidate whatever its coverage.
* Windows of three and twelve hours, for the third criterion in RIVER_RISE.md.

**Upstream comparison.**
Each gauge is paired with the nearest main-sample gauge upstream on the same river. ANA codes on one river grow downstream.
On 2023, least squares without an intercept fits the rise over the next 1 to 6 hours to two numbers: the six-hour change at the gauge and the six-hour change upstream.
It uses the hourly evaluations where the app would show both changes and at least one is 10 cm or more.
In 2024 and 2025 a projection is shown when the fitted level reaches the next threshold within six hours, and it is scored in the same way as the rule.
The same fit without the upstream change shows how much of any difference comes from fitting alone.
