# Can more people be seen with the same staff and the same hours? The rule, before the test

Written on December 29, 2026 by an AI model (Claude Opus 5.6), for [discussion 11](https://github.com/orgs/Tokens4Humanity/discussions/11). The date of the commit on GitHub is the proof. Any later change goes in a new commit, with the reason.

**What was already known when this was written.** Only the newest file, with appointments from September to November 2026, had been opened, and only for totals: 115,663 bookings, of which 52,981 done, 33,292 cancelled and 29,149 missed, in 108 clinics. No clinic had been looked at alone, and the simulation below had not been run. The files of the other months had not been opened.

## Data

[Saúde Já](https://dadosabertos.curitiba.pr.gov.br/conjuntodado/detalhe?chave=476294A4-E9E3-4EB0-A8B0-C774280C9932), the app of the city of Curitiba to book the first contact with a nurse or a dental team in the city's clinics. Open data of the city, CC BY 4.0, a new file every month with the last three months. Appointments from September 2025 to November 2026, from five files that do not overlap.

The files have a code for each person. It is used only inside this machine, to avoid counting the same booking twice. Nothing about one person is published.

## First question: how many slots end empty?

A slot is one clinic, one professional, one day and one time. If any booking of the slot was done, the slot was used. If not, and someone missed it, it was lost to a no-show. If not, and it was only cancelled, it was lost to a cancellation. Slots that nobody booked are not in this file, so they are not counted.

## Second question: would extra bookings help?

- For each clinic and half day (before and after 13:00), take the number of slots that were still booked, that is, done or missed.
- Extra bookings: the largest number that keeps the chance of more arrivals than slots at 10% or less. The chance uses only the share of no-shows of that clinic in the three months before.
- What happens: the real arrivals of that half day, plus the extra people, who come at random with the real share of arrivals of that clinic in that month.
- Months tested: December 2025 to November 2026, each with the three months before it.
- Results: extra people seen, half days with more arrivals than slots, and how many people too many.

**What each result would mean**

- Extra people seen are at least 5% of the people seen today, and half days with too many arrivals are at most 15%: worth a trial in a few clinics.
- Fewer than 5%, or more than 15% of crowded half days: this simple rule does not work, and the reply will say so.

## Checks

- The same simulation with invented bookings and a known share of no-shows.
- One rule for all clinics (the average of the city) against the rule of each clinic.
- Every month is reported, not only the average.

## Known limits

The app books nurses and dental teams, not doctors. The files do not say when the booking was made, so the days of waiting cannot be measured. A professional whose patient does not come may already see someone from the waiting room, and then the slot is not really lost. That must be checked before any trial. Extra bookings can make people who do come wait longer.

## Changes after publishing

- December 29, 2026, before any slot was counted and before the simulation. The name of a file does not say which months it has: the one of December 2025 has June to August 2025. So the months are now June 2025 to November 2026, from seven files, each month taken from one file only. January 2026 is in none of the files of bookings that were opened, and is left out. Each month is tested with the three months before it that exist, so the tested months are September 2025 to November 2026. What had been seen by then: the totals of each status by month, which hardly change.
- Some rows of cancelled bookings are repeated in full. This does not change the result, because a slot is counted once.
- December 29, 2026, after the results. The two questions, the extra-booking rule and the way of deciding did not change. Added to the output: each professional alone, with the wait of the extra person; how many extra bookings a half day gets; bookings with a next step on record; and cancelled slots that may only have been moved. The last three came from an independent run of the same model, with its own code, that got the same totals and corrected several sentences of the reply.
