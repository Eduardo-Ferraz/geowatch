"""A second calculation of TAXDAQ's loan page (pull request 16), written without reusing its code.

python loan_check.py <folder of the pull request>

1. Invents loans with a known rate, pays them month by month in a ledger with 70 digits, and compares with the page.
2. Compares the amount "to pay it off now" with what the rule of Brazil's Central Bank gives: Resolution CMN 5,004/2022,
   article 7, orders the use of the interest rate of the contract, not the rate with tax and fees.
3. Reads the bank rates again from the Central Bank, for the week that the page shows.
"""
import json, random, statistics, subprocess, sys, urllib.parse, urllib.request
from decimal import Decimal as D, getcontext
from pathlib import Path

getcontext().prec = 70
HERE = Path(__file__).parent


def ledger(kind, received, rate, count, wait, interest_only, settled):
    """Month by month: what is owed grows by the rate, and the payment comes out of it. Returns the payments and what is still owed."""
    owed, payments = D(received), []
    for _ in range(wait):
        interest = owed * rate
        payments.append(interest if interest_only else D(0))
        owed += interest - payments[-1]
    start, owed_then = owed, None
    if settled == 0:
        owed_then = D(received)
    level = start * rate / (1 - (1 + rate) ** -count)
    for month in range(1, count + 1):
        interest = owed * rate
        payment = level if kind == "equal" else start / count + interest
        owed += interest - payment
        payments.append(payment)
        if month == settled:
            owed_then = owed
    assert abs(owed) < D("1e-15") * received
    return payments, owed_then


def compare(folder, loans=5000):
    draw, forms, truth = random.Random(1), [], []
    for _ in range(loans):
        kind, count = draw.choice(["equal", "falling"]), draw.randint(2, 420)
        rate = D(str(round(draw.choice([draw.uniform(.002, .02), draw.uniform(.01, .15)]), 6)))
        received, wait, interest_only = draw.randint(200, 500_000), draw.choice([0, 0, 1, 2, 6, 17]), draw.random() < .5
        settled = draw.choice([0, 1, count // 2, count - 1, count])
        payments, owed = ledger(kind, received, rate, count, wait, interest_only, settled)
        known = payments[wait + max(1, settled) - 1]
        done = sum(payments[:wait + settled]) if settled else D(0)
        forms.append(dict(kind=kind, principal=received, count=count, installment=float(known), paid=settled, first=wait + 1, interestOnly=interest_only))
        # a payment covers the interest first: what did not reduce the debt is interest, and it is never more than what was paid
        truth.append((rate, sum(payments), done, owed, min(done, done - (received - owed))))
    answer = json.loads(subprocess.run(["node", HERE / "page.mjs", Path(folder) / "src/installments.js"], input=json.dumps(forms), capture_output=True, text=True, check=True).stdout)
    worst, refused = dict(rate=0, total=0, paid=0, balance=0, interestPaid=0), 0
    for form, page, (rate, total, done, owed, interest) in zip(forms, answer["out"], truth):
        if "error" in page:
            refused += 1
            print("  refused:", page["error"], form, float(rate))
            continue
        worst["rate"] = max(worst["rate"], abs(page["rate"] - float(rate)) * 100)
        for name, value in (("total", total), ("paid", done), ("balance", owed), ("interestPaid", interest)):
            worst[name] = max(worst[name], abs(page[name] - float(value)) / form["principal"])
    print(f"1. {loans:,} invented loans, {refused} refused by the page. Largest differences from the ledger:")
    print(f"   monthly rate {worst['rate']:.1e} percentage points; total {worst['total']:.1e}, paid {worst['paid']:.1e}, still owed {worst['balance']:.1e} and interest already paid {worst['interestPaid']:.1e} of the amount received")
    mine = []                                                    # deposits at each month end, taxed one by one
    for months in (1, 6, 7, 12, 13, 24, 25, 60):
        monthly, total = D("1.1365") ** (D(1) / 12), D(0)
        for age in range(months):
            days = age * D("30.4375")
            tax = D(".225") if days <= 180 else D(".2") if days <= 360 else D(".175") if days <= 720 else D(".15")
            gain = 155 * (monthly ** age - 1)
            total += 155 + gain - gain * tax
        mine.append(total)
    print("   savings of R$ 155 a month, largest difference: R$ %.1e" % max(abs(float(a) - b) for a, b in zip(mine, answer["saved"])))


def rate_of(received, payment, count):
    low, high = D(0), D(1)
    for _ in range(110):
        middle = (low + high) / 2
        value = payment * (1 - (1 + middle) ** -count) / middle
        low, high = (middle, high) if value > received else (low, middle)
    return middle


def worth(payment, rate, left):
    return payment * (1 - (1 + rate) ** -left) / rate


def tax(financed, rate, count):
    """IOF of a person: 0.38%, and 0.0082% a day on each part of the debt paid back, up to 365 days (Decree 6,306/2007, article 7)."""
    owed, payment, total = financed, financed * rate / (1 - (1 + rate) ** -count), financed * D(".0038")
    for month in range(1, count + 1):
        part = payment - owed * rate
        owed -= part
        total += part * D(".000082") * min(365, D(month) * 365 / 12)
    return total


def payoff():
    print("\n2. What the page says it takes to pay the loan off, against the rule: the installments left, brought back at the rate of the contract")
    print("   Loans of R$ 5,000 received (vehicle 40,000). Rates: the middle rates shown on the page. Tax (IOF) added to the debt. The last column also adds insurance of 5%, an example of mine")
    for name, received, percent, count in (("personal", 5000, "6.75", 24), ("private payroll", 5000, "3.50", 48), ("INSS payroll", 5000, "1.82", 96), ("vehicle", 40000, "1.85", 48)):
        rate, line = D(percent) / 100, []
        for insurance in (D(0), D(".05")):
            financed = D(received)
            for _ in range(60):                                                          # the tax is part of what is financed
                financed = received * (1 + insurance) + tax(financed, rate, count)
            payment = financed * rate / (1 - (1 + rate) ** -count)
            full = rate_of(D(received), payment, count)
            line.append((payment, full, [(done, worth(payment, full, count - done), worth(payment, rate, count - done)) for done in (1, count // 4, count // 2)]))
        payment, full, rows = line[0]
        print(f"   {name}: {percent}% a month in the contract, {count} installments of R$ {payment:,.2f}, {float(full) * 100:.2f}% with the tax")
        for (done, page, rule), (_, page2, rule2) in zip(rows, line[1][2]):
            print(f"      after {done:2d} paid: page R$ {page:,.0f}, rule R$ {rule:,.0f}, short by R$ {rule - page:,.0f} ({100 * (rule - page) / rule:.1f}%); with insurance, short by R$ {rule2 - page2:,.0f} ({100 * (rule2 - page2) / rule2:.1f}%)")


def bank_rates(folder):
    loans = json.loads((Path(folder) / "data/loan-rates.json").read_text(encoding="utf-8"))["loans"]
    names = {"personal": ("Crédito pessoal não consignado - Prefixado", 30), "vehicle": ("Aquisição de veículos - Prefixado", 10),
             "inss": ("Crédito pessoal consignado INSS - Prefixado", 5), "public": ("Crédito pessoal consignado público - Prefixado", 8),
             "private": ("Crédito pessoal consignado privado - Prefixado", 15)}
    week = loans["personal"]["period"][0]
    query = urllib.parse.urlencode({"$format": "json", "$top": 10000, "$filter": f"InicioPeriodo eq '{week}'"}, quote_via=urllib.parse.quote)
    rows = json.load(urllib.request.urlopen("https://olinda.bcb.gov.br/olinda/servico/taxaJuros/versao/v2/odata/TaxasJurosDiariaPorInicioPeriodo?" + query, timeout=60))["value"]
    print(f"\n3. Bank rates of the week that starts on {week}, read again: {len(rows)} rows")
    for key, (name, ceiling) in names.items():
        found = [float(r["TaxaJurosAoMes"]) for r in rows if r["Segmento"] == "PESSOA FÍSICA" and r["Modalidade"] == name]
        middle = round(statistics.median(v for v in found if 0 < v <= ceiling), 2)
        absent = [bank for bank, v in loans[key]["banks"].items() if v not in {round(f, 2) for f in found}]
        print(f"   {key}: middle {middle}, page {loans[key]['middle']}; rates of the page that are not in the source: {len(absent)} of {len(loans[key]['banks'])}")


compare(sys.argv[1])
payoff()
bank_rates(sys.argv[1])
