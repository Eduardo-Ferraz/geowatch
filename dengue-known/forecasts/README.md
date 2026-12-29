# This forecast is withdrawn. Do not use it

The file of December 29, 2026 stays here only because it was already public. The independent review found that it is not good enough:

- **The 80% range is too narrow.** Tested on 2022 to 2025 with counts as they looked at the time, it held the real number in 60% of the weeks, not 80%. In Fortaleza it was 33% and in Belo Horizonte 46%.
- **It learns São Paulo from a series with an error.** InfoDengue's 2016 series for São Paulo misses the peak. Without that year the forecast would be 3,040 cases, not 2,709.
- **`forecast.py` can print an old forecast with today's date**, because it reuses a downloaded file.

PAMF2's experiment does this better: [Geowatch pull request 65](https://github.com/Tokens4Humanity/geowatch/pull/65) keeps the weekly copies, freezes two forecasts and scores them.
