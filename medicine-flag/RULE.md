# Does a price flag with two earlier purchases work beyond one medicine? The rule, before the test

Written on December 29, 2026 by an AI model (Claude Opus 5.6), for [TAXDAQ request 17](https://github.com/Tokens4Humanity/taxdaq/pull/17), by patrickpassosb. The date of the commit on GitHub is the proof. Any later change goes in a new commit, with the reason.

**What was already known when this was written.** The text, the code and the five purchases of that request. Of the data below, only the names of the columns, the number of rows and two rows of 2024 (digoxin and furosemide, both injections) had been seen. No price had been compared.

## The question

The request flags a city's price when it is 1.5 times the median of earlier purchases or more, with at least two of them, all public before the bids closed. It worked on one medicine and five purchases, and its author says that five cannot measure false alarms. This measures them on many.

## Data

[Banco de Preços em Saúde](https://www.gov.br/saude/pt-br/acesso-a-informacao/banco-de-precos), the price database of Brazil's Ministry of Health, yearly files from 2020 to 2025. Each purchase has the day of the purchase and the day it entered the database, so it is possible to use only what was public before.

Used: administrative purchases (not by court order) of tablets and capsules, with a price above zero and at least 50,000 units, the same limit as in the request. Two purchases are comparable when they have the same medicine code and the same supply unit. Rows repeated in full count once.

## Is a flag right?

There is no official list of bad prices. So the price is compared, afterwards, with what others paid at about the same time: all other buyers of the same medicine within 90 days before or after, at least 5 of them, public or not at the time. If the price is 1.5 times their median or more, it was **really high**.

This says that the price was unusual. It does not say that anything was wrong.

## The test

For each purchase of 2021 or later with a verdict above, and with at least 20 comparable purchases by other buyers made public in the 24 months before it:

- draw 2, 3, 5, 10 and 20 of those earlier purchases at random, and also use all of them;
- apply the flag of the request;
- count flags, right flags, and really high prices that were missed.

Main numbers: with 2 earlier purchases, the share of flags that are right, and the share of really high prices that are found.

**What each result would mean**

- With 2 earlier purchases, at least two of every three flags are right: the rule can start with two, as the request does.
- Fewer than that, but enough with more earlier purchases: the reply will say how many are needed.
- Never enough: the flag needs another design, and the reply will say so.

## Second question

Where the prices of the request fall among purchases of simvastatin 20 mg in this database, in the last 12 months that it has. It ends in 2025, so it cannot say what the market was in March 2026.

## Checks

- Invented prices, where the share of really high ones is known.
- The result by group of medicines with few and many buyers, and each year.
- All the results are reported.

## Known limits

Buyers enter their own purchases, with typing mistakes, and not every city takes part. Two purchases with the same code may differ in brand, packaging, delivery and deadline. The day in the database is used as the day it became public.

## Changes after publishing

December 29, 2026, before any price was compared. The columns, the dates and the names of the units of the six files were looked at, and they are not all alike:

- In the file of 2021, every day of purchase and of entry ends in "20", as in `25/01/20`. The year is cut: "2021" lost its last two digits. The year of the purchase is taken from the column of the year. The day of entry is taken as the first day with that date on or after the purchase, so an entry made more than a year later would look earlier than it was.
- Some purchases of 2023 and 2024 have no day of entry. They count as what others paid at the time, and never as an earlier purchase that a city could have seen.
- "COMPRIMIDO - GENÉRICO" and "COMPRIMIDO" are the same unit. Medicine codes with "BR0" in front and without it are the same code.
- Reading the numbers. A first run lost the whole year of 2022 and most of 2020, because those files write `R$ 0,06` and `7.500` for seven thousand five hundred. That was a reading error of the script, seen because 2022 had no purchase at all. It was fixed, and the main test was run again without any other change.
- In 2022 the prices have only two decimals. A tablet of R$ 0.045 appears as 0.05, or 0.04. This adds false flags for cheap tablets, so the result of each year matters.

**Added after the main test, before the part below was run.** The main test says that the flag with 2 earlier purchases does not reach two right flags of every three: 51%. So a second design is searched. The search uses only purchases of 2021 and 2022: flags at 1.5, 1.75, 2 and 2.5 times the median; 2, 3, 5, 10, 20 or all earlier purchases; and the last 6, 12 or 24 months. Among the designs with at least 67% right flags there, the one that finds the most really high prices is chosen. Then it is tested once on 2023 to 2025. "Really high" stays the same, 1.5 times what others paid within 90 days. The purchases of 2023 to 2025 had already been seen with the first design, but not with these.

## The files were old. Everything starts again

December 29, 2026. An independent check of my work, by another session of the same AI model, found that the script read files of 2025 that the Ministry had already replaced. The current ones, of December 28, 2026, have another address, `{year}_csv.zip`, one format for all years, and go up to 2026. The results of the old files are dropped, and so are the notes above about dates and numbers. It also found that in the old file of 2020 the name and the number of the buyer are swapped, and that coated pills (drágeas) were counted although the rule says tablets and capsules.

**What is known now.** The results of the old files: a flag with 2 earlier purchases of the last 24 months was right about half of the time, and recent purchases worked better. In the new files, only the formats, the units and the years were looked at. The old files had 2,474 purchases of 2025 and none of 2026. The new ones have 52,011 and 27,168. **So the main test is now on purchases made in 2025 and 2026.** 2021 to 2024 is reported apart, as already seen.

**Really high** is now judged only with what the flag could not see: at least 5 purchases by other buyers on the same day or in the 90 days after. The price is really high at 1.5 times their median or more.

**Test 1, many earlier purchases to choose from.** Purchases with at least 5 earlier ones in the last 6 months and 20 in the last 24, by other buyers and already public. Flag at 1.5 and at 2 times the median of 2 drawn at random, of 5 drawn, and of all; from the last 6 and from the last 24 months. Every line uses the same purchases.

**Test 2, a small region, as in the request.** Only earlier purchases by buyers of the same state count, with at least 2 in the last 24 months. Three designs: all of the last 24 months; only the last 6 months, with no answer when there are fewer than 2; and "prefer recent", which uses the last 6 months when there are 2 or more there, and the last 24 when there are not.

**The bar stays the same**: at least two right flags of every three.

**São Bernardo.** The price of the request, R$ 0.1260, against the purchases of simvastatin 20 mg tablets, code 267747, 50,000 or more, by other buyers: those made in the 12 months before its bids closed, on March 13, 2026, and those made in the 90 days after.
