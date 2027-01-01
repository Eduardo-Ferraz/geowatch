"""Which temperature does each region use? READING.md, published first, says how this is decided. No deaths here.

python choose.py   needs grid.csv.gz, near.csv and stations.csv.gz, writes heat.csv.gz and sources.csv
"""
import csv, gzip, json
from collections import Counter, defaultdict
from datetime import date

import numpy as np

FIRST, DAYS = date(2008, 1, 1), (date(2025, 12, 31) - date(2008, 1, 1)).days + 1
MONTH = np.array([date.fromordinal(FIRST.toordinal() + i).month for i in range(DAYS)])
YEAR = np.array([date.fromordinal(FIRST.toordinal() + i).year for i in range(DAYS)])
place = lambda day: date.fromisoformat(day).toordinal() - FIRST.toordinal()
empty = lambda: np.full(DAYS, np.nan)


def hottest(t, part=0.03):
    """The hottest days: round(part × valid days) of them, and the ties of the last one."""
    valid = np.sort(t[np.isfinite(t)])
    with np.errstate(invalid="ignore"):
        return t >= valid[-round(part * len(valid))]


def matched(station, grid):
    """Share of the hot days of the station that are hot in the grid, one day before or after."""
    hot, wide = hottest(station), hottest(grid)
    wide = wide | np.roll(np.append(wide, False), 1)[:-1] | np.roll(np.insert(wide, 0, False), -1)[1:]
    return (hot & wide).sum() / hot.sum()


def joined(station, grid):
    """The station, and on its empty days the grid moved to its mean and spread in that month of the year."""
    both, out = np.isfinite(station) & np.isfinite(grid), station.copy()
    for m in range(1, 13):
        here, gap = both & (MONTH == m), ~np.isfinite(station) & (MONTH == m)
        out[gap] = (grid[gap] - grid[here].mean()) / grid[here].std() * station[here].std() + station[here].mean()
    return out


def main():
    grid, air, close = defaultdict(empty), defaultdict(empty), defaultdict(list)
    for line in gzip.open("grid.csv.gz", "rt"):
        region, day, t = line.split(",")
        grid[region][place(day)] = float(t)
    for line in gzip.open("stations.csv.gz", "rt"):
        code, day, n, t = line.split(",")
        if int(n) >= 20 and 0 <= place(day) < DAYS:
            air[code][place(day)] = float(t)
    full = {c: sum(np.isfinite(t[YEAR == y]).sum() >= 300 for y in range(2008, 2026)) >= 9 for c, t in air.items()}
    for r in csv.DictReader(open("near.csv")):
        if full.get(r["station"]):
            close[r["region"]].append((float(r["km"]), r["station"]))
    names = {r[0]: r[1] for r in json.load(open("heat-br.json", encoding="utf-8"))["regions"]}
    used = Counter()
    with gzip.open("heat.csv.gz", "wt") as out, open("sources.csv", "w", encoding="utf-8", newline="") as table:
        rows = csv.writer(table)
        rows.writerow(("region", "name", "source", "station", "km", "best_station", "best_share", "nearest_share", "stations", "days_filled"))
        for region in sorted(names):
            t, near = grid[region], sorted(close[region])
            shares = {c: matched(air[c], t) for _, c in near}
            best = max(shares, key=shares.get) if shares else ""
            kind, code, km, filled = "grid, no station" if not near else "grid", "", "", 0
            if near and shares[best] < 0.6:
                (km, code), kind = near[0], "station"
                filled = int((~np.isfinite(air[code])).sum())
                t = joined(air[code], t)
            used[kind] += 1
            rows.writerow((region, names[region], kind, code, km, best, f"{shares[best]:.3f}" if near else "", f"{shares[near[0][1]]:.3f}" if near else "", len(near), filled))
            if not np.isfinite(t).all():
                print(region, names[region], int((~np.isfinite(t)).sum()), "days without temperature")
            for i in np.flatnonzero(np.isfinite(t)):
                out.write(f"{region},{date.fromordinal(FIRST.toordinal() + int(i))},{t[i]:.2f}\n")
    print("::notice::regions by source: " + ", ".join(f"{k} {n}" for k, n in sorted(used.items())) + f"; stations with nine years: {sum(full.values())} of {len(full)}")


if __name__ == "__main__":
    main()
