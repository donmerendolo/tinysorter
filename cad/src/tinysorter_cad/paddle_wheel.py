"""Vertical paddle wheel: a slotted birch drum that lifts the LEGO inside itself.

An open hopper behind the wheel spills through a window into the bottom of the drum. Six tilted
scoops carry the pieces up behind a clear front pane and drop them on a fixed chute that leaves
through the pane, over the rim of C2. The wheel turns on one M8 bolt and is driven by a rubber
roller on its rim, which simply slips if something jams. Frame as in `step_feeder`.
"""

from functools import lru_cache
from math import cos, radians, sin, tan

from build123d import Location, Plane, Vector

from .channels import channel_center
from .core import part, tube
from .panels import Kit, disc, facing_x, facing_y, outline, ramp
from .params import SorterConfig

T, THIN = 6.0, 3.0
AXIS_Z = 246.0
RADIUS, RIM_IN, HUB = 134.0, 98.0, 26.0  # of the two discs, their openings and the hub
SHELL = 122.0  # apothem of the inside of the twelve slats
FRONT, BACK = -129.5, -241.0  # inner faces of the two discs
SCOOP, TILT = 36.0, 30.0  # length of a scoop, and its lean ahead of the radius
PANE, WALL = -122.0, -248.5  # front faces of the clear pane and of the rear wall
SIDE = 143.0  # outer face of the ties between them
TIRE = 25.0  # radius of the drive roller
DRIVE = -25.0  # deg, where it touches the rim
HOPPER, REAR, RIM = 92.0, -456.0, 290.0  # half width inside, back and top of the hopper
FLOOR_LOW, FLOOR_SLOPE = 150.0, 28.0
CHUTE = (-40.0, 46.0)  # sides of the chute, inside
LIP, CHUTE_SLOPE, CHUTE_END = (-100.0, 235.0), 28.0, -238.0


def chute_floor(y: float) -> float:
    return LIP[1] + (LIP[0] - y) * tan(radians(CHUTE_SLOPE))


def _at(r: float, angle: float, y: float) -> Vector:
    a = radians(angle)
    return Vector(r * cos(a), y, AXIS_Z + r * sin(a))


def _wheel(kit: Kit, turn: float) -> None:
    def face(y):
        a = radians(turn)
        return Plane(origin=(0, y, AXIS_Z), x_dir=(cos(a), 0, sin(a)), z_dir=(0, -1, 0))

    back = kit.board("wheel_disc", T, face(BACK), disc(RADIUS))
    front = kit.board("wheel_ring", THIN, face(FRONT + THIN), disc(RADIUS))
    front.cuts.append(disc(RIM_IN))
    window = disc(RIM_IN).cut(disc(HUB + 4))
    for k in range(3):
        a = radians(120 * k)
        along, side = Vector(cos(a), sin(a)), Vector(-sin(a), cos(a)) * 11
        spoke = outline([(v.X, v.Y) for v in (-side, along * 120 - side, along * 120 + side, side)], 0, 0)
        window = window.cut(spoke)
    back.cuts += [f.fillet_2d(4, f.vertices()) for f in window.faces()]

    half = SHELL * tan(radians(15)) - 0.1
    width = FRONT - BACK
    for k in range(12):
        angle = turn + 30 * k + 15
        a = radians(angle)
        slat = kit.board("wheel_slat", THIN, Plane(origin=_at(SHELL, angle, BACK), x_dir=(0, 1, 0),
                                                   z_dir=(cos(a), 0, sin(a))),
                         [(0, -half, 0), (width, -half, 0), (width, half, 0), (0, half, 0)])
        for disc_, x in ((back, 0), (front, width)):
            kit.join(disc_, slat, slat.world(x, -half), slat.world(x, half), tabs=(18, -18))
    for k in range(6):
        angle = turn + 60 * k + 15
        a, lean = radians(angle), radians(TILT)
        inward = Vector(-cos(a), 0, -sin(a)) * cos(lean) + Vector(-sin(a), 0, cos(a)) * sin(lean)
        # it stops 2 mm short of the slat, because it meets it askew
        foot = _at(SHELL, angle, BACK) + inward * 2
        scoop = kit.board("wheel_scoop", THIN, Plane(origin=foot, x_dir=(0, 1, 0), z_dir=Vector(0, 1, 0).cross(inward)),
                          [(0, 0, 1), (width, 0, 1), (width, SCOOP - 2), (0, SCOOP - 2)])
        for disc_, x in ((back, 0), (front, width)):
            kit.join(disc_, scoop, scoop.world(x, 0), scoop.world(x, SCOOP - 2), tabs=(5,), screws=(14.5,), tab=8,
                     flush=True)

    # Hub: two more layers of birch, 18 mm with the disc, with a 608 in either end
    layers = [kit.board("wheel_hub_layer", T, face(BACK + T * (k + 1)), disc(HUB)) for k in range(2)]
    for k in range(4):
        p = _at(18, turn + 45 + 90 * k, BACK - T)
        kit.bolt(p, (0, 1, 0), 25, grip=3 * T, through=(back, *layers), flush=True)
    for y, boards in ((BACK - T, (back, layers[0])), (BACK + 2 * T - 7, (layers[0], layers[1]))):
        kit.bearing((0, y, AXIS_Z), (0, 1, 0))
        for board in boards:
            board.drill((0, y, AXIS_Z), 11)


@lru_cache(maxsize=8)
def paddle_wheel(cfg: SorterConfig, turn: float = 0.0) -> Kit:
    """The whole feeder with the wheel turned by `turn` deg."""
    c2 = channel_center(cfg, "C2")
    kit = Kit(cfg, Location((c2.X, c2.Y, 0)))
    kit.unit = "wheel"
    _wheel(kit, turn)
    kit.unit = "structure"

    # Rear wall with the axle, front pane, and ties between them
    wall = kit.board("wheel_wall", T, facing_y(WALL), [(-148, 0), (172, 0), (172, 215, 20), (148, 298, 20), (-148, 298)])
    pane = kit.board("wheel_pane", THIN, facing_y(PANE), [(-148, 0), (148, 0), (148, 388, 60), (-148, 388, 60)], "acrylic")
    wall.cut([(-80, 162), (-45, 150), (45, 150), (80, 162), (90, 190), (90, 217), (-90, 217), (-90, 190)])
    for name, x, low, high, tabs, screws in (
            ("wheel_tie_tall", -SIDE, 0, 290, (30, 145, -30), (80, 215)),
            ("wheel_tie_low", SIDE - THIN, 0, 130, (25, -25), (65,)),
            ("wheel_tie_high", SIDE - THIN, 214, 290, (14, -14), (38,))):
        tie = kit.board(name, THIN, facing_x(x), [(WALL, low), (PANE - THIN, low), (PANE - THIN, high), (WALL, high)])
        for board, y in ((wall, WALL), (pane, PANE - THIN)):
            kit.join(board, tie, (x, y, low), (x, y, high), tabs=tabs, screws=screws)
        if low == 0:
            kit.join(kit.plate, tie, (x, WALL, 0), (x, PANE - THIN, 0), screws=(25, -25))
    kit.join(kit.plate, wall, (-148, WALL - 3, 0), (172, WALL - 3, 0), screws=(20, 148, 215))
    kit.join(kit.plate, pane, (-148, PANE - 1.5, 0), (148, PANE - 1.5, 0), screws=(60, -60))

    kit.unit = "axle_and_drive"
    # Axle: one M8 bolt through both bearings, the wall and a doubler, with a nut in the hopper
    double = kit.board("axle_doubler", T, facing_y(WALL - T), disc(HUB, 0, AXIS_Z))
    head = BACK + 2 * T
    kit.bolt((0, head, AXIS_Z), (0, -1, 0), 40, 8, grip=head - (WALL - 2 * T), through=(wall, double))
    kit.add(part(Plane(origin=(0, WALL, AXIS_Z), z_dir=(0, 1, 0)) * tube(6, 4.1, 0, 1.5), "axle_shim", "steel"),
            part(Plane(origin=(0, BACK + 1, AXIS_Z), z_dir=(0, 1, 0)) * tube(6, 4.1, 0, 4), "axle_spacer", "steel"))
    for x in (-18, 18):
        kit.bolt((x, WALL, AXIS_Z), (0, -1, 0), 16, grip=2 * T, through=(wall, double), flush=True)

    # Friction drive on the rim of the disc
    spot = _at(RADIUS + TIRE + 0.02, DRIVE, WALL - T)
    push = Vector(cos(radians(DRIVE)), 0, sin(radians(DRIVE))) * 3
    axis = kit.motor("wheel_nema17", wall, spot - Vector(0, 5, 0), travel=push)
    kit.add(part(axis * tube(TIRE, 2.5, T + 3.3, T + 9.8), "drive_tire", "rubber"))  # clear of the heads

    # Chute through the pane
    kit.unit = "discharge_chute"
    left, right = CHUTE
    low, top = CHUTE_END, 318.0
    f = chute_floor
    walls = []
    for x in (left - THIN, right):
        walls.append(kit.board("chute_side", THIN, facing_x(x), [
            (low, f(low) - 11), (-124, f(-124) - 11), (-116, 232, 0), (LIP[0], 232, 0), (LIP[0], 270, 12),
            (-112, 300, 15), (-131, top), (low, top)]))
    start, end = (low, f(low)), LIP
    plane = ramp(start, end, THIN)
    long = (Vector(*end) - Vector(*start)).length
    floor = kit.board("chute_floor", THIN, plane, [(left, 0, 0), (right, 0, 0), (right, long, 0), (left, long, 0)])
    for side, x, way in zip(walls, CHUTE, (-1, 1)):
        kit.join(side, floor, (x, *start), (x, *end), tabs=(20, 105), screws=(62,))
        ear = kit.board("chute_ear", THIN, facing_y(PANE + THIN), [
            (x + way * THIN, 236), (x + way * 34, 236), (x + way * 34, 300), (x + way * THIN, 300)])
        face = x + way * THIN
        kit.join(side, ear, (face, PANE, 236), (face, PANE, 300), tabs=(24,), screws=(46,), flush=True, tab=10)
        for z in (248, 288):
            kit.bolt((x + way * 21, PANE + THIN, z), (0, -1, 0), 10, grip=2 * THIN, through=(ear, pane))
    # Its hole lets the chute slide in from the front; two notches clear the nuts of the ears
    pane.cut([(left - 4, 233), (right + 4, 233), (right + 4, 276), (right + 13, 276), (right + 13, 288), (right + 4, 288),
              (right + 4, 340), (left - 4, 340), (left - 4, 288), (left - 13, 288), (left - 13, 276), (left - 4, 276)])

    # Hopper
    kit.unit = "hopper"
    back_of_wall, h = WALL - T, HOPPER
    cheeks = {}
    for s, x in ((-1, -h - THIN), (1, h)):
        cheek = cheeks[s] = kit.board("hopper_cheek", THIN, facing_x(x), [
            (REAR, 0), (back_of_wall, 0), (back_of_wall, RIM), *((y + d, *z) for y in (-300, -410) for d, *z in (
                (8, RIM, 0), (8, RIM + 5), (-8, RIM + 5), (-8, RIM, 0))), (REAR, RIM)])
        kit.join(wall, cheek, (x, back_of_wall, 0), (x, back_of_wall, RIM), tabs=(40, 235), screws=(100, 262), flush=True)
        kit.join(kit.plate, cheek, (x, REAR, 0), (x, back_of_wall, 0), screws=(40, -40))
    drop = tan(radians(FLOOR_SLOPE))
    begin = REAR + THIN + THIN * sin(radians(FLOOR_SLOPE)) + 0.2
    slope = (begin, FLOOR_LOW + (back_of_wall - begin) * drop), (back_of_wall, FLOOR_LOW)
    long = (Vector(*slope[1]) - Vector(*slope[0])).length
    bottom = kit.board("hopper_floor", THIN, ramp(*slope, THIN), [(-h, 0), (h, 0), (h, long, 0), (-h, long, 0)])
    back = kit.board("hopper_back", THIN, facing_y(REAR + THIN), [(-h, 0), (h, 0), (h, RIM), (-h, RIM)])
    for s in (-1, 1):
        kit.join(cheeks[s], bottom, (s * h, *slope[0]), (s * h, *slope[1]), tabs=(40, -40), screws=(long / 2,))
        kit.join(cheeks[s], back, (s * h, REAR, 0), (s * h, REAR, RIM), tabs=(50, 200), screws=(125,))

    kit.unit = "pre_screen"  # lifts off without tools
    grate = kit.board("grate", THIN, Plane.XY.offset(RIM), [(-h - 7, REAR - 1), (h + 7, REAR - 1), (h + 7, back_of_wall - 1),
                                                              (-h - 7, back_of_wall - 1)])
    for s in (-1, 1):
        for y in (-300, -410):
            x = s * (h + THIN / 2)
            grate.cut([(x - 2, y - 8.5), (x + 2, y - 8.5), (x + 2, y + 8.5), (x - 2, y + 8.5)])
    for a, b in ((-84.5, -4.5), (4.5, 84.5)):
        for c, d in ((-446, -366), (-356, -276)):
            grate.cut([(a, c), (b, c), (b, d), (a, d)])
    return kit
