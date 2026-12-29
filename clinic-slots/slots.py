"""How many booked slots end empty in Curitiba's clinics, and would extra bookings help? RULE.md, published first, says how this is decided.

python slots.py         prints everything
python slots.py test    only the simulation with invented bookings

Needs seven "Agendamentos" files of the city, saved as dados/YYYY-MM-06_Agendamentos.csv:
https://dadosabertos.curitiba.pr.gov.br/conjuntodado/detalhe?chave=476294A4-E9E3-4EB0-A8B0-C774280C9932
Prints only totals of the city. No row, person or professional code is printed or saved.
"""
import math, random, sys
from collections import defaultdict
from functools import lru_cache

import duckdb

# The file and the months taken from it. January 2026 is in none of the files opened
FILES = {"2025-12": ("2025-06", "2025-07", "2025-08"), "2026-03": ("2025-09", "2025-10", "2025-11"), "2026-04": ("2025-12",), "2026-05": ("2026-02",),
         "2026-06": ("2026-03", "2026-04", "2026-05"), "2026-09": ("2026-06", "2026-07", "2026-08"), "2026-12": ("2026-09", "2026-10", "2026-11")}
RISK, NOON = .10, 13


def slots():
    """One row for each clinic, professional, day and time, with the best thing that happened in it."""
    db = duckdb.connect()
    db.sql("set memory_limit='1GB'; set threads=2")
    db.sql(f"""create table booking as select UMS_AGENDAMENTO clinic, COD_PROFISSIONAL who, strptime(DATA_ATENDIMENTO, '%d/%m/%Y')::date as day, HORA_ATENDIMENTO as time_of_day,
        STATUS_AGENDAMENTO status, COD_CIDADAO person, DESDOBRAMENTO next_step from read_csv({[f"dados/{name}-06_Agendamentos.csv" for name in FILES]}, delim=';', header=true, all_varchar=true, encoding='latin-1', filename=true)
        where {" or ".join(f"(filename like '%{name}-06%' and strftime(strptime(DATA_ATENDIMENTO, '%d/%m/%Y'), '%Y-%m') in {months + ('',)})" for name, months in FILES.items())}""")
    print("Bookings by status")
    for status, n, share in db.sql("select status, count(*), 100 * count(*) / sum(count(*)) over () from booking group by 1 order by 2 desc").fetchall():
        print(f"  {status}: {n:,} ({share:.1f}%)")
    print("  first and last day, clinics:", *db.sql("select min(day), max(day), count(distinct clinic) from booking").fetchone())
    print("  rows repeated in the columns used here:", db.sql("select count(*) - (select count(*) from (select distinct * from booking)) from booking").fetchone()[0])
    db.sql("""create table slot as select clinic, who, day, time_of_day, count(*) as n,
        case when bool_or(status = 'Realizado') then 'done' when bool_or(status = 'Faltoso') then 'missed' when bool_or(status = 'Cancelado') then 'cancelled' else 'other' end as fate
        from booking group by all""")
    return db


def first(db):
    total = db.sql("select count(*) from slot").fetchone()[0]
    print(f"\nFIRST QUESTION: {total:,} slots booked at least once")
    for fate, n in db.sql("select fate, count(*) from slot group by 1 order by 2 desc").fetchall():
        print(f"  {fate}: {n:,} ({100 * n / total:.1f}%)")
    print("  by month: " + ", ".join(f"{m} {a:.0f}% done {b:.0f}% missed {c:.0f}% cancelled" for m, a, b, c in db.sql(
        "select strftime(day, '%Y-%m'), 100 * avg((fate = 'done')::int), 100 * avg((fate = 'missed')::int), 100 * avg((fate = 'cancelled')::int) from slot group by 1 order by 1").fetchall()))
    print("  no-shows among slots still booked, by clinic: " + ", ".join(f"{k} {v:.0f}%" for k, (v,) in zip(("lowest", "a quarter below", "middle", "a quarter above", "highest"), db.sql(
        "select unnest(quantile_cont(r, [0, .25, .5, .75, 1])) from (select 100 * avg((fate = 'missed')::int) r from slot where fate in ('done', 'missed') group by clinic having count(*) >= 500)").fetchall())))
    print("  slots with two or more bookings, and people with two done bookings on one day:", *db.sql(
        "select (select count(*) from slot where n > 1), (select count(*) from (select person, day from booking where status = 'Realizado' group by all having count(*) > 1))").fetchone())


@lru_cache(None)
def extra(size, miss):
    """The most extra bookings that keep the chance of more arrivals than slots at RISK or less."""
    k, come = 0, 1 - miss
    while True:
        n = size + k + 1
        over = sum(math.comb(n, a) * come ** a * miss ** (n - a) for a in range(size + 1, n + 1))
        if over > RISK:
            return k
        k += 1


def second(half, months, one_rate=False, show=True):
    """half: {(clinic, day, part): (done, missed)}"""
    draw, sums = random.Random(7), defaultdict(lambda: [0, 0])
    for (clinic, day, _), (done, missed) in half.items():
        for key in ((clinic, day[:7]), ("all", day[:7])):
            sums[key][0] += done; sums[key][1] += missed
    lines, total, given = [], [0] * 6, defaultdict(int)
    for i in range(3, len(months)):
        month, before = months[i], months[i - 3:i]
        row = [0] * 6                                      # half days, slots, seen today, extra booked, crowded half days, people too many
        came = 0
        for (clinic, day, part), (done, missed) in half.items():
            if day[:7] != month:
                continue
            past = [sum(sums["all" if one_rate else clinic, m][j] for m in before) for j in (0, 1)]
            if sum(past) < 100:
                k = 0
            else:
                k = extra(done + missed, round(past[1] / sum(past), 2))
            given[min(k, 2)] += 1
            now = sums[clinic, month]
            more = sum(draw.random() < now[0] / sum(now) for _ in range(k))
            size = done + missed
            came += more
            row = [a + b for a, b in zip(row, (1, size, done, k, done + more > size, max(0, done + more - size)))]
        lines.append((month, came, row))
        total = [a + b for a, b in zip(total, row)]
    came = sum(c for _, c, _ in lines)
    text = lambda name, c, r: f"  {name}: {r[2]:,} seen today, {r[3]:,} extra bookings, {c:,} more people come ({100 * c / r[2]:+.1f}%), {100 * r[4] / r[0]:.1f}% of half days with too many, by {r[5] / max(1, r[4]):.1f} people; {100 * r[5] / max(1, c):.0f}% of the extra people do not fit"
    if show:
        for month, c, r in lines:
            print(text(month, c, r))
    print(text("all months", came, total) + f"; {total[0]:,} half days with {total[1] / total[0]:.1f} slots on average")
    print("    extra bookings in a half day: " + ", ".join(f"{name} {100 * given[k] / total[0]:.0f}%" for k, name in enumerate(("none", "one", "two or more"))))


def third(db):
    """Added after the results. Each professional alone, and how long the extra person would wait for an empty slot."""
    rows = db.sql(f"""select clinic, who, strftime(day, '%Y-%m-%d'), (left(time_of_day, 2)::int >= {NOON})::int,
        list(left(time_of_day, 2)::int * 60 + right(time_of_day, 2)::int order by time_of_day), list(fate = 'done' order by time_of_day)
        from slot where fate in ('done', 'missed') group by 1, 2, 3, 4 order by 1, 2, 3, 4""").fetchall()
    half = {((c, w), d, p): (sum(f), len(f) - sum(f)) for c, w, d, p, _, f in rows}
    months, rate, draw = sorted({d[:7] for _, d, _ in half}), defaultdict(lambda: [0, 0]), random.Random(7)
    for ((c, _), d, _), (done, missed) in half.items():
        rate[c, d[:7]][0] += done; rate[c, d[:7]][1] += missed
    seen = booked = came = late = crowded = turns = 0
    waits = []
    for c, w, d, p, times, done in rows:
        i = months.index(d[:7])
        if i < 3:
            continue
        past = [sum(rate[c, m][j] for m in months[i - 3:i]) for j in (0, 1)]
        k = extra(len(times), round(past[1] / sum(past), 2)) if sum(past) >= 100 else 0
        now, empty, over = rate[c, d[:7]], [j for j, x in enumerate(done) if not x], 0
        seen += sum(done); booked += k; turns += 1
        for e in range(k):
            if draw.random() < now[0] / sum(now):
                came += 1
                place = e * len(times) // k                # extra bookings spread over the half day
                free = next((j for j in empty if j >= place), None)
                if free is None:
                    over += 1
                else:
                    empty.remove(free); waits.append(times[free] - times[place])
        late += over; crowded += over > 0
    waits.sort()
    print(f"\nADDED AFTER THE RESULTS. Each professional alone, {turns:,} half days. The extra person takes only the slot of someone who did not come")
    print(f"  {seen:,} seen today, {booked:,} extra bookings, {came:,} more people come ({100 * came / seen:+.1f}%), {came - late:,} fit in an empty slot ({100 * (came - late) / seen:+.1f}%), {late:,} are left for the end ({100 * late / came:.0f}%), in {100 * crowded / turns:.1f}% of the half days")
    print(f"  wait of those who fit: half wait {waits[len(waits) // 2]} minutes or less, nine in ten {waits[9 * len(waits) // 10]} or less, {100 * sum(x == 0 for x in waits) / len(waits):.0f}% do not wait")
    print("  slots with more than one person booked and not cancelled: " + "{:,} of {:,}, two people seen in {:,}".format(*db.sql("""select count(*) filter (n > 1), count(*), count(*) filter (r > 1) from
        (select count(distinct person) n, count(distinct person) filter (status = 'Realizado') r from booking where status in ('Realizado', 'Faltoso') group by clinic, who, day, time_of_day)""").fetchone()))


def review(db):
    """Added after the independent review."""
    print("\nADDED AFTER THE INDEPENDENT REVIEW")
    one = lambda text: db.sql(text).fetchone()
    print("  done bookings {:,}, different people in them {:,}".format(*one("select count(*), count(distinct person) from (select distinct * from booking) where status = 'Realizado'")))
    print("  bookings with a next step on record: done {:.0f}%, done and sent to a doctor {:.0f}%, missed {:.1f}%".format(*one("""select 100 * avg((next_step <> 'NÃO')::int) filter (status = 'Realizado'),
        100 * avg((next_step like '%MEDIC%')::int) filter (status = 'Realizado'), 100 * avg((next_step <> 'NÃO')::int) filter (status = 'Faltoso') from (select distinct * from booking)""")))
    print("  slots only cancelled: {:,}; {:,} of them within 14 minutes of a slot still booked with the same professional, so perhaps only moved".format(*one("""
        with a as (select clinic, who, day, fate, left(time_of_day, 2)::int * 60 + right(time_of_day, 2)::int as m from slot)
        select count(*), count(*) filter (exists (select 1 from a b where b.clinic = a.clinic and b.who = a.who and b.day = a.day and b.fate in ('done', 'missed') and abs(b.m - a.m) < 15)) from a where fate = 'cancelled'""")))


def invented():
    print("\nINVENTED BOOKINGS: 20 clinics, 10 slots each half day, everyone misses with the same chance")
    make, months = random.Random(1), [f"2026-{m:02d}" for m in range(1, 7)]
    for miss in (0, .35):
        half = {}
        for c in range(20):
            for m in months:
                for d in range(1, 21):
                    done = sum(make.random() >= miss for _ in range(10))
                    half[f"c{c}", f"{m}-{d:02d}", 0] = (done, 10 - done)
        print(f"  chance of missing {miss}: extra bookings allowed {extra(10, miss)}")
        second(half, months, show=False)


if __name__ == "__main__":
    invented()
    if "test" not in sys.argv:
        print()
        db = slots()
        first(db)
        rows = db.sql(f"""select clinic, strftime(day, '%Y-%m-%d'), (left(time_of_day, 2)::int >= {NOON})::int, count(*) filter (fate = 'done'), count(*) filter (fate = 'missed')
            from slot where fate in ('done', 'missed') group by 1, 2, 3 order by 1, 2, 3""").fetchall()
        half = {(c, d, p): (a, b) for c, d, p, a, b in rows}
        months = sorted({d[:7] for _, d, _ in half})
        print("\nSECOND QUESTION: extra bookings, with the no-shows of each clinic in the three months before")
        second(half, months)
        print("With one share of no-shows for the whole city")
        second(half, months, one_rate=True, show=False)
        third(db)
        review(db)
