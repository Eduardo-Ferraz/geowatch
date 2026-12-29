"""Keeps today's copy of the public dengue numbers of six capitals. Run it once a week.

python snapshot.py    writes snapshots/<today>/<city>.csv, exactly as InfoDengue returns it, and never overwrites a copy
"""
import os, time, urllib.request
from datetime import date

URL = ("https://info.dengue.mat.br/api/alertcity?geocode={0}&disease=dengue&format=csv&ew_start=1&ew_end=53&ey_start={1}&ey_end={2}")
CITIES = {3304557: "rio-de-janeiro", 3550308: "sao-paulo", 3106200: "belo-horizonte", 5300108: "brasilia", 2304400: "fortaleza", 1302603: "manaus"}

if __name__ == "__main__":
    today = date.today()
    folder = f"snapshots/{today}"
    os.makedirs(folder)
    for code, name in CITIES.items():
        request = urllib.request.Request(URL.format(code, today.year - 1, today.year), headers={"User-Agent": "Mozilla/5.0 (Tokens4Humanity)"})
        text = urllib.request.urlopen(request, timeout=60).read()
        lines = text.decode().splitlines()
        assert lines[0].startswith("data_iniSE,SE,") and len(lines) > 60, name
        open(f"{folder}/{name}.csv", "wb").write(text)
        newest = dict(zip(lines[0].split(","), lines[1].split(",")))
        print(name, len(lines) - 1, "weeks, newest", newest["SE"], "| cases", newest["casos"], "| corrected for delay", newest["casos_est"], "| updated", newest["versao_modelo"])
        time.sleep(1)
