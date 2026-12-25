"""Three-step reciprocating feeder: birch steps lift the LEGO out of a low open hopper.

Three blocks slide up and down side by side, the first and the third together and the second against
them. Each hands its load over a tread that falls 15 deg to the next one, and the last one to a
fixed apron over the rim of C2. Frame: the C2 axis at plate height, pieces move along +y.
"""

from functools import lru_cache
from math import cos, radians, sin, sqrt, tan

from build123d import Location, Plane, Vector

from .channels import channel_center
from .core import cap_screw, cyl, nut, part, tube
from .panels import BELT_CENTRES, Kit, belt_drive, facing_x, facing_y, outline, ramp
from .params import SorterConfig

HALF = 90.0  # inside of the cheeks
T, THIN = 6.0, 3.0
STROKE, PITCH, DEPTH = 80.0, 40.0, 39.2  # of a step; 0.8 mm of it is play with its PTFE tape
SLOPE = radians(15)
FALL = (DEPTH - T) * tan(SLOPE)  # from the riser to the lower edge of a tread
HAND_OVER = 1.0  # each step arrives this much above the next one
FIRST_TOP = 96.0  # of the riser of the first step at rest
FIRST_Y = -309.6  # upstream face of the first step
GAP_HALF = 0.5  # between a step and the cheeks
APRON, LIP = (-187.5, 305.0), (-102.0, 235.0)  # y and z of the ends of the fixed apron
MOUTH = 44.0  # half the clear width at the lip
REAR, RIM = -457.0, 293.5  # back of the machine, and top of the hopper
FLOOR = ((REAR + THIN + 1.8, 189.0), (FIRST_Y - 0.8, FIRST_TOP + 1))
BAFFLE = ((-350.0, 208.0), (-292.0, RIM))
TOWER = 350.0  # height of the cheeks beside the steps

SHAFT = (-150.0, 60.0)  # y and z of the crank shaft
LINK = 100.0
YOKE = 111.0  # inner face of the yokes and of the crank arms


def lift(crank: float) -> float:
    """Height of a step above its rest, for a crank angle from its lowest point."""
    r, a = STROKE / 2, radians(crank)
    return -r * cos(a) + sqrt(LINK**2 - (r * sin(a))**2) + r - LINK


def step_tops() -> list[float]:
    """Riser tops of the three steps at rest."""
    gain = STROKE - FALL - HAND_OVER
    return [FIRST_TOP + k * gain for k in range(3)]


# Per step: length of the block below its top, ears above it, heights of its two drive bolts below it
BLOCKS = ((88.0, 45.0, (45.0, 78.0)), (165.0, 14.0, (75.0, 115.0)), (165.0, 14.0, (75.0, 115.0)))


def _step(kit: Kit, k: int, up: float) -> None:
    y, top = FIRST_Y + k * PITCH, step_tops()[k] + up
    length, ear, bolts = BLOCKS[k]
    low, high, side = top - length, top + ear, HALF - GAP_HALF
    n = k + 1
    ends = [kit.board(f"step_{n}_end", T, facing_x(x), [(y, low), (y + DEPTH, low), (y + DEPTH, high), (y, high)])
            for x in (-side, side - T)]
    inner = side - T
    riser = kit.board(f"step_{n}_riser", T, facing_y(y + T), [(-inner, low), (inner, low), (inner, top), (-inner, top)])
    riser.base = outline([(-inner, low), (inner, low), (inner, top, 0), (-inner, top, 0)])
    begin = y + T + 1.6  # so that its lower corner clears the riser
    start, end = (begin, top - 1.6 * tan(SLOPE)), (y + DEPTH, top - FALL)
    run = (y + DEPTH - begin) / cos(SLOPE)
    tread = kit.board(f"step_{n}_tread", T, ramp(start, end, T), [(-inner, 0, 0), (inner, 0, 0), (inner, run, 0),
                                                                     (-inner, run, 0)])
    for s, board in zip((-1, 1), ends):
        x = s * inner
        places = (0.2, 0.8), (0.5,)
        kit.join(board, riser, (x, y, low), (x, y, top - 4), tabs=[length * f for f in places[0]],
                 screws=[length * f for f in places[1]], flush=True)
        kit.join(board, tread, (x, *start), (x, *end), tabs=(10,), screws=(24,), flush=True, tab=10)
    # Bolts of the yoke: right of the first and third step, left of the second
    s = 1 if k != 1 else -1
    for drop in bolts:
        at = Vector(s * (YOKE + T), y + 22, top - drop)
        kit.hardware.extend([cap_screw(at, (-s, 0, 0), 40, 5), nut((s * inner, at.Y, at.Z), (-s, 0, 0), 5)])
        ends[(s + 1) // 2].drill(at, 2.7)
        kit.add(part(Plane(origin=(s * side, at.Y, at.Z), z_dir=(s, 0, 0)) * tube(4, 2.6, 0, YOKE - side),
                     "yoke_spacer", "aluminium"))


def _yoke(kit: Kit, s: int, steps, up: float) -> None:
    """Outside the cheek: ties the drive bolts of its steps to the pin of the link."""
    tops, lug = step_tops(), (SHAFT[0], SHAFT[1] - STROKE / 2 + LINK)
    y, z = lug
    if len(steps) == 2:
        points = [(FIRST_Y + 8, 4), (FIRST_Y + 36, 4), (FIRST_Y + 50, 100), (y - 8, z - 16, 12), (y + 16, z - 16, 12),
                  (y + 16, z + 16, 12), (y - 30, z + 70), (FIRST_Y + 2 * PITCH + 8, z + 70), (FIRST_Y + 8, 75)]
    else:
        b = FIRST_Y + PITCH + 22
        points = [(b - 14, 42), (b + 14, 42), (b + 24, 78), (y, z - 16, 12), (y + 16, z - 16, 12),
                  (y + 16, z + 16, 12), (b - 14, z + 16)]
    x = YOKE if s > 0 else -YOKE - T
    name = "yoke_1_3" if len(steps) == 2 else "yoke_2"
    board = kit.board(name, T, facing_x(x), [(p[0], p[1] + up, *p[2:]) for p in points])
    for k in steps:
        for drop in BLOCKS[k][2]:
            board.drill((x, FIRST_Y + k * PITCH + 22, tops[k] + up - drop), 2.6)
    kit.axle(board, (s * (YOKE + T), y, z + up), (s, 0, 0))


def _crank(kit: Kit, s: int, angle: float) -> None:
    """Hub, arm and link at one end of the shaft; `angle` from the lowest point."""
    (y, z), a, r = SHAFT, radians(angle), STROKE / 2
    py, pz = y - r * sin(a), z - r * cos(a)
    out = Vector(0, -sin(a), -cos(a))
    x = YOKE if s > 0 else -YOKE - T
    plane = Plane(origin=(x, y, z), x_dir=out, z_dir=(1, 0, 0))
    arm = kit.board("crank_arm_ply", T, plane, [(-17, -17, 14), (r + 14, -14, 13), (r + 14, 14, 13), (-17, 17, 14)])
    hub = tube(8, 4, 0, 10) + tube(15.5, 4, 10, 13)
    centre = Plane(origin=(s * (YOKE - 13), y, z), x_dir=out, z_dir=(s, 0, 0))
    for k in range(4):
        spot = Vector(12 * cos(radians(45 + 90 * k)), 12 * sin(radians(45 + 90 * k)))
        hub -= cyl(1.5, 9, 14, spot.X, spot.Y)
        at = centre.from_local_coords(Vector(spot.X, spot.Y, 13 + T))
        kit.bolt(at, (-s, 0, 0), 8, through=(arm,), flush=True)
    kit.add(part(centre * hub, "shaft_hub", "aluminium"))
    arm.drill((x, y, z), 4.1)
    kit.axle(arm, (s * (YOKE + T), py, pz), (s, 0, 0))
    top = z - r + LINK + lift(angle)
    way = Vector(0, y - py, top - pz)
    x = YOKE + T + 1.5 if s > 0 else -YOKE - 2 * T - 1.5
    link = kit.board("step_link", T, Plane(origin=(x, py, pz), x_dir=way, z_dir=(1, 0, 0)),
                     [(-15, -15, 13), (LINK + 15, -15, 13), (LINK + 15, 15, 13), (-15, 15, 13)])
    link.drill((x, py, pz), 11)
    link.drill((x, y, top), 11)


@lru_cache(maxsize=8)
def step_feeder(cfg: SorterConfig, crank: float = 0.0) -> Kit:
    """The whole feeder, with the crank turned `crank` deg from where the first and the third step
    are lowest."""
    c2 = channel_center(cfg, "C2")
    kit = Kit(cfg, Location((c2.X, c2.Y, 0)))
    seam = FIRST_Y + 6  # hopper and tower are separate, so that each fits a bed
    front = -123.0
    cheeks, sides = {}, {}
    for s, x in ((-1, -HALF - T), (1, HALF)):
        cheeks[s] = kit.board("tower_cheek", T, facing_x(x), [(seam, 0), (front, 0), (front, 292, 20), (-165, TOWER, 20),
                                                              (seam, TOWER)])
        sides[s] = kit.board("hopper_cheek", T, facing_x(x), [
            (REAR, 0), (seam, 0), (seam, RIM), *((y + d, *z) for y in (-335, -425) for d, *z in (
                (8, RIM, 0), (8, RIM + 5), (-8, RIM + 5), (-8, RIM, 0))), (REAR, RIM)])
        strap = kit.board("cheek_strap", THIN, facing_x(x + T if s > 0 else x - THIN), [
            (seam - 30, 64), (seam + 11.3, 64), (seam + 11.3, 227), (seam - 30, 227)])
        for y, cheek in ((seam - 21, sides[s]), (seam + 5.5, cheeks[s])):
            for z in (72, 144, 216):  # heads flush inside, where the steps slide past
                kit.bolt((s * HALF, y, z), (s, 0, 0), 12, grip=T + THIN, through=(cheek, strap), flush=True)
    wide = [(-HALF, 0), (HALF, 0)]

    def across(name, plane, length, places, hosts, tabs, screws, t=THIN):
        board = kit.board(name, t, plane, [*wide, (HALF, length), (-HALF, length)])
        for s in (-1, 1):
            kit.join(hosts[s], board, *(plane.from_local_coords(Vector(s * HALF, d, 0)) for d in places),
                     tabs=tabs, screws=screws)
        return board

    # Fixed walls before and behind the steps, which guide them
    fore = across("guide_wall_low", facing_y(FIRST_Y - 0.8), FIRST_TOP - 4, (0, FIRST_TOP - 4), sides, (20, -20), (46,), T)
    aft = across("guide_wall_high", facing_y(APRON[0] + THIN), APRON[1] - 7, (0, APRON[1] - 7), cheeks,
                 (30, 120, 210), (75, 165, 255))
    for board, spots in ((fore, (45, -45)), (aft, (30, -70))):
        y = board.plane.origin.Y - board.t / 2
        kit.join(kit.plate, board, (-HALF, y, 0), (HALF, y, 0), screws=spots)
    across("hopper_back", facing_y(REAR + THIN), RIM, (0, RIM), sides, (60, 230), (145,))
    run = Vector(FLOOR[1][0] - FLOOR[0][0], FLOOR[1][1] - FLOOR[0][1]).length
    across("hopper_floor", ramp(*FLOOR, THIN), run, (0, run), sides, (30, -30), (run / 2,))
    run = Vector(BAFFLE[1][0] - BAFFLE[0][0], BAFFLE[1][1] - BAFFLE[0][1]).length
    baffle = kit.board("hopper_baffle", THIN, ramp(*BAFFLE, THIN), [*wide, (HALF, run), (-HALF, run)])
    for s in (-1, 1):
        p, q = ((s * HALF, *b) for b in BAFFLE)
        kit.join(sides[s], baffle, p, q, tabs=(14, 64), screws=(39,))

    # Apron over the rim of C2, with converging guides
    run = Vector(LIP[0] - APRON[0], LIP[1] - APRON[1]).length
    slope = ramp(APRON, LIP, THIN)
    free = (-123.0 - APRON[0]) / (LIP[0] - APRON[0]) * run  # it leaves the cheeks here
    apron = kit.board("apron", THIN, slope, [(-HALF, 0, 0), (HALF, 0, 0), (HALF, free - 2), (MOUTH + 14, run), (-MOUTH - 14, run),
                                             (-HALF, free - 2)])
    for s in (-1, 1):
        a, b = (slope.from_local_coords(Vector(s * HALF, d, THIN)) for d in (0, free - 2))
        kit.join(cheeks[s], apron, a, b, tabs=(16, -16), screws=((free - 2) / 2,))
        p, q = (slope.from_local_coords(Vector(s * x, d, THIN)) for x, d in ((HALF - 3, 4), (MOUTH + 1.5, run - 1)))
        along = (q - p).normalized()
        normal = along.cross(slope.z_dir)
        long = (q - p).length
        guide = kit.board("apron_guide", THIN, Plane(origin=p - normal * (THIN / 2), x_dir=along, z_dir=normal),
                          [(0, 0), (long, 0), (long, 40, 15), (0, 52, 8)])
        kit.join(apron, guide, p, q, tabs=(18, -22), screws=(long / 2,))

    for s in (-1, 1):  # to the plate
        kit.join(kit.plate, cheeks[s], (s * (HALF + 3), seam, 0), (s * (HALF + 3), front, 0), screws=(25, -12))
        kit.join(kit.plate, sides[s], (s * (HALF + 3), REAR, 0), (s * (HALF + 3), seam, 0), screws=(35, -20))

    # Steps, yokes and cranks
    kit.unit = "steps"
    lifts = lift(crank), lift(crank + 180)
    for k in range(3):
        _step(kit, k, lifts[k % 2])
        s = 1 if k != 1 else -1
        for low, high in [(step_tops()[k] - max(BLOCKS[k][2]), step_tops()[k] - min(BLOCKS[k][2]) + STROKE)]:
            y = FIRST_Y + k * PITCH + 22
            cheeks[s].slot((0, y, low - 1), (0, y, high + 1), 4.3)
    _yoke(kit, 1, (0, 2), lifts[0])
    _yoke(kit, -1, (1,), lifts[1])
    kit.unit = "crank_drive"
    for s, angle in ((1, crank), (-1, crank + 180)):
        _crank(kit, s, angle)
        kit.bearing((s * (HALF - 0.5), *SHAFT), (s, 0, 0), board=cheeks[s])
    end = YOKE + 1
    kit.add(part(Plane(origin=(-end, *SHAFT), z_dir=(1, 0, 0)) * cyl(4, 0, 2 * end), "crank_shaft", "steel"))

    # Motor under the apron, on a board of its own, with a 3:1 belt to the shaft
    x, back = 40.0, APRON[0] + THIN
    mount = kit.board("motor_board", T, facing_x(x), [(back, 0), (-126, 0), (-126, 195), (back, 195)])
    kit.join(aft, mount, (x, back, 0), (x, back, 195), tabs=(30, 160), screws=(95,), flush=True)
    kit.join(kit.plate, mount, (x, back, 0), (x, -126, 0), screws=(20,))
    mount.drill((x, *SHAFT), 6)
    kit.motor("step_nema17", mount, (x - 1, SHAFT[0], SHAFT[1] + BELT_CENTRES), travel=(0, 0, 4))
    belt_drive(kit, (x + T + 2, *SHAFT), (0, 0, 1))

    kit.unit = "pre_screen"  # lifts off without tools
    # Grate, laid over four tabs of the hopper cheeks
    kit.board("grate", THIN, Plane.XY.offset(RIM), grate_outline())
    grate = kit.boards[-1]
    for s in (-1, 1):
        for y in (-335, -425):
            half = T / 2 + 0.5
            grate.cut([(s * (HALF + 3) + a, y + b) for a, b in ((-half, -8.5), (half, -8.5), (half, 8.5), (-half, 8.5))])
    for a, b in ((-84.5, -4.5), (4.5, 84.5)):
        for c, d in ((-447, -376.5), (-368.5, -298)):
            grate.cut([(a, c), (b, c), (b, d), (a, d)])
    return kit


def grate_outline() -> list:
    wide, narrow, seam = HALF + T + 4, HALF - 0.6, FIRST_Y - 3.5
    return [(-wide, REAR - 1), (wide, REAR - 1), (wide, seam), (narrow, seam), (narrow, -290), (-narrow, -290),
            (-narrow, seam), (-wide, seam)]
