"""Do the four clues of the request hold in the other pairs? RULE.md, question 3, says how.

python clues.py pairs.json late.json municipios.json FOLDER        FOLDER has the four INEP zips of the request. Needs openpyxl.
"""
import io, json, random, sys, zipfile
from collections import defaultdict
from statistics import mean, median
import openpyxl

random.seed(20261229)
pairs, late = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
region = {str(c["municipio-id"]): c["regiao-imediata-id"] for c in json.load(open(sys.argv[3], encoding="utf-8"))}
THE_PAIR = ["3548708", "3547809"]
FILES = {
    "teacher stability, % of schools in the two highest groups": ("IRD_2023", ["EDU_BAS_CAT_3", "EDU_BAS_CAT_4"]),
    "preschool hours per day": ("HAD_2024", ["PRE_CAT_0"]),
    "hours per day, 1st to 5th grade": ("HAD_2024", ["FUN_AI_CAT_0"]),
    "degree fit, % of teachers in group 1": ("AFD_2023", ["FUN_AI_CAT_1"]),
    "pupils per class, 1st to 5th grade (not a clue)": ("ATU_2024", ["FUN_AI_CAT_0"]),
}


def number(value):
    try:
        return float(str(value).replace(",", "."))
    except ValueError:
        return None


def table(name):
    with zipfile.ZipFile(f"{sys.argv[4]}/{name}_MUNICIPIOS.zip") as z:
        book = openpyxl.load_workbook(io.BytesIO(z.read(next(n for n in z.namelist() if n.endswith(".xlsx") and "~" not in n))), read_only=True)
    head, out = None, {}
    for row in book.worksheets[0].iter_rows(values_only=True):
        if head is None:
            if "CO_MUNICIPIO" in row:
                head = {n: i for i, n in enumerate(row)}
        elif row[head["NO_CATEGORIA"]] == "Total" and row[head["NO_DEPENDENCIA"]] == "Municipal":
            out[str(row[head["CO_MUNICIPIO"]]).split(".")[0]] = {n: number(row[i]) for n, i in head.items() if "_CAT_" in str(n)}
    return out


def test(group, values):
    by_region, differences, used = defaultdict(list), [], 0
    for ahead, other, *_ in group:
        if ahead in values and other in values and values[ahead] != values[other]:
            by_region[region[ahead]].append(values[ahead] > values[other])
            differences.append(values[ahead] - values[other])
            used += 1
    shares = [mean(v) for v in by_region.values()]
    draws = sorted(mean(random.choices(shares, k=len(shares))) for _ in range(10000))
    low, high = draws[62], draws[-63]                     # 98.75%
    plain = sum(sum(v) for v in by_region.values()) / used
    print(f"    {used} pairs, {len(shares)} regions: higher in the city ahead {100 * mean(shares):.0f}% ({100 * low:.0f}% to {100 * high:.0f}%), each region once; {100 * plain:.0f}% counting each pair; middle difference {median(differences):+.1f}")
    return low > 0.5, high < 0.5


others = [p for p in pairs if p[:2] != THE_PAIR]
alike = [p for p in others if abs(late.get(p[0], 1) - late.get(p[1], 0)) < 0.10]
tables = {name: table(name) for name in {f for f, _ in FILES.values()}}
for clue, (name, columns) in FILES.items():
    values = {c: sum(row[k] for k in columns) for c, row in tables[name].items() if all(row.get(k) is not None for k in columns)}
    print(f"{clue}. São Bernardo {values[THE_PAIR[0]]:.1f}, Santo André {values[THE_PAIR[1]]:.1f}")
    print(f"  the {len(others)} chosen pairs:")
    first = test(others, values)
    print(f"  the {len(alike)} with networks alike in grades:")
    second = test(alike, values)
    print("  ->", "HOLDS" if first[0] and second[0] else "the opposite holds" if first[1] and second[1] else "not clear")
    lasting = [p for p in others if p[4]]
    print(f"  only to look, the {len(lasting)} ahead in all five exams:")
    test(lasting, values)
