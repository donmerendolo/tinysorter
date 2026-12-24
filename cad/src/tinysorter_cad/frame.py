"""Stationary 2020 frame, shaft head and belt drive."""

from math import pi, sqrt

from build123d import (
    Axis, Circle, Compound, Location, Plane, Pos, RegularPolygon, RevoluteJoint, RigidJoint, Rot,
    SlotCenterToCenter, Vector, extrude, make_hull,
)

from .core import (
    box, cap_screw, countersink, cyl, extrusion, group, nut, part, prism, t_slot_screw, tube,
)
from .chute import plate_holes
from .drum import CAP_ROOF, bearing_z, magnet_top, shaft_z
from .params import SorterConfig

NEMA23_BOLT = 47.14 / 2  # half the side of the bolt square
PILOT = 38.1  # diameter of the locating boss on the motor face, 1.6 mm high


def _gussets(cfg: SorterConfig, z: float, up: int) -> list:
    """Corner brackets between the posts and the horizontal beams at height z."""
    inner, out = cfg.frame_half - cfg.ext / 2, []
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * cfg.frame_half, sy * cfg.frame_half
            for plane in (
                Plane(origin=(sx * inner, cy, z), x_dir=(-sx, 0, 0), z_dir=(0, sx * up, 0)),
                Plane(origin=(cx, sy * inner, z), x_dir=(0, -sy, 0), z_dir=(-sy * up, 0, 0)),
            ):
                # plane.y points up (or down) by construction
                tri = prism([(0, 0), (25, 0), (0, 25)], plane, 8, both=True)
                out.append(part(tri, "corner_bracket", "aluminium"))
    return out


def build_frame(cfg: SorterConfig) -> Compound:
    half, e = cfg.frame_half, cfg.ext
    span, under_plate = 2 * half - e, cfg.under_plate
    low, high = cfg.feet + e / 2, under_plate - e / 2
    posts, feet, base, top = [], [], [], []
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * half, sy * half
            posts.append(extrusion((x, y, cfg.feet), "z", under_plate - cfg.feet, "post"))
            feet.append(part(cyl(14, 0, cfg.feet, x, y), "foot", "rubber"))
    posts.append(extrusion((half, 0, low + e / 2), "z", high - low - e, "chute_post"))
    for s in (-1, 1):
        for z, name, beams in ((low, "base_beam", base), (high, "top_beam", top)):
            beams.append(extrusion((-span / 2, s * half, z), "x", span, name))
            beams.append(extrusion((s * half, -span / 2, z), "y", span, name))
        base.append(extrusion((-span / 2, s * 70, low), "x", span, "base_cross_beam"))
    board = box(-120, 120, -120, 120, cfg.base_top, cfg.turntable_z)
    plate = box(-half - 10, half + 32, -half - 10, half + 10, under_plate, cfg.feeder_plate_top)
    hole = cfg.chute_outer / 2 + 0.5
    plate -= box(cfg.chute_x - hole, cfg.chute_x + hole, -hole, hole, under_plate - 1,
                 cfg.feeder_plate_top + 1)
    for x, y in plate_holes(cfg):  # screws of the two chute flanges, heads flush
        plate -= cyl(1.6, under_plate - 1, cfg.feeder_plate_top, x, y)
        plate -= countersink((x, y, cfg.feeder_plate_top), (0, 0, -1))

    frame = group("frame", [
        group("aluminum_frame", [
            group("posts", posts), group("base_beams", base), group("top_beams", top),
            extrusion((0, -span / 2, high), "y", span, "gantry_beam"),
            group("corner_brackets",
                  _gussets(cfg, low + e / 2, 1) + _gussets(cfg, high - e / 2, -1))]),
        group("plywood_panels", [part(board, "base_board", "board"),
                                 part(plate, "feeder_plate", "board")]),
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


def bracket_z(cfg: SorterConfig) -> tuple[float, float]:
    """Underside and top of the motor plate: 9 mm, of which the pilot recess takes 2."""
    z = cfg.wheel_z + 4 + cfg.belt_width + 6
    return z, z + 9


def _belt_slot(cfg: SorterConfig, width: float, z0: float, z1: float, x=0.0, y=0.0):
    """Slot along the belt axis, long enough for the travel of the motor both ways."""
    slot = Rot(0, 0, 45) * SlotCenterToCenter(2 * cfg.belt_slot_travel, width)
    m = -cfg.motor_offset
    return Pos(m + x, m + y, z0) * extrude(slot, amount=z1 - z0)


# Where the legs of the motor bracket begin, from the drum axis, on the beam at x = -frame_half and
# on the one at y = -frame_half. The first leaves room for the key of the tensioner.
LEGS, LEG_END = (266.0, 282.0), 186.0
PLATE_EDGE = 212.0  # sides of the motor plate
PLATE_CORNER = 314.0  # its cut-off corner, from the drum axis; the bottom ring turns at 300
RIB = 8.0  # thickness of the ribs under the plate

# Belt tensioner. The screw runs parallel to the belt axis but 20 mm beside it, so that a straight
# key passes the corner post. Its line crosses the slide between two motor bolts.
SCREW_SIDE, SCREW_DROP = 20.0, 9.0  # beside the belt axis, and below the motor plate
SCREW_LENGTH = 40.0
SLIDE_WEB = 6.0  # of the slide, between the motor plate and the nuts of the motor bolts
HEAD_SEAT = 429.0  # from the drum axis, on the outer face of the boss


def tensioner_axis(cfg: SorterConfig) -> Plane:
    """Seat of the screw head; z points outwards, along the belt axis."""
    c = sqrt(0.5)
    u, v = HEAD_SEAT, SCREW_SIDE
    return Plane(origin=(-(u + v) * c, -(u - v) * c, bracket_z(cfg)[0] - SCREW_DROP),
                 x_dir=(0, 0, 1), z_dir=(-c, -c, 0))


def beside(u0: float, u1: float, v0: float, v1: float, z0: float, z1: float):
    """Box square to the belt axis: u outwards from the drum axis, v towards the tensioner."""
    return box(u0, u1, -v1, -v0, z0, z1).rotate(Axis.Z, -135)


def _hexagon_cut(at, toward, depth: float):
    """Pocket for an M5 nut, turned like the nut that `nut` puts at the same place."""
    return Plane(origin=at, z_dir=toward) * extrude(
        RegularPolygon(4.15, 6, major_radius=False), amount=depth)


def _motor_bracket(cfg: SorterConfig):
    """Printed corner bracket standing on two base beams. The motor face lies on the plate.

    Four slots let the motor slide along the belt. The boss of the motor face slides in a recess,
    not in a through slot: two of the bolts lie on the belt axis, and their slots would otherwise
    run into the opening and leave nothing under the screw heads. Triangular ribs under the plate
    run down to the foot of both legs, clear of belt, pulley and nuts. No wall under 5 mm."""
    m, inner, outer = -cfg.motor_offset, cfg.frame_half - cfg.ext / 2, cfg.frame_half + cfg.ext / 2
    (low, top), foot = bracket_z(cfg), cfg.base_top
    body = box(-outer, -PLATE_EDGE, -outer, -PLATE_EDGE, low, top)
    body -= beside(0, PLATE_CORNER, -200, 200, low - 1, top + 1)
    body += box(-outer, -inner, -LEGS[0], -LEG_END, foot, top)
    body += box(-LEGS[1], -LEG_END, -outer, -inner, foot, top)

    def rib(centre, tip, plane):  # drawn as (distance from the drum axis, height)
        return prism([(-inner - 1, foot), (-inner, foot), (-tip, low), (-tip, low + 1),
                      (-inner - 1, low + 1)], plane.offset(centre), RIB / 2, both=True)

    edge = PLATE_EDGE + RIB / 2
    along_x = Plane(origin=(0, 0, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
    along_y = Plane(origin=(0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    body += rib(edge, 236, along_x)
    body += rib(-edge, 236, along_y)
    body += rib(m + 2, 281, along_y)
    # boss of the tensioner: hangs from the plate and grows into the first leg
    boss = beside(HEAD_SEAT - 11.5, HEAD_SEAT, 12, 60, low - SCREW_DROP - 10, low + 1)
    body += boss & box(-outer, 0, -outer, 0, 0, top)

    body -= box(-outer - 1, -inner + 0.2, -outer - 1, -inner + 0.2, 0, top + 1)  # corner post
    body -= _belt_slot(cfg, PILOT + 0.6, top - 2, top + 1)
    body -= _belt_slot(cfg, 14, low - 1, top)  # shaft
    for sx in (-1, 1):
        for sy in (-1, 1):
            body -= _belt_slot(cfg, 5.5, low - 1, top + 1, sx * NEMA23_BOLT, sy * NEMA23_BOLT)
    for x, y in _foot_screws(cfg):
        body -= cyl(2.7, foot - 1, top, x, y) + cyl(4.9, foot + 6, top + 1, x, y)
    body -= tensioner_axis(cfg) * cyl(2.75, -20, 1)
    return part(body, "motor_bracket", "print")


def _foot_screws(cfg: SorterConfig):
    """Two on each base beam, at both ends of the leg."""
    a, b = LEGS
    return [(-cfg.frame_half, -y) for y in (a - 10, LEG_END + 10)] + [
        (-x, -cfg.frame_half) for x in (b - 10, LEG_END + 10)]


def _tensioner(cfg: SorterConfig) -> list:
    """Screw that pulls the motor away from the drum. Its head bears on the boss of the bracket;
    its nut sits in a slide under the plate, which also holds the nuts of two motor bolts and so
    cannot turn. Drawn where `motor_shift` puts the motor."""
    axis, low, c = tensioner_axis(cfg), bracket_z(cfg)[0], sqrt(0.5)
    m, x = -cfg.motor_offset, -cfg.motor_offset - NEMA23_BOLT
    z, seat, face = low - SCREW_DROP, 402.3, 407.5  # seat of the nut and end of the slide
    side = SCREW_SIDE
    slide = box(x - 10, x + 10, x - 10, m + NEMA23_BOLT + 10, z - 10, low)
    slide += beside(384, face, side - 9.3, side + 9.3, z - 10, low)
    slide -= axis * cyl(2.75, 379 - HEAD_SEAT, 0)  # room for the end of the screw
    at = Vector(-(seat + side) * c, -(seat - side) * c, z)
    upright = Axis(at, (c, c, 0))  # flats to the sides, so that the nut drops in from above
    slide -= _hexagon_cut(at, (c, c, 0), 4.3).rotate(upright, 90)
    slide -= beside(seat - 4.3, seat, side - 4.15, side + 4.15, z, low + 1)  # the nut drops in
    for y in (x, m + NEMA23_BOLT):
        slide -= cyl(2.75, z - 11, low + 1, x, y)
        slide -= _hexagon_cut((x, y, low - SLIDE_WEB), (0, 0, -1), 20)
    shift = Location((-cfg.motor_shift * c, -cfg.motor_shift * c, 0))
    held = nut(at, (c, c, 0), 5.0).rotate(upright, 90).moved(shift)
    return [part(slide.moved(shift), "tensioner_slide", "print"),
            cap_screw(axis.origin, (c, c, 0), SCREW_LENGTH, 5.0),
            part(held, "m5_nut", "steel")]


def _motor(cfg: SorterConfig) -> list:
    """NEMA 23 with its shaft, and the four M5 bolts that clamp it in the slots."""
    m, (low, face) = motor_axis(cfg), bracket_z(cfg)
    body = box(m - 28.2, m + 28.2, m - 28.2, m + 28.2, face, face + 56)
    body += cyl(PILOT / 2, face - 1.6, face + 1, m, m)
    bolts, nuts = [], []
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = m + sx * NEMA23_BOLT, m + sy * NEMA23_BOLT
            # the corners above the flange are open, for the bolt heads
            body -= box(*sorted((m + sx * 18.6, m + sx * 29)), *sorted((m + sy * 18.6, m + sy * 29)),
                        face + 4.8, face + 57)
            body -= cyl(2.6, face - 1, face + 6, x, y)
            # two of the bolts also go through the slide of the tensioner
            web, length = (SLIDE_WEB, 25) if sx < 0 else (0, 20)
            bolts.append(cap_screw((x, y, face + 4.8), (0, 0, -1), length, 5.0))
            nuts.append(nut((x, y, low - web), (0, 0, -1), 5.0))
    shaft = part(cyl(3.175, face - 24, face - 1.6, m, m), "motor_shaft", "steel")
    return [group("nema23", [part(body, "motor_body", "motor"), shaft]),
            group("motor_bolts", [*bolts, *nuts])]


# Shaft head ------------------------------------------------------------------------

def head_seat(cfg: SorterConfig) -> float:
    """Height of the round register on which the sensor holder sits: the one face that fixes the
    distance from the sensor to the magnet."""
    return bearing_z(cfg) + cfg.bearing_width + 5


REGISTER, LIFT = 26.0, 2.0  # radius and depth of the register
HOLDER_SCREWS = [(sx * 30.5, sy * 14) for sx in (-1, 1) for sy in (-1, 1)]
BOARD_SCREWS = [(8.75, 8.75), (-8.75, -8.75)]


def _bearing_housing(cfg: SorterConfig):
    """C-shaped: a slab that holds the bearing from above, and two pillars up to ears under the
    gantry beam. The window between them lets the sensor be reached. No wall under 4.5 mm."""
    zb, seat, high = bearing_z(cfg), head_seat(cfg), cfg.under_plate - cfg.ext
    body = box(-38, 38, -36, 36, zb - 2, high) - box(-39, 39, -29, 29, seat + LIFT, high + 1)
    for s in (-1, 1):
        body += box(-12, 12, *sorted((s * 35, s * 54)), high - 6, high)
        body -= cyl(2.7, high - 7, high + 1, 0, s * 46)
    body -= cyl(cfg.bearing_od / 2 + 0.05, zb - 3, zb + cfg.bearing_width)
    body -= cyl(cfg.bearing_id / 2 + 2, zb, seat + 1)
    body -= cyl(REGISTER, seat, seat + LIFT + 1)
    for x, y in HOLDER_SCREWS:
        body -= cyl(2.3, seat - 5, seat + LIFT + 1, x, y)
    return part(body, "bearing_housing", "print")


def _sensor_head(cfg: SorterConfig) -> list:
    """AS5600 board, chip down, in a holder that centres itself on the bearing housing. A round
    spigot fixes x and y, the seat fixes the height, so nothing needs measuring. The sensor reads
    the absolute drum angle at power-on and 0.09 deg steps while turning."""
    seat = head_seat(cfg)
    chip = magnet_top(cfg) + cfg.magnet_gap
    board = chip + 1.5  # underside of the board, which lies on the holder
    holder = cyl(REGISTER - 0.1, seat, board + 3)
    holder += box(-37.5, 37.5, -28, 28, seat + LIFT, seat + LIFT + 5)
    cavity = shaft_z(cfg)[1] + CAP_ROOF + 0.8  # over the shoulder of the magnet cap
    holder -= cyl(cfg.bearing_id / 2 + 3, seat - 1, cavity) + cyl(9.4, seat, board + 4)
    holder -= box(-11.7, 11.7, -11.7, 11.7, board, board + 4)
    hardware = []
    flange = seat + LIFT + 5
    for x, y in HOLDER_SCREWS:
        holder -= cyl(1.6, seat, flange + 1, x, y)
        hardware.append(cap_screw((x, y, flange), (0, 0, -1), 10))
        hardware.append(part(tube(2.28, 1.52, seat - 4.5, seat + LIFT - 0.1, x, y),
                             "heat_set_insert", "steel"))
    pcb = box(-11.5, 11.5, -11.5, 11.5, board, board + 1.6)
    for x, y in BOARD_SCREWS:
        holder -= cyl(1.02, board - 3.8, board + 1, x, y)
        pcb -= cyl(1.1, board - 1, board + 2, x, y)
        hardware.append(cap_screw((x, y, board + 1.6), (0, 0, -1), 5, 2.0))
    return [
        group("as5600_module", [part(pcb, "as5600_pcb", "pcb"),
                                part(box(-2.5, 2.5, -2, 2, chip, board), "as5600_chip", "chip")]),
        part(holder, "as5600_holder", "print"),
        group("head_screws", [*hardware, *(
            t_slot_screw((0, s * 46, cfg.under_plate - cfg.ext / 2), (0, 0, -1), (0, 1, 0), 16)
            for s in (-1, 1))])]


def _index_sensor(cfg: SorterConfig):
    """Slotted optical switch on the base board; the flag on the drive wheel passes through."""
    z, r = cfg.wheel_z + 1.5, cfg.index_flag_radius
    body = box(-12.5, 12.5, 102.5, r + 9, cfg.turntable_z, z + 7)
    body -= box(-13, 13, 102, r + 3, z - 2, z + 2)
    return part(body, "index_sensor", "chip")


def build_drive(cfg: SorterConfig) -> Compound:
    """Stationary half of the drive; its revolute joint carries the drum."""
    zb, zw, m = bearing_z(cfg), cfg.wheel_z, motor_axis(cfg)
    belt_top, pulley_r = zw + 4 + cfg.belt_width, cfg.pulley_teeth / pi
    pulley = (cyl(8, zw + 2, zw + 3.4, m, m) + cyl(pulley_r, zw + 3.4, belt_top + 0.6, m, m)
              + cyl(8, belt_top + 0.6, belt_top + 4, m, m) - cyl(3.2, zw, belt_top + 5, m, m))
    foot = cfg.feet + cfg.ext / 2
    drive = group("shaft_and_drive", [
        *_motor(cfg),
        _motor_bracket(cfg),
        group("bracket_screws", [
            t_slot_screw((x, y, foot), (0, 0, 1), (0, 1, 0) if x < y else (1, 0, 0), 16)
            for x, y in _foot_screws(cfg)]),
        group("belt_tensioner", _tensioner(cfg)),
        part(pulley, "pulley_20t", "aluminium"),
        part(_belt(cfg, zw + 4, belt_top), "gt2_belt", "belt"),
        part(tube(cfg.lazy_susan_diameter / 2, 60, cfg.turntable_z, cfg.turntable_z + 4.5),
             "lazy_susan_lower", "aluminium"),
        part(tube(cfg.bearing_od / 2, cfg.bearing_id / 2, zb, zb + cfg.bearing_width),
             "bearing_6807", "steel"),
        _bearing_housing(cfg),
        *_sensor_head(cfg),
        _index_sensor(cfg),
    ])
    RigidJoint("mount", drive, Location((0, 0, 0)))
    RevoluteJoint("drum_axis", drive, axis=Axis.Z, angular_range=(-360, 360))
    return drive
