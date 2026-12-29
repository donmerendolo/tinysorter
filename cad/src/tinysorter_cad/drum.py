"""Everything that rotates: shaft, both journals, shelves, hubs and bins.

One straight 2020 profile, clamped between two printed journals of 19.9 mm that turn in 6204 bearings. Each level is a round
shelf of two equal halves that lies on a printed hub on the shaft, under a ring that clamps both. Nothing is glued, tapped or drilled in aluminium.
"""

from copy import copy
from functools import lru_cache

from build123d import Axis, Circle, Compound, Face, Location, Plane, Pos, RigidJoint, Rot, Solid, extrude, loft

from .bins import bin_centers, bin_solid
from .core import bed, bolted, box, cyl, ease, extrusion, group, part, polygon, prism, shaft_bore, t_slot_bolt, tube
from .panels import outline
from .params import SorterConfig, polar

DOWN = Axis((0, 0, 0), (0, 0, -1))
SLEEVE, SEAT = 22.0, 16.0  # radius of what is clamped to the shaft, and distance of the two flats under its washers
CLAMP_UP = 4.4  # height of the clamp screws of the lower journal over the end of the shaft
JOURNAL_PLAY = 0.05  # on the radius: 19.9 mm in a bore of 20
PYRAMID = 10.2  # height of the 45 deg roof over a square bore of 20.4 mm
ROOF_AT = 0.4  # that roof ends this far short of its tip
SHOULDER = 13.0  # radius: touches only the inner ring of the bearing
HUB_FLANGE, HUB_HIGH = 6.0, 21.0  # thickness of the flange under a shelf, and the whole height of a hub
HUB_RIB, RIBS_AT = 37.0, (60, 120, 240, 300)  # radius from which the ribs under the flange run to the sleeve at 45 deg, and their directions: between the bolts
SHELF_BOLT, BOLTS_AT = 33.0, (30, 90, 150, 210, 270, 330)  # radius and directions of the M5 bolts of a shelf, three for each half
SEAT_DEEP, SEAT_R = 4.0, 6.0  # what is left of a flange over a nut, and radius of the pocket under it
RING = (26.0, 40.0, 4.0)  # clamp ring on a shelf: both radii and its thickness
SHELF_SCREW = 20
FLAG_R, FLAG_WIDE, FLAG_LOW = 38.0, 8.0, 21.0  # middle radius of the index flag, its width, and its lower end under the lowest shelf
FLAG_AT = -60.0  # its direction, between two nuts,  with the drum at 0 deg
COUPLING_SHAFT = 30.0  # D-shaft of 8 mm between top journal and coupler
TONGUE = (112.0, 9.0, 12.0)  # radius of the dovetail in the seam of a shelf, how far it reaches, and half its widest side
SEAM_STEP = (165.0, 5.0)  # beyond this radius the seam runs this far beside the axis, round the slot of the clip that stands there
# Bin clip, in the frame of its wall (x out from the axis, z = 0 on the shelf). Seen from above a T: the fin parts two bins, and the stop holds both in.
# The tab under the fin is no larger than the fin, so the clip prints upside down without any overhang
CLIP_FIN, CLIP_TAB, CLIP_HIGH = (2.0, 172.0), (173.0, 184.0), 4.5  # thickness and inner end of the fin, ends of the tab, height
HUB_CLAMP = -HUB_FLANGE - 7.5  # height of the screws that clamp a hub, under its shelf
CLIP_STOP = 6.0  # half the width of the stop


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


def _shelf_bolts() -> list[tuple[float, float]]:
    return [polar(SHELF_BOLT, a) for a in BOLTS_AT]


def _flange(radius: float) -> Solid:
    """What a shelf lies on, its top at z = 0, with a pocket for every nut."""
    body = cyl(radius, -HUB_FLANGE, 0)
    return ease(body.solids()[0], bed(body, DOWN))


def _bolt_cuts(low: float) -> list:
    return [c for x, y in _shelf_bolts() for c in (cyl(2.75, -HUB_FLANGE - 1, 1, x, y), cyl(SEAT_R, low, -SEAT_DEEP, x, y))]


def bottom_journal(cfg: SorterConfig) -> Solid:
    return copy(_bottom_journal(cfg.bottom_bearing_z, cfg.bearing_width, cfg.bearing_id, cfg.journal_top, cfg.hub_radius, shaft_z(cfg)[0]))


@lru_cache(maxsize=None)
def _bottom_journal(zb: float, bearing_width: float, bearing_id: float, journal_top: float, hub_radius: float, end: float) -> Solid:
    """Carries the drum on the inner ring of the lower bearing, the lowest shelf on its flange, and the flag of the index sensor.
    Printed upside down on that flange. The heads of both shaft clamps reach a little into it."""
    top, seat, screw = zb + journal_top, zb + bearing_width, end + CLAMP_UP
    body = Pos(0, 0, top) * _flange(hub_radius) + cyl(SLEEVE, seat + 1.5, top - 1)
    body -= [box(*sorted((s * SEAT, s * 60)), -30, 30, seat, top - HUB_FLANGE) for s in (-1, 1)]
    body -= [box(*sorted((s * SEAT, s * 38)), -6, 6, seat, screw + 5.2) for s in (-1, 1)]
    body += cyl(SHOULDER, seat, seat + 2) + cyl(bearing_id / 2 - JOURNAL_PLAY, zb + 0.5, seat + 1)
    body += Rot(0, 0, FLAG_AT) * box(FLAG_R - 1.5, FLAG_R + 1.5, -FLAG_WIDE / 2, FLAG_WIDE / 2, top - FLAG_LOW, top - 1)
    body -= shaft_bore(end, top + 1) + _roof(end, -1)
    body -= [*(Pos(0, 0, top) * c for c in _bolt_cuts(-HUB_FLANGE - 1)), *_clamp(screw)[1]]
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


def shelf_hub(cfg: SorterConfig) -> Solid:
    return copy(_shelf_hub(cfg.hub_radius))


@lru_cache(maxsize=None)
def _shelf_hub(hub_radius: float) -> Solid:
    """Flange under a shelf and the sleeve that is clamped to the shaft, with ribs between them; z = 0 under the shelf. Printed upside down."""
    rib = prism([(SLEEVE - 2, 1 - HUB_FLANGE), (HUB_RIB, 1 - HUB_FLANGE), (HUB_RIB, -HUB_FLANGE), (SLEEVE, SLEEVE - HUB_RIB - HUB_FLANGE), (SLEEVE - 2, SLEEVE - HUB_RIB - HUB_FLANGE)],
                Plane.XZ, 2.5, both=True)
    body = _flange(hub_radius) + cyl(SLEEVE, -HUB_HIGH, -1)
    body += [Rot(0, 0, a) * rib for a in RIBS_AT]
    body -= [box(*sorted((s * SEAT, s * 60)), -7, 7, -HUB_HIGH - 9, -HUB_FLANGE) for s in (-1, 1)]
    body -= [shaft_bore(-HUB_HIGH - 9, 1), *_clamp(HUB_CLAMP)[1], *_bolt_cuts(-HUB_HIGH - 9)]
    return part(body, "shelf_hub", "print")


@lru_cache(maxsize=1)
def shelf_clamp_ring() -> Solid:
    """On a shelf, over the seam: with the hub under it, it makes one stiff plate of both halves."""
    inner, outer, high = RING
    body = tube(outer, inner, 0, high).solids()[0]
    body = ease(body, bed(body))
    return part(body - [cyl(2.75, -1, high + 1, x, y) for x, y in _shelf_bolts()], "shelf_clamp_ring", "print")


@lru_cache(maxsize=None)
def bin_clip(r_out: float, stop: float) -> Solid:
    """One for every wall between two bins, all alike: pressed into the shelf by hand. A bin lifts out over it."""
    (t, a), (b, c), r_in = CLIP_FIN, CLIP_TAB, r_out - stop + 0.1
    fin = box(a, r_in + 1, -t / 2, t / 2, 0, CLIP_HIGH) + box(b, c, -t / 2, t / 2, -5.8, 1)
    end = prism([(r_in, -CLIP_STOP), (r_out + 1, -CLIP_STOP), (r_out + 1, CLIP_STOP), (r_in, CLIP_STOP)], Plane.XY, CLIP_HIGH) & cyl(r_out, 0, CLIP_HIGH)
    return part(fin + end, "bin_clip", "print")


def shelf_half(cfg: SorterConfig, level: int) -> Face:
    return _shelf_half(cfg.bin_counts[level - 1], cfg.drum_outer_radius, cfg.joint_fit, cfg.clip_fit)


@lru_cache(maxsize=None)
def _shelf_half(count: int, r: float, fit: float, clip_fit: float) -> Face:
    """One half of a shelf; the other is the same piece turned by 180 deg. A dovetail and its socket lock the seam, which lies
    under walls of the bins. Near the rim it steps aside, so that the clip of that wall also has a slot in one piece of wood."""
    at, long, half = TONGUE
    x, step = SEAM_STEP

    def dovetail(x, up, play):
        return outline([(x - half + 4 - play, -1 * up), (x + half - 4 + play, -1 * up), (x + half + play, up * (long + play)), (x - half - play, up * (long + play))], 0, 0)

    f = fit / 2
    edge = [(-r - 1, step + f), (-x + f, step + f), (-x + f, f), (x + f, f), (x + f, -step + f), (r + 1, -step + f), (r + 1, r + 1), (-r - 1, r + 1)]
    face = Circle(r).face() & polygon(edge)
    face = face.face().fuse(dovetail(at, -1, 0)).cut(dovetail(-at, 1, fit))
    cuts = [polygon([(-10.2, -10.2), (10.2, -10.2), (10.2, 10.2), (-10.2, 10.2)])]
    cuts += [Pos(px, py) * Circle(2.75).face() for px, py in _shelf_bolts() if py > 0]
    w, (b, c) = CLIP_FIN[0] / 2 + clip_fit, CLIP_TAB
    slot = [(b - clip_fit, -w), (c + clip_fit, -w), (c + clip_fit, w), (b - clip_fit, w)]
    cuts += [polygon(slot).rotate(Axis.Z, 360 / count * i) for i in range(count) if 360 / count * i < 180]
    return face.cut(*cuts).clean().face()


def _shelf(cfg: SorterConfig, level: int) -> list:
    halves, clips, ring, hub, screws = _shelf_cached(cfg.bin_counts[level - 1], cfg.drum_outer_radius, cfg.joint_fit, cfg.clip_fit, cfg.clip_stop, cfg.deck_ply, cfg.hub_radius)
    under = [] if level == cfg.levels else [copy(hub), *(copy(s) for s in _clamped(cfg.deck_ply))]
    return [*(copy(s) for s in halves), group("bin_clips", [copy(s) for s in clips]), copy(ring), *under[:1],
            group("shelf_screws", [*under[1:], *(copy(s) for s in screws)])]


@lru_cache(maxsize=None)
def _clamped(t: float) -> tuple:
    """Screws of a hub under a shelf of that thickness, whose top is z = 0."""
    return tuple(_clamp(HUB_CLAMP - t)[0])


@lru_cache(maxsize=None)
def _shelf_cached(count: int, r: float, fit: float, clip_fit: float, stop: float, t: float, hub_radius: float) -> tuple:
    """Two halves, clips, clamp ring, hub and fasteners of a level; z = 0 under its bins. The lowest shelf lies on the flange of the journal instead of a hub."""
    half = Pos(0, 0, -t) * extrude(_shelf_half(count, r, fit, clip_fit), amount=t)
    halves = tuple(part(Rot(0, 0, a) * half, "shelf_half", "ply") for a in (0, 180))
    clips = tuple(part(Rot(0, 0, 360 / count * i) * bin_clip(r, stop), "bin_clip", "print") for i in range(count))
    screws = [s for x, y in _shelf_bolts() for s in bolted((x, y, RING[2]), (0, 0, -1), SHELF_SCREW, 5, grip=RING[2] + t + SEAT_DEEP)]
    return halves, clips, copy(shelf_clamp_ring()), part(Pos(0, 0, -t) * _shelf_hub(hub_radius), "shelf_hub", "print"), tuple(screws)


def _rotor(cfg: SorterConfig) -> Compound:
    z0, z1 = shaft_z(cfg)
    clamps = [s for z in (z0 + CLAMP_UP, top_sleeve(cfg)[0] + 8) for s in _clamp(z)[0]]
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
