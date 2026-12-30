"""Build src/outage-warning-br.json from archived 2024 GFS forecasts and ANEEL records.

Reproduces the 2024 top-10-day wind-gust alert threshold per city for South and
Southeast Brazilian municipalities that pass the 2024-2026 ANEEL completeness
and year-to-year comparability filters from issue #66.
"""
from __future__ import annotations

import csv
from datetime import date, timedelta
import json
import math
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
CITIES_PATH = ROOT / "src" / "cities.json"
OUT_PATH = ROOT / "src" / "outage-warning-br.json"

EVIDENCE_BASE = (
    "https://raw.githubusercontent.com/Eduardo-Ferraz/geowatch/"
    "48fe6382c5a2cd8d42bcdd6d6e309296d57d97ba/outage-warning"
)
SOUTH_SOUTHEAST_STATES = {"PR", "SC", "RS", "SP", "RJ", "MG", "ES"}
START_DAY = date(2024, 1, 20)
END_DAY = date(2026, 10, 31)
LEARN_CUTOFF = "2025-01-01"
ALERT_TOP_SHARE = 10.0 / 366.0


def linear_quantile(values: list[float], q: float) -> float:
    """Match numpy.quantile default linear interpolation using pure stdlib."""
    if not values:
        raise ValueError("Cannot take quantile of an empty sequence")
    ordered = sorted(values)
    pos = q * (len(ordered) - 1)
    lo = int(math.floor(pos))
    hi = min(len(ordered) - 1, lo + 1)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (pos - lo)


def build_table(
    cities_info: dict,
    daily_rows: list[dict],
    forecast_rows: list[dict],
    geowatch_cities: dict,
) -> dict:
    days = [
        (START_DAY + timedelta(i)).isoformat()
        for i in range((END_DAY - START_DAY).days + 1)
    ]
    day_set = set(days)
    year_len = {
        y: sum(1 for d in days if d.startswith(f"{y}-"))
        for y in (2024, 2025, 2026)
    }

    city_ids = list(cities_info.keys())
    seen = {cid: {2024: 0, 2025: 0, 2026: 0} for cid in city_ids}
    count = {cid: {2024: 0, 2025: 0, 2026: 0} for cid in city_ids}
    customers = {cid: {2024: 0.0, 2025: 0.0, 2026: 0.0} for cid in city_ids}

    for row in daily_rows:
        day = row["day"]
        cid = row["city"]
        if day not in day_set or cid not in seen:
            continue
        yr = int(day[:4])
        seen[cid][yr] += 1
        count[cid][yr] += int(row["interruptions"])
        customers[cid][yr] = float(row["customers"])

    gust24 = {cid: [] for cid in city_ids}
    gust48 = {cid: [] for cid in city_ids}
    for row in forecast_rows:
        day = row["day"]
        cid = row["city"]
        if day not in day_set or day >= LEARN_CUTOFF or cid not in gust24:
            continue
        if row.get("gust1"):
            gust24[cid].append(float(row["gust1"]))
        if row.get("gust2"):
            gust48[cid].append(float(row["gust2"]))

    selected = {}
    for cid in sorted(city_ids):
        name = cities_info[cid]["name"]
        state = name[-2:]
        if state not in SOUTH_SOUTHEAST_STATES:
            continue
        if min(seen[cid][y] / year_len[y] for y in (2024, 2025, 2026)) < 0.5:
            continue
        rates = [count[cid][y] / year_len[y] for y in (2024, 2025, 2026)]
        cust_vals = [customers[cid][y] for y in (2024, 2025, 2026)]
        if min(rates) <= 0 or max(rates) > 5.0 * min(rates):
            continue
        if min(cust_vals) <= 0 or max(cust_vals) > 1.3 * min(cust_vals):
            continue
        if cid not in geowatch_cities:
            raise ValueError(f"City {cid} ({name}) missing from src/cities.json")
        t24 = round(linear_quantile(gust24[cid], 1.0 - ALERT_TOP_SHARE), 1)
        t48 = round(linear_quantile(gust48[cid], 1.0 - ALERT_TOP_SHARE), 1)
        if not (25.0 <= t24 <= 85.0 and 25.0 <= t48 <= 85.0):
            raise ValueError(f"Out-of-range gust thresholds for {cid}: {t24}, {t48}")
        selected[cid] = [t24, t48]

    return {
        "year": 2024,
        "basis": "GFS daily peak wind gust at 10 m, top 10 days of 2024 per city",
        "cities": selected,
    }


def fetch_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "geowatch-outage-warning"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8")


def main() -> int:
    geowatch_cities = json.loads(CITIES_PATH.read_text(encoding="utf-8"))
    cities_info = json.loads(fetch_text(f"{EVIDENCE_BASE}/cities.json"))
    daily_rows = list(csv.DictReader(fetch_text(f"{EVIDENCE_BASE}/daily.csv").splitlines()))
    forecast_rows = list(
        csv.DictReader(fetch_text(f"{EVIDENCE_BASE}/forecasts.csv").splitlines())
    )
    table = build_table(cities_info, daily_rows, forecast_rows, geowatch_cities)
    OUT_PATH.write_text(
        json.dumps(table, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(table['cities'])} cities to {OUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
