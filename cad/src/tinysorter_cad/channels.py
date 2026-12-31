"""V2 feeder envelopes, two-piece drive mounts and the slotted C3 stand."""

from functools import lru_cache

from build123d import Compound, Cone, Plane, Pos, Rot, Solid, Vector

from .core import MID, MIN, box, cyl, group, part, prism, tube
from .params import (
    DRIVES,
    IDLER_RADIUS,
    MOTOR_FACE,
    MOUNTS,
    STAND_ANGLES,
    STAND_RADIUS,
    WINDOW,
    EXIT,
    LAMP,
    MAST_POST_RADIUS,
    MAST_RADIUS,
    MASTS,
    MOTOR_SPOTS,
    NEMA17,
    NEMA17_LONG,
    RIM,
    STATOR,
    SorterConfig,
    polar,
)

NAMES = ("C3", "C4")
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
def exit_arc(
    cfg: SorterConfig, name: str = "C4", inner: float = RIM, outer: float = STATOR, z0: float = 0.0, z1: float = 1.0, half_angle: float = EXIT
) -> Solid:
    """What is open in the stator at its exit, by default all of the gap between rotor and wall through which C4 drops its pieces."""
    c, middle = channel_center(cfg, name), exit_angle(cfg, name)
    wedge = prism([(0, 0), polar(2 * outer, middle - half_angle), polar(2 * outer, middle + half_angle)], Plane.XY.offset(z0), z1 - z0)
    return Pos(c.X, c.Y, c.Z) * (tube(outer, inner, z0, z1) & wedge).solids()[0]


def _spider(name):
    """Flat underside on the bed. The two longer bosses reach the roof of the drive window."""
    angle, _ = DRIVES[name]
    turn = Rot(0, 0, angle)
    base = cyl(19, 0, 7.2)
    for a in MOUNTS:
        base += Rot(0, 0, a) * box(10, 116, -5, 5, 0, 7.2)
        xy = polar(111.7, a)
        base += cyl(3.8, 7, 16.8 if a in MOUNTS[:2] else 8, *xy)
        base -= cyl(1.7, -1, 18, *xy)
    base += cyl(15, 7.2, 14)
    base += turn * (box(10, 139, -9, 9, 0, 7.2) + box(127, 139, -40, 36, 0, 7.2))
    base += turn * (cyl(7, 7.2, 8, IDLER_RADIUS) + cyl(4, 8, 15, IDLER_RADIUS))
    for y in (-35, 31):
        base -= turn * cyl(1.7, -1, 9, 133, y)
    return base


def _arm(name):
    """Print inverted on the motor face. Through bolts join two feet to the spider."""
    angle, _ = DRIVES[name]
    r, bearing, _ = MOTOR_SPOTS[name]
    top = MOTOR_FACE
    turn = Rot(0, 0, angle)
    seat = Rot(0, 0, bearing) * Pos(r, 0, 0)
    arm = seat * box(-20, 21, -21, 21, top - 4, top)
    arm += turn * box(127, 139, -40, 36, top - 4, top)
    for y in (-35, 31):
        arm += turn * box(127, 139, y - 5, y + 5, 7.2, top)
        arm -= turn * cyl(1.7, 6, top + 1, 133, y)
    arm -= seat * cyl(11.25, top - 5, top + 1)
    for x in (-15.5, 15.5):
        for y in (-15.5, 15.5):
            arm -= seat * cyl(1.7, top - 5, top + 1, x, y)
    return arm


@lru_cache(maxsize=None)
def drive(name):
    angle, _ = DRIVES[name]
    r, bearing, _ = MOTOR_SPOTS[name]
    idler = Rot(0, 0, angle) * Pos(IDLER_RADIUS, 0, 0)
    motor = Rot(0, 0, bearing) * Pos(r, 0, 0)
    half = NEMA17 / 2
    # Stock V2 130T/24T/12T (m = 1.5) gears remain unmodified STLs: model pitch-cylinder envelopes here
    # and verify full swept tip cylinders (r_tip = 99.0, 20.28, 10.5 mm) in test_bench_fabrication_and_mesh.
    pin = tube(9.0, 2.5, 9.5, 17.5) + tube(7.0, 2.5, 17.0, 30.352)
    return [
        (_spider(name), "bracket_spider", "print"),
        (_arm(name), "bracket_motor_arm", "print"),
        (tube(97.5, 21.0, 8.0, 16.0), "output_gear", "feeder_rotor"),
        (tube(21.0, 15.0, 8.0, 15.0), "bearing_6806", "steel"),
        (idler * tube(18.0, 11.0, 8.0, 16.0), "idler_gear", "feeder_rotor"),
        (idler * tube(11.0, 4.0, 8.0, 15.0), "bearing_608", "steel"),
        (Pos(*polar(r, bearing), 0) * pin, "input_gear", "feeder_rotor"),
        (motor * box(-half, half, -half, half, MOTOR_FACE, MOTOR_FACE + NEMA17_LONG), "nema17", "motor"),
    ]


@lru_cache(maxsize=None)
def _stator(r, h):
    # The conservative flow probe keeps its frozen 44 degree span.
    skirt = tube(r, 103, 0, 16.8)
    skirt -= prism([(0, 0), polar(160, -69), polar(160, -29)], Plane.XY.offset(-1), 19)
    for a in MOUNTS:
        # Underside registration pockets, including the two posts at the drive window.
        skirt -= Rot(0, 0, a) * box(100, 117, -5.2, 5.2, -1, 8 if a in MOUNTS[2:] else 16.8)
    shell = skirt + tube(r, STATOR, 16.8, h) + tube(r - 1, 103, 16.8, 19)
    for angle in MOUNTS:
        seat = 16.8 if angle in MOUNTS[:2] else 8
        xy = polar(111.7, angle)
        if seat > 8:
            shell += cyl(3.8, seat, seat + 11, *xy)
        shell -= cyl(1.2, seat - 0.1, seat + 10, *xy)
    return shell - prism([(0, 0), polar(160, -WINDOW), polar(160, WINDOW)], Plane.XY.offset(-1), h + 2)


def build_channel(cfg: SorterConfig, name: str) -> Compound:
    c, angle, h = channel_center(cfg, name), exit_angle(cfg, name), cfg.channel_height
    r, z = cfg.channel_od / 2, c.Z
    location = Pos(*c) * Rot(0, 0, angle)
    stator = location * _stator(r, h)
    if name == "C4":
        rotor = cyl(RIM, z + 16, z + 19, c.X, c.Y) + Pos(c.X, c.Y, z + 19) * Cone(85, 20, 26, align=(MID, MID, MIN))
        rotor += [Pos(c.X, c.Y, 0) * Rot(0, 0, angle + 36 + 72 * k) * box(15, RIM - 2, -1.5, 1.5, z + 17, z + 65) for k in range(5)]
    else:
        rotor = cyl(99, z + 16, z + 18, c.X, c.Y) + Pos(c.X, c.Y, z + 18) * Cone(40, 12, 22, align=(MID, MID, MIN))
    parts = [
        part(stator, f"{name}_stator", "feeder"),
        part(rotor, f"{name}_rotor", "feeder_rotor"),
        *(part(location * shape, f"{name}_{label}", mat) for shape, label, mat in drive(name)),
        part(tube(75, 55, z + LAMP[0], z + LAMP[1], c.X, c.Y), f"{name}_camera_ring", "feeder"),
    ]
    x, y = polar(MAST_RADIUS, MASTS[name])
    arm = Pos(c.X, c.Y, 0) * Rot(0, 0, MASTS[name]) * box(75, MAST_RADIUS, -5, 5, z + 185, z + 200)
    parts.append(part(cyl(MAST_POST_RADIUS, 0, z + 200, c.X + x, c.Y + y) + arm, f"{name}_camera_mast", "feeder"))
    camera = box(-54, 54, -4, 4, 204, 206) + box(-19, 19, -19, 19, 204, 206) + cyl(7, LENS, 205)  # board, lens and a strip across the ring
    parts.append(part(Pos(c.X, c.Y, z) * Rot(0, 0, MASTS[name]) * camera, f"{name}_camera", "sensor"))
    return group(name.lower(), parts)


def stand(cfg: SorterConfig) -> Compound:
    """Three cross-lapped birch trestles directly below the stator ring."""
    c, angle = channel_center(cfg, "C3"), exit_angle(cfg, "C3")
    panels = []
    for a in STAND_ANGLES:
        loc = Pos(c.X, c.Y, 0) * Rot(0, 0, angle + a) * Pos(STAND_RADIUS, 0, 0)
        web = box(-10, 10, -3, 3, 0, c.Z) - box(-3, 3, -4, 4, c.Z / 2, c.Z + 1)
        rib = box(-3, 3, -14, 14, 0, c.Z) - box(-4, 4, -3, 3, -1, c.Z / 2)
        panels.extend([part(loc * web, "c3_web", "board"), part(loc * rib, "c3_rib", "board")])
    return group("c3_stand", panels)
