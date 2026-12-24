"""Stationary 2020 frame, bearings and belt drive."""

from math import pi

from build123d import (
    Axis, Circle, Compound, Location, Plane, Pos, RevoluteJoint, RigidJoint, extrude, make_hull,
)

from .core import box, cyl, extrusion, group, part, prism, tube
from .drum import bearing_z, magnet_top
from .params import SorterConfig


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
    span = 2 * half - e
    under_plate = cfg.feeder_plate_top - cfg.feeder_plate_thickness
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
    base.append(part(board, "base_board", "board"))
    top.append(extrusion((0, -span / 2, high), "y", span, "gantry_beam"))
    plate = box(-half - 10, half + 32, -half - 10, half + 10, under_plate, cfg.feeder_plate_top)
    hole = cfg.chute_outer / 2 + 0.5
    plate -= box(cfg.chute_x - hole, cfg.chute_x + hole, -hole, hole, under_plate - 1,
                 cfg.feeder_plate_top + 1)
    top.append(part(plate, "feeder_plate", "board"))

    frame = group("frame", [
        group("extrusion_posts", posts), group("base_frame", base), group("top_plate", top),
        group("gussets", _gussets(cfg, low + e / 2, 1) + _gussets(cfg, high - e / 2, -1)),
        group("feet", feet)])
    RigidJoint("drive", frame, Location((0, 0, 0)))
    RigidJoint("chute", frame, Location((cfg.chute_x, 0, 0)))
    RigidJoint("feeder", frame, Location((cfg.chute_x, 0, cfg.feeder_plate_top)))
    return frame


def _belt(cfg: SorterConfig, z0: float, z1: float):
    wheel_r = cfg.wheel_teeth / pi + 0.05
    pulley_r = cfg.pulley_teeth / pi + 0.05
    m = -cfg.motor_offset

    def loop(grow):
        big = Circle(wheel_r + grow).edges()
        small = (Pos(m, m) * Circle(pulley_r + grow)).edges()
        return make_hull([*big, *small])

    return Pos(0, 0, z0) * extrude(loop(1.4) - loop(0), amount=z1 - z0)


def _encoder(cfg: SorterConfig) -> Compound:
    """AS5600 breakout, chip down, hung from the gantry beam over the shaft magnet. It reads
    the absolute drum angle at power-on and 0.09 deg steps while turning."""
    z = magnet_top(cfg) + cfg.magnet_gap
    return group("homing_sensor_as5600", [
        part(box(-2.5, 2.5, -2, 2, z, z + 1.5), "as5600_chip", "chip"),
        part(box(-11.5, 11.5, -11.5, 11.5, z + 1.5, z + 3.1), "as5600_pcb", "pcb"),
        part(box(-13, 13, -13, 13, z + 3.1, _beam_low(cfg)), "as5600_holder", "print"),
    ])


def _index_sensor(cfg: SorterConfig) -> Compound:
    """Slotted optical switch on the base board; the flag on the drive wheel passes through."""
    z, r = cfg.wheel_z + 1.5, cfg.index_flag_radius
    body = box(-12.5, 12.5, 102.5, r + 9, cfg.turntable_z, z + 7)
    body -= box(-13, 13, 102, r + 3, z - 2, z + 2)
    return group("index_sensor", [part(body, "optical_slot_sensor", "chip")])


def _beam_low(cfg: SorterConfig) -> float:
    return cfg.feeder_plate_top - cfg.feeder_plate_thickness - cfg.ext


def build_drive(cfg: SorterConfig) -> Compound:
    """Stationary half of the drive; its revolute joint carries the drum."""
    zb, zw, beam_low = bearing_z(cfg), cfg.wheel_z, _beam_low(cfg)
    m, inner = -cfg.motor_offset, cfg.frame_half - cfg.ext / 2
    outer = cfg.frame_half + cfg.ext / 2

    # Bearing seat below, open window above so that the encoder can be seen and reached
    housing = box(-32, 32, -32, 32, zb - 2, beam_low)
    housing -= cyl(cfg.bearing_od / 2 + 0.05, zb - 3, zb + cfg.bearing_width)
    housing -= box(-33, 33, -19, 19, zb + cfg.bearing_width + 2, beam_low + 1)
    housing -= cyl(cfg.bearing_id / 2 + 2, zb, zb + cfg.bearing_width + 3)

    belt_top = zw + 4 + cfg.belt_width
    plate_z = belt_top + 7
    edge = m + 30
    bracket = box(-outer, edge, -outer, edge, plate_z, plate_z + 5)
    bracket += box(-outer, -inner, m - 20, edge, cfg.base_top, plate_z)
    bracket += box(m - 20, edge, -outer, -inner, cfg.base_top, plate_z)
    bracket -= box(-outer - 1, -inner + 0.2, -outer - 1, -inner + 0.2, 0, plate_z + 9)
    bracket -= cyl(19.3, plate_z - 1, plate_z + 6, m, m)
    body = plate_z + 5
    pulley_r = cfg.pulley_teeth / pi
    pulley = (cyl(8, zw + 2, zw + 3.4, m, m) + cyl(pulley_r, zw + 3.4, belt_top + 0.6, m, m)
              + cyl(8, belt_top + 0.6, belt_top + 4, m, m) - cyl(3.2, zw, belt_top + 5, m, m))
    motor = box(m - 28.2, m + 28.2, m - 28.2, m + 28.2, body, body + 56)

    drive = group("shaft_and_drive", [
        group("nema23_motor", [
            part(motor, "nema23", "motor"),
            part(cyl(3.17, zw + 1, body, m, m), "motor_shaft", "steel"),
            part(bracket, "motor_bracket", "print")]),
        group("pulley_20t", [part(pulley, "pulley", "aluminium")]),
        group("gt2_belt", [part(_belt(cfg, zw + 4, belt_top), "belt", "belt")]),
        group("lazy_susan", [
            part(tube(cfg.lazy_susan_diameter / 2, 60, cfg.turntable_z, cfg.turntable_z + 4.5),
                 "turntable_lower", "aluminium")]),
        group("bearing_6807", [
            part(tube(cfg.bearing_od / 2, cfg.bearing_id / 2, zb, zb + cfg.bearing_width),
                 "ball_bearing", "steel"),
            part(housing, "bearing_housing", "print")]),
        _encoder(cfg),
        _index_sensor(cfg),
    ])
    RigidJoint("mount", drive, Location((0, 0, 0)))
    RevoluteJoint("drum_axis", drive, axis=Axis.Z, angular_range=(-360, 360))
    return drive
