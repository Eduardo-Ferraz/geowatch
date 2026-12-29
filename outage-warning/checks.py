"""Checks added after an independent review. Needs numpy.

python checks.py cities.json daily.csv forecasts.csv [test_2026_daily_predictions.csv of the first study]
"""
import csv, json, sys
from collections import defaultdict
from datetime import date, timedelta
import numpy as np

info = json.load(open(sys.argv[1], encoding="utf-8"))
OUT = {"Manaus/AM", "Boa Vista/RR", "Poços de Caldas/MG", "Brasília/DF", "Maceió/AL", "João Pessoa/PB", "Campina Grande/PB", "Palmas/TO", "Santo André/SP"}
cities = [c for c in info if info[c]["name"] not in OUT]
START, TEST, END = date(2024, 1, 20), date(2025, 1, 1), date(2026, 10, 31)
days = [(START + timedelta(i)).isoformat() for i in range((END - START).days + 1)]
where = {d: i for i, d in enumerate(days)}
loss, gust = {c: np.zeros(len(days)) for c in info}, {c: np.full(len(days), np.nan) for c in info}
seen = defaultdict(set)
for r in csv.DictReader(open(sys.argv[2], encoding="utf-8")):
    if r["day"] in where:
        loss[r["city"]][where[r["day"]]] = float(r["customer_hours"]) / float(r["customers"])
        seen[r["city"]].add(r["day"][:7])
for r in csv.DictReader(open(sys.argv[3])):
    if r["day"] in where:
        gust[r["city"]][where[r["day"]]] = float(r["gust1"])
every = sorted({d[:7] for d in days})
gaps = {info[c]["name"]: [m for m in every if m not in seen[c]] for c in cities if len(seen[c]) < len(every)}
print(f"Cities with whole months without a row: {len(gaps)} of {len(cities)}:", gaps)
learn = np.array([d < "2025" for d in days])
known = {c: np.array([d[:7] in seen[c] for d in days]) for c in info}


def table(cs, mask):
    f = n = a = luck = 0
    for c in cs:
        k = known[c] if mask else np.ones(len(days), bool)
        lv = np.sort(loss[c][learn & k])[::-1][round(0.02 * (learn & k).sum()) - 1]
        al = np.sort(gust[c][learn & k])[::-1][round(10 / 366 * (learn & k).sum()) - 1]
        t = ~learn & k
        big, alert = loss[c][t] > lv, gust[c][t] >= al
        f, n, a, luck = f + (big & alert).sum(), n + big.sum(), a + alert.sum(), luck + alert.mean() * big.sum()
    return f"found {100 * f / n:.1f}% of {n}, chance {100 * luck / n:.1f}%, right {100 * f / a:.1f}% of {a}"


south = [c for c in cities if info[c]["name"][-2:] in ("PR", "SC", "RS", "SP", "RJ", "MG", "ES")]
rest = [c for c in cities if c not in south]
for name, cs in (("52 cities", cities), ("South and Southeast", south), ("Other regions", rest), ("Salvador", [c for c in cities if info[c]["name"] == "Salvador/BA"])):
    print(f"{name}, wind 24 h: {table(cs, False)} | without the empty months: {table(cs, True)}")
found = defaultdict(int)
total = defaultdict(int)
for c in south:
    lv = np.sort(loss[c][learn])[::-1][round(0.02 * learn.sum()) - 1]
    al = np.sort(gust[c][learn])[::-1][round(10 / 366 * learn.sum()) - 1]
    for i in np.where(~learn & (loss[c] > 5 * lv))[0]:
        w = (date.fromisoformat(days[i]) - TEST).days // 7
        total[w] += 1
        found[w] += gust[c][i] >= al
best = sorted(found, key=found.get, reverse=True)[:3]
f, n = sum(found.values()), sum(total.values())
print(f"Above 5 times, South and Southeast: found {f} of {n}; the three best weeks give {sum(found[w] for w in best)}; without them {f - sum(found[w] for w in best)} of {n - sum(total[w] for w in best)}")
p = "4314902"
print(f"Porto Alegre, level of a large day from January 20, 2024, as in the test: {np.sort(loss[p][learn])[::-1][round(0.02 * learn.sum()) - 1]:.1f} hours per customer")
if len(sys.argv) > 4:
    rows = [r for r in csv.DictReader(open(sys.argv[4])) if r["date"] in where]
    print(f"Santo André against the first study: {sum(abs(float(r['gfs_day1_gust_max']) - gust['3547809'][where[r['date']]]) > 0.05 for r in rows)} of {len(rows)} days with another GFS gust")
