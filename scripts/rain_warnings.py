from datetime import datetime, timedelta

MAX_WIDTH, NEAR, AGREE = 12, 1, 6
WINDOW = 96


def at(text):
    return datetime.strptime(text, "%Y-%m-%d %H:%M")


def hours(a, b):
    return (at(b) - at(a)).total_seconds() / 3600


def rain_gap(a, b):
    """Hours between two ranges, zero if they overlap or touch."""
    return max(0, hours(a[1], b[0]), hours(b[1], a[0]))


def found(reading):
    """A reader found an hour if there is a start and an end, and they are not the whole day."""
    return bool(reading["start"] and reading["end"]) and hours(reading["start"], reading["end"]) < 24


def join(first, second, accepted=None):
    """Section 6 of the rule. `accepted` is the check of the source when only one reader found an hour."""
    got = [r for r in (first, second) if found(r)]
    if not got:
        return {"range": None, "how": "no hour"}
    ranges = [(r["start"], r["end"]) for r in got]
    how = "both"
    if len(got) == 1:
        how = "one reader"
        if not accepted:
            return {"range": None, "how": how}
    elif rain_gap(*ranges) > NEAR:
        how = "readers differ"
        if first["level"] == second["level"]:
            return {"range": None, "how": how}
        ranges = [ranges[0] if first["level"] < second["level"] else ranges[1]]
    joined = min(r[0] for r in ranges), max(r[1] for r in ranges)
    if hours(*joined) > MAX_WIDTH:
        return {"range": None, "how": "too wide"}
    return {"range": joined, "how": how}


def readers_differ(pairs):
    """Rows more than 1 hour apart, rows where both found an hour, and whether that is more than one third."""
    both = [(a, b) for a, b in pairs if found(a) and found(b)]
    apart = sum(rain_gap((a["start"], a["end"]), (b["start"], b["end"])) > NEAR for a, b in both)
    return apart, len(both), 3 * apart > len(both)


def chance_by_luck(row):
    """Share of the places in the 96 hours where the rain range would agree with the documented hour."""
    a, b = (hours(row["window"], t) for t in row["range"])
    length = round(hours(*row["rain"]))
    places = range(WINDOW - length + 1)
    return sum(max(0, s - b, a - s - length) <= AGREE for s in places) / len(places)


def at_least(wanted, chances):
    """Probability of at least `wanted` successes when each has its own chance."""
    odds = [1.0]
    for p in chances:
        odds = [(odds[k] if k < len(odds) else 0) * (1 - p) + (odds[k - 1] * p if k else 0) for k in range(len(odds) + 1)]
    return sum(odds[wanted:])


def largest_of_each_event(rows):
    best = {}
    for r in rows:
        if r["event"] not in best or r["deaths"] > best[r["event"]]["deaths"]:
            best[r["event"]] = r
    return list(best.values())


def rain_test(rows):
    """Section 8 of the rule: may the hours of rain place a disaster in time? All four must hold."""
    agrees = lambda r: rain_gap(r["range"], r["rain"]) <= AGREE
    events = largest_of_each_event(rows)
    agree, events_agree = sum(map(agrees, rows)), sum(map(agrees, events))
    chance = [chance_by_luck(r) for r in rows]
    luck = at_least(agree, chance)
    usable = len(rows) >= 10 and len(events) >= 6 and 2 * agree > len(rows) and 2 * events_agree > len(events) and luck <= 0.05
    return {"rows": len(rows), "agree": agree, "events": len(events), "events_agree": events_agree, "chance": chance, "luck": luck, "usable": usable}


def stop(events, differ):
    """Section 9 of the rule: reasons not to publish any before or after, from the event of each documented row."""
    reasons = []
    if len(events) < 12:
        reasons.append(f"{len(events)} rows, fewer than 12")
    if len(set(events)) < 8:
        reasons.append(f"{len(set(events))} events, fewer than 8")
    if differ:
        reasons.append("the two readers differ in more than one third of the rows")
    return reasons
