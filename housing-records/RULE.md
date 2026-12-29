# What can Brazil's public housing records say about time and cost?

Written on December 29, 2026, for [Tokens4Humanity discussion 20](https://github.com/orgs/Tokens4Humanity/discussions/20), by Luis-Palladio. It asks for completed homes with verifiable records, the days from order to handover, the cost per usable square meter, and whether savings hold as volume grows. Published before the data file was opened. What I had read: the data dictionary (version 2.4, October 2025) and the page that lists the files.

## Source

Ministry of Cities, Minha Casa Minha Vida, subsidized projects ("MCMV - Subsidiado, Empreendimentos"), file of November 27, 2026. One row for each project: signing date, type of program, status, homes contracted and delivered, value contracted.

**The dictionary has no handover date and no floor area.** So neither of the two main measures of the discussion can be computed from it. This check measures what it can say.

The other file of the program (loans to buyers) is not opened: it has birth dates, sex and income of people.

## Questions

1. **Time, as limits.** For each year of signing: share of homes delivered, cancelled and not delivered on the date of the file. A home signed in 2018 and not delivered took at least eight years. No average time is given, because the handover date is missing.
2. **Cost per home**, not per square meter: value contracted divided by homes contracted, in prices of the date of the file (IPCA, IBGE). Middle value and the range of the middle half, by type of program and region. Completed projects only.
3. **Does cost per home fall with volume?** Projects are compared only with others of the same type, state and year of signing: the ones with more homes against the ones with fewer (above and below the middle size of the group). Groups need at least 10 projects. Result: middle difference in cost per home, with a 95% interval from redrawing whole groups (state and year), 2,000 times. "Falls with volume" if the interval is all below zero.
4. **Do large projects stay unfinished more often?** Same groups, signed up to 2018, share of projects not completed on the date of the file.

Rows are left out, and counted, if they have no signing date, no homes, no value, or a cost per home below R$ 10,000 or above R$ 1,000,000 in today's prices.

## What it cannot say

The program sets a ceiling for the price of each home, so projects cluster near the ceiling and the cost of building may be lower. The value may include land in some types. The file does not say which method or material was used. No company is named.

## Added on December 29 after reading the header and the first three rows, before any count

The file has a column that the dictionary does not list: `dt_termino_obra`, end of works. So time can be measured after all:

- **Time from signing to the end of works**, in months. Projects not finished on the date of the file (October 31, 2026) count as "not yet", so slow projects are not lost: the middle time is read from a survival curve (Kaplan-Meier). Cancelled projects leave the count of time and are reported apart.
- First, a check of the column: how many completed projects have it, how many have a date before the signing or after the date of the file, and how many dates fall on the first day of a month.
- Question 4 becomes: in the same groups, do large projects take longer? Measured on projects signed up to 2018, with "not yet" counted as longer than any finished one.

End of works is not the handover of keys, which may come later.

## Added after the first run

- 3,289 rows repeat another row entirely. They are removed.
- Only the type FAR is used for conclusions: one row for each code, and 95% of its completed projects have a date of end of works. The rural type and the public offer have many without a date. This was decided after seeing the numbers of all types, which are still in the output.
- The result for FAR is also computed as if every completed project without a date had been the slowest.

Source: https://www.gov.br/cidades/pt-br/acesso-a-informacao/acoes-e-programas/habitacao/programa-minha-casa-minha-vida/bases-de-dados-do-programa-minha-casa-minha-vida

## Corrections after an independent review

- **The end-of-works date is not reliable for each project.** The review compared six projects with news reports, not a random sample. In two, the date in the file falls after the last keys: Paranoá Parque (keys July 2016, file July 2018) and Portal das Laranjeiras (keys August 2021, file July 2022).
- The time table uses projects signed up to 2018. That cut was made after the rule. With all years the middle is 28 months, not 26.
- The contracted value may include later supplements (dictionary). Corrected with a building cost index instead of general inflation, the middle is R$ 142,000 per home, not R$ 123,000.
- Prices are capped by the program, so the cost comparison between large and small projects cannot test a gain from volume.
- 1,499 of the 3,574 projects share city, builder and signing day with another. checks.py joins them.

## One checked entry, added on December 29

Residencial Portal Laranjeiras, Campo Grande (MS), operation 49889103 in the federal file.

- Signing: February 7, 2018 (file, `dt_assinatura`). Keys: August 23, 2021 ([Ministry page](https://www.gov.br/mdr/pt-br/noticias/casa-verde-e-amarela-em-campo-grande-ms-368-moradias-sao-entregues-a-familias-de-baixa-renda)). 1,293 days.
- 368 homes, total area 46.63 m2 each, R$ 36.3 million (same page). The file says R$ 36,035,025.19 contracted. 36.3 million / 368 / 46.63 = R$ 2,115 per m2 of total area.
- The file's end of works is July 1, 2022, after the keys.
- Not found: usable area, whether the cost includes land, building method, structural and fire documents.
