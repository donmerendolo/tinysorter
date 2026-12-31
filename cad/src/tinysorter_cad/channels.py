"""The V2 C-channels C3 and C4 over the feeder plate, and the columns under C3.

The channels are space claims, not printable parts: the V2 STLs stay as they are. Each channel is turned as a whole, so that both stay over the plate,
both run clockwise, and all that leaves C4 falls into the chute. Local frame: the axis of the drum at the top of the feeder plate.
"""

from functools import lru_cache

from build123d import Compound, Cone, Plane, Pos, Rot, Solid, Vector

from .core import MID, MIN, box, cyl, group, part, prism, tube
from .params import EXIT, LAMP, MAST_POST_RADIUS, MAST_RADIUS, MASTS, MOTOR_SPOTS, NEMA17, NEMA17_LONG, RIM, STATOR, SorterConfig, polar

NAMES = ("C3", "C4")
# The wall of the V2 stator has 11 dovetail grooves outside, every 25.7 deg from 28.4 to 285.5 deg from the exit: the columns of C3 stand at three of them,
# clear of C4, the helix and the mast, and as evenly spread as these allow
GROOVES = tuple(28.4 + 360 / 14 * k for k in range(11))
COLUMNS = GROOVES[1], GROOVES[5], GROOVES[10]
COLUMN_RADIUS = 109.5
LENS = 186.0  # height of the lens of a camera over the base of its channel


def channel_center(cfg: SorterConfig, name: str) -> Vector:
    return Vector(*cfg.channel_at(name))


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


@lru_cache(maxsize=None)
def exit_arc(cfg: SorterConfig, name: str = "C4", inner: float = RIM, outer: float = STATOR, z0: float = 0.0, z1: float = 1.0) -> Solid:
    """What is open in the stator at its exit, by default all of the gap between rotor and wall through which C4 drops its pieces."""
    c, middle = channel_center(cfg, name), exit_angle(cfg, name)
    wedge = prism([(0, 0), polar(2 * outer, middle - EXIT), polar(2 * outer, middle + EXIT)], Plane.XY.offset(z0), z1 - z0)
    return Pos(c.X, c.Y, c.Z) * (tube(outer, inner, z0, z1) & wedge).solids()[0]


def build_channel(cfg: SorterConfig, name: str) -> Compound:
    """Envelope of one V2 channel with its rotor, motor, camera ring and camera."""
    c, angle, h = channel_center(cfg, name), exit_angle(cfg, name), cfg.channel_height
    r, z = cfg.channel_od / 2, c.Z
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
    half, top = NEMA17 / 2, z or NEMA17_LONG  # that of C3 hangs under it, that of C4 stands on the plate
    motor = Pos(c.X + x, c.Y + y, 0) * Rot(0, 0, angle + turned) * box(-half, half, -half, half, top - NEMA17_LONG, top)
    parts = [part(stator, f"{name}_stator", "feeder"), part(rotor, f"{name}_rotor", "feeder_rotor"), part(motor, f"{name}_nema17", "motor"),
             part(tube(75, 55, z + LAMP[0], z + LAMP[1], c.X, c.Y), f"{name}_camera_ring", "feeder")]
    x, y = polar(MAST_RADIUS, MASTS[name])
    arm = Pos(c.X, c.Y, 0) * Rot(0, 0, MASTS[name]) * box(75, MAST_RADIUS, -5, 5, z + 185, z + 200)
    parts.append(part(cyl(MAST_POST_RADIUS, 0, z + 200, c.X + x, c.Y + y) + arm, f"{name}_camera_mast", "feeder"))
    camera = box(-54, 54, -4, 4, 204, 206) + box(-19, 19, -19, 19, 204, 206) + cyl(7, LENS, 205)  # board, lens and a strip across the ring
    parts.append(part(Pos(c.X, c.Y, z) * Rot(0, 0, MASTS[name]) * camera, f"{name}_camera", "sensor"))
    return group(name.lower(), parts)


def columns(cfg: SorterConfig) -> Compound:
    c, angle = channel_center(cfg, "C3"), exit_angle(cfg, "C3")
    post = box(COLUMN_RADIUS - 10, COLUMN_RADIUS + 10, -10, 10, 0, c.Z)
    return group("c3_columns", [part(Pos(c.X, c.Y, 0) * Rot(0, 0, angle + a) * post, "c3_column", "feeder") for a in COLUMNS])
