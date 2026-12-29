"""Time and cost of Brazil's subsidized housing projects. RULE.md says what is measured. Needs numpy.

python homes.py view_dados_abertos_ogu_20261127.zip ipca.json        ipca.json: https://apisidra.ibge.gov.br/values/t/1737/n1/all/v/2266/p/all?formato=json
"""
import csv, io, json, sys, zipfile
from collections import Counter, defaultdict
from datetime import date
import numpy as np

rng = np.random.default_rng(20261229)
price = {r["D3C"]: float(r["V"]) for r in json.load(open(sys.argv[2], encoding="utf-8"))[1:] if r["V"] not in ("...", "-", "..")}
last = max(price)
num = lambda s: float(s.replace(".", "").replace(",", ".")) if s.strip() else 0.0


def day(s):
    s = s.strip()
    return date(int(s[6:10]), int(s[3:5]), int(s[:2])) if len(s) >= 10 else None


with zipfile.ZipFile(sys.argv[1]) as z:
    raw = list(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding="cp1252"), delimiter=";"))
END = day(raw[0]["data_referencia"])
total = len(raw)
raw = [dict(t) for t in dict.fromkeys(tuple(r.items()) for r in raw)]
print(f"Rows: {total:,}; rows that repeat another one entirely, removed: {total - len(raw):,}")
print(f"{len(raw):,} projects, date of the file {END}, prices of {last}. Repeated operation codes: {sum(v - 1 for v in Counter(r['cod_operacao'] for r in raw).values())}")
print("Type:", Counter(r["txt_modalidade"] for r in raw).most_common())
print("Status:", Counter(r["txt_situacao_empreendimento"] for r in raw).most_common())
P, out = [], Counter()
for r in raw:
    signed, done = day(r["dt_assinatura"]), day(r["dt_termino_obra"])
    homes, value = num(r["qtd_uh"]), num(r["val_contratado_total"])
    if not signed:
        out["no signing date"] += 1
        continue
    if homes <= 0:
        out["no homes"] += 1
        continue
    month = f"{signed.year}{signed.month:02d}"
    each = value / homes * price[last] / price[min(month, last)]
    P.append(dict(type=r["txt_modalidade"], uf=r["txt_sigla_uf"], region=r["txt_regiao"], signed=signed, done=done, homes=homes, given=num(r["qtd_uh_entregues"]), gone=num(r["qtd_uh_distratadas"]), left=num(r["qtd_uh_vigentes"]),
                  status=r["txt_situacao_empreendimento"].strip(), each=each if value > 0 and 1e4 <= each <= 1e6 else None))
print("Left out:", dict(out), "| no usable cost:", sum(p["each"] is None for p in P))

print("\n0. THE COLUMN dt_termino_obra")
for status in sorted({p["status"] for p in P}):
    g = [p for p in P if p["status"] == status]
    d = [p for p in g if p["done"]]
    print(f"  {status}: {len(g):,}, with a date {len(d):,}; before signing {sum(p['done'] < p['signed'] for p in d)}, after the file {sum(p['done'] > END for p in d)}, on the first of a month {100 * sum(p['done'].day == 1 for p in d) / max(1, len(d)):.0f}%")
for kind in sorted({p["type"] for p in P}):
    g = [p for p in P if p["type"] == kind and p["status"].startswith("Conclu")]
    print(f"  completed, {kind}: {len(g):,}, with a usable date {sum(bool(p['done']) and p['signed'] <= p['done'] <= END for p in g):,}")

print("\n1. HOMES BY YEAR OF SIGNING")
for y in sorted({p["signed"].year for p in P}):
    g = [p for p in P if p["signed"].year == y]
    h = sum(p["homes"] for p in g)
    print(f"  {y}: {len(g):,} projects, {int(h):,} homes: delivered {100 * sum(p['given'] for p in g) / h:.0f}%, cancelled {100 * sum(p['gone'] for p in g) / h:.0f}%, not delivered {100 * sum(p['left'] for p in g) / h:.0f}%")

months = lambda a, b: (b - a).days / 30.4375


def survival(g):
    """Middle month and the quarters, from the curve; None when the curve does not get there."""
    t = np.array([months(p["signed"], p["done"] if p["over"] else END) for p in g])
    e = np.array([p["over"] for p in g])
    order = np.lexsort((~e, t))
    t, e = t[order], e[order]
    s = np.cumprod(1 - e / np.arange(len(t), 0, -1))
    read = lambda q: float(t[np.argmax(s <= 1 - q)]) if (s <= 1 - q).any() else None
    return [read(q) for q in (0.25, 0.5, 0.75)]


T = []
for p in P:
    finished = p["status"].startswith("Conclu")
    if finished and not (p["done"] and p["signed"] <= p["done"] <= END):
        continue
    if not finished and not p["status"].lower().startswith("n"):
        continue
    p["over"] = finished
    T.append(p)
show = lambda v: "/".join("not reached" if x is None else f"{x:.0f}" for x in v)
print(f"\n2. MONTHS FROM SIGNING TO THE END OF WORKS (first quarter/middle/third quarter), {len(T):,} projects, {sum(p['over'] for p in T):,} finished")
print("  all:", show(survival(T)))
for name, key in (("type", lambda p: p["type"]), ("region", lambda p: p["region"]), ("signed", lambda p: f"{p['signed'].year // 3 * 3}-{p['signed'].year // 3 * 3 + 2}"), ("homes", lambda p: next(n for n, m in (("1-50", 50), ("51-150", 150), ("151-300", 300), ("301-500", 500), ("more than 500", 1e9)) if p["homes"] <= m))):
    for k in sorted({key(p) for p in T}):
        g = [p for p in T if key(p) == k]
        if len(g) >= 30:
            print(f"  {name} {k}: {show(survival(g))} ({len(g):,} projects)")

print("\n3. COST PER HOME, completed projects, thousand reais of the last month")
C = [p for p in P if p["status"].startswith("Conclu") and p["each"]]
for k in sorted({p["type"] for p in C}):
    for region in ["all"] + sorted({p["region"] for p in C}):
        v = [p["each"] / 1000 for p in C if p["type"] == k and region in ("all", p["region"])]
        if len(v) >= 30:
            print(f"  {k}, {region}: {np.percentile(v, 25):.0f}/{np.median(v):.0f}/{np.percentile(v, 75):.0f} ({len(v):,} projects)")


def paired(rows, value, label, unit):
    groups = defaultdict(list)
    for p in rows:
        groups[p["type"], p["uf"], p["signed"].year].append(p)
    lots = []
    for g in groups.values():
        if len(g) < 10:
            continue
        mid = np.median([p["homes"] for p in g])
        big, small = [value(p) for p in g if p["homes"] > mid], [value(p) for p in g if p["homes"] < mid]
        if len(big) >= 3 and len(small) >= 3:
            lots.append((np.median(big), np.median(small), len(g), g[0]["type"], np.median([p["homes"] for p in g if p["homes"] > mid]), np.median([p["homes"] for p in g if p["homes"] < mid])))
    for k in ["all"] + sorted({l[3] for l in lots}):
        some = [l for l in lots if k in ("all", l[3])]
        d = np.array([unit(l[0], l[1]) for l in some])
        if len(d) < 5:
            continue
        a = np.percentile([np.median(d[rng.integers(0, len(d), len(d))]) for _ in range(2000)], [2.5, 97.5])
        print(f"  {label}, {k}: {len(d)} groups, {sum(l[2] for l in some):,} projects, middle size {np.median([l[4] for l in some]):.0f} against {np.median([l[5] for l in some]):.0f} homes; middle difference {np.median(d):+.1f} ({a[0]:+.1f} to {a[1]:+.1f}); lower in {100 * (d < 0).mean():.0f}% of the groups")


print("\n4. LARGE AGAINST SMALL PROJECTS, same type, state and year of signing")
paired(C, lambda p: p["each"], "cost per home, %", lambda a, b: 100 * (a / b - 1))
paired([p for p in T if p["signed"].year <= 2018], lambda p: months(p["signed"], p["done"]) if p["over"] else 999, "months to the end of works", lambda a, b: a - b)

print("\n5. ONLY FAR, chosen after the check of the columns: one row for each code, and 95% of the completed projects with a date")
F = [p for p in T if p["type"] == "FAR"]
W = [p for p in P if p["type"] == "FAR"]
print(f"  {len(W):,} projects, {int(sum(p['homes'] for p in W)):,} homes; completed {sum(p['status'].startswith('Conclu') for p in W):,}, of them without a date {sum(p['status'].startswith('Conclu') and not p['done'] for p in W)}; cancelled {sum(p['status'].startswith('Dist') for p in W)}")


def at_month(g, m):
    t = np.array([months(p["signed"], p["done"] if p["over"] else END) for p in g])
    e = np.array([p["over"] for p in g])
    order = np.lexsort((~e, t))
    t, e = t[order], e[order]
    s = np.cumprod(1 - e / np.arange(len(t), 0, -1))
    return 100 * (1 - (s[t <= m][-1] if (t <= m).any() else 1))


old = [p for p in F if p["signed"].year <= 2018]
middle = lambda g: np.median([months(p["signed"], p["done"]) if p["over"] else 999 for p in g])
a = np.percentile([middle([old[i] for i in rng.integers(0, len(old), len(old))]) for _ in range(500)], [2.5, 97.5])
print(f"  signed up to 2018, {len(old):,} projects: {show(survival(old))} months ({a[0]:.0f} to {a[1]:.0f} for the middle); finished in 12 months {at_month(old, 12):.0f}%, 18 {at_month(old, 18):.0f}%, 24 {at_month(old, 24):.0f}%, 36 {at_month(old, 36):.0f}%, 60 {at_month(old, 60):.0f}%, 96 {at_month(old, 96):.0f}%")
worst = old + [dict(p, over=True, done=END) for p in W if p["signed"].year <= 2018 and p["status"].startswith("Conclu") and not p["done"]]
print(f"  the same if every completed project without a date had been the slowest: {show(survival(worst))}")
for name, key in (("region", lambda p: p["region"]), ("year", lambda p: str(p["signed"].year)), ("homes", lambda p: next(n for n, m in (("a 1-150", 150), ("b 151-300", 300), ("c 301-500", 500), ("d more than 500", 1e9)) if p["homes"] <= m))):
    for k in sorted({key(p) for p in old}):
        g = [p for p in old if key(p) == k]
        if len(g) >= 50:
            print(f"  {name} {k}: {show(survival(g))} months, {len(g):,} projects")
new = [p for p in F if p["signed"].year == 2024]
print(f"  signed in 2024, {len(new)} projects: finished in 12 months {at_month(new, 12):.0f}%, 18 {at_month(new, 18):.0f}%, 22 {at_month(new, 22):.0f}%")
fast = sorted(months(p["signed"], p["done"]) for p in old if p["over"])
print(f"  finished in less than 6 months: {sum(x < 6 for x in fast)}")
