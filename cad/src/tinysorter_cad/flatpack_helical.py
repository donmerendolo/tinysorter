"""Lift-off helical cartridge that packs flat, on four short rollers.

Two birch hoops, three combs and a rolled clear sheet make the tube, and four flat split rings
drawn out along it make the helix; nothing of it is printed. It just rests in the cradle: gravity
holds it on the rollers, and a flange on the upper hoop leans on two of them and takes the thrust.
Frame: the C2 axis at plate height, with x the way the tube points.
"""

from functools import lru_cache
from math import cos, degrees, hypot, pi, radians, sin, sqrt

from build123d import (
    Face, Helix, Location, Plane, Pos, Rectangle, Shell, Solid, Spline, SweepFrame, Vector, Wire, sweep,
)

from .channels import channel_center
from .core import box, cap_screw, cyl, nut, part, tube
from .panels import Board, Kit, disc, facing_y, outline
from .params import SorterConfig, polar

T, THIN = 6.0, 3.0
LENGTH = 391.0  # from the outside of the closed end to the mouth
BORE, SKIN = 92.4, 1.0  # radius inside the clear sheet, and its thickness
HOOP, FLANGE = 105.0, 113.0
HOOP_Z = 175.0  # just above the centre of gravity, so that the driven roller carries most of the weight
COMBS = (90.0, 210.0, 330.0)
COMB_IN, EAR = 80.0, (HOOP_Z - 17, HOOP_Z)
FLIGHT_IN, FLIGHT_OUT, HALVED = 65.0, 92.0, 86.0
PITCH, FLIGHTS, FIRST = 90.0, 4, 23.0  # of one split ring, their number, and where the first one starts
LAPPED, SHINGLE = 5.0, 1.3  # deg by which one overlaps the next, and the step between them
SHEET_SCREWS = (38.0, 100.0, 215.0, 330.0)

ROLLER, CONTACT = 25.0, 67.0  # radius, and angle from the lowest line of the hoops
LOW_YOKE, HIGH_YOKE = (-7.5, -1.5), (HOOP_Z - 8.5, HOOP_Z - 2.5)  # both faces along the tube
FRONT_BOARD = (330.0, 336.0)  # carries the discharge guide
STRINGER, ARM = 45.0, 28.0  # half the distance between them

GUIDE_GAP, GUIDE_WALL, GUIDE_ARC = 3.2, 2.4, 62.0  # to the turning tube; wall; deg each side of its lowest line
GUIDE_BOLTS = ((-18.0, -128.0), (18.0, -128.0))  # y and x in the frame of the tube


def tube_frame(cfg: SorterConfig) -> Plane:
    """In the frame of the kit: tube axis as local z from the closed end, local x pointing up."""
    a = radians(cfg.tube_tilt)
    axis, up = Vector(cos(a), 0, sin(a)), Vector(-sin(a), 0, cos(a))
    lip = Vector(-cfg.tube_exit_radius, 0, cfg.tube_exit_above_plate)
    return Plane(origin=lip + up * (BORE + SKIN) - axis * LENGTH, x_dir=up, z_dir=axis)


def place(cfg: SorterConfig) -> Location:
    c2 = channel_center(cfg, "C2")
    return Location((c2.X, c2.Y, 0), (0, 0, cfg.tube_heading))


def flight_start(k: int) -> float:
    return FIRST + k * (PITCH + SHINGLE)


def flat_flight() -> tuple[Face, float, float]:
    """Development of one flight: a split ring whose two edges are as long as the two helices.
    Returns it with its radii."""
    turn = (360 + LAPPED) / 360
    inner, outer = (sqrt((2 * pi * r)**2 + PITCH**2) * turn for r in (FLIGHT_IN, FLIGHT_OUT))
    width = FLIGHT_OUT - FLIGHT_IN
    low = width * inner / (outer - inner)
    high, sweep_deg = low + width, degrees(inner / low)
    if sweep_deg > 359.5:
        raise ValueError("a flight does not develop into one ring")
    n, points = 60, []
    for r, order in ((low, range(n + 1)), (high, range(n, -1, -1))):
        points += [(*polar(r, sweep_deg * i / n), 0) for i in order]
    face = outline(points)
    for k in range(4):  # both ends lie in the comb where two flights overlap
        a = sweep_deg * (LAPPED / 2 + 120 * k) / (360 + LAPPED)
        reach = low + HALVED - FLIGHT_IN - 0.2
        u, v = Vector(*polar(1, a), 0), Vector(*polar(1, a + 90), 0) * 1.75
        corners = u * reach - v, u * (high + 2) - v, u * (high + 2) + v, u * reach + v
        face = max(face.cut(outline([(p.X, p.Y) for p in corners], 0, 0)).faces(), key=lambda f: f.area)
    return face, low, high


def _cartridge(kit: Kit, f: Plane, turn: float) -> None:
    f = Plane(f.location * Location((0, 0, 0), (0, 0, turn)))

    def square(z):
        return Plane(origin=f.from_local_coords(Vector(0, 0, z)), x_dir=f.x_dir, z_dir=f.z_dir)

    end = kit.board("cartridge_end", T, square(0), disc(HOOP))
    hoop = kit.board("cartridge_hoop", T, square(HOOP_Z), disc(HOOP).cut(disc(BORE + SKIN + 0.6)))
    flange = kit.board("cartridge_flange", THIN, square(HOOP_Z + T), disc(FLANGE).cut(disc(BORE + SKIN + 0.6)))
    skin, edge = tube(BORE + SKIN, BORE, T, LENGTH), BORE - 0.05  # the combs are flat, the sheet is not
    cutters = []
    for i, angle in enumerate(COMBS):
        out = Vector(*polar(1, angle), 0)
        side = Vector(0, 0, 1).cross(out)
        base = f * Plane(origin=side * (-THIN / 2), x_dir=(0, 0, 1), z_dir=side).location
        comb = kit.board("cartridge_comb", THIN, Plane(base), [
            (T, 63), (21, 63), (21, COMB_IN), (LENGTH, COMB_IN), (LENGTH, edge), (EAR[1], edge), (EAR[1], 103.5),
            (EAR[0], 103.5), (EAR[0], edge), (T, edge)])
        kit.join(end, comb, comb.world(T, 63), comb.world(T, edge), tabs=(8,), screws=(20.5,), tab=8)
        kit.join(hoop, comb, comb.world(EAR[1], BORE), comb.world(EAR[1], 103.5), screws=(6.3,), stack=(flange,))
        skin -= Location((0, 0, 0), (0, 0, angle)) * box(BORE - 2, BORE + 3, -1.8, 1.8, EAR[0] - 1.3, EAR[1] + 1.3)
        cutters.append(Location((0, 0, 0), (0, 0, angle)) * box(HALVED - 0.2, BORE + 1, -1.75, 1.75, 0, LENGTH))
        for k in range(FLIGHTS + 1):  # a left-handed helix climbs as the angle falls
            z = flight_start(k) + PITCH * (((COMBS[0] - angle) % 360) + LAPPED / 2) / 360
            low, high = z - 1.2, z + 1.2
            if i == 0:  # the end of one flight and the start of the next
                low, high = low - (SHINGLE if k else 0), high - (SHINGLE if k == FLIGHTS else 0)
            elif k == FLIGHTS:
                continue
            comb.cut([(low, COMB_IN - 2, 0), (high, COMB_IN - 2, 0), (high, HALVED + 0.2, 0.3), (low, HALVED + 0.2, 0.3)])
        if i == 0:
            for z in SHEET_SCREWS:
                comb.cuts += [outline([(z + a, BORE - d) for a, d in (
                    (-1.6, -1), (-1.6, 3), (-2.85, 3), (-2.85, 5.6), (-1.6, 5.6), (-1.6, 7.6), (1.6, 7.6), (1.6, 5.6),
                    (2.85, 5.6), (2.85, 3), (1.6, 3), (1.6, -1))], 0, 0)]
                at = out * (BORE + SKIN) + Vector(0, 0, z)
                skin -= Plane(origin=at, z_dir=-out) * cyl(1.7, -1, 3)
                way = (f.from_local_coords(-out) - f.origin).normalized()
                kit.hardware.extend([cap_screw(f.from_local_coords(at), way, 8),
                                 nut(f.from_local_coords(out * (BORE - 3.1) + Vector(0, 0, z)), way,
                                     corner=comb.plane.z_dir)])
    kit.add(part(f * skin, "clear_sheet", "petg"))

    turns = (360 + LAPPED) / 360
    middle = (FLIGHT_IN + FLIGHT_OUT) / 2
    path = Helix(PITCH, PITCH * turns, middle, lefthand=True)
    section = Plane(origin=path @ 0, x_dir=(1, 0, 0), z_dir=path % 0) * Rectangle(FLIGHT_OUT - FLIGHT_IN, 1)
    flight = sweep(section, path=path, frame=SweepFrame.FRENET)
    for k in range(FLIGHTS):
        here = Pos(0, 0, flight_start(k)) * Location((0, 0, 0), (0, 0, COMBS[0] + LAPPED / 2)) * flight
        for cutter in cutters:
            here -= cutter
        kit.add(part(f * max(here.solids(), key=lambda s: s.volume), "flight", "pp"))
        kit.flats.append(("flight", 1.0, "pp", flat_flight()[0]))


def _cradle(kit: Kit, f: Plane) -> Board:
    """Two yokes, two stringers and their rollers. Returns the board for the discharge guide."""
    def square(z):
        return Plane(origin=f.from_local_coords(Vector(0, 0, z)), x_dir=f.x_dir, z_dir=f.z_dir)

    def below(z, d):  # x and z in the kit, d under the axis of the tube
        p = f.from_local_coords(Vector(-d, 0, z))
        return p.X, p.Z

    a, away = radians(CONTACT), HOOP + ROLLER + 0.02
    rx, ry = -away * cos(a), away * sin(a)
    low = kit.board("yoke_low", T, square(LOW_YOKE[0]), [(-155, -72), (-155, 72), (-100, 138), (-37, 138), (-37, 98),
                                                        (-104, 58), (-104, -58), (-37, -98), (-37, -138), (-100, -138)])
    high = kit.board("yoke_high", T, square(HIGH_YOKE[0]), [(-190, -72), (-190, 72), (-100, 145), (-27, 145), (-27, 70),
                                                           (-27, -70), (-27, -145), (-100, -145)])
    high.cuts.append(disc(108.0))
    for s in (-1, 1):
        for yoke, z in ((low, LOW_YOKE[1]), (high, HIGH_YOKE[1])):
            at = f.from_local_coords(Vector(rx, s * ry, z))
            wheel = z + 0.48  # 8 mm wide; the upper pair touches the flange with its face
            if yoke is high and s < 0:  # driven, on the side away from C3 and C4
                spot = f.from_local_coords(Vector(rx, s * ry, HIGH_YOKE[0] - 1))
                turned = f.from_local_coords(Vector(*polar(1, 180 + CONTACT), 0)) - f.origin
                axis = kit.motor("roller_nema17", high, spot, x_dir=turned, flush=True)
                kit.add(part(axis * tube(ROLLER, 2.5, T + 0.48, T + 8.48), "drive_tire", "rubber"))
                continue
            kit.axle(yoke, at, f.z_dir)
            core = kit.board("roller_core_ply", T, Plane(origin=f.from_local_coords(Vector(rx, s * ry, z + 1.5)),
                                                         x_dir=f.x_dir, z_dir=f.z_dir), disc(21))
            core.drill(at, 11)
            kit.add(part(Plane(origin=f.from_local_coords(Vector(rx, s * ry, wheel)), z_dir=f.z_dir)
                         * tube(ROLLER, 21, 0, 8), "friction_tire", "rubber"))

    for s in (-1, 1):
        foot, knee = below(LOW_YOKE[1], 158), below(HIGH_YOKE[0], 186)
        heel = knee[0] + 40
        points = [(foot[0] + 4, 0), foot, below(LOW_YOKE[1], 113), below(HIGH_YOKE[0], 113), knee, below(HIGH_YOKE[0], 198), (heel, 25), (heel, 0)]
        stringer = kit.board("stringer", T, facing_y(s * STRINGER + T / 2), points)
        y = s * STRINGER
        for yoke, z, (d0, d1), tabs, screws in ((low, LOW_YOKE[1], (113, 158), (9,), (28,)),
                                                (high, HIGH_YOKE[0], (113, 186), (14, -14), (36,))):
            p, q = ((below(z, d)[0], y, below(z, d)[1]) for d in (d0, d1))
            kit.join(yoke, stringer, p, q, tabs=tabs, screws=screws)
        kit.join(kit.plate, stringer, (foot[0], y, 0), (heel, y, 0), screws=(40, -60))

    # Two short arms carry the board of the discharge guide, clear of the hoops and of C2
    front = kit.board("guide_board", T, square(FRONT_BOARD[0]), [(-152, -44), (-152, 44), (-112, 44), (-112, -44)])
    for s in (-1, 1):
        y = s * ARM
        points = [below(HIGH_YOKE[1], 118), below(FRONT_BOARD[0], 118), below(FRONT_BOARD[0], 150), below(HIGH_YOKE[1], 165)]
        arm = kit.board("guide_arm", T, facing_y(y + T / 2), points)
        for board, z, d1, screw in ((high, HIGH_YOKE[1], 165, 34), (front, FRONT_BOARD[0], 150, 25)):
            p, q = ((below(z, d)[0], y, below(z, d)[1]) for d in (118, d1))
            kit.join(board, arm, p, q, tabs=(9,), screws=(screw,), tab=12)
    return front


# Discharge guide ------------------------------------------------------------------

def _bend(a: Vector, b: Vector, c: Vector, outside: Vector, wall: float) -> list[Vector]:
    """Section of a sheet along a, b, c, thickened by `wall` to the given side in its own plane."""
    u, v = (b - a).normalized(), (c - b).normalized()
    normal = u.cross(v).normalized()
    if normal.cross(v).dot(outside) < 0:
        normal *= -1
    nu, nv = normal.cross(u), normal.cross(v)
    return [a, b, c, c + nv * wall, b + (nu + nv) * (wall / (1 + nu.dot(nv))), a + nu * wall]


def _skin(rings: list[list[Vector]]) -> Solid:
    """Solid sheet through sections of 2m points: m along one face, m back along the other. Its
    skin is made of flat triangles, because lofted, doubly curved patches are fragile in unions."""
    n = len(rings[0])
    caps = [t for i in range(n // 2 - 1) for t in ((i, i + 1, n - 1 - i), (i + 1, n - 2 - i, n - 1 - i))]
    triangles = [tuple(rings[0][i] for i in cap) for cap in caps]
    triangles += [tuple(rings[-1][i] for i in reversed(cap)) for cap in caps]
    for one, two in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            triangles += [(one[i], two[i], one[j]), (one[j], two[i], two[j])]
    if sum(p.dot(q.cross(r)) for p, q, r in triangles) < 0:
        triangles = [t[::-1] for t in triangles]
    return Solid(Shell([Face(Wire.make_polygon(t, close=True)) for t in triangles]))


# Flank of the guide on the exit side: plan curves of its top edge and of its bottom edge past the
# saddle. The top edge keeps clear of the camera ring of C3.
FLANK_TOP = ((-95, -89), (-62, -73), (-38, -48), (-25, -20))
FLANK_LOW = ((-61, -63), (-49, -40), (-43, -14))


def _guide(kit: Kit, cfg: SorterConfig, f: Plane, board: Board) -> None:
    """Fixed discharge funnel, one print bolted to the front board of the cradle.

    A saddle wraps the lower part of the tube mouth without touching it, its flanks fall from
    there to the rim of C2, and the flank on the exit side curves on across the mouth, turning
    pieces towards the loading side. The part ahead of the mouth stays outside the footprint of
    the tube and the rest stays below its widest line, so the cartridge still lifts off."""
    r, wall = BORE + SKIN + GUIDE_GAP, GUIDE_WALL
    z_low = channel_center(cfg, "C2").Z + cfg.channel_height + 3
    r_in = cfg.channel_od / 2 - 8

    def on_tube(theta, z):  # theta from the lowest line of the tube, positive to its left
        return f.from_local_coords(Vector(-r * cos(theta), -r * sin(theta), z))

    collar = []
    for k in range(-10, 11):
        theta = radians(GUIDE_ARC) * k / 10
        a, b = on_tube(theta, LENGTH - 45), on_tube(theta, LENGTH + 1)
        reach, bearing = min(r_in, hypot(b.X, b.Y)), 0.75 * theta
        c = Vector(-reach * cos(bearing), reach * sin(bearing), z_low)
        collar.append(_bend(a, b, c, Vector(-1, sin(theta), -0.5), wall))

    # The flank rises from the edge where the saddle ends, then curves on across the mouth. It
    # straddles that edge, so that the two sheets share no face.
    _, b, c = collar[0][:3]
    slope = c - b
    tops = Spline(b + Vector(4, 0, 0), *(Vector(x, y, b.Z - 2 * i) for i, (x, y) in enumerate(FLANK_TOP)))
    lows = Spline(b + slope * 0.2, b + slope * 0.65, c, *(Vector(x, y, z_low) for x, y in FLANK_LOW))
    flank = []
    for k in range(13):
        along = tops % (k / 12)
        out = Vector(along.Y, -along.X, 0).normalized()
        top, low = tops @ (k / 12) - out * 1.2, lows @ (k / 12) - out * 1.2 - Vector(0, 0, 2.5)
        flank.append([top, low, low + out * wall, top + out * wall])

    # A short arm ends in a flange with two M3 bolts through the front board
    face = FRONT_BOARD[1]
    arm = box(-r - 13, -r - 1.5, -12, 12, face, LENGTH - 30) + box(-138, -r - 1.5, -24, 24, face, face + 5)
    for y, x in GUIDE_BOLTS:
        arm -= cyl(1.6, face - 1, face + 6, x, y) + cyl(3.2, face + 5, face + 9, x, y)
        kit.bolt(f.from_local_coords(Vector(x, y, face + 5)), -f.z_dir, 16, grip=5 + T, through=(board,))
    sheets = _skin(collar), _skin(flank)
    # A 6 mm bead along the common edge carries the flank; the sheets alone barely overlap
    bead = Solid.make_cylinder(3, slope.length * 0.8, Plane(origin=b + slope * 0.1, z_dir=slope))
    for sheet in sheets:
        fused = sum(s.volume for s in sheet.intersect(bead))
        if fused < 200:
            raise RuntimeError(f"discharge guide: a sheet meets the bead in {fused:.0f} mm3 only")
    kit.add(part(sheets[0] + bead + sheets[1] + f * arm, "discharge_guide", "print_flap"))


@lru_cache(maxsize=8)
def flatpack_helical(cfg: SorterConfig, turn: float = 0.0) -> Kit:
    """The whole feeder, with the cartridge turned by `turn` deg."""
    kit, f = Kit(cfg, place(cfg)), tube_frame(cfg)
    kit.unit = "roller_cradle"
    board = _cradle(kit, f)
    kit.unit = "discharge_guide"
    _guide(kit, cfg, f, board)
    kit.unit = "helical_cartridge"
    _cartridge(kit, f, turn)
    return kit
