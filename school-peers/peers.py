"""Which of two neighboring cities is unusual, and where are the other pairs? RULE.md, published first, says how.

python peers.py ideb.xlsx INSE_2023_municipios.xlsx municipios.json        (needs openpyxl)
municipios.json: https://servicodados.ibge.gov.br/api/v1/localidades/municipios?view=nivelado
"""
import json, sys
from collections import defaultdict
from itertools import combinations
from statistics import median
import openpyxl

SA, SBC = "3547809", "3548708"
YEARS = (2017, 2019, 2021, 2023, 2025)


def number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


rows = openpyxl.load_workbook(sys.argv[1], read_only=True).worksheets[0].iter_rows(values_only=True)
grades = {}
for row in rows:
    if row[0] == "SG_UF":
        head = {name: i for i, name in enumerate(row)}
    elif row[3] == "Municipal":
        grades[str(row[1])] = {y: (number(row[head[f"VL_NOTA_MATEMATICA_{y}"]]), number(row[head[f"VL_NOTA_PORTUGUES_{y}"]])) for y in YEARS}

rows = openpyxl.load_workbook(sys.argv[2], read_only=True).worksheets[0].iter_rows(values_only=True)
head = {name: i for i, name in enumerate(next(rows))}
background = {}
for row in rows:
    if str(row[head["TP_TIPO_REDE"]]) == "3" and str(row[head["TP_LOCALIZACAO"]]) == "0":        # municipal network, all locations
        background[str(row[head["CO_MUNICIPIO"]])] = (float(row[head["MEDIA_INSE"]]), int(row[head["QTD_ALUNOS_INSE"]]))
place = {str(c["municipio-id"]): c for c in json.load(open(sys.argv[3], encoding="utf-8"))}
name = lambda c: f"{place[c]['municipio-nome']}/{place[c]['UF-sigla']}"
full = lambda c, years: c in grades and all(v is not None for y in years for v in grades[c][y])

print(f"{len(grades):,} cities with a line for the municipal network, {len(background):,} with INSE. Santo André {background[SA]}, São Bernardo {background[SBC]}")
usable = [c for c in background if background[c][1] >= 1000 and full(c, (2023, 2025)) and c in place]
print(f"{len(usable):,} cities with 1,000 pupils or more in the INSE and all four grades")

print("\nQUESTION 1. Share of peers with a lower grade")
for city in (SA, SBC):
    for where, chosen in (("Brazil", usable), ("state of São Paulo", [c for c in usable if c[:2] == "35"])):
        peers = [c for c in chosen if c != city and abs(background[c][0] - background[city][0]) <= 0.15]
        out = []
        for y in (2023, 2025):
            for k, subject in enumerate(("mathematics", "reading")):
                values = [grades[c][y][k] for c in peers]
                mine = grades[city][y][k]
                out.append(f"{y} {subject} {mine:.1f}, middle of peers {median(values):.1f}, above {100 * sum(v < mine for v in values) / len(values):.0f}%")
        print(f"  {name(city)}, {len(peers)} peers, {where}: " + "; ".join(out))

if len(sys.argv) > 4:                       # late.json, from networks.py: pupils of 6th to 9th grade in the city network
    late = json.load(open(sys.argv[4]))
    print("\nCHECK ADDED AFTER THE RESULT. Santo André and São Bernardo have city schools only up to 5th grade. Peers with fewer than 5% of the pupils in 6th to 9th grade:")
    for city in (SA, SBC):
        for limit in (0.15, 0.25):
            peers = [c for c in usable if c != city and abs(background[c][0] - background[city][0]) <= limit and late.get(c, 1) < 0.05]
            print(f"  {name(city)}, INSE up to {limit} away, {len(peers)} peers: " + "; ".join(f"{y} {subject} above {100 * sum(grades[c][y][k] < grades[city][y][k] for c in peers) / len(peers):.0f}%" for y in (2023, 2025) for k, subject in enumerate(("mathematics", "reading"))))
    for limit in (0.05, 0.10):
        for city in (SA, SBC):
            peers = [c for c in usable if c != city and abs(background[c][0] - background[city][0]) <= limit]
            print(f"  {name(city)}, any network, INSE up to {limit} away, {len(peers)} peers: " + "; ".join(f"{y} {subject} above {100 * sum(grades[c][y][k] < grades[city][y][k] for c in peers) / len(peers):.0f}%" for y in (2023, 2025) for k, subject in enumerate(("mathematics", "reading"))))

print("\nQUESTION 2. Pairs in the same immediate region")
regions = defaultdict(list)
for c in usable:
    regions[place[c]["regiao-imediata-id"]].append(c)
mean = lambda c, y: sum(grades[c][y]) / 2
pairs = [(a, b) if mean(a, 2023) >= mean(b, 2023) else (b, a) for cities in regions.values() for a, b in combinations(cities, 2) if abs(background[a][0] - background[b][0]) <= 0.15]
gap = lambda p, y: mean(p[0], y) - mean(p[1], y)
bar = gap((SBC, SA), 2023)
chosen = [p for p in pairs if gap(p, 2023) >= bar]
print(f"{len(pairs):,} pairs, {len({c for p in pairs for c in p}):,} cities, {sum(len(c) > 1 for c in regions.values())} regions with two cities or more. Gap of the request: 2023 {bar:.2f}, 2025 {gap((SBC, SA), 2025):.2f}")
print(f"Gap of the request or larger in 2023: {len(chosen)} pairs, {100 * len(chosen) / len(pairs):.0f}%. Middle gap of all pairs {median(gap(p, 2023) for p in pairs):.1f}")


def judge(group, label):
    both = sum(all(grades[p[0]][2025][k] > grades[p[1]][2025][k] for k in (0, 1)) for p in group)
    left = [gap(p, 2025) / gap(p, 2023) for p in group]
    same = sum(gap(p, 2025) >= bar for p in group)
    print(f"  {label}: {len(group)} pairs. In 2025 the same city ahead in both subjects: {both} ({100 * both / len(group):.0f}%). Middle gap {median(gap(p, 2023) for p in group):.1f} in 2023, {median(gap(p, 2025) for p in group):.1f} in 2025, {100 * median(left):.0f}% left. Still {bar:.1f} or more: {same}")


judge(chosen, "chosen with 2023")
judge([p for p in pairs if 0 < gap(p, 2023) < bar], "smaller gaps, to compare")
long = [p for p in chosen if all(full(c, YEARS) for c in p)]
kept = [p for p in long if all(mean(p[0], y) > mean(p[1], y) for y in YEARS)]
print(f"  ahead in all five exams from 2017 to 2025, as in the request: {len(kept)} of {len(long)} pairs with all the grades")
same_kind = lambda p: abs(late.get(p[0], 1) - late.get(p[1], 0)) < 0.10
if len(sys.argv) > 4:
    judge([p for p in chosen if same_kind(p)], "check added after: chosen, and the share of pupils in 6th to 9th grade less than 10 points apart")
    print(f"  same check on all pairs: {sum(same_kind(p) for p in chosen)} of {sum(same_kind(p) for p in pairs)} pairs have the gap of the request or more")
chosen.sort(key=lambda p: -min(background[p[0]][1], background[p[1]][1]))
json.dump(usable, open("usable.json", "w"))
json.dump([[*p, round(gap(p, 2023), 2), round(gap(p, 2025), 2), p in kept] for p in chosen], open("pairs.json", "w"))
print("\nTHE CHOSEN PAIRS, by the size of the smaller city, at most 60: city ahead, the other, pupils in the INSE, INSE, gap in 2023 and in 2025, ahead in all five exams")
for a, b in chosen[:60]:
    print(f"  {name(a)}, {name(b)}: {background[a][1]:,} and {background[b][1]:,}, {background[a][0]:.2f} and {background[b][0]:.2f}, {gap((a, b), 2023):.1f} and {gap((a, b), 2025):.1f}, {'yes' if (a, b) in kept else 'no'}")
