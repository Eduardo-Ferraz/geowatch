"""What did a city already know about its dengue cases each week? RULE.md, published first, says how this is decided.

pip install duckdb numpy
python cases.py     counts by date, about 7 minutes
python known.py     the three tests. Needs capitals/, written by ../other-cities/weather.py
"""
import csv, glob, math, os, random, statistics, sys
from collections import defaultdict
from datetime import date, timedelta

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "other-cities"))
from cases import CITIES
from weather import WEST, local_day

STATIONS = {"330455": "RJ_A621", "355030": "SP_A701", "310620": "MG_A521", "530010": "DF_A001", "230440": "CE_A305", "130260": "AM_A101"}
START = date(2013, 12, 29)  # a Sunday, first day of epidemiological week 1 of 2014
week = lambda d: (d - START).days // 7
sunday = lambda w: START + timedelta(days=7 * w)
FIRST, LAST, AHEAD = week(date(2022, 1, 2)), week(date(2025, 12, 28)), 4  # the 209 weeks of 2022 to 2025
assert LAST - FIRST + 1 == 209


class Cases:
    def __init__(self, rows):
        self.typed, self.final, self.never = defaultdict(lambda: defaultdict(int)), defaultdict(int), 0
        self.bulk, self.lost = defaultdict(int), 0
        for r in rows:
            n = int(r["n"])
            if not r["onset"] or not date(2013, 12, 29) <= date.fromisoformat(r["onset"]) <= date(2026, 12, 31):
                self.lost += n
                continue
            w = week(date.fromisoformat(r["onset"]))
            self.final[w] += n
            if r["typed"]:
                self.typed[w][week(date.fromisoformat(r["typed"]))] += n
                self.bulk[r["typed"]] += n
            elif FIRST <= w <= LAST:
                self.never += n

    def known(self, w, at):
        """Cases with first symptoms in week w that had been typed by the end of week `at`."""
        return sum(n for t, n in self.typed[w].items() if t <= at)

    def share(self, age, at):
        """Share usually typed `age` weeks after the end of a week, seen from the end of week `at`."""
        early = late = 0
        for u in range(at - 33, at - 7):
            early, late = early + self.known(u, u + age), late + self.known(u, at)
        return early / late if early else None

    def corrected(self, age, at):
        share = self.share(age, at)
        return self.known(at - age, at) / share if share else self.known(at - age, at)


def weather(station):
    """Average daily high and rain of each week, from days with 20 readings or more."""
    state, high, rain = station[:2], {}, {}
    for name in sorted(glob.glob(f"capitals/*_{station}.csv")):
        lines = open(name, encoding="latin-1").read().split("\n")
        top = next(i for i, x in enumerate(lines) if x.upper().startswith("DATA") and "HORA" in x.upper())
        head = lines[top].upper().split(";")
        hot = next(i for i, x in enumerate(head) if x.startswith("TEMPERATURA M") and "XIMA" in x)
        wet = next(i for i, x in enumerate(head) if x.startswith("PRECIPITA"))
        days = defaultdict(lambda: ([], []))
        for line in lines[top + 1:]:
            part = line.split(";")
            if len(part) > hot:
                day = days[local_day(part[0], int(part[1][:2]) < WEST.get(state, 3))]
                for i, low, top_value in ((hot, -5, 50), (wet, -0.01, 200)):
                    if part[i].strip() and low < (value := float(part[i].replace(",", "."))) < top_value:
                        day[i == wet].append(value)
        high.update({d: max(a) for d, (a, _) in days.items() if len(a) >= 20})
        rain.update({d: sum(b) for d, (_, b) in days.items() if len(b) >= 20})
    return high, rain


def four_weeks(series, last):
    """Average of the 28 days that end with week `last`. At least 14 of them must be there."""
    values = [series[d] for k in range(28) if (d := sunday(last) + timedelta(days=6 - k)) in series]
    return statistics.mean(values) if len(values) >= 14 else None


def inputs(city, sky, at):
    """What the models may see at the end of week `at`. None where the station has too many gaps."""
    turn = 2 * math.pi * ((sunday(at + AHEAD) + timedelta(days=3)).timetuple().tm_yday - 1) / 365.25
    base = [1] + [math.log1p(city.corrected(age, at)) for age in (0, 2, 4)] + [math.sin(turn), math.cos(turn)]
    extra = [four_weeks(s, at - back) for s in sky for back in (0, 4)]
    return (base, base + extra) if None not in extra else None


def main():
    rows = defaultdict(list)
    for name in sorted(glob.glob("cases/*.csv")):
        for r in csv.DictReader(open(name, encoding="utf-8")):
            rows[r["city"]].append(r)
    cities = {name: Cases(rows[code]) for code, name in CITIES.items()}
    skies = {name: weather(STATIONS[code]) for code, name in CITIES.items()}
    span = range(FIRST, LAST + 1)

    print("THE RECORDS, weeks of 2022 to 2025")
    for name, c in cities.items():
        total = sum(c.final[w] for w in span)
        days = sorted(((n, d) for d, n in c.bulk.items() if FIRST <= week(date.fromisoformat(d)) <= LAST + 52), reverse=True)[:3]
        print(f"  {name}: {total:,} cases, {100 * c.never / total:.1f}% without a typing date | busiest typing days", ", ".join(f"{d} {100 * n / total:.1f}%" for n, d in days))

    print("\nTEST 1. Share of the final count already typed, weeks with 20 cases or more: middle value (middle half)")
    print("  city | weeks | end of the week | 1 week later | 2 | 3 | 4 | 8")
    for name, c in cities.items():
        big = [w for w in span if c.final[w] >= 20]
        cells = []
        for age in (0, 1, 2, 3, 4, 8):
            q = statistics.quantiles([100 * c.known(w, w + age) / c.final[w] for w in big], n=4)
            cells.append(f"{q[1]:.0f}% ({q[0]:.0f} to {q[2]:.0f})")
        print(f"  {name} | {len(big)} |", " | ".join(cells))

    print("\nTEST 2. Four weeks from now will be like this week. Average error in cases a week")
    print("  city | average week | final numbers | typed by then | corrected | weeks where the final numbers missed by less than typed")
    kind = works = 0
    for name, c in cities.items():
        pairs = [(c.final[w], c.final[w - AHEAD], c.known(w - AHEAD, w - AHEAD), c.corrected(0, w - AHEAD)) for w in span]
        errors = [statistics.mean(abs(p[0] - p[k]) for p in pairs) for k in (1, 2, 3)]
        kind, works = kind + (errors[1] > errors[0]), works + (errors[2] < errors[1])
        print(f"  {name} | {statistics.mean(p[0] for p in pairs):,.0f} |", " | ".join(f"{e:,.0f}" for e in errors),
              f"| {sum(abs(p[0] - p[1]) < abs(p[0] - p[2]) for p in pairs)} of {len(pairs)}")
    print(f"  too kind in {kind} of 6 cities, correction works in {works} of 6")

    print("\nTEST 3. Models four weeks ahead. Average distance between logarithms, and in cases a week")
    print("  city | weeks compared | simple guess, corrected | cases only | with weather | the same three, in cases a week")
    helps, beats, gaps = 0, [0, 0], defaultdict(list)
    for name, c in cities.items():
        seen = {at: inputs(c, skies[name], at) for at in range(week(date(2014, 10, 5)), LAST - AHEAD + 1)}
        logs, counts = [[], [], []], [[], [], []]
        for year in range(2022, 2026):
            until = week(date(year, 1, 1)) - 26
            train = [at for at, x in seen.items() if x and at + AHEAD <= until]
            fits = [np.linalg.lstsq(np.array([seen[at][k] for at in train]), np.array([math.log1p(c.final[at + AHEAD]) for at in train]), rcond=None)[0] for k in (0, 1)]
            for at in range(FIRST - AHEAD, LAST - AHEAD + 1):
                if (sunday(at + AHEAD) + timedelta(days=3)).year == year and seen.get(at):
                    true = c.final[at + AHEAD]
                    guesses = [math.log1p(c.corrected(0, at))] + [float(np.dot(seen[at][k], fits[k])) for k in (0, 1)]
                    for k, g in enumerate(guesses):
                        logs[k].append(abs(g - math.log1p(true)))
                        counts[k].append(abs(math.expm1(g) - true))
                    gaps[at].append(logs[2][-1] - logs[1][-1])
        mean_log = [statistics.mean(x) for x in logs]
        helps += mean_log[2] < mean_log[1]
        beats = [b + (mean_log[k + 1] < mean_log[0]) for k, b in enumerate(beats)]
        print(f"  {name} | {len(logs[0])} |", " | ".join(f"{x:.3f}" for x in mean_log), "|", " / ".join(f"{statistics.mean(x):,.0f}" for x in counts))
    weeks, draw, found = sorted(gaps), random.Random(7), []
    blocks = [weeks[i:i + 13] for i in range(0, len(weeks), 13)]
    for _ in range(2000):
        picked = [g for b in draw.choices(blocks, k=len(blocks)) for w in b for g in gaps[w]]
        found.append(statistics.mean(picked))
    found.sort()
    middle = statistics.mean(g for v in gaps.values() for g in v)
    print(f"  weather lowers the error in {helps} of 6 cities | difference for all {middle:+.4f} (95% range {found[50]:+.4f} to {found[-51]:+.4f})")
    print(f"  better than the simple guess: cases only in {beats[0]} of 6, with weather in {beats[1]} of 6")


if __name__ == "__main__":
    main()
