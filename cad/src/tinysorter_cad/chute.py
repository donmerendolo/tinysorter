"""Fixed vertical drop chute with bottom-hinged flaps and direct-drive servos.

Local frame: origin on the chute centre line at floor level, the drum lies towards -X.
"""

from math import radians, tan

from build123d import Axis, Compound, Location, Plane, RevoluteJoint, RigidJoint

from .core import box, cyl, group, part, prism
from .params import SorterConfig


def hinge(cfg: SorterConfig, level: int) -> tuple[float, float]:
    """x and z of a flap hinge in the chute frame."""
    x = -cfg.chute_outer / 2 + cfg.chute_wall / 2
    return x, cfg.level_z(level) + cfg.window_sill_above_bin + cfg.chute_wall / 2


def _y_cyl(radius, x, z, y0, y1):
    """Cylinder along Y."""
    return cyl(radius, 0, y1 - y0).rotate(Axis.X, -90).moved(Location((x, y0, z)))


def _flap(cfg: SorterConfig, level: int) -> Compound:
    """Closed flap: a plate rising from the hinge at its own origin."""
    half = cfg.chute_wall / 2
    width = cfg.chute_inner / 2 - 0.5
    body = (box(-half, half, -width, width, 0, cfg.flap_length)
            + _y_cyl(half, 0, 0, -width, width)
            + _y_cyl(1.2, 0, 0, -cfg.chute_outer / 2 - 2, cfg.chute_outer / 2 + 2.9))
    flap = group(f"flap_{level}", [part(body, "flap", "print_flap")])
    RigidJoint("hinge", flap, Location(Plane(origin=(0, 0, 0), x_dir=(0, 0, 1), z_dir=(0, 1, 0))))
    return flap


def _lip(cfg: SorterConfig, level: int):
    """Window sill plus the shingle lip that reaches over the front wall of the bin."""
    x_wall = -cfg.chute_outer / 2
    z = cfg.level_z(level) + cfg.window_sill_above_bin - 0.3
    tip = cfg.lip_tip_x - cfg.chute_x
    drop = (x_wall - tip) * tan(radians(cfg.lip_slope))
    t, inner, outer = cfg.lip_thickness, cfg.chute_inner / 2, cfg.chute_outer / 2
    sill = box(x_wall, x_wall + cfg.chute_wall, -inner, inner, z - 13, z)
    ramp = prism([(x_wall + 1, z), (x_wall, z), (tip, z - drop), (tip, z - drop - t),
                  (x_wall, z - t), (x_wall + 1, z - t)], Plane.XZ, inner, both=True)
    cheek = [(x_wall, z - t), (x_wall, z + 16), (tip, z - drop + 10), (tip, z - drop - t)]
    left = prism(cheek, Plane.XZ.offset(-outer), cfg.chute_wall)
    right = prism(cheek, Plane.XZ.offset(inner), cfg.chute_wall)
    return part(sill + ramp + left + right, f"window_lip_{level}", "print")


def _servo(cfg: SorterConfig, level: int) -> list:
    """MG995 envelope coaxial with the hinge, clear of the drum."""
    x, z = hinge(cfg, level)
    y = cfg.chute_outer / 2
    body = box(x - 9.9, x + 9.9, y + 6, y + 43, z - 10, z + 30.7)
    body += box(x - 9.5, x + 9.5, y + 13, y + 15.5, z - 17, z + 37.7)
    out = [part(body, f"servo_{level}", "servo"),
           part(_y_cyl(9, x, z, y + 3, y + 6), "servo_horn", "steel")]
    for z0, z1 in ((z - 17, z - 10.3), (z + 31, z + 37.7)):
        out.append(part(box(x - 9, x + 9, y, y + 13, z0, z1), "servo_standoff", "print"))
    return out


def build_chute(cfg: SorterConfig) -> Compound:
    inner, outer, t = cfg.chute_inner / 2, cfg.chute_outer / 2, cfg.chute_wall
    z0, z1 = cfg.chute_bottom_z, cfg.feeder_plate_top
    levels = range(1, cfg.upper_levels + 1)
    parts = []
    for sign, name in ((-1, "chute_side_right"), (1, "chute_side_left")):
        y0, y1 = sorted((sign * inner, sign * outer))
        side = box(-outer, outer, y0, y1, z0, z1)
        for level in levels:
            side -= _y_cyl(1.5, *hinge(cfg, level), y0 - 1, y1 + 1)
        parts.append(part(side, name, "chute"))
    parts.append(part(box(inner, outer, -inner, inner, z0, z1), "chute_outer_wall", "chute"))
    lowest_sill = cfg.lowest_upper_z + cfg.window_sill_above_bin - 13.3
    parts.append(part(box(-outer, -outer + t, -inner, inner, z0, lowest_sill),
                      "chute_inner_wall", "chute"))
    for level in levels:
        parts.append(_lip(cfg, level))
        parts += _servo(cfg, level)
    post_face = cfg.frame_half - cfg.ext / 2 - cfg.chute_x
    for z in (z0 + 45, z1 - 70):
        parts.append(part(box(outer, post_face, -15, 15, z, z + 20), "chute_bracket", "print"))

    flaps = [_flap(cfg, level) for level in levels]
    chute = group("chute", [group("chute_body", parts), *flaps])
    RigidJoint("mount", chute, Location((0, 0, 0)))
    for level, flap in zip(levels, flaps):
        x, z = hinge(cfg, level)
        RevoluteJoint(f"flap_{level}", chute, axis=Axis((x, 0, z), (0, 1, 0)),
                      angle_reference=(0, 0, 1), angular_range=(0, cfg.flap_open_angle))
    return chute


def set_flaps(cfg: SorterConfig, chute: Compound, open_level: int | None) -> None:
    """Open one flap, or none. Leaves the chute at its own origin."""
    chute.location = Location()  # flap poses are relative to the chute
    for level in range(1, cfg.upper_levels + 1):
        flap = next(c for c in chute.children if c.label == f"flap_{level}")
        chute.joints[f"flap_{level}"].attach(
            flap.joints["hinge"], angle=cfg.flap_open_angle if level == open_level else 0.0)
    # Moving a child does not refresh the parent's kernel shape; reassigning does.
    chute.children = list(chute.children)
