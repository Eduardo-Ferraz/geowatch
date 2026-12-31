"""The same-day forecast of each city, from Open-Meteo's archive of previous model runs (GFS). About 16 minutes for 34 cities.

python forecasts_same_day.py src/cities.json src/outage-warning-br.json        both files are in pull request 73 of Geowatch
Writes same_day.csv: the highest gust of each day, with the latest run for each hour.
"""
import csv, json, sys, time, urllib.request
from collections import defaultdict

place = {city: row[1:3] for city, row in json.load(open(sys.argv[1], encoding="utf-8")).items()}
only = sys.argv[3:]                                          # some cities, to check a few without the whole download
with open("same_day.csv", "w", newline="") as f:
    out = csv.writer(f, lineterminator="\n")
    out.writerow(["city", "day", "gust0"])
    for city in only or sorted(json.load(open(sys.argv[2]))["cities"]):
        lat, lon = place[city]
        for a, b in (("2024-01-20", "2024-12-31"), ("2025-01-01", "2025-12-31"), ("2026-01-01", "2026-10-31")):
            url = f"https://previous-runs-api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&start_date={a}&end_date={b}&hourly=wind_gusts_10m&timezone=America%2FSao_Paulo&models=gfs_seamless"
            for attempt in range(6):
                try:
                    hourly = json.load(urllib.request.urlopen(url, timeout=90))["hourly"]
                    break
                except OSError as error:
                    print(city, a, error, flush=True)
                    time.sleep(30)
            else:
                raise SystemExit("no answer")
            days = defaultdict(list)
            for hour, gust in zip(hourly["time"], hourly["wind_gusts_10m"]):
                if gust is not None:
                    days[hour[:10]].append(gust)
            out.writerows([city, day, round(max(v), 2)] for day, v in days.items() if len(v) >= 20)
            time.sleep(2)
