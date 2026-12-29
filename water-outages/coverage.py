"""How many people would a map of water outages cover? RULE.md, published first, says how this is counted.

python coverage.py SINISA_Planilhas_Agua_2025.zip        (needs openpyxl)
"""
import io, sys, zipfile
from collections import defaultdict
import openpyxl

# The groups of marceloconcli in issue 50. A provider is found by its acronym and state in the file.
GROUPS = {
    "usable now": ["CASAN/SC", "DMAE/RS"],
    "partial": ["CESAN/ES"],
    "needs permission": ["SANEPAR/PR", "CAGEPA/PB"],
    "news-style text": ["ADR1/RJ", "ADR4/RJ", "MA/AM", "API/PI", "SANEAGO/GO", "CBA/MT"],
    "unclear, image or stale": ["CAGECE/CE", "COMPESA/PE", "CAER/RR"],
    "not settled": ["SABESP/SP", "COPASA/MG", "CORSAN/RS", "CAESB/DF", "EMBASA/BA", "CAERN/RN", "CAEMA/MA", "SANESUL/MS", "SANEACRE/AC", "APA A/PA", "APA B/PA", "APA C/PA", "APA D/PA"],
}


KNOWN = {member for members in GROUPS.values() for member in members}


def number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


with zipfile.ZipFile(sys.argv[1]) as z:
    name = next(n for n in z.namelist() if "Gest" in n and "cnica" in n and "Locais e Regionais" in n)
    rows = list(openpyxl.load_workbook(io.BytesIO(z.read(name)), read_only=True).worksheets[0].iter_rows(values_only=True))
code = {c: i for i, c in enumerate(rows[11])}
rows = [r for r in rows[12:] if str(r[0]).isdigit()]
get = lambda r, c: r[code[c]]

people, cities, silent, residents = defaultdict(float), defaultdict(set), [], {}
served_in, reported = defaultdict(float), defaultdict(int)
only_production = 0
for r in rows:
    city, state = str(r[0]), r[3]
    residents[city] = number(get(r, "DFE0001")) or 0
    if "apenas produ" in str(get(r, "CAD2003")).lower():                       # sells water to another provider: its people are already there
        only_production += 1
        continue
    key = f"{str(get(r, 'CAD0006')).strip()}/{state}"
    if str(get(r, "CAD0003")).strip() == "Local" and key not in KNOWN:     # many different city services share an acronym, such as SAAE
        key += f" {r[2]}"
    value = number(get(r, "GTA0019"))
    if value is None:
        silent.append((city, key))
        continue
    people[key] += value
    cities[key].add(city)
    served_in[city] += value
    if number(get(r, "GTA3001")) is not None:
        reported[key] += 1

total = sum(people.values())
answered = {c for s in cities.values() for c in s}
absent = {c for c, _ in silent} - answered
print(f"{len(rows):,} rows, {len(residents):,} cities. {only_production} rows of providers that only produce water for another one are left out")
print(f"People served: {total / 1e6:.1f} million in {len(answered):,} cities. No number of people: {len(absent):,} cities, with {sum(residents[c] for c in absent) / 1e6:.1f} million residents")
over = [c for c in served_in if served_in[c] > 1.05 * residents[c] > 0]
print(f"Cities where the providers add up to over 105% of the residents: {len(over)}, {sum(served_in[c] - residents[c] for c in over) / 1e6:.2f} million too many")

placed, running = set(), 0
print("\nGROUP: people, share, cities, running share")
for group, members in GROUPS.items():
    here = [m for m in members if m in people]
    placed |= set(here)
    amount = sum(people[m] for m in here)
    running += amount
    print(f"  {group}: {amount / 1e6:.1f} million, {100 * amount / total:.1f}%, {len(set().union(*(cities[m] for m in here))):,} cities, {100 * running / total:.1f}%   " + ", ".join(f"{m} {people[m] / 1e6:.2f}" for m in here))
    print(f"      not found in the file: {[m for m in members if m not in people]}") if len(here) < len(members) else None
rest = {k: v for k, v in people.items() if k not in placed}
print(f"  nobody has looked: {sum(rest.values()) / 1e6:.1f} million, {100 * sum(rest.values()) / total:.1f}%, {len(set().union(*(cities[k] for k in rest))):,} cities, {len(rest):,} providers")

print("\nTHE TWENTY LARGEST PROVIDERS: people, share, cities, cities that reported a number of stoppages, group")
group_of = {m: g for g, members in GROUPS.items() for m in members}
running = 0
for k in sorted(people, key=people.get, reverse=True)[:20]:
    running += people[k]
    print(f"  {k}: {people[k] / 1e6:.2f} million, {100 * people[k] / total:.1f}%, {len(cities[k])}, {reported[k]}, {group_of.get(k, 'nobody has looked')}, running {100 * running / total:.0f}%")
print("\nSmall municipal services: the last half of the providers by size serves", f"{100 * sum(sorted(people.values())[:len(people) // 2]) / total:.1f}% of the people")
