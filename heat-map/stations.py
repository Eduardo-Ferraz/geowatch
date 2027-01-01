"""Highest temperature of each local day at the INMET stations within 50 km of a main city, 2008 to 2025. No deaths here.

python stations.py [year ...]   needs points.csv, writes near.csv and stations.csv.gz (station, day, readings, °C)
"""
import csv, functools, gzip, json, math, os, re, shutil, sys, time, unicodedata, urllib.request, zipfile
from collections import defaultdict
from datetime import date, timedelta

INMET = "https://portal.inmet.gov.br/uploads/dadoshistoricos/{}.zip"
NAME = re.compile(r"INMET_\w+?_([A-Z]{2})_([A-Z]\d{3})_")
plain = lambda s: unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().upper()


def far(lat1, lon1, lat2, lon2):
    a, b = math.radians(lat1), math.radians(lat2)
    h = math.sin((b - a) / 2) ** 2 + math.cos(a) * math.cos(b) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def number(text):
    return float(text.strip().replace(",", ".")) if text.strip() else math.nan


def head(lines):
    """Latitude and longitude, from the lines before the table."""
    found = {plain(x.split(";")[0]).strip(" :"): x.split(";")[1] for x in lines[:12] if ";" in x}
    return number(found["LATITUDE"]), number(found["LONGITUDE"])


@functools.cache
def a_date(text):
    return date(*map(int, re.split(r"[-/]", text)))


def days(lines, clock):
    """Readings and highest value of each local day. The maximum at hour H covers the hour before H."""
    top = next(i for i, x in enumerate(lines) if plain(x).startswith("DATA") and "HORA" in plain(x))
    at = next(i for i, x in enumerate(plain(lines[top]).split(";")) if x.startswith("TEMPERATURA MAXIMA NA HORA"))
    found = defaultdict(list)
    for line in lines[top + 1:]:
        part = line.split(";")
        if len(part) > at and part[at].strip():
            value = number(part[at])
            if -15 < value < 50:
                day = a_date(part[0])
                hour = int(part[1][:2])
                # 00 UTC is the hour that ended at midnight UTC: step back one hour, then to the local clock
                shift = (hour - 1 + clock) // 24
                found[day + timedelta(shift)].append(value)
    return found


def main(years):
    cities = [(r["region"], float(r["lat"]), float(r["lon"]), int(r["clock"])) for r in csv.DictReader(open("points.csv", encoding="utf-8"))]
    near = json.load(open("near.json")) if os.path.exists("near.json") else {}
    for year in sorted(years, reverse=True):
        if os.path.exists(f"{year}.csv"):
            continue
        kept = defaultdict(lambda: defaultdict(list))
        for attempt in range(5):
            try:
                request = urllib.request.Request(INMET.format(year), headers={"User-Agent": "Mozilla/5.0 (Tokens4Humanity)"})
                with urllib.request.urlopen(request, timeout=120) as page, open("year.zip", "wb") as out:
                    shutil.copyfileobj(page, out)
                    size = int(page.headers["Content-Length"])
                if os.path.getsize("year.zip") != size:  # a connection cut in the middle gives no error
                    raise OSError(f"{os.path.getsize('year.zip')} of {size} bytes")
                break
            except Exception as error:
                print(year, repr(error)[:80], flush=True)
                time.sleep(20 * (attempt + 1))
        else:
            raise SystemExit(f"{year} did not download")
        used = 0
        with zipfile.ZipFile("year.zip") as archive:
            for name in archive.namelist():
                found = NAME.search(plain(name))
                if not found:
                    continue
                lines = archive.read(name).decode("latin-1").splitlines()
                code = found[2]
                try:
                    lat, lon = head(lines)
                except (KeyError, ValueError, IndexError):
                    lat = math.nan
                if code not in near:  # the newest file with a position decides where the station is
                    if math.isnan(lat) or math.isnan(lon):
                        continue
                    near[code] = sorted((round(far(lat, lon, a, b), 1), region, clock) for region, a, b, clock in cities if far(lat, lon, a, b) <= 50)
                if near[code]:
                    used += 1
                    for day, values in days(lines, near[code][0][2]).items():
                        kept[code][day] += values
        os.remove("year.zip")
        json.dump(near, open("near.json", "w"))
        with open("part", "w") as out:
            for code in kept:
                out.writelines(f"{code},{day},{len(values)},{max(values)}\n" for day, values in kept[code].items())
        os.replace("part", f"{year}.csv")
        print(year, used, "stations used", flush=True)
    with open("near.csv", "w", newline="") as out:
        csv.writer(out).writerows([("station", "region", "km")] + [(c, r, k) for c, all_ in sorted(near.items()) for k, r, _ in all_])
    total = {}  # the last hours of a local year are in the file of the next one
    for year in years:
        for line in open(f"{year}.csv"):
            code, day, n, top = line.split(",")
            before = total.get((code, day), (0, -99.0))
            total[code, day] = before[0] + int(n), max(before[1], float(top))
    with gzip.open("stations.csv.gz", "wt") as out:
        out.writelines(f"{code},{day},{n},{top}\n" for (code, day), (n, top) in sorted(total.items()))


if __name__ == "__main__":
    main([int(y) for y in sys.argv[1:]] or range(2008, 2026))
