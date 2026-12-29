"""Daily outages of the chosen cities, from ANEEL's yearly files. RULE.md says how the cities are chosen.

python outages.py indqual.csv 2024.parquet 2025.parquet 2026.parquet        Needs duckdb. Writes cities.json and daily.csv.
"""
import csv, json, sys
from collections import defaultdict
import duckdb

SANTO_ANDRE_SET = 12973                                  # the set that is all in Santo André, in the first study
db = duckdb.connect()
db.execute("SET threads=2; SET memory_limit='1500MB'; SET temp_directory='duck_tmp'")
cities_of, name = defaultdict(set), {}
with open(sys.argv[1], encoding="cp1252") as f:
    for row in csv.DictReader(f, delimiter=";"):
        cities_of[int(row["IdeConjUnidConsumidoras"])].add(row["CodMunicipio"])
        name[row["CodMunicipio"]] = f"{row['NomMunicipio']}/{row['SigUF']}"
alone = {s: next(iter(c)) for s, c in cities_of.items() if len(c) == 1}

OLD = dict(set="IdeConjuntoUnidadeConsumidora", company="NumCPFCNPJ", kind="DscTipoInterrupcao", hit="NumUnidadeConsumidora", all="NumConsumidorConjunto")
NEW = dict(set="CodConjUnidadeConsumidora", company="NumCNPJDistribuidora", kind="DscFatoGeradorTipo", hit="QtdConsumidoresAfetados", all="QtdConsumidoresAtivos")
files = {2024: (sys.argv[2], OLD), 2025: (sys.argv[3], OLD), 2026: (sys.argv[4], NEW)}

path, c = files[2024]
size, company = {}, {}
for s, customers, owner in db.execute(f"""SELECT CAST({c['set']} AS BIGINT) s, median(CAST({c['all']} AS DOUBLE)), any_value(CAST({c['company']} AS VARCHAR))
                                          FROM read_parquet('{path}') WHERE {c['set']} IS NOT NULL GROUP BY s""").fetchall():
    if s in alone and customers:
        size[s], company[s] = customers, owner
people, owner = defaultdict(float), {}
for s, customers in size.items():
    people[alone[s]] += customers
    owner[alone[s]] = company[s]
chosen, used = [], defaultdict(int)
for city in sorted(people, key=people.get, reverse=True):
    if people[city] < 50000 or len(chosen) == 60:
        break
    if city != "3547809" and used[owner[city]] < 5:
        used[owner[city]] += 1
        chosen.append(city)
sets = {s: c for s, c in alone.items() if c in chosen and s in size}
sets[SANTO_ANDRE_SET] = "3547809"
print(f"{len(alone):,} sets of one city only, {len(people):,} cities with rows in 2024, {sum(v >= 50000 for v in people.values())} with 50,000 customers or more. Chosen: {len(chosen)}, {len(used)} companies, {sum(people[c] for c in chosen) / 1e6:.1f} million customers")
json.dump({c: dict(name=name[c], customers=people.get(c), company=owner.get(c)) for c in chosen + ["3547809"]}, open("cities.json", "w"), ensure_ascii=False, indent=0)

db.execute("CREATE TABLE sets(s BIGINT, city VARCHAR)")
db.executemany("INSERT INTO sets VALUES (?, ?)", list(sets.items()))
with open("daily.csv", "w", newline="", encoding="utf-8") as f:
    out = csv.writer(f)
    out.writerow(["city", "day", "customer_hours", "customers", "interruptions"])
    for year, (path, c) in files.items():
        raw, = db.execute(f"SELECT count(*) FROM read_parquet('{path}') WHERE CAST({c['set']} AS BIGINT) IN (SELECT s FROM sets)").fetchone()
        db.execute(f"""CREATE OR REPLACE TEMP TABLE rows AS SELECT DISTINCT * FROM read_parquet('{path}') WHERE CAST({c['set']} AS BIGINT) IN (SELECT s FROM sets)""")
        kept, = db.execute("SELECT count(*) FROM rows").fetchone()
        kinds = db.execute(f"SELECT {c['kind']}, count(*) FROM rows GROUP BY 1").fetchall()
        for row in db.execute(f"""
            WITH r AS (SELECT CAST({c['set']} AS BIGINT) s, CAST(DatInicioInterrupcao AS TIMESTAMP) a, CAST(DatFimInterrupcao AS TIMESTAMP) b,
                              CAST({c['hit']} AS DOUBLE) hit, CAST({c['all']} AS DOUBLE) total FROM rows WHERE {c['kind']} = 'Não Programada'),
                 t AS (SELECT city, sum(m) total FROM (SELECT s, median(total) m FROM r GROUP BY s) JOIN sets USING (s) GROUP BY city)
            SELECT city, CAST(a AS DATE) d, sum(hit * greatest(0, date_diff('second', a, b)) / 3600), any_value(t.total), count(*)
            FROM r JOIN sets USING (s) JOIN t USING (city) WHERE a IS NOT NULL AND b IS NOT NULL AND year(a) = {year} GROUP BY city, d ORDER BY city, d""").fetchall():
            out.writerow(row)
        print(f"{year}: {raw:,} rows of these sets, {kept:,} different. Kinds: {kinds}")
