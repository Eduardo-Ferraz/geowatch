"""Test 4 of RULE.md: the model frozen by Geowatch pull request 65, started from what each city knew at the time.

python frozen_model.py    needs cases/, written by cases.py. Downloads scripts/dengue.py of the pull request
"""
import csv, glob, math, os, statistics, sys, urllib.request
from collections import defaultdict
from datetime import date

from cases import CITIES
from known import AHEAD, FIRST, LAST, Cases, sunday, week

SOURCE = "https://raw.githubusercontent.com/Tokens4Humanity/geowatch/cad9425/scripts/dengue.py"
VERSIONS = ("final numbers", "typed by then", "corrected")

if __name__ == "__main__":
    if not os.path.exists("dengue_pr65.py"):
        open("dengue_pr65.py", "wb").write(urllib.request.urlopen(SOURCE, timeout=60).read())
    sys.path.insert(0, os.getcwd())
    import dengue_pr65 as pr

    rows = defaultdict(list)
    for name in sorted(glob.glob("cases/*.csv")):
        for r in csv.DictReader(open(name, encoding="utf-8")):
            rows[r["city"]].append(r)
    cities = {name: Cases(rows[code]) for code, name in CITIES.items()}
    miss = {name: [[[], []] for _ in VERSIONS] for name in cities}
    said = [[0, 0] for _ in VERSIONS]
    rises = 0
    for year in range(2022, 2026):
        # fit() itself leaves out the last 12 weeks of the history it gets
        history = {name: [{"start": sunday(w).isoformat(), "cases": c.final[w]} for w in range(week(date(year, 1, 1)))] for name, c in cities.items()}
        codes, weights = pr.fit(history)
        for name, c in cities.items():
            for target in range(FIRST, LAST + 1):
                if sunday(target).year != year:
                    continue
                at, true = target - AHEAD, c.final[target]
                rose = true >= 50 and true >= 2 * c.final[at]
                rises += rose
                starts = ([c.final[at - k] for k in range(4)], [c.known(at - k, at) for k in range(4)], [c.corrected(k, at) for k in range(4)])
                for v, latest in enumerate(starts):
                    guess = math.expm1(sum(w * x for w, x in zip(weights, pr.describe(name, codes, latest, sunday(at).isoformat()))))
                    for m, forecast in enumerate((guess, latest[0])):
                        miss[name][v][m].append(abs(math.log1p(max(forecast, 0)) - math.log1p(true)))
                    if guess >= 50 and guess >= 2 * latest[0]:
                        said[v][not rose] += 1
    print("TEST 4. The model of pull request 65, four weeks ahead. Average distance between logarithms: model / same as this week")
    print("  city | weeks |", " | ".join(VERSIONS))
    mean = {name: [[statistics.mean(x) for x in v] for v in m] for name, m in miss.items()}
    for name, m in mean.items():
        print(f"  {name} | {len(miss[name][0][0])} |", " | ".join(f"{a:.3f} / {b:.3f}" for a, b in m))
    print("  all six |  |", " | ".join(f"{statistics.mean(m[v][0] for m in mean.values()):.3f} / {statistics.mean(m[v][1] for m in mean.values()):.3f}" for v in range(3)))
    print(f"  too kind in {sum(m[2][0] > m[0][0] for m in mean.values())} of 6 cities, the model beats the simple guess in real use in {sum(m[2][0] < m[2][1] for m in mean.values())} of 6")
    print(f"  weeks when cases at least doubled in four weeks, to 50 or more: {rises}")
    for v, (right, wrong) in enumerate(said):
        print(f"    {VERSIONS[v]}: the model said so and was right {right} times, wrong {wrong}")
