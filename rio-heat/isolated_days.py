"""The day before an isolated hot day: is it special, or only warm? Run in the folder where heat_summers.py saved its files."""
import random
from datetime import date
from statistics import mean

from heat_summers import DAY, HOT, STATIONS, Study, deaths, temperature


def test(name, heat, hot, near, window, skip):
    """Isolated: no day from 3 before to 3 after reached `near`, except the next day. Differences are deaths a day."""
    study, draw = Study(heat, dead, hot=hot, window=window, skip=skip), random.Random(7)
    isolated = [d for wave in study.waves for d in wave
                if d + DAY in heat and all(heat.get(d + k * DAY, 99) < near for k in (-3, -2, -1, 2, 3))]
    plain = lambda d: d in heat and d in dead and d not in study.since and study.usual(d)
    calm = [d for d in heat if plain(d) and d + DAY in heat and d + DAY not in study.since]
    eves = [d - DAY for d in isolated if plain(d - DAY)]

    def show(values):
        draws = sorted(mean(draw.choices(values, k=len(values))) for _ in range(2000))
        return f"{mean(values):+.1f} (95% range {draws[50]:+.1f} to {draws[-51]:+.1f}), {len(values)} days"

    print(f"{name}: {len(isolated)} isolated hot days, the day before has {mean(heat[d] for d in eves):.1f} °C on average")
    print("  above the usual:", show([dead[d] - study.usual(d) for d in eves]))
    for gap in (0.5, 1):
        rows = []
        for d in eves:
            twins = [x for x in calm if x.month == d.month and abs(heat[x] - heat[d]) <= gap + 1e-9]
            if len(twins) >= 3:
                rows.append(dead[d] - study.usual(d) - mean(dead[x] - study.usual(x) for x in twins))
        print(f"  above ordinary days of the same month and temperature, within {gap} °C:", show(rows))


dead = deaths()
november = lambda d: (d.year, d.month) == (2023, 11)
second = lambda d: november(d) or d.year < 2012 or date(2020, 3, 1) <= d <= date(2022, 3, 31)
test("Vila Militar, 38 °C, 28 days, rules of the second reply", temperature({"A621"}, 1), 38, 36, 28, second)
test("Average of the stations, 35.5 °C, 15 days, 2007 to 2025", temperature(STATIONS), HOT, HOT - 2, 15, november)
