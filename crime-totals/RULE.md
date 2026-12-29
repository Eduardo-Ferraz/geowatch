# Do reported crimes by city add up to the published state totals, and can a change be trusted?

Written on December 29, 2026, for the first check in [Tokens4Humanity/.github issue 21](https://github.com/Tokens4Humanity/.github/issues/21), by igmarinelli. Published before any data file was opened. What I had read: the pages that list the files, the page about the collection, and the first notes from Alagoas on that page.

## Sources

- Ministry of Justice, yearly files by city (Sinesp VDE, "BancoVDE"), years 2023 and 2024.
- State totals published by the same Ministry: Mapa da Segurança Pública, 2025 and 2026 editions.
- The state's own site, if it gives a total for the same year and crime.
- IBGE, list of the cities of each state.

The portal linked in the issue, dados.mj.gov.br, does not exist today: three name servers answer that there is no such address. The files used here are on gov.br.

## What is compared

- **Year 2024, vehicle robberies** ("roubo de veículo").
- **States: the one with the most people in each region** (IBGE, 2024): São Paulo, Bahia, Paraná, Pará, Goiás. All 27 are computed too, only to look.
- The sum of the city rows against the state total in each edition. "Match" means the same number. Any other result is reported with the difference.

## Gaps

For each state and month: how many cities of the IBGE list have a row with a number, a row with zero, an empty row, and no row. Empty and no row are never counted as zero. Rows with no city are counted apart.

## Can the change from 2023 to 2024 be trusted?

Three amounts for each state:

1. the change in the sum of the cities;
2. the part that comes only from city-months present in both years;
3. how much the Ministry's own number for the same year moved between one edition and the next.

- **Trusted**: 1 and 2 have the same sign, and 3 is smaller than half of 1.
- **Not clear**: anything else.

Even a trusted change is a change in **reports**. This check cannot say whether people reported more or less, unless the state wrote that its way of counting changed. I will look for that in the notes of the states ("notas metodológicas") for the five states.

## What stays out

No count of any city is published here, only totals and shares for states. No organized crime layer: these files do not say who was responsible.

## Added on December 29 after listing the crimes in the 2024 file, before opening any number of the new crime

The Ministry's file has **no city rows for vehicle robberies**. It has 648: two for each state and month, one of them the Federal Police. Only 11 of its 30 kinds of record go down to the city. So the comparison suggested in the issue cannot be made with this source.

- **City sums against state totals: intentional homicide ("homicídio doloso"), victims, 2024.** Same states, same rules.
- **Vehicle robberies**: the state row against the total of each edition of the Mapa, for the same states. And I will look, in the five states, for an official file with vehicle robberies by city.

## Corrections after an independent review

- The file has 31 kinds of record, not 30. Eleven go down to the city.
- **Santa Catarina, 2024.** The review found the likely cause of the change in vehicle robberies. In today's file, November has 578 thefts and 68 robberies. In January 2025 the press, reading the same system, printed 68 thefts for November, 5,957 thefts and 1,289 robberies for the year. If the two numbers of November change places, today's totals give exactly 5,957 and 1,289 (checks.py). The Mapa 2026 prints both old totals. That this is a swap is an inference: no source says it.
- 80 city-months of homicide in Rondônia have a total of zero and blank numbers of victims.
- The first answer had no map of coverage, although the issue asks for one. `coverage_map.py` draws it from `output.txt`.
