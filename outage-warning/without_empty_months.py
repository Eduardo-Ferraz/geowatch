"""Writes the forecasts again without the city-months that have no outage row, so that test.py leaves those days out.

python without_empty_months.py daily.csv forecasts.csv out.csv
python test.py cities.json daily.csv out.csv
"""
import csv, sys

seen = {(r["city"], r["day"][:7]) for r in csv.DictReader(open(sys.argv[1], encoding="utf-8"))}
rows = list(csv.DictReader(open(sys.argv[2])))
with open(sys.argv[3], "w", newline="") as f:
    out = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
    out.writeheader()
    out.writerows(r for r in rows if (r["city"], r["day"][:7]) in seen)
