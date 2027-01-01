"""The counting program on invented deaths with a known answer, and against a slow version written day by day."""
import numpy as np

import count as c
from choose import DAYS, MONTH, YEAR, hottest

r = np.random.default_rng(3)
N, t = 40, np.arange(DAYS)
states = np.array(["A"] * 25 + ["B"] * 15)
inter = np.repeat(np.arange(8), 5)


def invented(rise, size=None):
    size = r.uniform(2, 40, N) if size is None else size
    warm = np.array([27 + 4 * np.cos(2 * np.pi * (c.DOY - 20) / 366) + np.convolve(r.normal(0, 3, DAYS + 4), np.ones(5) / 5, "valid") for _ in range(N)])
    hot = np.array([hottest(x) for x in warm])
    felt = np.zeros((N, DAYS))
    felt[hot] = 1
    felt[:, 1:][hot[:, :-1]] = 1
    wave = 1 - 0.12 * np.cos(2 * np.pi * (c.DOY - 20) / 366)  # fewest deaths when it is hottest
    growth = 1 + 0.015 * (YEAR - 2008)
    return warm, r.poisson(size[:, None] * wave * growth * (1 + rise * felt)).astype(float)


def slow(i, dead, warm, curve, reach=60, once=False):
    hot = [d for d in range(DAYS) if warm[i, d] >= sorted(warm[i])[-round(0.03 * DAYS)]]
    near = {d + k for d in hot for k in range(4)}
    calm = [d not in near and not c.PANDEMIC[d] for d in range(DAYS)]

    def usual(d):
        around = [x for x in range(d - reach, d + reach + 1) if x != d and 0 <= x < DAYS and calm[x]]
        if len(around) < 20:
            return None
        s = curve[c.DOY]
        return np.mean(dead[i, around]) * s[d] / np.mean(s[around])

    used = []
    for d in hot:
        if d + 1 < DAYS and not c.PANDEMIC[d] and not c.PANDEMIC[d + 1] and usual(d) and usual(d + 1):
            used += [d, d + 1]
    used = set(used) if once else used
    return sum(dead[i, d] for d in used), sum(usual(d) for d in used)


def test_same_as_the_slow_version():
    warm, dead = invented(0.1)
    for once in (False, True):
        p = c.prepare(dead, warm, states, once=once)
        curve = c.season(dead, p["calm"], states)
        for i in (0, 7, 30):
            o, e = slow(i, dead, warm, curve[states[i]], once=once)
            assert o == p["O"][i].sum() and abs(e - p["E"][i].sum()) < 1e-6
            assert not once or p["V"][i] == o == p["once"][i]


def test_finds_the_rise_that_was_put_in():
    w, everyone = c.draws(), np.arange(N)
    for rise in (0, 0.08):
        found, without, same, single, single_same = [], [], [], [], []
        for _ in range(4):
            warm, dead = invented(rise, np.full(N, 30.0))
            p = c.prepare(dead, warm, states)
            found.append(c.area(p, everyone, w)[0])
            same.append(c.same_dates(p))
            q = c.prepare(dead, warm, states, once=True)
            single.append(c.area(q, everyone, w)[0])
            single_same.append(c.same_dates(q))
            without.append(c.area(c.prepare(dead, warm, states, seasonal=False), everyone, w)[0])
        print(rise, "found", np.round(found, 2), "same dates", np.round(same, 2), "without the season", np.round(without, 2))
        print("   each day once", np.round(single, 2), "same dates", np.round(single_same, 2))
        assert abs(np.mean(found) - 100 * rise) < 0.5 and abs(np.mean(same)) < 0.5
        assert abs(np.mean(single) - 100 * rise) < 0.5 and abs(np.mean(single_same)) < 0.5


def test_range_holds_the_truth_about_as_often_as_it_says():
    w, inside = c.draws(), []
    for _ in range(6):
        warm, dead = invented(0.08)
        p = c.prepare(dead, warm, states)
        inside += [a[1] <= 8 <= a[2] for a in (c.area(p, [i], w) for i in range(N))]
    print("ranges that hold the truth", round(np.mean(inside), 3), "of", len(inside))
    assert 0.90 <= np.mean(inside) <= 0.99


def test_words_and_limit():
    assert c.words((3, 0.1, 6, 200)) == "more deaths" and c.words((1, 0, 4.9, 200)) == "no clear rise"
    assert c.words((3, 0.5, 6, 200), 1) == "cannot tell" and c.words((2, 0.5, 4, 200), 1) == "no clear rise" and c.words((3, 1.1, 6, 200), 1) == "more deaths"
    assert c.words((3, -1, 5, 200)) == "cannot tell" and c.words((-4, -6, -1, 200)) == "no clear rise"
    assert c.precise((3, -2, 8, 100)) and not c.precise((3, -2.1, 7, 100)) and not c.precise((3, 1, 5, 99))


def test_each_day_counts_as_often_as_it_is_used():
    warm, dead = np.zeros((1, DAYS)), np.ones((1, DAYS))
    warm[0, 1000:1002], dead[0, 1000:1003] = 9, (5, 7, 11)
    warm[0, 2000:2195] = 5
    hot = np.array([hottest(x) for x in warm])
    assert hot.sum() == 197
    p = c.prepare(dead, warm, np.array(["A"]), seasonal=False)
    assert p["pair"][0, 1000:1003].tolist() == [True, True, False]
    alone = [5 * 1, 7 * 4, 11 * 1]  # the day in the middle is in two pairs
    others = p["V"][0] - sum(alone)
    assert others == sum((p["pair"][0, d].astype(int) + p["pair"][0, d - 1]) ** 2 for d in range(1990, 2205))


def test_calendar():
    day = lambda text: c.place(text)
    assert [bool(c.PANDEMIC[day(x)]) for x in ("2020-02-29", "2020-03-01", "2022-03-31", "2022-04-01")] == [False, True, True, False]
    assert len(c.MONTHS) == 191 and c.SERIAL[day("2023-11-01")] == c.SERIAL[day("2023-11-30")] == 2023 * 12 + 10
    for text, of_year in (("2008-01-01", 0), ("2008-02-29", 59), ("2009-02-28", 58), ("2009-03-01", 60), ("2024-03-01", 60), ("2025-12-31", 365)):
        assert c.DOY[day(text)] == of_year


def test_a_pair_belongs_to_the_month_of_its_hot_day_and_november_can_leave():
    warm, dead = r.normal(0, 1, (1, DAYS)), np.ones((1, DAYS))
    last = c.place("2023-10-31")
    warm[0, last], warm[0, last + 10] = 99, 99  # October 31 and November 10
    p = c.prepare(dead, warm, np.array(["A"]), seasonal=False)
    q = c.prepare(dead, warm, np.array(["A"]), seasonal=False, without=2023 * 12 + 10)
    october, november = (list(c.MONTHS).index(2023 * 12 + m) for m in (9, 10))
    assert p["O"][0, october] >= 2 and p["O"][0, november] >= 2
    assert q["O"][0, november] == 0 and q["O"][0, october] == p["O"][0, october] and q["once"][0] < p["once"][0]
    assert np.allclose(np.delete(p["O"], november), np.delete(q["O"], november)) and p["lost"][0] >= 0


def test_plain_counting_is_used_when_it_is_wider():
    one = {"O": np.full((1, 191), 2.0), "E": np.full((1, 191), 2.0), "V": np.array([400.0]), "once": np.array([382.0])}
    value, low, high, _ = c.area(one, [0], c.draws())  # every month the same, so the months give no error at all
    assert value == 0 and abs(high - 100 * 1.96 * 20 / 382) < 1e-9 and low == -high


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
