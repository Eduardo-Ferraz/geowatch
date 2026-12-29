"""Checks added after an independent review, type FAR only. Needs numpy.

python checks.py view_dados_abertos_ogu_20261127.zip ipca.json incc.json       incc.json: https://api.bcb.gov.br/dados/serie/bcdata.sgs.192/dados?formato=json
"""
import csv, io, json, sys, zipfile
from collections import defaultdict
from datetime import date
import numpy as np

rng = np.random.default_rng(1)
num = lambda s: float(s.replace(".", "").replace(",", ".")) if s.strip() else 0.0
day = lambda s: date(int(s[6:10]), int(s[3:5]), int(s[:2])) if s.strip() else None
months = lambda a, b: (b - a).days / 30.4375
END = date(2026, 10, 31)
with zipfile.ZipFile(sys.argv[1]) as z:
    raw = [r for r in csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding="cp1252"), delimiter=";") if r["txt_modalidade"] == "FAR"]
P = [dict(uf=r["txt_sigla_uf"], city=r["cod_ibge"], builder=r["txt_cnpj_construtora_entidade"].strip("0 "), signed=day(r["dt_assinatura"]), end=day(r["dt_termino_obra"]), homes=num(r["qtd_uh"]), given=num(r["qtd_uh_entregues"]), value=num(r["val_contratado_total"]), state=r["txt_situacao_empreendimento"][0]) for r in raw]
print(f"{len(P):,} projects, {int(sum(p['homes'] for p in P)):,} homes contracted, {int(sum(p['given'] for p in P)):,} delivered")
T = [p for p in P if p["state"] == "N" or (p["state"] == "C" and p["end"])]


def ended(g, m):
    """Share ended within m months; projects still open count only for the time they were followed."""
    left = 1.0
    t = np.array([months(p["signed"], p["end"] if p["state"] == "C" else END) for p in g])
    e = np.array([p["state"] == "C" for p in g])
    for x in np.unique(t[e]):
        if x <= m:
            left *= 1 - ((t == x) & e).sum() / (t >= x).sum()
    return 100 * (1 - left)


old, new = [p for p in T if p["signed"].year <= 2018], [p for p in T if p["signed"].year == 2024]
for m in (18, 24, 26, 28):
    print(f"Ended within {m} months: signed up to 2018 {ended(old, m):.0f}%, signed in 2024 {ended(new, m):.0f}%, all years {ended(T, m):.0f}%")
print("Unfinished projects with an end date:", sum(p["state"] == "N" and p["end"] is not None for p in P), "| dates on the first of a month:", f"{100 * np.mean([p['end'].day == 1 for p in P if p['end']]):.1f}%")
dead = sorted([months(p["signed"], p["end"]) for p in old if p["state"] == "C"] + [9999] * sum(p["state"] != "C" and p["signed"].year <= 2018 for p in P))
print(f"If cancelled projects had never ended: middle {np.median(dead):.0f} months")
prices = {r["D3C"]: float(r["V"]) for r in json.load(open(sys.argv[2], encoding="utf-8"))[1:] if r["V"][0].isdigit()}
build, level = {}, 1.0
for r in json.load(open(sys.argv[3], encoding="utf-8")):
    level *= 1 + float(r["valor"]) / 100
    build[r["data"][6:] + r["data"][3:5]] = level
key = lambda p: f"{p['signed'].year}{p['signed'].month:02d}"
done = [p for p in P if p["state"] == "C"]
for name, index in (("general inflation, IPCA", prices), ("building cost, INCC", build)):
    v = [p["value"] / p["homes"] * index[max(index)] / index[key(p)] / 1000 for p in done]
    print(f"Contracted value per home, {name}, {max(index)}: {np.percentile(v, 25):.0f}/{np.median(v):.0f}/{np.percentile(v, 75):.0f} thousand reais")


def gap(rows, group, value, share=False):
    lots = defaultdict(list)
    for p in rows:
        lots[group(p)].append(p)
    d = []
    for g in lots.values():
        mid = np.median([p["homes"] for p in g])
        a, b = [value(p) for p in g if p["homes"] > mid], [value(p) for p in g if p["homes"] < mid]
        if len(g) >= (10 if share is None else 4) and len(a) >= 2 and len(b) >= 2:
            d.append(100 * (np.median(a) / np.median(b) - 1) if share else np.median(a) - np.median(b))
    d = np.array(d)
    ci = np.percentile([np.median(d[rng.integers(0, len(d), len(d))]) for _ in range(2000)], [2.5, 97.5])
    return f"{len(d)} groups, middle difference {np.median(d):+.1f} ({ci[0]:+.1f} to {ci[1]:+.1f})"


time = lambda p: months(p["signed"], p["end"]) if p["state"] == "C" else 999
print("Larger against smaller, same city and year, months:", gap(old, lambda p: (p["city"], p["signed"].year), time))
print("Larger against smaller, same city and year, cost %:", gap(done, lambda p: (p["city"], p["signed"].year), lambda p: p["value"] / p["homes"], True))
orders = defaultdict(list)
for i, p in enumerate(old):
    orders[(p["city"], p["builder"], p["signed"]) if p["builder"] else i].append(p)
whole = [dict(g[0], homes=sum(p["homes"] for p in g), last=max(time(p) for p in g)) for g in orders.values()]
print(f"Projects of one builder signed on the same day in the same city, joined: {len(old):,} projects make {len(whole):,} orders; same state and year, months:", gap(whole, lambda p: (p["uf"], p["signed"].year), lambda p: p["last"], None))
