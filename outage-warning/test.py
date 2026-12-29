"""The test of RULE.md. Needs numpy.

python test.py cities.json daily.csv forecasts.csv
python test.py invented        The same code on invented cities, where the answer is known.
"""
import csv, json, sys
from datetime import date, timedelta
import numpy as np

rng = np.random.default_rng(20261229)
START, TEST, END = date(2024, 1, 20), date(2025, 1, 1), date(2026, 10, 31)
DAYS = [START + timedelta(i) for i in range((END - START).days + 1)]
LEARN = np.array([d < TEST for d in DAYS])
WEEK = np.array([(d - TEST).days // 7 for d in DAYS])
REGION = {**dict.fromkeys(["PR", "SC", "RS"], "South"), **dict.fromkeys(["SP", "RJ", "MG", "ES"], "Southeast"), **dict.fromkeys(["MT", "MS", "GO", "DF"], "Central-West"),
          **dict.fromkeys(["AM", "PA", "AC", "RO", "RR", "AP", "TO"], "North")}


def level(values, share):
    """The value passed on this share of the days of 2024."""
    known = np.sort(values[~np.isnan(values)])[::-1]
    return known[max(1, round(share * len(known))) - 1]


def fit(x, y, steps=30):
    x = np.column_stack([np.ones(len(x)), x])
    w = np.zeros(x.shape[1])
    for _ in range(steps):
        p = 1 / (1 + np.exp(-x @ w))
        w += np.linalg.solve((x * (p * (1 - p))[:, None]).T @ x + 1e-6 * np.eye(len(w)), x.T @ (y - p))
    return w


def run(cities, loss, sky, label, show=True):
    """loss: city x day, customer-hours per customer. sky: lead x variable x city x day."""
    n = len(cities)
    large = np.array([loss[c] > level(loss[c][LEARN], 0.02) for c in range(n)])
    results = {}
    for lead in (0, 1):
        gust, rain, cape = sky[lead]
        z = []
        for v in (gust, np.log1p(rain), np.sqrt(cape)):
            m, s = np.nanmean(v[:, LEARN], axis=1, keepdims=True), np.nanstd(v[:, LEARN], axis=1, keepdims=True)
            z.append((v - m) / np.where(s > 0, s, 1))
        z = np.array(z)
        ok = ~np.isnan(z).any(axis=0)
        learn = ok & LEARN
        w = fit(z[:, learn].T, large[learn].astype(float))
        scores = {"wind": np.where(ok, gust, np.nan), "rain": np.where(ok, rain, np.nan), "wind, rain and storm energy": np.where(ok, w[0] + np.tensordot(w[1:], z, 1), np.nan)}
        use = ok & ~LEARN
        weeks = np.unique(WEEK[~LEARN])
        at = np.searchsorted(weeks, WEEK[~LEARN])
        by_week = lambda m: np.array([np.bincount(at, m[c][~LEARN], len(weeks)) for c in range(n)])           # city x week
        big, days = by_week(large & use), by_week(use)
        counts = {}
        for rule, score in scores.items():
            alert = np.array([score[c] >= level(score[c][LEARN], 10 / 366) for c in range(n)]) & use
            counts[rule] = (by_week(alert & large), by_week(alert))
        # each draw takes whole weeks again: how many times each week came out
        draws = np.array([np.bincount(rng.integers(0, len(weeks), len(weeks)), minlength=len(weeks)) for _ in range(2000)], float)
        every = np.ones((1, len(weeks)))
        found = lambda rule, d: (d @ counts[rule][0].sum(0)) / (d @ big.sum(0))
        chance = lambda rule, d: ((d @ counts[rule][1].T) / np.maximum(d @ days.T, 1) * (d @ big.T)).sum(1) / (d @ big.sum(0))
        interval = lambda f: np.nanpercentile(f(draws), [2.5, 97.5])
        if show:
            print(f"\n{label}, {24 * (lead + 1)} hours before: {n} cities, {int(days.sum()):,} city-days, {int(big.sum()):,} large outage days, weights {np.round(w[1:], 2)}")
        for rule in scores:
            hit, alerts = counts[rule][0].sum(), counts[rule][1].sum()
            f, c = found(rule, every)[0], chance(rule, every)[0]
            a = interval(lambda p: found(rule, p) - chance(rule, p))
            line = f"  {rule}: found {100 * f:.0f}%, by chance {100 * c:.0f}%, difference {100 * (f - c):+.0f} ({100 * a[0]:+.0f} to {100 * a[1]:+.0f}); right {100 * hit / alerts:.0f}% of {int(alerts):,} alerts, {365 * alerts / days.sum():.1f} a year for each city"
            if rule != "wind":
                b = interval(lambda p: found(rule, p) - found("wind", p))
                line += f"; against wind {100 * (f - found('wind', every)[0]):+.0f} ({100 * b[0]:+.0f} to {100 * b[1]:+.0f})"
                results[lead, rule] = (f, b)
            else:
                results[lead, rule] = (f, a)
            if show:
                print(line)
    return results, large


if sys.argv[1] == "invented":
    for effect, name in ((0, "INVENTED, weather does nothing"), (1, "INVENTED, only wind matters"), (2, "INVENTED, wind and rain matter")):
        alarms = 0
        for t in range(20):
            storm = rng.gumbel(0, 1, len(DAYS))
            shape = (30, len(DAYS))
            gust = 30 + 6 * (storm + rng.gumbel(0, 1, shape))
            rain = np.maximum(0, 3 * (rng.gumbel(0, 1, len(DAYS)) + rng.gumbel(0, 1, shape)))
            cape = np.maximum(0, 300 * rng.gumbel(0, 1, shape))
            loss = np.exp(rng.normal(0, 0.5, shape) + (effect > 0) * (gust - 30) / 12 + (effect > 1) * rain / 6)
            sky = np.array([[gust, rain, cape]] * 2)
            r, _ = run([str(i) for i in range(30)], loss, sky, name, show=t == 0)
            alarms += r[0, "wind, rain and storm energy"][1][0] > 0
        print(f"  -> in 20 invented countries, 'better than wind' came out {alarms} times")
    raise SystemExit

info = json.load(open(sys.argv[1], encoding="utf-8"))
cities = list(info)
where, when = {c: i for i, c in enumerate(cities)}, {d.isoformat(): i for i, d in enumerate(DAYS)}
loss = np.zeros((len(cities), len(DAYS)))                 # a day with no row had no unplanned outage
seen = np.zeros_like(loss)
count, customers = np.zeros((len(cities), 3)), np.zeros((len(cities), 3))
for r in csv.DictReader(open(sys.argv[2], encoding="utf-8")):
    if r["day"] in when:
        loss[where[r["city"]], when[r["day"]]] = float(r["customer_hours"]) / float(r["customers"])
        seen[where[r["city"]], when[r["day"]]] = 1
        y = int(r["day"][:4]) - 2024
        count[where[r["city"]], y] += int(r["interruptions"])
        customers[where[r["city"]], y] = float(r["customers"])
sky = np.full((2, 3, len(cities), len(DAYS)), np.nan)
for r in csv.DictReader(open(sys.argv[3])):
    if r["day"] in when:
        for k, v in enumerate(["gust1", "rain1", "cape1", "gust2", "rain2", "cape2"]):
            if r[v]:
                sky[k // 3, k % 3, where[r["city"]], when[r["day"]]] = float(r[v])
year = np.array([d.year for d in DAYS])
print("Days with a row, by year:", {y: f"{100 * seen[:, year == y].mean():.0f}%" for y in (2024, 2025, 2026)}, "| days with a forecast:", {y: f"{100 * (~np.isnan(sky[0]).any(axis=0))[:, year == y].mean():.0f}%" for y in (2024, 2025, 2026)})
low = [info[c]["name"] for c in cities if min(seen[where[c], year == y].mean() for y in (2024, 2025, 2026)) < 0.5]
print("Cities with rows on fewer than half of the days of some year, left out:", low)
rate = count / [(year == y).sum() for y in (2024, 2025, 2026)]
uneven = [info[c]["name"] for c in cities if info[c]["name"] not in low and (rate[where[c]].max() > 5 * rate[where[c]].min() or customers[where[c]].max() > 1.3 * customers[where[c]].min())]
print("Cities whose years cannot be compared, left out:", uneven)
wide = [where[c] for c in cities if c != "3547809" and info[c]["name"] not in low]
main = [i for i in wide if info[cities[i]]["name"] not in uneven]
pick = lambda which: ([cities[i] for i in which], loss[which], sky[:, :, which])
_, large = run(*pick(main), "THE CITIES")
print("Large outage days for each city in the test:", sorted(int(v) for v in large[:, ~LEARN].sum(1)))
run(*pick(wide), "WITH THE UNEVEN CITIES TOO")
for region in ("South", "Southeast", "Central-West", "Northeast", "North"):
    some = [i for i in main if REGION.get(info[cities[i]]["name"][-2:], "Northeast") == region]
    if len(some) > 1:
        run(*pick(some), f"ONLY TO LOOK, {region}")
if "3547809" in where:
    run(*pick([where["3547809"]]), "SANTO ANDRÉ, one electrical set")

# Added after the result: are the worst days easier to foresee? And how much of the time without power falls on alert days?
print("\nADDED AFTER THE RESULT, 24 hours before, wind alone, the 52 cities")
weeks = np.unique(WEEK[~LEARN])
at = np.searchsorted(weeks, WEEK[~LEARN])
draws = np.array([np.bincount(rng.integers(0, len(weeks), len(weeks)), minlength=len(weeks)) for _ in range(2000)], float)
gust = sky[0, 0]
limit = np.array([level(loss[i][LEARN], 0.02) for i in range(len(cities))])
alarm = np.array([level(gust[i][LEARN], 10 / 366) for i in range(len(cities))])


def share(which, weight, name):
    top = sum(np.bincount(at, (weight(i) * (gust[i] >= alarm[i]))[~LEARN], len(weeks)) for i in which)
    all_ = sum(np.bincount(at, weight(i)[~LEARN], len(weeks)) for i in which)
    luck = sum(weight(i)[~LEARN].sum() * (gust[i] >= alarm[i])[~LEARN].mean() for i in which) / all_.sum()
    a = np.nanpercentile((draws @ top) / np.maximum(draws @ all_, 1e-9), [2.5, 97.5])
    print(f"  {name}: {100 * top.sum() / all_.sum():.0f}% ({100 * a[0]:.0f}% to {100 * a[1]:.0f}%), by chance {100 * luck:.0f}%" + (f", {int(all_.sum())} days" if "days" in name else ""))


places = {"All": main, "South and Southeast": [i for i in main if REGION.get(info[cities[i]]["name"][-2:]) in ("South", "Southeast")],
          "Other regions": [i for i in main if REGION.get(info[cities[i]]["name"][-2:]) not in ("South", "Southeast")]}
for place, which in places.items():
    for times in (1, 2, 5, 10):
        share(which, lambda i, t=times: (loss[i] > t * limit[i]).astype(float), f"{place}, days above {times} times the level")
    share(which, lambda i: loss[i], f"{place}, hours without power")
worst = [(DAYS[d], i) for i in main for d in np.where(~LEARN & (loss[i] > 5 * limit[i]))[0]]
print(f"  The {len(worst)} days above 5 times the level are {len({d for d, _ in worst})} dates in {len({WEEK[DAYS.index(d)] for d, _ in worst})} weeks, {len({i for _, i in worst})} cities. Weeks with most:", sorted(((n, str(TEST + timedelta(7 * int(w)))) for w, n in zip(*np.unique([WEEK[DAYS.index(d)] for d, _ in worst], return_counts=True))), reverse=True)[:5])
some = [i for i in main if REGION.get(info[cities[i]]["name"][-2:]) in ("South", "Southeast")]
hits = sum(((gust[i] >= alarm[i]) & (loss[i] > limit[i]))[~LEARN].sum() for i in some)
print(f"  South and Southeast, {len(some)} cities: right {100 * hits / sum((gust[i] >= alarm[i])[~LEARN].sum() for i in some):.0f}% of the alerts. Wind level for an alert: from {min(alarm[i] for i in some):.0f} to {max(alarm[i] for i in some):.0f} km/h, middle {np.median([alarm[i] for i in some]):.0f}. Hours per customer of a large day: middle city {np.median([limit[i] for i in some]):.2f}")
print(f"  All {len(main)} cities: middle level of a large day {np.median([limit[i] for i in main]):.2f} hours per customer")
