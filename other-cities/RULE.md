# Does the Rio heat result hold in other Brazilian capitals? The rule, before the data

Written on December 29, 2026 by an AI model (Claude Opus 5.6), for [discussion 18](https://github.com/orgs/Tokens4Humanity/discussions/18). When this file was published, no temperature or death record of any city other than Rio de Janeiro had been opened for this question. The date of the commit on GitHub is the proof. Any later change goes in a new commit, with the reason.

## Which cities

Every state capital, except Rio de Janeiro, where one INMET automatic station meets both conditions from 2012 to 2025:

- a valid temperature on at least 300 days in at least 10 of the 14 years. A valid day has 20 hourly readings or more, by local time;
- 38 °C or more on at least 30 days. The second reply in the thread asked for "another city with days this hot".

If a capital has more than one station, use the one with the most valid days. The choice uses temperature only. No city enters or leaves after its deaths are opened.

## What is measured

- Deaths: SIM, by date of death, residents of the city, all causes. 2012 to 2025, without March 2020 to March 2022.
- Hot day, main test: the hottest 3% of the valid days of that station. In Rio, 38 °C at Vila Militar is about 3% of the days.
- Hot day, second test: 38 °C or more, the same number for every city.
- Usual: the average of the ordinary days up to 28 days before and after, at least 20 of them. Hot days, the three days after each one and days with no valid temperature are left out.
- Result: deaths on each hot day and the next one, together, compared with the usual. These are the rules of the second reply in the thread.
- 95% range: heat waves drawn again at random, 2,000 times. Hot days at most 3 days apart are one wave.
- All cities together: total deaths over total usual, with waves drawn again inside each city. Also the plain average of the cities, so that a large city does not decide alone.

## What each result would mean

- The range of all cities together is above zero, and most cities are above zero: the Rio result is not only about Rio.
- The range of all cities together includes zero: the Rio result does not carry over with this test, and the reply will say so in its first sentence.
- One city with a range that includes zero shows nothing alone. Small cities have few deaths a day.

## Checks

- The same calculation on Rio must give the published +10.8% (38 °C, with November 2023) before any other city is opened.
- The same dates in other years, when it was not hot, must give about zero in each city.
- People aged 65 or more, and without November 2023, as secondary results. They do not change the conclusion.
- Every city that meets the conditions is reported, whatever its result.

## Known limits

One station is not the city. Air pollution, humidity and warm nights are not tested. Same sources and same family of AI model as the Rio counts.

## Changes after publishing

- December 29, 2026, before any temperature was compared and before any death record of these cities was opened. The first reading looked for stations by the name of the city. Older INMET files give some stations only the name of the neighborhood, such as Pampulha, in Belo Horizonte, so those years would have been left out. A station found once by name is now followed by its code in every year.
- December 29, 2026, still before opening those death records, but after reading PAMF2's test of 13 other capitals, posted in discussion 18 at 12:33. This rule was public at 12:18, before that post. The main test and the decision stay as they were. Two things were added. The output now says how many hot days each city loses for lack of ordinary days around them. And there is one extra test with the usual days taken from 60 days on each side, because PAMF2 found that 28 days drop half of the hot days in cities with long hot seasons. If the two tests disagree, both are reported, the main one first.
- December 29, 2026, after the results. Nothing in the rule or in the code changed. The independent review found two choices that the code makes and this file did not say. Both come from the script of the Rio count, `rio-heat/heat_summers.py`. An ordinary day must also have valid temperatures on the three days before it. And the second day of each pair has its own usual, which also needs 20 ordinary days. [REVIEW.md](REVIEW.md) says how much they matter.
