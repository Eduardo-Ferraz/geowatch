"""Highest temperature of each local day, 2008 to 2025, at the main city of the 510 regions. No deaths here.

python grid.py [region ...]   writes grid.csv.gz (region, day, °C) and points.csv
"""
import csv, gzip, io, json, sys, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

import fsspec
import numpy as np
from omfiles import OmFileReader

PLACE = "openmeteo/data/copernicus_era5_land/temperature_2m/"
SEATS = "https://raw.githubusercontent.com/kelvins/municipios-brasileiros/main/csv/municipios.csv"
STEP = 504  # hours in one file of the recent years
FIRST, LAST = date(2008, 1, 1), date(2025, 12, 31)
START = datetime(2008, 1, 1, tzinfo=timezone.utc)
HOURS = ((LAST - FIRST).days + 2) * 24
kept = threading.local()


def files():
    """Each file, with the hour where it starts after START and how many hours it has."""
    for year in range(2008, 2022):
        begin = datetime(year, 1, 1, tzinfo=timezone.utc)
        yield f"year_{year}.om", int((begin - START).total_seconds() // 3600), int((datetime(year + 1, 1, 1, tzinfo=timezone.utc) - begin).total_seconds() // 3600)
    number = int(datetime(2022, 1, 1, tzinfo=timezone.utc).timestamp() // (STEP * 3600))
    while (begin := number * STEP - int(START.timestamp() // 3600)) < HOURS:
        yield f"chunk_{number}.om", begin, STEP
        number += 1


def read(name, y, x):
    if not hasattr(kept, "open"):
        kept.open, kept.disk = {}, fsspec.filesystem("s3", anon=True, skip_instance_cache=True)
    for attempt in range(5):
        try:
            if name not in kept.open:
                kept.open.clear()
                kept.open[name] = OmFileReader.from_fsspec(kept.disk, PLACE + name)
            return np.asarray(kept.open[name][y:y + 1, x:x + 1, :], dtype="float32").ravel()
        except Exception as error:
            kept.open.clear()
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)


def nearest(lat, lon, probe="year_2016.om"):
    """The nearest cell that has data. The sea has none."""
    y0, x0 = round((lat + 90) * 10), round((lon + 180) * 10)
    near = [(((y / 10 - 90 - lat) ** 2 + ((x / 10 - 180 - lon) * np.cos(np.radians(lat))) ** 2) ** 0.5, y, x)
            for y in range(y0 - 3, y0 + 4) for x in range(x0 - 3, x0 + 4)]
    for far, y, x in sorted(near):
        if np.isfinite(read(probe, y, x)).all():
            return y, x, far * 111.2
    raise SystemExit(f"no land near {lat}, {lon}")


def main(only):
    regions = [r for r in json.load(open("heat-br.json", encoding="utf-8"))["regions"] if not only or r[0] in only]
    text = urllib.request.urlopen(SEATS, timeout=60).read().decode("utf-8-sig")
    seats = {r["codigo_ibge"]: (float(r["latitude"]), float(r["longitude"])) for r in csv.DictReader(io.StringIO(text))}
    clocks = {k: v for k, v in json.load(open("heat-br.json", encoding="utf-8"))["clocks"].items()}
    with ThreadPoolExecutor(24) as pool:
        cells = list(pool.map(lambda r: nearest(*seats[r[2]]), regions))
        with open("points.csv", "w", encoding="utf-8", newline="") as out:
            csv.writer(out).writerows([("region", "city", "lat", "lon", "cell_lat", "cell_lon", "km", "clock")] + [
                (r[0], r[2], *seats[r[2]], round(y / 10 - 90, 1), round(x / 10 - 180, 1), round(far, 1), clocks.get(r[2], r[3])) for r, (y, x, far) in zip(regions, cells)])
        series = np.full((len(regions), HOURS), np.nan, dtype="float32")
        for name, begin, hours in files():
            tick = time.time()
            for i, values in enumerate(pool.map(lambda c: read(name, c[0], c[1]), cells)):
                a, b = max(begin, 0), min(begin + hours, HOURS)
                fresh = values[a - begin:b - begin]  # a file can start or end with empty hours that another one has
                series[i, a:b] = np.where(np.isfinite(fresh), fresh, series[i, a:b])
            print(name, round(time.time() - tick), "s", flush=True)
    days = (LAST - FIRST).days + 1
    with gzip.open("grid.csv.gz", "wt") as out:
        for r, hourly in zip(regions, series):
            shift = -clocks.get(r[2], r[3])
            local = hourly[shift:shift + days * 24].reshape(days, 24)
            lost = int(np.isnan(local).any(axis=1).sum())
            if lost:
                print(r[0], r[1], lost, "days with a missing hour", flush=True)
            for k, top in enumerate(local.max(axis=1)):
                if np.isfinite(top):
                    out.write(f"{r[0]},{FIRST + timedelta(k)},{top:.2f}\n")


if __name__ == "__main__":
    main(set(sys.argv[1:]))
