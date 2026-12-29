"""The V2 C-channels C3 and C4 over the feeder plate, and the laser-cut stand of C3.

The channels are space claims, not printable parts. Their sizes and distances were measured once from the public Sorter V2 assembly
and STLs, and are kept here as plain numbers, so the package never needs the original CAD files. Each channel is turned as a whole, so that both
stay over the plate, both run clockwise, and all that leaves C4 falls into the chute. Local frame: the axis of the drum at the top of the feeder plate.
"""

from copy import copy
from functools import lru_cache
from math import cos, radians, sin

from build123d import Compound, Cone, Location, Plane, Pos, Rot, Solid, Vector

from .core import MID, MIN, box, cyl, group, part, prism, tube
from .panels import AUX, Kit, disc, upright
from .params import SorterConfig, polar

NAMES = ("C3", "C4")
C3_TO_C4 = 200.5  # between their axes
EXIT = 22.0  # half the angle over which wall and floor of the stator are open at the exit
RIM, STATOR = 102.5, 117.0  # radius of the finned rotor, and of the inside of the wall of the stator: pieces drop between them
LAMP = (178.0, 208.0)  # both ends of the camera ring, over the base of a channel
# Radius of the motors from the axes of their channels, bearing from the exit, and how far their sides are turned from it. That of C4 stands under C3,
# and that of C3 hangs beside its stand
MOTOR_SPOTS = {"C3": (55, 180.0, 0.0), "C4": (150, 203.4, 41.4)}
MASTS = {"C3": 176.0, "C4": 40.0}  # bearing of the masts of the cameras in the machine: inside the edges of the plate

# The rim of the V2 stator has dovetail grooves every 360/14 deg, 28.4 deg from the middle of the exit on; the adapters slide into
# these three, clear of C4 and its motor. Angles from the exit.
GROOVES = (54.1, 131.3, 259.8)
LEG_RADIUS = 109.5  # of the 20 x 20 mm socket of an adapter
SKIRT, ROOF = 20.0, 2.0  # an adapter reaches this far below the channel; its roof is 2 mm
KEY = 50.0  # height of the loose cross pieces


def channel_center(cfg: SorterConfig, name: str) -> Vector:
    c4 = Vector(*cfg.from_chute(*cfg.c4_at), 0)
    return c4 if name == "C4" else c4 + Vector(*polar(C3_TO_C4, cfg.c3_bearing), cfg.c3_drop)


def exit_angle(cfg: SorterConfig, name: str) -> float:
    """Bearing in which a channel hands over: towards the next one, or the chute."""
    return cfg.c3_bearing - 180 if name == "C3" else cfg.chute_angle + cfg.c4_exit


def travel(cfg: SorterConfig, name: str, landing: tuple[float, float] | None = None) -> float:
    """Degrees a piece rides round a channel, clockwise, from where it lands to the exit."""
    c = channel_center(cfg, name)
    before = channel_center(cfg, "C3")
    x, y = landing or (before.X, before.Y)
    way = Vector(x - c.X, y - c.Y, 0)
    return (way.get_signed_angle(Vector(1, 0, 0), Vector(0, 0, -1)) - exit_angle(cfg, name)) % 360


def exit_arc(cfg: SorterConfig, name: str = "C4", inner: float = RIM, outer: float = STATOR, z0: float = 0.0, z1: float = 1.0) -> Solid:
    """What is open in the stator at its exit, by default all of the gap between rotor and wall through which C4 drops its pieces."""
    c, middle, n = channel_center(cfg, name), exit_angle(cfg, name), 22
    turns = [middle - EXIT + 2 * EXIT * k / n for k in range(n + 1)]
    points = [polar(inner, a) for a in turns] + [polar(outer, a) for a in turns[::-1]]
    return Pos(c.X, c.Y, c.Z) * prism(points, Plane.XY.offset(z0), z1 - z0)


def build_channel(cfg: SorterConfig, name: str) -> Compound:
    """Envelope of one V2 channel with its rotor, motor, camera ring and lamp."""
    parts = _build_channel(name, cfg.channel_od, cfg.channel_height, cfg.c3_drop, cfg.chute_angle, cfg.c4_at, cfg.c4_exit, cfg.c3_bearing)
    return group(name.lower(), [copy(s) for s in parts])


@lru_cache(maxsize=None)
def _build_channel(name: str, od: float, h: float, c3_drop: float, chute_angle: float, c4_at: tuple, c4_exit: float, c3_bearing: float) -> tuple:
    cfg = SorterConfig(channel_od=od, channel_height=h, c3_drop=c3_drop, chute_angle=chute_angle, c4_at=c4_at, c4_exit=c4_exit, c3_bearing=c3_bearing)
    c, angle = channel_center(cfg, name), exit_angle(cfg, name)
    r, z = od / 2, c.Z
    if name == "C4":  # as on the V2 parts: a floor outside the rotor alone, and one notch through floor and wall
        stator = tube(r, STATOR, z, z + h, c.X, c.Y) + tube(r - 1, RIM + 0.5, z, z + 3, c.X, c.Y)
        opening = exit_arc(cfg, name, RIM - 5, r + 5, -1, h + 1)
        rotor = cyl(RIM, z + 16, z + 19, c.X, c.Y) + Pos(c.X, c.Y, z + 19) * Cone(85, 20, 26, align=(MID, MID, MIN))
        rotor += [Pos(c.X, c.Y, 0) * Rot(0, 0, angle + 36 + 72 * k) * box(15, RIM - 2, -1.5, 1.5, z + 17, z + 65) for k in range(5)]
    else:
        stator = tube(r, r - 3, z, z + h, c.X, c.Y) + cyl(r - 1, z, z + 3, c.X, c.Y)
        opening = Pos(c.X, c.Y, 0) * Rot(0, 0, angle) * box(99.5, r + 2, -36, 36, z - 1, z + h + 1)
        rotor = cyl(99, z + 10, z + 18, c.X, c.Y) + Pos(c.X, c.Y, z + 18) * Cone(40, 12, 22, align=(MID, MID, MIN))
    stator = (stator - opening).solids().sort_by(lambda s: s.volume)[-1]
    far, bearing, turned = MOTOR_SPOTS[name]
    x, y = polar(far, angle + bearing)
    top = z or 40.0
    motor = Pos(c.X + x, c.Y + y, 0) * Rot(0, 0, angle + turned) * box(-21, 21, -21, 21, top - 40, top)
    parts = [part(stator, f"{name}_stator", "feeder"), part(rotor, f"{name}_rotor", "feeder_rotor"), part(motor, f"{name}_nema17", "motor")]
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
    return _stand(cfg.c3_drop, cfg.chute_angle, cfg.c4_at, cfg.c3_bearing, cfg.deck_ply, cfg.feeder_plate_thickness, cfg.dry_fit)


@lru_cache(maxsize=None)
def _stand(c3_drop: float, chute_angle: float, c4_at: tuple, c3_bearing: float, deck_ply: float, plate_t: float, dry_fit: float) -> Kit:
    """Two panels that meet in a T, screwed to the feeder plate from below, and a short key halved
    into them under each of the three adapters. Panel and key end in a cross-shaped tongue that fills
    the socket of the V2 adapter, as a 20 x 20 mm leg would; the adapter in turn locks the key."""
    cfg = SorterConfig(c3_drop=c3_drop, chute_angle=chute_angle, c4_at=c4_at, c3_bearing=c3_bearing, deck_ply=deck_ply, feeder_plate_thickness=plate_t, dry_fit=dry_fit)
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
    for board, x in ((cross, 0.72 * span), (long, 0.5 * reach)):
        board.zip_tie(x, 0.5 * shoulder)
    for board, places in ((cross, (0.05 * span, 0.88 * span)), (long, (0.25 * reach, 0.72 * reach))):  # spare holes
        for x in places:
            board.cuts.append(disc(AUX, x, 0.62 * shoulder))
    kit.join(cross, long, foot, foot + Vector(0, 0, shoulder), screws=(shoulder / 2,),
             tabs=(shoulder * 0.2, shoulder * 0.8))
    kit.join(kit.plate, cross, two, one, screws=(35, 62), tabs=(9, 85))  # beside the gantry beam
    kit.join(kit.plate, long, foot, far, screws=(45, -45), tabs=(20, -70))
    for at, host, w in ((two, cross, w2), (one, cross, w1), (far, long, w3)):
        side = host.plane.z_dir * wide
        base = upright(at - side, at + side, t)
        piece = kit.board("stand_key", t, Plane(origin=base.origin + Vector(0, 0, top - KEY), x_dir=base.x_dir,
                                                z_dir=base.z_dir),
                          _legs(0, 2 * wide, [(wide, w)], shoulder - top + KEY, KEY))
        kit.lap(piece, host, at.X, at.Y, top - KEY / 2, top)
    return kit
