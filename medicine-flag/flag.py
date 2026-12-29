"""How often is a price flag right when it uses few earlier purchases? RULE.md, published first, says how this is decided.

python flag.py         downloads the yearly files of Banco de Preços em Saúde (32 MB) and prints everything
python flag.py test    only the invented prices

It prints no buyer and no supplier. A high price is unusual, not wrong.
"""
import csv, io, os, random, sys, urllib.request, zipfile
from bisect import bisect_left, bisect_right
from collections import defaultdict
from datetime import date
from statistics import median

SOURCE = "https://s3.sa-east-1.amazonaws.com/ckan.saude.gov.br/BPS/csv/{0}_csv.zip"
FOLDER, YEARS, BULK, HIGH, AFTER, OTHERS = "bps2", range(2020, 2027), 50_000, 1.5, 90, 5
RECENT, LONG, NEVER = 183, 730, 10 ** 7
SIMVASTATIN, CLOSED, PRICE, ITSELF = "267747", date(2026, 3, 13).toordinal(), .1260, "46523239"


def day(text):
    if not text:
        return NEVER
    d, m, y = text.split("/")
    return date(int(y), int(m), int(d)).toordinal()


def purchases():
    """medicine: [(day bought, day public, buyer, state, price, quantity)]"""
    found, count, seen = defaultdict(list), defaultdict(int), set()
    for year in YEARS:
        name = f"{FOLDER}/{year}.zip"
        if not os.path.exists(name):
            os.makedirs(FOLDER, exist_ok=True)
            urllib.request.urlretrieve(SOURCE.format(year), name)
        with zipfile.ZipFile(name) as z:
            text = z.read(z.namelist()[0]).decode("utf-8-sig")
        for row in csv.DictReader(io.StringIO(text), delimiter=";"):
            count["rows"] += 1
            unit = row["un_fornecimento"].strip().upper()
            if not unit.startswith(("COMPRIMIDO", "CÁPSULA")) or row["tp_compra"] != "ADMINISTRATIVA":
                continue
            count["tablets and capsules, not by court order"] += 1
            price, quantity = float(row["vl_preco_unitario"] or 0), float(row["qt_medicamento"] or 0)
            if price <= 0 or quantity < BULK:
                continue
            same = tuple(v for k, v in row.items() if k != "co_seq_bps")          # everything but the number of the row
            if same in seen:
                count["repeated"] += 1
                continue
            seen.add(same)
            count["used"] += 1
            public = day(row["dt_insercao"])
            count["used, with no day of entry"] += public == NEVER
            found[row["co_catmat"].strip(), unit].append((day(row["dt_compra"]), public, row["cnpj_instituicao"], row["sg_uf"], price, quantity))
    print("PURCHASES: " + ", ".join(f"{v:,} {k}" for k, v in count.items()) + f", {len(found):,} medicines")
    return found


def verdicts(found):
    """For each purchase from 2021 on: its year, its price, whether it was really high, and the earlier purchases that a city could see."""
    for medicine, rows in found.items():
        rows = sorted(rows)
        days, public = [r[0] for r in rows], sorted((r[1], r[2], r[3], r[4]) for r in rows)
        public_days = [p[0] for p in public]
        for bought, _, buyer, state, price, _ in rows:
            year = date.fromordinal(bought).year
            after = [r[4] for r in rows[bisect_left(days, bought):bisect_right(days, bought + AFTER)] if r[2] != buyer]
            if year < 2021 or len(after) < OTHERS:
                continue
            end = bisect_left(public_days, bought)
            seen = {n: [(p[2], p[3]) for p in public[bisect_left(public_days, bought - n):end] if p[1] != buyer] for n in (RECENT, LONG)}
            yield year, medicine, price, price >= HIGH * median(after), state, seen


def show(cells, total, title):
    print(f"\n{title}: {total[0]:,} purchases, {total[1]:,} really high ({100 * total[1] / max(1, total[0]):.0f}%), {len(total[2])} medicines")
    for name, (answers, flags, right, high) in cells.items():
        print(f"  {name}: {f'{answers:,} answers, ' if answers != total[0] else ''}{flags:,} flags, {100 * right / max(1, flags):.0f}% right, {100 * right / max(1, high):.0f}% of the really high found")


def test(found, years, title, seed=7):
    draw = random.Random(seed)
    one, two = defaultdict(lambda: [0, 0, 0, 0]), defaultdict(lambda: [0, 0, 0, 0])
    totals = [0, 0, set()], [0, 0, set()]

    def add(cells, name, price, middle, high):
        for limit in (1.5, 2):
            cell, flag = cells[f"{limit} times, {name}"], price >= limit * middle
            cell[0] += 1; cell[1] += flag; cell[2] += flag and high; cell[3] += high

    for year, medicine, price, high, state, seen in verdicts(found):
        if year not in years:
            continue
        near, far = ([p for _, p in seen[n]] for n in (RECENT, LONG))
        if len(near) >= 5 and len(far) >= 20:
            totals[0][0] += 1; totals[0][1] += high; totals[0][2].add(medicine)
            for name, prices in (("last 24 months", far), ("last 6 months", near)):
                for size in (2, 5, None):
                    add(one, f"{size or 'all'} of the {name}", price, median(draw.sample(prices, size) if size else prices), high)
        near, far = ([p for s, p in seen[n] if s == state] for n in (RECENT, LONG))
        if len(far) >= 2:
            totals[1][0] += 1; totals[1][1] += high; totals[1][2].add(medicine)
            add(two, "all of the last 24 months", price, median(far), high)
            if len(near) >= 2:
                add(two, "only the last 6 months", price, median(near), high)
            add(two, "prefer recent", price, median(near if len(near) >= 2 else far), high)
    order = lambda cells: dict(sorted(cells.items(), key=lambda c: c[0][:3]))
    show(order(one), totals[0], title + ", TEST 1, many earlier purchases")
    show(order(two), totals[1], title + ", TEST 2, only buyers of the same state")


def invented():
    """The usual price has some noise and does not change with time. One purchase in ten costs three times more."""
    make = random.Random(1)
    for spread in (0, .3):
        rows, start = [], date(2020, 1, 1).toordinal()
        for i in range(4000):
            bought = start + make.randrange(2500)
            rows.append((bought, bought + make.randrange(60), f"b{make.randrange(400)}", make.choice("ABCDEFGHIJ"), .05 * (3 if make.random() < .1 else 1) * 2.718281828 ** make.gauss(0, spread), 60_000))
        test({"invented": rows}, range(2021, 2027), f"INVENTED PRICES, spread {spread}")


def sao_bernardo(found):
    rows = [r for r in found[SIMVASTATIN, "COMPRIMIDO"] if not r[2].startswith(ITSELF)]
    print(f"\nSAO BERNARDO: R$ {PRICE:.4f} against simvastatin 20 mg, tablets, 50,000 or more, other buyers")
    for name, prices in (("bought in the 12 months before the bids closed", [r[4] for r in rows if CLOSED - 365 <= r[0] < CLOSED]),
                         ("of these, already public that day", [r[4] for r in rows if CLOSED - 365 <= r[0] < CLOSED and r[1] < CLOSED]),
                         ("bought in the 90 days after", [r[4] for r in rows if CLOSED <= r[0] <= CLOSED + AFTER]),
                         ("a million tablets or more, 12 months before to 90 days after", [r[4] for r in rows if CLOSED - 365 <= r[0] <= CLOSED + AFTER and r[5] >= 1e6])):
        if prices:
            prices.sort()
            print(f"  {name}: {len(prices)} purchases, R$ {prices[0]:.4f} to {prices[-1]:.4f}, middle {median(prices):.4f}; {sum(p < PRICE for p in prices)} paid less than São Bernardo, which is {PRICE / median(prices):.2f} times the middle")


if __name__ == "__main__":
    invented()
    if "test" not in sys.argv:
        print()
        found = purchases()
        test(found, (2025, 2026), "MAIN, bought in 2025 and 2026")
        test(found, range(2021, 2025), "ALREADY SEEN, 2021 to 2024")
        for year in range(2021, 2027):
            test(found, (year,), f"ONLY {year}")
        sao_bernardo(found)
