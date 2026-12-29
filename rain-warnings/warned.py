"""Before a deadly rain disaster in Brazil, was the town under a weather warning?

python warned.py read     read INMET's old warnings by number, one request per second.
                          It takes about 5 hours for 2021 to 2025. Stop and resume at will.
python warned.py compare  cross them with the federal disaster atlas (about 1 minute).

Read everything before comparing. A day counts only if every number that may hold one of
its warnings was read, and the output says how many days that leaves.
"""
import bisect, csv, functools, http.client, json, os, random, re, sys, time, urllib.request
from array import array
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta

HOST, FIRST, LAST = "apiprevmet3.inmet.gov.br", 35780, 52842
ATLAS = "https://atlasdigital.mdr.gov.br/arquivos/2026/BD_Atlas_1991_2025_v1.1_2026.08.06_Consolidado.csv"
DISASTERS = {"Chuvas Intensas", "Inundações", "Enxurradas", "Movimento de Massa", "Alagamentos"}
RAIN = {"Chuvas Intensas", "Tempestade", "Acumulado de Chuva"}
LEVEL = {"Moderate": 1, "Severe": 2, "Extreme": 3}
COLOR = ["none", "yellow", "orange", "red"]
START, END = date(2021, 8, 10).toordinal(), date(2025, 12, 31).toordinal()


def read():
    done = set()
    if os.path.exists("warnings.jsonl"):
        done = {json.loads(line)["n"] for line in open("warnings.jsonl", encoding="utf-8")}
    with open("warnings.jsonl", "a", encoding="utf-8") as out:
        for n in (n for n in range(FIRST, LAST) if n not in done):
            time.sleep(1)
            link = http.client.HTTPSConnection(HOST, timeout=40)
            link.request("GET", f"/avisos/rss/{n}", headers={"User-Agent": "Mozilla/5.0 (Tokens4Humanity)"})
            answer = link.getresponse()
            text = answer.read().decode("utf-8", "replace")
            link.close()
            field = lambda k: (re.search(rf"<{k}>([^<]*)</{k}>", text) or [0, None])[1]
            if answer.status == 200 and "<alert" in text:
                towns = re.search(r"<valueName>Municipios</valueName><value>([^<]*)", text)
                row = {"n": n, "id": field("identifier"), "sent": field("sent"), "type": field("msgType"),
                       "event": field("event"), "severity": field("severity"), "onset": field("onset"),
                       "expires": field("expires"), "refers": field("references"),
                       "towns": [int(c) for c in re.findall(r"\((\d{7})\)", towns[1])]}
            elif answer.status == 500 and "null" in text:
                row = {"n": n}  # this number was never used
            else:
                sys.exit(f"stopped at {n}: status {answer.status}")
            out.write(json.dumps(row, ensure_ascii=False) + "\n")


def atlas():
    if not os.path.exists("atlas.csv"):
        urllib.request.urlretrieve(ATLAS, "atlas.part")  # a download that stops halfway must not pass for the file
        os.replace("atlas.part", "atlas.csv")
    for r in csv.DictReader(open("atlas.csv", encoding="latin-1", newline=""), delimiter=";"):
        if r["descricao_tipologia"] in DISASTERS:
            day = date(*map(int, reversed(r["Data_Evento"][:10].split("/")))).toordinal()
            deaths = int(float(r["DH_MORTOS"].strip().replace(".", "").replace(",", ".") or 0))
            if START <= day <= END:
                yield day, int(r["Cod_IBGE_Mun"]), deaths, r["Nome_Municipio"], r["Sigla_UF"], r["descricao_tipologia"]


def compare(shift=3):
    rows, unread = [], set(range(FIRST, LAST))
    for line in open("warnings.jsonl", encoding="utf-8"):
        r = json.loads(line)
        if r["n"] >= LAST:  # the atlas ends in 2025
            continue
        unread.discard(r["n"])
        if "id" in r:
            r["towns"] = array("i", r["towns"])
            rows.append(r)
    unread = sorted(unread)
    rows.sort(key=lambda r: r["n"])

    def clock(text):  # a few are written as "24:00:00", "10:0:00" or "10:00"
        year, month, day, hour, *rest = map(int, re.findall(r"\d+", text[:-6]))
        return datetime(year, month, day, hour % 24, *rest) + timedelta(days=hour // 24)

    # "sent" holds UTC labeled as Brasília time, so 3 hours come off. See the post.
    # Cancellations, updates and a few warnings carry only a date, often the date of the warning
    # they refer to. Their own day comes from the next number that has a time.
    dated, top = [], 0
    for r in rows:
        if r["type"] == "Alert" and r["sent"][11:19] not in ("03:00:00", "00:00:00"):
            top = max(top, (clock(r["sent"]) - timedelta(hours=shift)).toordinal())
            dated.append((top, r["n"]))
            r["at"] = clock(r["sent"]) - timedelta(hours=shift)
            r["day"] = r["at"].toordinal()
    times = {r["n"]: r["at"] for r in rows if "at" in r}
    numbers = [n for _, n in dated]
    withdrawn, replaced, moment = {}, {}, {}
    for r in rows:
        if "day" not in r:
            after = min(bisect.bisect_left(numbers, r["n"]), len(dated) - 1)
            r["day"], r["at"] = dated[after][0], times[numbers[after]]
        if r["refers"] and r["type"] != "Alert":  # a message can refer to several versions
            for old in set(re.findall(r"urn:oid:[\w.]+", r["refers"])) - {r["id"]}:
                (withdrawn if r["type"] == "Cancel" else replaced)[old] = r["day"]
                if r["type"] == "Cancel":
                    moment[old] = r["at"]

    def number(day):
        return dated[min(bisect.bisect_left(dated, (day, 0)), len(dated) - 1)][1]

    complete = {}
    for day in range(START, dated[-1][0]):
        # No unread number between the last one known to be older than 3 days before and the first of the day after.
        i = bisect.bisect_left(dated, (day - 3, 0))
        first = dated[i - 1][1] + 1 if i else FIRST
        complete[day] = bisect.bisect_left(unread, first) == bisect.bisect_right(unread, number(day + 1))

    events = list(atlas())
    deadly = [e for e in events if e[2]]
    fatal_days, any_days = defaultdict(set), defaultdict(set)
    for e in events:
        any_days[e[1]].add(e[0])
        if e[2]:
            fatal_days[e[1]].add(e[0])
    # Warnings near deadly days were read first. These days are rainier, so they are weighted apart.
    deadly_dates = {e[0] for e in deadly}
    near = {d for d in range(START, END + 400) if any(d + k in deadly_dates for k in (-1, 0, 1, 2, 3))}

    under, alarms = defaultdict(list), {}
    place = {}  # municipality code: its position in the daily rows of alarms
    for r in rows:
        if r["event"] not in RAIN or r["type"] == "Cancel":
            continue
        begin, end, level = clock(r["onset"]), clock(r["expires"]), LEVEL[r["severity"]]
        if abs(begin.toordinal() - r["day"]) > 31:  # a start year typed as 0024
            begin = datetime.fromordinal(r["day"])
        if not begin < end <= begin + timedelta(days=31):  # a few have a mistyped end
            end = begin + timedelta(days=1)
        assert end - begin <= timedelta(days=31), r["n"]
        last = (end - timedelta(microseconds=1)).toordinal()
        ends = withdrawn.get(r["id"]), min(withdrawn.get(r["id"], LAST * 99), replaced.get(r["id"], LAST * 99))
        watched = fatal_days.keys() & set(r["towns"])
        for day in range(begin.toordinal(), last + 1):
            noon = datetime.fromordinal(day) + timedelta(hours=12)
            covered = lambda stop: (min(stop, noon + timedelta(hours=12)) - max(begin, noon - timedelta(hours=12))) / timedelta(hours=1)
            hours = covered(end), covered(min(end, moment.get(r["id"], end)))
            for town in watched:
                under[town, day].append((r["day"], level, *ends, hours))
            if day < END and complete.get(day):
                row = alarms.setdefault(day, bytearray(6000))
                for town in r["towns"]:
                    spot = place.setdefault(town, len(place))
                    if row[spot] < level:
                        row[spot] = level

    @functools.lru_cache(None)
    def level(town, day, before, rule="", back=0):
        """Highest level that covers the day, sent before it or at any time."""
        best = 0
        for d in range(day - back, day + 1):
            for sent, strength, cancelled, over, hours in under.get((town, d), ()):
                if (rule == "never cancelled" and cancelled or rule == "still valid" and over < day
                        or rule == "half the day" and hours[0] < 12
                        or rule == "half the day until cancelled" and hours[1] < 12):
                    continue
                if not before or sent < day:
                    best = max(best, strength)
        return best

    def ordinary(e):
        """Same 31 days of the calendar in the other years, away from deadly days of the town."""
        when, days = date.fromordinal(e[0]), []
        for year in range(2021, 2026):
            if year != when.year:
                center = date(year, when.month, min(when.day, 28 if when.month == 2 else 31)).toordinal()
                days += [d for d in range(center - 15, center + 16) if START <= d <= END
                         and not any(abs(d - f) <= 3 for f in fatal_days[e[1]])]
        return days

    known = [e for e in deadly if complete[e[0]]]
    base = {}
    for e in known:
        days = ordinary(e)
        base[e] = (sum(d in near for d in days) / len(days) if days else None,
                   [d for d in days if d in near and complete.get(d)], [d for d in days if d not in near and complete.get(d)])
    cases = [(before, strength) for before in (True, False) for strength in (1, 2, 3)]

    def usual(e, before, strength, **how):
        share, a, b = base[e]
        if share is None or (share > 0 and not a) or (share < 1 and not b):
            return None
        part = lambda days: sum(level(e[1], d, before, **how) >= strength for d in days) / len(days) if days else 0
        return share * part(a) + (1 - share) * part(b)

    def table(title, chosen, spread=False, late=0, **how):
        groups, lost = Counter(), Counter()
        chosen = [e for e in chosen if complete[e[0] - late]]
        for e in chosen:
            g = ("before the day" if level(e[1], e[0] - late, True, **how) else "on the day"
                 if level(e[1], e[0] - late, False, **how) else "none")
            groups[g] += 1
            lost[g] += e[2]
        print(f"\n{title}: {len(chosen)} records, {sum(lost.values())} deaths")
        for g in ("before the day", "on the day", "none"):
            print(f"  first warning {g}: {groups[g]} records ({100 * groups[g] / len(chosen):.0f}%), {lost[g]} deaths")
        paired = [(e, [(level(e[1], e[0] - late, b, **how) >= s, usual(e, b, s, **how)) for b, s in cases]) for e in chosen]
        paired = [(e, v) for e, v in paired if v[0][1] is not None]
        mean = lambda rows, i, j: 100 * sum(v[i][j] for _, v in rows) / len(rows)
        spells = []  # dates at most 3 days apart are drawn together, as one spell of rain
        for row in sorted(paired, key=lambda row: row[0][0]):
            if spells and row[0][0] - spells[-1][-1][0][0] <= 3:
                spells[-1].append(row)
            else:
                spells.append([row])
        draw = random.Random(7)
        samples = [[r for g in draw.choices(spells, k=len(spells)) for r in g] for _ in range(1000 if spread else 0)]
        print(f"  compared with ordinary days: {len(paired)} records in {len(spells)} spells of rain")
        for i, (before, strength) in enumerate(cases):
            line = f"  {COLOR[strength]} or above, sent {'before the day' if before else 'by the end of the day'}:"
            hit = sum(level(e[1], e[0] - late, before, **how) >= strength for e in chosen)
            line += f" {100 * hit / len(chosen):.0f}% of deadly days ({mean(paired, i, 0):.0f}% of those compared)"
            line += f", {mean(paired, i, 1):.1f}% of ordinary days"
            if spread:
                gap = sorted(mean(s, i, 0) - mean(s, i, 1) for s in samples)
                line += f", difference {gap[25]:.0f} to {gap[974]:.0f} points"
            print(line)

    print(f"{len(rows)} messages read, {len(unread)} numbers not read. {len(deadly)} deadly records, {sum(e[2] for e in deadly)} deaths")
    kinds = Counter(r["type"] for r in rows)
    rain = [r for r in rows if r["event"] in RAIN and r["type"] != "Cancel"]
    gone = [r for r in rain if r["id"] in withdrawn]
    print(f"{kinds['Cancel']} cancellations. {len(rain)} rain warnings, {len(gone)} cancelled later")
    again, hour = 0, timedelta(hours=1)
    by_time = sorted(rain, key=lambda x: x["at"])
    for r in gone:  # did a new rain warning for half of the same towns come within an hour?
        t, towns = moment[r["id"]], set(r["towns"])
        i = bisect.bisect_left(by_time, t - hour, key=lambda x: x["at"])
        j = bisect.bisect_right(by_time, t + hour, key=lambda x: x["at"])
        near_it = [x for x in by_time[i:j] if x["n"] > r["n"]]
        again += any(len(towns & set(x["towns"])) >= len(towns) / 2 for x in near_it)
    print(f"  in {again} of these, a new one for at least half of the same towns came within an hour")
    table("MAIN", known, True)
    table("Without warnings cancelled or replaced before the day", known, rule="still valid")
    table("Without any warning that was ever cancelled", known, rule="never cancelled")
    table("Warnings that cover at least 12 hours of the day", known, rule="half the day")
    table("The same, counting only the hours before a cancellation", known, rule="half the day until cancelled")
    table("As if every record were filed one day late", known, late=1)
    table("Day of the record or the day before", known, back=1)
    table("Without the ten deadliest", sorted(known, key=lambda e: -e[2])[10:])
    table("Without Rio Grande do Sul in April and May 2024", [e for e in known if not (
        e[4] == "RS" and date(2024, 4, 1).toordinal() <= e[0] <= date(2024, 5, 31).toordinal())])
    for kind in sorted(DISASTERS):
        table(kind, [e for e in known if e[5] == kind])
    for year in range(2021, 2026):
        table(str(year), [e for e in known if date.fromordinal(e[0]).year == year])
    print("\nDeadliest: level before the day, level by the end of the day")
    for e in sorted(known, key=lambda e: -e[2])[:15]:
        print(" ", date.fromordinal(e[0]), e[3], e[4], e[2], COLOR[level(e[1], e[0], True)], COLOR[level(e[1], e[0], False)])
    print("\nNo warning on the day. The last word is the highest level in the three days before")
    for e in known:
        if not level(e[1], e[0], False):
            print(" ", date.fromordinal(e[0]), e[3], e[4], e[2], e[5], COLOR[level(e[1], e[0] - 1, False, back=2)])

    print("\nMunicipality-days under a warning, estimated for the whole period")
    span = [d for d in range(START, END)]
    weight = {}
    for inside in (True, False):
        every = [d for d in span if (d in near) == inside]
        got = [d for d in every if complete[d]]
        weight[inside] = len(every) / len(got) if got else 0
        print(f"  days {'near deadly dates' if inside else 'elsewhere'}: {len(got)} read of {len(every)}")
    count = defaultdict(lambda: [0, 0, 0])
    struck = [defaultdict(set), defaultdict(set)]  # day: towns with a record, or a deadly one, on that day or the next
    for e in events:
        for day in (e[0], e[0] - 1):
            struck[0][day].add(e[1])
            if e[2]:
                struck[1][day].add(e[1])
    for day, row in alarms.items():
        w = weight[day in near]
        for s in (1, 2, 3):
            count[s][0] += w * row.count(s)
        for i in (0, 1):
            for town in struck[i][day] & place.keys():
                if strength := row[place[town]]:
                    count[strength][i + 1] += w
    for s in (1, 2, 3):
        n, record, fatal = count[s]
        print(f"  highest level {COLOR[s]}: {n:.0f} ({100 * n / 5570 / len(span):.1f}% of all), a disaster record that day or the next"
              f" in {100 * record / n:.2f}%, a deadly one in {100 * fatal / n:.3f}%")


if __name__ == "__main__":
    if sys.argv[1:] == ["read"]:
        read()
    elif sys.argv[1:2] == ["compare"]:
        compare(int(sys.argv[2]) if len(sys.argv) > 2 else 3)
    else:
        print(__doc__)
