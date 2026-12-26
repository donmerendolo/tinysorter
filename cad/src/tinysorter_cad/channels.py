"""The V2 C-channels above the feeder plate, and the laser-cut stands of C2 and C3.

The channels are space claims, not printable parts. Their positions were measured once from the
public Sorter V2 assembly and are kept here as plain numbers, so the package never needs the
original CAD files. V2's channels, drops and centre distances are kept, but the chain is swung
round the plate so that C2, C3 and C4 stand in the same places under either bulk feeder. Local
frame: origin on the chute centre line at the top of the feeder plate.
"""

from functools import lru_cache
from math import cos, hypot, radians, sin

from build123d import Compound, Cone, Location, Plane, Pos, Rot, Vector

from .core import MID, MIN, box, cyl, group, part, tube
from .panels import Kit, upright
from .params import SorterConfig, polar

# Channel centre relative to the point where C4 drops its pieces, and base height, mm
V2_CHANNELS = {
    "C1": ((-155.7, -104.5), 240.0),
    "C2": ((-232.0, 80.9), 160.0),
    "C3": ((-73.2, 203.0), 80.0),
    "C4": ((85.3, 80.2), 0.0),
}
# V2's own legs at 100 mm radius, chosen clear of the lower channels
LEG_ANGLES = {"C1": (24, -102, 174), "C2": (0, 130, -140), "C3": (24, 120, -110), "C4": ()}
MOTOR_SPOTS = {"C1": (55, -60), "C2": (55, -60), "C3": (55, 60), "C4": (150, 60)}  # r, angle

# On the laser-cut stands. The rim of the V2 stator has dovetail grooves every 360/14 deg, 28.4 deg
# from the middle of the exit on; the adapters slide into these three. Angles from the exit.
GROOVES = (79.9, 285.6, 157.0)
LEG_RADIUS = 109.5  # of the 20 x 20 mm socket of an adapter
SKIRT, ROOF = 20.0, 2.0  # an adapter reaches this far below the channel; its roof is 2 mm
KEY = 50.0  # height of the loose cross pieces
STAND_MOTOR = (55, 227.0)  # r, angle from the exit: free of both long panels


def laser_stands(cfg: SorterConfig) -> bool:
    return cfg.feeder != "c1_c4"


def channel_names(cfg: SorterConfig) -> tuple[str, ...]:
    return ("C1", "C2", "C3", "C4") if cfg.feeder == "c1_c4" else ("C2", "C3", "C4")


def _v2_step(a: str, b: str | None) -> float:
    """Centre distance between two chained V2 channels, or from a channel to its drop point."""
    (xa, ya), _ = V2_CHANNELS[a]
    (xb, yb), _ = V2_CHANNELS[b] if b else ((0, 0), 0)
    return hypot(xa - xb, ya - yb)


def channel_center(cfg: SorterConfig, name: str) -> Vector:
    p, after = Vector(0, 0, 0), None
    for step, bearing in zip(("C4", "C3", "C2", "C1"), (*cfg.chain_bearings, cfg.c1_bearing)):
        p += Vector(*polar(_v2_step(step, after), bearing), 0)
        if step == name:
            break
        after = step
    return Vector(p.X, p.Y, V2_CHANNELS[name][1])


def exit_angle(cfg: SorterConfig, name: str) -> float:
    """Bearing in which a channel hands over: towards the next one, or the chute."""
    names = channel_names(cfg)
    i, c = names.index(name) + 1, channel_center(cfg, name)
    drop = channel_center(cfg, names[i]) if i < len(names) else Vector(0, 0, 0)
    return Vector(drop.X - c.X, drop.Y - c.Y, 0).get_signed_angle(Vector(1, 0, 0), Vector(0, 0, -1))


def travel(cfg: SorterConfig, name: str, landing: tuple[float, float] | None = None) -> float:
    """Degrees a piece rides round a channel, clockwise, from where it lands to the exit."""
    c = channel_center(cfg, name)
    if landing is None:
        names = channel_names(cfg)
        before = channel_center(cfg, names[names.index(name) - 1])
        landing = before.X, before.Y
    way = Vector(landing[0] - c.X, landing[1] - c.Y, 0)
    return (way.get_signed_angle(Vector(1, 0, 0), Vector(0, 0, -1)) - exit_angle(cfg, name)) % 360


def build_channel(cfg: SorterConfig, name: str) -> Compound:
    """Envelope of one V2 channel with its rotor, motor, camera ring and lamp."""
    c, angle, stand = channel_center(cfg, name), exit_angle(cfg, name), laser_stands(cfg) and name != "C4"
    r, h, z = cfg.channel_od / 2, cfg.channel_height, c.Z
    stator = tube(r, r - 3, z, z + h, c.X, c.Y) + cyl(r - 1, z, z + 3, c.X, c.Y)
    if name == "C4":
        opening = box(-44, 44, -44, 44, -1, h + 1)
    else:
        opening = Pos(c.X, c.Y, 0) * Rot(0, 0, angle) * box(99.5, r + 2, -36, 36, z - 1, z + h + 1)
    stator = (stator - opening).solids().sort_by(lambda s: s.volume)[-1]
    rotor = cyl(99, z + 10, z + 18, c.X, c.Y) + Pos(c.X, c.Y, z + 18) * Cone(
        40, 12, 22, align=(MID, MID, MIN))
    parts = [part(stator, f"{name}_stator", "feeder"),
             part(rotor, f"{name}_rotor", "feeder_rotor")]
    for a in () if stand else LEG_ANGLES[name]:
        x, y = polar(100, a)
        parts.append(part(cyl(9, 0, z, c.X + x, c.Y + y), f"{name}_leg", "feeder"))
    mr, ma = (STAND_MOTOR[0], STAND_MOTOR[1] + angle) if stand else MOTOR_SPOTS[name]
    x, y = polar(mr, ma)
    top = z if z else 40.0
    parts.append(part(box(c.X + x - 21, c.X + x + 21, c.Y + y - 21, c.Y + y + 21, top - 40, top),
                      f"{name}_nema17", "motor"))
    if stand:
        for a in GROOVES:  # the tang above the seat is left out, as the envelope has no grooves
            clip = box(93, 127, -16.5, 16.5, z - SKIRT, z)
            clip -= box(LEG_RADIUS - 10, LEG_RADIUS + 10, -10, 10, z - SKIRT - 1, z - ROOF)
            parts.append(part(Pos(c.X, c.Y, 0) * Rot(0, 0, angle + a) * clip, f"{name}_adapter", "feeder"))
    if name != "C1":
        parts.append(part(tube(75, 55, z + 178, z + 208, c.X, c.Y), f"{name}_camera_ring",
                          "feeder"))
        x, y = polar(r + 7, angle + 180)
        mast = cyl(7, 0, z + 200, c.X + x, c.Y + y)
        arm = Pos(c.X, c.Y, 0) * Rot(0, 0, angle + 180) * box(75, r + 7, -5, 5, z + 185, z + 200)
        parts.append(part(mast + arm, f"{name}_camera_mast", "feeder"))
    return group(name.lower(), parts)


# Laser-cut stands ------------------------------------------------------------------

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


@lru_cache(maxsize=None)
def stand(cfg: SorterConfig, name: str) -> Kit:
    """Two panels that meet in a T, screwed to the feeder plate from below, and a short key halved
    into them under each of the three adapters. Panel and key end in a cross-shaped tongue that fills
    the socket of the V2 adapter, as a 20 x 20 mm leg would; the adapter in turn locks the key."""
    c, t, wide, short = channel_center(cfg, name), cfg.deck_ply, 17.0, name.lower()
    kit = Kit(cfg, Location((c.X, c.Y, 0), (0, 0, exit_angle(cfg, name))))
    one, two, far = (Vector(*polar(LEG_RADIUS, a), 0) for a in GROOVES)
    top, shoulder = c.Z - ROOF, c.Z - SKIRT - 0.5
    along = (one - two).normalized()
    foot = two + along * (far - two).dot(along)  # where the second panel meets the first
    bearing = along.get_signed_angle(Vector(1, 0, 0), Vector(0, 0, -1))
    w1, w2, w3 = (_tongue(abs((a - bearing + 45) % 90 - 45), t) for a in GROOVES)

    span, reach = (one - two).length, (far - foot).length
    cross = kit.board(f"{short}_stand_cross", t, upright(two, one, t),
                      _legs(-wide, span + wide, [(0, w2), (span, w1)], shoulder, top))
    long = kit.board(f"{short}_stand_long", t, upright(foot, far, t),
                     _legs(t / 2, reach + wide, [(reach, w3)], shoulder, top))
    # cables of motor and camera come down here to the feeder plate
    for board, x in ((cross, 0.38 * span), (long, 0.5 * reach)):
        for y in (0.3, 0.7) if shoulder > 100 else (0.5,):
            board.zip_tie(x, y * shoulder)
    kit.join(cross, long, foot, foot + Vector(0, 0, shoulder), screws=(shoulder / 2,),
             tabs=(shoulder * 0.2, shoulder * 0.8))
    kit.join(kit.plate, cross, two, one, screws=(35, -35))
    kit.join(kit.plate, long, foot, far, screws=(45,))
    for at, host, w in ((two, cross, w2), (one, cross, w1), (far, long, w3)):
        side = host.plane.z_dir * wide
        base = upright(at - side, at + side, t)
        piece = kit.board("stand_key", t, Plane(origin=base.origin + Vector(0, 0, top - KEY), x_dir=base.x_dir,
                                                z_dir=base.z_dir),
                          _legs(0, 2 * wide, [(wide, w)], shoulder - top + KEY, KEY))
        kit.lap(piece, host, at.X, at.Y, top - KEY / 2, top)
    return kit
