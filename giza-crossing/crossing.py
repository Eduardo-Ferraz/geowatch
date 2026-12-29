"""One crossing of the face track and a recessed lane, with other bridge depths. Project GIZA, issue 12.

python crossing.py    prints the tables and writes crossing.html, the labeled profile. No packages needed.

Same section and inputs as expedition/routes.mjs. All lengths in meters. Nothing here was measured at Giza.
"""
import math

HEIGHT, RUN = 73.3, 57.575              # model geometry: working level and horizontal run of the face
LANE, PASSAGE, NEEDED = 3.8, 2.2, 2.0   # model inputs: recess width, passage height, width test
RIDERS, RIDER_KG, CAR_KG = 60, 70, 200  # model inputs: the heavier of the two cars
STRESS, STIFFNESS = 10e6, 9e9           # assumed for the timber: working stress in Pa, elastic modulus in Pa
BACK = RUN / HEIGHT                     # the face goes back this much per meter of rise
ANGLE = math.atan(HEIGHT / RUN)
SPAN = LANE / math.cos(ANGLE)           # the bridge follows the face, so it is longer than the lane is wide
LOAD = (RIDERS * RIDER_KG + CAR_KG) * 9.81 * math.cos(ANGLE)  # part of the weight square to the track


def clear(depth, square, shift=0, tall=PASSAGE):
    """Width left beside the back wall. `square`: the depth is measured square to the track, not vertically."""
    vertical = depth / math.cos(ANGLE) if square else depth
    return max(0, min(LANE, LANE + shift - BACK * (tall + vertical)))


def beam(depth):
    """Two beams, resting at both ends, whole load at midspan: width of each beam, and how far it bends."""
    width = 6 * (LOAD / 2 * SPAN / 4) / (STRESS * depth ** 2)
    return width, LOAD / 2 * SPAN ** 3 / (48 * STIFFNESS * width * depth ** 3 / 12)


def table():
    print(f"face {math.degrees(ANGLE):.2f} degrees, goes back {BACK:.3f} m per meter; bridge span along the face {SPAN:.2f} m; load square to the track {LOAD / 1000:.1f} kN")
    assert round(clear(.4, False), 2) == 1.76 and round(clear(.4, False, .5), 2) == 2.26  # the published numbers
    print("depth | clear width, depth vertical | clear width, depth square to the track | shift needed | with 0.5 m shift | each beam at least")
    for depth in (.1, .2, .3, .4, .5):
        width, bend = beam(depth)
        print(f"{depth:.2f} | {clear(depth, False):.2f} | {clear(depth, True):.2f} | {NEEDED - clear(depth, True):.2f} | {clear(depth, True, .5):.2f} | {width:.2f} wide, bends {bend * 1000:.0f} mm")
    limit = (LANE - NEEDED) / BACK - PASSAGE
    print(f"depth that leaves {NEEDED} m with no shift: {limit:.3f} vertical, {limit * math.cos(ANGLE):.3f} square to the track, beams {beam(limit * math.cos(ANGLE))[0]:.1f} wide")
    print(f"headroom in the middle of the lane, 0.40 deep: {LANE / 2 / BACK - .4:.2f} vertical, {LANE / 2 / BACK - .4 / math.cos(ANGLE):.2f} square")
    print(f"beams on top of the face, nothing below it: {clear(0, True):.2f} clear")
    print(f"passage 1.9 tall, workers without loads, 0.40 square: {clear(.4, True, 0, 1.9):.2f} clear")


def drawing():
    k, ink, soft = 112, "#1c1c1c", "#5f5f5f"
    out = []
    text = lambda x, y, s, size=17, color=ink, anchor="start", weight=400: out.append(
        f'<text x="{x:.0f}" y="{y:.0f}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>')
    line = lambda x1, y1, x2, y2, color=ink, w=1.5, extra="": out.append(
        f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{w}" {extra}/>')
    text(50, 48, "A 0.40 m bridge leaves less room if it is measured square to the track", 26, weight=600)
    text(50, 78, "Section across the lane, seen along it. The outside of the pyramid is on the left. Model geometry, not a survey.", 17, soft)
    for left, square, title in ((50, False, "As in the brief: 0.40 m measured vertically"), (640, True, "Same timber, 0.40 m square to the track")):
        x, y = lambda d: left + 20 + d * k, lambda h: 700 - h * k
        vertical = .4 / math.cos(ANGLE) if square else .4
        text(left, 124, title, 19, weight=600)
        out.append(f'<polygon points="{x(-.0):.1f},{y(0):.1f} {x(LANE):.1f},{y(0):.1f} {x(LANE):.1f},{y(LANE / BACK):.1f} {x(4.25):.1f},{y(4.25 / BACK):.1f} {x(4.25):.1f},{y(-.35):.1f} {x(-.27):.1f},{y(-.35):.1f}" fill="#e6dcc8"/>')
        out.append(f'<polygon points="{x(0):.1f},{y(0):.1f} {x(LANE):.1f},{y(LANE / BACK):.1f} {x(LANE):.1f},{y(LANE / BACK - vertical):.1f} {x(BACK * vertical):.1f},{y(0):.1f}" fill="#a8623a"/>')
        width = clear(.4, square)
        out.append(f'<rect x="{x(LANE - width):.1f}" y="{y(PASSAGE):.1f}" width="{width * k:.1f}" height="{PASSAGE * k:.1f}" fill="#cfe3f7" stroke="#1f6fbf" stroke-width="2"/>')
        line(x(LANE - NEEDED), y(0), x(LANE - NEEDED), y(PASSAGE) , "#1f6fbf", 1.5, 'stroke-dasharray="6 5"')
        text(x(LANE - width / 2), y(1.25), f"{width:.2f} m clear", 21, anchor="middle", weight=600)
        text(x(LANE - width / 2), y(1.0), "2.2 m tall", 16, soft, "middle")
        line(x(0), y(-.12), x(LANE), y(-.12), soft); [line(x(d), y(-.06), x(d), y(-.18), soft) for d in (0, LANE)]
        text(x(LANE / 2), y(-.3), "lane 3.8 m", 16, soft, "middle")
        text(x(LANE) + 8, y(3.1), "back", 16, soft); text(x(LANE) + 8, y(2.93), "wall", 16, soft)
        text(x(.02), y(3.35), "bridge under", 16, soft); text(x(.02), y(3.18), "the face track", 16, soft)
        line(x(1.15), y(3.2), x(1.15 + 1.1), y(2.72 if not square else 2.62), soft, 1)
    text(50, 782, "Dashed line: where the passage would start with the 2.0 m width of the test. Brown: bridge structure. The track runs along its upper edge.", 16, soft)
    page = f'<meta charset="utf-8"><body style="margin:0;background:#fff"><svg width="1200" height="810" font-family="Segoe UI, Arial, sans-serif">{"".join(out)}</svg>'
    open("crossing.html", "w", encoding="utf-8").write(page)


if __name__ == "__main__":
    table()
    drawing()
