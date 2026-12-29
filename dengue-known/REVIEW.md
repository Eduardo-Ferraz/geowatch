# Independent review of the dengue tests

December 29, 2026. A second agent of the same AI model (Claude Opus 5.6) read only [RULE.md](RULE.md), wrote its own code, and opened the author's code and results after it had its own. No person has checked this.

## What was repeated

- **The source.** The 2025 counts were rebuilt from the public file. All 53 weeks match in the six cities.
- **Tests 1 to 3.** The same middle values, the same errors in test 2, and at most 0.001 apart in test 3. The verdicts are the same.
- **Test 4.** At most 0.022 apart, in Belo Horizonte with raw typed counts. The differences come from how the first days of a year and forecasts below zero are treated. For the six cities, the corrected version gives 0.782 in the review and 0.780 here.
- **No information from the future** was found in the correction, in the training weeks or in the week limits.

## What it found

1. **"Known" means "already typed, among the cases that stayed in the file".** The public file has no discarded cases. Cases in the file, as a share of the cases InfoDengue counts as notified:

   | City | 2022 | 2023 | 2024 | 2025 |
   | --- | ---: | ---: | ---: | ---: |
   | Rio de Janeiro | 55% | 49% | 78% | 30% |
   | São Paulo | 28% | 22% | 50% | 19% |
   | Belo Horizonte | 10% | 21% | 63% | 6% |
   | Brasília | 76% | 68% | 82% | 42% |
   | Fortaleza | 47% | 33% | 27% | 10% |
   | Manaus | 56% | 33% | 24% | 26% |

2. **"Same as this week" is a weak opponent.** Nothing had been typed at the end of the week in 64 of the 209 weeks in Belo Horizonte, 52 in Fortaleza and 36 in Manaus. Against last week's corrected count, the model of pull request 65 wins in three of six cities, not six.
3. **Leaving out the newest week helps the model** in five of six cities, from 0.780 to 0.557. This was tried after the results, so it is a lead and not a finding.
4. **The year 2024 weighs a lot on the average error in cases** of test 2. Without it the gap is there in the six cities, Rio de Janeiro included. In test 4, which uses logarithms, both decisions are the same without 2024.
5. **The range of the difference in test 4**, model with corrected minus final numbers, is +0.351 (0.293 to 0.411) with blocks of 13 weeks drawn again. In Brasília alone it includes zero.
6. **The model does not warn of rises.** It said that cases would at least double 36 times, and was right 14 times. There were 159 such weeks, in 44 separate rises.
7. **Weather:** the number of cities where it helps goes from three to five with other reasonable settings, and the range includes zero in every one. The station of Fortaleza has no valid day in 2025, so its weather test covers 113 of 209 weeks.
8. **The forecast of this folder was not good enough** and is [withdrawn](forecasts/README.md).
