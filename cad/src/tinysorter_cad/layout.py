"""Fast check of the layout from `params.py` alone, without the CAD kernel: does what falls out of C4 find the chute, does the helix stay over the
plate, are all cuts whole? `test_layout_checker_matches_cad` holds these numbers against the solids."""

from collections import Counter
from math import cos, hypot, inf, radians, sin, sqrt

from .params import (
    BEAM, EXIT, FACETS, HELIX_BODY, HELIX_LENGTH, HELIX_RING, HELIX_RING_Z, LAMP, PRESETS, RIM, STATOR, SorterConfig, polar,
)

Bounds = tuple[float, float, float, float]  # x0, x1, y0, y1


def exit_arc_bounds(cfg: SorterConfig) -> Bounds:
    """Of the gap between rotor and stator at the exit of C4, in the frame of the chute."""
    (cx, cy), low, high = cfg.c4_at, cfg.c4_exit - EXIT, cfg.c4_exit + EXIT
    turns = [low, high, *(a for a in range(-360, 361, 90) if low < a < high)]
    points = [polar(r, a) for r in (RIM, STATOR) for a in turns]
    return (cx + min(x for x, _ in points), cx + max(x for x, _ in points), cy + min(y for _, y in points), cy + max(y for _, y in points))


def opening_bounds(cfg: SorterConfig) -> Bounds:
    return cfg.opening_near, cfg.chute_far, -cfg.opening_half, cfg.opening_half


def margins(inner: Bounds, outer: Bounds) -> Bounds:
    return inner[0] - outer[0], outer[1] - inner[1], inner[2] - outer[2], outer[3] - inner[3]


def vertical_ball(cfg: SorterConfig) -> tuple[float, tuple[float, float]]:
    """Largest ball that falls straight down past the rotor of C4, both ends of its open stator and the edges of the hole in the plate, and where, in
    the frame of the chute."""
    (cx, cy), (x0, x1, y0, y1) = cfg.c4_at, opening_bounds(cfg)
    ends = [(polar(RIM, a), polar(cfg.channel_od / 2, a)) for a in (cfg.c4_exit - EXIT, cfg.c4_exit + EXIT)]

    def free(x, y):
        u, v = x - cx, y - cy
        room = min(hypot(u, v) - RIM, x - x0, x1 - x, y - y0, y1 - y)
        for (ax, ay), (bx, by) in ends:
            dx, dy = bx - ax, by - ay
            k = min(1.0, max(0.0, ((u - ax) * dx + (v - ay) * dy) / (dx * dx + dy * dy)))
            room = min(room, hypot(u - ax - k * dx, v - ay - k * dy))
        return room

    best, step = max((free(x0 + 2 * i, y0 + 2 * k), (x0 + 2 * i, y0 + 2 * k)) for i in range(int((x1 - x0) / 2) + 1) for k in range(int((y1 - y0) / 2) + 1)), 2.0
    while step > 1e-3:
        near = max((free(best[1][0] + i * step, best[1][1] + k * step), (best[1][0] + i * step, best[1][1] + k * step)) for i in (-1, 0, 1) for k in (-1, 0, 1))
        best, step = (near, step) if near[0] > best[0] else (best, step / 2)
    return 2 * best[0], best[1]


def beam_entry_margins(cfg: SorterConfig) -> tuple[float, float]:
    """What a flat 1 x 15 beam, centred in the hole and along the tangent of C4 at its exit, leaves on each side in X and in Y."""
    turn, (long, wide, _) = radians(cfg.c4_exit - 90), BEAM
    c, s = abs(cos(turn)), abs(sin(turn))
    return (cfg.chute_far - cfg.opening_near - long * c - wide * s) / 2, cfg.opening_half - (long * s + wide * c) / 2


def beam_bin_spare(cfg: SorterConfig) -> float:
    """Free length of the floor of a bin of level 1 beyond a 1 x 15 beam that lies flat in it and points at the axis."""
    n = cfg.bin_counts[0]
    a = radians(180 / n / FACETS[n])
    front = (cfg.bin_outer_radius * cos(a) - cfg.cardboard - BEAM[1] / 2 * sin(a)) / cos(a)
    return front - cfg.bin_back_radius - cfg.cardboard - BEAM[0]


def corner(cfg: SorterConfig) -> tuple[float, float, float]:
    """Distances in the +X +Y corner: from the shifted post to the rim of the drum, and from the body of the chute to the top beam and to that post."""
    x, y, e = cfg.corner_post_x, cfg.frame_half, cfg.ext / 2
    near, far, half = cfg.lip(1)[0], cfg.chute_far + cfg.chute_wall, cfg.half_width(1) + cfg.chute_wall
    post = [(x + i * e, y + k * e) for i in (-1, 1) for k in (-1, 1)]
    chute = [cfg.from_chute(u, v) for u in (near, far) for v in (-half, half)]

    def outside(u, v, x0, x1, y0, y1):
        return hypot(max(x0 - u, u - x1, 0), max(y0 - v, v - y1, 0))

    a = -radians(cfg.chute_angle)
    gaps = [outside(u * cos(a) - v * sin(a), u * sin(a) + v * cos(a), near, far, -half, half) for u, v in post] + [outside(u, v, x - e, x + e, y - e, y + e) for u, v in chute]
    return hypot(x - e, y - e) - cfg.drum_outer_radius, y - e - max(v for _, v in chute), min(gaps)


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
    corners = [cfg.from_chute(cfg.chute_far + cfg.chute_wall, s * (cfg.half_width(1) + cfg.chute_wall)) for s in (-1, 1)]
    top = cfg.feeder_plate_top + max(cfg.c3_drop + LAMP[1], helix_bounds(cfg)[5])
    return max(cfg.frame_x[1], *(x for x, _ in corners)) - cfg.frame_x[0], 2 * max(cfg.frame_y, *(abs(y) for _, y in corners)), top


def check(name: str, cfg: SorterConfig | None = None) -> dict:
    cfg = cfg or PRESETS[name]
    arc, hole, helix = exit_arc_bounds(cfg), opening_bounds(cfg), helix_bounds(cfg)
    ball, at = vertical_ball(cfg)
    beam = beam_entry_margins(cfg)
    plate = *cfg.frame_x, -cfg.frame_y, cfg.frame_y
    gap = cfg.under_plate - cfg.hinge(1)[1] - cfg.flap_length(1)
    cuts = Counter((kind, round(length, 6)) for kind, _, _, length in [*cfg.bars, ("shaft_2020", None, "z", cfg.shaft_z[1] - cfg.shaft_z[0])])
    size, (post_drum, chute_beam, chute_post) = envelope(cfg), corner(cfg)

    def short(values):
        return [round(v, 2) for v in values]

    ok = {"exit_arc_in_opening": min(margins(arc, hole)) >= 0, "beam_enters_flat": min(beam) > 0, "beam_lies_flat_in_l1": beam_bin_spare(cfg) >= 15,
          "flap_1_closes": 0 < gap <= 2.5, "corner_clear": post_drum >= 10 and chute_beam >= 3 and chute_post >= 30, "helix_over_plate": min(margins(helix[:4], plate)) >= 0,
          "whole_mm_cuts": all(length.is_integer() for _, length in cuts), "footprint": size[0] <= 512 and size[1] <= 395 + 1e-6}
    return {
        "variant": name, "ok": all(ok.values()), "checks": ok,
        "c4_exit_arc_mm": {"x": short(arc[:2]), "y": short(arc[2:]), "opening_x": short(hole[:2]), "opening_y": short(hole[2:]), "margins": short(margins(arc, hole))},
        "vertical_ball_under_c4_mm": {"diameter": round(ball, 2), "at": short(at)},
        "beam_1x15_mm": {"entry_margin_x": round(beam[0], 2), "entry_margin_y": round(beam[1], 2), "bin_l1_spare": round(beam_bin_spare(cfg), 2)},
        "closed_flap_1_gap_mm": round(gap, 2), "shaft_behind_flap_1_mm": round(cfg.chute_far - cfg.hinge(1)[0] - cfg.flap_barrel, 2),
        "corner_mm": {"post_to_drum": round(post_drum, 2), "chute_to_top_beam": round(chute_beam, 2), "chute_to_post": round(chute_post, 2)},
        "mini_helical_mm": {"x": short(helix[:2]), "y": short(helix[2:4]), "z_over_plate": short(helix[4:]), "margins_to_plate": short(margins(helix[:4], plate))},
        "cuts_2020": [{"part": kind, "mm": length, "count": n} for (kind, length), n in cuts.items()], "feeder_plate_top_mm": cfg.feeder_plate_top, "envelope_mm": short(size),
    }
