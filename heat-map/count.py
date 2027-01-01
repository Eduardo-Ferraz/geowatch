"""Deaths on the hottest days in the 510 regions. READING.md, published first, says how each choice was made.

python count.py   needs heat.csv.gz, writes results.csv. Prints only totals of many years, none under 100 deaths
"""
import csv, gzip, io, json, sys, time, urllib.request
from collections import Counter, defaultdict

import numpy as np

from choose import DAYS, FIRST, MONTH, YEAR, hottest, place

SIM = "https://nbg1.your-objectstorage.com/pysus/public/data/ftp/sim/DO/{0}/_/{1}/DO{1}{0}.parquet"
SERIAL = YEAR * 12 + MONTH - 1
PANDEMIC = (SERIAL >= 2020 * 12 + 2) & (SERIAL <= 2022 * 12 + 2)
MONTHS = np.unique(SERIAL[~PANDEMIC])
DOM = np.array([(np.datetime64(str(FIRST)) + i).astype(object).day for i in range(DAYS)])
LONG = np.cumsum([0, 31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
DOY = LONG[MONTH - 1] + DOM - 1  # 0 to 365, with February 29 in every year


def read_deaths(regions, towns):
    import duckdb
    found, notes, index = np.zeros((len(regions), DAYS)), Counter(), {r: i for i, r in enumerate(regions)}
    for state in sorted({t[2] for t in towns.values()}):
        for year in range(2008, 2026):
            for attempt in range(6):
                try:
                    request = urllib.request.Request(SIM.format(year, state), headers={"User-Agent": "Mozilla/5.0 (Tokens4Humanity)"})
                    open("one.parquet", "wb").write(urllib.request.urlopen(request, timeout=180).read())
                    break
                except Exception:
                    if attempt == 5:
                        raise
                    time.sleep(5 * 2 ** attempt)
            rows = duckdb.sql("""select left(trim(CODMUNRES::varchar), 6), try_strptime(lpad(trim(DTOBITO::varchar), 8, '0'), '%d%m%Y')::date::varchar,
                                        coalesce(try_cast(TIPOBITO as double) = 1, false), count(*) from 'one.parquet' group by all""").fetchall()
            before = Counter(notes)
            for town, day, unborn, n in rows:
                notes["records"] += n
                if unborn:
                    notes["fetal"] += n
                elif day is None or not 0 <= place(day) < DAYS:
                    notes["no date in the period"] += n
                elif town not in towns and not (town or "").startswith("53"):
                    notes["no known municipality"] += n
                else:
                    found[index[towns.get(town, towns["530010"])[0]], place(day)] += n
                    notes["counted"] += n
            new = notes - before
            if new["counted"] < 0.9 * (new["records"] - new["fetal"]):  # a file read the wrong way would otherwise pass in silence
                raise SystemExit(f"{state} {year}: too few records could be read")
        print(state, flush=True)
    return found, notes


def window(x, reach):
    """Sum of the days up to `reach` before and after each day, without the day itself."""
    c = np.cumsum(np.pad(x, [(0, 0), (1, 0)]), axis=1)
    i = np.arange(DAYS)
    return c[:, np.minimum(i + reach, DAYS - 1) + 1] - c[:, np.maximum(i - reach, 0)] - x


def season(dead, calm, states):
    """Deaths of ordinary days over the average of the same region and year, by day of the year, 31-day centered average."""
    curve, years = {}, [y for y in range(2008, 2026) if not 2020 <= y <= 2022]
    for s in sorted(set(states)):
        mine, seen, hoped = np.flatnonzero(states == s), np.zeros(366), np.zeros(366)
        for y in years:
            now = YEAR == y
            c, d = calm[np.ix_(mine, now)], dead[np.ix_(mine, now)]
            level = (d * c).sum(1, keepdims=True) / c.sum(1, keepdims=True)
            np.add.at(seen, DOY[now], (d * c).sum(0))
            np.add.at(hoped, DOY[now], (level * c).sum(0))
        ratio = np.divide(seen, hoped, out=np.full(366, np.nan), where=hoped > 0)
        curve[s] = np.nanmean([np.roll(ratio, k) for k in range(-15, 16)], axis=0)
    return curve


def prepare(dead, heat, states, reach=60, part=0.03, seasonal=True, without=None, once=False):
    """For each region and month: deaths and usual deaths of the pairs. And what the range needs."""
    hot = np.array([hottest(t, part) for t in heat])
    near = hot.copy()
    for k in (1, 2, 3):
        near[:, k:] |= hot[:, :-k]
    calm = ~near & ~PANDEMIC
    many = window(calm.astype(float), reach)
    with np.errstate(invalid="ignore", divide="ignore"):
        usual = np.where(many >= 20, window(dead * calm, reach) / many, np.nan)
        if seasonal:
            curve = season(dead, calm, states)
            shape = np.array([curve[s][DOY] for s in states])
            usual *= shape / (window(shape * calm, reach) / many)
    pair = hot.copy()
    pair[:, :-1] &= ~PANDEMIC[:-1] & ~PANDEMIC[1:] & np.isfinite(usual[:, :-1]) & np.isfinite(usual[:, 1:])
    pair[:, -1] = False
    lost = hot.sum(1) - pair.sum(1)
    if without is not None:  # the pairs of this month leave, the usual deaths stay
        pair &= SERIAL != without
    d2 = np.pad(dead[:, :-1] + dead[:, 1:], [(0, 0), (0, 1)])
    u2 = np.pad(np.nan_to_num(usual[:, :-1]) + np.nan_to_num(usual[:, 1:]), [(0, 0), (0, 1)])
    by = np.array([SERIAL == m for m in MONTHS], dtype=float)
    times = pair.astype(int)
    times[:, 1:] += pair[:, :-1]
    pairs = pair.sum(1)
    if once:  # each day of any pair counts one time, in its own month. From here on, one day takes the place of a pair
        pair = times > 0
        times, d2, u2 = pair.astype(int), dead, np.nan_to_num(usual)
    return {"O": (d2 * pair) @ by.T, "E": (u2 * pair) @ by.T, "V": (dead * times ** 2).sum(1), "once": (dead * (times > 0)).sum(1),
            "pairs": pairs, "lost": lost, "pair": pair, "alone": once, "calm": calm, "usual": usual, "d2": d2, "u2": u2}


def draws(n=2000, seed=18):
    return np.random.default_rng(seed).multinomial(len(MONTHS), [1 / len(MONTHS)] * len(MONTHS), size=n).astype(float)


def area(p, rows, weights):
    """Percent above usual, with the range, for the sum of some regions."""
    o, e = p["O"][rows].sum(0), p["E"][rows].sum(0)
    value = 100 * (o.sum() / e.sum() - 1)
    low, high = np.percentile(100 * ((weights @ o) / (weights @ e) - 1), [2.5, 97.5])
    plain = 196 * np.sqrt(p["V"][rows].sum()) / e.sum()
    if plain > (high - low) / 2:
        low, high = value - plain, value + plain
    return value, low, high, p["once"][rows].sum()


precise = lambda a: max(a[0] - a[1], a[2] - a[0]) <= 5 and a[3] >= 100
words = lambda a, start=0: "more deaths" if a[1] > start else "no clear rise" if a[2] < 5 else "cannot tell"


def same_dates(p):
    """The same dates in the other years in which both days were ordinary. It should give about zero."""
    both = p["calm"] & np.isfinite(p["usual"])
    if not p["alone"]:
        both[:, :-1] &= both[:, 1:].copy()
        both[:, -1] = False
    seen = np.zeros((len(both), 366, 3))
    for i, row in enumerate(both):
        for k, x in enumerate((row.astype(float), p["d2"][i] * row, p["u2"][i] * row)):
            np.add.at(seen[i, :, k], DOY, x)
    o = e = 0
    for i, row in enumerate(p["pair"]):
        n, a, b = seen[i, DOY[row]].T
        o, e = o + (a[n > 0] / n[n > 0]).sum(), e + (b[n > 0] / n[n > 0]).sum()
    return 100 * (o / e - 1)


def write(file, title, counts, groups, p, names, between, belongs):
    used, said, said1 = Counter(), Counter(), Counter()
    with open(file, "w", encoding="utf-8", newline="") as out:
        table = csv.writer(out)
        table.writerow(("kind", "code", "name", "percent", "low", "high", "deaths", "hot_days", "shown_area", "shown_code", "shown_percent", "shown_low", "shown_high", "words", "words_if_above_1"))
        for kind, v in counts.items():
            for g, a in v.items():
                # no number of deaths, and one decimal: the small ones could be found by subtracting one area from another
                line = [kind, g, names.get(g) or between.get(g) or g, *([f"{x:.1f}" for x in a[:3]] if a[3] >= 100 else [""] * 3), "100 or more" if a[3] >= 100 else "under 100", int(p["pairs"][groups[kind][g]].sum())]
                if kind == "region":
                    ways = (("region", g), ("intermediate", belongs[g][0]), ("state", belongs[g][1]))
                    best = next(((k, c) for k, c in ways if precise(counts[k][c])), None)
                    a = counts[best[0]][best[1]] if best else None
                    both = [words(a, start) if best else "cannot tell" for start in (0, 1)]
                    used[best[0] if best else "none"] += 1
                    said[both[0]] += 1
                    said1[both[1]] += 1
                    line += [*(best or ("none", "")), *([f"{x:.1f}" for x in a[:3]] if best else [""] * 3), *both]
                table.writerow(line)
    counted = lambda c: ", ".join(f"{k} {n}" for k, n in sorted(c.items()))
    print(f"::notice::{title}, areas shown: {counted(used)}; words: {counted(said)}; words if a rise must start above 1%: {counted(said1)}")


def main():
    towns = {r["code"]: (r["region"], r["intermediate"], r["state"]) for r in csv.DictReader(open("municipalities.csv", encoding="utf-8"))}
    between = {r["intermediate"]: r["intermediate_name"] for r in csv.DictReader(open("municipalities.csv", encoding="utf-8"))}
    names = {r[0]: r[1] for r in json.load(open("heat-br.json", encoding="utf-8"))["regions"]}
    regions = sorted(names)
    belongs = {t[0]: t[1:] for t in towns.values()}
    inter, states = np.array([belongs[r][0] for r in regions]), np.array([belongs[r][1] for r in regions])
    heat, index = np.full((len(regions), DAYS), np.nan), {r: i for i, r in enumerate(regions)}
    for line in gzip.open("heat.csv.gz", "rt"):
        r, day, t = line.split(",")
        heat[index[r], place(day)] = float(t)
    print("days without temperature:", int(np.isnan(heat).sum()))
    dead, notes = read_deaths(regions, towns)
    print(time.strftime("files read on %Y-%m-%d:"), notes["records"], "records,", notes["counted"], "counted")
    left = {k: v for k, v in notes.items() if k not in ("records", "counted")}
    if all(v >= 100 for v in left.values()):  # with one small reason, none is named
        print("left out:", left)
    w, everyone = draws(), np.arange(len(regions))
    show = lambda a: f"{a[0]:+.2f}% ({a[1]:+.2f} to {a[2]:+.2f})"
    groups = {"region": {r: [i] for i, r in enumerate(regions)}, "intermediate": {g: np.flatnonzero(inter == g) for g in sorted(set(inter))},
              "state": {s: np.flatnonzero(states == s) for s in sorted(set(states))}}
    for title, file, once in (("as written", "results.csv", False), ("each day once", "results-once.csv", True)):
        p = prepare(dead, heat, states, once=once)
        print(f"::notice::{title}, country: " + show(area(p, everyone, w)) + f"; pairs {p['pairs'].sum()}, left out {p['lost'].sum()}; same dates when not hot {same_dates(p):+.2f}%")
        counts = {k: {g: area(p, rows, w) for g, rows in v.items()} for k, v in groups.items()}
        write(file, title, counts, groups, p, names, between, belongs)
    tests = {"without November 2023": area(prepare(dead, heat, states, without=2023 * 12 + 10), everyone, w),
             "without November 2023, each day once": area(prepare(dead, heat, states, without=2023 * 12 + 10, once=True), everyone, w)}
    for title, options in (("28 days each side", {"reach": 28}), ("without the season", {"seasonal": False}), ("hottest 5%", {"part": 0.05})):
        q = prepare(dead, heat, states, **options)
        tests[title] = area(q, everyone, w)
        tests[title + ", same dates when not hot"] = (same_dates(q),) * 3
    for title, a in tests.items():
        print("::notice::" + title + ": " + show(a))


if __name__ == "__main__":
    main()
