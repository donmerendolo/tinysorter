"""Fast check of the layout from `params.py` alone, without the CAD kernel: does what falls out of C4 find the chute, does the helix stay over the
plate, are all cuts whole? `test_layout_checker_matches_cad` holds these numbers against the solids."""

from collections import Counter
from math import atan2, cos, degrees, hypot, inf, radians, sin, sqrt

from .params import (
    BEAM, EXIT, FACETS, HELIX_BODY, HELIX_INNER, HELIX_LENGTH, HELIX_RING, HELIX_RING_Z, LAMP, PRESETS, RIM, STATOR, SorterConfig, polar,
)

Bounds = tuple[float, float, float, float]  # x0, x1, y0, y1
Outline = list[tuple[float, float]]  # corners of a convex shape, counter-clockwise


def bounds(corners: Outline) -> Bounds:
    (x0, x1), (y0, y1) = ((min(v), max(v)) for v in zip(*corners))
    return x0, x1, y0, y1


def margins(inner: Bounds, outer: Bounds) -> Bounds:
    return inner[0] - outer[0], outer[1] - inner[1], inner[2] - outer[2], outer[3] - inner[3]


def _edges(corners: Outline) -> list[tuple[float, float, float]]:
    """Of every side, the unit normal that points out, and how far along it the side is."""
    out = []
    for (ax, ay), (bx, by) in zip(corners, [*corners[1:], corners[0]]):
        long = hypot(bx - ax, by - ay)
        nx, ny = (by - ay) / long, (ax - bx) / long
        out.append((nx, ny, ax * nx + ay * ny))
    return out


def _to_segment(x: float, y: float, a, b) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    k = min(1.0, max(0.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)))
    return hypot(x - a[0] - k * dx, y - a[1] - k * dy)


def gap(one: Outline, other: Outline) -> float:
    """Between two outlines that do not meet: a corner of one is always as near as any other point."""
    return min(_to_segment(*p, a, b) for these, those in ((one, other), (other, one)) for p in these for a, b in zip(those, [*those[1:], those[0]]))


def exit_arc_bounds(cfg: SorterConfig) -> Bounds:
    """Of the gap between rotor and stator at the exit of C4, in the frame of the chute."""
    (cx, cy), low, high = cfg.c4_at, cfg.c4_exit - EXIT, cfg.c4_exit + EXIT
    turns = [low, high, *(a for a in range(-360, 361, 90) if low < a < high)]
    points = [polar(r, a) for r in (RIM, STATOR) for a in turns]
    return (cx + min(x for x, _ in points), cx + max(x for x, _ in points), cy + min(y for _, y in points), cy + max(y for _, y in points))


def exit_arc_margin(cfg: SorterConfig) -> float:
    """From that gap to the nearest edge of the hole in the plate."""
    (cx, cy), low, high = cfg.c4_at, cfg.c4_exit - EXIT, cfg.c4_exit + EXIT
    least = inf
    for nx, ny, far in _edges(cfg.mouth()):
        square = degrees(atan2(ny, nx))
        turns = [low, high, *([square] if low < square < high else [])]
        least = min(least, *(far - nx * (cx + x) - ny * (cy + y) for a in turns for x, y in (polar(RIM, a), polar(STATOR, a))))
    return least


def vertical_ball(cfg: SorterConfig) -> tuple[float, tuple[float, float]]:
    """Largest ball that falls straight down past the rotor of C4, both ends of its open stator and the edges of the hole in the plate, and where, in
    the frame of the chute."""
    (cx, cy), edges, (x0, x1, y0, y1) = cfg.c4_at, _edges(cfg.mouth()), bounds(cfg.mouth())
    ends = [(polar(RIM, a), polar(cfg.channel_od / 2, a)) for a in (cfg.c4_exit - EXIT, cfg.c4_exit + EXIT)]

    def free(x, y):
        u, v = x - cx, y - cy
        return min(hypot(u, v) - RIM, *(far - nx * x - ny * y for nx, ny, far in edges), *(_to_segment(u, v, a, b) for a, b in ends))

    best, step = max((free(x0 + 2 * i, y0 + 2 * k), (x0 + 2 * i, y0 + 2 * k)) for i in range(int((x1 - x0) / 2) + 1) for k in range(int((y1 - y0) / 2) + 1)), 2.0
    while step > 1e-3:
        near = max((free(best[1][0] + i * step, best[1][1] + k * step), (best[1][0] + i * step, best[1][1] + k * step)) for i in (-1, 0, 1) for k in (-1, 0, 1))
        best, step = (near, step) if near[0] > best[0] else (best, step / 2)
    return 2 * best[0], best[1]


def beam_entry_margins(cfg: SorterConfig) -> tuple[float, float, float]:
    """How far a flat 1 x 15 beam that falls just outside C4, along the tangent at its exit, can go in X and in Y before it touches the edge of the hole,
    and what it leaves at each end in the shaft under the mouth."""
    (long, wide, _), (x0, y0) = BEAM, cfg.beam_entry
    c, s = cos(radians(cfg.c4_exit - 90)), sin(radians(cfg.c4_exit - 90))
    ends = [(x0 + i * long / 2 * c - k * wide / 2 * s, y0 + i * long / 2 * s + k * wide / 2 * c) for i in (-1, 1) for k in (-1, 1)]
    edges = _edges(cfg.mouth())
    along = [min((far - nx * x - ny * y) / abs(n[i]) for x, y in ends for n in edges for nx, ny, far in (n,) if abs(n[i]) > 1e-9) for i in (0, 1)]
    return *along, cfg.half_width(1) + y0 - max(y for _, y in ends)


def beam_bin_spare(cfg: SorterConfig) -> float:
    """Free length of the floor of a bin of level 1 beyond a 1 x 15 beam that lies flat in it and points at the axis."""
    n = cfg.bin_counts[0]
    a = radians(180 / n / FACETS[n])
    front = (cfg.bin_outer_radius * cos(a) - cfg.cardboard - BEAM[1] / 2 * sin(a)) / cos(a)
    return front - cfg.bin_back_radius - cfg.cardboard - BEAM[0]


def corner(cfg: SorterConfig) -> tuple[float, float, float]:
    """Distances in the +X +Y corner: from the shifted post to the rim of the drum and to the chute with its mouth, and the least width of plate left
    round the hole."""
    x, y, e, half = cfg.corner_post_x, cfg.frame_half, cfg.ext / 2, cfg.half_width(1) + cfg.chute_wall
    (near, _), far = cfg.lip(1), cfg.chute_far + cfg.chute_wall
    post = [(x - e, y - e), (x + e, y - e), (x + e, y + e), (x - e, y + e)]
    shaft, mouth, hole = ([cfg.from_chute(*p) for p in ps] for ps in ([(near, -half), (far, -half), (far, half), (near, half)], cfg.mouth(cfg.chute_wall), cfg.mouth()))
    border = min(limit - nx * u - ny * v for nx, ny, limit in _edges(cfg.plate_outline) for u, v in hole)
    return hypot(x - e, y - e) - cfg.drum_outer_radius, min(gap(post, shaft), gap(post, mouth)), border


def funnel_slopes(cfg: SorterConfig) -> tuple[float, float]:
    """Of the outer wall and of both sides of the mouth, in degrees off the horizontal."""
    return tuple(degrees(atan2(cfg.under_plate - cfg.mouth_low, run)) for run in (cfg.mouth_out, cfg.mouth_side))


def travel_deg(cfg: SorterConfig) -> dict[str, float]:
    """Degrees a piece rides round each channel, clockwise, from under the lip of the helix, or from the axis of C3, to the exit."""
    (bx, by, _), (ax, ay, _), (ux, uy, _) = cfg.helix_axis
    lip = atan2(by - HELIX_INNER * uy + HELIX_LENGTH * ay, bx - HELIX_INNER * ux + HELIX_LENGTH * ax)
    return {"C3": (degrees(lip) + cfg.helical_heading - (cfg.c3_bearing - 180)) % 360, "C4": (cfg.c3_bearing - cfg.chute_angle - cfg.c4_exit) % 360}


def barrel_to_c3_rim(cfg: SorterConfig) -> float:
    """Least distance from the turning barrel, with its ring, to the outer and the inner edge of the wall of C3, all round and as if it had no exit."""
    base, axis, _ = cfg.helix_axis
    top = cfg.c3_drop + cfg.channel_height

    def off(r, turn):
        v = [p - q for p, q in zip((*polar(r, turn), top), base)]
        along = sum(p * q for p, q in zip(v, axis))
        beside = sqrt(max(0.0, sum(p * p for p in v) - along * along))
        return min(hypot(max(beside - radius, 0.0), max(z0 - along, along - z1, 0.0)) for radius, z0, z1 in ((HELIX_BODY, 0.0, HELIX_LENGTH), (HELIX_RING, *HELIX_RING_Z)))

    least = inf
    for r in (cfg.channel_od / 2, cfg.channel_od / 2 - 3):
        (best, at), step = min((off(r, a), a) for a in range(0, 360, 2)), 1.0
        while step > 1e-4:
            near = min((off(r, at + s), at + s) for s in (-step, step))
            (best, at), step = (near, step) if near[0] < best else ((best, at), step / 2)
        least = min(least, best)
    return least


def helix_bounds(cfg: SorterConfig) -> tuple[float, float, float, float, float, float]:
    """Box round the tilted barrel with its ring, in the machine; heights over the feeder plate."""
    (cx, cy, _), h = cfg.channel_at("C3"), radians(cfg.helical_heading)

    def turned(v):
        return v[0] * cos(h) - v[1] * sin(h), v[0] * sin(h) + v[1] * cos(h), v[2]

    base, axis, _ = (turned(v) for v in cfg.helix_axis)
    low, high = [inf] * 3, [-inf] * 3
    for r, ends in ((HELIX_BODY, (0, HELIX_LENGTH)), (HELIX_RING, HELIX_RING_Z)):
        for z in ends:
            for i in range(3):
                middle, reach = base[i] + z * axis[i] + (cx, cy, 0)[i], r * sqrt(max(0.0, 1 - axis[i] ** 2))
                low[i], high[i] = min(low[i], middle - reach), max(high[i], middle + reach)
    return low[0], high[0], low[1], high[1], low[2], high[2]


def envelope(cfg: SorterConfig) -> tuple[float, float, float]:
    """Over all, from the desk up; the frame and the plate, unless the turned chute stands out."""
    far, half = cfg.chute_far + cfg.chute_wall, cfg.half_width(1) + cfg.chute_wall
    corners = [cfg.from_chute(*p) for p in ((far, -half), (far, half), *cfg.mouth(cfg.chute_wall))]
    top = cfg.feeder_plate_top + max(cfg.c3_drop + LAMP[1], helix_bounds(cfg)[5])
    return max(cfg.frame_x[1], *(x for x, _ in corners)) - cfg.frame_x[0], 2 * max(cfg.frame_y, *(abs(y) for _, y in corners)), top


def check(name: str, cfg: SorterConfig | None = None) -> dict:
    cfg = cfg or PRESETS[name]
    arc, hole, helix = exit_arc_bounds(cfg), bounds(cfg.mouth()), helix_bounds(cfg)
    ball, at = vertical_ball(cfg)
    beam, arc_margin, slopes, travel, rim = beam_entry_margins(cfg), exit_arc_margin(cfg), funnel_slopes(cfg), travel_deg(cfg), barrel_to_c3_rim(cfg)
    plate = *cfg.frame_x, -cfg.frame_y, cfg.frame_y
    slit = cfg.under_plate - cfg.hinge(1)[1] - cfg.flap_length(1)
    cuts = Counter((kind, round(length, 6)) for kind, _, _, length in [*cfg.bars, ("shaft_2020", None, "z", cfg.shaft_z[1] - cfg.shaft_z[0])])
    size, (post_drum, chute_post, border) = envelope(cfg), corner(cfg)

    def short(values):
        return [round(v, 2) for v in values]

    ok = {"exit_arc_in_opening": arc_margin >= 4, "ball_drops_from_c4": ball >= 62, "beam_enters_flat": min(beam) >= 4, "beam_lies_flat_in_l1": beam_bin_spare(cfg) >= 15,
          "mouth_is_steep": min(slopes) >= 48, "flap_1_closes": 0 < slit <= 2.5, "corner_clear": post_drum >= 10 and chute_post >= 30 and border >= cfg.mouth_border - 1e-6,
          "helix_over_plate": min(margins(helix[:4], plate)) >= 0, "helix_clears_c3": rim >= 5, "travel": travel["C3"] >= 170 and 200 <= travel["C4"] <= 250,
          "whole_mm_cuts": all(length.is_integer() for _, length in cuts), "footprint": size[0] <= 512 and size[1] <= 395 + 1e-6}
    return {
        "variant": name, "ok": all(ok.values()), "checks": ok,
        "c4_exit_arc_mm": {"x": short(arc[:2]), "y": short(arc[2:]), "opening_x": short(hole[:2]), "opening_y": short(hole[2:]), "margins": short(margins(arc, hole)), "least_margin": round(arc_margin, 2)},
        "vertical_ball_under_c4_mm": {"diameter": round(ball, 2), "at": short(at)},
        "beam_1x15_mm": {"entry_margin_x": round(beam[0], 2), "entry_margin_y": round(beam[1], 2), "shaft_margin_y": round(beam[2], 2), "bin_l1_spare": round(beam_bin_spare(cfg), 2)},
        "mouth": {"area_cm2": round(sum(ax * by - bx * ay for (ax, ay), (bx, by) in zip(cfg.mouth(), [*cfg.mouth()[1:], cfg.mouth()[0]])) / 200, 1),
                  "height_mm": round(cfg.under_plate - cfg.mouth_low, 2), "slope_out_deg": round(slopes[0], 1), "slope_side_deg": round(slopes[1], 1)},
        "closed_flap_1_gap_mm": round(slit, 2), "shaft_behind_flap_1_mm": round(cfg.chute_far - cfg.hinge(1)[0] - cfg.flap_barrel, 2),
        "corner_mm": {"post_to_drum": round(post_drum, 2), "chute_to_post": round(chute_post, 2), "plate_border": round(border, 2)},
        "mini_helical_mm": {"x": short(helix[:2]), "y": short(helix[2:4]), "z_over_plate": short(helix[4:]), "margins_to_plate": short(margins(helix[:4], plate))},
        "travel_deg": {k: round(v, 2) for k, v in travel.items()}, "barrel_to_c3_rim_mm": round(rim, 2),
        "cuts_2020": [{"part": kind, "mm": length, "count": n} for (kind, length), n in cuts.items()], "feeder_plate_top_mm": cfg.feeder_plate_top, "envelope_mm": short(size),
    }
