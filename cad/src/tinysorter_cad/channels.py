"""The V2 C-channels C3 and C4 over the feeder plate, and the laser-cut stand of C3.

The channels are space claims, not printable parts. Their sizes and distances were measured once from the public Sorter V2 assembly
and are kept here as plain numbers, so the package never needs the original CAD files. The chain is swung round so that both stay
over the plate. Local frame: origin on the chute centre line at the top of the feeder plate.
"""

from copy import copy
from functools import lru_cache
from math import cos, radians, sin

from build123d import Compound, Cone, Location, Plane, Pos, Rot, Vector

from .core import MID, MIN, box, cyl, group, part, tube
from .panels import Kit, upright
from .params import SorterConfig, polar

NAMES = ("C3", "C4")
C4_TO_DROP, C3_TO_C4 = 117.1, 200.5  # centre distances
LAMP = (178.0, 208.0)  # both ends of the camera ring, over the base of a channel
# Radius and bearing of the motors from their channels. That of C4 stands under C3, and that of C3 hangs beside its stand
MOTOR_SPOTS = {"C3": (55, 180.0), "C4": (150, 162.0)}
MASTS = {"C3": 160.0, "C4": 138.6}  # bearing of the masts of the cameras: inside the edges of the plate

# The rim of the V2 stator has dovetail grooves every 360/14 deg, 28.4 deg from the middle of the exit on; the adapters slide into
# these three, clear of C4 and its motor. Angles from the exit.
GROOVES = (54.1, 131.3, 259.8)
LEG_RADIUS = 109.5  # of the 20 x 20 mm socket of an adapter
SKIRT, ROOF = 20.0, 2.0  # an adapter reaches this far below the channel; its roof is 2 mm
KEY = 50.0  # height of the loose cross pieces


def channel_center(cfg: SorterConfig, name: str) -> Vector:
    c4 = Vector(*polar(C4_TO_DROP, cfg.c4_bearing), 0)
    return c4 if name == "C4" else c4 + Vector(*polar(C3_TO_C4, cfg.c3_bearing), cfg.c3_drop)


def exit_angle(cfg: SorterConfig, name: str) -> float:
    """Bearing in which a channel hands over: towards the next one, or the chute."""
    return (cfg.c3_bearing if name == "C3" else cfg.c4_bearing) + 180


def travel(cfg: SorterConfig, name: str, landing: tuple[float, float] | None = None) -> float:
    """Degrees a piece rides round a channel, clockwise, from where it lands to the exit."""
    c = channel_center(cfg, name)
    before = channel_center(cfg, "C3")
    x, y = landing or (before.X, before.Y)
    way = Vector(x - c.X, y - c.Y, 0)
    return (way.get_signed_angle(Vector(1, 0, 0), Vector(0, 0, -1)) - exit_angle(cfg, name)) % 360


def build_channel(cfg: SorterConfig, name: str) -> Compound:
    """Envelope of one V2 channel with its rotor, motor, camera ring and lamp."""
    parts = _build_channel(name, cfg.channel_od, cfg.channel_height, cfg.outlet, cfg.c3_drop, cfg.c4_bearing, cfg.c3_bearing)
    return group(name.lower(), [copy(s) for s in parts])


@lru_cache(maxsize=None)
def _build_channel(name: str, od: float, h: float, outlet: float, c3_drop: float, c4_bearing: float, c3_bearing: float) -> tuple:
    cfg = SorterConfig(channel_od=od, channel_height=h, outlet=outlet, c3_drop=c3_drop, c4_bearing=c4_bearing, c3_bearing=c3_bearing)
    c, angle = channel_center(cfg, name), exit_angle(cfg, name)
    r, z = od / 2, c.Z
    stator = tube(r, r - 3, z, z + h, c.X, c.Y) + cyl(r - 1, z, z + 3, c.X, c.Y)
    if name == "C4":
        a = outlet
        opening = box(-a, a, -a, a, -1, h + 1)
    else:
        opening = Pos(c.X, c.Y, 0) * Rot(0, 0, angle) * box(99.5, r + 2, -36, 36, z - 1, z + h + 1)
    stator = (stator - opening).solids().sort_by(lambda s: s.volume)[-1]
    rotor = cyl(99, z + 10, z + 18, c.X, c.Y) + Pos(c.X, c.Y, z + 18) * Cone(40, 12, 22, align=(MID, MID, MIN))
    x, y = polar(*MOTOR_SPOTS[name])
    top = z or 40.0
    parts = [part(stator, f"{name}_stator", "feeder"), part(rotor, f"{name}_rotor", "feeder_rotor"),
             part(box(c.X + x - 21, c.X + x + 21, c.Y + y - 21, c.Y + y + 21, top - 40, top), f"{name}_nema17", "motor")]
    for a in GROOVES if z else ():  # the tang above the seat is left out, as the envelope has no grooves
        clip = box(93, 127, -16.5, 16.5, z - SKIRT, z)
        clip -= box(LEG_RADIUS - 10, LEG_RADIUS + 10, -10, 10, z - SKIRT - 1, z - ROOF)
        parts.append(part(Pos(c.X, c.Y, 0) * Rot(0, 0, angle + a) * clip, f"{name}_adapter", "feeder"))
    parts.append(part(tube(75, 55, z + LAMP[0], z + LAMP[1], c.X, c.Y), f"{name}_camera_ring", "feeder"))
    x, y = polar(r + 7, MASTS[name])
    arm = Pos(c.X, c.Y, 0) * Rot(0, 0, MASTS[name]) * box(75, r + 7, -5, 5, z + 185, z + 200)
    parts.append(part(cyl(7, 0, z + 200, c.X + x, c.Y + y) + arm, f"{name}_camera_mast", "feeder"))
    return tuple(parts)


# Laser-cut stand -------------------------------------------------------------------

def _tongue(turn: float, t: float) -> float:
    """Half the width of a cross of boards `t` thick that fills a 20 mm square socket at an angle to it."""
    a = radians(turn)
    return (20 - t * sin(a)) / cos(a) / 2 - 0.2


def _legs(low: float, end: float, legs, shoulder: float, top: float) -> list:
    """Outline of an upright panel with a tongue over each leg, given as (place, half width)."""
    points = [(low, 0), (end, 0), (end, shoulder)]
    for x, w in sorted(legs, reverse=True):
        points += [(x + w, shoulder), (x + w, top), (x - w, top), (x - w, shoulder)]
    return [*points, (low, shoulder)]


def stand(cfg: SorterConfig) -> Kit:
    return _stand(cfg.c3_drop, cfg.c4_bearing, cfg.c3_bearing, cfg.deck_ply, cfg.feeder_plate_thickness, cfg.dry_fit)


@lru_cache(maxsize=None)
def _stand(c3_drop: float, c4_bearing: float, c3_bearing: float, deck_ply: float, plate_t: float, dry_fit: float) -> Kit:
    """Two panels that meet in a T, screwed to the feeder plate from below, and a short key halved
    into them under each of the three adapters. Panel and key end in a cross-shaped tongue that fills
    the socket of the V2 adapter, as a 20 x 20 mm leg would; the adapter in turn locks the key."""
    cfg = SorterConfig(c3_drop=c3_drop, c4_bearing=c4_bearing, c3_bearing=c3_bearing, deck_ply=deck_ply, feeder_plate_thickness=plate_t, dry_fit=dry_fit)
    c, t, wide = channel_center(cfg, "C3"), deck_ply, 17.0
    kit = Kit(cfg, Location((c.X, c.Y, 0), (0, 0, exit_angle(cfg, "C3"))))
    one, two, far = (Vector(*polar(LEG_RADIUS, a), 0) for a in GROOVES)
    top, shoulder = c.Z - ROOF, c.Z - SKIRT - 0.5
    along = (one - two).normalized()
    foot = two + along * (far - two).dot(along)  # where the second panel meets the first
    bearing = along.get_signed_angle(Vector(1, 0, 0), Vector(0, 0, -1))
    w1, w2, w3 = (_tongue(abs((a - bearing + 45) % 90 - 45), t) for a in GROOVES)

    span, reach = (one - two).length, (far - foot).length
    cross = kit.board("c3_stand_cross", t, upright(two, one, t),
                      _legs(-wide, span + wide, [(0, w2), (span, w1)], shoulder, top))
    long = kit.board("c3_stand_long", t, upright(foot, far, t),
                     _legs(t / 2, reach + wide, [(reach, w3)], shoulder, top))
    # cables of motor and camera come down here to the feeder plate
    for board, x in ((cross, 0.38 * span), (long, 0.5 * reach)):
        board.zip_tie(x, 0.5 * shoulder)
    kit.join(cross, long, foot, foot + Vector(0, 0, shoulder), screws=(shoulder / 2,),
             tabs=(shoulder * 0.2, shoulder * 0.8))
    kit.join(kit.plate, cross, two, one, screws=(35, -75))  # beside the gantry beam
    kit.join(kit.plate, long, foot, far, screws=(45, -45))
    for at, host, w in ((two, cross, w2), (one, cross, w1), (far, long, w3)):
        side = host.plane.z_dir * wide
        base = upright(at - side, at + side, t)
        piece = kit.board("stand_key", t, Plane(origin=base.origin + Vector(0, 0, top - KEY), x_dir=base.x_dir,
                                                z_dir=base.z_dir),
                          _legs(0, 2 * wide, [(wide, w)], shoulder - top + KEY, KEY))
        kit.lap(piece, host, at.X, at.Y, top - KEY / 2, top)
    return kit
