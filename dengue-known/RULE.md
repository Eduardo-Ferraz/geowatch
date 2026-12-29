# What did a city already know about its dengue cases each week?

Written on December 29, 2026, before counting anything. It answers two open points of [discussion 16](https://github.com/orgs/Tokens4Humanity/discussions/16). PAMF2 found no archive of the numbers as they were first published. igmarinelli asked whether rain and temperature add any warning to the case counts.

Seen before writing this: the public file of the Ministry of Health has the date each record was typed into the system (`DT_DIGITA`). It is filled in 98% to 100% of the records of the six capitals in the 2022 and 2025 files. Nothing else was looked at, except how many records each capital has in those two files.

## Data

- **Cases:** SINAN yearly files `DENGBR`, one record per case, from the copy kept by PySUS. Fields used: city of residence, first symptoms, notification, typing date, final classification. Only counts leave the computer.
- **Weather:** INMET, one station per city, the same as in the heat test: Rio de Janeiro A621, São Paulo A701, Belo Horizonte A521, Brasília A001, Fortaleza A305, Manaus A101.
- **Cities and period:** the six capitals and the 209 weeks of PAMF2's test, 2022 to 2025. Years from 2014 on are used only to learn.
- **Week:** Sunday to Saturday, by the date of first symptoms.
- **Known at the end of a week:** the record had been typed by that Saturday. A record without a typing date is never known early.

## Test 1. How incomplete was the picture?

Share of the final count of a week that had been typed at the end of that week, and 1, 2, 3, 4 and 8 weeks later. Middle value and middle half of the weeks, for weeks with 20 cases or more.

## Test 2. Was the simple guess too kind?

The guess is "four weeks from now will be like this week". Three versions, all compared with the final count:

1. with the final numbers, as PAMF2 did
2. with what was typed at the end of the week
3. with what was typed, divided by the share usually typed at that point. The share comes only from records typed by then, in the 26 weeks that ended 8 weeks before

**Decision:** the test with final numbers was too kind if version 2 has a larger average error than version 1 in at least five of the six cities. The correction works if version 3 has a smaller error than version 2 in at least five.

## Test 3. Does weather add warning?

One straight-line model per city, on the logarithm of the cases, for the count four weeks ahead. It is fitted again for each test year with earlier years only, and only with weeks that ended 26 weeks before that year.

- **Cases only:** the corrected counts of this week, two weeks ago and four weeks ago, and the time of the year (one sine and one cosine)
- **With weather:** the same, plus the average daily high and the total rain of the last four weeks and of the four before them

The error is the average distance between the logarithms, so that one large year does not decide everything. The average error in cases is also reported.

**Decision:** weather helps if the error falls in at least five of the six cities and the 95% range of the difference, with blocks of 13 weeks drawn again 2,000 times, stays below zero for the six together. If not, the first sentence says that weather did not add warning here.

Both models are also compared with version 3 of the simple guess. A model that does not beat it is reported as such.

## Known limits

- The typing date is when the city's system got the record. The state, the ministry and the public saw it later. So this is what a city health office could have known, not what was published.
- The public file may leave out cases that were later discarded. A city saw those too, so the real picture was noisier. The totals will be compared with InfoDengue.
- A record typed again, or moved in bulk from another system, carries a later date. Days with a large share of a city's records will be counted and reported.

Any later change goes in a new commit, with the reason. Rule and code by an AI model (Claude Opus 5.6).
