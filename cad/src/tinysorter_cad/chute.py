"""Fixed vertical drop chute with bottom-hinged flaps, closed hoods and direct-drive servos.

Local frame: origin on the chute centre line at floor level, the drum lies towards -X.
"""

from math import cos, hypot, radians, sqrt, tan

from build123d import Axis, Compound, Edge, Location, Plane, RevoluteJoint, RigidJoint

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


def hood_roof(cfg: SorterConfig) -> tuple[list, list]:
    """Outer face and underside of the hood roof as (radius, height above the bins), top first.

    One straight board, parallel to the slanted front of the bin above and `hood_clearance`
    away from it. It starts on the chute face and ends where the mouth between it and the lip
    tip is `hood_mouth` wide, so nothing narrower than the lip follows."""
    # 60 and 90 deg bins may have 15 deg half facets, whose edges lean least
    lean = tan(radians(cfg.bin_front_slant)) / cos(radians(15))
    n, w = hypot(1, lean), cfg.hood_wall
    along, away = (lean / n, 1 / n), (-1 / n, lean / n)
    corner = cfg.drum_outer_radius - cfg.bin_front_height * lean  # of the bin above
    near = corner + cfg.hood_clearance * n  # outer face at the height of the bin above

    tip, z_tip = cfg.lip_tip_x, lip_tip_z(cfg)
    square = (tip - near - w * n - (z_tip - cfg.level_pitch) * lean) / n
    if square >= cfg.hood_mouth:
        raise ValueError("the hood roof never comes near the lip: check slant and pitch")
    s = sqrt(cfg.hood_mouth**2 - square**2)
    end = [t + square * a + s * b for t, a, b in zip((tip, z_tip), away, along)]
    face = cfg.chute_x - cfg.chute_outer / 2 - w - 0.3
    bend = cfg.level_pitch + (face - near) / lean
    outer = [(face, bend + 5), (face, bend), (end[0] + w * away[0], end[1] + w * away[1])]
    under = [(face + w, bend + 5), (face + w, bend - w * (n - 1) / lean), tuple(end)]
    return outer, under


def lip_tip_z(cfg: SorterConfig) -> float:
    """Top of the lip at its tip, above the bins."""
    return cfg.bin_front_height + cfg.lip_clearance + cfg.lip_thickness


def hood_throat(cfg: SorterConfig) -> float:
    """Tightest passage between the lip and the roof."""
    face = cfg.chute_x - cfg.chute_outer / 2
    lip = Edge.make_line((cfg.lip_tip_x, lip_tip_z(cfg)), (face, cfg.window_sill_above_bin - 0.3))
    _, under = hood_roof(cfg)
    return min(lip.distance_to(Edge.make_line(a, b)) for a, b in zip(under, under[1:]))


def _hood(cfg: SorterConfig, level: int):
    """Closed mouth of one window: sill, 30 deg shingle lip, two cheeks and a straight roof.
    One print.

    Profiles are drawn in the machine's radius/height plane and moved to the chute frame."""
    face, t = cfg.chute_x - cfg.chute_outer / 2, cfg.lip_thickness
    z, tip = cfg.window_sill_above_bin - 0.3, cfg.lip_tip_x
    slope = tan(radians(cfg.lip_slope))
    z_tip = z - (face - tip) * slope
    inner, outer = cfg.chute_inner / 2, cfg.chute_outer / 2
    roof, under = hood_roof(cfg)
    top, reach = roof[0][1], cfg.hood_reach_radius
    # The nose of the cheeks stays `hood_clearance` above the sloping tops of the bin walls
    rise = (cfg.bin_side_height - cfg.bin_front_height) / (
        cfg.side_step_radius - cfg.side_shoulder_radius)
    nose = (cfg.bin_front_height + (cfg.side_step_radius - reach) * rise
            + (cfg.hood_clearance + 0.3) * hypot(1, rise))

    shell = [*roof, (reach, nose + 12), (reach, nose), (tip, z_tip - t), (face, z - t), (face, top)]
    end, back = under[-1], reach - 40
    square = [e + 25 * (r - e) for e, r in zip(end, roof[-1])]  # cuts the roof end square
    air = [(face + 5, top + 5), (under[0][0], top + 5), *under[1:], square, (back, square[1]),
           (back, z_tip - t - 1), (tip, z_tip - t - 1), (tip, z_tip), (face, z), (face + 5, z)]
    hood = prism(shell, Plane.XZ, outer, both=True) - prism(air, Plane.XZ, inner, both=True)
    # The sill closes the chute wall down to the closed flap below, so that nothing can catch
    below = 13.0
    if level < cfg.upper_levels:
        below = cfg.level_pitch - cfg.flap_length - cfg.chute_wall / 2 - 1.3
    hood += box(face, face + cfg.chute_wall, -inner, inner, z - below, z)
    if level == 1:  # stops below the feeder plate, which closes it
        plate = cfg.feeder_plate_top - cfg.feeder_plate_thickness - cfg.level_z(1)
        hood &= box(0, 400, -outer, outer, -200, plate)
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
