"""Stationary 2020 frame, shaft head and belt drive."""

from math import pi, sqrt

from build123d import (
    Axis, Circle, Compound, Cone, Face, GeomType, Location, Plane, Pos, RectangleRounded, RegularPolygon, RevoluteJoint, RigidJoint, Rot,
    SlotCenterToCenter, Vector, extrude, make_hull,
)

from .core import (
    MID, MIN, WASHER, bed, bolted, box, cap_screw, countersink, csk_screw, cyl, ease, extrusion, group, nut, nut_pocket,
    part, prism, screw_bore, screw_length, t_slot_screw, tube, upright, washer,
)
from .chute import plate_holes
from .drum import BEARING_FIT, CAP_BOSS, MAGNET_PROUD, SUSAN_SPLIT, bearing_z, magnet_top
from .feeder import plate_bolts
from .panels import NEMA17_BOLTS, nema17
from .params import SorterConfig

BRACKET_LEG, BRACKET_WIDTH, BRACKET_HOLE = 25.0, 16.0, 14.0  # hole: from the inner corner


def _corner(at, a, b) -> list:
    """Aluminium corner bracket in the corner `at` between two 2020 profiles, with its two M5 screws
    and T-nuts. Its legs lie along `a` and `b`; each is screwed down along the other."""
    a, b = Vector(*a), Vector(*b)
    plane, n, w = Plane(origin=at, x_dir=a, z_dir=a.cross(b)), BRACKET_LEG, BRACKET_WIDTH / 2
    body = prism([(0, 0), (n, 0), (n, 3), (3, 3), (3, n), (0, n)], Plane.XY, w, both=True)
    for z in (-w, w - 2):  # the two webs leave 12 mm for the heads and the key
        body += prism([(0, 0), (n, 0), (n, 3), (3, n), (0, n)], Plane.XY.offset(z), 2)
    screws = []
    for one, other in ((a, b), (b, a)):
        body -= Plane(origin=(BRACKET_HOLE, -1, 0) if one is a else (-1, BRACKET_HOLE, 0),
                      z_dir=(0, 1, 0) if one is a else (1, 0, 0)) * cyl(2.7, 0, 6)
        centre = Vector(*at) + one * BRACKET_HOLE - other * 10
        screws.append(t_slot_screw(centre, other, one, 13))
    return [part(plane * body, "corner_bracket", "aluminium"), *screws]


def _corners(cfg: SorterConfig) -> list:
    """All 24 brackets: two at either end of every outer beam, and one at either end of the cross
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
        # the side away from the arms of the chute brackets
        out += _corner((half, -cfg.ext / 2, z), (0, -1, 0), (0, 0, up))
    for sx in (-1, 1):
        for sy in (-1, 1):
            out += _corner((sx * inner, sy * (CROSS_BEAM + 10), middle), (-sx, 0, 0), (0, sy, 0))
        out += _corner((10, sx * inner, beam), (1, 0, 0), (0, -sx, 0))
    return out


CROSS_BEAM = 70.0  # y of the two beams under the base board
BOARD = 120.0  # half the side of the base board
FOOT_SEAT = 5.5  # of the screw head inside the rubber foot, above the floor


def _board_screws(cfg: SorterConfig) -> list:
    """x and y of the four screws that hold the base board, outside the sweep of the turntable."""
    return [(sx * 105, sy * CROSS_BEAM) for sx in (-1, 1) for sy in (-1, 1)]


def _plate_screws(cfg: SorterConfig) -> list:
    """x and y of the eight screws of the feeder plate, two in each top beam."""
    return [p for a in (-200, 200) for b in (-cfg.frame_half, cfg.frame_half) for p in ((a, b), (b, a))]


def _susan_bolts() -> list:
    """x and y of the four bolts of the lower turntable ring; their nuts pass between the cross beams."""
    return [(sx * 56, sy * 40) for sx in (-1, 1) for sy in (-1, 1)]


SENSOR_BOLTS = [(-17.5, 110.0), (17.5, 110.0)]


def build_frame(cfg: SorterConfig) -> Compound:
    half, e = cfg.frame_half, cfg.ext
    span, under_plate, top_z = 2 * half - e, cfg.under_plate, cfg.feeder_plate_top
    low, high = cfg.feet + e / 2, under_plate - e / 2
    posts, feet, base, top = [], [], [], []
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * half, sy * half
            posts.append(extrusion((x, y, cfg.feet), "z", under_plate - cfg.feet, "post", bores=(0,)))
            foot = cyl(14, 0, cfg.feet, x, y) - cyl(5.5, -1, FOOT_SEAT, x, y) - cyl(2.7, 0, 11, x, y)
            feet.append(part(foot, "foot", "rubber"))
            feet.append(cap_screw((x, y, FOOT_SEAT), (0, 0, 1), 20, 5))
    posts.append(extrusion((half, 0, low + e / 2), "z", high - low - e, "chute_post"))
    for s in (-1, 1):
        for z, name, beams in ((low, "base_beam", base), (high, "top_beam", top)):
            beams.append(extrusion((-span / 2, s * half, z), "x", span, name))
            beams.append(extrusion((s * half, -span / 2, z), "y", span, name))
        base.append(extrusion((-span / 2, s * CROSS_BEAM, low), "x", span, "base_cross_beam"))
    board = box(-BOARD, BOARD, -BOARD, BOARD, cfg.base_top, cfg.turntable_z)
    plate = box(-half - 10, half + 32, -half - 10, half + 10, under_plate, top_z)
    hole = cfg.chute_outer / 2 + 0.5
    plate -= box(cfg.chute_x - hole, cfg.chute_x + hole, -hole, hole, under_plate - 1, top_z + 1)
    for x, y in plate_holes(cfg):  # screws of the two chute flanges, heads flush
        plate -= countersink((x, y, top_z), (0, 0, -1), depth=10)
    for x, y, r in plate_bolts(cfg):  # the plywood feeders are screwed on from below
        plate -= cyl(r, under_plate - 1, top_z + 1, x, y)
    for x, y in _susan_bolts():
        board -= cyl(2.7, cfg.base_top - 1, cfg.turntable_z + 1, x, y)
    for x, y in SENSOR_BOLTS:
        board -= cyl(1.6, cfg.base_top - 1, cfg.turntable_z + 1, x, y)
    screws = []
    for x, y in _board_screws(cfg):
        board -= countersink((x, y, cfg.turntable_z), (0, 0, -1), 5, 7)
        screws.append(t_slot_screw((x, y, low), (0, 0, 1), (1, 0, 0), cfg.turntable_z - low, "csk"))
    for x, y in _plate_screws(cfg):
        plate -= countersink((x, y, top_z), (0, 0, -1), 5, 10)
        along = (0, 1, 0) if abs(x) == half else (1, 0, 0)
        screws.append(t_slot_screw((x, y, high), (0, 0, 1), along, top_z - high, "csk"))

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
        group("feet", feet)])
    RigidJoint("drive", frame, Location((0, 0, 0)))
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
PLAY = 6.0  # between the belt and the underside of the bracket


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
RING_CLEAR = 311.0  # its inner corner is cut off this far from the axis: the bottom ring turns at 300 mm
RIB, ROOT = 8.0, 2.5  # thickness of the ribs under the plate, and radius of the fillets at their roots
RIB_TIP = 258.0  # where they run out under the plate

# Belt tensioner. The screw runs parallel to the belt axis but 22 mm beside it, so that a straight
# key passes the corner post.
SCREW_SIDE, SCREW_DROP = 22.0, 9.0  # beside the belt axis, and below the motor plate
SCREW_LENGTH = 40
SLIDE_WEB = 4.0  # of the slide, between the motor plate and the heads of two motor bolts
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


def _motor_bracket(cfg: SorterConfig):
    """Printed corner bracket standing on two base beams. The motor stands on its plate, over a birch shim.

    Four slots let it slide along the belt, and the hub of the pulley turns in a fifth. The plate is flat and
    lies on the print bed. Triangular ribs under it run down to the foot of both legs, clear of belt, pulley and
    screws. The foot screws sit in 45 deg seats, which print without support. No wall under 4 mm."""
    inner, outer = cfg.frame_half - cfg.ext / 2, cfg.frame_half + cfg.ext / 2
    low, foot = bracket_z(cfg)[0], cfg.base_top
    top = low + PLATE
    body = box(-outer, -PLATE_EDGE, -outer, -PLATE_EDGE, low, top) - beside(0, RING_CLEAR, -60, 60, low - 1, top + 1)
    body += box(-outer, -inner, -LEGS[0][0], -LEGS[0][1], foot, top)
    body += box(-LEGS[1][0], -LEGS[1][1], -outer, -inner, foot, top)

    def rib(centre, plane):  # drawn as (distance from the drum axis, height)
        def wedge(half):
            return prism([(-inner - 1, foot), (-inner, foot), (-RIB_TIP, low), (-RIB_TIP, low + 1),
                          (-inner - 1, low + 1)], plane.offset(centre), half, both=True)

        # fillets where it meets the leg, cut from a wider wedge
        cove = wedge(RIB / 2 + ROOT) & plane.offset(centre) * box(
            -inner - 1, ROOT - inner, 0, top, -RIB / 2 - ROOT, RIB / 2 + ROOT)
        for side in (-1, 1):
            cove -= plane.offset(centre) * Plane(
                origin=(ROOT - inner, 0, side * (RIB / 2 + ROOT)), z_dir=(0, 1, 0)) * cyl(ROOT, 0, 99)
        return wedge(RIB / 2) + cove

    body += rib(PLATE_EDGE + RIB / 2, Plane(origin=(0, 0, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)))
    body += rib(-PLATE_EDGE - RIB / 2, Plane(origin=(0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)))
    # boss of the tensioner: hangs from the plate and grows into the first leg
    boss = beside(HEAD_SEAT - 11.5, HEAD_SEAT, 13, 60, low - SCREW_DROP - 10, low + 1)
    body += boss & box(-outer, 0, -outer, 0, 0, top)

    body -= box(-outer - 1, -inner + 0.2, -outer - 1, -inner + 0.2, 0, top + 1)  # corner post
    body -= _belt_slot(cfg, 17, low - 1, top + 1)
    for u, v in MOTOR_BOLTS:
        body -= _belt_slot(cfg, 3.4, low - 1, top + 1, u, v)
    for x, y in _foot_screws(cfg):
        body -= screw_bore((x, y, foot + FOOT_HEAD), (0, 0, -1))
    body -= tensioner_axis(cfg) * cyl(2.75, -20, 1)
    return part(_soften_bracket(cfg, body.solids()[0]), "motor_bracket", "print")


def _soften_bracket(cfg: SorterConfig, body):
    """Fillets where legs and ribs meet the plate, round free corners, and an eased edge on the
    print bed, which is the face the motor stands on."""
    inner, outer, low = cfg.frame_half - cfg.ext / 2, cfg.frame_half + cfg.ext / 2, bracket_z(cfg)[0]
    (a0, a1), (b0, b1) = LEGS
    body = body.fillet(2.5, upright(body, (-outer, -a1), (-inner, -a1), (-b1, -outer), (-b1, -inner), (-b0, -outer)))

    def root(e) -> bool:
        """An edge under the plate, along a leg or a rib, or the arc between them."""
        x, y = -e.center().X, -e.center().Y
        if abs(e.center().Z - low) > 1e-3 or e.bounding_box().size.Z > 1e-3 or max(x, y) > inner + 0.01:
            return False
        if e.geom_type == GeomType.CIRCLE:
            return abs(e.radius - ROOT) < 1e-3
        return any(abs(v - s) < 1e-3 for v, s in ((x, inner), (y, inner), (x, PLATE_EDGE + RIB), (y, PLATE_EDGE + RIB)))

    body = body.fillet(2, body.edges().filter_by(root))
    return ease(body.solids()[0], body.faces().filter_by(Axis.Z).sort_by(Axis.Z)[-1])


FOOT_HEAD = 8.5  # flat top of the countersunk foot screws, above the beam; 6 mm of print below the cone


def _foot_screws(cfg: SorterConfig):
    """Two on each base beam, at both ends of the leg."""
    a, b = LEGS
    return [(-cfg.frame_half, -y) for y in (a[0] - 10, a[1] + 10)] + [(-x, -cfg.frame_half) for x in (b[0] - 10, b[1] + 10)]


def _tensioner(cfg: SorterConfig) -> list:
    """Screw that pulls the motor away from the drum. Its head bears on the boss of the bracket; its nut sits in a slide
    under the plate, through which two of the motor bolts go, so it cannot turn. Drawn where `motor_shift` puts the motor."""
    axis, low, c = tensioner_axis(cfg), bracket_z(cfg)[0], sqrt(0.5)
    u, z = cfg.motor_offset * sqrt(2), low - SCREW_DROP
    seat, face, side = 403.3, 408.0, SCREW_SIDE  # seat of the nut and end of the slide
    near, far = (min(q[1] for q in SLIDE_BOLTS) - 6.0, side + 9.3)
    slide = beside(u - 15.5 - 6.5, face, near, side - 1, low - SLIDE_WEB, low) + beside(394.8, face, side - 9.3, far, z - 11.6, low)
    slide = ease(slide.solids()[0], slide.faces().filter_by(Axis.Z).sort_by(Axis.Z)[-1])  # printed on its sliding face
    slide -= axis * cyl(2.75, 380 - HEAD_SEAT, 0)  # room for the end of the screw
    at = Vector(-(seat + side) * c, -(seat - side) * c, z)
    stem = Axis(at, (c, c, 0))  # flats to the sides, so that the nut drops in from above
    # the slot ends in a 45 deg V below the nut: it is printed upside down, and needs no support there
    slide -= prism([(-4.15, 30), (-4.15, -2.4), (0, -6.55), (4.15, -2.4), (4.15, 30)],
                   Plane(origin=at, x_dir=(-c, c, 0), z_dir=(c, c, 0)), 4.3)
    for du, v in SLIDE_BOLTS:
        slide -= cyl(1.7, z - 13, low + 1, *_plan(u + du, v))
    shift = Location((-cfg.motor_shift * c, -cfg.motor_shift * c, 0))
    held = nut(at, (c, c, 0), 5).rotate(stem, 90).moved(shift)
    return [part(slide.moved(shift), "tensioner_slide", "print"), *bolted(axis.origin, (c, c, 0), SCREW_LENGTH, 5),
            part(held, "m5_nut", "steel", ("m5_nut",))]


SLIDE_BOLTS = [p for p in MOTOR_BOLTS if p[1] > 0]


def _plan(u: float, v: float) -> tuple[float, float]:
    """x and y of a place beside the belt axis."""
    return -(u + v) * sqrt(0.5), -(u - v) * sqrt(0.5)


def _motor(cfg: SorterConfig) -> list:
    """NEMA 17, shaft down, on its shim, and the four M3 screws that clamp it in the slots from below, each on a wide
    washer: they end 3.2 mm deep in its face. Two of them also go through the slide of the tensioner."""
    m, (low, face) = motor_axis(cfg), bracket_z(cfg)
    here = Plane(origin=(m, m, face), x_dir=(-sqrt(0.5), -sqrt(0.5), 0), z_dir=(0, 0, -1))
    shim = Pos(m, m, face - SHIM) * Rot(0, 0, 45) * extrude(motor_shim_sketch(), amount=SHIM)
    bolts, high = [], WASHER["penny"][3][1]
    for u, v in MOTOR_BOLTS:
        web = SLIDE_WEB if v > 0 else 0
        x, y = _plan(-m * sqrt(2) + u, v)
        bolts += [washer((x, y, low - web), (0, 0, -1), 3, "penny"),
                  cap_screw((x, y, low - web - high), (0, 0, 1), 16 if web else 12)]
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
    return bearing_z(cfg) - 2.6


CHIP_POCKET = 5.5  # radius of the hole for the chip, into which the magnet stands from below


def _board_z(cfg: SorterConfig) -> float:
    """Underside of the sensor board, which is the flat top of its holder."""
    return magnet_top(cfg) + cfg.magnet_gap + 1.5


def _bearing_housing(cfg: SorterConfig):
    """C-shaped: a slab that holds the bearing from above, and two pillars up to the gantry beam. The
    window between them lets the sensor be reached. It is printed as it hangs, slab on the bed, and
    nothing in it faces down more than 45 deg: the bearing stops against a cone, and all six screws
    come from below into countersinks. No wall under 5 mm."""
    zb, seat, high = bearing_z(cfg), head_seat(cfg), cfg.under_plate - cfg.ext
    (a, b), low, sill = HOUSING, _housing_low(cfg), seat + LIFT
    body = Pos(0, 0, low) * extrude(RectangleRounded(2 * a, 2 * b, 3), amount=high - low)
    window = box(-a - 1, a + 1, -29, 29, sill, high + 1)
    body -= window.fillet(3, window.edges().filter_by(Axis.X).group_by(Axis.Z)[0])
    for s in (-1, 1):  # columns of the full height, so that they grow straight from the bed
        column = Pos(0, s * (EAR_END - 11), low) * extrude(RectangleRounded(24, 22, 3), amount=high - low)
        body += column - box(-20, 20, -29, 29, low - 1, high + 1)
    body = ease(body.solids()[0], bed(body))
    for s in (-1, 1):
        body -= screw_bore((0, s * EAR_SCREW, high - 8), (0, 0, 1))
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
    is closed, and 3 mm thick. The nuts of the holder are captive in it, 0.2 mm under its top."""
    seat, board = head_seat(cfg), _board_z(cfg)
    chip, sill = magnet_top(cfg) + cfg.magnet_gap, seat + LIFT
    # Printed upside down on its flat top. The hollow under it follows the cone of the magnet cap, 1 mm off
    holder = Pos(0, 0, sill) * extrude(RectangleRounded(75, 51, 3), amount=board - sill)
    holder = ease(holder.solids()[0], bed(holder, Axis((0, 0, 0), (0, 0, -1)))) + cyl(REGISTER - 0.15, seat, sill + 1)
    ceiling, wide = magnet_top(cfg) - MAGNET_PROUD + 1, SHOULDER
    slope = Pos(0, 0, ceiling - (wide - CAP_BOSS - 1)) * Cone(wide, CAP_BOSS + 1, wide - CAP_BOSS - 1, align=(MID, MID, MIN))
    holder -= slope + cyl(wide, seat - 9, ceiling - (wide - CAP_BOSS - 1)) + cyl(CHIP_POCKET, seat, board + 1)
    hardware = []
    for x, y in HOLDER_SCREWS:  # up through the housing. Each nut rests on a 45 deg hexagonal cone, which prints without support
        level = board - 2.6
        holder -= cyl(1.6, seat, board + 1, x, y) + nut_pocket((x, y, level), (0, 0, 1), 4)
        holder -= Pos(x, y, level) * extrude(RegularPolygon(2.8, 6, major_radius=False), amount=-1.25, taper=45)
        hardware.append(csk_screw((x, y, _housing_low(cfg) + HOLDER_HEAD), (0, 0, 1), 30))
        hardware.append(nut((x, y, level), (0, 0, 1)))
    pcb = box(-11.5, 11.5, -11.5, 11.5, board, board + 1.6)
    for x, y in BOARD_SCREWS:
        holder -= cyl(1.02, seat, board + 1, x, y)
        pcb -= cyl(1.1, board - 1, board + 2, x, y)
        hardware.append(cap_screw((x, y, board + 1.6), (0, 0, -1), 6, 2))  # ends 1 mm off the cone of the magnet cap
    return [
        group("as5600_module", [part(pcb, "as5600_pcb", "pcb"),
                                part(box(-2.5, 2.5, -2, 2, chip, board), "as5600_chip", "chip")]),
        part(holder, "as5600_holder", "print"),
        group("head_screws", [*hardware, *(
            t_slot_screw((0, s * EAR_SCREW, cfg.under_plate - cfg.ext / 2), (0, 0, -1), (0, 1, 0), 18, "csk")
            for s in (-1, 1))])]


def _index_sensor(cfg: SorterConfig):
    """Slotted optical switch on the base board, held by two ears. The flag of the drive wheel passes
    through the middle of its 4 mm slot."""
    z, r = cfg.wheel_z + 1, cfg.index_flag_radius
    body = box(-12.5, 12.5, 102.5, r + 9, cfg.turntable_z, z + 7)
    body -= box(-13, 13, 102, r + 3, z - 2, z + 2)
    body += box(-22, 22, 104, 116, cfg.turntable_z, cfg.turntable_z + 3)
    for x, y in SENSOR_BOLTS:
        body -= cyl(1.6, cfg.turntable_z - 1, cfg.turntable_z + 4, x, y)
    return part(body, "index_sensor", "chip")


def _base_bolts(cfg: SorterConfig) -> list:
    """Bolts through the base board: the fixed ring of the turntable and the index sensor."""
    down, top, under = (0, 0, -1), cfg.turntable_z, cfg.base_top
    out = []
    for x, y in _susan_bolts():
        grip = top + SUSAN - under
        out += bolted((x, y, top + SUSAN), down, screw_length(grip, 5, 1), 5, grip, flush=True)
    for x, y in SENSOR_BOLTS:
        grip = top + 3 - under
        out += bolted((x, y, top + 3), down, screw_length(grip, washers=2), grip=grip)
    return out


SUSAN = 4.5  # thickness of either ring of the turntable, which run 1 mm apart


def build_drive(cfg: SorterConfig) -> Compound:
    """Stationary half of the drive; its revolute joint carries the drum."""
    zb, zw, m = bearing_z(cfg), cfg.wheel_z, motor_axis(cfg)
    (belt_low, belt_top), pulley_r = cfg.belt_z, cfg.pulley_teeth / pi
    pulley = (cyl(8, belt_low - 2, belt_low - 0.6, m, m) + cyl(pulley_r, belt_low - 0.6, belt_top + 0.6, m, m)
              + cyl(8, belt_top + 0.6, belt_top + 8, m, m) - cyl(2.52, zw, belt_top + 9, m, m))
    foot = cfg.feet + cfg.ext / 2
    susan = tube(SUSAN_SPLIT, 60, cfg.turntable_z, cfg.turntable_z + SUSAN)
    for x, y in _susan_bolts():
        susan -= countersink((x, y, cfg.turntable_z + SUSAN), (0, 0, -1), 5, 6)
    drive = group("shaft_and_drive", [
        *_motor(cfg),
        _motor_bracket(cfg),
        group("bracket_screws", [
            t_slot_screw((x, y, foot), (0, 0, 1), (0, 1, 0) if x < y else (1, 0, 0), 10 + FOOT_HEAD, "csk")
            for x, y in _foot_screws(cfg)]),
        group("belt_tensioner", _tensioner(cfg)),
        part(pulley, "pulley_20t", "aluminium"),
        part(_belt(cfg, belt_low, belt_top), "gt2_belt", "belt"),
        part(susan, "lazy_susan_lower", "aluminium"),
        group("base_bolts", _base_bolts(cfg)),
        part(tube(cfg.bearing_od / 2, cfg.bearing_id / 2, zb, zb + cfg.bearing_width),
             "bearing_6807", "steel"),
        _bearing_housing(cfg),
        *_sensor_head(cfg),
        _index_sensor(cfg),
    ])
    RigidJoint("mount", drive, Location((0, 0, 0)))
    RevoluteJoint("drum_axis", drive, axis=Axis.Z, angular_range=(-360, 360))
    return drive
