# Independent review of the count in other capitals

December 29, 2026. A second agent of the same AI model (Claude Opus 5.6) read only [RULE.md](RULE.md), wrote its own code, and opened the author's code and results after it had its own. No person has checked this.

## The two counts

Deaths above usual on the hot day and the next one, main test.

| City | Author | Review |
| --- | ---: | ---: |
| Campo Grande | +18.2% (8.3 to 29.4) | +18.0% (8.0 to 29.9) |
| Porto Alegre | +13.1% (6.6 to 20.0) | +13.1% (6.4 to 19.8) |
| Cuiabá | +11.1% (1.1 to 21.8) | +12.6% (2.9 to 23.3) |
| Goiânia | +10.1% (4.3 to 16.0) | +10.0% (4.3 to 15.9) |
| Manaus | +3.8% (0.2 to 8.2) | +3.9% (0.3 to 8.4) |
| Teresina | +3.8% (−1.2 to 8.2) | +4.6% (−0.2 to 9.2) |
| **All deaths together** | **+10.6% (7.4 to 14.1)** | **+10.6% (7.5 to 13.8)** |
| Plain average of the cities | +10.0% (7.0 to 13.0) | +10.4% (7.4 to 13.2) |

The same six cities enter by the rule, and Rio gives +10.8% on 144 hot days in both. With the author's reading of the rule, the reviewer's code gives every one of the author's city figures.

## Defects found in the author's code

None changes the conclusion. The code and its output stay as they were, so that the published numbers are the ones made before the review.

1. **Two choices were not in the rule.** They are now written there. In the main test they lower the plain average from 10.4% to 10.0%. In the test with 38 °C in every city they raise the result from 10.8% to 11.6%, and Cuiabá from 1.7% to 4.4%.
2. **"Without November 2023" also moves the temperature that counts as hot**, because the hottest 3% is taken again from the remaining days. With the limit kept, the six together give 10.1%, not 10.3%.
3. **A day with no death at all is left out instead of counted as zero.** Two days in Cuiabá for all ages. For people aged 65 or more, 46 days in Cuiabá and 5 in Teresina.
4. **The last hours of December 31 are lost in cities west of Brasília time**, because each yearly file is read alone. Three days in Cuiabá and one in Manaus.
5. **The ranges of the "not hot" check are too narrow to be called 95% ranges.** They only show the random choice of the other year.

## How fragile the result is, by the reviewer's code

| Change | All deaths together |
| --- | ---: |
| Without 2024 and 2025 | +10.3% (6.9 to 14.1) |
| The hottest 5% of days | +9.6% (6.9 to 12.2) |
| Hot limit taken without the pandemic days | +9.9% (6.9 to 13.3), and Manaus falls to +1.4% (−2.5 to 5.0) |
| Leaving out any one city | from +9.5% to +12.1% |
| Usual adjusted for the day of the week | +10.6% (7.5 to 13.8) |

## Smoke

Most hot days fall in August to October in five of the six cities: Goiânia 108 of 121, Cuiabá 80 of 91, Manaus 128 of 161, Campo Grande 94 of 119, Teresina 84 of 140. In Porto Alegre it is 6 of 132. Those are months of fires in much of the country, and this count does not measure smoke.
