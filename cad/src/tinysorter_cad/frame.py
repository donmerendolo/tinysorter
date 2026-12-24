"""Stationary 2020 frame, bearings and belt drive."""

from math import pi

from build123d import (
    Axis, Circle, Compound, Location, Plane, Pos, RevoluteJoint, RigidJoint, extrude, make_hull,
)

from .core import box, cyl, extrusion, group, part, prism, tube
from .drum import bearing_z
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
    parts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * half, sy * half
            parts.append(extrusion((x, y, cfg.feet), "z", under_plate - cfg.feet, "post"))
            parts.append(part(cyl(14, 0, cfg.feet, x, y), "foot", "rubber"))
    for s in (-1, 1):
        for z, name in ((low, "base_beam"), (high, "top_beam")):
            parts.append(extrusion((-span / 2, s * half, z), "x", span, name))
            parts.append(extrusion((s * half, -span / 2, z), "y", span, name))
        parts.append(extrusion((-span / 2, s * 70, low), "x", span, "base_cross_beam"))
    parts.append(extrusion((0, -span / 2, high), "y", span, "gantry_beam"))
    parts.append(extrusion((half, 0, low + e / 2), "z", high - low - e, "chute_post"))
    parts += _gussets(cfg, low + e / 2, 1) + _gussets(cfg, high - e / 2, -1)

    board = box(-120, 120, -120, 120, cfg.base_top, cfg.turntable_z)
    parts.append(part(board, "base_board", "board"))
    plate = box(-half - 10, half + 32, -half - 10, half + 10, under_plate, cfg.feeder_plate_top)
    hole = cfg.chute_outer / 2 + 0.5
    plate -= box(cfg.chute_x - hole, cfg.chute_x + hole, -hole, hole, under_plate - 1,
                 cfg.feeder_plate_top + 1)
    parts.append(part(plate, "feeder_plate", "board"))

    frame = group("frame", parts)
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


def build_drive(cfg: SorterConfig) -> Compound:
    """Stationary half of the drive; its revolute joint carries the drum."""
    zb, zw = bearing_z(cfg), cfg.wheel_z
    beam_low = cfg.feeder_plate_top - cfg.feeder_plate_thickness - cfg.ext
    m, inner = -cfg.motor_offset, cfg.frame_half - cfg.ext / 2
    outer = cfg.frame_half + cfg.ext / 2

    housing = box(-32, 32, -32, 32, zb - 2, beam_low)
    housing -= cyl(cfg.bearing_od / 2 + 0.05, zb - 3, zb + cfg.bearing_width)
    housing -= cyl(17, zb, zb + cfg.bearing_width + 6)

    plate_z = zw + 17
    edge = m + 30
    bracket = box(-outer, edge, -outer, edge, plate_z, plate_z + 5)
    bracket += box(-outer, -inner, m - 20, edge, cfg.base_top, plate_z)
    bracket += box(m - 20, edge, -outer, -inner, cfg.base_top, plate_z)
    bracket -= box(-outer - 1, -inner + 0.2, -outer - 1, -inner + 0.2, 0, plate_z + 9)
    bracket -= cyl(19.3, plate_z - 1, plate_z + 6, m, m)
    body = plate_z + 5
    pulley_r = cfg.pulley_teeth / pi
    pulley = (cyl(8, zw + 2, zw + 3.4, m, m) + cyl(pulley_r, zw + 3.4, zw + 10.6, m, m)
              + cyl(8, zw + 10.6, zw + 14, m, m) - cyl(3.2, zw, zw + 15, m, m))
    motor = box(m - 28.2, m + 28.2, m - 28.2, m + 28.2, body, body + 56)

    drive = group("shaft_and_drive", [
        part(tube(cfg.lazy_susan_diameter / 2, 60, cfg.turntable_z, cfg.turntable_z + 4.5),
             "turntable_lower", "aluminium"),
        part(tube(cfg.bearing_od / 2, cfg.bearing_id / 2, zb, zb + cfg.bearing_width),
             "bearing_6806", "steel"),
        part(housing, "bearing_housing", "print"),
        part(bracket, "motor_bracket", "print"),
        part(motor, "nema23", "motor"),
        part(cyl(3.17, zw + 1, body, m, m), "motor_shaft", "steel"),
        part(pulley, "pulley_20t", "aluminium"),
        part(_belt(cfg, zw + 4, zw + 10), "gt2_belt", "belt"),
    ])
    RigidJoint("mount", drive, Location((0, 0, 0)))
    RevoluteJoint("drum_axis", drive, axis=Axis.Z, angular_range=(-360, 360))
    return drive
