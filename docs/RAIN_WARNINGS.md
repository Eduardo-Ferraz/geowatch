# Rain warnings and the hour of the disaster

Was the public rain warning of INMET, the National Institute of Meteorology, sent before, during or after the rain disasters with most deaths in Brazil? This note records how the question was answered, what the answer is and what it cannot say.

The short answer covers 21 landslides and flash floods whose hour is known. INMET had sent a rain warning for the town before all 21, orange or red before 15 and red before 13. In the same towns a warning of some level is out on about half of ordinary days, so the first number says little alone. A red one is out on 1.4% of them.

The result is on [a page of its own](https://geowatch.cc/weather-warnings/before-or-after), also [in Portuguese](https://geowatch.cc/br/weather-warnings/before-or-after). [rain-warnings.csv](rain-warnings.csv) has one row for each disaster. No person has checked the hours yet.

## What was compared

* **Disasters.** The 34 rain disasters with most deaths from August 2021 to December 2025 in the [Digital Atlas of Disasters](https://atlasdigital.mdr.gov.br/), file of 6 August 2026. They have 667 deaths. The 25th to the 34th place are tied at 5 deaths, so all are kept.
* **Warnings.** The [copy of INMET's messages by Eduardo-Ferraz](https://github.com/Eduardo-Ferraz/geowatch/tree/abafdfd4600187539cc733176918dae0d465052d/rain-warnings): 17,025 messages from August 2021 to December 2025, with the towns that each one names. Three kinds speak of rain: *Chuvas Intensas*, *Acumulado de Chuva* and *Tempestade*. The one hail warning in the archive is left out.
* **Time zone and cancellations.** The corrections of [discussion 19](https://github.com/orgs/Tokens4Humanity/discussions/19) are applied and were checked again, as described below.

[The rule](experiments/rain-warnings/protocol.md) was written before the hours, the rain and the warnings were read. Only the clock of one computer supports that order. Its author, an AI model, had already read discussion 19, which gives the warning times of four of the disasters. The SHA-256 taken then is `c210f05377a10aee84d841439617513e1d061144d1c92dde7ff612b524799a01`. The copy here adds code marks to the five Portuguese names on line 47, for the language check of this repository, and nothing else. This prints the same SHA-256:

```
sed '47s/`//g' docs/experiments/rain-warnings/protocol.md | shasum -a 256
```

## The hour of a disaster

The hour is always a range, from the earliest to the latest time at which the sources allow the event with most deaths to have happened. "In the afternoon" is 12:00 to 18:00. A range wider than 12 hours does not count as a known hour.

Two readers, both AI models, looked for the hour, each alone and without the warnings. They used official reports, statements of fire brigades and Civil Defense, papers and news of up to 3 days after. Later news does not count.

* Both found an hour in 20 disasters, never more than 1 hour apart. The range covers both readings.
* One reader alone found an hour in 6. The source was read again: 2 were accepted (Araraquara, Veranópolis) and 4 refused (Canoas, Bento Gonçalves, Gramado, Santa Maria). `check_reason` in [rain-disasters.csv](../scripts/rain-disasters.csv) says why. The rule gave this check to the other reader, who had already finished, so the one who joined the readings did it.
* 22 of the 34 have an hour: 21 landslides and flash floods, from 15 spells of rain, and the rock fall of Capitólio. The best source is an official report in 8 of the 21, a statement of the fire brigade or Civil Defense in 7 and news in 6.
* None of the 7 river floods has one. The 2 seasonal floods in the Amazon last for weeks, so the question has no answer there.

The rule stops the study with fewer than 12 landslides and flash floods with an hour, fewer than 8 spells of rain, or readers who disagree in more than one third of the cases. None of these happened.

## Result

A warning counts as **before** only if it was sent before the whole range and was in force at some time in it. **After** means sent up to 24 hours after the range. **None** is everything else, such as a warning that had already ended.

| Level | Before | After | None | 95% interval | By spell of rain | 95% interval | Ordinary days |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Any | 21 of 21 | 0 | 0 | 85 to 100% | 15 of 15 | 80 to 100% | 52% |
| Orange or red | 15 of 21 | 4 | 2 | 50 to 86% | 9 of 15 | 36 to 80% | 20% |
| Red | 13 of 21 | 0 | 8 | 41 to 79% | 7 of 15 | 25 to 70% | 1.4% |

Several towns share one spell of rain, so each spell also counts once, by its disaster with most deaths. The intervals are Wilson's.

**Ordinary days** are the same town and hours, from 15 days before to 15 days after in the other years, more than 3 days from any record with deaths there. The same rule is applied to them. For each town the share is in the table.

* Petrópolis, 15 February 2022, 235 deaths: only yellow was in force, sent 6.6 to 9.6 hours before. Orange was sent the next morning.
* The shortest time between a warning and a disaster was 2.3 to 8.3 hours, in Nova Laranjeiras.
* Capitólio is apart because its record does not link the fall of the rock to rain. Orange was sent 1.8 to 3.8 hours before, red after.

The table has two counts of hours. `hours_before` is from the first warning in force at the disaster, and the page shows it. `hours_before_by_rule` follows the rule, which joins a canceled warning with another sent within 60 minutes and counts from the first one. A town where INMET cancels and sends again every morning gets a long count: in Manaus it is 200 hours against 8.7.

## What could change it

* **Reading of the clock.** `sent` is in UTC but carries the label -03:00, so the script takes 3 hours off. If the label were right, 1 of the 21 would change for any level, 1 for orange or red and 4 for red, all from before to during. With 3 hours less, none changes.
* **Messages without an hour.** Some carry only the day. They take the time of the next numbered message, which cannot be earlier than the true one. The table writes "sent by".
* **One change after the warnings were seen.** By the letter of the rule a warning is in force until its planned end or its cancellation. In Araraquara an orange warning of 09:48 was replaced by a yellow one by 09:59 and still counted as orange 11 hours later. In the [alert format](https://docs.oasis-open.org/emergency/cap/v1.2/CAP-v1.2-os.html) an update takes the place of the message it names, so an update now ends that message. By the letter, orange or red would be before in 16 of 21. Nothing else changes.
* **Kind of disaster.** Both readers found that the deaths of the Roca Sales record came from a landslide on 2 May 2024 and those of Venâncio Aires from the river. The two rows changed group before the warnings were read. With the first groups there would be 20 landslides and flash floods with an hour.
* **Selection.** Large disasters are easier to document. The 12 without an hour can be different.

## How the time zone was shown

The rule asks for at least 20 messages whose time is known in another way. Of 209 messages with an hour that some other clock saw, 22 were already public before the hour on their own label, and none was seen before that hour less 3.

* A news crawler ([Webhose free datasets](https://github.com/Webhose/free-news-datasets)) saw 10 of them between December 2023 and November 2024: 45963, 45965, 46842, 46846, 47376, 48084, 48086, 48914, 48916 and 48917. The tightest is 48916, seen 2 h 41 min before its label.
* The [Internet Archive](https://web.archive.org/web/20240430143616id_/https://apiprevmet3.inmet.gov.br/avisos/ativos) saved 6 on 30 April 2024, at 11:36 in Brasília: 47243, 47244, 47245, 47248, 47249 and 47250.
* INMET's own [feed](https://web.archive.org/web/2024*/https://apiprevmet3.inmet.gov.br/avisos/rss) listed 6 at 11:43 on 3 May 2024: 47286 to 47291. This is INMET's clock. In four copies by Common Crawl it agrees with the crawler to the second.

## Rain as a second look

The rule also asked if the hours of rain could place a disaster in time. In 15 of the 21 the rain of [MERGE](https://ftp.cptec.inpe.br/modelos/tempo/MERGE/GPM/HOURLY/) (CPTEC/INPE), a mix of satellite and gauges, was within 6 hours of the documented hour, and in 11 of the 15 spells. The chance of this by luck is 4 in a million. The rule then allows the rain to place the three landslides and flash floods without an hour, 6 hours wider on each side. They are not in the counts.

| Town | Range from the rain | Any | Orange or red | Red |
| --- | --- | --- | --- | --- |
| Bento Gonçalves | 30 April 2024, 21:00, to 1 May, 17:00 | before | before | during |
| Santa Maria | 30 April 2024, 02:00 to 19:00 | before | before | before |
| Gramado | 29 April 2024, 07:00, to 30 April, 01:00 | before | during | during |

The row of Gramado is wrong. The record is dated 29 April, but the news dates the landslide to 2 May. This is what the rain cannot see, so the page keeps all three without an hour. The ranges of rain are in the input table. The scripts that read the MERGE files are not in this repository.

## What it does not say

* It is about the order of two times. It does not say who received a warning, what people were told or whether anything would have changed.
* It covers INMET only. CEMADEN, the states and the cities send alerts of their own.
* A warning covers a region and a forecast. It does not name the slope that fell.
* Deaths are the number that the town put in the official record, and later counts can differ.
* The hours that a reader found for the *first* deaths were not enough to use. Only Recife had any, and the readers did not agree.

## Run it again

```
python3 scripts/rain_warnings.py
python3 -m unittest discover -s scripts -p 'test_rain_warnings.py'
```

The script needs only Python. It downloads the 6.8 MB archive, checks its SHA-256, prints every number of this note about warnings and writes `docs/rain-warnings.csv`. To correct an hour, change the row in [rain-disasters.csv](../scripts/rain-disasters.csv) with its source and run it again.
