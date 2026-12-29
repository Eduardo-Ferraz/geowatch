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

## Test 4, added on December 29, 2026, at 13:35 Brasília time, before running it

Seen before writing this: the results of tests 1 to 3, in [output.txt](output.txt), and PAMF2's [comment](https://github.com/orgs/Tokens4Humanity/discussions/16#discussioncomment-20876817) and [Geowatch pull request 65](https://github.com/Tokens4Humanity/geowatch/pull/65). That pull request freezes a model called `cases_and_season` and says that its test on past years "is kinder than real use, because it uses today's counts". Test 4 measures how much kinder.

**What runs.** The functions `fit` and `describe` of `scripts/dengue.py`, at commit `cad9425`, without any change. The model is fitted once for each test year, 2022 to 2025, only with the final counts of weeks that were settled when the year began. Then it forecasts the week four weeks ahead for each of the 209 weeks, starting from three versions of the last four weeks:

1. the final numbers, as in the test of the pull request
2. what had been typed by the end of the latest week
3. what had been typed, corrected as in test 2

"Same as this week" is computed from the same three versions. The error is the distance between logarithms, as in the pull request, against the final count.

**Decisions**

- The test with final numbers was too kind if version 3 has a larger average error than version 1, for the model, in at least five of the six cities.
- The advantage of the model over "same as this week" holds in real use if, with version 3, the model has the smaller average error in at least five of the six cities.

**Also reported:** in the weeks when cases at least doubled in four weeks, to 50 or more, how many times the model said so, and how many times it said so and was wrong, with versions 1 and 3.

**Limits.** The counts are the probable cases of the public file. The pull request uses all notified cases from InfoDengue. InfoDengue's own estimate of each past week was not kept anywhere, so version 3 uses the simple correction of test 2. A better estimate would give a smaller error than version 3.

## Changes after publishing

- December 29, 2026, after the results of tests 1 to 3. The rule did not change. The independent review found that **the title promises more than the data can give**. The public file has no discarded cases. A health office also saw the cases that were discarded later, and they are most of what is notified: in 2025 the file holds 6% (Belo Horizonte) to 42% (Brasília) of the cases InfoDengue counts as notified. So "known" in every test means "already typed, among the cases that stayed in the file". [REVIEW.md](REVIEW.md) has the table and the other findings.
