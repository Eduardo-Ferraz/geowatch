"""Do the city rows add up to the published state totals? RULE.md says what is compared.

python compare.py folder        The folder has hd2023.csv, hd2024.csv, rv2023.csv, rv2024.csv and fem2024.csv (from extract.py), mapa26.pdf, go24.pdf, pr24.pdf and rj_mun.csv.
Needs pymupdf. The sources are listed in SOURCES.md.
"""
import csv, os, re, sys, unicodedata, urllib.request, json
from collections import Counter, defaultdict
import pymupdf

folder = sys.argv[1]
at = lambda name: os.path.join(folder, name)
rows = lambda name: list(csv.DictReader(open(at(name), encoding="utf-8")))
NAMES = dict(zip("AC AM AP PA RO RR TO AL BA CE MA PB PE PI RN SE DF GO MS MT ES MG RJ SP PR RS SC".split(),
                 "Acre|Amazonas|Amapá|Pará|Rondônia|Roraima|Tocantins|Alagoas|Bahia|Ceará|Maranhão|Paraíba|Pernambuco|Piauí|Rio Grande do Norte|Sergipe|Distrito Federal|Goiás|Mato Grosso do Sul|Mato Grosso|Espírito Santo|Minas Gerais|Rio de Janeiro|São Paulo|Paraná|Rio Grande do Sul|Santa Catarina".split("|")))
FIVE = ["SP", "BA", "PR", "PA", "GO"]
plain = lambda s: re.sub(r"[^a-z]", "", unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode())
number = lambda s: int(s.replace(".", ""))


def table(page):
    """State -> (2024, 2025) from a table of the Mapa da Segurança Pública 2026."""
    text = re.sub(r"\s+", " ", pymupdf.open(at("mapa26.pdf"))[page - 1].get_text())
    found = {}
    for uf, name in NAMES.items():
        m = re.search(r"(?<![\w] )(?<!Grosso )" + name + r" ([\d.]+) [\d.,]+ ([\d.]+) [\d.,]+ -?[\d.,]+%", text)
        found[uf] = (number(m[1]), number(m[2]))
    return found


homicide, robbery = table(33), table(135)
official = Counter(str(m["id"])[:2] for m in json.load(urllib.request.urlopen("https://servicodados.ibge.gov.br/api/v1/localidades/municipios")))
code = {u["sigla"]: str(u["id"]) for u in json.load(urllib.request.urlopen("https://servicodados.ibge.gov.br/api/v1/localidades/estados"))}

city = {y: defaultdict(float) for y in (2023, 2024)}
months, named, zero, empty, unnamed = Counter(), defaultdict(set), Counter(), Counter(), Counter()
keys = {y: set() for y in (2023, 2024)}
for y in (2023, 2024):
    for r in rows(f"hd{y}.csv"):
        if r["total_vitima"] == "":
            empty[r["uf"], y] += 1
            continue
        v = float(r["total_vitima"])
        city[y][r["uf"]] += v
        keys[y].add((r["uf"], r["municipio"], r["data_referencia"][5:7]))
        if "INFORMADO" in r["municipio"]:
            unnamed[r["uf"], y] += v
        else:
            named[r["uf"], y].add(r["municipio"])
            zero[r["uf"], y] += v == 0
            months[r["uf"], y] += 1

print("1. INTENTIONAL HOMICIDE, victims, 2024: cities added up against the Mapa 2026")
for u in FIVE + [u for u in NAMES if u not in FIVE]:
    a, b = int(city[2024][u]), homicide[u][0]
    print(f"  {'*' if u in FIVE else ' '} {u}: cities {a:,}, published {b:,}, {'match' if a == b else f'difference {b - a:+,}'}; cities with rows {len(named[u, 2024])} of {official[code[u]]}; months with zero {100 * zero[u, 2024] / months[u, 2024]:.0f}%; empty {empty[u, 2024]}; victims with no city {int(unnamed[u, 2024])}")
print(f"  Brazil: cities {int(sum(city[2024].values())):,}, published {sum(v[0] for v in homicide.values()):,}; {sum(int(city[2024][u]) == homicide[u][0] for u in NAMES)} of 27 states match")

rob = {y: defaultdict(float) for y in (2023, 2024)}
blank = Counter()
for y in (2023, 2024):
    for r in rows(f"rv{y}.csv"):
        if r["abrangencia"] == "Estadual":
            if r["total"] == "":
                blank[r["uf"], y] += 1
            else:
                rob[y][r["uf"]] += float(r["total"])
print("\n2. VEHICLE ROBBERY, 2024: state row of the yearly file against the Mapa 2026")
for u in FIVE + [u for u in NAMES if u not in FIVE]:
    a, b = int(rob[2024][u]), robbery[u][0]
    if u in FIVE or a != b:
        print(f"  {'*' if u in FIVE else ' '} {u}: file {a:,}, published {b:,}, {'match' if a == b else f'difference {b - a:+,}'}; empty months {blank[u, 2024]}")
print(f"  Brazil: file {int(sum(rob[2024].values())):,}, published {sum(v[0] for v in robbery.values()):,}; {sum(int(rob[2024][u]) == robbery[u][0] for u in NAMES)} of 27 states match")

print("\n3. CHANGE FROM 2023 TO 2024 in the city rows")
common = keys[2023] & keys[2024]
same = {y: defaultdict(float) for y in (2023, 2024)}
for y in (2023, 2024):
    for r in rows(f"hd{y}.csv"):
        if r["total_vitima"] != "" and (r["uf"], r["municipio"], r["data_referencia"][5:7]) in common:
            same[y][r["uf"]] += float(r["total_vitima"])
for u in FIVE:
    a, b = city[2023][u], city[2024][u]
    print(f"  {u}: {int(a):,} to {int(b):,} ({100 * (b / a - 1):+.1f}%); only city-months in both years: {int(same[2023][u]):,} to {int(same[2024][u]):,}; the 2024 number moved {homicide[u][0] - int(b):+} between the file and the Mapa")

print("\n4. THE STATE'S OWN PUBLICATION, 2024")
fem = defaultdict(float)
for r in rows("fem2024.csv"):
    fem[r["uf"]] += float(r["total_vitima"] or 0)
rj = defaultdict(float)
places = set()
for r in csv.DictReader(open(at("rj_mun.csv"), encoding="latin-1"), delimiter=";"):
    if r["ano"] == "2024":
        places.add(r["fmun_cod"])
        for k in ("hom_doloso", "roubo_veiculo", "encontro_cadaver", "encontro_ossada"):
            rj[k] += float(r[k] or 0)
print(f"  RJ, {len(places)} cities added up: vehicle robbery {int(rj['roubo_veiculo']):,}, Ministry {int(rob[2024]['RJ']):,}. Homicide {int(rj['hom_doloso']):,}, Ministry {int(city[2024]['RJ']):,}; the state counts apart {int(rj['encontro_cadaver'])} bodies found and {int(rj['encontro_ossada'])} remains found")
go = re.sub(r"\s+", " ", pymupdf.open(at("go24.pdf"))[0].get_text())
pick = lambda name: number(re.search(name + r"((?: [\d.]+){13})", go)[1].split()[-1])
print(f"  GO: homicide {pick('HOMICÍDIO DOLOSO'):,}, Ministry {int(city[2024]['GO']):,}. Vehicle robbery {pick('ROUBO DE VEÍCULOS'):,} (the note says it counts vehicles), Ministry {int(rob[2024]['GO']):,}")
pr = re.sub(r"\s+", " ", pymupdf.open(at("pr24.pdf"))[20].get_text())
total = re.search(r"TOTAL((?: [\d.]+){26}) (-?[\d.]+) (-?[\d,]+%)", pr)
values = total[1].split()
print(f"  PR: vehicle robbery 2023 {values[12]}, 2024 {values[25]} ({total[3]}, read on February 1, 2024 and February 3, 2025); Ministry {int(rob[2023]['PR']):,} and {int(rob[2024]['PR']):,} ({100 * (rob[2024]['PR'] / rob[2023]['PR'] - 1):+.1f}%)")
sp = {r["delito"]["delito"]: r["total"] for b in json.load(open(at("sp.json"), encoding="utf-8"))["data"] for r in b["listaDados"]}
victims = next(v for k, v in sp.items() if k.startswith("Nº DE VÍTIMAS EM HOMICÍDIO DOLOSO ("))
print(f"  SP: vehicle robbery {sp['ROUBO DE VEÍCULO']:,}, Ministry {int(rob[2024]['SP']):,}. Homicide victims {victims:,}, minus {int(fem['SP'])} femicides (Ministry's file) = {victims - int(fem['SP']):,}, Ministry {int(city[2024]['SP']):,}")

print("\n5. ADDED AFTER THE RESULT: vehicle robbery where the file and the Mapa 2026 differ, with 2025")
later = defaultdict(float)
for r in rows("rv2025.csv"):
    if r["abrangencia"] == "Estadual" and r["total"] != "":
        later[r["uf"]] += float(r["total"])
for u in NAMES:
    a, b = robbery[u]
    f3, f4, f5 = rob[2023][u], rob[2024][u], later[u]
    if int(f4) != a or int(f5) != b:
        print(f"  {u}: file 2023 {int(f3):,}, 2024 {int(f4):,}, 2025 {int(f5):,} (2025 change {100 * (f5 / f4 - 1):+.1f}%); Mapa 2024 {a:,}, 2025 {b:,} ({100 * (b / a - 1):+.1f}%)")
print(f"  Brazil: file 2024 {int(sum(rob[2024].values())):,}, 2025 {int(sum(later.values())):,} ({100 * (sum(later.values()) / sum(rob[2024].values()) - 1):+.1f}%); Mapa {sum(v[0] for v in robbery.values()):,}, {sum(v[1] for v in robbery.values()):,}")
