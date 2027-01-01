"""Checks added AFTER the deaths were opened. They change nothing in results.csv. Country totals only.

Are the deaths of 2025 complete? Does one year make the result?
"""
import csv, gzip, json

import numpy as np

from choose import DAYS, YEAR, place
from count import MONTHS, SERIAL, area, draws, prepare, read_deaths

towns = {r["code"]: (r["region"], r["intermediate"], r["state"]) for r in csv.DictReader(open("municipalities.csv", encoding="utf-8"))}
regions = sorted(r[0] for r in json.load(open("heat-br.json", encoding="utf-8"))["regions"])
belongs = {t[0]: t[2] for t in towns.values()}
states = np.array([belongs[r] for r in regions])
heat, index = np.full((len(regions), DAYS), np.nan), {r: i for i, r in enumerate(regions)}
for line in gzip.open("heat.csv.gz", "rt"):
    r, day, t = line.split(",")
    heat[index[r], place(day)] = float(t)
dead, _ = read_deaths(regions, towns)
for year in (2023, 2024, 2025):
    print(f"::notice::deaths in the country by month, {year}: " + " ".join(str(int(dead[:, SERIAL == year * 12 + m].sum())) for m in range(12)))
everyone, w = np.arange(len(regions)), draws()
for title, once in (("as written", False), ("each day once", True)):
    p = prepare(dead, heat, states, once=once)
    year = MONTHS // 12
    o, e = p["O"].sum(0), p["E"].sum(0)
    print(f"::notice::{title}, by year: " + ", ".join(f"{y} {100 * (o[year == y].sum() / e[year == y].sum() - 1):+.1f}%" for y in np.unique(year)))
    for name, keep in (("without 2025", year != 2025), ("without 2023", year != 2023)):
        q = {**p, "O": p["O"] * keep, "E": p["E"] * keep}
        value, low, high, _ = area(q, everyone, w)
        print(f"::notice::{title}, {name}: {value:+.2f}% ({low:+.2f} to {high:+.2f})")
