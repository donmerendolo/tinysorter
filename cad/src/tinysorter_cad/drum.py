"""Everything that rotates: shaft, both journals, shelves, hubs and bins.

One straight 2020 profile, clamped between two printed journals of 19.9 mm that turn in 6204 bearings. Each level is a round
shelf of two equal halves that hangs from a printed hub on the shaft. Nothing is glued, tapped or drilled in aluminium.
"""

from copy import copy
from functools import lru_cache
from math import cos, radians, sin

from build123d import Axis, Circle, Compound, Face, Location, Plane, Pos, RigidJoint, Rot, Solid, extrude, loft

from .bins import RIB, RIB_TAB, bin_centers, bin_solid
from .core import bed, bolted, box, cyl, ease, extrusion, group, part, polygon, shaft_bore, t_slot_bolt
from .panels import outline
from .params import SorterConfig

DOWN = Axis((0, 0, 0), (0, 0, -1))
SLEEVE, SEAT = 22.0, 16.0  # radius of what is clamped to the shaft, and distance of the two flats under its washers
JOURNAL_PLAY = 0.05  # on the radius: 19.9 mm in a bore of 20
PYRAMID = 10.2  # height of the 45 deg roof over a square bore of 20.4 mm
ROOF_AT = 0.4  # that roof ends this far short of its tip
SHOULDER = 13.0  # radius: touches only the inner ring of the bearing
HUB_FLANGE, HUB_HIGH = 5.0, 19.0  # thickness of the flange of a hub, and its whole height
HUB_BOLT = 32.0  # radius of the four M3 bolts through shelf and flange, two for each half
FLAG_R, FLAG_WIDE, FLAG_LOW = 38.0, 8.0, 21.0  # middle radius of the index flag, its width, and its lower end under the lowest shelf
FLAG_AT = -90.0  # its direction with the drum at 0 deg
COUPLING_SHAFT = 30.0  # D-shaft of 8 mm between top journal and coupler
TONGUE = (112.0, 9.0, 12.0)  # radius of the dovetail in the seam of a shelf, how far it reaches, and half its widest side


def shaft_z(cfg: SorterConfig) -> tuple[float, float]:
    """Both ends of the 2020 profile, each on the 45 deg roof inside a journal."""
    return cfg.bottom_bearing_z + cfg.bearing_width + 7.5, top_sleeve(cfg)[1] - 12.8


def top_bearing_z(cfg: SorterConfig) -> float:
    """Underside of the upper bearing."""
    return cfg.under_plate - 41.6


def top_sleeve(cfg: SorterConfig) -> tuple[float, float]:
    """Lower and upper end of the clamped part of the top journal. It stays clear of the floor under the bearing, which so carries no weight."""
    top = top_bearing_z(cfg) - 3.6
    return top - 32.0, top


def _clamp(z: float) -> tuple[list, list]:
    """Two M5 screws into T-nuts in opposite slots of the shaft, and the cutters for them."""
    ways = [(1, 0, 0), (-1, 0, 0)]
    return ([s for way in ways for s in t_slot_bolt((0, 0, z), way, (0, 0, 1), SEAT)],
            [Plane(origin=(0, 0, z), z_dir=way) * cyl(2.7, 9, SLEEVE + 5) for way in ways])


def _flats(z0: float, z1: float) -> list:
    return [box(*sorted((s * SEAT, s * 60)), -30, 30, z0, z1) for s in (-1, 1)]


def _roof(z: float, up: int) -> Solid:
    """Cutter that closes a square bore at 45 deg, from z upwards or downwards: it needs no support, and the profile stands on it."""
    half, high = PYRAMID, PYRAMID - ROOF_AT

    def square(h, at):
        return Pos(0, 0, at) * polygon([(-h, -h), (h, -h), (h, h), (-h, h)])

    return loft([square(half, z), square(half - high, z + up * high)]).solid()


def bottom_journal(cfg: SorterConfig) -> Solid:
    """Carries the drum on the inner ring of the lower bearing, the lowest shelf on its top face, and the flag of the index sensor.
    Printed upside down on that top face."""
    zb, top = cfg.bottom_bearing_z, cfg.bottom_bearing_z + cfg.journal_top
    seat, end = zb + cfg.bearing_width, shaft_z(cfg)[0]
    body = cyl(SLEEVE, seat + 1.5, top)
    body = ease(body.solids()[0], bed(body, DOWN)) - _flats(seat, top + 1)
    body += cyl(SHOULDER, seat, seat + 2) + cyl(cfg.bearing_id / 2 - JOURNAL_PLAY, zb + 0.5, seat + 1)
    arm = box(0, FLAG_R + 1.5, -FLAG_WIDE / 2, FLAG_WIDE / 2, top - 4, top)
    arm += box(FLAG_R - 1.5, FLAG_R + 1.5, -FLAG_WIDE / 2, FLAG_WIDE / 2, top - FLAG_LOW, top)
    body += Rot(0, 0, FLAG_AT) * arm
    body -= shaft_bore(end, top + 1) + _roof(end, -1)
    for hole in _clamp(end + 4.4)[1]:
        body -= hole
    return part(body, "bottom_journal", "print")


def d_shaft_8(z0: float, z1: float, play: float = 0.0) -> Solid:
    return cyl(4 + play, z0, z1) - box(3 + play, 6, -5, 5, z0 - 1, z1 + 1)


def coupling_z(cfg: SorterConfig) -> tuple[float, float]:
    top = cfg.under_plate - 15.0
    return top - COUPLING_SHAFT, top


def top_journal(cfg: SorterConfig) -> Solid:
    """Turns the shaft into the journal of the upper bearing, in which it may slide, and takes the 8 mm D-shaft of the coupler."""
    low, high = top_sleeve(cfg)
    end = shaft_z(cfg)[1]
    body = cyl(SLEEVE, low, high)
    body = ease(body.solids()[0], bed(body)) - _flats(low - 1, high + 1)
    body += cyl(cfg.bearing_id / 2 - JOURNAL_PLAY, high - 1, top_bearing_z(cfg) + cfg.bearing_width - 0.2)
    body -= shaft_bore(low - 1, end) + _roof(end, 1) + d_shaft_8(coupling_z(cfg)[0], high + 40, 0.05)
    for hole in _clamp(low + 8)[1]:
        body -= hole
    return part(body, "top_journal", "print")


def _hub_bolts() -> list[tuple[float, float]]:
    return [(x * HUB_BOLT * cos(radians(45)), y * HUB_BOLT * sin(radians(45))) for x in (-1, 1) for y in (-1, 1)]


def shelf_hub(cfg: SorterConfig) -> Solid:
    return copy(_shelf_hub(cfg.hub_radius))


@lru_cache(maxsize=None)
def _shelf_hub(hub_radius: float) -> Solid:
    """Flange over a shelf, from which it hangs, and the sleeve that is clamped to the shaft; z = 0 on the shelf."""
    body = cyl(hub_radius, 0, HUB_FLANGE)
    body = ease(body.solids()[0], bed(body)) + cyl(SLEEVE, 1, HUB_HIGH)
    body -= [shaft_bore(-1, HUB_HIGH + 1), *_flats(HUB_FLANGE, HUB_HIGH + 1), *_clamp(HUB_FLANGE + 7.5)[1],
             *(cyl(1.7, -1, HUB_FLANGE + 1, x, y) for x, y in _hub_bolts())]
    return part(body, "shelf_hub", "print")


def shelf_half(cfg: SorterConfig, level: int) -> Face:
    return _shelf_half(cfg.bin_counts[level - 1], cfg.drum_outer_radius, cfg.joint_fit, cfg.ply)


@lru_cache(maxsize=None)
def _shelf_half(count: int, r: float, fit: float, ply: float) -> Face:
    """One half of a shelf; the other is the same piece turned by 180 deg. A dovetail and its socket lock the seam, which lies
    under walls of the bins, never across a rib. The slots take the ribs, one under the middle of every bin."""
    at, long, half = TONGUE

    def dovetail(x, up, play):
        return outline([(x - half + 4 - play, -1 * up), (x + half - 4 + play, -1 * up), (x + half + play, up * (long + play)), (x - half - play, up * (long + play))], 0, 0)

    face = Circle(r).face() & polygon([(-r - 1, fit / 2), (r + 1, fit / 2), (r + 1, r + 1), (-r - 1, r + 1)])
    face = face.face().fuse(dovetail(at, -1, 0)).cut(dovetail(-at, 1, fit))
    cuts = [polygon([(-10.2, -10.2), (10.2, -10.2), (10.2, 10.2), (-10.2, 10.2)])]
    cuts += [Pos(x, y) * Circle(1.7).face() for x, y in _hub_bolts() if y > 0]
    angle = 360 / count
    for a in (angle * (i + 0.5) for i in range(count)):
        if a < 180:
            c, s, w = cos(radians(a)), sin(radians(a)), ply / 2
            cuts.append(polygon([(u * c - v * s, u * s + v * c) for u, v in ((RIB_TAB[0] - 0.05, -w), (RIB_TAB[1] + 0.05, -w), (RIB_TAB[1] + 0.05, w), (RIB_TAB[0] - 0.05, w))]))
    return face.cut(*cuts).clean().face()


def rib_sketch(cfg: SorterConfig) -> Face:
    return _rib_sketch(cfg.ply)


@lru_cache(maxsize=None)
def _rib_sketch(t: float) -> Face:
    """Locating rib as (radius, height over the shelf). It is pressed into its slot until its shoulders stand on the shelf, and is
    flush with the floor of the bin that slides on over it."""
    (a, b), (c, d) = RIB, RIB_TAB
    return outline([(a, 0, 0), (c, 0, 0), (c, -t, 0), (d, -t, 0), (d, 0, 0), (b, 0, 0), (b, t, 1), (a, t, 1)])


def _shelf(cfg: SorterConfig, level: int) -> list:
    halves, ribs, hub, screws = _shelf_cached(cfg.bin_counts[level - 1], cfg.drum_outer_radius, cfg.joint_fit, cfg.ply, cfg.hub_radius)
    return [*(copy(s) for s in halves), group("shelf_ribs", [copy(s) for s in ribs]), copy(hub), group("shelf_screws", [copy(s) for s in screws])]


@lru_cache(maxsize=None)
def _shelf_cached(count: int, r: float, fit: float, t: float, hub_radius: float) -> tuple:
    """Two halves, ribs, hub and fasteners of a level; z = 0 under its bins."""
    half = Pos(0, 0, -t) * extrude(_shelf_half(count, r, fit, t), amount=t)
    halves = tuple(part(Rot(0, 0, a) * half, "shelf_half", "ply") for a in (0, 180))
    rib = extrude(Plane.XZ * _rib_sketch(t), amount=t / 2, both=True)
    angle = 360 / count
    ribs = tuple(part(Rot(0, 0, angle * (i + 0.5)) * rib, "shelf_rib", "ply") for i in range(count))
    screws = _clamp(HUB_FLANGE + 7.5)[0]
    for x, y in _hub_bolts():
        screws += bolted((x, y, -t), (0, 0, 1), 12, grip=t + HUB_FLANGE)
    return halves, ribs, _shelf_hub(hub_radius), tuple(screws)


def _rotor(cfg: SorterConfig) -> Compound:
    z0, z1 = shaft_z(cfg)
    clamps = [s for z in (z0 + 4.4, top_sleeve(cfg)[0] + 8) for s in _clamp(z)[0]]
    return group("shaft_rotor", [
        extrusion((0, 0, z0), "z", round(z1 - z0, 1), "shaft_2020"), bottom_journal(cfg), top_journal(cfg),
        part(d_shaft_8(*coupling_z(cfg)), "coupling_shaft", "steel"), group("journal_screws", clamps)])


def build_drum(cfg: SorterConfig) -> Compound:
    nodes = [_rotor(cfg)]
    for level in range(1, cfg.levels + 1):
        where = Location((0, 0, cfg.level_z(level)))
        solid = bin_solid(cfg, level)
        bins = []
        for i, a in enumerate(bin_centers(cfg, level), start=1):
            one = copy(solid)
            one.location = Location((0, 0, cfg.level_z(level)), (0, 0, a))
            one.label = f"bin_L{level}_{i}"
            bins.append(one)
        shelf = group("shelf", _shelf(cfg, level))
        shelf.location = where
        nodes.append(group(f"level_{level}", [shelf, group("bins", bins)]))
    drum = group("drum", nodes)
    RigidJoint("axis", drum, Location((0, 0, 0)))
    return drum
