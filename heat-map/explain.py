"""Why do the two counts differ? Written AFTER reading pull request 93. It changes one choice at a time.

python explain.py OWN.csv FINAL.csv   their two tables. Prints only how many areas agree and how far apart they are
"""
import csv, gzip, json, sys
from collections import defaultdict

import numpy as np

import count as c
from choose import DAYS, FIRST, YEAR, hottest, joined, place


def waves(dead, calm, states):
    """The season as three waves a year, fitted together with one level for each year of the state."""
    turn = 2 * np.pi * c.DOY / 366
    shape = np.column_stack([f(k * turn) for k in (1, 2, 3) for f in (np.cos, np.sin)])
    curve, size = {}, dead.mean(1, keepdims=True)
    for s in sorted(set(states)):
        mine = np.flatnonzero(states == s)
        y, n = (dead[mine] * calm[mine]).sum(0), (size[mine] * calm[mine]).sum(0)
        ok = n > 0
        x = np.column_stack([shape, *[(YEAR == a).astype(float) for a in np.unique(YEAR[ok])]])[ok]
        b = np.zeros(x.shape[1])
        for _ in range(30):
            hoped = n[ok] * np.exp(x @ b)
            b += np.linalg.solve(x.T @ (x * hoped[:, None]), x.T @ (y[ok] - hoped))
        whole = np.exp(np.column_stack([f(k * 2 * np.pi * np.arange(366) / 366) for k in (1, 2, 3) for f in (np.cos, np.sin)]) @ b[:6])
        curve[s] = whole
    return curve


def other_source(grid, near, least):
    """The source of a region with nine years counted as 3,285 days, days compared only when the station read, and gaps filled by rank."""
    air = defaultdict(lambda: np.full(DAYS, np.nan))
    for line in gzip.open("stations.csv.gz", "rt"):
        code, day, n, t = line.split(",")
        if int(n) >= least and 0 <= place(day) < DAYS:
            air[code][place(day)] = float(t)
    good = {k for k, t in air.items() if np.isfinite(t).sum() >= 9 * 365}
    heat, kind = {}, {}
    for region, t in grid.items():
        close = [s for _, s in sorted(near[region]) if s in good]
        best = 0
        for s in close:
            known = np.isfinite(air[s])
            hot, wide = hottest(air[s]), hottest(np.where(known, t, np.nan))
            around = wide.copy()
            around[1:] |= wide[:-1]
            around[:-1] |= wide[1:]
            best = max(best, (hot & around).sum() / hot.sum())
        kind[region] = "none" if not close else "grid" if best >= 0.6 else "station"
        heat[region] = t
        if kind[region] == "station":
            s = air[close[0]]
            known = np.isfinite(s)
            heat[region] = np.where(known, s, np.interp(t, np.sort(t[known]), np.sort(s[known])))
    return heat, kind


def main():
    own, final = ({(r.get("level") if "code" in r else "region", r.get("code") or r["region"]): r for r in csv.DictReader(open(f, encoding="utf-8"))} for f in sys.argv[1:3])
    towns = {r["code"]: (r["region"], r["intermediate"], r["state"]) for r in csv.DictReader(open("municipalities.csv", encoding="utf-8"))}
    regions = sorted(r[0] for r in json.load(open("heat-br.json", encoding="utf-8"))["regions"])
    belongs, index = {t[0]: t[1:] for t in towns.values()}, {r: i for i, r in enumerate(regions)}
    inter, states = (np.array([belongs[r][k] for r in regions]) for k in (0, 1))
    grid, ours = {r: np.full(DAYS, np.nan) for r in regions}, np.full((510, DAYS), np.nan)
    for file, put in (("grid.csv.gz", grid), ("heat.csv.gz", None)):
        for line in gzip.open(file, "rt"):
            r, day, t = line.split(",")
            if 0 <= place(day) < DAYS:
                (put[r] if put else ours[index[r]])[place(day)] = float(t)
    near = defaultdict(list)
    for r in csv.DictReader(open("near.csv")):
        near[r["region"]].append((float(r["km"]), r["station"]))
    dead, _ = c.read_deaths(regions, towns)
    w, seasons = c.draws(), {"31 days": c.season, "waves": waves}
    groups = {**{("region", r): [i] for i, r in enumerate(regions)}, **{("middle", g): np.flatnonzero(inter == g) for g in set(inter)}, **{("state", s): np.flatnonzero(states == s) for s in set(states)}}
    sources = {"our source": (ours, None)}
    for title, least in (("their source", 1), ("their source, 20 readings or more", 20)):
        heat, kind = other_source(grid, near, least)
        theirs = lambda r: {"g": "grid", "s": "station"}[final["region", r]["temperature"][0]] if "no station" not in final["region", r]["temperature"] else "none"
        print(f"::notice::{title}: grid {sum(k == 'grid' for k in kind.values())}, station {sum(k == 'station' for k in kind.values())}, none {sum(k == 'none' for k in kind.values())}; same as their table in {sum(kind[r] == theirs(r) for r in regions)}")
        sources[title] = (np.array([heat[r] for r in regions]), kind)
    for once, way in ((False, "twice"), (True, "once")):
        his = {k: tuple(float(own[k][f"{way}_{x}"]) for x in ("rise", "low", "high")) + (100,) for k in groups if k in own}
        kept = {}
        for source, (heat, _) in sources.items():
            for name, curve in seasons.items():
                c.season = curve
                p = c.prepare(dead, heat, states, once=once)
                mine = {k: a for k, a in ((k, c.area(p, rows, w)) for k, rows in groups.items()) if a[3] >= 100}
                all_ = c.area(p, np.arange(510), w)
                away = np.array([abs(mine[k][0] - his[k][0]) for k in mine if k[0] == "region" and k in his])
                same, close, other = [0, 0], 0, []
                for r in regions:
                    say, edges = [], set()
                    for table in (mine, his):
                        ways = (("region", r), ("middle", belongs[r][0]), ("state", belongs[r][1]))
                        k = next((k for k in ways if k in table and c.precise(table[k])), None)
                        if k and once:
                            edges.update([abs(table[k][1] - 1) <= 0.5 or abs(table[k][2] - 5) <= 0.5])
                        say.append([c.words(table[k], s) if k else "cannot tell" for s in (0, 1)])
                    for s in (0, 1):
                        same[s] += say[0][s] == say[1][s]
                    if say[0][1] != say[1][1]:
                        close += True in edges
                        other.append(r)
                kept[source, name] = mine
                print(f"::notice::{way}, {source}, {name}: country {all_[0]:+.2f}%; same dates {c.same_dates(p):+.2f}%; same words {same[0] / 5.1:.1f}% (above 1%: {same[1] / 5.1:.1f}%); regions apart: median {np.median(away):.2f}, 95th {np.percentile(away, 95):.2f}, largest {away.max():.2f}")
                if once and (source, name) == ("their source, 20 readings or more", "waves"):
                    print(f"::notice::both choices of theirs: {len(other)} regions with other words, {close} of them with a range that ends within half a point of +1% or +5%: {' '.join(other)}")
                    far = sorted(((abs(mine[k][0] - his[k][0]), k[1], mine[k][0], his[k][0]) for k in mine if k[0] == "region" and k in his), reverse=True)[:8]
                    print("::notice::both choices of theirs, farthest regions: " + "; ".join(f"{r} {x:+.1f} here, {y:+.1f} there" for _, r, x, y in far))
        a, b = kept["their source", "waves"], kept["their source, 20 readings or more", "waves"]
        moved = sorted(((abs(a[k][0] - b[k][0]), k[1], a[k][0], b[k][0]) for k in a if k[0] == "region" and k in b), reverse=True)
        print(f"::notice::{way}, days with fewer than 20 readings: {sum(m[0] > 1 for m in moved)} regions move more than 1 point; the most: " + "; ".join(f"{r} {x:+.1f} to {y:+.1f}" for _, r, x, y in moved[:8]))


if __name__ == "__main__":
    main()
