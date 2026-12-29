"""Spending per pupil in 2023 for the largest chosen pairs, read as in TAXDAQ's scripts/education-peers-check.py.

python spending.py pairs.json        One request to the Treasury for each city, one second apart, and one to IBGE for every 20 cities.
"""
import json, sys, time, urllib.request

PUPILS = [77941, 77945, 77949, 77953, 77957, 77961, 77965, 77969, 77973, 77883, 5904, 77977, 77981, 77985, 77989, 77993]


def fetch(url):
    for attempt in range(3):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "school-peers-check", "Accept": "application/json"})
            answer = json.load(urllib.request.urlopen(request, timeout=60))
            time.sleep(1)
            return answer
        except OSError:
            time.sleep(5)
    raise SystemExit(f"no answer: {url}")


pairs = json.load(open(sys.argv[1]))[:40]
if ["3548708", "3547809"] not in [p[:2] for p in pairs]:
    raise SystemExit("the pair of the request is missing")
cities = sorted({c for p in pairs for c in p[:2]})
names = {str(c["municipio-id"]): f"{c['municipio-nome']}/{c['UF-sigla']}" for c in fetch("https://servicodados.ibge.gov.br/api/v1/localidades/municipios?view=nivelado")}
pupils = dict.fromkeys(cities, 0)
for i in range(0, len(cities), 20):
    some = "|".join(c[:6] for c in cities[i:i + 20])
    for indicator in fetch(f"https://servicodados.ibge.gov.br/api/v1/pesquisas/13/indicadores/{'|'.join(map(str, PUPILS))}/resultados/{some}"):
        for row in indicator["res"]:
            value = str(row["res"].get("2023", ""))
            code = next(c for c in cities if c[:6] == row["localidade"])
            pupils[code] += int(value) if value.isdigit() else 0
cost = {}
for c in cities:
    spent = {"12 -": 0.0, "12.364": 0.0}
    for item in fetch(f"https://apidatalake.tesouro.gov.br/ords/siconfi/tt/dca?an_exercicio=2023&id_ente={c}&no_anexo=DCA-Anexo%20I-E").get("items", []):
        if item.get("coluna") == "Despesas Liquidadas":
            for start in spent:
                if str(item.get("conta", "")).startswith(start):
                    spent[start] = float(item["valor"])
    if spent["12 -"] and pupils[c]:
        cost[c] = (spent["12 -"] - spent["12.364"]) / pupils[c]
print(f"{len(pairs)} pairs, {len(cities)} cities, {len(cost)} with an account and enrollments of 2023. No answer: {[names[c] for c in cities if c not in cost]}")
print("City ahead, the other: reais per pupil in 2023, difference, gap in 2023 and in 2025, ahead in all five exams, like the pair of the request")
like = []
for a, b, before, after, kept in pairs:
    if a in cost and b in cost:
        difference = cost[a] / cost[b] - 1
        close = difference <= 0.10
        if close:
            like.append((a, b, before, after, kept))
        print(f"  {names[a]}, {names[b]}: {cost[a]:,.0f} and {cost[b]:,.0f}, {100 * difference:+.0f}%, {before:.1f} and {after:.1f}, {'yes' if kept else 'no'}, {'LIKE' if close else 'no'}")
known = [p for p in pairs if p[0] in cost and p[1] in cost]
print(f"\nThe better city spent at most 10% more, or less: {len(like)} of {len(known)} pairs. Of these, ahead in all five exams: {sum(p[4] for p in like)}. Better city spent less: {sum(cost[p[0]] < cost[p[1]] for p in known)}")
