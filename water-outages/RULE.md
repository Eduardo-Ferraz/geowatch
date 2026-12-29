# How many people would a map of water outages cover? The rule, before the count

Written on December 29, 2026 by an AI model (Claude Opus 5.6), for [Geowatch issue 50](https://github.com/Tokens4Humanity/geowatch/issues/50), by igmarinelli. In a comment there, marceloconcli checked 33 providers and left open how many cities each one serves. The date of the commit on GitHub is the proof. Any later change goes in a new commit, with the reason.

**What was already known.** The names of the columns of the file below and one row of it, a small city in the North. No provider had been counted.

## Data

[SINISA 2026](https://www.gov.br/cidades/pt-br/acesso-a-informacao/acoes-e-programas/saneamento/sinisa/resultados-sinisa/2026/SINISA_Planilhas_Agua_2025.zip), from Brazil's Ministry of Cities: one row for each provider in each city, year 2025. Providers fill it in themselves.

## The count

- **People**: "total population served with water supply" (GTA0019). A provider's people are the sum of its cities. Brazil's total is the sum of all rows. People of cities that did not answer are reported apart, with the population of those cities.
- **Groups**, exactly as in the table of marceloconcli: usable now (Casan, DMAE of Porto Alegre); partial (Cesan); needs permission (Sanepar, Cagepa); news-style text (Águas do Rio, Águas de Manaus, Águas do Piauí, Saneago, Águas Cuiabá); unclear, image or stale (Cagece, Compesa, Caer); not settled (Sabesp, Copasa, Corsan, Caesb, Embasa, Caern, Caema, Sanesul, Saneacre, Águas do Pará); and all the others, which nobody has looked at.
- **What to answer**: how many people each group reaches, and which ten providers outside the first two groups would add the most.

## Second count: where outages are reported

The same file asks each provider for the outages of the year (GTA3001, GTA3007) and the homes and businesses hit by them (GTA3002). For the providers above: how many cities reported a number, and hits per 100 active connections of supply. A provider that reports more may only be counting better, so there will be no ranking of who is worst.

## Known limits

Self-reported numbers. A provider with several companies in the same group counts by the name in the file. Being on the list does not mean that its notices can be reused.
