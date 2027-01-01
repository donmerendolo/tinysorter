"""Drop chute: one smooth body, open towards the drum, with a lip over every level, the flaps that serve them, and a wide mouth under C4.

In plan its inner face stands on x = `chute_near`. Everything is drawn in the frame of the chute, which the machine turns by `chute_angle`, as
intersections of outlines seen from the side (x, z) and from the drum (y, z). Flap 1 parts the chute like an upside-down Y: under the throat it leans
in over the bins of level 1, and everything slides out into the shaft behind them, or it leans out and closes that shaft. The outer wall is one
flat vertical plane from the feeder plate to the lowest ramp; the open flap 1 ends just before it. In Y the intake flares on the side away from C4.
From the throat down it is straight to level 1 and narrows below it, step by step. With every flap at rest, everything drops to the lowest level.
The bonded shell, replaceable shafts and outboard stops are sized for the bench prototype.
ponytail: nothing closes a flap whose servo loses power while it is open; add return springs if that has to be fail-safe.
"""

from math import cos, hypot, radians, sin, tan

from build123d import Axis, Compound, Location, Plane, Pos, RevoluteJoint, RigidJoint, Rot, Solid

from .core import box, cyl, group, part, prism
from .params import BEAM, CHEEK_BEVEL, LEAN_IN, RAMP, TONGUE, SorterConfig

SWEEP = 0.35  # the root of a lip is cut back that much from the way of the tongue of its flap
HOOD = 2.4  # thickness of the visor over bin 1 at its end
TIP_ROOM = 2.4  # between the resting tip of flap 1 and the root of the visor


def _side(points, half: float = 300.0) -> Solid:
    """Prism across the chute, from an outline in (x, z)."""
    return prism(points, Plane.XZ, half, both=True)


def _front(cfg: SorterConfig, top: float, grow: float) -> Solid:
    """Prism through the chute. Above the throat only the -Y wall flares, at the same slope as the inner wall."""
    (z0, half), *steps = cfg.widths
    points = [(y + grow, z) for z, y in steps]
    side = half + grow
    return prism([(side, top), *points, *((-y, z) for y, z in reversed(points)), (-side, z0),
                  (-side - (top - z0) / cfg.funnel, top)], Plane.YZ, 400)


def _y_cyl(radius, x, z, half) -> Solid:
    return Plane(origin=(x, -half, z), z_dir=(0, 1, 0)) * cyl(radius, 0, 2 * half)


def shelf_under(cfg: SorterConfig, level: int) -> float:
    """Underside of the shelf of a level."""
    return cfg.level_z(level) - cfg.deck_ply


def sill_low(cfg: SorterConfig, level: int) -> float:
    """Lower end of the sill of a level; under it is the window of the next one."""
    return shelf_under(cfg, level) + 7.5


def split_z(cfg: SorterConfig) -> float:
    """Place the joint in straight wall clear of the funnels and lowest ramp."""
    # On two levels the last ramp rises through the window. Keep it on the lower print.
    return shelf_under(cfg, 1) - 4 if cfg.levels == 3 else cfg.widths[1][0] + 9


def _sill(cfg: SorterConfig, level: int) -> Solid:
    """Inner wall under a lip, and the lip, in (x, z). Its root is cut back along the way of the end of the flap, and
    it ends flush with the face towards the drum. A nose at the lower end of the first covers the closed flap of the second."""
    near, inner = cfg.chute_near, cfg.chute_near + cfg.chute_wall
    (x, z), low = cfg.lip(level), sill_low(cfg, level)
    points = [(near, low), (inner, low), (inner, cfg.ramp_z(level, inner)), (x, z), (x, z - cfg.lip_edge), (x + 2, z - cfg.lip_edge), (near, cfg.ramp_z(level, near) - RAMP)]
    if level + 1 < cfg.levels:  # over the edge of the next flap
        nose, tip = cfg.hinge(level + 1)[0] - cfg.flap_barrel + 0.4, flap_ends(cfg, level + 1)[1] + 0.6
        points[1:2] = [(inner, low), (inner, tip), (nose, tip), (nose, tip + 1.6), (inner, tip + 2 * (nose - inner))]
    hx, hz = cfg.hinge(level)
    room = _y_cyl(flap_reach(cfg, level) + SWEEP, hx, hz, cfg.half_width(level))
    if level == 1:  # the lip hangs on what is left under the barrel, and makes way for the resting panel
        points[-1] = near, hz - cfg.flap_barrel - 3.4
        a, r = radians(cfg.flap_1_rest), cfg.flap_barrel + SWEEP
        foot = hx - r * sin(a), hz - r * cos(a)
        room += _side([foot, (hx, hz + 20), (foot[0] - 20 * cos(a), foot[1] + 20 * sin(a))], cfg.half_width(level))
    return _side(points) - room


def _beyond_bin(cfg: SorterConfig, wall: float) -> Compound:
    """What lies beyond both cheeks, to cut away: at their lower edge they end inside the walls of bin 1, whose width falls inwards, by `cheek_spare` at both
    ends and a little more between them. They open so fast with height that flap 1 has all of its width at rest."""
    along, y = cfg.cheek_face
    y += wall * hypot(1, along, LEAN_IN)  # of that plane at x = z = 0
    left, right = (box(0, cfg.chute_near, min(0, 200 * s), max(0, 200 * s), cfg.cheek_low[-1][1] - 10, cfg.throat[1])
                   & Plane(origin=(0, s * y, 0), z_dir=(-along, s, -LEAN_IN)) * box(-900, 900, -900, 900, 0, 900) for s in (-1, 1))
    return left + right


def hood_low(cfg: SorterConfig, x: float) -> float:
    """Underside of the visor: along the ramp of level 1, just over the largest ball, and over the nose of a flat 1 x 15 beam that comes in as it left C4 and
    still lies with its other end on the open flap 1."""
    (hx, hz), a, long = cfg.hinge(1), radians(cfg.flap_1_open), 2 * cfg.beam_drop(cfg.beam_turns[0])[3]
    beam = hz + cfg.flap_barrel / cos(a) + (x + long - hx) * tan(a) + BEAM[2] + 1.5
    return max(beam, cfg.ramp_z(1, x) + 1.0 + (cfg.ball_upper + 1.8) / cos(radians(cfg.ramp_deg)))


def chute_body(cfg: SorterConfig) -> Compound:
    """The visor over the way out of level 1 is part of it: what bounces off the ramp stays over its bin, and it covers the resting tip of flap 1 from below."""
    near, t, top, last, k = cfg.chute_near, cfg.chute_wall, cfg.under_plate, cfg.levels, cfg.funnel
    wide, (lip_x, lip_z), (x0, z0, _, _), (inside_foot, outside_foot) = cfg.chute_far, cfg.lip(last), cfg.throat, cfg.foot
    skin, cheek = t * hypot(1, 1 / k), cfg.cheek_low
    end, root = cheek[0][0], cfg.hinge(1)[0] - cfg.flap_1_length * cos(radians(cfg.flap_1_rest)) - TIP_ROOM  # of the visor
    rise = (cheek[0][1] - cheek[1][1]) / (cheek[1][0] - end)
    # its outline from the side, from the inner end of the mouth down past the visor and every lip to the foot, and up along the flat outer wall
    edge = [(x0 - skin - (top - z0) / k, top), (x0 - skin - 2 / k, z0 + 2), (end - 2, hood_low(cfg, end) + HOOD / cos(radians(cfg.ramp_deg))), (end - 2, cheek[0][1] + 2 * rise), *cheek[1:]]
    for level in range(1, last + 1):
        x, roof = cfg.lip(level)[0], shelf_under(cfg, level - 1) - 4 if level > 1 else top
        edge += [(near, roof), (x, roof - (near - x) * tan(radians(cfg.ramp_deg)))] if level > 1 else []
        edge += [(x, cfg.ramp_z(level, x)), (near, cfg.ramp_z(level, near))] if level < last else []
    edge += [(lip_x, lip_z), (lip_x, lip_z - cfg.lip_edge), (near - 4, cfg.ramp_z(last, near - 4) - RAMP), outside_foot]
    edge += [(wide + t, top)]
    # and that of its inside, open towards the drum
    away, over = end - 10, top + 1
    hollow = [(away, cfg.ramp_z(last, away)), inside_foot, (wide, over), (x0 - (over - z0) / k, over), (x0, z0), (x0, z0 - 1.2), (root, z0),
              (root, hood_low(cfg, root)), (away, hood_low(cfg, root))]
    outside, inside = _front(cfg, top, t), _front(cfg, over, 0)
    body = (_side(edge) & outside) - _beyond_bin(cfg, t)
    body -= (_side(hollow) & inside) - _beyond_bin(cfg, 0)
    split = split_z(cfg)
    visor = body & box(0, near, -200, 200, shelf_under(cfg, 1) - 3, top)
    body -= visor
    upper = body & box(0, 400, -200, 200, split, top)
    lower = body & box(0, 400, -200, 200, 0, split)
    # Square the two ends of the sloping cheeks. The inner return also thickens
    # the visor at the beam exit without lowering its underside into the flow.
    a, b = cfg.cheek_face
    x, z = cfg.lip(1)
    y = a * (x - 1.5) + b + t * hypot(1, a, LEAN_IN)
    for sign in (-1, 1):
        visor -= prism([(sign * (y + LEAN_IN * h), h) for h in (z - 5, z + 24)] +
                       [(sign * 100, h) for h in (z + 24, z - 5)], Plane.YZ.offset(x - 4), 4)
    h0, h1 = cheek[0][1] - 5, hood_low(cfg, root)
    visor -= prism([(s * (a * end + b + LEAN_IN * h), h) for s, h in [(1, h0), (1, h1), (-1, h1), (-1, h0)]], Plane.YZ.offset(end - 4), 4)
    mid = (end + cheek[1][0]) / 2
    inside_edges = [e for e in visor.edges() if abs(e.center().X - mid) < 1e-5 and abs(abs(e.center().Y) - (a * mid + b + LEAN_IN * e.center().Z)) < 1e-5]
    visor = visor.solids()[0].chamfer(CHEEK_BEVEL, None, inside_edges)
    pieces = [part(upper - _journal(cfg, 1), "chute_top", "print_wall"),
              part(lower - _journal(cfg, 2) if last == 3 else lower, "chute_lower", "print_wall"),
              part(visor, "hood_visor", "print_wall")]
    for level in range(1, last):
        sill = _sill(cfg, level) & inside
        seam = cfg.widths[2 * level - 1][0]
        pieces.extend([part(sill & box(0, 400, -200, 200, seam, top), f"sill_{level}", "print_wall"),
                       part(sill & box(0, 400, -200, 200, 0, seam), f"apron_{level}", "print_wall")])
    return group("chute_body", pieces)


def _journal(cfg, level):
    """Round bearing land with tangent 45-degree roof along the build direction."""
    x, z = cfg.hinge(level)
    r = 1.7
    a = r / 2**0.5
    hole = _y_cyl(r, 0, 0, 100) + _side([(-a, a), (0, 2 * a), (a, a)], 100)
    return Pos(x, 0, z) * Rot(0, 0 if level == 1 else -90, 0) * hole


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
        body = _side([(-r, 0), (-r, long), (1.4 - r, long), (t - r, long - t), (t - r, 2 * k - t + r), (k, k), (0, 0)], width) + _y_cyl(r, 0, 0, width)
        body += _side([(-r, 0), (-r, -TONGUE), (1.4 - r, -TONGUE), (0.6, -2.9), (0, 0)], width)
    body -= _y_cyl(1.55, 0, 0, width + 1)
    side = cfg.half_width(level) + cfg.chute_wall
    # Bond the shaft in the panel. Its drive end meets the reserved horn space flush.
    shaft = Pos(0, 3, 0) * _y_cyl(1.5, 0, 0, side + 3)
    parts = [part(body, f"flap_panel_{level}", "print_flap"), part(shaft, f"pivot_{level}", "steel")]
    if level == 1:
        dog = box(-4, 4, side + 0.5, side + 5.5, -4, 19) - _y_cyl(1.55, 0, 0, side + 6)
        parts.append(part(dog, "stop_arm", "print_flap"))
    flap = group(f"flap_{level}", parts)
    RigidJoint("hinge", flap, Location(Plane(origin=(0, 0, 0), x_dir=(0, 0, 1), z_dir=(0, 1, 0))))
    return flap


def _fittings(cfg: SorterConfig):
    """External adhesive splice plates, shaft stops and a slotted direct-drive cradle."""
    split, near = split_z(cfg), cfg.chute_near
    x, z = cfg.hinge(1)
    side = cfg.half_width(1) + cfg.chute_wall
    waist = cfg.half_width(2 if cfg.levels == 3 else 1) + cfg.chute_wall
    for sign in (-1, 1):
        reach, overlap = (15, 15) if cfg.levels == 3 else (43, 8)
        yield part(box(near + reach, near + 75, *sorted((sign * waist, sign * (waist + 3))), split - overlap, split + overlap), "split_splice", "print")
        yield part(box(near - 15, near + 15, *sorted((sign * side, sign * (side + 3))), z + 24, z + 60), "visor_splice", "print")
    for level in range(1, cfg.levels):
        seam = cfg.widths[2 * level - 1][0]
        yield part(box(near - 2, near, -24, 24, seam - 7, seam + 7), f"sill_splice_{level}", "print")
    # Stops are tangent to opposite sides of the dog at the two limits.
    pivot = Pos(x, 0, z)
    yield part(pivot * box(-11, -4, side, side + 7, 10, 18), "stop_rest", "print")
    yield part(pivot * Rot(0, open_angle(cfg, 1), 0) * box(4, 11, side, side + 7, 10, 18), "stop_open", "print")
    for sign in (-1, 1):
        rail = box(1, 36, -side - 57, -side, 10.5, 16.5)
        for dx in (7, 28):
            for dy in (6, 51):
                rail -= box(dx - 2.5, dx + 2.5, -side - dy - 1.5, -side - dy + 1.5, 10, 17)
        yield part(pivot * (rail if sign > 0 else Pos(0, 0, -27) * rail), "servo_rail", "print")


def build_chute(cfg: SorterConfig) -> Compound:
    levels = range(1, cfg.levels)
    chute = group("chute", [chute_body(cfg), group("chute_fittings", _fittings(cfg)), *(_flap(cfg, level) for level in levels)])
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
