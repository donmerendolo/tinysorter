"""Stationary 2020 frame, shaft head and belt drive."""

from functools import lru_cache
from itertools import product
from math import hypot, pi, sqrt

from build123d import (
    Axis, Circle, Compound, Cone, Face, GeomType, Location, Plane, Pos, Rectangle, RectangleRounded, RegularPolygon, RevoluteJoint, RigidJoint,
    Rot, SlotCenterToCenter, SlotOverall, Vector, extrude, make_hull,
)

from .core import (
    MID, MIN, TIE, WASHER, bed, bolted, box, button_screw, cap_screw, countersink, csk_screw, cyl, ease, extrusion, group, locknut, module, nut, nut_pocket,
    part, polygon, prism, rounded, screw_bore, screw_length, t_slot_bolt, t_slot_screw, tube, upright, washer,
)
from .chute import plate_holes
from .drum import BEARING_FIT, CAP_BOSS, MAGNET_PROUD, RACE_CHAMFER, bearing_z, bottom_bearing_z, magnet_top, thrust_z
from .electronics import BOX_WAYS, ELECTRONICS, SERVO_BUCK, SHELF_BOLTS, SWITCH, SWITCH_CUT, TIES, on_the_plate, plate_face, plate_holes as electronics_holes, psu_cradle
from .feeder import plate_bolts
from .panels import NEMA17_BOLTS, nema17
from .params import CROSS_BEAM, SorterConfig, polar

BRACKET_LEG, BRACKET_WIDTH, BRACKET_HOLE = 25.0, 16.0, 14.0  # hole: from the inner corner


@lru_cache(maxsize=None)
def _bracket():
    """The corner bracket at the origin, legs along x and y."""
    n, w = BRACKET_LEG, BRACKET_WIDTH / 2
    body = prism([(0, 0), (n, 0), (n, 3), (3, 3), (3, n), (0, n)], Plane.XY, w, both=True)
    for z in (-w, w - 2):  # the two webs leave 12 mm for the heads and the key
        body += prism([(0, 0), (n, 0), (n, 3), (3, n), (0, n)], Plane.XY.offset(z), 2)
    for at, way in (((BRACKET_HOLE, -1, 0), (0, 1, 0)), ((-1, BRACKET_HOLE, 0), (1, 0, 0))):
        body -= Plane(origin=at, z_dir=way) * cyl(2.7, 0, 6)
    return body


def _corner(at, a, b) -> list:
    """Aluminium corner bracket in the corner `at` between two 2020 profiles, with its two M5 screws
    and T-nuts. Its legs lie along `a` and `b`; each is screwed down along the other."""
    a, b = Vector(*a), Vector(*b)
    screws = []
    for one, other in ((a, b), (b, a)):
        centre = Vector(*at) + one * BRACKET_HOLE - other * 10
        screws.append(t_slot_screw(centre, other, one, 13))
    return [part(Plane(origin=at, x_dir=a, z_dir=a.cross(b)) * _bracket(), "corner_bracket", "aluminium"), *screws]


def _corners(cfg: SorterConfig) -> list:
    """All 32 brackets: two at either end of every outer beam, and one on either side of both ends of the cross
    beams, the gantry beam and the chute post."""
    half, inner = cfg.frame_half, cfg.frame_half - cfg.ext / 2
    base, high = cfg.base_top, cfg.under_plate - cfg.ext
    middle, beam = cfg.feet + cfg.ext / 2, cfg.under_plate - cfg.ext / 2
    out = []
    for z, up in ((base, 1), (high, -1)):
        for sx in (-1, 1):
            for sy in (-1, 1):
                out += _corner((sx * inner, sy * half, z), (-sx, 0, 0), (0, 0, up))
                out += _corner((sx * half, sy * inner, z), (0, -sy, 0), (0, 0, up))
        for sy in (-1, 1):  # the arms of the chute brackets are well above and below these
            out += _corner((half, sy * cfg.ext / 2, z), (0, sy, 0), (0, 0, up))
    for sx in (-1, 1):
        for sy, side in product((-1, 1), (-1, 1)):
            out += _corner((sx * inner, sy * CROSS_BEAM + side * 10, middle), (-sx, 0, 0), (0, side, 0))
        for side in (-1, 1):
            out += _corner((side * 10, sx * inner, beam), (side, 0, 0), (0, -sx, 0))
    return out


BOARD = 120.0  # half the side of the base board

# Casters ---------------------------------------------------------------------------

CORNER, CORNER_PLY = 70.0, 6.0  # side and thickness of the two equal birch plates under each corner
CASTER_AT = 45.0  # swivel axis from both outer sides of the frame: in the pocket between post and beams
CASTER_BOLT, CASTER_TRAIL = 16.0, 18.0  # half the bolt square of the caster, and from its swivel to its axle
CORNER_SCREWS = [p for a in (32.0, 60.0) for p in ((10.0, a), (a, 10.0))]  # into the bottom slots of the two beams


def caster_plate_sketch() -> Face:
    """Either plate of a corner, from the outer corner of the frame. It is mirrored about its diagonal, so all eight are the
    same part and none can be put on the wrong way. The hole in the middle is for a rubber foot in place of the caster."""
    spots = [(CASTER_AT, CASTER_AT), *CORNER_SCREWS, *((CASTER_AT + sx * CASTER_BOLT, CASTER_AT + sy * CASTER_BOLT) for sx, sy in product((-1, 1), (-1, 1)))]
    return (Pos(CORNER / 2, CORNER / 2) * RectangleRounded(CORNER, CORNER, 4) - [Pos(*p) * Circle(2.75) for p in spots]).face()


def _caster(top: float) -> Compound:
    """Swivel caster with a 40 mm wheel under `top`, swivel axis at the origin, trailing along +x: everything of steel
    as one solid, and the wheel. A pedal over the wheel locks both wheel and swivel."""
    b, r, x = CASTER_BOLT, 20.0, CASTER_TRAIL
    steel = Pos(0, 0, top - 2.5) * extrude(RectangleRounded(42, 42, 4), amount=2.5)
    for sx, sy in product((-1, 1), (-1, 1)):
        steel -= cyl(2.75, top - 3, top + 1, sx * b, sy * b)
    steel += cyl(15, top - 9, top - 2.5) + box(-12, x + 10, -12, 12, top - 13, top - 9)
    for side in (-1, 1):
        steel += box(x - 10, x + 10, *sorted((side * 10, side * 12)), r - 6, top - 10)
    axle = Plane(origin=(x, 0, r), z_dir=(0, 1, 0))
    steel += axle * cyl(3, -12, 12)
    steel += box(x, x + 28, -8, 8, top - 13, top - 10.5)
    return module("caster", [part(steel, "caster_frame", "steel"), part(axle * tube(r, 3.2, -8, 8), "caster_wheel", "rubber")])


def _casters(cfg: SorterConfig) -> list:
    """Four corner sandwiches of 2 x 6 mm birch under post and beams, and their casters. Countersunk screws go up through both
    plates into the slots, so no glue holds them. The lower one is countersunk by hand: M5 x 16 is the longest that stays clear
    of the floor of the slot, 5.7 mm deep, and its tip is 2 mm into the T-nut. The bolts of a caster end in locknuts in the
    open pocket of the corner, clear of the profiles, so nothing is drilled or tapped."""
    out, edge, top = [], cfg.frame_half + cfg.ext / 2, cfg.feet - 2 * CORNER_PLY
    sketch, sinks = caster_plate_sketch(), [countersink((x, y, 0), (0, 0, 1), 5, CORNER_PLY + 1) for x, y in CORNER_SCREWS]
    for k in range(4):
        corner = Rot(0, 0, 90 * k) * Pos(-edge, -edge, 0)
        plate = extrude(sketch, amount=CORNER_PLY)  # anew for every corner: a STEP file has one name for all copies of a solid
        out += [part(corner * Pos(0, 0, z) * s, "caster_plate", "ply") for s, z in ((plate, top + CORNER_PLY), (plate - sinks, top))]

        def spot(x, y, z):
            return (corner * Pos(x, y, z)).position

        out.append(_caster(top).moved(corner * Pos(CASTER_AT, CASTER_AT, 0)))
        for x, y in CORNER_SCREWS:
            along = spot(*((0, 1, 0) if x < y else (1, 0, 0))) - spot(0, 0, 0)
            out.append(t_slot_screw(spot(x, y, cfg.feet + cfg.ext / 2), (0, 0, -1), along, cfg.ext / 2 + 2 * CORNER_PLY, "csk"))
        for sx, sy in product((-1, 1), (-1, 1)):
            x, y = CASTER_AT + sx * CASTER_BOLT, CASTER_AT + sy * CASTER_BOLT
            out += [cap_screw(spot(x, y, top - 2.5), (0, 0, 1), 25, 5), washer(spot(x, y, cfg.feet), (0, 0, 1), 5),
                    locknut(spot(x, y, cfg.feet + 1), (0, 0, 1), 5)]
    return out


# Electronics and wires ----------------------------------------------------------------

ELECTRONICS_SCREWS = [(10.0, 30.0), (10.0, 215.0), (60.0, 287.0), (220.0, 287.0), (380.0, 287.0)]  # two in the post, three in the top beam
WIRE_SLOT = (-275.0, -210.0, 22.0, 65.0)  # in the feeder plate: x, y, width and length. A USB-A plug passes


def electronics_plate_sketch() -> Face:
    """Seen from the drum, from the lower corner at the post. One plate for every host and controller of `electronics.py`: holes for
    their boards, slots for the tabs of covers and cradle, and for zip ties round the power supply, the USB hub, the converter and the wires."""
    wide, high = ELECTRONICS
    notch = [(0, 0), (wide, 0), (wide, high), (24, high), (24, high - 54), (0, high - 54)]  # round a corner bracket
    cuts = [Pos(x, y) * Circle(r) for x, y, r in [*((*p, 2.75) for p in ELECTRONICS_SCREWS), *electronics_holes()]]
    cuts.append(Pos(*SWITCH) * Rectangle(*SWITCH_CUT))
    cuts += [c for board in on_the_plate(SorterConfig()) for c in board.cuts]
    return (rounded(polygon(notch), 4, *notch) - [*cuts, *(Pos(x, y) * Rectangle(*TIE) for x, y in TIES)]).face()


def _electronics(cfg: SorterConfig) -> list:
    """The plate hangs inside the frame on the -X side, on the faces of a post and of the top beam, with the cradle of the power
    supply, which every choice of electronics needs. The heads of the screws of cradle and covers stand on its back, in free air."""
    half, low, face = cfg.frame_half, cfg.under_plate - 1 - ELECTRONICS[1], plate_face(cfg)
    plate = extrude(face * electronics_plate_sketch(), amount=-cfg.deck_ply)
    out = [part(plate, "electronics_plate", "ply"), *psu_cradle(cfg).parts()]
    for y, z in ELECTRONICS_SCREWS:
        along = (0, 0, 1) if y < cfg.ext else (0, 1, 0)
        out += t_slot_bolt((-half, y - half - cfg.ext / 2, z + low), (1, 0, 0), along, cfg.ext / 2 + cfg.deck_ply)
    return out


CLIP_BORE, CLIP_WALL, CLIP_GAP = 4.5, 1.6, 2.9  # radius of the bundle, thickness of both arms, and width of the way in
CLIP_TIP, CLIP_LIP = 45.0, 110.0  # degrees at which the outer arm and the lip under it end: they overlap in between
CLIP_AXIS = 13.0 + CLIP_BORE  # from the centre line of the profile to the middle of the bundle


def cable_clip_sketch() -> Face:
    """Section of the clip: x along the face of the profile and y away from it. The outer arm curls past the end of the lip,
    so a wire goes in round a bend, between the two, and no straight pull takes it out."""
    middle, reach = Pos(0, CLIP_AXIS), CLIP_BORE + CLIP_WALL + CLIP_GAP

    def arc(radius: float, start: float, end: float):
        """Part of a ring with round ends."""
        far = [((start + (end - start) * k / 6), 40) for k in range(7)]
        wedge = polygon([(0, 0), *(polar(r, q) for q, r in far)])
        ring = (Circle(radius + CLIP_WALL) - Circle(radius)) & wedge
        for q in (start, end):
            ring += Pos(*polar(radius + CLIP_WALL / 2, q)) * Circle(CLIP_WALL / 2)
        return middle * ring

    shape = arc(CLIP_BORE, -90, CLIP_LIP) + arc(reach, CLIP_TIP, 210) + polygon([(-9.6, 10), (5.5, 10), (5.5, 13), (-9.6, 13)])
    shape -= Pos(0, 10) * Rectangle(3.4, 3.2)
    for s in (-1, 1):  # 1.2 mm thick and free from the base down: 4 % of strain as the barbs go in, 0.35 mm wider than the slot
        shape += polygon([(s * x, y) for x, y in ((1.7, 10.5), (2.9, 10.5), (2.9, 8.0), (3.45, 8.0), (3.45, 7.4), (2.9, 6.0), (1.7, 6.0))])
    return shape.face()


def _cable_clip(centre, toward, along):
    """Clip for a bundle of 9 mm that snaps into a slot of the 2020 profile whose centre line passes `centre`. One outline,
    10 mm long, printed lying on its side: no support, and arms and legs flex along the layers."""
    toward, along = Vector(*toward), Vector(*along)
    plane = Plane(origin=centre, x_dir=toward.cross(along), z_dir=along)
    return part(plane * Pos(0, 0, -5) * extrude(cable_clip_sketch(), amount=10), "cable_clip_2020", "print")


def _cable_clips(cfg: SorterConfig) -> list:
    """Six, all on the profiles: up the post beside the motor of the drum, along the lower beam from the index sensor, and down
    the outside of the chute post, over and under the converter of the servos."""
    half, up = cfg.frame_half, (0, 0, 1)
    return [*(_cable_clip((-half, -half, cfg.base_top + z), (1, 0, 0), up) for z in (150, 250)),
            *(_cable_clip((-half, y, cfg.feet + cfg.ext / 2), up, (0, 1, 0)) for y in (20, -130)),
            *(_cable_clip((half, 0, z), (1, 0, 0), up) for z in (620, 420))]


SADDLE_TAB, SADDLE_SCREW = 3.0, 3.2  # thickness of its foot, and from its middle to the screw
# x and y of the middle of each saddle: the lead of the encoder to the electronics plate, and the 24 V and the signals of the servos to the chute post
SADDLES = [(-120.0, -20.0), (-220.0, -60.0), (-140.0, 100.0), (150.0, 110.0)]
# On top of the plate, x and y of the screw and the direction of the wires, away from the slot. The stands of C2 and C3 are walls: C4 and C3 come
# in at the first, between them and the chute opening, and the way goes on between C2 and the sub-plate. C2 joins at the third, C1 or the cradle there or at the last
DECK_SADDLES = [(125.0, -2.0, 35.0), (55.0, -28.0, 30.0), (-30.0, -95.0, 37.0), (-150.0, -185.0, 25.0)]


def _saddle_screws() -> list[tuple[float, float]]:
    return [(x - SADDLE_SCREW, y) for x, y in SADDLES]


def _cable_saddles(cfg: SorterConfig) -> list:
    """Bought nylon saddles, 15 x 10 x 7 mm, screwed under the feeder plate where no profile runs, and on top of it along the way to the
    wire slot. A zip tie goes through the arch. Screws from above are flush in the plate; those of the saddles on top have their heads below it,
    where nothing slides."""
    body = box(-7.5, 7.5, -5, 5, 0, SADDLE_TAB) + box(1.2, 7.5, -5, 5, 0, 7) - box(2.6, 6.1, -6, 6, 2.2, 5)
    body = Pos(SADDLE_SCREW, 0, 0) * body - cyl(1.6, -1, 8)
    seats = [Plane(origin=(*at, cfg.under_plate), x_dir=(1, 0, 0), z_dir=(0, 0, -1)) for at in _saddle_screws()]
    seats += [Plane(origin=(x, y, cfg.feeder_plate_top), x_dir=(*polar(1, turn), 0), z_dir=(0, 0, 1)) for x, y, turn in DECK_SADDLES]
    out = []
    for i, seat in enumerate(seats):
        out += [part(seat * body, "cable_tie_saddle", "nylon"), *bolted(seat.from_local_coords((0, 0, -cfg.feeder_plate_thickness)), seat.z_dir, 16,
                                                                       grip=cfg.feeder_plate_thickness + SADDLE_TAB, flush=i < len(SADDLES))]
    return out


def wire_routes(cfg: SorterConfig) -> dict[str, tuple[list, tuple]]:
    """Middle lines of the two leads under the feeder plate, for their length and the review sheet, and a colour each: from the
    encoder, and from the controller box to the converter of the servos. Cut them 0.1 m longer."""
    face, hang, a, b = plate_face(cfg), cfg.under_plate - 11, *SADDLES[:2]
    c, d, (x, z), (_, way, last) = *SADDLES[2:], SERVO_BUCK, BOX_WAYS["top"]

    def on_plate(u, v):
        return tuple(face.from_local_coords((u, v, 5)))

    deep = 60  # how far they go into the controller box, and over the converter
    encoder = [(-12, 0, _board_z(cfg) + 1), (-39, 0, _board_z(cfg) + 1), (*a, hang), (*b, hang), on_plate(way, 287), on_plate(way, 274 - deep)]
    servos = [on_plate(last, 274 - deep), on_plate(last, 287), (*c, hang), (*d, hang), (cfg.frame_half + CLIP_AXIS, 0, hang),
              (cfg.frame_half + CLIP_AXIS, 0, 620), (x + 9, cfg.ext / 2 + 8, z + 56), (x + 9, cfg.ext / 2 + 8, z + 56 - deep)]
    return {"encoder": (encoder, (0, 110, 160)), "servos": (servos, (180, 60, 20))}


# Frame -----------------------------------------------------------------------------


def _board_screws(cfg: SorterConfig) -> list:
    """x and y of the four screws that hold the base board, outside the sweep of the wheel."""
    return [(sx * 105, sy * CROSS_BEAM) for sx in (-1, 1) for sy in (-1, 1)]


def _plate_screws(cfg: SorterConfig) -> list:
    """x and y of the eight screws of the feeder plate, two in each top beam: their heads stand 6 mm or more from all that is on it."""
    return [p for a in (-210, 210) for b in (-cfg.frame_half, cfg.frame_half) for p in ((a, b), (b, a))]


FOOT, FOOT_BOLT = 41.0, 32.0  # half the side of the foot of the bottom housing, and x and y of its bolts, between the cross beams
FOOT_PLAY = 4.75  # radius of the holes for them in the base board: 2 mm and more each way for an M5
FOOT_NUT, FOOT_HIGH = 3.5, 7.5  # height of their captured nuts and of the top of the foot over the board


def _foot_bolts() -> list:
    return [(sx * FOOT_BOLT, sy * FOOT_BOLT) for sx in (-1, 1) for sy in (-1, 1)]


SENSOR_BOLTS = [(-17.5, 110.0), (17.5, 110.0)]


def build_frame(cfg: SorterConfig) -> Compound:
    half, e = cfg.frame_half, cfg.ext
    span, under_plate, top_z = 2 * half - e, cfg.under_plate, cfg.feeder_plate_top
    low, high = cfg.feet + e / 2, under_plate - e / 2
    posts, base, top = [], [], []
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * half, sy * half
            posts.append(extrusion((x, y, cfg.feet), "z", under_plate - cfg.feet, "post"))
    posts.append(extrusion((half, 0, low + e / 2), "z", high - low - e, "chute_post"))
    for s in (-1, 1):
        for z, name, beams in ((low, "base_beam", base), (high, "top_beam", top)):
            beams.append(extrusion((-span / 2, s * half, z), "x", span, name))
            beams.append(extrusion((s * half, -span / 2, z), "y", span, name))
        base.append(extrusion((-span / 2, s * CROSS_BEAM, low), "x", span, "base_cross_beam"))
    board = box(-BOARD, BOARD, -BOARD, BOARD, cfg.base_top, cfg.board_top)
    plate = box(-half - 10, half + 32, -half - 10, half + 10, under_plate, top_z)
    hole = cfg.chute_opening / 2
    plate -= box(cfg.chute_x - hole, cfg.chute_x + hole, -hole, hole, under_plate - 1, top_z + 1)
    for x, y in plate_holes(cfg):  # screws of the two chute flanges, heads flush
        plate -= countersink((x, y, top_z), (0, 0, -1), depth=10)
    for x, y, r in plate_bolts(cfg):  # the plywood feeders are screwed on from below
        plate -= cyl(r, under_plate - 1, top_z + 1, x, y)
    for x, y in SHELF_BOLTS:  # shelf of a laptop
        plate -= cyl(2.75, under_plate - 1, top_z + 1, x, y)
    for x, y in _saddle_screws():
        plate -= countersink((x, y, top_z), (0, 0, -1), depth=10)
    for x, y, _ in DECK_SADDLES:
        plate -= cyl(1.6, under_plate - 1, top_z + 1, x, y)
    x, y, wide, long = WIRE_SLOT
    plate -= Pos(x, y, under_plate - 1) * Rot(0, 0, 90) * extrude(SlotOverall(long, wide), amount=top_z - under_plate + 2)
    for x, y in _foot_bolts():
        board -= cyl(FOOT_PLAY, cfg.base_top - 1, cfg.board_top + 1, x, y)
    for x, y in SENSOR_BOLTS:
        board -= cyl(1.6, cfg.base_top - 1, cfg.board_top + 1, x, y)
    screws = []
    for x, y in _board_screws(cfg):
        board -= cyl(2.75, cfg.base_top - 1, cfg.board_top + 1, x, y)
        screws += t_slot_bolt((x, y, low), (0, 0, 1), (1, 0, 0), cfg.board_top - low)
    for x, y in _plate_screws(cfg):
        plate -= cyl(2.75, under_plate - 1, top_z + 1, x, y)
        along = (0, 1, 0) if abs(x) == half else (1, 0, 0)
        # M5 x 16 through 9 mm alone would stand 1.3 mm into the floor of the slot, sunk or not: a second washer keeps it 0.7 mm off
        screws += t_slot_bolt((x, y, high), (0, 0, 1), along, top_z - high, washers=2)

    corners = _corners(cfg)
    frame = group("frame", [
        group("aluminum_frame", [
            group("posts", posts), group("base_beams", base), group("top_beams", top),
            extrusion((0, -span / 2, high), "y", span, "gantry_beam"),
            group("corner_brackets", corners[::3]),
            group("corner_screws", [s for k in (1, 2) for s in corners[k::3]])]),
        group("plywood_panels", [part(board, "base_board", "board"),
                                 part(plate, "feeder_plate", "board"),
                                 group("panel_screws", screws)]),
        group("casters", _casters(cfg)),
        group("electronics", _electronics(cfg)),
        group("cable_clips", _cable_clips(cfg)), group("cable_saddles", _cable_saddles(cfg))])
    RigidJoint("drive", frame, Location((0, 0, 0)))
    RigidJoint("electronics", frame, Location((0, 0, 0)))
    RigidJoint("chute", frame, Location((cfg.chute_x, 0, 0)))
    RigidJoint("feeder", frame, Location((cfg.chute_x, 0, cfg.feeder_plate_top)))
    return frame


# Belt drive ----------------------------------------------------------------------

def motor_axis(cfg: SorterConfig) -> float:
    """x and y of the motor shaft. It can slide along the diagonal towards the drum."""
    return -cfg.motor_offset - cfg.motor_shift / sqrt(2)


def _belt(cfg: SorterConfig, z0: float, z1: float):
    wheel_r = cfg.wheel_teeth / pi + 0.05
    pulley_r = cfg.pulley_teeth / pi + 0.05
    m = motor_axis(cfg)

    def loop(grow):
        big = Circle(wheel_r + grow).edges()
        small = (Pos(m, m) * Circle(pulley_r + grow)).edges()
        return make_hull([*big, *small])

    return Pos(0, 0, z0) * extrude(loop(1.4) - loop(0), amount=z1 - z0)


PLATE, SHIM = 5.0, 3.0  # of the motor bracket, and of the birch between it and the motor
PLAY = 7.0  # between the belt and the underside of the bracket: M5 x 50 screws then end 0.1 mm over the floor of the slot


def bracket_z(cfg: SorterConfig) -> tuple[float, float]:
    """Underside of the motor plate, and face of the motor."""
    z = cfg.belt_z[1] + PLAY
    return z, z + PLATE + SHIM


# The motor is turned by 45 deg, so that two sides of its bolt square run along the belt axis: the four slots and the
# one of the shaft lie beside each other. (u outwards along the belt axis, v towards the tensioner)
MOTOR_BOLTS = NEMA17_BOLTS


def motor_shim_sketch() -> Face:
    """Laser-cut 3 mm spacer in the plan of the motor, with which it slides. It holds the 2 mm boss of the motor
    face, so the printed plate under it is flat, and keeps the heat of the motor off the print."""
    shape = RectangleRounded(42, 42, 3) - Circle(11.2)
    for u, v in MOTOR_BOLTS:
        shape -= Pos(u, v) * Circle(1.7)
    return shape.face()


# Where the legs of the motor bracket begin and end, from the drum axis: on the beam at x = -frame_half and on the
# one at y = -frame_half. The first leaves room for the key of the tensioner.
LEGS = ((262.0, 204.0), (284.0, 204.0))
PLATE_EDGE = 214.0  # inner sides of the motor plate, 4 mm clear of the washers on the screws of the motor
# Belt guard, one with the plate: a nose of the plate over the belt, and a skirt on either side of it that bends into the rib
GUARD_CLEAR = 305.5  # radius at which it begins: the bottom ring turns at 300 mm
GUARD_WALL, GUARD_SIDE = 4.2, 24.0  # thickness of a skirt, and from the belt axis to its inner side
BEND, BEND_IN = 40.0, 50.0  # outer and inner radius of the bend, in which the wall grows from a skirt to a rib
TIP, TIP_IN = 2.2, 1.6  # radii of the free edges of a skirt
RIB, ROOT = 6.0, 2.5  # thickness of the ribs under the plate, and radius of the fillets at their roots
KNEE = 292.0, 25.0  # where the level underside of skirt and rib turns down to the foot of the leg, and the radius there

# Belt tensioner. The screw runs parallel to the belt axis but 22 mm beside it, so that a straight
# key passes the corner post.
SCREW_SIDE, SCREW_DROP = 23.0, 10.0  # beside the belt axis, and below the motor plate
SCREW_LENGTH = 50
SLIDE_WEB = 7.0  # of the yoke, between the motor plate and the heads of the two outer motor bolts
HEAD_SEAT = 429.0  # from the drum axis, on the outer face of the boss


def tensioner_axis(cfg: SorterConfig) -> Plane:
    """Seat of the washer under the screw head; z points outwards, along the belt axis."""
    c = sqrt(0.5)
    u, v = HEAD_SEAT, SCREW_SIDE
    return Plane(origin=(-(u + v) * c, -(u - v) * c, bracket_z(cfg)[0] - SCREW_DROP),
                 x_dir=(0, 0, 1), z_dir=(-c, -c, 0))


def beside(u0: float, u1: float, v0: float, v1: float, z0: float, z1: float):
    """Box square to the belt axis: u outwards from the drum axis, v towards the tensioner."""
    return box(u0, u1, -v1, -v0, z0, z1).rotate(Axis.Z, -135)


def _belt_slot(cfg: SorterConfig, width: float, z0: float, z1: float, u: float = 0.0, v: float = 0.0):
    """Slot along the belt axis, long enough for the travel of the motor both ways, from its middle."""
    slot = Pos(cfg.motor_offset * sqrt(2) + u, -v, z0) * extrude(SlotCenterToCenter(2 * cfg.belt_slot_travel, width), amount=z1 - z0)
    return slot.rotate(Axis.Z, -135)


def _rim(v: float) -> tuple[float, float]:
    """x and y on the arc of the nose, beside the belt axis."""
    return _plan(sqrt(GUARD_CLEAR**2 - v**2), v)


def _bracket_plan(outer: float) -> tuple[Face, Face]:
    """Outline of the motor plate with its nose, and of the hollow under it. What the hollow leaves are two walls, a skirt that
    bends into a rib each, with the same outer side as the plate."""
    wide, front = GUARD_SIDE + GUARD_WALL, GUARD_CLEAR - 6

    def shape(v: float, edge: float, far: float, radius: float) -> Face:  # sides at v beside the belt axis, and at x or y = -edge
        x, y = bend = -edge - v * sqrt(2), -edge  # where the two meet
        face = polygon([(-far, -far), (-far, y), bend, _plan(front, v), _plan(front, -v), (y, x), (y, -far)])
        return rounded(face, radius, bend, (y, x))

    plate = (shape(wide, PLATE_EDGE, outer, BEND) - Circle(GUARD_CLEAR)).face()
    return rounded(plate, TIP, _rim(wide), _rim(-wide)), shape(GUARD_SIDE, PLATE_EDGE + RIB, outer + 1, BEND_IN)


def _motor_bracket(cfg: SorterConfig):
    """Printed corner bracket standing on two base beams. The motor stands on its plate, over a birch shim.

    Four slots let it slide along the belt, and the hub of the pulley turns in a fifth. The plate is flat and
    lies on the print bed. Ribs under it run down to the foot of both legs, clear of belt, pulley and
    screws. The four screws go down through the whole height of the legs, so that they press its layers together.
    A nose of the plate and two skirts under it keep fingers and bricks off the belt between the bottom ring and the pulley.
    Each skirt bends into a rib, flush with the edge of the plate: one wall from the nose to the leg. No wall under 4 mm."""
    inner, outer = cfg.frame_half - cfg.ext / 2, cfg.frame_half + cfg.ext / 2
    low, foot = bracket_z(cfg)[0], cfg.base_top
    top = low + PLATE
    plate, hollow = _bracket_plan(outer)
    body = Pos(0, 0, foot) * extrude(plate, amount=top - foot) - Pos(0, 0, foot - 1) * extrude(hollow, amount=low + 1 - foot)
    # Underside of either wall, drawn as (x, height): level round the bend, where it could not be square to the wall
    # otherwise, and only then down to the foot of the leg
    knee, edge = (-KNEE[0], cfg.belt_z[0] - 10), PLATE_EDGE + RIB
    under = polygon([(-inner, foot), knee, (-150, knee[1]), (-150, foot - 5), (-inner, foot - 5)])
    under = Plane.XZ.offset(150) * extrude(rounded(under, KNEE[1], knee), amount=edge + ROOT - 150)
    # fillets where a wall meets the leg, up to the print bed: beside the plate as well
    cove = box(-inner - 1, ROOT - inner, -edge - ROOT, ROOT - PLATE_EDGE, foot, top) - under
    for y in (-edge - ROOT, ROOT - PLATE_EDGE):
        cove -= cyl(ROOT, 0, top + 1, ROOT - inner, y)
    other = Plane(origin=(0, 0, 0), z_dir=(1, -1, 0))  # either wall is the mirror image of the other
    body = body - [under, under.mirror(other)] + [cove, cove.mirror(other)]
    body += box(-outer, -inner, -LEGS[0][0], -LEGS[0][1], foot, top)
    body += box(-LEGS[1][0], -LEGS[1][1], -outer, -inner, foot, top)
    # boss of the tensioner: hangs from the plate and grows into the first leg
    boss = beside(HEAD_SEAT - 11.5, HEAD_SEAT, SCREW_SIDE - 9, 60, low - SCREW_DROP - 10, low + 1)
    boss += beside(HEAD_SEAT - 25, HEAD_SEAT, SCREW_SIDE + 14, 60, low - SCREW_DROP - 10, low + 1)  # the yoke ends 4 mm before this
    body += boss & box(-outer, 0, -outer, 0, 0, top)

    body -= box(-outer - 1, -inner + 0.2, -outer - 1, -inner + 0.2, 0, top + 1)  # corner post
    body -= _belt_slot(cfg, 17, low - 1, top + 1)
    for u, v in MOTOR_BOLTS:
        body -= _belt_slot(cfg, 3.4, low - 1, top + 1, u, v)
    body += box(*EAR, -PLATE_EDGE - 1, 12 - PLATE_EDGE, low, top)
    body -= Pos((EAR[0] + EAR[1]) / 2, 5.5 - PLATE_EDGE, low - 1) * extrude(Rectangle(*TIE), amount=PLATE + 2)
    for x, y in _foot_screws(cfg):
        body -= cyl(2.75, foot - 1, top + 1, x, y)
    body -= tensioner_axis(cfg) * cyl(2.75, -20, 1)
    body = _soften_bracket(cfg, body.solids()[0])
    body -= box(-inner, -inner + 3, -LEGS[0][0] - 1, -LEGS[0][0] + 8, low - 3, low)  # the yoke slides past this end of the fillet
    return part(body, "motor_bracket", "print")


def _soften_bracket(cfg: SorterConfig, body):
    """Fillets where legs and ribs meet the plate, round free corners, and an eased edge on the
    print bed, which is the face the motor stands on."""
    inner, outer, low = cfg.frame_half - cfg.ext / 2, cfg.frame_half + cfg.ext / 2, bracket_z(cfg)[0]
    (a0, a1), (b0, b1) = LEGS
    body = body.fillet(2.5, upright(body, (-outer, -a1), (-inner, -a1), (-b1, -outer), (-b1, -inner), (-b0, -outer)))

    def root(e) -> bool:
        """An edge under the plate, along the inner side of a leg, of a rib or of a skirt, or an arc between them."""
        x, y = -e.center().X, -e.center().Y
        if abs(e.center().Z - low) > 1e-3 or e.bounding_box().size.Z > 1e-3 or max(x, y) > inner + 0.01:
            return False
        if e.geom_type == GeomType.CIRCLE:
            return min(abs(e.radius - r) for r in (ROOT, BEND_IN)) < 1e-3
        return abs(abs(x - y) - GUARD_SIDE * sqrt(2)) < 1e-3 or any(abs(v - s) < 1e-3 for v, s in ((x, inner), (y, inner), (x, PLATE_EDGE + RIB), (y, PLATE_EDGE + RIB)))

    body = body.fillet(2, body.edges().filter_by(root))
    corners = [_rim(v) for v in (-GUARD_SIDE, GUARD_SIDE)]  # of the skirts: only now, because the fillets run out between them
    body = body.fillet(TIP_IN, [e for e in body.edges().filter_by(Axis.Z) if min(hypot(e.center().X - x, e.center().Y - y) for x, y in corners) < 1e-3])
    return ease(body.solids()[0], body.faces().filter_by(Axis.Z).sort_by(Axis.Z)[-1])


EAR = (-304.0, -290.0)  # x of the ear for a zip tie round the lead of the motor, on the edge of the plate


def _foot_screws(cfg: SorterConfig):
    """Two on each base beam, at both ends of the leg."""
    a, b = LEGS
    return [(-cfg.frame_half, -y) for y in (a[0] - 10, a[1] + 10)] + [(-x, -cfg.frame_half) for x in (b[0] - 10, b[1] + 10)]


def _tensioner(cfg: SorterConfig) -> list:
    """Screw that pulls the motor away from the drum. Its head bears on the boss of the bracket; its nut and washer sit in a
    yoke under the plate. Both outer motor bolts go through the 7 mm web of that yoke, on either side of the pulley, so it
    cannot turn; two gussets carry the pull from the block of the nut into the web. No wall under 5 mm, for PETG that
    stays warm. Drawn where `motor_shift` puts the motor."""
    axis, low, c = tensioner_axis(cfg), bracket_z(cfg)[0], sqrt(0.5)
    u, v, z = cfg.motor_offset * sqrt(2), SCREW_SIDE, low - SCREW_DROP
    seat, back, near, deep = 402.0, 391.4, v - 10.2, low - 22.3  # seat of the washer; inner side, side and foot of the block
    web, face, far = low - SLIDE_WEB, seat + 6, v + 10.2
    slide = beside(u + 7.5, back + 7, -v, far, web, low) + beside(back, face, near, far, deep, low)
    slide = slide.solids()[0]
    slide = slide.fillet(3, upright(slide, *(_plan(*p) for p in ((u + 7.5, -v), (back + 7, -v), (u + 7.5, far), (face, near), (face, far)))))
    across = Plane(origin=(*_plan(back, 0), 0), x_dir=(-c, c, 0), z_dir=(c, c, 0))  # drawn as (v, z), seen from outside
    slide += prism([(near + 1, web + 1), (near + 1, deep), (near, deep), (near - 15, web), (near - 15, web + 1)], across, -7)
    beam = Plane(origin=(*_plan(0, far), 0), x_dir=(-c, -c, 0), z_dir=(c, -c, 0))  # as (u, z)
    slide += prism([(back + 1, web + 1), (back + 1, deep), (back, deep), (u + 9.5, web), (u + 9.5, web + 1)], beam, 5)
    slide = ease(slide.solids()[0], slide.faces().filter_by(Axis.Z).sort_by(Axis.Z)[-1])  # printed on its sliding face
    slide -= cyl(10, low - 30, low + 1, *_plan(u, 0)) + axis * cyl(2.75, 370 - HEAD_SEAT, 0)  # pulley, and the end of the screw
    at = Vector(*_plan(seat, v), z)
    stem = Axis(at, (c, c, 0))  # flats to the sides, so that the nut drops in from above
    # the pockets of washer and nut end in a 45 deg V below them: it is printed upside down, and needs no support there
    for half, drop, long in ((5.2, 2.0, 1.2), (4.15, 2.4, 5.3)):
        slide -= prism([(-half, 30), (-half, -drop), (0, -drop - half), (half, -drop), (half, 30)],
                       Plane(origin=at, x_dir=(-c, c, 0), z_dir=(c, c, 0)), long)
    for du, side in SLIDE_BOLTS:
        slide -= cyl(1.7, web - 1, low + 1, *_plan(u + du, side))
    shift = Location((-cfg.motor_shift * c, -cfg.motor_shift * c, 0))
    held = nut(at + Vector(c, c, 0), (c, c, 0), 5).rotate(stem, 90)
    return [part(slide.moved(shift), "tensioner_slide", "print"), *bolted(axis.origin, (c, c, 0), SCREW_LENGTH, 5),
            washer(at, (c, c, 0), 5).moved(shift), part(held.moved(shift), "m5_nut", "steel", ("m5_nut",))]


SLIDE_BOLTS = [p for p in MOTOR_BOLTS if p[0] > 0]


def _plan(u: float, v: float) -> tuple[float, float]:
    """x and y of a place beside the belt axis."""
    return -(u + v) * sqrt(0.5), -(u - v) * sqrt(0.5)


def _motor(cfg: SorterConfig) -> list:
    """NEMA 17, shaft down, on its shim, and the four M3 screws that clamp it in the slots from below, each on a wide
    washer: they end 3.2 or 4.2 mm deep in its face. The outer two also go through the yoke of the tensioner."""
    m, (low, face) = motor_axis(cfg), bracket_z(cfg)
    here = Plane(origin=(m, m, face), x_dir=(-sqrt(0.5), -sqrt(0.5), 0), z_dir=(0, 0, -1))
    shim = Pos(m, m, face - SHIM) * Rot(0, 0, 45) * extrude(motor_shim_sketch(), amount=SHIM)
    bolts, high = [], WASHER["penny"][3][1]
    for u, v in MOTOR_BOLTS:
        web = SLIDE_WEB if u > 0 else 0
        x, y = _plan(-m * sqrt(2) + u, v)
        bolts += [washer((x, y, low - web), (0, 0, -1), 3, "penny"),
                  cap_screw((x, y, low - web - high), (0, 0, 1), 20 if web else 12)]
    return [part(here * nema17(), "drum_nema17", "motor"), part(shim, "motor_shim", "ply"), group("motor_bolts", bolts)]


# Shaft head ------------------------------------------------------------------------

def head_seat(cfg: SorterConfig) -> float:
    """Height of the round register on which the sensor holder sits: the one face that fixes the
    distance from the sensor to the magnet."""
    return bearing_z(cfg) + cfg.bearing_width + 9


REGISTER, LIFT = 26.0, 2.0  # radius and depth of the register
SHOULDER = 20.5  # radius of the opening over the bearing
HOLDER_SCREWS = [(sx * 30.5, sy * 14) for sx in (-1, 1) for sy in (-1, 1)]
BOARD_SCREWS = [(8.75, 8.75), (-8.75, -8.75)]
HOUSING = (39.0, 36.0)  # half its length and width
EAR_SCREW, EAR_END = 39.5, 50.0  # y of the screw into the gantry beam, and of the end of its column
HOLDER_HEAD = 1.5  # how far the heads of the holder screws are sunk into the underside


def _housing_low(cfg: SorterConfig) -> float:
    return bearing_z(cfg) - 2.0


def bearing_shim_sketch() -> Face:
    """Laser-cut 3 mm spacer between one column of the bearing housing and the gantry beam, like the one of the motor. It is the
    place to correct the height of the bearing, with paper or a second one. There are two, one on each column: between them the screws
    of the AS5600 board pass under the beam as the holder is lifted off."""
    return (Pos(0, EAR_END - 11) * RectangleRounded(24, 22, 3) - Pos(0, EAR_SCREW) * Circle(2.75)).face()


CHIP_POCKET = 5.5  # radius of the hole for the chip, into which the magnet stands from below


def _board_z(cfg: SorterConfig) -> float:
    """Underside of the sensor board, which is the flat top of its holder."""
    return magnet_top(cfg) + cfg.magnet_gap + 1.5


def _bearing_housing(cfg: SorterConfig):
    """C-shaped: a slab that holds the bearing from above, and two pillars up to the gantry beam. The
    window between them lets the sensor be reached. It is printed as it hangs, slab on the bed, and
    nothing in it faces down more than 45 deg: the bearing stops against a cone, and the four screws of the sensor
    come from below into countersinks. The two that hold it go up through the whole height of the pillars and through
    the birch shim, so that they press the layers together. No wall under 5 mm."""
    zb, seat, high = bearing_z(cfg), head_seat(cfg), cfg.under_plate - cfg.ext - SHIM
    (a, b), low, sill = HOUSING, _housing_low(cfg), seat + LIFT
    body = Pos(0, 0, low) * extrude(RectangleRounded(2 * a, 2 * b, 3), amount=high - low)
    window = box(-a - 1, a + 1, -29, 29, sill, high + 1)
    body -= window.fillet(3, window.edges().filter_by(Axis.X).group_by(Axis.Z)[0])
    for s in (-1, 1):  # columns of the full height, so that they grow straight from the bed
        column = Pos(0, s * (EAR_END - 11), low) * extrude(RectangleRounded(24, 22, 3), amount=high - low)
        body += column - box(-20, 20, -29, 29, low - 1, high + 1)
    body = ease(body.solids()[0], bed(body))
    for s in (-1, 1):
        body -= cyl(2.75, low - 1, high + 1, 0, s * EAR_SCREW)
    r, top = cfg.bearing_od / 2 + BEARING_FIT, zb + cfg.bearing_width
    body -= cyl(r, zb - 3, top) + cyl(SHOULDER, zb, seat + 1) + cyl(REGISTER, seat, sill + 1)
    body -= Pos(0, 0, top) * Cone(r, SHOULDER, r - SHOULDER, align=(MID, MID, MIN))
    for x, y in HOLDER_SCREWS:
        body -= screw_bore((x, y, low + HOLDER_HEAD), (0, 0, 1), 3)
    return part(body, "bearing_housing", "print")


def _sensor_head(cfg: SorterConfig) -> list:
    """AS5600 board, chip down, in a holder that centres itself on the bearing housing. A round
    spigot fixes x and y, the seat fixes the height, so nothing needs measuring. The sensor reads
    the absolute drum angle at power-on and 0.09 deg steps while turning. But for the pocket of the chip the roof
    is closed, and 3 mm thick. The nuts of the holder are captive in it, 0.2 mm under its top. The board is held by two M3 screws
    from below, flush with the ceiling of the hollow, with washer and nut on top: under it there is no height for a nut."""
    seat, board = head_seat(cfg), _board_z(cfg)
    chip, sill = magnet_top(cfg) + cfg.magnet_gap, seat + LIFT
    # Printed upside down on its flat top. The hollow under it follows the cone of the magnet cap, 1 mm off
    holder = Pos(0, 0, sill) * extrude(RectangleRounded(75, 51, 3), amount=board - sill)
    holder += Pos(38, 0, board - 5) * extrude(RectangleRounded(18, 14, 2), amount=5)  # ear for a zip tie round the lead
    holder = ease(holder.solids()[0], bed(holder, Axis((0, 0, 0), (0, 0, -1)))) + cyl(REGISTER - 0.15, seat, sill + 1)
    holder -= Pos(42, 0, board - 6) * extrude(Rectangle(*TIE[::-1]), amount=7)
    ceiling, wide = magnet_top(cfg) - MAGNET_PROUD + 1, SHOULDER
    slope = Pos(0, 0, ceiling - (wide - CAP_BOSS - 1)) * Cone(wide, CAP_BOSS + 1, wide - CAP_BOSS - 1, align=(MID, MID, MIN))
    holder -= slope + cyl(wide, seat - 9, ceiling - (wide - CAP_BOSS - 1)) + cyl(CHIP_POCKET, seat, board + 1)
    hardware, beam = [], cfg.under_plate - cfg.ext / 2
    for x, y in HOLDER_SCREWS:  # up through the housing. Each nut rests on a 45 deg hexagonal cone, which prints without support
        level = board - 2.6
        holder -= cyl(1.6, seat, board + 1, x, y) + nut_pocket((x, y, level), (0, 0, 1), 4)
        holder -= Pos(x, y, level) * extrude(RegularPolygon(2.8, 6, major_radius=False), amount=-1.25, taper=45)
        hardware.append(csk_screw((x, y, _housing_low(cfg) + HOLDER_HEAD), (0, 0, 1), 35))  # as for the servos: it ends in free air beside the beam
        hardware.append(nut((x, y, level), (0, 0, 1)))
    pcb = box(-11.5, 11.5, -11.5, 11.5, board, board + 1.6)
    for x, y in BOARD_SCREWS:
        holder -= screw_bore((x, y, ceiling), (0, 0, 1), 3, 12)
        pcb -= cyl(1.6, board - 1, board + 2, x, y)
        hardware += bolted((x, y, ceiling), (0, 0, 1), 10, grip=board + 1.6 - ceiling, flush=True)  # lifted off, they pass 1.5 mm under the beam, between both shims
    return [
        module("as5600_module", [part(pcb, "as5600_pcb", "pcb"),
                                 part(box(-2.5, 2.5, -2, 2, chip, board), "as5600_chip", "chip")]),
        part(holder, "as5600_holder", "print"),
        group("head_screws", [*hardware, *(
            s for side in (-1, 1) for s in t_slot_bolt((0, side * EAR_SCREW, beam), (0, 0, -1), (0, 1, 0), beam - _housing_low(cfg), "cap"))])]


def _index_sensor(cfg: SorterConfig):
    """Slotted optical switch on the base board, held by two ears. The flag of the drive wheel passes
    through the middle of its 4 mm slot."""
    z, r = cfg.wheel_z + 1, cfg.index_flag_radius
    body = box(-12.5, 12.5, 102.5, r + 9, cfg.board_top, z + 7)
    body -= box(-13, 13, 102, r + 3, z - 2, z + 2)
    body += box(-22, 22, 104, 116, cfg.board_top, cfg.board_top + 3)
    for x, y in SENSOR_BOLTS:
        body -= cyl(1.6, cfg.board_top - 1, cfg.board_top + 4, x, y)
    return part(body, "index_sensor", "chip")


def _base_bolts(cfg: SorterConfig) -> list:
    """Bolts through the base board: the housing of the bottom bearings, from below, and the index sensor."""
    down, top, under = (0, 0, -1), cfg.board_top, cfg.base_top
    out = []
    wide = WASHER["penny"][5][1]
    for x, y in _foot_bolts():  # a key reaches them with the drum in place, and wide washers cover the large holes
        out += [button_screw((x, y, under - wide), (0, 0, 1), 16), washer((x, y, under), down, 5, "penny"), nut((x, y, top + FOOT_NUT), (0, 0, 1), 5)]
    for x, y in SENSOR_BOLTS:
        grip = top + 3 - under
        out += bolted((x, y, top + 3), down, screw_length(grip, washers=2), grip=grip)
    return out


def bearing_6807(cfg: SorterConfig, z: float):
    r, bore, high = cfg.bearing_od / 2, cfg.bearing_id / 2, cfg.bearing_width
    ring = tube(r, bore, z, z + high).solids()[0]
    ring = ring.chamfer(RACE_CHAMFER, None, [e for e in ring.edges().filter_by(GeomType.CIRCLE) if abs(e.radius - bore) < 1e-6])
    return part(ring, "bearing_6807", "steel")


WASHER_HIGH = 4.0  # of either race of the thrust bearing


def bearing_51107(cfg: SorterConfig):
    """Thrust bearing on the base board: the lower race stands still and has a wider bore, the upper one turns with the drum."""
    low, high, r, bore = cfg.board_top, thrust_z(cfg), cfg.thrust_od / 2, cfg.bearing_id / 2
    return part(tube(r, bore + 1, low, low + WASHER_HIGH) + tube(r - 1.5, bore + 2, low + WASHER_HIGH, high - WASHER_HIGH)
                + tube(r, bore, high - WASHER_HIGH, high), "bearing_51107", "steel")


HOUSING_WALL = 4.0  # least wall of the bottom housing, round either bearing


def _bottom_bearing_housing(cfg: SorterConfig):
    """Holds both bottom bearings on one axis. It is open below, so the thrust bearing lies on the base board itself, and its foot is
    bolted down only after the drum has centred it: the large holes in the board let it move 2 mm each way. Over the lower
    race the bore is wider, clear of the turning one, and goes in at 45 deg to the seat of the 6807. That one hangs on its inner ring:
    it takes the pull of the belt and no weight. Outside, a cone follows the roof of the hollow in the wheel. Printed as it stands."""
    low, z6807, top = cfg.board_top, bottom_bearing_z(cfg), thrust_z(cfg)
    lower, seat = cfg.thrust_od / 2 + BEARING_FIT, cfg.bearing_od / 2 + BEARING_FIT
    clear, high = cfg.thrust_od / 2 + 0.5, z6807 + cfg.bearing_width - 1
    outer, neck = clear + HOUSING_WALL + 0.1, seat + HOUSING_WALL
    foot = Pos(0, 0, low) * extrude(RectangleRounded(2 * FOOT, 2 * FOOT, 6), amount=FOOT_HIGH)
    foot = ease(foot.solids()[0], bed(foot.solids()[0]))
    bend = high - (outer - neck)
    body = foot + cyl(outer, low + 1, bend) + Pos(0, 0, bend) * Cone(outer, neck, high - bend, align=(MID, MID, MIN))
    start = top + 0.25  # of the cone inside: 0.75 mm over the edge of the turning race
    body -= cyl(lower, low - 1, low + WASHER_HIGH) + cyl(clear, low + WASHER_HIGH, start) + cyl(seat, start, high + 1)
    body -= Pos(0, 0, start) * Cone(clear, seat, clear - seat, align=(MID, MID, MIN))
    for x, y in _foot_bolts():
        body -= cyl(2.75, low - 1, low + FOOT_HIGH + 1, x, y) + nut_pocket((x, y, low + FOOT_NUT), (0, 0, 1), 10, 5)
    return part(body, "bottom_bearing_housing", "print")


def build_drive(cfg: SorterConfig) -> Compound:
    """Stationary half of the drive; its revolute joint carries the drum."""
    zw, m = cfg.wheel_z, motor_axis(cfg)
    (belt_low, belt_top), pulley_r = cfg.belt_z, cfg.pulley_teeth / pi
    pulley = (cyl(8, belt_low - 2, belt_low - 0.6, m, m) + cyl(pulley_r, belt_low - 0.6, belt_top + 0.6, m, m)
              + cyl(8, belt_top + 0.6, belt_top + 8, m, m) - cyl(2.52, zw, belt_top + 9, m, m))
    foot = cfg.feet + cfg.ext / 2
    drive = group("shaft_and_drive", [
        *_motor(cfg),
        _motor_bracket(cfg),
        group("bracket_screws", [
            s for x, y in _foot_screws(cfg)
            for s in t_slot_bolt((x, y, foot), (0, 0, 1), (0, 1, 0) if x < y else (1, 0, 0), bracket_z(cfg)[0] + PLATE - foot, "cap")]),
        group("belt_tensioner", _tensioner(cfg)),
        part(pulley, "pulley_20t", "aluminium"),
        part(_belt(cfg, belt_low, belt_top), "gt2_belt", "belt"),
        group("bottom_bearings", [bearing_51107(cfg), bearing_6807(cfg, bottom_bearing_z(cfg)), _bottom_bearing_housing(cfg)]),
        group("base_bolts", _base_bolts(cfg)),
        bearing_6807(cfg, bearing_z(cfg)),
        _bearing_housing(cfg),
        *(part(Pos(0, 0, cfg.under_plate - cfg.ext - SHIM) * Rot(0, 0, turn) * extrude(bearing_shim_sketch(), amount=SHIM), "bearing_shim", "ply")
          for turn in (0, 180)),
        *_sensor_head(cfg),
        _index_sensor(cfg),
    ])
    RigidJoint("mount", drive, Location((0, 0, 0)))
    RevoluteJoint("drum_axis", drive, axis=Axis.Z, angular_range=(-360, 360))
    return drive
