"""Share of pupils in 6th to 9th grade in each city network, 2023, from IBGE's school census (survey 13). Writes late.json.

python networks.py usable.json        One request for every 12 cities, one second apart.
"""
import json, sys, time, urllib.request
from collections import defaultdict

EARLY, LATE = [77941, 77945, 77949, 77953, 77957], [77961, 77965, 77969, 77973]
cities = json.load(open(sys.argv[1]))
early, late = defaultdict(int), defaultdict(int)
for i in range(0, len(cities), 12):
    some = "|".join(c[:6] for c in cities[i:i + 12])
    url = f"https://servicodados.ibge.gov.br/api/v1/pesquisas/13/indicadores/{'|'.join(map(str, EARLY + LATE))}/resultados/{some}"
    for indicator in json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "school-peers-check"}), timeout=60)):
        for row in indicator["res"]:
            value = str(row["res"].get("2023", ""))
            (early if indicator["id"] in EARLY else late)[row["localidade"]] += int(value) if value.isdigit() else 0
    time.sleep(1)
share = {c: late[c[:6]] / (early[c[:6]] + late[c[:6]]) for c in cities if early[c[:6]]}
json.dump(share, open("late.json", "w"))
print(len(cities), "cities,", len(share), "with pupils;", sum(v < 0.05 for v in share.values()), "with fewer than 5% in 6th to 9th grade")
