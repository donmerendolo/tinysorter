"""Drop chute: one smooth body, open towards the drum, with a lip over every level, the flaps that serve them, and a wide mouth under C4.

In plan its inner face stands on x = `chute_near`. Everything is drawn in the frame of the chute, which the machine turns by `chute_angle`, as
intersections of outlines seen from the side (x, z) and from the drum (y, z). Flap 1 parts the chute like an upside-down Y: under the throat it leans
in over the bins of level 1, and everything slides out into the shaft behind them, or it leans out and closes that shaft. The shaft steps out under an
elbow, is flat behind flap 2, where it narrows in Y alone, and leans in under the lowest flap. Over the throat all four walls lean out up to the feeder
plate. With every flap at rest, everything drops to the lowest level. How the body is divided for the printer, hung up and driven is left to Phase 3.
ponytail: nothing closes a flap whose servo loses power while it is open; add return springs if that has to be fail-safe.
"""

from math import cos, hypot, radians, sin, tan

from build123d import Axis, Compound, Location, Plane, RevoluteJoint, RigidJoint, Rot, Solid

from .bins import LOW_FRONT
from .core import box, cyl, group, part, prism
from .params import SorterConfig

RAMP = 3.8  # vertical thickness of a ramp: 3 mm square to it
SWEEP = 0.35  # the root of a lip is cut back that much from the way of the tongue of its flap
TONGUE = 7.4  # length of the sliding face of flap 2 beyond its hinge, over the root of the lip
HOOD, HOOD_OUT = 2.4, 40.0  # thickness of the visor over bin 1 at its end, and how far that is over the bin, beyond the lip
BIN_SPARE, LEAN_IN = 2.0, 0.1  # of the way into bin 1: how far it ends inside the walls of the bin, and how much either cheek leans in, by its height
TIP_ROOM = 1.8  # between the resting tip of flap 1 and the root of the visor


def _side(points, half: float = 300.0) -> Solid:
    """Prism across the chute, from an outline in (x, z)."""
    return prism(points, Plane.XZ, half, both=True)


def _front(profile, grow: float) -> Solid:
    """Prism through the chute, symmetrical about its middle, from (z, half width) from the top down."""
    points = [(y + grow, z) for z, y in profile]
    return prism([*points, *((-y, z) for y, z in points[::-1])], Plane.YZ, 400)


def _y_cyl(radius, x, z, half) -> Solid:
    return Plane(origin=(x, -half, z), z_dir=(0, 1, 0)) * cyl(radius, 0, 2 * half)


def shelf_under(cfg: SorterConfig, level: int) -> float:
    """Underside of the shelf of a level."""
    return cfg.level_z(level) - cfg.deck_ply


def sill_low(cfg: SorterConfig, level: int) -> float:
    """Lower end of the sill of a level; under it is the window of the next one."""
    return shelf_under(cfg, level) + 7.5


def split_z(cfg: SorterConfig) -> float:
    """Where the body can be divided so that each half fits the printer: level with the window under the uppermost shelf, clear of the funnels."""
    return shelf_under(cfg, 1) - 4


def throat_top(cfg: SorterConfig) -> float:
    """Height from which the sides of the mouth lean out: over both tips of flap 1."""
    return max(cfg.throat[1::2])


def widths(cfg: SorterConfig) -> list[tuple[float, float]]:
    """Inner half width by height, from the top of the throat down: every step is a funnel of 48 deg or more."""
    top, w, last = throat_top(cfg), cfg.half_width, cfg.levels
    low = cfg.lip(1)[1] - cfg.lip_edge - 0.5  # just under the lip of level 1; from there on it narrows over the end of the next flap
    out = [(top, w(1)), (low, w(1)), (low - cfg.funnel * (w(1) - w(2)), w(2))]
    if last == 3:
        z = cfg.hinge(2)[1]
        out += [(z - TONGUE - 1, w(2)), (z - TONGUE - 13, w(3))]
    return [*out, (0.0, w(last))]


def _sill(cfg: SorterConfig, level: int) -> Solid:
    """Inner wall under a lip, and the lip, in (x, z). Its root is cut back along the way of the end of the flap, and
    it ends flush with the face towards the drum. A nose at the lower end of the first covers the closed flap of the second."""
    near, inner = cfg.chute_near, cfg.chute_near + cfg.chute_wall
    (x, z), low = cfg.lip(level), sill_low(cfg, level)
    points = [(near, low), (inner, low), (inner, cfg.ramp_z(level, inner)), (x, z), (x, z - cfg.lip_edge), (near, cfg.ramp_z(level, near) - RAMP)]
    if level + 1 < cfg.levels:  # over the edge of the next flap
        nose, tip = cfg.hinge(level + 1)[0] - cfg.flap_barrel + 0.4, flap_ends(cfg, level + 1)[1] + 0.6
        points[1:2] = [(inner, low), (inner, tip), (nose, tip), (inner, tip + 2 * (nose - inner))]
    hx, hz = cfg.hinge(level)
    room = _y_cyl(flap_reach(cfg, level) + SWEEP, hx, hz, cfg.half_width(level))
    if level == 1:  # the lip hangs on what is left under the barrel, and makes way for the resting panel
        points[-1] = near, hz - cfg.flap_barrel - 3.4
        a, r = radians(cfg.flap_1_rest), cfg.flap_barrel + SWEEP
        foot = hx - r * sin(a), hz - r * cos(a)
        room += _side([foot, (hx, hz + 20), (foot[0] - 20 * cos(a), foot[1] + 20 * sin(a))], cfg.half_width(level))
    return _side(points) - room


def foot_of_wall(cfg: SorterConfig) -> tuple[tuple[float, float], tuple[float, float]]:
    """Where the leaning outer wall meets the lowest ramp, inside, and outside under it, in (x, z)."""
    lean, slope = tan(radians(cfg.chute_taper)), tan(radians(cfg.ramp_deg))

    def meet(x, drop):  # of the wall through (x, taper_top) and the line of the ramp, lowered by `drop`
        at = (x - lean * (cfg.taper_top - cfg.ramp_z(cfg.levels, 0) + drop)) / (1 - lean * slope)
        return at, cfg.ramp_z(cfg.levels, at) - drop

    return meet(cfg.chute_far, 0.0), meet(cfg.chute_far + cfg.chute_wall / cos(radians(cfg.chute_taper)), RAMP)


def cheek_low(cfg: SorterConfig) -> list[tuple[float, float]]:
    """Lower edge of both cheeks over bin 1 in (x, z), from the end of the visor to the lip: clear of the bins that pass below, whose walls rise inwards
    from the height of the front rim."""
    x0, x2, rim = cfg.lip(1)[0] - HOOD_OUT, cfg.lip(1)[0], cfg.level_z(1) + cfg.front_height(1) + cfg.rim_clearance
    lean = cos(radians(cfg.bin_angle(1) / 2))  # rise of the walls of a bin towards the axis

    def over(x):  # the walls there, with that clearance square to them
        return cfg.rim_clearance * (hypot(1, lean) - 1) + lean * (x2 - LOW_FRONT - hypot(x, cfg.bin_inside(x) - BIN_SPARE))

    x1 = x0 + over(x0) * (x2 - 2 - x0) / (over(x0) - over(x2 - 2))  # straight on to where it comes down to the rim
    return [(x0, rim + over(x0)), (x1, rim), (x2, rim)]


def _beyond_bin(cfg: SorterConfig, wall: float) -> Compound:
    """What lies beyond both cheeks, to cut away: at their lower edge they end inside the walls of bin 1, whose width falls inwards, and they lean in so
    little that flap 1 has all of its width at rest."""
    (x0, z0), (x1, z1), _ = cheek_low(cfg)
    along = (cfg.bin_inside(x1) - cfg.bin_inside(x0)) / (x1 - x0) + LEAN_IN * (z0 - z1) / (x1 - x0)
    y = cfg.bin_inside(x1) - BIN_SPARE - along * x1 - LEAN_IN * z1 + wall * hypot(1, along, LEAN_IN)  # of that plane at x = z = 0
    left, right = (box(0, cfg.chute_near, min(0, 200 * s), max(0, 200 * s), z1 - 10, cfg.throat[1])
                   & Plane(origin=(0, s * y, 0), z_dir=(-along, s, -LEAN_IN)) * box(-900, 900, -900, 900, 0, 900) for s in (-1, 1))
    return left + right


def _beyond_plate(cfg: SorterConfig, wall: float) -> Solid:
    """What the edges of the plate and the top beam cut off the mouth."""
    low, tall = throat_top(cfg), cfg.under_plate + 2 - throat_top(cfg)
    return box(0, 400, -200, 200, low, low + tall) - prism(cfg.mouth(wall), Plane.XY.offset(low - 1), tall + 2)


def hood_low(cfg: SorterConfig, x: float) -> float:
    """Underside of the visor: along the ramp of level 1, just over the largest ball."""
    return cfg.ramp_z(1, x) + 1.0 + (cfg.ball_upper + 1.8) / cos(radians(cfg.ramp_deg))


def chute_body(cfg: SorterConfig) -> Solid:
    """The visor over the way out of level 1 is part of it: what bounces off the ramp stays over its bin, and it covers the resting tip of flap 1 from below."""
    near, t, top, last, k = cfg.chute_near, cfg.chute_wall, cfg.under_plate, cfg.levels, cfg.funnel
    wide, (lip_x, lip_z), (x0, z0, x1, z1) = cfg.chute_far, cfg.lip(last), cfg.throat
    skin, cheek = t * cfg.leaning, cheek_low(cfg)
    end, root = cheek[0][0], cfg.hinge(1)[0] - cfg.flap_1_length * cos(radians(cfg.flap_1_rest)) - TIP_ROOM  # of the visor
    # its outline from the side, from the inner end of the mouth down past the visor and every lip to the foot, and up along the outer wall
    edge = [(x0 - skin - (top - z0) / k, top), (x0 - skin - 2 / k, z0 + 2), (end, hood_low(cfg, end) + HOOD / cos(radians(cfg.ramp_deg))), *cheek]
    for level in range(1, last + 1):
        x, roof = cfg.lip(level)[0], shelf_under(cfg, level - 1) - 4 if level > 1 else top
        edge += [(near, roof), (x, roof - (near - x) * tan(radians(cfg.ramp_deg)))] if level > 1 else []
        edge += [(x, cfg.ramp_z(level, x)), (near, cfg.ramp_z(level, near))] if level < last else []
    (in_x, in_z), (out_x, out_z) = foot_of_wall(cfg)
    bend = t * tan(radians(cfg.chute_taper) / 2)  # so that the wall is as thick where it leans
    foot = [(lip_x, lip_z), (lip_x, lip_z - cfg.lip_edge), (near - 4, cfg.ramp_z(last, near - 4) - RAMP), (out_x, out_z), (wide + t, cfg.taper_top - bend)]
    outer = [(wide + t, z1 - k * (wide + t - x1 - skin)), (x1 + skin, z1), (x1 + skin + (top - z1) / k, top)]
    # and that of its inside, open towards the drum
    away, over = end - 10, top + 1
    hollow = [(away, cfg.ramp_z(last, away)), (in_x, in_z), (wide, cfg.taper_top), (wide, cfg.elbow_low), (x1, z1), (x1 + (over - z1) / k, over),
              (x0 - (over - z0) / k, over), (x0, z0), (root, z0), (root, hood_low(cfg, root)), (away, hood_low(cfg, away))]
    sides, high = widths(cfg), throat_top(cfg)
    outside = _front([(top, sides[0][1] + (top - high) / k + skin - t), (high - (skin - t) * k, sides[0][1]), *sides[1:]], t)
    inside = _front([(over, sides[0][1] + (over - high) / k), *sides], 0)
    body = (_side([*edge, *foot, *outer]) & outside) - _beyond_bin(cfg, t) - _beyond_plate(cfg, t)
    body -= (_side(hollow) & inside) - _beyond_bin(cfg, 0) - _beyond_plate(cfg, 0)
    return part(body.fuse(*(_sill(cfg, level) & outside for level in range(1, last))).clean(), "chute_body", "print_wall")


# Flaps -----------------------------------------------------------------------------

def open_angle(cfg: SorterConfig, level: int) -> float:
    """How far a flap turns from rest to open."""
    return 180 - cfg.flap_1_rest - cfg.flap_1_open if level == 1 else 90 - cfg.ramp_deg


def flap_reach(cfg: SorterConfig, level: int) -> float:
    """Radius of what turns over the root of the lip: the barrel of flap 1, and the end of the tongue of flap 2."""
    return cfg.flap_barrel if level == 1 else hypot(cfg.flap_barrel, TONGUE)


def flap_ends(cfg: SorterConfig, level: int) -> tuple[float, float]:
    """Lowest and highest z of a closed flap 2."""
    z = cfg.hinge(level)[1]
    return z - TONGUE, z + cfg.flap_length(level)


def _flap(cfg: SorterConfig, level: int) -> Compound:
    """Flap at rest with its hinge at the origin, in one outline all along. Both faces of flap 1 slide, so it is as thick as its barrel, and its tip is
    a ridge. The panel of flap 2 is tangent to its barrel on one side, and its end slants back from there, so that nothing can rest on it."""
    r, t, long, width = cfg.flap_barrel, cfg.flap_panel, cfg.flap_length(level), cfg.half_width(level) - cfg.flap_side_gap
    k = r * cos(radians(45))
    if level == 1:
        ridge = cfg.tip_ridge
        body = _side([(-r, 0), (-r, long - ridge), (0, long), (r, long - ridge), (r, 0)], width) + _y_cyl(r, 0, 0, width)
        body = Rot(0, cfg.flap_1_rest - 90, 0) * body
    else:
        body = _side([(-r, 0), (-r, long), (t - r, long - t), (t - r, 2 * k - t + r), (k, k), (0, 0)], width) + _y_cyl(r, 0, 0, width)
        body += _side([(-r, 0), (-r, -TONGUE), (1 - r, -TONGUE), (0.6, -2.9), (0, 0)], width)
    flap = group(f"flap_{level}", [part(body, f"flap_panel_{level}", "print_flap")])
    RigidJoint("hinge", flap, Location(Plane(origin=(0, 0, 0), x_dir=(0, 0, 1), z_dir=(0, 1, 0))))
    return flap


def build_chute(cfg: SorterConfig) -> Compound:
    levels = range(1, cfg.levels)
    chute = group("chute", [chute_body(cfg), *(_flap(cfg, level) for level in levels)])
    RigidJoint("mount", chute, Location((0, 0, 0)))
    for level in levels:
        x, z = cfg.hinge(level)
        RevoluteJoint(f"flap_{level}", chute, axis=Axis((x, 0, z), (0, 1, 0)), angle_reference=(0, 0, 1), angular_range=(0, open_angle(cfg, level)))
    return chute


def set_flaps(cfg: SorterConfig, chute: Compound, open_level: int | None, angle: float | None = None) -> None:
    """Open one flap, fully or to an angle, or none. Leaves the chute at its own origin."""
    chute.location = Location()  # flap poses are relative to the chute
    nodes = {c.label: c for c in chute.children}
    for level in range(1, cfg.levels):
        turn = (open_angle(cfg, level) if angle is None else angle) if level == open_level else 0.0
        chute.joints[f"flap_{level}"].attach(nodes[f"flap_{level}"].joints["hinge"], angle=turn)
    # Moving a child does not refresh the parent's kernel shape; reassigning does.
    chute.children = list(chute.children)
