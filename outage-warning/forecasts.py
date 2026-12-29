"""Past forecasts of each city, from Open-Meteo's archive of previous model runs (GFS). Two seconds between requests.

python forecasts.py cities.json municipios.csv        municipios.csv has the coordinates of each city hall seat (github.com/kelvins/municipios-brasileiros).
Writes forecasts.csv: the highest gust, the total rain and the highest storm energy of each day, forecast one and two days before.
"""
import csv, json, sys, time, urllib.request
from collections import defaultdict

place = {r["codigo_ibge"]: (r["latitude"], r["longitude"]) for r in csv.DictReader(open(sys.argv[2], encoding="utf-8-sig"))}
names = [f"{v}_previous_day{d}" for d in (1, 2) for v in ("wind_gusts_10m", "precipitation", "cape")]
with open("forecasts.csv", "w", newline="") as f:
    out = csv.writer(f)
    out.writerow(["city", "day", "gust1", "rain1", "cape1", "gust2", "rain2", "cape2"])
    for city in json.load(open(sys.argv[1])):
        lat, lon = place[city]
        for a, b in (("2024-01-20", "2024-12-31"), ("2025-01-01", "2025-12-31"), ("2026-01-01", "2026-10-31")):
            url = f"https://previous-runs-api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&start_date={a}&end_date={b}&hourly={','.join(names)}&timezone=auto&models=gfs_seamless"
            for attempt in range(6):
                try:
                    hourly = json.load(urllib.request.urlopen(url, timeout=90))["hourly"]
                    break
                except OSError as error:
                    print(city, a, error, flush=True)
                    time.sleep(30)
            else:
                raise SystemExit("no answer")
            days = defaultdict(lambda: [[] for _ in names])
            for i, hour in enumerate(hourly["time"]):
                for k, n in enumerate(names):
                    if hourly[n][i] is not None:
                        days[hour[:10]][k].append(hourly[n][i])
            for day, v in days.items():
                out.writerow([city, day] + [("" if len(x) < 20 else round(sum(x) if k % 3 == 1 else max(x), 2)) for k, x in enumerate(v)])
            time.sleep(2)
        f.flush()
print("done")
