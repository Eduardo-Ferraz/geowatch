"""Do more people die on hot days in other Brazilian capitals? RULE.md, published first, says how this is decided.

python weather.py            reads the stations (about 20 minutes, one request per second)
python capitals.py choose    applies the rule to the stations. Uses temperature only
python capitals.py rio       checks the method against the published Rio number
python capitals.py           downloads the deaths of the chosen capitals and compares
"""
import os, random, sys, urllib.request
from collections import defaultdict
from datetime import date, timedelta
from statistics import mean

import duckdb

from weather import CAPITALS, YEARS, highs

SIM = "https://nbg1.your-objectstorage.com/pysus/public/data/ftp/sim/DO/{0}/_/{1}/DO{1}{0}.parquet"
CODES = {"AC": 120040, "AL": 270430, "AP": 160030, "AM": 130260, "BA": 292740, "CE": 230440, "DF": 530010, "ES": 320530, "GO": 520870,
         "MA": 211130, "MT": 510340, "MS": 500270, "MG": 310620, "PA": 150140, "PB": 250750, "PR": 410690, "PE": 261160, "PI": 221100,
         "RJ": 330455, "RN": 240810, "RS": 431490, "RO": 110020, "RR": 140010, "SC": 420540, "SP": 355030, "SE": 280030, "TO": 172100}
DAY, OLD = timedelta(days=1), "left(IDADE, 1) = '5' or (left(IDADE, 1) = '4' and try_cast(substr(IDADE, 2) as int) >= 65)"
pandemic = lambda d: (2020, 3) <= (d.year, d.month) <= (2022, 3)
november = lambda d: (d.year, d.month) == (2023, 11)
percent = lambda pairs: 100 * (sum(n for n, _ in pairs) / sum(e for _, e in pairs) - 1)


def stations():
    """Highest temperature of each day with 20 readings or more. Kept in daily.csv after the first time."""
    heat = defaultdict(dict)
    if not os.path.exists("daily.csv"):
        with open("daily.part", "w") as out:
            for name in sorted(os.listdir("capitals")):
                if name.endswith(".csv"):
                    _, state, code = name[:-4].split("_")
                    for d, (n, t) in sorted(highs(open(f"capitals/{name}", "rb").read(), state).items()):
                        if n >= 20 and d.year in YEARS:
                            out.write(f"{state},{code},{d},{t}\n")
        os.replace("daily.part", "daily.csv")
    for line in open("daily.csv"):
        state, code, day, high = line.split(",")
        heat[state, code][date.fromisoformat(day)] = float(high)
    return heat


def choose(heat, show=True):
    chosen = {}
    for state in CAPITALS:
        mine = {code: days for (s, code), days in heat.items() if s == state}
        if not mine:
            print(f"{CAPITALS[state]}: no station") if show else None
            continue
        code = max(mine, key=lambda c: len(mine[c]))
        full = sum(sum(d.year == y for d in mine[code]) >= 300 for y in YEARS)
        hot = sum(t >= 38 for t in mine[code].values())
        enters = full >= 10 and hot >= 30
        if show:
            print(f"{CAPITALS[state]} {code}: {len(mine[code])} valid days, {full} years with 300 or more, {hot} days of 38 °C or more{', ENTERS' if enters else ''}")
        if enters:
            chosen[state] = mine[code]
    return chosen


def deaths(state, which="true"):
    os.makedirs("deaths", exist_ok=True)
    for year in YEARS:
        name = f"deaths/{state}{year}.parquet"
        if not os.path.exists(name):
            request = urllib.request.Request(SIM.format(year, state), headers={"User-Agent": "Mozilla/5.0 (Tokens4Humanity)"})
            data = urllib.request.urlopen(request, timeout=120).read()
            open(name + ".part", "wb").write(data)
            os.replace(name + ".part", name)
    return dict(duckdb.sql(f"""
        select strptime(lpad(DTOBITO, 8, '0'), '%d%m%Y')::date as day, count(*) from read_parquet('deaths/{state}*.parquet', union_by_name=true)
        where CODMUNRES like '{CODES[state]}%' and ({which}) group by 1 having year(day) between 2012 and 2025""").fetchall())


class City:
    def __init__(self, heat, dead, hot=None, skip=lambda d: False, reach=28):
        self.dead, self.reach = dead, reach
        self.heat = {d: t for d, t in heat.items() if d in dead and not skip(d)}
        self.hot = hot or sorted(self.heat.values(), reverse=True)[round(0.03 * len(self.heat)) - 1]
        peaks = sorted(d for d, t in self.heat.items() if t >= self.hot)
        near = {d + k * DAY for d in peaks for k in range(4)}
        self.calm = {d for d in self.heat if d not in near and not pandemic(d) and all(d - k * DAY in self.heat for k in (1, 2, 3))}
        self.memory, self.waves, last = {}, [], None
        for d in peaks:
            pair = None if pandemic(d) or skip(d + DAY) else self.pair(d)
            if last is None or (d - last).days > 3:
                self.waves.append([])
            last = d
            if pair:
                self.waves[-1].append((d, pair))
        self.waves = [w for w in self.waves if w]
        self.all = sum(not pandemic(d) for d in peaks)

    def usual(self, day):
        if day not in self.memory:
            around = [self.dead[day + k * DAY] for k in range(-self.reach, self.reach + 1) if k and day + k * DAY in self.calm]
            self.memory[day] = mean(around) if len(around) >= 20 else None
        return self.memory[day]

    def pair(self, day):
        if day in self.dead and day + DAY in self.dead and self.usual(day) and self.usual(day + DAY):
            return self.dead[day] + self.dead[day + DAY], self.usual(day) + self.usual(day + DAY)

    def pairs(self, waves=None):
        return [p for w in (waves or self.waves) for _, p in w]

    def drawn(self, draw):
        return self.pairs(draw.choices(self.waves, k=len(self.waves)))

    def quiet(self, draw, draws=300):
        """The same dates of the calendar in other years, when it was not hot. It should give about zero."""
        options = []
        for w in self.waves:
            for d, _ in w:
                others = [date(y, d.month, d.day) for y in YEARS if (d.month, d.day) != (2, 29)]
                options.append([p for x in others if x in self.calm and x + DAY in self.calm and (p := self.pair(x))])
        options = [o for o in options if o]
        found = sorted(percent([draw.choice(o) for o in options]) for _ in range(draws))
        return found[len(found) // 2], found[draws // 40], found[-draws // 40 - 1]


def report(title, cities, draws=2000, quiet=False):
    draw, all_draws = random.Random(7), []
    print(f"\n{title}")
    for state, city in cities.items():
        found = sorted(percent(city.drawn(draw)) for _ in range(draws))
        pairs = city.pairs()
        line = (f"  {CAPITALS[state]}: {city.hot:.1f} °C or more, {len(pairs)} of {city.all} hot days in {len(city.waves)} waves, {percent(pairs):+.1f}% "
                f"(95% range {found[draws // 40]:+.1f} to {found[-draws // 40 - 1]:+.1f}), {mean(e for _, e in pairs) / 2:.0f} deaths on a usual day")
        if quiet:
            middle, low, high = city.quiet(draw)
            line += f" | not hot: {middle:+.1f}% ({low:+.1f} to {high:+.1f})"
        print(line, flush=True)
    if len(cities) > 1:
        for _ in range(draws):
            parts = [city.drawn(draw) for city in cities.values()]
            all_draws.append((percent(sum(parts, [])), mean(map(percent, parts))))
        parts = [city.pairs() for city in cities.values()]
        for name, value, k in (("all deaths together", percent(sum(parts, [])), 0), ("plain average of the cities", mean(map(percent, parts)), 1)):
            found = sorted(x[k] for x in all_draws)
            print(f"  {name}: {value:+.1f}% (95% range {found[draws // 40]:+.1f} to {found[-draws // 40 - 1]:+.1f})")


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    heat = stations()
    if step != "rio":
        chosen = choose(heat)
    if step == "choose":
        sys.exit()
    rio = {"RJ": City(heat["RJ", "A621"], deaths("RJ"), 38)}
    report("Rio de Janeiro, Vila Militar. The published number is +10.8% on 144 hot days", rio)
    assert round(percent(rio["RJ"].pairs()), 1) == 10.8 and len(rio["RJ"].pairs()) == 144
    if step == "rio":
        sys.exit()
    others = {s: t for s, t in chosen.items() if s != "RJ"}
    dead = {s: deaths(s) for s in others}
    report("MAIN TEST. The hottest 3% of the days of each city", {s: City(t, dead[s]) for s, t in others.items()}, quiet=True)
    report("Second test. 38 °C or more", {s: City(t, dead[s], 38) for s, t in others.items()})
    report("Added later, see RULE.md. The hottest 3%, usual days from 60 days each side", {s: City(t, dead[s], reach=60) for s, t in others.items()}, quiet=True)
    report("The hottest 3%, without November 2023", {s: City(t, dead[s], skip=november) for s, t in others.items()})
    report("The hottest 3%, aged 65 or more", {s: City(t, deaths(s, OLD)) for s, t in others.items()})
    report("For comparison: Rio de Janeiro, the hottest 3%", {"RJ": City(heat["RJ", "A621"], deaths("RJ"))}, quiet=True)
