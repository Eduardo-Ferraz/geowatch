"""Checks added after an independent review. Run extract.py first for the four files.

python checks.py homicides-2024.csv robberies-2024.csv thefts-2024.csv [mapa-2026.pdf, needs pymupdf]
"""
import csv, sys
from collections import Counter, defaultdict

homicides, robberies, thefts = (list(csv.DictReader(open(f, encoding="utf-8"))) for f in sys.argv[1:4])


def by_month(rows, uf):
    months = defaultdict(int)
    for r in rows:
        if r["uf"] == uf and r["total"]:
            months[r["data_referencia"][:7]] += int(float(r["total"]))
    return months


r, t, n = by_month(robberies, "SC"), by_month(thefts, "SC"), "2024-11"
print("Santa Catarina, robberies by month:", dict(sorted(r.items())), sum(r.values()))
print("Santa Catarina, thefts by month:   ", dict(sorted(t.items())), sum(t.values()))
print(f"If the two numbers of November 2024 change places: robberies {sum(r.values()) - r[n] + t[n]}, thefts {sum(t.values()) - t[n] + r[n]}")
print("Paraná, robberies in January 2024:", by_month(robberies, "PR")["2024-01"])
print("Homicides, city-months with a total of zero and no number of victims:", Counter(h["uf"] for h in homicides if h["municipio"] != "NÃO INFORMADO" and h["total_vitima"] in ("0", "0.0") and not any(h[c] for c in ("feminino", "masculino", "nao_informado"))).most_common(5))
if len(sys.argv) > 4:
    import pymupdf
    for i, page in enumerate(pymupdf.open(sys.argv[4])):
        text = " ".join(page.get_text().split())
        for number in ("5.957", "1.289"):
            if number in text and "Santa Catarina" in text:
                k = text.find(number)
                print(f"Mapa 2026, page {i + 1}: ...{text[max(0, k - 60):k + 40]}... | {text[:70]}")
        if "25/02/2026" in text and i < 140 and "eículo" in text:
            k = text.find("25/02/2026")
            print(f"   page {i + 1} says: {text[max(0, k - 90):k + 10]}")
