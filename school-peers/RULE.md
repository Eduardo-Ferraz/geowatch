# Two neighboring cities, the same spending, different grades. Which one is unusual, and where are the other pairs?

Written on December 29, 2026, for [TAXDAQ pull request 18](https://github.com/Tokens4Humanity/taxdaq/pull/18), which compares the city schools of Santo André and São Bernardo do Campo (São Paulo, Brazil). Published before the national files were opened. What I had already seen: the numbers of the two cities in the request.

The request says that one pair cannot establish a rule. Two questions can help it:

1. Compared with all cities whose pupils have the same family background, is São Bernardo above normal, or is Santo André below?
2. How many other neighboring pairs in Brazil have the same background and spending, and a gap at least as large that lasts?

## Data

- INEP, results of 5th grade by city, network "Municipal", 2005 to 2025: the file that the request uses.
- INEP, socioeconomic index (INSE) 2023 by city, municipal network, all locations: the file that the request uses.
- IBGE, the list of cities with their immediate region. "Neighbors" here are two cities of the same immediate region. This is not the same as sharing a border.
- National Treasury, SICONFI, 2023: the account that the request uses, education without higher education, paid or due in the year (liquidated).
- IBGE, enrollments of the municipal network in 2023, as in the request.

Only cities with at least 1,000 pupils in the INSE of 2023, so that one school does not decide the result.

## Question 1

For each of the two cities, its peers are the other cities with an INSE at most 0.15 away, the distance the request uses for schools. The result is the share of peers with a lower grade, in mathematics and in reading, in 2023 and in 2025. The same is done only with peers in the state of São Paulo.

- A city is **unusual** if it is above 90% of its peers, or below 90% of them, in both subjects and both years.
- If neither is, the text must say that the gap is between two cities inside the normal range.

## Question 2

Pairs of cities in the same immediate region, INSE at most 0.15 apart. The gap is the mean of the gaps in mathematics and reading.

1. Pairs are chosen **only with 2023**: a gap at least as large as the one of the request.
2. The result is judged **with 2025**: the same city ahead in both subjects, and how much of the gap is left. Choosing large gaps picks some luck, so the gap should shrink. How much it shrinks is reported.
3. For the chosen pairs, at most 40 and starting with the largest cities, spending per pupil in 2023. A pair is like the one in the request if spending is at most 10% apart, or if the city with the better grade spent less.

The list is of places to ask why, not a ranking of cities, and it does not say what causes a gap.

## What would change the conclusion

If more than half of the chosen pairs lose the lead in 2025, a gap of this size in one exam cycle says little, and the text must say so.

## Changes after publishing

December 29, 2026, after the first result. The INSE of a city covers the pupils of 5th and of 9th grade. Santo André and São Bernardo have city schools only up to 5th grade, and most of the peers go up to 9th. So a check was added: peers with fewer than 5% of the pupils in 6th to 9th grade (IBGE, 2023), and pairs with similar shares. **It changes the reading of question 1**: with all peers, São Bernardo looked clearly above and Santo André in the middle. With similar networks, both are closer to the middle, one on each side. Both results are in the output, and the text must lead with the second.
