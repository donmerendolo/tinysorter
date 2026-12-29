"""Stationary 2020 frame, the feeder plate, and the drive on the axis of the drum.

The motor stands on the feeder plate with its shaft down and turns the drum through a flexible coupler, so it carries no load but
torque. The lower bearing is fixed and carries all the weight; in the upper one the journal may slide.
"""

from copy import copy
from functools import lru_cache
from itertools import product

from build123d import Axis, Compound, Face, Location, Plane, Pos, RevoluteJoint, RigidJoint, SlotOverall, Vector, extrude

from .chute import plate_holes
from .core import (
    WASHER, bed, bolted, box, cap_screw, cyl, ease, extrusion, group, module, part, prism, t_slot_bolt, t_slot_screw, tube, washer,
)
from .drum import FLAG_LOW, FLAG_R, top_bearing_z
from .feeder import plate_cuts
from .panels import AUX, NEMA17_BOLTS, disc, outline
from .params import SorterConfig

BRACKET_LEG, BRACKET_WIDTH, BRACKET_HOLE = 25.0, 16.0, 14.0  # hole: from the inner corner
GANTRY = 32.0  # x of the centre lines of the pair that carries the upper bearing; a single beam at x = 0 carries the lower one
CUP_R = 28.5  # outer radius of the cup of the lower bearing
BEARING_FIT = 0.1  # play on the radius of the printed seats
FOOT = 6.0  # thickness of the foot of the bottom housing and of its ear
FOOT_BAR, FOOT_BOLT = (12.0, 42.0), 35.0  # half the foot along the beam, and +-y of its bolts
FOOT_EAR = (50.0, 19.0)  # end of the ear for the index sensor, and half its width
HOUSING_R, HOUSING_HIGH, HOUSING_FLOOR = 38.5, 24.2, 2.6  # of the top housing
HOUSING_BOLTS = [(sx * GANTRY, sy * 9.0) for sx, sy in product((-1, 1), (-1, 1))]
SEAM = 32.0  # x at which the two halves of the feeder plate meet, over the middle of a gantry beam
SEAM_TABS = (-150.0, 150.0)  # y of the dovetails in that seam: the first on the left half, the second on the right one. A screw into the beam holds each
PILOT = 14.0  # radius of the hole for the coupler under the motor
WIRE_SLOT = (-185.0, 153.0, 20.0, 44.0)  # in the feeder plate: middle, width and length, in the corner outside the drum. A USB-A plug passes
SPARE_HOLES = [(-180.0, -150.0), (-120.0, -150.0), (-80.0, -150.0), (-180.0, -60.0), (-120.0, -60.0), (-160.0, 120.0), (-90.0, 150.0),
               (60.0, 160.0), (250.0, 160.0), (70.0, -165.0), (200.0, -165.0), (255.0, -100.0)]  # free M3 holes, off every beam
SENSOR_BOLTS = (FLAG_R + 6.0, 14.0)  # x and +-y of the screws of the index sensor, clear of the beam, so that their nuts can be reached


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
    """Aluminium bracket in the corner `at` between two profiles, with its two M5 screws and T-nuts. Its legs lie along `a` and
    `b`; each is screwed down along the other."""
    a, b = Vector(*a), Vector(*b)
    screws = [t_slot_screw(Vector(*at) + one * BRACKET_HOLE - other * 10, other, one, 13) for one, other in ((a, b), (b, a))]
    return [part(Plane(origin=at, x_dir=a, z_dir=a.cross(b)) * _bracket(), "corner_bracket", "aluminium"), *screws]


def _posts(cfg: SorterConfig) -> list[tuple[float, float, int, int]]:
    """x and y of every post, and the sides on which it stands."""
    (x0, x1), h = cfg.frame_x, cfg.ext / 2
    return [(x0 + h if sx < 0 else x1 - h, sy * cfg.frame_half, sx, sy) for sx, sy in product((-1, 1), (-1, 1))]


def _aluminium(cfg: SorterConfig) -> Compound:
    """Straight cuts only. The +X side, where the chute stands, has no beam between its posts: the feeder plate and the long base beams hold them."""
    (x0, x1), half, e = cfg.frame_x, cfg.frame_half, cfg.ext
    low, high, side = cfg.feet + e / 2, cfg.under_plate - e / 2, 2 * half - e
    posts = [extrusion((x, y, cfg.feet), "z", cfg.under_plate - cfg.feet, "post") for x, y, *_ in _posts(cfg)]
    base, top, corners = [], [], []
    for beams, z, name in ((base, low, "base_beam"), (top, high, "top_beam")):
        beams += [extrusion((x0 + e, s * half, z), "x", x1 - x0 - 2 * e, name) for s in (-1, 1)]
    base += [extrusion((x0 + e / 2, -side / 2, low), "y", side, "base_beam")]
    base += [extrusion((0, -side / 2, low), "y", side, "base_cross_beam")]
    top += [extrusion((x0 + e / 2, -side / 2, high), "y", side, "top_beam")]
    top += [extrusion((s * GANTRY, -side / 2, high), "y", side, "gantry_beam") for s in (-1, 1)]
    for x, y, sx, sy in _posts(cfg):
        for z, up in ((cfg.base_top, 1), (cfg.under_plate - e, -1)):
            corners += _corner((x - sx * e / 2, y, z), (-sx, 0, 0), (0, 0, up))
            if sx < 0:
                corners += _corner((x, y - sy * e / 2, z), (0, -sy, 0), (0, 0, up))
    for z, at in ((low, 0), (high, GANTRY)):  # on both sides of the single base beam, and on the outer side of each gantry beam
        for sx, sy in product((-1, 1), (-1, 1)):
            corners += _corner((sx * (at + e / 2), sy * side / 2, z), (sx, 0, 0), (0, -sy, 0))
    return group("aluminum_frame", [
        group("posts", posts), group("base_beams", base), group("top_beams", top), group("corner_brackets", corners[::3]),
        group("corner_screws", [s for k in (1, 2) for s in corners[k::3]])])


def _feet(cfg: SorterConfig) -> list:
    """Bought rubber feet, 20 x 10 mm with a steel washer inside, screwed into the slot under both side beams."""
    out, (x0, x1) = [], cfg.frame_x
    for x, y in product((x0 + 35, x1 - 35), (-cfg.frame_half, cfg.frame_half)):
        foot = cyl(10, 0, cfg.feet, x, y) - cyl(5.5, -1, cfg.feet - 3, x, y) - cyl(2.7, 0, 20, x, y)
        out += [module("rubber_foot", [part(foot, "rubber_foot_body", "rubber")]),
                t_slot_screw((x, y, cfg.feet + cfg.ext / 2), (0, 0, -1), (1, 0, 0), cfg.ext / 2 + 3, "cap")]
    return out


# Feeder plate ------------------------------------------------------------------------------

def _plate_screws(cfg: SorterConfig) -> list[tuple[float, float, int]]:
    """x, y and the direction of the slot (0 along X, 1 along Y) of the screws of the feeder plate. None of them is under C4,
    which lies flat on the plate; those in the seam go through its dovetails."""
    (x0, x1), half = cfg.frame_x, cfg.frame_half
    out = [(x, -half, 0) for x in (-150.0, -50.0, 90.0, x1 - 40)] + [(x, half, 0) for x in (-150.0, -50.0, 62.0, x1 - 40)]
    return out + [(x0 + 10, y, 1) for y in (-120.0, 60.0)] + [(x, y, 1) for x in (-GANTRY, GANTRY) for y in SEAM_TABS]


def feeder_plate_sketches(cfg: SorterConfig) -> dict[str, Face]:
    """Both halves in plan, in the frame of the machine; each fits a bed of 400 x 300 mm. They meet over a gantry beam, held in line by
    two dovetails."""
    (x0, x1), y, r, fit = cfg.frame_x, cfg.frame_y, 4.0, cfg.dry_fit
    a, b = SEAM_TABS

    def dovetail(at, way, play):
        return outline([(SEAM - way, at - 7 - play), (SEAM - way, at + 7 + play), (SEAM + way * (9 + play), at + 10 + play), (SEAM + way * (9 + play), at - 10 - play)], 0, 0)

    left = outline([(x0, -y, r), (SEAM - fit, -y, 0), (SEAM - fit, y, 0), (x0, y, r)])
    right = outline([(SEAM + fit, -y, 0), (x1, -y, r), (x1, y, r), (SEAM + fit, y, 0)])
    left = left.fuse(dovetail(a, 1, 0)).cut(dovetail(b, -1, fit))
    right = right.fuse(dovetail(b, -1, 0)).cut(dovetail(a, 1, fit))
    u, v, wide, long = WIRE_SLOT
    cuts = [disc(PILOT), *(disc(1.7, *p) for p in NEMA17_BOLTS), *(disc(2.75, px, py) for px, py, _ in _plate_screws(cfg)),
            *(disc(1.6, px, py) for px, py in plate_holes(cfg)), *(disc(AUX, *p) for p in SPARE_HOLES), *plate_cuts(cfg),
            (Pos(u, v) * SlotOverall(long, wide, rotation=90)).face(),
            outline([(px, py) for px, py in opening(cfg)], 2, 2)]
    return {name: face.cut(*cuts).clean().face() for name, face in (("feeder_plate_left", left), ("feeder_plate_right", right))}


def opening(cfg: SorterConfig) -> list[tuple[float, float]]:
    """Corners of the hole under the exit of C4, in the machine: the shaft of the chute behind the closed flaps, so that nothing falls on a flap, a sill or a bin."""
    a, b, h = cfg.opening_near, cfg.chute_far, cfg.chute_entry / 2 - 2
    return [cfg.from_chute(*p) for p in ((a, -h), (b, -h), (b, h), (a, h))]


def _boards(cfg: SorterConfig) -> Compound:
    high, out, screws = cfg.under_plate - cfg.ext / 2, [], []
    for name, face in feeder_plate_sketches(cfg).items():
        plate = Pos(0, 0, cfg.under_plate) * extrude(face, amount=cfg.feeder_plate_thickness)
        out.append(part(plate, name, "board"))
    for x, y, along in _plate_screws(cfg):
        screws += t_slot_bolt((x, y, high), (0, 0, 1), ((1, 0, 0), (0, 1, 0))[along], cfg.ext / 2 + cfg.feeder_plate_thickness)
    return group("plywood_panels", [*out, group("panel_screws", screws)])


def build_frame(cfg: SorterConfig) -> Compound:
    frame = group("frame", [_aluminium(cfg), _boards(cfg), group("feet", _feet(cfg))])
    RigidJoint("drive", frame, Location((0, 0, 0)))
    RigidJoint("electronics", frame, Location((0, 0, 0)))
    RigidJoint("chute", frame, Location((0, 0, 0), (0, 0, cfg.chute_angle)))
    RigidJoint("feeder", frame, Location((0, 0, cfg.feeder_plate_top)))
    return frame


# Drive -------------------------------------------------------------------------------

def bearing_6204(cfg: SorterConfig, z: float):
    return part(tube(cfg.bearing_od / 2, cfg.bearing_id / 2, z, z + cfg.bearing_width), "bearing_6204", "steel")


def _bottom_housing(cfg: SorterConfig):
    return copy(_bottom_housing_cached(cfg.base_top, cfg.bottom_bearing_z, cfg.bearing_od, cfg.bearing_width))


def _foot_sketch() -> Face:
    """In plan: a bar along the base beam, the round cup, and the ear for the index sensor towards +X."""
    (a, b), (c, d) = FOOT_BAR, FOOT_EAR
    bar = outline([(-a, -b), (a, -b), (a, b), (-a, b)], 4)
    return bar.fuse(disc(CUP_R), outline([(0, -d), (c, -d), (c, d), (0, d)], 4)).clean().face()


@lru_cache(maxsize=None)
def _bottom_housing_cached(low: float, zb: float, bearing_od: float, bearing_w: float):
    """Cup on the middle base beam, with a floor under the outer ring only. Bearing and index sensor sit on one print, which
    holds the slot of the sensor true to the axis. Printed as it stands."""
    seat = bearing_od / 2 + BEARING_FIT
    foot = extrude(Pos(0, 0, low) * _foot_sketch(), amount=FOOT)
    body = ease(part(foot, "", "print"), bed(foot)) + cyl(CUP_R, low + 1, zb + bearing_w - 0.5)
    body -= cyl(18.5, low - 1, zb + 1) + cyl(seat, zb, zb + 30)
    for s in (-1, 1):
        body -= cyl(2.75, low - 1, low + 20, 0, s * FOOT_BOLT) + cyl(1.7, low - 1, low + 20, SENSOR_BOLTS[0], s * SENSOR_BOLTS[1])
    return part(body, "bottom_bearing_housing", "print")


def _top_housing(cfg: SorterConfig):
    top = cfg.under_plate - cfg.ext
    dz = top_bearing_z(cfg) - top
    return part(_top_housing_local(cfg.bearing_od, dz).moved(Location((0, 0, top))), "top_bearing_housing", "print")


@lru_cache(maxsize=None)
def _top_housing_local(bearing_od: float, seat_dz: float):
    """Round block under both gantry beams, with its top at z = 0. The bearing goes in from above and lies on the rim of its floor."""
    body = cyl(HOUSING_R, -HOUSING_HIGH, 0)
    body = ease(body.solids()[0], bed(body)) - cyl(18.5, -HOUSING_HIGH - 5, 0) - cyl(bearing_od / 2 + BEARING_FIT, seat_dz, 1)
    for x, y in HOUSING_BOLTS:
        body -= cyl(2.75, -HOUSING_HIGH - 5, 1, x, y)
    return body


@lru_cache(maxsize=None)
def _motor_parts(pg5_length: float) -> tuple:
    gearbox = box(-21, 21, -21, 21, 0, 24) + cyl(11, -2, 1)
    for x, y in NEMA17_BOLTS:
        gearbox -= cyl(1.5, -1, 6, x, y)
    shaft = cyl(4, -20, -2) - box(3, 6, -5, 5, -21, -5)
    body = box(-21, 21, -21, 21, 24, pg5_length)
    hubs = [tube(12.5, 4.05, z, z + 10) for z in (-32, -17)]
    spider = tube(12.5, 4.5, -22, -17)
    return gearbox, shaft, body, hubs[0], hubs[1], spider


def _motor(cfg: SorterConfig) -> list:
    """NEMA 17 with its planetary gearbox, upright on the feeder plate, and the jaw coupler inside the hole of the plate and the core."""
    top = cfg.feeder_plate_top
    shift = Location((0, 0, top))
    gearbox, shaft, body, h0, h1, spider = _motor_parts(cfg.pg5_length)
    motor = module("nema17_pg5", [part(gearbox.moved(shift), "nema17_pg5_gearbox", "aluminium"), part(shaft.moved(shift), "nema17_pg5_shaft", "steel"),
                                  part(body.moved(shift), "nema17_pg5_motor", "motor")])
    coupler = module("jaw_coupler", [part(h0.moved(shift), "jaw_coupler_hub", "aluminium"), part(spider.moved(shift), "jaw_coupler_spider", "rubber"), part(h1.moved(shift), "jaw_coupler_hub", "aluminium")])
    high = WASHER["washer"][3][1]
    bolts = [s for x, y in NEMA17_BOLTS for s in (washer((x, y, cfg.under_plate), (0, 0, -1)), cap_screw((x, y, cfg.under_plate - high), (0, 0, 1), 10))]
    return [motor, coupler, group("motor_bolts", bolts)]


@lru_cache(maxsize=None)
def _index_sensor_local(low: float) -> tuple:
    """`low` is the lower end of the flag over the ear."""
    r = FLAG_R
    pcb = box(r - 6, r + 10, -18, 18, 0, 1.6)
    for s in (-1, 1):
        pcb -= cyl(1.6, -1, 3, SENSOR_BOLTS[0], s * SENSOR_BOLTS[1])
    body = box(r - 8, r + 8, -3.2, 3.2, 1.6, low + 6) - box(r - 2.5, r + 2.5, -4, 4, low - 2, low + 7)
    return pcb, body


def _index_sensor(cfg: SorterConfig) -> Compound:
    """Slotted optical switch on the ear of the lower housing. The flag under the lowest shelf passes through its 5 mm slot once a turn."""
    ear = cfg.base_top + FOOT
    shift = Location((0, 0, ear))
    pcb, body = _index_sensor_local(round(cfg.bottom_bearing_z + cfg.journal_top - FLAG_LOW - ear, 6))
    return module("index_sensor", [part(pcb.moved(shift), "index_sensor_pcb", "pcb"), part(body.moved(shift), "index_sensor_switch", "chip")])


def _base_bolts(cfg: SorterConfig) -> list:
    """Of the lower housing, into the upper slot of its beam, and of the index sensor, with their nuts under the ear."""
    out, half = [], cfg.ext / 2
    for s in (-1, 1):
        out += t_slot_bolt((0, s * FOOT_BOLT, cfg.feet + half), (0, 0, 1), (0, 1, 0), half + FOOT)
        out += bolted((SENSOR_BOLTS[0], s * SENSOR_BOLTS[1], cfg.base_top + FOOT + 1.6), (0, 0, -1), 12, grip=1.6 + FOOT)
    return out


def build_drive(cfg: SorterConfig) -> Compound:
    """Stationary half of the drive; its revolute joint carries the drum."""
    seat = cfg.ext / 2 + HOUSING_HIGH
    drive = group("shaft_and_drive", [
        *_motor(cfg), bearing_6204(cfg, cfg.bottom_bearing_z), _bottom_housing(cfg), bearing_6204(cfg, top_bearing_z(cfg)), _top_housing(cfg),
        _index_sensor(cfg), group("base_bolts", _base_bolts(cfg)),
        group("housing_bolts", [s for x, y in HOUSING_BOLTS for s in t_slot_bolt((x, y, cfg.under_plate - cfg.ext / 2), (0, 0, -1), (0, 1, 0), seat)])])
    RigidJoint("mount", drive, Location((0, 0, 0)))
    RevoluteJoint("drum_axis", drive, axis=Axis.Z, angular_range=(-360, 360))
    return drive
