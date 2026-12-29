"""Is it the heat or the smoke? RULE.md, published first, says how this is decided.

python smoke.py test    invented deaths with a known answer
python smoke.py         the real deaths

Needs capitals.py and weather.py from ../other-cities, heat_summers.py from ../rio-heat, the daily.csv and deaths folder that capitals.py makes, and the two PM2.5 files
(pm25_mean_mean.parquet of doi.org/10.5281/zenodo.22046144 and 22049365, saved as pm25_2019_2024.parquet and pm25_2025.parquet).
"""
import math, random, sys
from datetime import date, timedelta
from statistics import mean, median

import duckdb
import numpy as np

from capitals import CAPITALS, CODES, OLD, City, choose, deaths, pandemic, percent, stations

DAY, FIRST, WHO, DRAWS = timedelta(days=1), date(2019, 5, 12), 15, 1000
RIO = ("RJ", "A621")


def smoke():
    codes = {str(v): s for s, v in CODES.items()}
    rows = duckdb.sql("select cast(code_muni as bigint)::varchar, date, value from read_parquet(['pm25_2019_2024.parquet', 'pm25_2025.parquet'])").fetchall()
    found = {}
    for code, day, value in rows:
        if code[:6] in codes and value is not None:
            found.setdefault(codes[code[:6]], {})[day] = value
    return found


class Table:
    """One row for each day of each city, and the groups of the same city, year, month and weekday."""
    def __init__(self, cities, air, lag=1):
        self.rows = []
        for state, city in cities.items():
            pm, peaks = air[state], {d for d, t in city.heat.items() if t >= city.hot}
            day = FIRST
            while day <= date(2025, 12, 31):
                before, air_days = day - DAY, [pm.get(day - k * DAY) for k in range(lag + 1)]
                if not pandemic(day) and day in city.heat and before in city.heat and None not in air_days and day in city.dead:
                    self.rows.append((state, day, city.dead[day], float(day in peaks or before in peaks), mean(air_days)))
                day += DAY
        names = lambda key: np.unique([key(r) for r in self.rows], return_inverse=True)
        self.groups, self.group = names(lambda r: f"{r[0]}{r[1]:%Y%m}{r[1].weekday()}")
        self.months, self.month = names(lambda r: f"{r[0]}{r[1]:%Y%m}")
        self.dead = np.array([r[2] for r in self.rows], float)
        self.hot, self.pm = (np.array([r[i] for r in self.rows]) for i in (3, 4))
        self.state = np.array([r[0] for r in self.rows])

    def fit(self, columns, dead=None, weight=None):
        """Conditional Poisson, by Newton's method. The groups drop out, so only the slopes are estimated."""
        x = np.column_stack(columns)
        y = (self.dead if dead is None else dead) * (1 if weight is None else weight[self.month])
        n, size, b = np.bincount(self.group, y), len(self.groups), np.zeros(x.shape[1])
        for _ in range(30):
            e = np.exp(x @ b)
            share = e / np.bincount(self.group, e, size)[self.group]
            middle = np.column_stack([np.bincount(self.group, share * c, size) for c in x.T])
            off = x - middle[self.group]
            slope = off.T @ y
            step = np.linalg.solve((off * (n[self.group] * share)[:, None]).T @ off, slope)
            b = b + step
            if abs(step).max() < 1e-9:
                return b
        raise RuntimeError("no convergence")

    def weights(self, draws, seed=7):
        """Whole months of each city, drawn again."""
        make, city = np.random.default_rng(seed), np.array([m[:2] for m in self.months])
        for _ in range(draws):
            w = np.zeros(len(self.months))
            for s in np.unique(city):
                mine = np.flatnonzero(city == s)
                w += np.bincount(make.choice(mine, len(mine)), minlength=len(w))
            yield w


def show(label, table, extra, draws=DRAWS, dead=None):
    """Heat effect without and with smoke. extra: the smoke columns."""
    alone, both = table.fit([table.hot], dead), table.fit([table.hot] + extra, dead)
    a, b = [], []
    for w in table.weights(draws):
        a.append(table.fit([table.hot], dead, w)[0]); b.append(table.fit([table.hot] + extra, dead, w))
    pct = lambda v: 100 * (math.exp(v) - 1)
    low_high = lambda v: (pct(np.quantile(v, .025)), pct(np.quantile(v, .975)))
    b = np.array(b)
    line = f"  {label}: heat alone {pct(alone[0]):+.1f}% ({low_high(a)[0]:+.1f} to {low_high(a)[1]:+.1f}), heat with smoke {pct(both[0]):+.1f}% ({low_high(b[:, 0])[0]:+.1f} to {low_high(b[:, 0])[1]:+.1f})"
    for i in range(1, len(both)):
        line += f" | smoke{f' {i}' if len(both) > 2 else ''} {pct(both[i]):+.1f}% ({low_high(b[:, i])[0]:+.1f} to {low_high(b[:, i])[1]:+.1f})"
    print(line, flush=True)
    return pct(alone[0]), pct(both[0])


def invented(table):
    """Deaths drawn from the usual of each group. The answer is known."""
    print("\nINVENTED DEATHS, 20 rounds of each. Average of what the method finds")
    make = np.random.default_rng(3)
    base = np.bincount(table.group, table.dead)[table.group] / np.bincount(table.group)[table.group]
    for label, heat, smoke in (("neither", 0, 0), ("only heat, +10%", .10, 0), ("only smoke, +3% for each 10 µg/m³", 0, .03), ("both", .10, .03)):
        found = []
        for _ in range(20):
            dead = make.poisson(base * (1 + heat) ** table.hot * (1 + smoke) ** (table.pm / 10)).astype(float)
            found.append([100 * (math.exp(v) - 1) for v in (table.fit([table.hot], dead)[0], *table.fit([table.hot, table.pm / 10], dead))])
        a, b, c = np.mean(found, axis=0)
        s = np.std(found, axis=0)[1]
        print(f"  {label}: heat alone {a:+.1f}%, heat with smoke {b:+.1f}% (one round varies by {s:.1f}), smoke {c:+.1f}%")


def counts(cities, air):
    print(f"\nSIMPLE COUNT, hot days by the PM2.5 of the two days. The limit is {WHO} µg/m³")
    draw, groups = random.Random(7), {"at or below": {}, "above": {}}
    for state, city in cities.items():
        pm = air[state]
        for name in groups:
            waves = [[(d, p) for d, p in w if d >= FIRST and d in pm and d + DAY in pm and ((pm[d] + pm[d + DAY]) / 2 <= WHO) == (name == "at or below")] for w in city.waves]
            groups[name][state] = [w for w in waves if w]
    for name, found in groups.items():
        pairs = lambda waves: [p for w in waves for _, p in w]
        every = sum((pairs(w) for w in found.values()), [])
        draws = sorted(percent(sum((pairs(draw.choices(w, k=len(w))) for w in found.values() if w), [])) for _ in range(2000))
        print(f"  {name}: {len(every)} hot days, {percent(every):+.1f}% (95% range {draws[50]:+.1f} to {draws[-51]:+.1f}) | " +
              ", ".join(f"{CAPITALS[s]} {len(pairs(w))}: {percent(pairs(w)):+.1f}%" for s, w in found.items() if w))


def load(which="true", reach=28):
    heat = stations()
    chosen = {s: t for s, t in choose(heat, show=False).items() if s != "RJ"}
    cities = {s: City(t, deaths(s, which), reach=reach) for s, t in chosen.items()}
    cities["RJ"] = City(heat[RIO], deaths("RJ", which), 38, reach=reach)
    return cities


def bands(table):
    return [((table.pm > a) & (table.pm <= b)).astype(float) for a, b in ((15, 35), (35, 75), (75, 1e9))]


if __name__ == "__main__":
    air, cities = smoke(), load()
    table = Table(cities, air)
    print(f"{len(table.rows):,} days in {len(cities)} cities, {int(table.hot.sum())} of them hot or the day after")
    for state in cities:
        mine = table.state == state
        print(f"  {CAPITALS[state]}: {mine.sum()} days, {int(table.hot[mine].sum())} hot or the day after, PM2.5 {np.median(table.pm[mine & (table.hot == 1)]):.0f} on them and {np.median(table.pm[mine & (table.hot == 0)]):.0f} on the others (median)")
    invented(table)
    if "test" not in sys.argv:
        print("\nMAIN TEST. Smoke is for each 10 µg/m³")
        show("seven cities", table, [table.pm / 10])
        counts(cities, air)
        print("\nOTHER CHECKS")
        show("logarithm of PM2.5, for each doubling", table, [np.log2(table.pm)], 300)
        show("bands of PM2.5: 15 to 35, 35 to 75, above 75, against up to 15", table, bands(table), 300)
        less = Table({s: c for s, c in cities.items() if s != "MT"}, air)
        show("without Cuiabá", less, [less.pm / 10], 300)
        old = Table(load(OLD), air)
        show("65 or older", old, [old.pm / 10], 300)
        for state in cities:
            one = Table({state: cities[state]}, air)
            show(CAPITALS[state], one, [one.pm / 10], 300)
        print("\nADDED AFTER THE INDEPENDENT REVIEW")
        longer = Table(cities, air, lag=5)
        show("smoke as the average of six days", longer, [longer.pm / 10], 300)
        no_rio = Table({s: c for s, c in cities.items() if s != "RJ"}, air)
        show("without Rio de Janeiro", no_rio, [no_rio.pm / 10], 300)
        for strong in (.02, .05, .10):
            dead = table.dead / (1 + strong) ** (table.pm / 10)
            print(f"  if smoke added {strong:.0%} for each 10 µg/m³, the heat effect would be {100 * (math.exp(table.fit([table.hot], dead)[0]) - 1):+.1f}%")
        print("  the simple count with ordinary days up to 60 days away:")
        counts(load(reach=60), air)
