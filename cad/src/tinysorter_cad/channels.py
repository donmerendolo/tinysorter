"""The V2 C-channels C3 and C4 over the feeder plate, and the columns under C3.

The channels are space claims, not printable parts: the V2 STLs stay as they are. Each channel is turned as a whole, so that both stay over the plate,
both run clockwise, and all that leaves C4 falls into the chute. Local frame: the axis of the drum at the top of the feeder plate.
"""

from build123d import Compound, Cone, Plane, Pos, Rot, Solid, Vector

from .core import MID, MIN, box, cyl, group, part, prism, tube
from .params import EXIT, LAMP, RIM, STATOR, SorterConfig, polar

NAMES = ("C3", "C4")
# Radius of the motors from the axes of their channels, bearing from the exit, and how far their sides are turned from it. That of C4 stands under C3,
# and that of C3 hangs between its columns
MOTOR_SPOTS = {"C3": (55, 180.0, 0.0), "C4": (150, 203.4, 41.4)}
MASTS = {"C3": 120.0, "C4": 135.0}  # bearing of the masts of the cameras in the machine: inside the edges of the plate
COLUMNS = (54.1, 131.3, 259.8)  # bearing from the exit of the columns of C3, clear of C4 and its motor: here the V2 stator has grooves for adapters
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
    top = z or 40.0
    motor = Pos(c.X + x, c.Y + y, 0) * Rot(0, 0, angle + turned) * box(-21, 21, -21, 21, top - 40, top)
    parts = [part(stator, f"{name}_stator", "feeder"), part(rotor, f"{name}_rotor", "feeder_rotor"), part(motor, f"{name}_nema17", "motor"),
             part(tube(75, 55, z + LAMP[0], z + LAMP[1], c.X, c.Y), f"{name}_camera_ring", "feeder")]
    x, y = polar(r + 7, MASTS[name])
    arm = Pos(c.X, c.Y, 0) * Rot(0, 0, MASTS[name]) * box(75, r + 7, -5, 5, z + 185, z + 200)
    parts.append(part(cyl(7, 0, z + 200, c.X + x, c.Y + y) + arm, f"{name}_camera_mast", "feeder"))
    camera = box(-54, 54, -4, 4, 204, 206) + box(-19, 19, -19, 19, 204, 206) + cyl(7, LENS, 205)  # board, lens and a strip across the ring
    parts.append(part(Pos(c.X, c.Y, z) * Rot(0, 0, MASTS[name]) * camera, f"{name}_camera", "sensor"))
    return group(name.lower(), parts)


def columns(cfg: SorterConfig) -> Compound:
    c, angle = channel_center(cfg, "C3"), exit_angle(cfg, "C3")
    post = box(COLUMN_RADIUS - 10, COLUMN_RADIUS + 10, -10, 10, 0, c.Z)
    return group("c3_columns", [part(Pos(c.X, c.Y, 0) * Rot(0, 0, angle + a) * post, "c3_column", "feeder") for a in COLUMNS])
