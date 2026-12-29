"""Drop chute: a printed shell, open towards the drum, and what closes it there: sills with their lips, and flaps.

In plan its inner face stands on x = `chute_near`. Everything is drawn in the frame of the chute, which the machine turns by `chute_angle`, as
intersections of outlines seen from the side (x, z) and from the drum (y, z). The outer wall is flat from top to bottom, so it narrows in Y alone. It prints without support: the shells lie on their outer wall, and sills, flaps
and servo posts stand on one end. With its flaps closed, everything drops to the
lowest level. ponytail: nothing closes a flap whose servo loses power while it is open; add return springs if that has to be fail-safe.
"""

from itertools import product
from math import cos, hypot, radians, sin

from build123d import Axis, Compound, Cone, Location, Plane, Pos, RevoluteJoint, RigidJoint, Rot, Solid, Vector

from .core import MID, MIN, bed, bolted, box, cap_screw, countersink, cyl, ease, group, locknut, module, nut, nut_pocket, part, polygon, prism, screw_length, tube, washer
from .params import SorterConfig

X, Y, Z = Vector(1, 0, 0), Vector(0, 1, 0), Vector(0, 0, 1)
LEFT, RIGHT = 1, -1  # sides of the chute, +Y and -Y; the servos are on the left
RAMP = 3.8  # vertical thickness of a ramp: 3 mm square to it
SHINGLE, SWEEP = 2.5, 0.35  # an open flap reaches this far over the root of its lip, which is cut back that much from the way of its end
LIP_GAP = 0.4  # from a lip to the cheeks over it
LUG = 13.0  # height of the lugs to which a sill is screwed
FLANGE, FLANGE_REACH = 4.0, 16.0  # thickness of the flanges under the feeder plate, and how far they stand out
JOINT = 5.0  # thickness of the flanges between both shells


def _side(points, half: float = 300.0) -> Solid:
    """Prism across the chute, from an outline in (x, z)."""
    return prism(points, Plane.XZ, half, both=True)


def _front(profile, grow: float) -> Solid:
    """Prism through the chute, symmetrical about its middle, from (z, half width) from the top down."""
    points = [(y + grow, z) for z, y in profile]
    return prism([*points, *((-y, z) for y, z in points[::-1])], Plane.YZ, 400)


def _y_cyl(radius, x, z, y0, y1) -> Solid:
    y0, y1 = sorted((y0, y1))
    return Plane(origin=(x, y0, z), z_dir=(0, 1, 0)) * cyl(radius, 0, y1 - y0)


def shelf_under(cfg: SorterConfig, level: int) -> float:
    """Underside of the shelf of a level."""
    return cfg.level_z(level) - cfg.deck_ply


def sill_low(cfg: SorterConfig, level: int) -> float:
    """Lower end of the sill of a level; under it is the window of the next one."""
    return shelf_under(cfg, level) + 7.5


def joint_z(cfg: SorterConfig) -> float:
    """Where the shell of three levels is divided: level with the window under the uppermost shelf, clear of both funnels and of the lugs."""
    return shelf_under(cfg, 1) - 4


def widths(cfg: SorterConfig) -> list[tuple[float, float]]:
    """Inner half width by height, from the top down: every step is a funnel steeper than 45 deg."""
    top, w, last = cfg.under_plate, cfg.half_width, cfg.levels
    low = flap_ends(cfg, 1)[0] - 4  # of the closed flap of level 1
    out = [(top, w(1)), (low, w(1))]
    if last == 3:
        z = cfg.hinge(2)[1]
        out += [(low - 21, w(2)), (z - TONGUE - 1, w(2)), (z - TONGUE - 13, w(3))]
    else:
        out += [(low - 34, w(2))]
    return [*out, (0.0, w(last))]


def half_at(cfg: SorterConfig, z: float) -> float:
    rows = widths(cfg)
    for (z1, y1), (z0, y0) in zip(rows, rows[1:]):
        if z >= z0:
            return y0 + (y1 - y0) * (min(z, z1) - z0) / (z1 - z0)
    return rows[-1][1]


# Shell --------------------------------------------------------------------------------

def _cheek(cfg: SorterConfig, level: int, top: float) -> list:
    """The sides over a lip, from the wall of the sill to the tip and up."""
    x, z = cfg.lip(level)
    near = cfg.chute_near + cfg.chute_wall
    gap = 0.0 if level == cfg.levels else LIP_GAP
    return [(near, cfg.ramp_z(level, near) + gap), (x + 1, cfg.ramp_z(level, x + 1) + gap), (x + 1, top)]


def lug_heights(cfg: SorterConfig, level: int) -> list[float]:
    """Middle of the lugs of a sill: over its lower end, and so low that a straight key passes under its lip."""
    return [sill_low(cfg, level) + 9, cfg.hinge(level)[1] - (79 if level == 1 else 27)]


def _lugs(cfg: SorterConfig, level: int) -> list[tuple[int, float, float]]:
    """Side, y and z of the screws of a sill."""
    return [(s, s * (half_at(cfg, z + LUG / 2) + 8.5), z) for s in (LEFT, RIGHT) for z in lug_heights(cfg, level)]


def _lug_cutter(cfg: SorterConfig, y: float, z: float) -> Solid:
    """Screw hole and pocket of an M3 nut, which is drawn into a 45 deg cone: so the pocket has no ceiling."""
    x = cfg.chute_near + cfg.chute_wall
    at = Plane(origin=(x, y, z), z_dir=X)
    return at * (cyl(1.6, -1, 10) + Pos(0, 0, 4.35) * Cone(1.6, 3.25, 1.65, align=(MID, MID, MIN))) + nut_pocket((x + 6, y, z), X, 40)


def flange_holes(cfg: SorterConfig) -> list[tuple[float, float]]:
    """x and y of the three screws that hang the chute from the feeder plate, their heads beside C4, which lies flat on the plate."""
    y, near = cfg.half_width(1) + cfg.chute_wall + 8.0, cfg.chute_near + cfg.chute_wall
    return [(near - 9, -y), (cfg.hinge(1)[0] - 14, -y), (cfg.hinge(1)[0] - 1, y)]


def plate_holes(cfg: SorterConfig) -> list[tuple[float, float]]:
    """The same in the machine."""
    return [cfg.from_chute(*p) for p in flange_holes(cfg)]


def joint_holes(cfg: SorterConfig) -> list[tuple[float, float]]:
    """x and y of the four screws between both shells, put in from below past the closed linkage of level 2."""
    near = cfg.chute_near + cfg.chute_wall
    return [(near + x, s * (cfg.half_width(2) + cfg.chute_wall + 9)) for x in (18, 63) for s in (LEFT, RIGHT)]


def _shells(cfg: SorterConfig) -> list:
    """One shell for two levels; for three it is divided, so that each half fits the printer."""
    near, t, top, last = cfg.chute_near, cfg.chute_wall, cfg.under_plate, cfg.levels
    inner, wide = near + t, cfg.chute_far
    lip_x, lip_z = cfg.lip(last)
    split = joint_z(cfg) if last == 3 else None

    # the near edge, from the top down: the cheeks over every lip, and the edge on which each sill is screwed
    edge = []
    for level in range(1, last + 1):
        roof = top if level == 1 else shelf_under(cfg, level - 1) - 4
        a, b, c = _cheek(cfg, level, roof)
        edge += ([(near, sill_low(cfg, level - 1) - 0.3), (near, roof)] if level > 1 else []) + [c, b]
        edge += [a, (inner, sill_low(cfg, level) - 0.3)] if level < last else []
    foot = [(lip_x, lip_z), (lip_x, lip_z - cfg.lip_edge), (near - 4, cfg.ramp_z(last, near - 4) - RAMP), (wide + t, cfg.ramp_z(last, wide + t) - RAMP)]
    outer = _side([*edge, *foot, (wide + t, top)]) & _front(widths(cfg), t)
    inside = _side([(0, cfg.ramp_z(last, 0)), (wide, cfg.ramp_z(last, wide)), (wide, top + 1), (0, top + 1)])
    inside &= _front([(top + 1, cfg.half_width(1)), *widths(cfg)[1:]], 0)

    hx, hz = cfg.hinge(1)
    w = cfg.half_width(1)
    adds = []
    for s in (LEFT, RIGHT):
        y0, y1 = w, w + t + FLANGE_REACH  # flange under the feeder plate, one end of it on the bed
        adds.append(prism([(near - 12, s * y0), (wide + t, s * y0), (wide + t, s * y1), (near - 12, s * y1)], Plane.XY.offset(top - FLANGE), FLANGE))
        for level in range(1, last):
            for side, y, z in _lugs(cfg, level):
                if side == s:
                    e, root = abs(y) + 5.5, half_at(cfg, z - LUG / 2) + 1
                    adds.append(prism([(inner, s * root), (inner, s * e), (inner + 8.5, s * e), (inner + 9 + e - root, s * root)], Plane.XY.offset(z - LUG / 2), LUG))
        if split:
            y0, y1 = cfg.half_width(2), cfg.half_width(2) + t + 15
            adds.append(prism([(inner + 10, s * y0), (wide + t, s * y0), (wide + t, s * y1), (inner + 10, s * y1)], Plane.XY.offset(split - JOINT), 2 * JOINT))
    if adds:
        outer = outer.fuse(*adds)
    # the barrel of flap 1 turns where the outer wall would be
    cuts = [inside, box(wide - 0.01, wide + 20, -w, w, hz - 7, hz + 4)]
    for level in range(1, last):
        x, z = cfg.hinge(level)
        r, wall = cfg.bushing_diameter / 2 + 0.05, cfg.half_width(level)
        bore = _y_cyl(r, x, z, -200, 200)
        tip = _side([(x - r * 0.7072, z - r * 0.7072), (x - r * 0.7072, z + r * 0.7072), (x - r * 1.4143 + 0.4, z + 0.4), (x - r * 1.4143 + 0.4, z - 0.4)], 200)  # no ceiling
        cuts.append((bore + tip) & (box(0, 400, wall - 1, wall + 5, 0, 600) + box(0, 400, -wall - 5, -wall + 1, 0, 600)))
        cuts.extend(_lug_cutter(cfg, y, z) for _, y, z in _lugs(cfg, level))
        cuts.extend(countersink((x, wall, z), Y) for x, z in servo_screws(cfg, level))
    cuts.extend(cyl(1.6, top - 9, top + 1, x, y) for x, y in flange_holes(cfg))
    cuts.extend(_y_cyl(1.6, x, z, s * w - s, s * (w + t + 1)) for s, x, z in hood_screws(cfg))
    if not split:
        return [part(outer.cut(*cuts), "chute_top", "print_wall")]
    cuts.extend(cyl(1.6, split - 9, split + 9, x, y) for x, y in joint_holes(cfg))
    body = outer.cut(*cuts)
    return [part(body & box(0, 400, -200, 200, split, 600), "chute_top", "print_wall"),
            part(body & box(0, 400, -200, 200, 0, split), "chute_lower", "print_wall")]


def _sill(cfg: SorterConfig, level: int) -> Solid:
    """Inner wall under a lip, and the lip: both one outline in (x, z), standing on its side on the printer. The lip narrows towards
    its tip at 45 deg, under the cheeks, and its root is cut back along the way of the end of the flap. A small beak at the lower end keeps what bounces
    in the window below from the gap beside the shelf. A nose at the lower end of the first covers the closed flap of the second."""
    near, inner, w = cfg.chute_near, cfg.chute_near + cfg.chute_wall, cfg.half_width(level)
    (x, z), low = cfg.lip(level), sill_low(cfg, level)
    points = [(near, low), (inner, low), (inner, cfg.ramp_z(level, inner)), (x, z), (x, z - cfg.lip_edge), (near, cfg.ramp_z(level, near) - RAMP),
              (near, low + 3), (near - 2, low + 1), (near - 2, low - 1)]
    if level + 1 < cfg.levels:  # over the edge of the next flap
        nose, tip = cfg.hinge(level + 1)[0] - cfg.flap_barrel + 0.4, flap_ends(cfg, level + 1)[1] + 0.6
        points[1:2] = [(inner, low), (inner, tip), (nose, tip), (inner, tip + 2 * (nose - inner))]
    wall = w + near - x + 1
    if level + 1 < cfg.levels:
        w = min(w, cfg.half_width(level + 1))
    plan = [(x, cfg.half_width(level) + 1), (near, wall), (inner, wall), (inner, w - 2.0), (inner + 6, w - 8.0)]
    body = _side(points) & prism([*plan, *((a, -b) for a, b in plan[::-1])], Plane.XY, 600)
    hx, hz = cfg.hinge(level)
    body = (body - _y_cyl(flap_reach(cfg, level) + SWEEP, hx, hz, -200, 200)).solids()[0]
    for _, y, zb in _lugs(cfg, level):
        body -= Plane(origin=(near - 1, y, zb), z_dir=X) * cyl(1.6, 0, 6)
    return part(body, f"sill_{level}", "print_wall")


def hood_screws(cfg: SorterConfig) -> list[tuple[int, float, float]]:
    """Side, x and z of the screws of the hood."""
    near = cfg.chute_near + cfg.chute_wall
    return [(s, near - d, cfg.under_plate - 12) for s in (LEFT, RIGHT) for d in (20, 10)]


def _hood(cfg: SorterConfig) -> Solid:
    """Visor over the way out of level 1, screwed between the sides of the chute: what bounces off the ramp stays over its bin. Its lower edge clears the largest
    ball on its way over the lip. Printed upside down, on its top."""
    near, top, w = cfg.chute_near + cfg.chute_wall, cfg.under_plate - 0.3, cfg.half_width(1) - 0.3
    x0, x1 = cfg.lip(1)[0] - 24.0, near - 4
    low = cfg.ramp_z(1, x0) + 1.0 + (cfg.ball_upper + 1.8) / cos(radians(cfg.ramp_deg))
    body = box(x0, near - 6, -w, w, top - 2.4, top) + box(x0, x0 + 2.4, -w, w, low, top)
    for s in (LEFT, RIGHT):
        body += box(x0, x1, *sorted((s * w, s * (w - 3))), low, top) + box(near - 26, x1, *sorted((s * w, s * (w - 6))), top - 18, top)
    for s, x, z in hood_screws(cfg):
        body -= _y_cyl(1.6, x, z, s * 40, s * 60) + nut_pocket((x, s * (w - 3.4), z), Y * -s, 10)
    return part(body, "hood_visor", "print_wall")


def _hardware(cfg: SorterConfig) -> list:
    out, near = [], cfg.chute_near
    for level in range(1, cfg.levels):
        for _, y, z in _lugs(cfg, level):
            out += [washer((near, y, z), -X), cap_screw((near - 0.5, y, z), X, 12), nut((near + cfg.chute_wall + 6, y, z), X)]
    for x, y in flange_holes(cfg):
        out += bolted((x, y, cfg.feeder_plate_top), -Z, 16, grip=cfg.feeder_plate_thickness + FLANGE)
    w, wall = cfg.half_width(1), cfg.chute_wall
    for s, x, z in hood_screws(cfg):
        out += [*bolted((x, s * (w + wall), z), Y * -s, 10), nut((x, s * (w - 3.7), z), Y * -s)]
    for x, y in joint_holes(cfg) if cfg.levels == 3 else ():
        out += bolted((x, y, joint_z(cfg) - JOINT), Z, 16, grip=2 * JOINT)
    return out


# Flaps and their linkage -----------------------------------------------------------

# Stack of the linkage outwards, y from the outer face of the side
ARM, ROD, BODY = (10.0, 13.0), (13.2, 16.2), 19.5
# By level: direction from the hinge to the servo, up from +X, that of both levers halfway, and which way the servo lies on its axle.
# The levers of level 1 stay under the feeder plate, those of level 2 off the bins
LINKAGE = {1: (198.0, 264.0, -1), 2: (30.0, 90.0, 1)}
SERVO_HOLES = (-14.4, 35.1)  # of the holes in its ears along the servo, from the axis: 49.5 mm apart, and 10 mm crosswise
# The pivots are bought to length and pushed in from outside. Lengths along the hinge:
SHAFT, SHAFT_IN = 40.0, 20.0  # D-shaft on the side of the servo, half of it in a blind socket of the flap
PIN, PIN_IN = 20.0, 10.3  # dowel pin on the free side; its collar then runs 0.2 mm off the bushing
SOCKET_END = 0.5  # air behind either
D_FLAT = 1.0  # from the axis of the D-shaft to its flat, the 2.5 mm size of the trade
CRANK_GRUB = 11.5  # from the outer face of the chute


def open_angle(cfg: SorterConfig) -> float:
    return 90 - cfg.ramp_deg


def flap_length(cfg: SorterConfig, level: int) -> float:
    """From the hinge to the end of the sliding face: open, that of level 1 ends over the lip, that of any other by the outer wall."""
    a, r = radians(cfg.ramp_deg), cfg.flap_barrel
    x = cfg.hinge(level)[0] - r * sin(a)  # of the sliding face, square to the hinge
    return (x - cfg.chute_near - cfg.chute_wall + SHINGLE if level == 1 else cfg.chute_far - 1.0 - x) / cos(a)


TONGUE = 7.4  # length of the sliding face of the middle flap beyond its hinge, over the root of the lip


def flap_reach(cfg: SorterConfig, level: int) -> float:
    """Distance from the hinge to that end of the sliding face that swings to the lip."""
    return hypot(cfg.flap_barrel, flap_length(cfg, level) if level == 1 else TONGUE)


def flap_ends(cfg: SorterConfig, level: int) -> tuple[float, float]:
    """Lowest and highest z of a closed flap."""
    z, long, r = cfg.hinge(level)[1], flap_length(cfg, level), cfg.flap_barrel
    return (z - long, z + r) if level == 1 else (z - r, z + long)


def _way(deg: float) -> Vector:
    return Vector(cos(radians(deg)), 0, sin(radians(deg)))


def servo_axis(cfg: SorterConfig, level: int) -> tuple[float, float]:
    (x, z), u = cfg.hinge(level), _way(LINKAGE[level][0]) * cfg.servo_offset
    return x + u.X, z + u.Z


def servo_screws(cfg: SorterConfig, level: int) -> list[tuple[float, float]]:
    x, z = servo_axis(cfg, level)
    return [(x + dx, z + LINKAGE[level][2] * dz) for dz in SERVO_HOLES for dx in (-5, 5)]


def crank_pin(cfg: SorterConfig, level: int, turn: float) -> tuple[float, float]:
    """x and z of the pin from the axis of its lever, with the flap at an angle."""
    p = _way(LINKAGE[level][1] - turn + open_angle(cfg) / 2) * cfg.crank_radius
    return p.X, p.Z


def _outer(cfg: SorterConfig, level: int) -> float:
    return cfg.half_width(level) + cfg.chute_wall


def _arm(cfg: SorterConfig, level: int, hub: tuple[float, float, float], bore: float, label: str, material: str):
    """Lever of a closed flap, with a hub given by its radius and both ends. Returns the lever, and the screw and the locknut that hold
    the eye of the pushrod."""
    y, (px, pz) = _outer(cfg, level), crank_pin(cfg, level, 0)
    along = Vector(px, pz) / cfg.crank_radius
    side = Vector(-along.Y, along.X) * 3
    bar = polygon([(p.X, p.Y) for p in (side, side * -1, side * -1 + Vector(px, pz), side + Vector(px, pz))], Plane.XZ)
    arm = Pos(0, y + ARM[1], 0) * Solid.extrude(bar, Vector(0, ARM[0] - ARM[1], 0)) + _y_cyl(3.5, px, pz, y + ARM[0], y + ARM[1])
    arm += _y_cyl(hub[0], 0, 0, y + hub[1], y + hub[2])
    arm -= _y_cyl(bore, 0, 0, y, y + 30) + _y_cyl(1.55, px, pz, y, y + 30)
    return (part(arm, f"{label}_lever", material), cap_screw((px, y + ROD[1], pz), -Y, 12), locknut((px, y + ARM[0], pz), -Y))


def _d_shaft(radius: float, flat: float, y0: float, y1: float) -> Solid:
    """Along Y with its flat towards the drum, where the grub screw of the crank can be reached."""
    return _y_cyl(radius, 0, 0, y0, y1) - box(-4, -flat, y0 - 1, y1 + 1, -4, 4)


def _flap(cfg: SorterConfig, level: int) -> Compound:
    """Closed flap with its hinge at the origin, and everything that turns with it. One outline all along: a barrel round the pivots,
    and a panel whose sliding face is tangent to it. Its end slants back from that face, so that nothing can rest on it.

    Nothing is screwed inside the chute. The D-shaft slides into its socket and carries the torque; the grub screw of the crank holds
    it. The pin is a light press fit, and its collar, which stops it at the bushing, is also the handle to pull it out by."""
    r, t, long, s = cfg.flap_barrel, cfg.flap_panel, flap_length(cfg, level), -1 if level == 1 else 1
    outer, width, bore = _outer(cfg, level), cfg.half_width(level) - cfg.flap_side_gap, cfg.rod_diameter / 2
    k = r * cos(radians(45))
    body = prism([(-r, 0), (-r, s * long), (t - r, s * (long - t)), (t - r, s * (2 * k - t + r)), (k, s * k), (0, 0)], Plane.XZ, width, both=True) + _y_cyl(r, 0, 0, -width, width)
    if level > 1:
        body += prism([(-r, 0), (-r, -TONGUE), (1 - r, -TONGUE), (0.6, -2.9), (0, 0)], Plane.XZ, width, both=True)
    shaft, pin = width - SHAFT_IN, PIN_IN - width  # inner ends
    body -= _d_shaft(bore + 0.05, D_FLAT + 0.05, shaft - SOCKET_END, width + 1)
    body -= _y_cyl(bore, 0, 0, -width - 1, pin + SOCKET_END)
    crank, *joint = _arm(cfg, level, (5, 4, 17), bore + 0.05, "crank_arm", "aluminium")
    crank -= Plane(origin=(0, outer + CRANK_GRUB, 0), z_dir=-X) * cyl(1.5, 0.5, 6)

    def set_screw(name, at, way):
        """M3 x 3, sold with the piece that it is in, so it is no row of its own."""
        return part(Plane(origin=at, z_dir=way) * cyl(1.5, 0, 3), f"{name}_screw", "steel")

    ring = _y_cyl(4.5, 0, 0, -outer - 6, -outer - 1.2) - _y_cyl(bore + 0.05, 0, 0, -90, 0)  # a 3 x 9 x 5 mm shaft collar
    ring -= Plane(origin=(0, -outer - 3.6, 0), z_dir=-Z) * cyl(1.5, 1, 6)
    flap = group(f"flap_{level}", [
        part(body, f"flap_panel_{level}", "print_flap"), part(_d_shaft(bore, D_FLAT, shaft, shaft + SHAFT), "pivot_shaft", "steel"),
        part(_y_cyl(bore, 0, 0, pin - PIN, pin), "pivot_pin", "steel"),
        module("crank_arm", [part(crank, "crank_arm_lever", "aluminium"), set_screw("crank_arm", (-D_FLAT, outer + CRANK_GRUB, 0), -X)]), *joint,
        module("rod_collar", [part(ring, "rod_collar_ring", "steel"), set_screw("rod_collar", (0, -outer - 3.6, -bore - 0.05), -Z)])])
    RigidJoint("hinge", flap, Location(Plane(origin=(0, 0, 0), x_dir=(0, 0, 1), z_dir=(0, 1, 0))))
    return flap


def _linkage(cfg: SorterConfig, level: int) -> Compound:
    """MG995 on the side of the chute, clear of the drum. Horn and crank arm are equally long and the pushrod is as long as the distance
    of their axes, so the flap copies the servo."""
    (x, z), y, way = servo_axis(cfg, level), _outer(cfg, level), LINKAGE[level][2]
    face = y + BODY
    flange = face + 7

    def tall(half, y0, y1, a, b):
        return box(x - half, x + half, y0, y1, *sorted((z + way * a, z + way * b)))

    body = tall(9.9, face, face + 37, -10, 30.7) + tall(9.5, flange, flange + 2.5, -17, 37.7) + _y_cyl(6, x, z, y + ARM[1] + 0.1, face)
    body -= _y_cyl(1.55, x, z, y + ARM[1], y + ARM[0] + 8.5)  # centre screw of the horn
    standoffs, hardware = [], []
    for dz in SERVO_HOLES:
        post = tall(9.5, y, flange, dz - 4.1, dz + 4.1)
        post = post.fillet(2, post.edges().filter_by(Axis.Y))
        for dx in (-5, 5):
            at = Vector(x + dx, y - cfg.chute_wall, z + way * dz)
            hole = _y_cyl(1.6, at.X, at.Z, y - 1, flange + 9)
            post, body = post - hole, body - hole
            grip = flange + 2.5 - at.Y
            hardware += bolted(at, Y, screw_length(grip, washers=1), grip=grip, flush=True)
        post = ease(post.solids()[0], bed(post, Axis.Y))
        standoffs.append(part(post, "servo_standoff", "print"))
    lever, *joint = _arm(cfg, level, (6, *ARM), 1.55, "servo_horn", "servo")
    centre = cap_screw((0, y + ARM[0], 0), Y, 8)  # M3 x 8 from the bag of the servo
    horn = group("horn", [module("servo_horn", [lever, part(centre, "servo_horn_screw", "steel")]), *joint])
    u, end = _way(LINKAGE[level][0]), _way(LINKAGE[level][0]) * cfg.servo_offset
    rod = _y_cyl(3.5, 0, 0, y + ROD[0], y + ROD[1]) + _y_cyl(3.5, end.X, end.Z, y + ROD[0], y + ROD[1])
    rod += Plane(origin=(0, y + sum(ROD) / 2, 0), z_dir=u) * cyl(1.25, 0, cfg.servo_offset)
    for at in (Vector(0, 0, 0), end):
        rod -= _y_cyl(1.55, at.X, at.Z, y, y + 30)
    pushrod = part(rod, "pushrod", "steel")
    pushrod.location = Location()
    return group(f"linkage_{level}", [part(body, f"servo_{level}", "servo"), horn, pushrod, *standoffs, group("fasteners", hardware)])


def _bushings(cfg: SorterConfig) -> list:
    """Flanged 3 x 7 bushings from the outside. A 683ZZ bearing fits the same 7 mm bore."""
    r, t, out = cfg.bushing_diameter / 2, cfg.chute_wall, []
    seat = tube(r, cfg.rod_diameter / 2 + 0.02, 0, t) + tube(r + 1, cfg.rod_diameter / 2 + 0.02, t, t + 1)
    for level, side in product(range(1, cfg.levels), (LEFT, RIGHT)):
        x, z = cfg.hinge(level)
        out.append(part(Plane(origin=(x, side * cfg.half_width(level), z), z_dir=(0, side, 0)) * seat, "flanged_bushing", "steel"))
    return out


def build_chute(cfg: SorterConfig) -> Compound:
    levels = range(1, cfg.levels)
    chute = group("chute", [
        group("chute_walls", [*_shells(cfg), *(_sill(cfg, level) for level in levels), _hood(cfg), group("fasteners", _hardware(cfg))]),
        *(_flap(cfg, level) for level in levels), group("bushings", _bushings(cfg)), *(_linkage(cfg, level) for level in levels)])
    RigidJoint("mount", chute, Location((0, 0, 0)))
    for level in levels:
        x, z = cfg.hinge(level)
        RevoluteJoint(f"flap_{level}", chute, axis=Axis((x, 0, z), (0, 1, 0)), angle_reference=(0, 0, 1), angular_range=(0, open_angle(cfg)))
    return chute


def set_flaps(cfg: SorterConfig, chute: Compound, open_level: int | None, angle: float | None = None) -> None:
    """Open one flap, fully or to an angle, or none. Leaves the chute at its own origin."""
    chute.location = Location()  # flap poses are relative to the chute
    nodes = {c.label: c for c in chute.children}
    for level in range(1, cfg.levels):
        turn = (open_angle(cfg) if angle is None else angle) if level == open_level else 0.0
        chute.joints[f"flap_{level}"].attach(nodes[f"flap_{level}"].joints["hinge"], angle=turn)
        linkage = nodes[f"linkage_{level}"]
        parts = {c.label: c for c in linkage.children}
        x, z = servo_axis(cfg, level)
        parts["horn"].location = Pos(x, 0, z) * Rot(0, turn, 0)
        (px, pz), (x, z) = crank_pin(cfg, level, turn), cfg.hinge(level)
        parts["pushrod"].location = Location((x + px, 0, z + pz))
        linkage.children = list(linkage.children)
    # Moving a child does not refresh the parent's kernel shape; reassigning does.
    chute.children = list(chute.children)
