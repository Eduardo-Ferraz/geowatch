"""A counterweight carriage on the side benches of the Grand Gallery: does it fit, and what does one full cycle cost?
Project GIZA, issue 45.

python carriage.py    prints the tables and writes carriage.html, the drawing. No packages needed

MEASURED values are read from Petrie 1883, sections 39, 45 and 46, and from Maragioglio and Rinaldi, part IV, plate 6.
ASSUMED values are test inputs. Nothing here shows that a carriage existed.
"""
import math

INCH, G = 0.0254, 9.81

# MEASURED
RISE, RUN = 1689.0 - 852.6, 1626.8 + 61.7      # Petrie 39 and 45, as in the issue
STEP_AT = 1815.5 * INCH                        # Petrie 45: end of the benches, on the slope, from the north wall. Plate 6: 46.12 m
WELL_END = 49.0 * INCH                         # Petrie 46: far edge of the well mouth, horizontal, from the north wall. Plate 6, figures 1 and 4: 0.55 + 0.68 m
STEP_HIGH = (34.92 + 35.0 + 35.8 + 35.85) / 4 * INCH  # Petrie: face of the step, vertical
FLOOR, BENCH, BENCH_HIGH = 1.06, 0.52, 0.52    # plate 6, figures 4, 5 and 8. The height is square to the slope
SOCKET, SOCKET_LONG, SOCKET_DEEP = 0.14, 0.52, 0.18   # plate 6, figure 5, against the wall
CUT_FLOOR = 5.10                               # plate 6, figure 1: the sloping floor is missing for the lowest 5.07 m (west) to 5.13 m (east)
FIRST_LAP = 1.80                               # plate 6, figure 8: about, vertical, from the bench to the first overhang

# ASSUMED
CARRIAGE, FRICTION, KEEP = 1500, 0.20, 0.85    # kg and friction of the issue; share of the pull that survives the rope, each way (15% loss, Team E)
LONG, TALL, GAP = 3.0, 1.5, 0.05               # carriage length, vertical height above the benches, clearance on each side
RUNNER, GRANITE = 0.15, 2700                   # height of the runners, inside the height above; kg for each cubic meter
STONE, GRADE = 2500, 1 / 6                     # load and ramp of Team E
CREW, PULL, POWER = 40, 200, 85                # project defaults: people, newtons and watts for each
BEAM, BEAM_GRADE = 52820, 1 / 10               # docs/16-beams.md: 50.82 t beam and 2 t sledge, 10% grade, 154.7 kN

ANGLE = math.atan(RISE / RUN)
STROKE = STEP_AT - WELL_END / math.cos(ANGLE) - LONG


def slide(kg, angle, friction=FRICTION, up=True):
    """Pull along the slope, in newtons. Down: what is left over to help, negative if the carriage does not move by itself."""
    return kg * G * (math.sin(angle) + (friction if up else -friction) * math.cos(angle))


def cycle(load, grade, kg, parts=1, friction=FRICTION, keep=KEEP):
    """One stroke of the load up its ramp and the carriage back to the top. The same friction on both slopes."""
    alone = slide(load, math.atan(grade), friction)
    helped = alone - keep * slide(kg, ANGLE, friction, up=False)
    reset = slide(kg, ANGLE, friction) / keep
    return alone, helped, reset / parts, (helped + reset) / alone


def tables():
    print("THE SLOPE AND THE TRACK")
    print(f"  slope {math.degrees(ANGLE):.2f} degrees; benches end at the step, {STEP_AT:.2f} m from the north wall; the well opens the west bench up to {WELL_END / math.cos(ANGLE):.2f} m; with an unbroken west bench the stroke would be {STEP_AT - LONG:.2f} m")
    print(f"  unbroken track on both benches {STROKE + LONG:.2f} m; longest stroke of a {LONG:.0f} m carriage {STROKE:.2f} m, with no room left to stop")
    print(f"  width above the benches {FLOOR + 2 * BENCH:.2f} m up to {FIRST_LAP:.2f} m; carriage {FLOOR + 2 * BENCH - 2 * GAP:.2f} m wide with {GAP * 100:.0f} cm each side")
    print(f"  each bench: {BENCH:.2f} m wide, of which {SOCKET:.2f} m is socket line and {BENCH - SOCKET:.2f} m is free for a runner")
    print(f"  with posts standing in the sockets, {FLOOR + 2 * (BENCH - SOCKET):.2f} m stays between them")
    print(f"  the step stands {STEP_HIGH - BENCH_HIGH / math.cos(ANGLE):.2f} m above the benches, so a straight rope must leave the carriage higher than that")

    down, up = slide(CARRIAGE, ANGLE, up=False), slide(CARRIAGE, ANGLE)
    assert round(down / 1000, 2) == 3.89 and round(-slide(CARRIAGE, math.atan(1 / 6), up=False) / 1000, 2) == 0.48  # the issue's numbers
    print("\nWHAT ONE TRIP GIVES AND WHAT THE RETURN COSTS, 1,500 kg")
    print("  friction | help at the load | pull to bring it back | cost of each unit of help, 15% rope loss | with no rope loss")
    for f in (0, .05, .08, .12, .20, .30, .40):
        a, b = slide(CARRIAGE, ANGLE, f, up=False), slide(CARRIAGE, ANGLE, f)
        print(f"  {f:.2f} | {KEEP * a / 1000:.2f} kN | {b / KEEP / 1000:.2f} kN | {b / a / KEEP ** 2:.1f} | {b / a:.1f}")
    print(f"  it slides by itself while friction is below {math.tan(ANGLE):.2f}")

    print(f"\nONE STROKE OF {STROKE:.1f} m, {STONE:,} kg STONE ON THE 1:6 RAMP, friction {FRICTION}. {CREW} people can pull {CREW * PULL / 1000:.1f} kN")
    alone = cycle(STONE, GRADE, CARRIAGE)[0]
    seconds = lambda newtons: STROKE * newtons / (CREW * POWER)
    stall = lambda newtons: f"STALLS, needs {math.ceil(newtons / PULL)} people" if newtons > CREW * PULL else f"moves, {seconds(newtons):.0f} s"
    print(f"  no carriage: {alone / 1000:.2f} kN, {stall(alone)}; work {alone * STROKE / 1000:.0f} kJ")
    for parts in (1, 2, 3):
        _, helped, reset, ratio = cycle(STONE, GRADE, CARRIAGE, parts)
        print(f"  carriage brought back in {parts} part{'s' * (parts > 1)}: haul {helped / 1000:.2f} kN, {stall(helped)}; each return {reset / 1000:.2f} kN, {stall(reset)}; work {ratio * alone * STROKE / 1000:.0f} kJ, {ratio:.2f} times")
    for f, k in ((.08, .85), (.08, 1), (.30, .85), (.20, .95), (.20, .75)):
        a, h, r, ratio = cycle(STONE, GRADE, CARRIAGE, 1, f, k)
        print(f"    friction {f:.2f}, rope keeps {k:.2f}: haul {a / 1000:.2f} -> {h / 1000:.2f} kN, return {r / 1000:.2f} kN, work {ratio:.2f} times")

    alone = cycle(BEAM, BEAM_GRADE, 0)[0]
    assert round(alone / 1000, 1) == 154.7  # docs/16-beams.md
    print(f"\nA ROOF BEAM, {BEAM:,} kg WITH ITS SLEDGE ON A 10% RAMP: {alone / 1000:.1f} kN WITHOUT HELP")
    section = (FLOOR + 2 * BENCH - 2 * GAP) * (TALL - RUNNER) * math.cos(ANGLE)   # square to the slope
    for part in (.25, .5):
        kg = part * alone / (KEEP * slide(1, ANGLE, up=False))
        helped, whole = (1 - part) * alone, slide(kg, ANGLE) / KEEP
        n = math.ceil(whole / helped)
        print(f"  to take over {part:.0%}: {kg / 1000:.1f} t, {kg / GRANITE / section:.1f} m of solid granite along the slope; return {whole / 1000:.0f} kN, or {n} trips of {whole / n / 1000:.0f} kN; work {(helped + whole) / alone:.2f} times")

    print("\nBRAKING, 1,500 kg")
    print(f"  to hold it, or keep it at a steady speed with the rope slack: {down / 1000:.2f} kN; without that it gains {down / CARRIAGE:.2f} m/s each second")
    for d in (1.7, 5, STROKE):
        print(f"  free for {d:.1f} m: {math.sqrt(2 * down / CARRIAGE * d):.1f} m/s, {down * d / 1000:.0f} kJ to absorb")


def drawing():
    ink, soft, stone, blue, red = "#1c1c1c", "#5f5f5f", "#e6dcc8", "#1f6fbf", "#a8623a"
    out = []
    text = lambda x, y, s, size=16, color=ink, anchor="start", weight=400: out.append(f'<text x="{x:.0f}" y="{y:.0f}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>')
    line = lambda a, b, color=ink, w=1.5, extra="": out.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="{color}" stroke-width="{w}" {extra}/>')
    shape = lambda points, fill, color="none", w=1.5, extra="": out.append(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in points)}" fill="{fill}" stroke="{color}" stroke-width="{w}" {extra}/>')
    text(40, 46, "A carriage fits on the benches, but bringing it back costs more than it gives", 26, weight=600)
    text(40, 74, "Beige and black: measured, from two published surveys. Blue: assumed for this test. Nothing here shows that a carriage existed.", 16, soft)

    # Section across the gallery, looking south
    k, high = 185, BENCH_HIGH / math.cos(ANGLE)
    X, Y = lambda m: 330 + m * k, lambda m: 650 - m * k
    wall = FLOOR / 2 + BENCH
    lap = [(wall, high), (wall, high + FIRST_LAP), (wall - .075, high + FIRST_LAP), (wall - .075, high + 2.35)]
    right = [(X(a), Y(b)) for a, b in [(1.45, -.25), (FLOOR / 2, -.25), (FLOOR / 2, high), (wall, high)] + lap[1:] + [(1.45, high + 2.35)]]
    shape(right, stone); shape([(2 * X(0) - x, y) for x, y in right], stone)
    shape([(X(-1.45), Y(0)), (X(1.45), Y(0)), (X(1.45), Y(-.25)), (X(-1.45), Y(-.25))], stone)
    edge = [(0, 0), (FLOOR / 2, 0), (FLOOR / 2, high)] + lap
    for s in (1, -1):
        for a, b in zip(edge, edge[1:]):
            line((X(s * a[0]), Y(a[1])), (X(s * b[0]), Y(b[1])), ink, 2)
        x = sorted((X(s * (wall - SOCKET)), X(s * wall)))
        out.append(f'<rect x="{x[0]:.1f}" y="{Y(high):.1f}" width="{x[1] - x[0]:.1f}" height="{SOCKET_DEEP / math.cos(ANGLE) * k:.1f}" fill="#fff" stroke="{ink}" stroke-width="1.5"/>')
        x = sorted((X(s * (FLOOR / 2 + .04)), X(s * (FLOOR / 2 + .34))))
        out.append(f'<rect x="{x[0]:.1f}" y="{Y(high + .15):.1f}" width="{x[1] - x[0]:.1f}" height="{.15 * k:.1f}" fill="#cfe3f7" stroke="{blue}" stroke-width="2"/>')
    half = wall - GAP
    shape([(X(a), Y(b)) for a, b in ((-half, high + .15), (half, high + .15), (half, high + TALL), (-half, high + TALL))], "#cfe3f7", blue, 2, 'fill-opacity="0.55" stroke-dasharray="7 5"')
    text(X(0), Y(high + .95), "carriage", 18, blue, "middle", 600); text(X(0), Y(high + .82), "2.00 m wide, 1.5 m tall", 15, blue, "middle")
    text(X(0), Y(high + .24), "runners", 15, blue, "middle")
    def across(a, b, y, label, color=ink):
        line((X(a), Y(y)), (X(b), Y(y)), color); [line((X(m), Y(y + .03)), (X(m), Y(y - .03)), color) for m in (a, b)]
        text((X(a) + X(b)) / 2, Y(y) - 7, label, 15, color, "middle")
    across(-FLOOR / 2, FLOOR / 2, .12, "1.06 m"); across(-wall, wall, high + 1.63, "2.10 m, up to 1.80 m above the benches")
    across(-wall, -FLOOR / 2, -.12, "bench 0.52 m"); across(FLOOR / 2, wall - SOCKET, -.12, "free 0.38 m")
    line((X(wall - .07), Y(high - .1)), (X(1.3), Y(-.33)), soft, 1); text(X(1.36), Y(-.42), "socket 0.14 m, against the wall", 15, soft, "end")
    text(X(0), 128, "Section across the gallery, looking south", 18, anchor="middle", weight=600)

    # Side view along the gallery
    m, x0, y0 = 12.2, 680, 640
    P = lambda along, up=0: (x0 + 40 + (STEP_AT - along) * math.cos(ANGLE) * m, y0 - 360 + (STEP_AT - along) * math.sin(ANGLE) * m - up * m)
    text(960, 128, "Side view, south on the left", 18, anchor="middle", weight=600)
    south, north = P(STEP_AT), P(0)
    shape([(x0 - 10, south[1] - STEP_HIGH * m), (south[0], south[1] - STEP_HIGH * m), south, north, (north[0], north[1] + 34), (x0 - 10, north[1] + 34)], stone)
    line((x0 - 10, south[1] - STEP_HIGH * m), (south[0], south[1] - STEP_HIGH * m), ink, 2); line((south[0], south[1] - STEP_HIGH * m), south, ink, 2); line(south, P(CUT_FLOOR), ink, 1.2); line(P(CUT_FLOOR), north, soft, 1.2, 'stroke-dasharray="4 4"')
    line(P(STEP_AT, high), P(0, high), ink, 2.5)
    well = 21.8 * INCH / math.cos(ANGLE), WELL_END / math.cos(ANGLE)
    line(P(well[0], high), P(well[1], high), "#fff", 5); line(P(well[0], high), P(well[1], high), red, 2, 'stroke-dasharray="3 3"')
    for i in range(1, 28):                         # the sockets, drawn evenly: 28 on each side, one is the last at the step
        a = STEP_AT * i / 28; line(P(a - SOCKET_LONG / 2, high), P(a + SOCKET_LONG / 2, high), red, 4)
    rope = P(STEP_AT, STEP_HIGH + .25); line(rope, P(STEP_AT - LONG, high + .55), blue, 2); line((x0 - 10, rope[1]), rope, blue, 2, 'stroke-dasharray="6 4"')
    def car(low, label, dx):
        shape([P(low, high), P(low + LONG, high), P(low + LONG, high + TALL), P(low, high + TALL)], "#cfe3f7", blue, 2)
        x, y = P(low + LONG / 2, high + TALL + .7); text(x + dx, y + (10 if label == "start" else -6), label, 15, blue)
    car(STEP_AT - LONG, "start", 16); car(well[1], "end", 12)
    a, b = P(STEP_AT - LONG / 2, high + 5.2), P(well[1] + LONG / 2, high + 5.2)
    line(a, b, blue, 1.5); [line((x, y - 6), (x, y + 6), blue) for x, y in (a, b)]
    x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; text(x + 10, y - 12, f"stroke {STROKE:.1f} m", 17, blue, weight=600)
    a, b = P(STEP_AT, -1.6), P(0, -1.6); line(a, b, ink, 1); [line((x, y - 5), (x, y + 5), ink, 1) for x, y in (a, b)]
    text(P(STEP_AT * .4, -1.6)[0] - 14, P(STEP_AT * .4, -1.6)[1] + 26, f"benches {STEP_AT:.2f} m on the slope, {math.degrees(ANGLE):.1f}°", 16, anchor="end")
    x, y = south[0], south[1] - STEP_HIGH * m / 2; line((x - 2, y), (x - 14, y + 62), soft, 1)
    text(x0, y + 82, "step 0.90 m high,", 15, soft); text(x0, y + 101, "0.32 m above", 15, soft); text(x0, y + 120, "the benches", 15, soft); text(x0 - 6, rope[1] - 8, "rope", 15, blue)
    x, y = P(well[0], high); line((x, y), (x - 40, y + 62), red, 1); text(x + 30, y + 80, "the well opens the west bench here", 15, red, "end"); text(x + 30, y + 99, "the floor is cut away on the last 5.1 m", 15, soft, "end")

    # One cycle, 2,500 kg stone on a 1:6 ramp
    alone, helped, reset, ratio = cycle(STONE, GRADE, CARRIAGE)
    text(40, 762, f"One cycle: a {STONE:,} kg stone on a 1:6 ramp, a {CARRIAGE:,} kg carriage, friction {FRICTION:.2f}, 15% lost in the rope", 18, weight=600)
    for i, (label, newtons, color) in enumerate((("Haul with no carriage", alone, soft), ("Haul with the carriage", helped, blue), ("Bring the carriage back", reset, red))):
        y = 782 + i * 34
        text(230, y + 19, label, 16, anchor="end"); out.append(f'<rect x="244" y="{y}" width="{newtons / 1000 * 62:.0f}" height="24" rx="3" fill="{color}"/>')
        text(254 + newtons / 1000 * 62, y + 19, f"{newtons / 1000:.1f} kN", 16, weight=600)
    x = 244 + CREW * PULL / 1000 * 62
    line((x, 776), (x, 886), ink, 1.5, 'stroke-dasharray="6 4"'); text(x, 904, "40 people pulling 200 N each", 15, anchor="middle")
    text(1010, 800, f"Work of the whole cycle:", 17); text(1010, 830, f"{ratio:.2f} times the work", 22, weight=600); text(1010, 856, "of hauling with no carriage", 17)
    page = f'<meta charset="utf-8"><body style="margin:0;background:#fff"><svg width="1280" height="925" font-family="Segoe UI, Arial, sans-serif">{"".join(out)}</svg>'
    open("carriage.html", "w", encoding="utf-8").write(page)


if __name__ == "__main__":
    tables()
    drawing()
