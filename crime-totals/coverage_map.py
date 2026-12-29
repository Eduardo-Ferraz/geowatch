"""Draw the draft coverage map asked for in Tokens4Humanity/.github issue 21.

What each state can offer for 2024, for two crimes. No count of any city appears.
The classes are read from output.txt, written by compare.py; the state sites
that were opened by hand are listed in STATE_SITES.

Usage: uv run --no-project --with matplotlib coverage_map.py uf.json output.txt coverage-map.png
uf.json: https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR?formato=application/vnd.geo%2Bjson&qualidade=minima&intrarregiao=UF
"""

import json
import re
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Polygon

CODES = dict(zip(
    "11 12 13 14 15 16 17 21 22 23 24 25 26 27 28 29 31 32 33 35 41 42 43 50 51 52 53".split(),
    "RO AC AM RR PA AP TO MA PI CE RN PB PE AL SE BA MG ES RJ SP PR SC RS MS MT GO DF".split(),
))
# 80 city-months of homicide with a total of zero and no number of victims (checks.py).
BLANKS = {"RO"}
# Vehicle robbery by city in a file of the state itself, read for this check.
STATE_SITES = {"RJ", "SP"}
GOOD, PARTIAL, LOW = "#1d5fa8", "#8dbbe6", "#e3e6ea"


def classes(text):
    homicide, robbery = text.split("2. VEHICLE ROBBERY")[:2]
    robbery = robbery.split("3. CHANGE")[0]
    cities = {}
    for uf, sums, rows, total in re.findall(
        r"^\s+\*?\s*([A-Z]{2}): cities .*?published [\d,]+, (match|difference [+-]\d+); cities with rows (\d+) of (\d+)",
        homicide, re.M,
    ):
        cities[uf] = GOOD if sums == "match" and rows == total and uf not in BLANKS else PARTIAL
    if len(cities) != 27:
        raise ValueError(f"expected 27 states, read {len(cities)}")
    differ = set(re.findall(r"^\s+\*?\s*([A-Z]{2}): file .*?, difference", robbery, re.M))
    if "24 of 27 states match" not in robbery or len(differ) != 3:
        raise ValueError(f"expected 3 states with a difference, read {sorted(differ)}")
    return cities, {uf: GOOD if uf in STATE_SITES else LOW for uf in cities}, differ


def rings(geometry):
    shapes = geometry["coordinates"]
    return [shape[0] for shape in ([shapes] if geometry["type"] == "Polygon" else shapes)]


def main():
    shapes = {
        CODES[f["properties"]["codarea"]]: rings(f["geometry"])
        for f in json.load(open(sys.argv[1], encoding="utf-8"))["features"]
    }
    homicide, robbery, differ = classes(open(sys.argv[2], encoding="utf-8").read())
    plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]
    figure, axes = plt.subplots(1, 2, figsize=(11, 6.6), dpi=130)
    panels = [
        ("Homicide, 2024", homicide, set(), [
            (GOOD, "A row for every city, and the sum\nequals the published total (24 states)"),
            (PARTIAL, "Small gap: RJ differs by 2 victims, MT lacks one\ncity, RO has 80 city-months left blank"),
        ]),
        ("Vehicle robbery, 2024", robbery, differ, [
            (GOOD, "City numbers in the state's own file,\nand the sum equals the Ministry's total"),
            (LOW, "Only a state total read here"),
            (None, "The state total differs between the\nMinistry's two publications"),
        ]),
    ]
    for axis, (title, color, hatched, legend) in zip(axes, panels):
        for uf, outline in shapes.items():
            for ring in outline:
                axis.add_patch(Polygon(
                    [point[:2] for point in ring], closed=True, facecolor=color[uf], edgecolor="#6b7280" if uf in hatched else "white",
                    linewidth=0.8, hatch="////" if uf in hatched else None,
                ))
            largest = max(outline, key=len)
            x = (min(p[0] for p in largest) + max(p[0] for p in largest)) / 2
            y = (min(p[1] for p in largest) + max(p[1] for p in largest)) / 2
            axis.annotate(uf, (x, y), ha="center", va="center", fontsize=8,
                          color="white" if color[uf] == GOOD else "#1f2937")
        axis.set_xlim(-74.5, -34)
        axis.set_ylim(-34.3, 5.8)
        axis.set_aspect("equal")
        axis.axis("off")
        axis.set_title(title, loc="left", fontsize=14, fontweight="bold", color="#111827")
        axis.legend(
            handles=[
                Patch(facecolor=shade or "white", edgecolor="#6b7280", hatch=None if shade else "////", label=text)
                for shade, text in legend
            ],
            loc="upper left", bbox_to_anchor=(0, -0.01), frameon=False, fontsize=10, labelcolor="#1f2937",
        )
    figure.text(0.02, 0.012, "Sources: Ministry of Justice (Sinesp VDE file read on December 29, 2026; Mapa da Segurança Pública 2026), "
                "ISP-RJ, SSP-SP, IBGE outlines.", fontsize=8.5, color="#4b5563")
    figure.subplots_adjust(left=0.02, right=0.98, top=0.94, bottom=0.2, wspace=0.04)
    figure.savefig(sys.argv[3], facecolor="white")
    print({uf: c for uf, c in homicide.items() if c != GOOD}, sorted(differ))


if __name__ == "__main__":
    main()
