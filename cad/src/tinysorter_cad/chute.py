"""Drop chute: one smooth body, open towards the drum, with a lip over every level, the flaps that close it there, and a wide mouth under C4.

In plan its inner face stands on x = `chute_near`. Everything is drawn in the frame of the chute, which the machine turns by `chute_angle`, as
intersections of outlines seen from the side (x, z) and from the drum (y, z). The outer wall is flat behind the flaps, where the chute narrows in Y
alone, and leans in under the lowest one. Over the end of the open flap of level 1 the outer wall and both sides lean out up to the feeder plate.
With its flaps closed, everything drops to the lowest level. How the body is divided for the printer, hung up and driven is left to Phase 3.
ponytail: nothing closes a flap whose servo loses power while it is open; add return springs if that has to be fail-safe.
"""

from math import cos, hypot, radians, tan

from build123d import Axis, Compound, Location, Plane, RevoluteJoint, RigidJoint, Solid

from .core import box, cyl, group, part, prism
from .params import SorterConfig

RAMP = 3.8  # vertical thickness of a ramp: 3 mm square to it
SWEEP = 0.35  # the root of a lip is cut back that much from the way of the tongue of its flap
FUNNEL = 1.12  # fall of the narrowing sides by their run, 48.2 deg: steep enough for LEGO
TONGUE = 7.4  # length of the sliding face of a flap beyond its hinge, over the root of the lip
HOOD, HOOD_OUT = 2.4, 24.0  # thickness of the visor at its end, and how far that is over the bin, beyond the lip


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


def widths(cfg: SorterConfig) -> list[tuple[float, float]]:
    """Inner half width by height, from the top down: every step is a funnel of 48 deg or more."""
    top, w, last = cfg.under_plate, cfg.half_width, cfg.levels
    low = cfg.lip(1)[1] - cfg.lip_edge - 0.5  # just under the lip of level 1; from there on it narrows over the end of the next flap
    out = [(top, w(1)), (low, w(1)), (low - FUNNEL * (w(1) - w(2)), w(2))]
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
    return _side(points) - _y_cyl(flap_reach(cfg) + SWEEP, hx, hz, cfg.half_width(level))


def foot_of_wall(cfg: SorterConfig) -> tuple[tuple[float, float], tuple[float, float]]:
    """Where the leaning outer wall meets the lowest ramp, inside, and outside under it, in (x, z)."""
    lean, slope = tan(radians(cfg.chute_taper)), tan(radians(cfg.ramp_deg))

    def meet(x, drop):  # of the wall through (x, taper_top) and the line of the ramp, lowered by `drop`
        at = (x - lean * (cfg.taper_top - cfg.ramp_z(cfg.levels, 0) + drop)) / (1 - lean * slope)
        return at, cfg.ramp_z(cfg.levels, at) - drop

    return meet(cfg.chute_far, 0.0), meet(cfg.chute_far + cfg.chute_wall / cos(radians(cfg.chute_taper)), RAMP)


def _mouth(cfg: SorterConfig, wall: float) -> Solid:
    """Inside of the part that widens up to the plate or, with the thickness of the wall, its outside. The sides open only beyond the closed flap of
    level 1: up to there they go straight up beside it, and nothing gets past it."""
    low, top = cfg.mouth_low, cfg.under_plate
    spots = []
    for start, run in ((cfg.chute_far, cfg.mouth_out), (cfg.half_width(1), cfg.mouth_side)):
        k = run / (top - low)
        z = low - wall * (hypot(1, k) - 1) / k  # where the leaning face leaves the upright one, `wall` further out
        end = top if wall else top + 1  # the inside goes on, to cut cleanly
        spots.append((start + wall, z, start + wall + k * (end - z), end))
    (x, zx, x_top, end), (y, zy, y_top, _) = spots
    leaning = _side([(0, zx), (x, zx), (x_top, end), (0, end)]) & _front([(end, y_top), (zy, y)], 0)
    return leaning & prism(cfg.mouth(wall), Plane.XY.offset(low - 10), end - low + 20)


def hood_low(cfg: SorterConfig, x: float) -> float:
    """Underside of the hood: along the ramp of level 1, just over the largest ball."""
    return cfg.ramp_z(1, x) + 1.0 + (cfg.ball_upper + 1.8) / cos(radians(cfg.ramp_deg))


def hood_top(cfg: SorterConfig, x: float) -> float:
    """Its upper side: straight from the plate at the face of the chute down to its end over the bin."""
    end = cfg.lip(1)[0] - HOOD_OUT
    low = hood_low(cfg, end) + HOOD / cos(radians(cfg.ramp_deg))
    return low + (cfg.under_plate - low) * (x - end) / (cfg.chute_near - end)


def chute_body(cfg: SorterConfig) -> Solid:
    near, t, top, last = cfg.chute_near, cfg.chute_wall, cfg.under_plate, cfg.levels
    wide, (lip_x, lip_z) = cfg.chute_far, cfg.lip(last)
    # the near edge of both sides, from the top down: flush, but for a cheek over every lip, whose upper edge goes down with the hood or the ramp
    edge = [(near, top)]
    for level in range(1, last + 1):
        x, roof = cfg.lip(level)[0], shelf_under(cfg, level - 1) - 4 if level > 1 else top
        edge += [(near, roof), (x, roof - (near - x) * tan(radians(cfg.ramp_deg)))] if level > 1 else [(x, hood_top(cfg, x))]
        edge += [(x, cfg.ramp_z(level, x)), (near, cfg.ramp_z(level, near))] if level < last else []
    (in_x, in_z), (out_x, out_z) = foot_of_wall(cfg)
    bend = t * tan(radians(cfg.chute_taper) / 2)  # so that the wall is as thick where it leans
    foot = [(lip_x, lip_z), (lip_x, lip_z - cfg.lip_edge), (near - 4, cfg.ramp_z(last, near - 4) - RAMP), (out_x, out_z), (wide + t, cfg.taper_top - bend)]
    outside = _front(widths(cfg), t)
    inside = _side([(0, cfg.ramp_z(last, 0)), (in_x, in_z), (wide, cfg.taper_top), (wide, top + 1), (0, top + 1)])
    inside &= _front([(top + 1, cfg.half_width(1)), *widths(cfg)[1:]], 0)
    body = (_side([*edge, *foot, (wide + t, top)]) & outside) + _mouth(cfg, t) - inside - _mouth(cfg, 0)
    return part(body.fuse(*(_sill(cfg, level) & outside for level in range(1, last))).clean(), "chute_body", "print_wall")


def _hood(cfg: SorterConfig) -> Solid:
    """Deflector over the way out of level 1, which goes on from the upper edge of the cheeks: what bounces off the ramp stays over its bin. It follows
    the largest ball on its way over the lip, and closes both sides down to its lower end."""
    near, tip, w, t = cfg.chute_near, cfg.lip(1)[0], cfg.half_width(1), cfg.chute_wall
    end = tip - HOOD_OUT
    low, roof = hood_low(cfg, end), [(near, cfg.under_plate), (end, hood_top(cfg, end)), (end, hood_low(cfg, end))]
    between = _side([*roof, (near, hood_low(cfg, near))], w)
    beyond = _side([*roof, (tip, low), (tip, hood_low(cfg, tip)), (near, hood_low(cfg, near))], w + t) & box(end - 1, tip, -w - t, w + t, 0, cfg.under_plate)
    return part(between + (beyond - _side([(end - 1, 0), (tip + 1, 0), (tip + 1, hood_low(cfg, tip + 1)), (end - 1, hood_low(cfg, end - 1))], w)), "hood_visor", "print_wall")


# Flaps -----------------------------------------------------------------------------

def open_angle(cfg: SorterConfig) -> float:
    return 90 - cfg.ramp_deg


def flap_reach(cfg: SorterConfig) -> float:
    """Distance from the hinge to the end of the tongue, which swings over the lip."""
    return hypot(cfg.flap_barrel, TONGUE)


def flap_ends(cfg: SorterConfig, level: int) -> tuple[float, float]:
    """Lowest and highest z of a closed flap."""
    z = cfg.hinge(level)[1]
    return z - TONGUE, z + cfg.flap_length(level)


def _flap(cfg: SorterConfig, level: int) -> Compound:
    """Closed flap with its hinge at the origin. One outline all along: a barrel, and a panel whose sliding face is tangent to it. Its end slants
    back from that face, so that nothing can rest on it."""
    r, t, long, width = cfg.flap_barrel, cfg.flap_panel, cfg.flap_length(level), cfg.half_width(level) - cfg.flap_side_gap
    k = r * cos(radians(45))
    body = _side([(-r, 0), (-r, long), (t - r, long - t), (t - r, 2 * k - t + r), (k, k), (0, 0)], width) + _y_cyl(r, 0, 0, width)
    body += _side([(-r, 0), (-r, -TONGUE), (1 - r, -TONGUE), (0.6, -2.9), (0, 0)], width)
    flap = group(f"flap_{level}", [part(body, f"flap_panel_{level}", "print_flap")])
    RigidJoint("hinge", flap, Location(Plane(origin=(0, 0, 0), x_dir=(0, 0, 1), z_dir=(0, 1, 0))))
    return flap


def build_chute(cfg: SorterConfig) -> Compound:
    levels = range(1, cfg.levels)
    chute = group("chute", [chute_body(cfg), _hood(cfg), *(_flap(cfg, level) for level in levels)])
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
    # Moving a child does not refresh the parent's kernel shape; reassigning does.
    chute.children = list(chute.children)
