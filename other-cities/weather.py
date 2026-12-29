"""Hourly temperature of every INMET station in a state capital, 2012 to 2025. Then: which capitals meet the rule?"""
import functools, io, os, re, sys, unicodedata, zipfile
from collections import defaultdict
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "rio-heat"))
from heat_summers import INMET, Remote

CAPITALS = {"AC": "RIO BRANCO", "AL": "MACEIO", "AP": "MACAPA", "AM": "MANAUS", "BA": "SALVADOR", "CE": "FORTALEZA", "DF": "BRASILIA",
            "ES": "VITORIA", "GO": "GOIANIA", "MA": "SAO LUIS", "MT": "CUIABA", "MS": "CAMPO GRANDE", "MG": "BELO HORIZONTE",
            "PA": "BELEM", "PB": "JOAO PESSOA", "PR": "CURITIBA", "PE": "RECIFE", "PI": "TERESINA", "RJ": "RIO DE JANEIRO",
            "RN": "NATAL", "RS": "PORTO ALEGRE", "RO": "PORTO VELHO", "RR": "BOA VISTA", "SC": "FLORIANOPOLIS", "SP": "SAO PAULO",
            "SE": "ARACAJU", "TO": "PALMAS"}
YEARS = range(2012, 2026)
WEST = {"AC": 5, "AM": 4, "MT": 4, "MS": 4, "RO": 4, "RR": 4}  # hours behind UTC, 3 in the other states
plain = lambda s: unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().upper()


@functools.cache
def local_day(day, evening_before):
    return date.fromisoformat(day.replace("/", "-")) - timedelta(days=evening_before)


def highs(data, state):
    """Highest temperature of each local day with 20 hourly readings or more."""
    lines = data.decode("latin-1").split("\n")
    top = next(i for i, x in enumerate(lines) if x.upper().startswith("DATA") and "HORA" in x.upper())
    at = next(i for i, x in enumerate(lines[top].upper().split(";")) if x.startswith("TEMPERATURA M") and "XIMA" in x)
    hours, west = defaultdict(list), WEST.get(state, 3)
    for line in lines[top + 1:]:
        part = line.split(";")
        if len(part) > at and part[at].strip():
            value = float(part[at].replace(",", "."))
            if -5 < value < 50:
                hours[local_day(part[0], int(part[1][:2]) < west)].append(value)
    return {d: (len(v), max(v)) for d, v in hours.items()}


if __name__ == "__main__":
    os.makedirs("capitals", exist_ok=True)
    # Older files give some stations only the name of the neighborhood. Newest first, so a station is then known by its code
    known = {name[5:-4] for name in os.listdir("capitals") if name.endswith(".csv")}
    for year in reversed(YEARS):
        if os.path.exists(f"capitals/{year}.all"):
            continue
        archive = zipfile.ZipFile(io.BufferedReader(Remote(INMET.format(year)), 1 << 18))
        for name in archive.namelist():
            found = re.search(r"INMET_\w+?_([A-Z]{2})_([A-Z]\d{3})_(.+?)_\d\d-\d\d-\d{4}", plain(name))
            if found and found[1] in CAPITALS and (found[3].strip().startswith(CAPITALS[found[1]]) or f"{found[1]}_{found[2]}" in known):
                known.add(f"{found[1]}_{found[2]}")
                if os.path.exists(f"capitals/{year}_{found[1]}_{found[2]}.csv"):
                    continue
                with open(f"capitals/{year}_{found[1]}_{found[2]}.csv", "wb") as out:
                    out.write(archive.read(name))
                print(year, found[1], found[2], found[3], flush=True)
        open(f"capitals/{year}.all", "w").close()
    print("ALL READ")
