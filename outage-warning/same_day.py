"""Does the wind level also work for the same day? Standard library only.

python same_day.py daily.csv forecasts.csv same_day.csv outage-warning-br.json

same_day.csv has the highest gust that GFS gave for each day in its latest runs (Open-Meteo Previous Runs API, gfs_seamless, wind_gusts_10m).
outage-warning-br.json is the table of pull request 73. A large outage day is one above the level that the city passed on 2% of the days of 2024.
"""
import csv, json, random, sys
from collections import defaultdict
from datetime import date, timedelta

START, TEST, END = date(2024, 1, 20), date(2025, 1, 1), date(2026, 10, 31)
iso = lambda d: d.isoformat()
learn = [iso(START + timedelta(i)) for i in range((TEST - START).days)]
test = [iso(TEST + timedelta(i)) for i in range((END - TEST).days + 1)]
levels = json.load(open(sys.argv[4]))["cities"]
cities = [c for c in levels if c != "3547809"]              # the 33 cities of the study, without Santo André

loss, gust = defaultdict(float), {}
for r in csv.DictReader(open(sys.argv[1])):
    if r["city"] in levels:
        loss[r["city"], r["day"]] = float(r["customer_hours"]) / float(r["customers"])
for name, keys in ((sys.argv[2], ("gust1", "gust2")), (sys.argv[3], ("gust0",))):
    for r in csv.DictReader(open(name)):
        for k in keys:
            if r[k] and r["city"] in levels:
                gust[int(k[-1]), r["city"], r["day"]] = float(r[k])

large, severe = set(), set()
for c in cities:
    limit = sorted((loss[c, d] for d in learn), reverse=True)[round(0.02 * len(learn)) - 1]
    large |= {(c, d) for d in test if loss[c, d] > limit}
    severe |= {(c, d) for d in test if loss[c, d] > 5 * limit}
known = [(c, d) for c in cities for d in test if all((k, c, d) in gust for k in (0, 1, 2))]
years = len(known) / 365.25
alert = {k: {(c, d) for c, d in known if gust[k, c, d] >= levels[c][k == 2]} for k in (0, 1, 2)}
large &= set(known)
print(f"{len(cities)} cities, {len(known):,} city-days, {len(large)} large outage days, {len(severe)} severe")


def line(name, days):
    hit = len(days & large)
    print(f"{name}: {len(days)} days, {len(days) / years:.1f} a year for each city, right {100 * hit / len(days):.0f}%, finds {100 * hit / len(large):.0f}% of the large days and {len(days & severe)} severe")


line("Same day, 24-hour level", alert[0])
line("24 hours before", alert[1])
line("48 hours before", alert[2])
line("24 or 48 hours before", alert[1] | alert[2])
line("Any of the three", alert[0] | alert[1] | alert[2])
line("Warned before, and still above the level on the day", (alert[1] | alert[2]) & alert[0])
line("Warned before, and below the level on the day", (alert[1] | alert[2]) - alert[0])

# Is the same day better than 24 hours before? Whole weeks are drawn again, because one storm reaches many cities.
week = lambda d: (date.fromisoformat(d) - TEST).days // 7
sums = defaultdict(lambda: [0, 0, 0, 0])
for k in (0, 1):
    for c, d in alert[k]:
        sums[week(d)][2 * k] += (c, d) in large
        sums[week(d)][2 * k + 1] += 1
random.seed(20261230)
weeks, diffs = [sums[w] for w in range(week(test[-1]) + 1)], []
for _ in range(4000):
    a, b, e, f = map(sum, zip(*random.choices(weeks, k=len(weeks))))
    diffs.append(100 * (a / b - e / f))
diffs.sort()
print(f"Right on the same day minus 24 hours before: {diffs[100]:+.1f} to {diffs[3899]:+.1f} points (95%)")

# What a visitor sees: the page shows a warning if today, tomorrow or the day after is above its level.
plus = lambda d, n: iso(date.fromisoformat(d) + timedelta(n))
shown = {n: 0 for n in ("tomorrow and the day after", "today too")}
total = 0
for c in cities:
    for d in test[:-2]:
        g = [gust.get((k, c, plus(d, k))) for k in (0, 1, 2)]
        if None in g:
            continue
        over = [g[k] >= levels[c][k == 2] for k in (0, 1, 2)]
        total += 1
        shown["tomorrow and the day after"] += over[1] or over[2]
        shown["today too"] += any(over)
for name, n in shown.items():
    print(f"Days a year with a warning on the page, checking {name}: {365.25 * n / total:.1f}")
