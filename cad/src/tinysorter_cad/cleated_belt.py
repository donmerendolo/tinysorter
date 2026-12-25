"""Inclined cleated belt: the bottom of a narrow open hopper is a belt that climbs at 40 deg.

The belt runs over two small printed rollers between birch cheeks, on a birch slider bed. Skirts lap
over its edges, so no piece gets under it, and a pan closes round the lower roller. A lip under the
upper roller hands the pieces over the rim of C2. Frame as in `step_feeder`.
"""

from functools import lru_cache
from math import atan2, cos, degrees, hypot, pi, radians, sin, tan

from build123d import Circle, Location, Plane, Pos, Vector, extrude, make_hull

from .channels import channel_center
from .core import box, cyl, grub_screw, nut, part, prism, tube
from .panels import BELT_CENTRES, Kit, belt_drive, facing_x, facing_y, ramp
from .params import SorterConfig

T, THIN = 6.0, 3.0
HALF = 51.0  # inside of the cheeks
HEAD, TAIL = (-133.0, 259.0), (-395.0, 38.0)  # y and z of the upper and of the lower roller
CENTRES = hypot(HEAD[0] - TAIL[0], HEAD[1] - TAIL[1])
CLIMB = atan2(HEAD[1] - TAIL[1], HEAD[0] - TAIL[0])
ROLLER, BAND, CLEAT, CLEATS = 16.0, 1.5, 10.0, 12  # radius, thickness, height and number
WIDTH, CLEAT_WIDTH = 95.0, 87.0
BELT_LENGTH = 2 * CENTRES + 2 * pi * (ROLLER + BAND / 2)
OVER = ROLLER + BAND + 1.0  # the skirts run 1 mm off the belt
PAN = 32.0  # radius inside the pan
REAR, RIM = TAIL[0] - PAN - 0.5, 293.0
SEAM = -250.0  # end of the hopper, where the upper skirts begin
LIP = ((-110.0, 241.0), (-97.0, 234.1))
MOTOR_LEAN = radians(-97.0)  # direction from the upper roller to the motor


def _round(centre, r: float, angle: float) -> tuple[float, float]:
    """Point in the y-z plane at an angle from +y."""
    a = radians(angle)
    return centre[0] + r * cos(a), centre[1] + r * sin(a)


def over_belt(y: float, off: float) -> float:
    """Height at y of a line `off` above the line of the roller centres, square to it."""
    return TAIL[1] + (y - TAIL[0]) * tan(CLIMB) + off / cos(CLIMB)


def _belt(shift: float):
    """The belt with its cleats, moved on by `shift` mm; flat faces and arcs only."""
    plane = Plane(origin=(0, *TAIL), x_dir=(0, cos(CLIMB), sin(CLIMB)), z_dir=(1, 0, 0))

    def loop(r):
        return make_hull([*Circle(r).edges(), *(Pos(CENTRES, 0) * Circle(r)).edges()])

    band = Pos(0, 0, -WIDTH / 2) * extrude(loop(ROLLER + BAND) - loop(ROLLER + 0.02), amount=WIDTH)
    r, turn = ROLLER + BAND, pi * (ROLLER + BAND / 2)
    cleat = box(-1.5, 1.5, r - 0.5, r + CLEAT, -CLEAT_WIDTH / 2, CLEAT_WIDTH / 2)
    for k in range(CLEATS):
        s = (k * BELT_LENGTH / CLEATS + shift) % BELT_LENGTH
        if s < CENTRES:
            where = Location((s, 0, 0))
        elif s < CENTRES + turn:
            where = Location((CENTRES, 0, 0), (0, 0, -180 * (s - CENTRES) / turn))
        elif s < 2 * CENTRES + turn:
            where = Location((2 * CENTRES + turn - s, 0, 0), (0, 0, 180))
        else:
            where = Location((0, 0, 0), (0, 0, 180 - 180 * (s - 2 * CENTRES - turn) / turn))
        band += where * cleat
    return part(plane * band, "cleated_belt", "rubber")


def _rollers(kit: Kit, cheeks: dict) -> None:
    along_x = {n: Plane(origin=(0, *c), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) for n, c in (("head", HEAD), ("tail", TAIL))}
    # Drive roller on an 8 mm shaft in two 608, held by a grub screw against it in a captured nut
    half, x = WIDTH / 2, 38.0
    head = tube(ROLLER, 4.1, -half, half)
    head -= Plane(origin=(0, 0, x), z_dir=(1, 0, 0)) * cyl(1.6, 0, ROLLER + 1)
    head -= box(8.0, 10.6, -3.4, 3.4, x - 2.9, half + 1)
    kit.add(part(along_x["head"] * head, "drive_roller", "print"),
            part(along_x["head"] * cyl(4, -HALF - 7, 76), "drive_shaft", "steel"))
    at = Vector(x, *HEAD)
    kit.hardware.extend([grub_screw(at + Vector(0, 4, 0), (0, 1, 0), 8),
                     nut(at + Vector(0, 8.1, 0), (0, 1, 0), corner=(0, 0, 1))])
    for s in (-1, 1):
        kit.bearing((s * (HALF - 0.5), *HEAD), (s, 0, 0), board=cheeks[s])
    # Idler on two short M8 bolts that slide in slots along the belt
    tail = tube(ROLLER, 9.0, -half, half) - cyl(11, half - 10.5, half + 1) - cyl(11, -half - 1, 10.5 - half)
    kit.add(part(along_x["tail"] * tail, "idler_roller", "print"))
    way = Vector(0, cos(CLIMB), sin(CLIMB)) * 6
    for s in (-1, 1):
        seat = Vector(s * (HALF + T), *TAIL)
        kit.bolt(seat, (-s, 0, 0), 25, 8, grip=T)
        cheeks[s].slot(seat - way, seat + way, 4.1)
        kit.bearing((s * (half - 3.5), *TAIL), (-s, 0, 0))


@lru_cache(maxsize=8)
def cleated_belt(cfg: SorterConfig, shift: float = 20.0) -> Kit:
    """The whole feeder, with the belt moved on by `shift` mm."""
    c2 = channel_center(cfg, "C2")
    kit = Kit(cfg, Location((c2.X, c2.Y, 0)))
    normal = degrees(CLIMB) + 90
    cheeks = {}
    for s, x in ((-1, -HALF - T), (1, HALF)):
        cheek = cheeks[s] = kit.board("belt_cheek", T, facing_x(x), [
            (-440, 0), (-119, 0), (-119, 230.5), (-93, 230.5), (-93, 272, 12), (-112, 298, 12), (SEAM + 4, 298), (SEAM + 4, RIM),
            *((y + d, *z) for y in (-300, -400) for d, *z in ((8, RIM, 0), (8, RIM + 5), (-8, RIM + 5), (-8, RIM, 0))),
            (-440, RIM)])
        inner = HALF - T if s > 0 else -HALF
        low = kit.board("hopper_skirt", T, facing_x(inner), [
            (REAR + 0.5, RIM), *(_round(TAIL, PAN - 0.3, a) for a in (180, 202, 225, 248, 270)),
            *((*_round(TAIL, OVER, a), 0) for a in (270, 245, 220, 195, 170, 150, normal)),
            (SEAM - 0.2, over_belt(SEAM - 0.2, OVER), 0), (SEAM - 0.2, RIM)])
        high = kit.board("belt_skirt", T, facing_x(inner), [
            (SEAM + 0.2, over_belt(SEAM + 0.2, OVER), 0), *((*_round(HEAD, OVER, a), 0) for a in (normal, 110, 90, 70, 50, 30)),
            (-100, 268), (-100, 300, 15), (-140, 345, 15), (-215, 345, 15), (SEAM + 0.2, 298)])
        for skirt, spots in ((low, ((-345, 200), (-285, 262), (-412, 130))), (high, ((-233, 262), (-172, 284)))):
            for y, z in spots:
                kit.bolt((s * (HALF - T), y, z), (s, 0, 0), 16, grip=2 * T, through=(skirt, cheek), flush=True)
        kit.join(kit.plate, cheek, (s * (HALF + 3), -440, 0), (s * (HALF + 3), -119, 0), screws=(45, 150, -30))
    kit.unit = "belt_and_rollers"
    _rollers(kit, cheeks)
    kit.add(_belt(shift))
    kit.unit = "structure"

    def across(name, plane, length, tabs, screws, tab=14, t=THIN):
        half = HALF
        board = kit.board(name, t, plane, [(-half, 0), (half, 0), (half, length), (-half, length)])
        for s in (-1, 1):
            kit.join(cheeks[s], board, plane.from_local_coords(Vector(s * half, 0, t / 2)),
                     plane.from_local_coords(Vector(s * half, length, t / 2)), tabs=tabs, screws=screws, tab=tab)
        return board

    # Slider bed under the carrying run, and the pan round the lower roller
    under = Vector(0, -sin(CLIMB), cos(CLIMB)) * (ROLLER - 0.4)
    along = Vector(0, cos(CLIMB), sin(CLIMB))
    a, b = (Vector(0, *TAIL) + under + along * d for d in (20, CENTRES - 20))
    across("slider_bed", ramp((a.Y, a.Z), (b.Y, b.Z), T), (b - a).length, (40, 150, -40), (95, 215), t=T)
    across("hopper_back", Plane(origin=(0, REAR, 26), x_dir=(1, 0, 0), z_dir=(0, -1, 0)), RIM - 26, (40, -40), (130,))
    flat = PAN + 0.5
    reach = flat * tan(radians(22.5)) - 1.5
    c = _round(TAIL, flat, 225)
    d = reach * sin(radians(45))
    across("pan_corner", ramp((c[0] - d, c[1] + d), (c[0] + d, c[1] - d), THIN), 2 * reach, (reach,), (), 12)
    floor = TAIL[1] - flat
    across("pan_floor", ramp((TAIL[0] - reach, floor), (TAIL[0] + 34, floor), THIN), reach + 34, (reach / 2 + 17,), ())
    front = across("front_tie", facing_y(-120.0), 110, (20, -20), (55,))
    kit.join(kit.plate, front, (-HALF, -121.5, 0), (HALF, -121.5, 0), screws=(HALF,))
    long = hypot(LIP[1][0] - LIP[0][0], LIP[1][1] - LIP[0][1])
    across("belt_lip", ramp(*LIP, THIN), long, (6.5,), (), 8)

    kit.unit = "belt_drive"
    # Motor under the return run, 3:1 belt outside the right cheek
    way = Vector(0, cos(MOTOR_LEAN), sin(MOTOR_LEAN))
    spot = Vector(HALF - 1, *HEAD) + way * BELT_CENTRES
    kit.motor("belt_nema17", cheeks[1], spot, travel=way * 4)
    belt_drive(kit, (HALF + T + 2, *HEAD), way)

    kit.unit = "pre_screen"  # lifts off without tools
    wide = HALF + T + 4
    grate = kit.board("grate", THIN, Plane.XY.offset(RIM), [(-wide, -441), (wide, -441), (wide, SEAM - 1), (-wide, SEAM - 1)])
    for s in (-1, 1):
        for y in (-300, -400):
            x, half = s * (HALF + 3), T / 2 + 0.5
            grate.cut([(x - half, y - 8.5), (x + half, y - 8.5), (x + half, y + 8.5), (x - half, y + 8.5)])
    for a, b in ((-425, -345), (-335, -255)):
        grate.cut([(-40, a), (40, a), (40, b), (-40, b)])
    return kit
