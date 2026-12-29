"""Vehicle robberies of 2024 in the 645 cities of São Paulo, from the state's own service, added up. One request at a time, 0.6 seconds between them.

python saopaulo.py        Prints only totals. Takes about ten minutes.
"""
import json, time, urllib.request


def read(path):
    for attempt in range(4):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request("https://www.ssp.sp.gov.br/v1/" + path, headers={"User-Agent": "open-data-check"}), timeout=40))["data"]
        except OSError as error:
            print(error, flush=True)
            time.sleep(20)
    raise SystemExit("no answer")


def robberies(kind, number):
    blocks = read(f"OcorrenciasMensais/RecuperaDadosMensaisAgrupados?ano=2024&grupoDelito=6&tipoGrupo={kind}&idGrupo={number}")
    return [r["total"] for b in blocks for r in b["listaDados"] if r["delito"]["delito"] == "ROUBO DE VEÍCULO"]


state, = robberies("ESTADO", 0)
cities = read("Municipios/RecuperaMunicipios")
total, zero, empty = 0, 0, 0
for n, city in enumerate(cities):
    value = robberies("MUNIC%C3%8DPIO", city["idMunicipio"])
    if len(value) == 1 and value[0] is not None:
        total += value[0]
        zero += value[0] == 0
    else:
        empty += 1
    time.sleep(0.6)
print(f"São Paulo, vehicle robberies, 2024: {len(cities)} cities add up to {total:,}, the state row says {state:,}. Cities with zero: {zero}. Without a number: {empty}")
