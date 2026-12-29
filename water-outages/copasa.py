"""Can Copasa's public outage notices (Minas Gerais, Brazil) be read by a program? Reads the first page of the list and opens
each notice once, with 3 seconds between requests. Standard library only.

python copasa.py > copasa.txt
"""
import html, re, time, urllib.parse, urllib.request
from collections import Counter

LIST = "https://www.copasa.com.br/wps/portal/internet/imprensa/noticias/informacoes-sobre-abastecimento"
PHRASE = re.compile(r"A Copasa informa que, devido a (?P<cause>.+?) n[ao]s? (?:Cidade|Munic[íi]pio|Localidade|Distrito)[a-z]* de (?P<city>.+?),? o abastecimento de água.*?"
                    r"do dia (?P<start>\d\d/\d\d/\d{4} \(\d\d:\d\d:\d\d\)) até o dia (?P<end>\d\d/\d\d/\d{4} \(\d\d:\d\d:\d\d\))(?P<rest>.*?)A Companhia destaca", re.I)


def read(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; open-data-check)"})
    page = urllib.request.urlopen(request, timeout=40).read().decode("utf-8", "replace")
    time.sleep(3)
    return page


def text(page):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)[\s\S]*?</\1>", "", page)))).strip()


links = {}
for address, label in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>([\s\S]*?)</a>', read(LIST)):
    if "do Abastecimento" in text(label):
        links.setdefault(urllib.parse.urljoin(LIST, html.unescape(address)), text(label))
read_well, other, causes, cities, places = 0, [], Counter(), Counter(), 0
for address, label in links.items():
    try:
        page = text(read(address))
    except OSError as error:
        other.append(f"{label[:60]}: {type(error).__name__}")
        continue
    found = PHRASE.search(page)
    if not found:
        start = page.rfind("A Copasa informa")
        other.append(f"{label[:60]}: {page[start:start + 260] if start >= 0 else 'no notice text'}")
        continue
    read_well += 1
    causes[found["cause"].strip()] += 1
    cities[found["city"].strip()] += 1
    places += bool(re.search(r"AFETAD[OA]S?", found["rest"]))
print(f"{len(links)} notices on the first page. City, cause, start and expected end, with the hour, read in {read_well}. Neighborhoods or places named in {places}. {len(cities)} cities")
print("Causes:", dict(causes.most_common()))
print("Labels, first and last:", *list(links.values())[:1], "...", *list(links.values())[-1:])
print("Not read:", *other, sep="\n  ") if other else print("Not read: none")
