"""Fixed drop chute: laser-cut 3 mm walls and mouths, wedge flaps on stub pivots, servo linkages.

The chute frame has its origin on the chute centre line at floor level, and the drum lies towards
-X. Profiles are drawn in the machine's radius/height plane, where the clearances to the drum are
defined, and moved to the chute frame at the end.
"""

from functools import lru_cache
from itertools import product
from math import cos, floor, hypot, radians, sin, sqrt, tan

from build123d import (
    Axis, Compound, Edge, Face, Location, Plane, Pos, RevoluteJoint, RigidJoint, Rot, Solid, Vector,
    Wire,
)

from .bins import CORNER, Panel
from .core import (
    TIE, bed, bolted, box, cap_screw, countersink, cyl, ease, group, locknut, module,
    part, polygon, prism, rounded, screw_length, t_slot_bolt, tube,
)
from .params import SorterConfig

Y = Vector(0, 1, 0)
LEFT, RIGHT = 1, -1  # sides of the chute, +Y and -Y; the servos are on the left


def hinge(cfg: SorterConfig, level: int) -> tuple[float, float]:
    """x and z of a flap hinge in the chute frame."""
    return cfg.hinge_radius - cfg.chute_x, cfg.level_z(level) + cfg.hinge_above_bin


def _rect(x0, x1, z0, z1) -> Face:
    return polygon([(x0, z0), (x1, z0), (x1, z1), (x0, z1)])


def _along(origin, way, s0, s1, t0, t1) -> Face:
    """Rectangle given by lengths along a unit vector and across it, to the left."""
    (ox, oz), (ux, uz) = origin, way
    return polygon([(ox + s * ux - t * uz, oz + s * uz + t * ux)
                    for s, t in ((s0, t0), (s1, t0), (s1, t1), (s0, t1))])


def _disc(radius, x, z) -> Face:
    return Face(Wire.make_circle(radius)).moved(Location((x, z, 0)))


def _upright(y_outer: float) -> Plane:
    """Plane of a panel parallel to the chute sides: sketches are (radius, height), and the panel
    grows from `y_outer` towards -Y."""
    return Plane.XZ.offset(-y_outer)


# Mouths --------------------------------------------------------------------------

def hood_roof(cfg: SorterConfig) -> tuple[list, list]:
    """Outer face and underside of the hood roof as (radius, height above the bins), top first.

    One straight board, parallel to the slanted front of the bin above and `hood_clearance`
    away from it. It starts at the chute and ends where the mouth between it and the lip tip is
    `hood_mouth` wide, so nothing narrower than the lip follows."""
    # 60 and 90 deg bins may have 15 deg half facets, whose edges lean least
    lean = tan(radians(cfg.bin_front_slant)) / cos(radians(15))
    n, t = hypot(1, lean), cfg.ply
    along, away = (lean / n, 1 / n), (-1 / n, lean / n)
    corner = cfg.drum_outer_radius - cfg.bin_front_height * lean  # of the bin above
    near = corner + cfg.hood_clearance * n  # outer face at the height of the bin above

    tip, z_tip = cfg.lip_tip_x, cfg.lip_tip_z
    square = (tip - near - t * n - (z_tip - cfg.level_pitch) * lean) / n
    if square >= cfg.hood_mouth:
        raise ValueError("the hood roof never comes near the lip: check slant and pitch")
    s = sqrt(cfg.hood_mouth**2 - square**2)
    end = [p + square * a + s * b for p, a, b in zip((tip, z_tip), away, along)]
    x_top = cfg.chute_x - cfg.chute_outer / 2 - 0.3  # just in front of the chute walls
    under = [(x_top, end[1] + (x_top - end[0]) / lean), tuple(end)]
    outer = [(x + t * away[0], z + t * away[1]) for x, z in under]
    return outer, under


def hood_visor(cfg: SorterConfig) -> tuple[list, list]:
    """Outer face and underside of the visor, like `hood_roof`: a flat board that goes on from the lower end of the
    roof, sloping down over the bin, and throws pins that bounce up or sideways back into it. The boards are cut
    square, so its upper corner stays a little below the end of the roof."""
    outer, under = hood_roof(cfg)
    x, z = cfg.hood_reach_radius, cfg.bin_side_height + cfg.visor_lift
    down = Vector(under[1][0] - under[0][0], under[1][1] - under[0][1]).normalized()
    drop = 0.0
    while True:  # the outer upper corner just clears the end of the roof
        top = Vector(*under[1]) + down * drop
        way = (Vector(x, z) - top).normalized()
        away = Vector(way.Y, -way.X)
        if (top + away * cfg.ply - Vector(*under[1])).dot(down) >= 0.3:
            break
        drop += 0.1
    ends = [top, Vector(x, z)]
    return [tuple(p + away * cfg.ply)[:2] for p in ends], [tuple(p)[:2] for p in ends]


def hood_throat(cfg: SorterConfig) -> float:
    """Tightest passage between the roof or the visor and what pieces slide on: the lip and the nose and the
    sliding face of the open flap."""
    _, under = hood_roof(cfg)
    roof = Edge.make_line(*under)
    lip = Edge.make_line((cfg.lip_tip_x, cfg.lip_tip_z), cfg.lip_root)
    nose, up = open_flap_face(cfg)
    visor = Edge.make_line(*hood_visor(cfg)[1])
    return min(over.distance_to(low) for over in (roof, visor) for low in (lip, Edge.make_line(nose, up)))


def open_flap_face(cfg: SorterConfig) -> tuple[tuple[float, float], tuple[float, float]]:
    """Lower and upper end of the sliding face of an open flap, as (radius, height above bins)."""
    a = radians(cfg.flap_open_angle)

    def opened(x, z):
        return (cfg.hinge_radius + x * cos(a) + z * sin(a),
                cfg.hinge_above_bin - x * sin(a) + z * cos(a))

    return opened(*_nose(cfg)), opened(0, cfg.flap_length)


def sill_low(cfg: SorterConfig) -> float:
    """Lower edge of a mouth's sill above its bins: just over the closed flap of the level below,
    so that no recess can catch a piece."""
    return cfg.hinge_above_bin + cfg.flap_length + 1.3 - cfg.level_pitch


def _hood_bolts(cfg: SorterConfig) -> list[tuple[float, float]]:
    """Radius and height above the bins of the two bolts through each cheek."""
    x, z = cfg.chute_x - 35, cfg.hinge_above_bin
    return [(x, z - 30), (x, z + 35)]


SILL_TAB = (-28, -12)  # below the hinge


@lru_cache(maxsize=None)
def hood_panels(cfg: SorterConfig, top_level: bool = False) -> tuple[Panel, ...]:
    """Closed mouth of one window from six flat 3 mm panels: two cheeks, straight roof, visor, lip and
    sill. Heights are above the bins of the level.

    The cheeks lap the outside of the chute sides. The tabs of the sill rest in open notches of
    those sides, so the whole mouth slides on from the drum side and four bolts hold it. Each roof
    covers the joint with the sill of the mouth above, so mouths come off from the bottom up. The
    top one is cut off level below the feeder plate, which closes it."""
    t, fit, z_hinge = cfg.ply, cfg.joint_fit, cfg.hinge_above_bin
    face, inner, outer = cfg.chute_x - cfg.chute_outer / 2, cfg.chute_inner / 2, cfg.chute_outer / 2
    tab = outer + t - fit  # tabs end just inside the outer face of the cheeks
    roof, under = hood_roof(cfg)
    ceiling = cfg.under_plate - cfg.level_z(1) - 0.2 if top_level else 1e3

    # Roof, drawn as (across, up from its lower end)
    length = hypot(under[0][0] - under[1][0], under[0][1] - under[1][1])
    up = ((under[0][0] - under[1][0]) / length, (under[0][1] - under[1][1]) / length)
    if top_level:
        length = min(length, (ceiling - under[1][1] - t * up[0]) / up[1])
    roof_tabs = [(0.16 * length, 0.34 * length), (0.62 * length, 0.80 * length)]
    board = _rect(fit - outer, outer - fit, 0, length)
    for a, b in roof_tabs:
        board += _rect(-tab, tab, a, b)
    away = Vector(-up[1], 0, up[0])
    panels = [Panel("hood_roof", board.face(), Plane(
        origin=(under[1][0], 0, under[1][1]), x_dir=(0, -1, 0), z_dir=away))]

    # Visor, drawn the same way. Its tabs stay clear of the lower edge of the cheeks
    v_outer, v_under = hood_visor(cfg)
    v_length = hypot(v_under[0][0] - v_under[1][0], v_under[0][1] - v_under[1][1])
    v_up = tuple((a - b) / v_length for a, b in zip(*v_under))
    v_tab = (0.28 * v_length, 0.72 * v_length)
    v_away = Vector(-v_up[1], 0, v_up[0])
    panels.append(Panel("hood_visor", (_rect(fit - outer, outer - fit, 0, v_length) + _rect(-tab, tab, *v_tab)).face(), Plane(
        origin=(v_under[1][0], 0, v_under[1][1]), x_dir=(0, -1, 0), z_dir=v_away)))

    # Lip, drawn as (across, up from its tip). Its upper corners pass between the hinge ears.
    slope = radians(cfg.lip_slope)
    rise = (cos(slope), sin(slope))
    tip = (cfg.lip_tip_x, cfg.lip_tip_z)
    length = (cfg.lip_root[0] - tip[0]) / rise[0]
    ear = (cfg.hinge_radius - EAR - 0.5 - tip[0]) / rise[0] - t * rise[1]
    lip_tab = (0.30 * length, 0.64 * length)
    lip = (_rect(fit - outer, outer - fit, 0, ear) + _rect(0.3 - inner, inner - 0.3, 0, length)
           + _rect(-tab, tab, *lip_tab))
    panels.append(Panel("hood_lip", lip.face(), Plane(
        origin=Vector(tip[0], 0, tip[1]) - Vector(-rise[1], 0, rise[0]) * t, x_dir=(0, -1, 0),
        z_dir=(-rise[1], 0, rise[0]))))

    # Sill, in the plane of the missing chute wall
    low = sill_low(cfg)
    a, b = z_hinge + SILL_TAB[0], z_hinge + SILL_TAB[1]
    sill = (_rect(fit - inner, inner - fit, low, z_hinge - cfg.flap_barrel - 0.4)
            + _rect(-tab, tab, a, b))
    panels.append(Panel("hood_sill", sill.face(), Plane(
        origin=(face, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))))

    # Cheeks. They stay `hood_clearance` above the sloping tops of the bin walls and `visor_lift` above the level ones.
    reach, edge = cfg.hood_reach_radius, 4.0
    fall = (cfg.bin_side_height - cfg.bin_front_height) / (
        cfg.side_step_radius - cfg.side_shoulder_radius)
    nose = v_under[1][1]
    knee = cfg.side_step_radius - (nose - cfg.bin_front_height - (cfg.hood_clearance + 0.3) * hypot(1, fall)) / fall
    over = [(x + edge * away.X, z + edge * away.Z) for x, z in roof]
    # where the edges over roof and visor meet
    bend = (Edge.make_line(over[0], tuple(b + 9 * (b - a) for a, b in zip(*over)))
            & Edge.make_line(*(tuple(p + edge * a + k * u for p, a, u in zip(q, (v_away.X, v_away.Z), v_up)) for q, k in zip(v_outer, (90, -9))))).vertex()
    bend = bend.X, bend.Y
    crown = v_outer[1][1] + edge * v_away.Z + (reach - v_outer[1][0] - edge * v_away.X) * v_up[1] / v_up[0]
    lap, gap, bolts = cfg.chute_x - 26, face + 0.2, _hood_bolts(cfg)
    rim = cfg.bin_front_height + cfg.lip_clearance
    cheek = polygon([
        (reach, nose), (reach, crown), bend, over[0], (face - 0.2, over[0][1]),
        (face - 0.2, z_hinge + 50), (lap, bolts[1][1] + 8), (lap, bolts[0][1] - 8),
        (gap + 8, low + 0.5), (gap, low + 0.5), (gap, rim), (tip[0] + t * rise[1], rim), (knee, nose)])
    if not top_level:  # there these corners are cut off
        cheek = rounded(cheek, CORNER, over[0])
    cheek = rounded(cheek, CORNER, bend, (reach, nose), (reach, crown), (lap, bolts[1][1] + 8),
                    (lap, bolts[0][1] - 8))
    # Open slot round the bushing: the mouth comes off without touching the pivot
    cheek -= _rect(cfg.hinge_radius, lap + 1, z_hinge - 5, z_hinge + 5)
    cheek -= _disc(5, cfg.hinge_radius, z_hinge)
    for s0, s1 in roof_tabs:
        cheek -= _along(under[1], up, s0 - fit, s1 + fit, -fit, t + fit)
    cheek -= _along(v_under[1], v_up, v_tab[0] - fit, v_tab[1] + fit, -fit, t + fit)
    cheek -= _along(tip, rise, lip_tab[0] - fit, lip_tab[1] + fit, -t - fit, fit)
    cheek -= _rect(face - fit, face + t + fit, a - fit, b + fit)
    for x, z in bolts:
        cheek -= _disc(1.6, x, z)
    if top_level:
        cheek &= _rect(0, 400, -200, ceiling)
    panels += [Panel("hood_cheek_left", cheek.face(), _upright(outer + t)),
               Panel("hood_cheek_right", cheek.face(), _upright(-outer))]
    return tuple(panels)


def _hood(cfg: SorterConfig, level: int) -> Compound:
    where = Location((-cfg.chute_x, 0, cfg.level_z(level)))
    parts = [p.solid(cfg.ply).moved(where) for p in hood_panels(cfg, level == 1)]
    hardware = []
    for x, z in _hood_bolts(cfg):
        for side in (LEFT, RIGHT):
            hardware += _csk_and_nut((x, side * cfg.chute_inner / 2, z), Y * side, 2 * cfg.ply)
    return group(f"hood_{level}", [*parts, group("fasteners", [s.moved(where) for s in hardware])])


def _csk_and_nut(at, way, grip: float) -> list:
    """Flush screw from the inside of the chute, washer and nut on the outside."""
    return bolted(at, way, screw_length(grip, washers=1), grip=grip, flush=True)


# Flaps and their linkage -----------------------------------------------------------

def _nose(cfg: SorterConfig) -> tuple[float, float]:
    """Lower end of the sliding face, in the frame of a closed flap: x towards the outer wall."""
    r, n = cfg.flap_barrel, cfg.flap_nose
    return -r - r * n / cfg.flap_length, -n


# Stack of the linkage outwards from the chute, y in the chute frame, from the outer face. Between
# the arms and the mouths there is room for the locknuts, which end 52 mm from the centre line.
ARM, ROD, BODY = (10.0, 13.0), (13.2, 16.2), 19.5


def _arm(cfg: SorterConfig, hub: tuple[float, float, float], bore: float, label: str, material: str):
    """Lever in the plane of the linkage, with a hub given by its radius and both ends. It leans back
    by half the stroke when the flap is closed, so that the pushrod always works close to square.
    Returns the lever, and the screw and the locknut that hold the eye of the pushrod."""
    y, r, half = cfg.chute_outer / 2, cfg.crank_radius, radians(cfg.flap_open_angle / 2)
    pin = Vector(-r * sin(half), 0, r * cos(half))
    way = (pin.X / r, pin.Z / r)
    bar = _along((0, 0), way, 0, r, -3, 3) + _disc(3.5, pin.X, pin.Z)
    arm = _solid(bar, y + ARM[0], y + ARM[1]) + _y_cyl(hub[0], 0, 0, y + hub[1], y + hub[2])
    arm -= _y_cyl(bore, 0, 0, y, y + 30) + _y_cyl(1.55, pin.X, pin.Z, y, y + 30)
    return (part(arm, f"{label}_lever", material), cap_screw((pin.X, y + ROD[1], pin.Z), -Y, 12),
            locknut((pin.X, y + ARM[0], pin.Z), -Y))


def _solid(face: Face, y0: float, y1: float) -> Solid:
    """Extrude a (radius, height) sketch between two values of y."""
    return Panel("", face, _upright(y1), "print").solid(y1 - y0)


def _y_cyl(radius, x, z, y0, y1) -> Solid:
    """Cylinder along Y."""
    return Plane(origin=(x, y0, z), z_dir=(0, 1, 0)) * cyl(radius, 0, y1 - y0)


# The pivots of the flap are bought to length and pushed in from outside, straight along the hinge. Lengths along it:
SHAFT, SHAFT_IN = 40.0, 20.0  # D-shaft on the side of the servo, half of it in a blind socket of the flap
PIN, PIN_IN = 20.0, 10.3  # dowel pin on the free side; its collar then runs 0.2 mm off the bushing
SOCKET_END = 0.5  # air behind either
D_FLAT = 1.0  # from the axis of the D-shaft to its flat, the 2.5 mm size of the trade
CRANK_GRUB = 12.0  # from the outer face of the chute


def _d_shaft(radius: float, flat: float, y0: float, y1: float) -> Solid:
    """Along Y with its flat towards the drum: there the grub screw of the crank can be reached, and in the flap,
    which is printed standing up, the flat is a wall and not a ceiling."""
    return _y_cyl(radius, 0, 0, y0, y1) - box(-4, -flat, y0 - 1, y1 + 1, -4, 4)


def _flap(cfg: SorterConfig, level: int) -> Compound:
    """Closed flap rising from the hinge at its own origin, with everything that turns with it.

    The flap is a printed wedge, 6 mm thick round its pivots and 3 mm at its end: flush with the
    inside of the chute when closed, smooth on top when open. Its edges touch only with two thin
    lands. The rebate between them leaves whatever gets past a land free to fall out.

    Nothing is screwed inside the chute. The D-shaft slides into its socket and carries the torque; the grub screw of
    the crank holds it, and the linkage holds the crank. The pin is a light press fit, and its collar, which stops
    it at the bushing, is also the handle to pull it out by."""
    r, high, (xn, zn) = cfg.flap_barrel, cfg.flap_length, _nose(cfg)
    inner, outer = cfg.chute_inner / 2, cfg.chute_outer / 2
    width, bore = inner - cfg.flap_side_gap, cfg.rod_diameter / 2
    body = prism([(r, 0), (r, high), (0, high), (xn, zn), (xn + 1.8, zn), (0, -r)],
                 Plane.XZ, width, both=True) + _y_cyl(r, 0, 0, -width, width)
    rebate = [(r - 1, 6), (r - 1, high - 2), (1.05, high - 2), (1 - r + 0.2, 6)]
    for side in (LEFT, RIGHT):
        body -= _solid(polygon(rebate), *sorted((side * (width - 1.2), side * (width + 1))))
    # only the edge behind the closed flap is rounded: the others meet the plate, the walls and the lip
    body = body.solids()[0].fillet(1.5, [e for e in body.edges().filter_by(Axis.Y)
                                         if hypot(e.center().X, e.center().Z - high) < 1e-3])
    shaft, pin = width - SHAFT_IN, PIN_IN - width  # inner ends
    body -= _d_shaft(bore + 0.05, D_FLAT + 0.05, shaft - SOCKET_END, width + 1)
    body -= _y_cyl(bore, 0, 0, -width - 1, pin + SOCKET_END)
    crank, *joint = _arm(cfg, (5, 4, 17), bore + 0.05, "crank_arm", "aluminium")
    grub = Plane(origin=(0, outer + CRANK_GRUB, 0), z_dir=(-1, 0, 0))
    crank -= grub * cyl(1.5, 0.5, 6)
    def set_screw(name, at, way):
        """M3 x 3, sold with the piece that it is in, so it is no row of its own."""
        return part(Plane(origin=at, z_dir=way) * cyl(1.5, 0, 3), f"{name}_screw", "steel")

    # A 3 x 9 x 5 mm shaft collar; it turns inside the open slot of the cheek
    ring = _y_cyl(4.5, 0, 0, -outer - 6, -outer - 1.2) - _y_cyl(bore + 0.05, 0, 0, -90, 0)
    under = Plane(origin=(0, -outer - 3.6, 0), z_dir=(0, 0, -1))
    ring -= under * cyl(1.5, 1, 6)
    flap = group(f"flap_{level}", [
        part(body, "flap_panel", "print_flap"), part(_d_shaft(bore, D_FLAT, shaft, shaft + SHAFT), "pivot_shaft", "steel"),
        part(_y_cyl(bore, 0, 0, pin - PIN, pin), "pivot_pin", "steel"),
        module("crank_arm", [part(crank, "crank_arm_lever", "aluminium"), set_screw("crank_arm", (-D_FLAT, outer + CRANK_GRUB, 0), (-1, 0, 0))]), *joint,
        module("rod_collar", [part(ring, "rod_collar_ring", "steel"), set_screw("rod_collar", (0, -outer - 3.6, -bore - 0.05), (0, 0, -1))])])
    RigidJoint("hinge", flap, Location(Plane(origin=(0, 0, 0), x_dir=(0, 0, 1), z_dir=(0, 1, 0))))
    return flap


def servo_axis(cfg: SorterConfig, level: int) -> tuple[float, float]:
    x, z = hinge(cfg, level)
    return x + cfg.servo_offset, z


def crank_pin(cfg: SorterConfig, angle: float) -> tuple[float, float]:
    """x and z of the pin from the axis of its lever, with the flap at an angle."""
    a = radians(angle - cfg.flap_open_angle / 2)
    return cfg.crank_radius * sin(a), cfg.crank_radius * cos(a)


SERVO_HOLES = (-14.4, 35.1)  # heights of the holes in its ears, from the axis: 49.5 mm apart, and 10 mm crosswise


def _linkage(cfg: SorterConfig, level: int) -> Compound:
    """MG995 on the side of the chute, clear of the drum. Horn and crank arm are equally long and
    the pushrod is as long as the distance of their axes, so the flap copies the servo."""
    x, z = servo_axis(cfg, level)
    y = cfg.chute_outer / 2
    face = y + BODY
    flange = face + 7
    body = box(x - 9.9, x + 9.9, face, face + 37, z - 10, z + 30.7)
    body += box(x - 9.5, x + 9.5, flange, flange + 2.5, z - 17, z + 37.7)
    body += _y_cyl(6, x, z, y + ARM[1] + 0.1, face)
    body -= _y_cyl(1.55, x, z, y + ARM[1], y + ARM[0] + 8.5)  # centre screw of the horn
    standoffs, hardware = [], []
    for dz in SERVO_HOLES:
        post = box(x - 9.5, x + 9.5, y, flange, z + dz - 4.1, z + dz + 4.1)
        post = post.fillet(2, post.edges().filter_by(Axis.Y))
        for dx in (-5, 5):
            at = Vector(x + dx, y - cfg.chute_wall, z + dz)
            hole = _y_cyl(1.6, at.X, at.Z, y - 1, flange + 9)
            post, body = post - hole, body - hole
            hardware += _csk_and_nut(at, Y, flange + 2.5 - at.Y)
        post = ease(post.solids()[0], bed(post, Axis.Y))
        standoffs.append(part(post, "servo_standoff", "print"))
    lever, *joint = _arm(cfg, (6, *ARM), 1.55, "servo_horn", "servo")
    centre = cap_screw((0, y + ARM[0], 0), Y, 8)  # M3 x 8 from the bag of the servo
    horn = group("horn", [module("servo_horn", [lever, part(centre, "servo_horn_screw", "steel")]), *joint])
    length = cfg.servo_offset
    rod = _y_cyl(3.5, 0, 0, y + ROD[0], y + ROD[1]) + _y_cyl(3.5, length, 0, y + ROD[0], y + ROD[1])
    rod += Plane(origin=(0, y + sum(ROD) / 2, 0), z_dir=(1, 0, 0)) * cyl(1.25, 0, length)
    for end in (0, length):
        rod -= _y_cyl(1.55, end, 0, y, y + 30)
    pushrod = part(rod, "pushrod", "steel")
    pushrod.location = Location()
    return group(f"linkage_{level}", [
        part(body, f"servo_{level}", "servo"), horn, pushrod, *standoffs,
        group("fasteners", hardware)])


# Chute body ------------------------------------------------------------------------

EAR = 7.5  # the sides reach this far past the hinges, to hold the bushings


def _wall_tabs(low: float, high: float, count: int) -> list[tuple[float, float]]:
    """Tabs 20 mm long, spread evenly."""
    step = (high - low) / count
    return [(low + step * (k + 0.5) - 10, low + step * (k + 0.5) + 10) for k in range(count)]


SPLICE = 12.0  # screws of the joint, above and below it


def joint_z(cfg: SorterConfig) -> float:
    """Height of the butt joint between the upper chute and the lower cuff: over the rim of the
    bottom bins, where there is room outside the walls, and under the lowest mouth."""
    return floor(cfg.lowest_upper_z + sill_low(cfg)) - cfg.chute_joint_drop


def _mounts(cfg: SorterConfig) -> tuple[list, list]:
    """Screw positions on the sides (radius, height) and on the outer wall (y, height)."""
    z, (low, high) = cfg.under_plate - 18, bracket_heights(cfg)
    return ([(cfg.chute_x + dx, z) for dx in (-5, 35)],
            [(y, z) for z in (low - SPLICE, low + SPLICE, high) for y in (-22, 22)])


def _splice_bolts(cfg: SorterConfig) -> list[tuple[float, float]]:
    """Radius and height of the four bolts through each splice plate."""
    return [(cfg.chute_x + dx, joint_z(cfg) + dz) for dx in (-18, 32) for dz in (-SPLICE, SPLICE)]


def plate_holes(cfg: SorterConfig) -> list[tuple[float, float]]:
    """Machine x and y of the screws that hang the chute from the feeder plate."""
    return [(x, side * (cfg.chute_outer / 2 + 17)) for x, _ in _mounts(cfg)[0]
            for side in (LEFT, RIGHT)]


def bracket_heights(cfg: SorterConfig) -> tuple[float, float]:
    """The lower bracket clamps the joint of the outer wall."""
    return joint_z(cfg), cfg.under_plate - 70


# Ears of the left side behind the outer wall, for the wires of the servos: how far they reach, and the two slots of a zip tie
TIE_EAR, TIE_AT = 21.0, (5.5, 15.5)


def tie_heights(cfg: SorterConfig) -> list[float]:
    """Halfway between the tabs of the outer wall."""
    low, high = joint_z(cfg), cfg.under_plate
    return [low + (high - low) * k / 4 for k in (1, 2, 3)]


SPARE = [(10 + dx, dz) for dz in (45, 65) for dx in (0, 20)]  # spare M3 holes in the upper walls, above the joint


@lru_cache(maxsize=None)
def chute_panels(cfg: SorterConfig) -> tuple[Panel, ...]:
    """The flat walls, all drawn in true height; the sides over the radius, the others over y.

    Upper chute: two sides with closed slots and the outer wall. The mouths are its fourth side.
    Lower cuff: the same three walls and the inner wall, which runs on past the joint up to the
    lowest sill and so centres the cuff between the upper sides. The walls butt at one height,
    and a plate outside each side bridges them. Inside, every pair of walls is one plane."""
    t, fit = cfg.chute_wall, cfg.joint_fit
    inner, outer = cfg.chute_inner / 2, cfg.chute_outer / 2
    front, back = cfg.chute_x - outer, cfg.chute_x + outer
    z0, joint, z1 = cfg.chute_bottom_z, joint_z(cfg), cfg.under_plate
    rim = cfg.deck_top + cfg.bottom_wall_height + 6  # above it there is room outside the wall
    lower = cfg.lowest_upper_z + sill_low(cfg) - 0.3  # top of the inner wall
    side_bolts, back_bolts = _mounts(cfg)
    back_tabs = _wall_tabs(rim, joint, 1) + _wall_tabs(joint, cfg.under_plate, 4)
    front_tabs = _wall_tabs(z0, joint, 2)

    side = _rect(front, back, z0, z1) + _rect(front - 4, front + 1, z0, joint)
    side += _rect(back - 1, back + 4.5, rim, cfg.under_plate - 1)
    for a, b in back_tabs:
        side -= _rect(back - t - fit, back + fit, a - fit, b + fit)
    for a, b in front_tabs:
        side -= _rect(front - fit, front + t + fit, a - fit, b + fit)
    for level in range(1, cfg.upper_levels + 1):
        base = cfg.level_z(level)
        x, z = cfg.hinge_radius, base + cfg.hinge_above_bin
        side += polygon([(x - EAR, z - 7.2), (x + 1, z - 7.2), (x + 1, z + 14), (x - EAR, z + 6)])
        side -= _disc(cfg.bushing_diameter / 2 + 0.05, x, z)
        side -= _rect(front - 1, front + t + fit, z + SILL_TAB[0] - fit, z + SILL_TAB[1] + fit)
        for dx, dz in _hood_bolts(cfg):
            side -= _disc(1.6, dx, base + dz)
    for x, z in side_bolts + _splice_bolts(cfg):
        side -= _disc(1.6, x, z)
    for dx, dz in SPARE:
        side -= _disc(1.6, cfg.chute_x + dx, joint + dz)
    left = side
    for z in tie_heights(cfg):  # beside the bore, so that no zip tie is in the way of a piece or a flap
        left += rounded(_rect(back - 1, back + TIE_EAR, z - 9, z + 9), CORNER, (back + TIE_EAR, z - 9), (back + TIE_EAR, z + 9))
        for x in TIE_AT:
            left -= _rect(back + x - TIE[1] / 2, back + x + TIE[1] / 2, z - TIE[0] / 2, z + TIE[0] / 2)
    for level in range(1, cfg.upper_levels + 1):
        x, z = servo_axis(cfg, level)
        for dz in SERVO_HOLES:
            for dx in (-5, 5):
                left -= _disc(1.6, x + cfg.chute_x + dx, z + dz)

    def across(low, high, tabs):
        wall = _rect(fit - inner, inner - fit, low, high)
        for a, b in tabs:
            wall += _rect(fit - outer, outer - fit, a, b)
        return wall

    rear = across(z0, z1, back_tabs)
    for y, z in back_bolts:
        rear -= _disc(1.6, y, z)
    for dy, dz in SPARE:
        rear -= _disc(1.6, dy - 20, joint + dz)

    def facing(x):
        return Plane(origin=(x, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))

    walls = (("side_left", left, _upright(outer)), ("side_right", side, _upright(-inner)),
             ("outer_wall", rear, facing(back - t)))
    panels = [Panel(f"chute_{half}_{name}", (sketch & _rect(-500, 500, low, high)).face(), plane, "chute")
              for half, low, high in (("upper", joint, z1), ("lower", z0, joint))
              for name, sketch, plane in walls]
    panels.append(Panel("chute_lower_inner_wall", across(z0, lower, front_tabs).face(),
                        facing(front), "chute"))
    x0, x1 = cfg.chute_x - 28, cfg.chute_x + 42
    plate = rounded(_rect(x0, x1, joint - 22, joint + 22), 3,
                    *product((x0, x1), (joint - 22, joint + 22)))
    for x, z in _splice_bolts(cfg):
        plate -= _disc(1.6, x, z)
    for name, y in (("left", outer + t), ("right", -outer)):
        panels.append(Panel(f"chute_splice_{name}", plate.face(), _upright(y), "ply"))
    return tuple(panels)


def _walls(cfg: SorterConfig) -> list:
    """The panels as solids, with countersinks for the screw heads that face the pieces."""
    where, joint = Location((-cfg.chute_x, 0, 0)), joint_z(cfg)
    inner = cfg.chute_inner / 2
    side_bolts, back_bolts = _mounts(cfg)
    both = [(x - cfg.chute_x, z) for x, z in side_bolts + _splice_bolts(cfg)]
    left = []
    for level in range(1, cfg.upper_levels + 1):
        both += [(x - cfg.chute_x, z + cfg.level_z(level)) for x, z in _hood_bolts(cfg)]
        x, z = servo_axis(cfg, level)
        left += [(x + dx, z + dz) for dx in (-5, 5) for dz in SERVO_HOLES]
    cutters = {
        "side_left": [((x, inner, z), Y) for x, z in both + left],
        "side_right": [((x, -inner, z), -Y) for x, z in both],
        "outer_wall": [((inner, y, z), Vector(1, 0, 0)) for y, z in back_bolts],
    }
    out = []
    for panel in chute_panels(cfg):
        solid = panel.solid(cfg.chute_wall).moved(where)
        _, half, name = panel.name.split("_", 2)
        holes = [countersink(at, way).solids()[0] for at, way in cutters.get(name, ())
                 if (at[2] > joint) == (half == "upper")]
        out.append(part(solid.cut(*holes), panel.name, panel.material) if holes else solid)
    bolts = [_csk_and_nut((x - cfg.chute_x, side * inner, z), Y * side, 2 * cfg.chute_wall)
             for side in (LEFT, RIGHT) for x, z in _splice_bolts(cfg)]
    return [*out, group("fasteners", [s for pair in bolts for s in pair])]


def _mount_parts(cfg: SorterConfig) -> list:
    """What holds the chute: two printed angles under the feeder plate and two on the chute post, of
    which the lower one clamps the joint of the outer wall. Undo their screws, not the frame, and
    the chute comes out sideways."""
    inner, outer, top = cfg.chute_inner / 2, cfg.chute_outer / 2, cfg.under_plate
    side_bolts, back_bolts = _mounts(cfg)
    out, hardware, w = [], [], 5.0
    x0, x1 = side_bolts[0][0] - cfg.chute_x - 10, side_bolts[1][0] - cfg.chute_x + 10
    for side, name in ((LEFT, "chute_flange_left"), (RIGHT, "chute_flange_right")):
        way = Y * side

        def corners(y, z):
            """Edges across the width of the plates, for their free corners."""
            return [e for e in angle.edges() if abs(e.center().Y - side * y) < 1e-3
                    and abs(e.center().Z - z) < 1e-3]

        section = [(outer, top), (outer, top - 28), (outer + w, top - 28), (outer + w, top - w),
                   (outer + 27, top - w), (outer + 27, top)]
        angle = prism([(side * a, z) for a, z in section], Plane.YZ.offset((x0 + x1) / 2),
                      (x1 - x0) / 2, both=True)
        angle = angle.fillet(3, corners(outer + w, top - w))  # the root, which carries the chute
        ends = [e for e in angle.edges().filter_by(Axis.Y) if abs(e.center().Z - top + 28) < 1e-3]
        ends += [e for e in angle.edges().filter_by(Axis.Z) if abs(e.center().Y - side * (outer + 27)) < 1e-3]
        angle = angle.fillet(2.5, ends)
        angle = ease(angle.solids()[0], bed(angle, Axis.X))  # printed standing on one end
        for x, z in side_bolts:
            at = Vector(x - cfg.chute_x, side * inner, z)
            angle -= _y_cyl(1.6, at.X, z, *sorted((side * (outer - 1), side * (outer + w + 1))))
            hardware += _csk_and_nut(at, way, cfg.chute_wall + w)
            up = Vector(at.X, side * (outer + 17), cfg.feeder_plate_top)
            angle -= cyl(1.6, top - w - 1, top + 1, up.X, up.Y)
            hardware += _csk_and_nut(up, Vector(0, 0, -1), cfg.feeder_plate_thickness + w)
        out.append(part(angle, name, "print"))

    post = cfg.frame_half - cfg.chute_x
    for z, rows, half in zip(bracket_heights(cfg), ((-SPLICE, SPLICE), (0,)), (20, 12)):
        angle = box(outer, outer + w, -30, 30, z - half, z + half)
        angle = angle.fillet(2.5, angle.edges().filter_by(Axis.X))
        angle += box(outer, post + 8, 10.2, 16.2, z - 12, z + 12)
        angle = angle.solids()[0]
        angle = angle.fillet(2.5, [e for e in angle.edges().filter_by(Axis.Y) if abs(e.center().X - post - 8) < 1e-3])
        roots = [e for e in angle.edges().filter_by(Axis.Z)
                 if abs(e.center().X - outer - w) < 1e-3 and 10 < e.center().Y < 17]
        angle = angle.fillet(2, roots)
        angle = ease(angle, bed(angle, Axis.X))  # printed with the plate down
        angle -= _y_cyl(2.7, post, z, 9, 18)
        for y in (-11.0, 2.0):  # two ears for a zip tie, the wires between them; round holes print without support
            angle += box(outer + w - 0.1, outer + w + 10.5, y, y + 3.2, z - 5.5, z + 5.5)
            angle -= _y_cyl(2.1, outer + w + 5.5, z, y - 1, y + 4.2)
        for y, dz in product((-22, 22), rows):
            way = Vector(1, 0, 0)
            angle -= Plane(origin=(outer - 1, y, z + dz), z_dir=way) * cyl(1.6, 0, w + 2)
            hardware += _csk_and_nut((inner, y, z + dz), way, cfg.chute_wall + w)
        hardware += t_slot_bolt((post, 0, z), Y, (0, 0, 1), 16.2)
        out.append(part(angle, "chute_bracket", "print"))
    return [*out, group("fasteners", hardware)]


def _bushings(cfg: SorterConfig) -> list:
    """Flanged 3 x 7 bushings from the outside. A 683ZZ bearing fits the same 7 mm bore."""
    inner, r = cfg.chute_inner / 2, cfg.bushing_diameter / 2
    out = []
    for level in range(1, cfg.upper_levels + 1):
        for side in (LEFT, RIGHT):
            seat = tube(r, cfg.rod_diameter / 2 + 0.02, 0, cfg.chute_wall)
            seat += tube(r + 1, cfg.rod_diameter / 2 + 0.02, cfg.chute_wall, cfg.chute_wall + 1)
            x, z = hinge(cfg, level)
            plane = Plane(origin=(x, side * inner, z), z_dir=(0, side, 0))
            out.append(part(plane * seat, "flanged_bushing", "steel"))
    return out


def build_chute(cfg: SorterConfig) -> Compound:
    levels = range(1, cfg.upper_levels + 1)
    chute = group("chute", [
        group("chute_walls", _walls(cfg)), group("chute_mounts", _mount_parts(cfg)),
        *(_hood(cfg, level) for level in levels), *(_flap(cfg, level) for level in levels),
        group("bushings", _bushings(cfg)), *(_linkage(cfg, level) for level in levels)])
    RigidJoint("mount", chute, Location((0, 0, 0)))
    for level in levels:
        x, z = hinge(cfg, level)
        RevoluteJoint(f"flap_{level}", chute, axis=Axis((x, 0, z), (0, 1, 0)),
                      angle_reference=(0, 0, 1), angular_range=(0, cfg.flap_open_angle))
    return chute


def set_flaps(cfg: SorterConfig, chute: Compound, open_level: int | None,
              angle: float | None = None) -> None:
    """Open one flap, fully or to an angle, or none. Leaves the chute at its own origin."""
    chute.location = Location()  # flap poses are relative to the chute
    nodes = {c.label: c for c in chute.children}
    for level in range(1, cfg.upper_levels + 1):
        turn = (cfg.flap_open_angle if angle is None else angle) if level == open_level else 0.0
        chute.joints[f"flap_{level}"].attach(nodes[f"flap_{level}"].joints["hinge"], angle=turn)
        linkage = nodes[f"linkage_{level}"]
        parts = {c.label: c for c in linkage.children}
        x, z = servo_axis(cfg, level)
        parts["horn"].location = Pos(x, 0, z) * Rot(0, turn, 0)
        px, pz = crank_pin(cfg, turn)
        x, z = hinge(cfg, level)
        parts["pushrod"].location = Location((x + px, 0, z + pz))
        linkage.children = list(linkage.children)
    # Moving a child does not refresh the parent's kernel shape; reassigning does.
    chute.children = list(chute.children)
