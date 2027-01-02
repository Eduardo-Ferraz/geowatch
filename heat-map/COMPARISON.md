# The two counts, side by side

January 1, 2027. This compares [our count](RESULTS.md) with the one of tupizz in [pull request 93](https://github.com/Tokens4Humanity/geowatch/pull/93), at commit `c52aa71`. The limits were [set before](https://github.com/Eduardo-Ferraz/geowatch/blob/19cef62/heat-map/READING.md#when-the-two-counts-agree) this count ran. Everything here uses each day once and each area's own count, before borrowing.

| Limit set before | Found | |
| --- | --- | --- |
| Country within 0.5 points | +8.0% there, +7.8% here | met |
| Same dates when not hot, within 0.5 points | close to zero in both | met |
| Same area shown in 95% of the regions, away from the edge | 100% | met |
| Same words in 95% of the regions | 91.4%, and 91.2% if a rise must start above +1% | **not met** |

## Why the words differ

[explain.py](explain.py) was written after reading pull request 93. It puts the choices of that count in our program, one at a time, and compares with its table.

| Choices taken from pull request 93 | Country | Same words, rise above +1% | Typical difference of a region |
| --- | --- | --- | --- |
| None | +7.84% | 91.2% | 0.28 points |
| Season as three waves a year | +7.97% | 91.8% | 0.04 |
| How a station is chosen and its gaps are filled | +7.86% | 95.7% | 0.24 |
| Both | +8.00% | **96.9%** | 0.03 |

- The season explains the difference of the country and the small ones of most regions. The stations move few regions a lot, and explain most of the different words: 45 regions become 22.
- "How a station is chosen and its gaps are filled" is three things together: nine years of readings in any years, only the days that the station read are compared, and gaps are filled by rank. They were not separated. This program then gives the same source as their table in 494 of the 510 regions.
- With both, 16 regions still have other words: six in Tocantins, six in Paraíba, and four in other states. The largest difference is in Pombal, +17.5% here and +2.4% there. This program finds no station within 50 km of it, and the other one uses a station. This one takes the position of a station from the newest yearly file, and the other one took the median of all files. tupizz [checked the official list of INMET](https://github.com/orgs/Tokens4Humanity/discussions/18#discussioncomment-20998974): the newest file is right, and the median put 33 of 642 stations more than 10 km away. It is now corrected there. The table above is from before that correction.

Both counts use the same sources and the same family of AI model, so a mistake in either would show in both.

*Made by an AI model (Claude Opus 5.6). No person has checked it.*
