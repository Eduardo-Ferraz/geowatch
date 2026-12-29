"""Four-week forecast of dengue cases in six capitals, made with the public numbers of the day and then frozen.

pip install numpy
python forecast.py    reads InfoDengue and prints one line per city. It forecasts the number of reported cases ("casos")

The model is the "cases only" one of known.py: a straight line on the logarithm of the cases, for the count four weeks
ahead, from this week, two and four weeks ago and the time of the year. This week is InfoDengue's own figure corrected
for delay ("casos_est"), because the raw one is far from complete. It learns from weeks that ended 26 weeks ago or more.
"""
import csv, math, os, statistics, time, urllib.request
from datetime import date, timedelta

import numpy as np

URL = "https://info.dengue.mat.br/api/alertcity?geocode={0}&disease=dengue&format=csv&ew_start=1&ew_end=53&ey_start=2014&ey_end={1}"
CITIES = {3304557: "Rio de Janeiro", 3550308: "São Paulo", 3106200: "Belo Horizonte", 5300108: "Brasília", 2304400: "Fortaleza", 1302603: "Manaus"}
DAY = timedelta(days=1)


def inputs(cases, start):
    turn = 2 * math.pi * ((start + 31 * DAY).timetuple().tm_yday - 1) / 365.25
    return [1] + [math.log1p(cases[start - 7 * k * DAY]) for k in (0, 2, 4)] + [math.sin(turn), math.cos(turn)]


if __name__ == "__main__":
    os.makedirs("historia", exist_ok=True)
    print("made on", date.today())
    for code, city in CITIES.items():
        name = f"historia/{code}.csv"
        if not os.path.exists(name):
            request = urllib.request.Request(URL.format(code, date.today().year), headers={"User-Agent": "Mozilla/5.0 (Tokens4Humanity)"})
            open(name, "wb").write(urllib.request.urlopen(request, timeout=60).read())
            time.sleep(1)
        rows = {date.fromisoformat(r["data_iniSE"]): r for r in csv.DictReader(open(name, encoding="utf-8"))}
        cases, corrected = ({d: float(r[k] or 0) for d, r in rows.items()} for k in ("casos", "casos_est"))
        last = max(rows)
        ahead = last + 28 * DAY
        train = [d for d in rows if d + 28 * DAY <= last - 182 * DAY and d - 28 * DAY in rows and d + 28 * DAY in rows]
        x, y = np.array([inputs(cases, d) for d in train]), np.array([math.log1p(cases[d + 28 * DAY]) for d in train])
        fit = np.linalg.lstsq(x, y, rcond=None)[0]
        spread = statistics.quantiles([float(e) for e in y - x @ fit], n=10)
        middle = float(np.dot(inputs(corrected, last), fit))
        print(f"{city} | week from {last} | reported so far {cases[last]:.0f}, corrected for delay {corrected[last]:.0f} | FORECAST for the week from {ahead}: "
              f"{math.expm1(middle):.0f} cases (80% range {math.expm1(middle + spread[0]):.0f} to {math.expm1(middle + spread[-1]):.0f}) | "
              f"same as now {corrected[last]:.0f} | one year before {cases[ahead - 364 * DAY]:.0f} | updated {rows[last]['versao_modelo']}, {len(train)} weeks learned")
