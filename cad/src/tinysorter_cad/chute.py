"""Fixed vertical drop chute with bottom-hinged flaps, closed hoods and direct-drive servos.

Local frame: origin on the chute centre line at floor level, the drum lies towards -X.
"""

from math import cos, hypot, radians, tan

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


def _offset_line(points, d):
    """Open polyline moved d to its left, corners mitred."""
    sides, out = [], []
    for (x0, z0), (x1, z1) in zip(points, points[1:]):
        n = hypot(x1 - x0, z1 - z0)
        sides.append(((z0 - z1) / n, (x1 - x0) / n))
    for i, (x, z) in enumerate(points):
        normals = sides[max(i - 1, 0):i + 1]
        nx, nz = (sum(v) for v in zip(*normals))
        k = d * len(normals) / (nx * nx + nz * nz)
        out.append((x + k * nx, z + k * nz))
    return out


def hood_cover(cfg: SorterConfig, level: int) -> list[tuple[float, float]]:
    """Outer face of the hood cover as (radius, height above the bins), top to mouth.

    It runs down the chute face, follows the slanted front of the bin above at a constant
    gap, turns in below it and ends over the bin mouth."""
    g, slant = cfg.hood_clearance, radians(cfg.bin_front_slant)
    face = cfg.chute_x - cfg.chute_outer / 2 - cfg.hood_wall - 0.3
    pitch, lean = cfg.level_pitch, tan(slant) / cos(radians(22.5))
    corner = cfg.drum_outer_radius - cfg.bin_front_height * lean  # lowest corner of the bin above
    near = corner + g * hypot(1, lean)
    bend = pitch + (face - near) / lean
    top = cfg.window_sill_above_bin + cfg.flap_length + 5
    if level == 1:  # stops below the feeder plate
        top = cfg.feeder_plate_top - cfg.feeder_plate_thickness - cfg.level_z(1)
    c = 0.42 * g
    points = [(face, top), (face, bend), (near, pitch - c), (corner + c, pitch - g),
              (cfg.lip_tip_x + 2, pitch - g), (cfg.hood_reach_radius, cfg.bin_side_height + 7.5)]
    return points


def hood_throat(cfg: SorterConfig) -> float:
    """Tightest passage between the lip and the cover, square to the lip."""
    slope, tip = radians(cfg.lip_slope), cfg.lip_tip_x
    z_tip = cfg.bin_front_height + cfg.lip_clearance + cfg.lip_thickness
    cover = _offset_line(hood_cover(cfg, 2), cfg.hood_wall)
    return min((z - z_tip - (x - tip) * tan(slope)) * cos(slope) for x, z in cover if x >= tip)


def _hood(cfg: SorterConfig, level: int):
    """Closed cowl of one window: sill, 30 deg shingle lip, two cheeks and a cover. One print.

    Profiles are drawn in the machine's radius/height plane and moved to the chute frame."""
    face, t = cfg.chute_x - cfg.chute_outer / 2, cfg.lip_thickness
    z, tip = cfg.window_sill_above_bin - 0.3, cfg.lip_tip_x
    slope = tan(radians(cfg.lip_slope))
    z_tip = z - (face - tip) * slope
    inner, outer = cfg.chute_inner / 2, cfg.chute_outer / 2
    cover = hood_cover(cfg, level)
    under = _offset_line(cover, cfg.hood_wall)
    (_, top), (reach, _) = cover[0], cover[-1]

    shell = [*cover, (reach, cfg.bin_front_height + 20), (tip, z_tip), (tip, z_tip - t),
             (face, z - t), (face, top)]
    air = [(face + 5, top + 5), (under[0][0], top + 5), *under[1:],
           (reach - 40, under[-1][1]), (reach - 40, z - (face - reach + 40) * slope),
           (face, z), (face + 5, z)]
    hood = prism(shell, Plane.XZ, outer, both=True) - prism(air, Plane.XZ, inner, both=True)
    hood += box(face, face + cfg.chute_wall, -inner, inner, z - 13, z)
    return part(hood.moved(Location((-cfg.chute_x, 0, cfg.level_z(level)))), "hood", "print")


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
    parts, hoods, servos = [], [], []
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
        hoods.append(group(f"hood_{level}", [_hood(cfg, level)]))
        servos += _servo(cfg, level)
    post_face = cfg.frame_half - cfg.ext / 2 - cfg.chute_x
    for z in (z0 + 45, z1 - 70):
        parts.append(part(box(outer, post_face, -15, 15, z, z + 20), "chute_bracket", "print"))

    flaps = [_flap(cfg, level) for level in levels]
    chute = group("chute", [
        group("chute_body", parts), *hoods, *flaps, group("servos", servos)])
    RigidJoint("mount", chute, Location((0, 0, 0)))
    for level in levels:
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
