"""Do more people die in Rio de Janeiro on hot days, in every summer since 2007?

pip install duckdb
python heat_summers.py    first run: about 5 minutes and 150 MB. Later runs: about 1 minute.

Deaths: Ministry of Health, SIM, one record per death, from the copy kept by PySUS (Fiocruz).
Temperature: INMET, yearly files of the automatic stations. Only the stations in the city are read.
"""
import csv, io, os, random, time, urllib.request, zipfile
from collections import defaultdict
from datetime import date, datetime, timedelta
from statistics import mean

import duckdb

SIM = "https://nbg1.your-objectstorage.com/pysus/public/data/ftp/sim/DO/{0}/_/RJ/DORJ{0}.parquet"
INMET = "https://portal.inmet.gov.br/uploads/dadoshistoricos/{0}.zip"
STATIONS = {"A602": "Marambaia", "A621": "Vila Militar", "A636": "Jacarepaguá (since 2017)", "A652": "Copacabana"}
YEARS, HOT, DAY = range(2007, 2026), 35.5, timedelta(days=1)
NAMES = {0: "hot day", 1: "1 day after", 2: "2 days after", 3: "3 days after", None: "all four"}


def ask(url, **headers):
    time.sleep(1)
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Tokens4Humanity)", **headers})
    return urllib.request.urlopen(request, timeout=120)


class Remote(io.RawIOBase):
    """A file on the web, read in pieces, so that a 100 MB archive costs less than 1 MB."""

    def __init__(self, url):
        self.url, self.at = url, 0
        self.size = int(ask(url, Range="bytes=0-0").headers["Content-Range"].split("/")[1])

    def readable(self):
        return True

    seekable = readable

    def tell(self):
        return self.at

    def seek(self, offset, whence=0):
        self.at = offset + (0, self.at, self.size)[whence]
        return self.at

    def readinto(self, space):
        size = min(len(space), self.size - self.at)
        if size <= 0:
            return 0
        data = ask(self.url, Range=f"bytes={self.at}-{self.at + size - 1}").read()
        space[:len(data)] = data
        self.at += len(data)
        return len(data)


def download():
    os.makedirs("weather", exist_ok=True)
    os.makedirs("deaths", exist_ok=True)
    for year in YEARS:
        if not os.path.exists(f"deaths/{year}.parquet"):
            data = ask(SIM.format(year)).read()
            open(f"deaths/{year}.parquet", "wb").write(data)
        if not any(name.startswith(str(year)) for name in os.listdir("weather")):
            archive = zipfile.ZipFile(io.BufferedReader(Remote(INMET.format(year)), 1 << 18))
            found = {code: archive.read(n) for n in archive.namelist() for code in STATIONS if f"_{code}_" in n}
            for code, data in found.items():
                open(f"weather/{year}_{code}.csv", "wb").write(data)


def temperature(codes, least=3):
    """The average of the stations' daily maximum. A station counts with 20 hours or more, a day with 3 stations or more."""
    hours = defaultdict(list)
    for name in os.listdir("weather"):
        code = name[5:9]
        if code not in codes:
            continue
        lines = open(f"weather/{name}", encoding="latin-1").read().split("\n")
        top = next(i for i, x in enumerate(lines) if x.upper().startswith("DATA") and "HORA" in x.upper())
        at = next(i for i, x in enumerate(lines[top].upper().split(";")) if x.startswith("TEMPERATURA M") and "XIMA" in x)
        for line in lines[top + 1:]:
            part = line.split(";")
            if len(part) > at and part[at].strip():
                value = float(part[at].replace(",", "."))
                if -5 < value < 50:  # -9999 means missing
                    local = datetime.strptime(part[0].replace("/", "-") + part[1][:2], "%Y-%m-%d%H") - timedelta(hours=3)
                    hours[local.date(), code].append(value)
    top = defaultdict(list)
    for (day, _), values in hours.items():
        if len(values) >= 20:
            top[day].append(max(values))
    return {day: mean(values) for day, values in top.items() if len(values) >= least}


def deaths(which="true"):
    """Deaths of residents of the city by day. Only counts leave the file."""
    return dict(duckdb.sql(f"""
        select strptime(lpad(DTOBITO, 8, '0'), '%d%m%Y')::date, count(*) from read_parquet('deaths/*.parquet', union_by_name=true)
        where CODMUNRES like '330455%' and ({which}) group by 1""").fetchall())


class Study:
    def __init__(self, heat, dead, hot=HOT, window=15, skip=lambda day: False):
        self.heat, self.dead, self.window = heat, dead, window
        peaks = sorted(d for d, t in heat.items() if t >= hot and d in dead)
        self.since = {d: 0 for d in peaks}  # days since the last hot day, up to 3
        for d in peaks:
            for k in (1, 2, 3):
                if d + k * DAY in self.since and self.since[d + k * DAY] == 0:
                    break
                self.since[d + k * DAY] = k
        self.waves = []  # hot days at most 3 days apart are one wave
        for d in peaks:
            if self.waves and (d - self.waves[-1][-1]).days <= 3:
                self.waves[-1].append(d)
            else:
                self.waves.append([d])
        self.waves = [w for w in self.waves if not any(map(skip, w))]
        self.rows = []
        for w in self.waves:
            days = sorted({d + k * DAY for d in w for k in range(4)})
            self.rows.append([(self.since[d], dead[d], e) for d in days if d in dead and (e := self.usual(d))])

    def usual(self, day):
        """Average deaths up to 15 days before and after, without hot days, the 3 days after them and days with no reading.
        With fewer than 8 days left there is no fair comparison, and the day is not used."""
        around = [day + k * DAY for k in range(-self.window, self.window + 1) if k]
        around = [self.dead[d] for d in around if d in self.dead and d in self.heat and d not in self.since]
        return mean(around) if len(around) >= 8 else None

    def extra(self, rows, k=None):
        pairs = [(n, e) for wave in rows for since, n, e in wave if k is None or since == k]
        return 100 * (sum(n for n, _ in pairs) / sum(e for _, e in pairs) - 1) if pairs else None

    def used(self, rows):
        return sum(since == 0 for wave in rows for since, _, _ in wave)

    def show(self, title, draws=1000):
        draw = random.Random(7)
        samples = [draw.choices(self.rows, k=len(self.rows)) for _ in range(draws)]
        total = lambda rows: sum(n - e for wave in rows for _, n, e in wave)
        low, high = sorted(map(total, samples))[draws // 40], sorted(map(total, samples))[-draws // 40 - 1]
        print(f"\n{title}: {sum(map(len, self.waves))} hot days in {len(self.waves)} waves, {self.used(self.rows)} of them compared,"
              f" {total(self.rows):.0f} deaths above the usual (95% range {low:.0f} to {high:.0f})")
        for k, name in NAMES.items():
            spread = sorted(self.extra(s, k) for s in samples)
            print(f"  {name}: {self.extra(self.rows, k):+.1f}% (95% range {spread[draws // 40]:+.1f} to {spread[-draws // 40 - 1]:+.1f})")
        both = self.pairs()
        print(f"  each hot day with the day after it: {self.extra(both):+.1f}%, {sum(map(len, both))} hot days")

    def pairs(self):
        """Each hot day together with the next day, as in the second reply of the thread. A day inside a wave counts twice."""
        return [[(0, self.dead[d] + self.dead[d + DAY], self.usual(d) + self.usual(d + DAY)) for d in w
                 if d + DAY in self.dead and self.usual(d) and self.usual(d + DAY)] for w in self.waves]

    def before(self, draws=2000):
        """The day before the first hot day of each wave, next to ordinary days of the same month and temperature (0.5 °C)
        that no hot day followed. Is it special, or only warm?"""
        plain = lambda d: d in self.heat and d in self.dead and d not in self.since and self.usual(d)
        eves = [w[0] - DAY for w in self.waves if plain(w[0] - DAY)]
        calm = [d for d in self.heat if plain(d) and d + DAY in self.heat and d + DAY not in self.since]
        rows = []
        for d in eves:
            twins = [x for x in calm if x.month == d.month and abs(self.heat[x] - self.heat[d]) <= 0.5]
            if len(twins) >= 3:
                rows.append((self.dead[d], self.usual(d), self.extra([[(0, self.dead[x], self.usual(x)) for x in twins]])))
        both = lambda rows: (100 * (sum(r[0] for r in rows) / sum(r[1] for r in rows) - 1), mean(r[2] for r in rows))
        draw = random.Random(7)
        gaps = sorted(a - b for a, b in (both(draw.choices(rows, k=len(rows))) for _ in range(draws)))
        eve, twin = both(rows)
        print(f"\nThe day before a wave: {len(rows)} of {len(eves)} days, {mean(self.heat[d] for d in eves):.1f} °C on average, {eve:+.1f}%")
        print(f"  days of the same month and temperature, with no hot day after: {twin:+.1f}%")
        print(f"  difference: {eve - twin:+.1f} (95% range {gaps[draws // 40]:+.1f} to {gaps[-draws // 40 - 1]:+.1f})")

    def ordinary(self, k, draws=2000):
        """The same dates of the calendar in other years, when it was not hot: how much do deaths vary by chance?"""
        draw, options = random.Random(7), []
        for day, since in self.since.items():
            if since == k and day in self.dead:
                others = [date(y, day.month, day.day) for y in YEARS if (day.month, day.day) != (2, 29)]
                options.append([(self.dead[d], e) for d in others
                                if d in self.heat and d in self.dead and d not in self.since and (e := self.usual(d))])
        means = []
        for _ in range(draws):
            picked = [draw.choice(o) for o in options if o]
            means.append(100 * (sum(n for n, _ in picked) / sum(e for _, e in picked) - 1))
        means.sort()
        return means[draws // 40], means[-draws // 40 - 1], means[-1]


def second_reply(heat, dead, hot=None, count=None):
    """The rules of the second reply: 2012 on, 28 days, no pandemic, no November 2023. With count, that many of the hottest days."""
    pandemic = lambda d: (2020, 3) <= (d.year, d.month) <= (2022, 3)
    known = {d: t for d, t in heat.items() if d.year > 2011 and d in dead and (d.year, d.month) != (2023, 11)}
    open_days = sorted((t for d, t in known.items() if not pandemic(d)), reverse=True)
    hot = hot or open_days[count - 1]
    near = {d + k * DAY for d, t in known.items() if t >= hot for k in range(4)}
    calm = {d for d in known if d not in near and not pandemic(d) and all(d - k * DAY in known for k in (1, 2, 3))}

    def usual(day):
        around = [dead[day + k * DAY] for k in range(-28, 29) if k and day + k * DAY in calm]
        return mean(around) if len(around) >= 20 else None

    pairs = [(dead[d] + dead[d + DAY], a + b) for d, t in known.items() if t >= hot and not pandemic(d) and d + DAY in dead
             and (d + DAY).timetuple()[:2] != (2023, 11) and (a := usual(d)) and (b := usual(d + DAY))]
    print(f"  {hot:.2f} °C or more: {len(pairs)} hot days, {100 * (sum(n for n, _ in pairs) / sum(e for _, e in pairs) - 1):+.1f}% over the two days")
    return sum(t >= hot for t in open_days)


if __name__ == "__main__":
    download()
    heat, dead = temperature(STATIONS), deaths()
    november = lambda d: (d.year, d.month) == (2023, 11)
    assert sum(n for d, n in dead.items() if d.year == 2023) == 57145 and dead[date(2023, 11, 18)] == 228  # as in the first check
    print(f"{len(heat)} of {len(dead)} days with temperature, {sum(dead.values())} deaths")
    study = Study(heat, dead)
    study.show("All years", 2000)
    Study(heat, dead, skip=november).show("Without November 2023", 2000)
    only = lambda d: d.year != 2023
    Study(heat, dead, skip=only).show("Only 2023", 2000)
    Study(heat, dead, skip=lambda d: only(d) or november(d)).show("Only 2023, without November", 2000)
    print("\nUsual range: the same dates in other years, when it was not hot")
    for k in range(4):
        low, high, most = study.ordinary(k)
        print(f"  {NAMES[k]}: {low:+.1f}% to {high:+.1f}%, highest of 2,000 draws {most:+.1f}%")
    print("\nBy summer, July to June: hot days compared, extra deaths on hot days")
    for year in range(2008, 2027):
        mine = [r for w, r in zip(study.waves, study.rows) if w[0].year + (w[0].month > 6) == year]
        if mine:
            print(f"  {year - 1}/{year % 100:02d}: {study.used(mine)}, {study.extra(mine, 0):+.1f}%")
    print("\nBy temperature, October to March, without the 3 days after a hot day")
    for low, high in ((0, 30), (30, 33), (33, 35.5), (35.5, 38), (38, 60)):
        pairs = [(dead[d], e) for d, t in heat.items() if low <= t < high and d in dead
                 and d.month in (10, 11, 12, 1, 2, 3) and study.since.get(d, 0) == 0 and (e := study.usual(d))]
        print(f"  {low} to {high} °C: {len(pairs)} days, {100 * (sum(n for n, _ in pairs) / sum(e for _, e in pairs) - 1):+.1f}%")
    age = "left(IDADE, 1) = '5' or (left(IDADE, 1) = '4' and try_cast(substr(IDADE, 2) as int) >= 65)"
    Study(heat, deaths(age)).show("Aged 65 or more")
    Study(heat, deaths(f"not coalesce({age}, false)")).show("Under 65, or age unknown")
    Study(heat, deaths("not regexp_matches(coalesce(CAUSABAS, ''), '^[VWXY]')")).show("Without accidents and violence")
    Study(heat, dead, skip=lambda d: d.year in (2020, 2021)).show("Without 2020 and 2021")
    Study(heat, dead, window=10).show("Compared with 10 days before and after")
    Study(heat, dead, window=21).show("Compared with 21 days before and after")
    print("\nTests added after reading the second reply in the thread, all without November 2023")
    parts = {"2007 to 2011": lambda d: d.year < 2012, "2012 to 2025": lambda d: d.year > 2011,
             "March 2020 to March 2022": lambda d: date(2020, 3, 1) <= d <= date(2022, 3, 31),
             "December to February": lambda d: d.month in (12, 1, 2), "March to November": lambda d: d.month not in (12, 1, 2)}
    for name, keep in parts.items():
        Study(heat, dead, skip=lambda d: november(d) or not keep(d)).show(name)
    calm = [d for d in dead if d in heat and d not in study.since]
    weekday = {w: mean(dead[d] for d in calm if d.weekday() == w) / mean(dead[d] for d in calm) for w in range(7)}
    Study(heat, {d: n / weekday[d.weekday()] for d, n in dead.items()}, skip=november).show("Adjusted for the day of the week")
    Study(heat, dead, skip=november).before()
    print("\nWith the rules of the second reply: first with its station, then with the average of the stations and as many hot days")
    alone = temperature({"A621"}, 1)
    second_reply(heat, dead, count=second_reply(alone, dead, hot=38))
    outside = lambda d: november(d) or d.year < 2012 or date(2020, 3, 1) <= d <= date(2022, 3, 31)
    Study(alone, dead, hot=38, window=28, skip=outside).before()
    limit = sorted(heat.values())[int(0.95 * len(heat))]
    Study(heat, dead, hot=limit).show(f"The hottest 5% of days, {limit:.1f} °C or more")
    Study(temperature(set(STATIONS) - {"A636"}), dead).show("Only the three stations open since 2007")
