"""Fast check of the layout from `params.py` alone, without the CAD kernel: does what falls out of C4 find the chute, does the helix stay over the
plate, are all cuts whole? `test_layout_checker_matches_cad` holds these numbers against the solids."""

from collections import Counter
from dataclasses import fields
from functools import lru_cache
from itertools import combinations
from math import asin, atan, atan2, cos, degrees, floor, hypot, inf, radians, sin, sqrt
import re

from .params import (
    BEAM, EXIT, WINDOW, HELIX_AXES, HELIX_BODY, HELIX_CONTACT, HELIX_INNER, HELIX_LENGTH, HELIX_PINION, HELIX_REAR, HELIX_RING, HELIX_RING_Z,
    HELIX_ROLLER, HELIX_TRACK, HELIX_YOKE, CHEEK_BEVEL, FRAME_5X7, LAMP, LEAN_IN, MAST_POST_RADIUS, MAST_RADIUS, MASTS, MOTOR_SPOTS, NEMA17, NEMA17_LONG, PANEL, PRESETS, RIM, STATOR,
    MOTOR_FACE, STAND_ANGLES, STAND_RADIUS, SorterConfig, front_profile, polar,
)

Bounds = tuple[float, float, float, float]  # x0, x1, y0, y1
Outline = list[tuple[float, float]]  # corners of a convex shape, counter-clockwise


def parse_overrides(items: list[str]) -> dict:
    """Parse repeatable `field=value` strings into typed SorterConfig keyword overrides (pure stdlib)."""
    defaults = {f.name: getattr(SorterConfig(), f.name) for f in fields(SorterConfig)}
    overrides: dict = {}
    for item in items:
        if "=" not in item:
            raise ValueError(f"expected FIELD=VALUE, got {item!r}")
        field, raw = (part.strip() for part in item.split("=", 1))
        if field not in defaults:
            raise ValueError(f"unknown SorterConfig field {field!r}")
        sample = defaults[field]
        if isinstance(sample, bool):
            low = raw.lower()
            if low not in ("true", "false", "1", "0"):
                raise ValueError(f"expected boolean for {field!r}, got {raw!r}")
            overrides[field] = low in ("true", "1")
        elif isinstance(sample, float):
            overrides[field] = float(raw)
        elif isinstance(sample, int):
            overrides[field] = int(raw)
        elif isinstance(sample, tuple):
            text = raw.strip("()[] ")
            parts = [p for p in re.split(r"[,\s]+", text) if p]
            caster = int if (sample and isinstance(sample[0], int)) else float
            vals = tuple(caster(p) for p in parts)
            if field in ("frame_x", "frame_y", "c4_at") and len(vals) != 2:
                raise ValueError(f"{field!r} expects exactly 2 values, got {len(vals)}")
            overrides[field] = vals
        else:
            raise ValueError(f"unsupported field type for {field!r}: {type(sample).__name__}")
    return overrides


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
    for nx, ny, far in _edges(cfg.mouth):
        square = degrees(atan2(ny, nx))
        turns = [low, high, *([square] if low < square < high else [])]
        least = min(least, *(far - nx * (cx + x) - ny * (cy + y) for a in turns for x, y in (polar(RIM, a), polar(STATOR, a))))
    return least


def vertical_ball(cfg: SorterConfig) -> tuple[float, tuple[float, float]]:
    """Largest ball that falls straight down past the rotor of C4, both ends of its open stator and the edges of the hole in the plate, and where, in
    the frame of the chute."""
    return _vertical_ball(_plan(cfg))


@lru_cache(maxsize=64)
def _vertical_ball(plan: tuple) -> tuple[float, tuple[float, float]]:
    mouth, (cx, cy), c4_exit, radius = plan
    edges, (x0, x1, y0, y1) = _edges(mouth), bounds(mouth)
    ends = [(polar(RIM, a), polar(radius, a)) for a in (c4_exit - WINDOW, c4_exit + WINDOW)]

    def free(x, y, beat=-inf):  # exact only if that is as much as `beat`
        u, v = x - cx, y - cy
        least = min(hypot(u, v) - RIM, *(far - nx * x - ny * y for nx, ny, far in edges))
        return least if least < beat else min(least, *(_to_segment(u, v, a, b) for a, b in ends))

    best, step = (-inf, (0.0, 0.0)), 2.0
    for i in range(int((x1 - x0) / 2) + 1):
        # No circle can clear the mouth by more than its distance to the bounding rectangle.
        x = x0 + 2 * i
        if min(x - x0, x1 - x) < best[0]:
            continue
        for k in range(int((y1 - y0) / 2) + 1):
            y = y0 + 2 * k
            if min(y - y0, y1 - y) >= best[0]:
                best = max(best, (free(x, y, best[0]), (x, y)))
    while step > 1e-3:
        near = max((free(best[1][0] + i * step, best[1][1] + k * step), (best[1][0] + i * step, best[1][1] + k * step)) for i in (-1, 0, 1) for k in (-1, 0, 1))
        best, step = (near, step) if near[0] > best[0] else (best, step / 2)
    return 2 * best[0], best[1]


def mouth_blocked(cfg: SorterConfig) -> float:
    """Share of the hole in the plate, in percent, that lies under C4: under its rotor, and under its stator but for the gap at the exit."""
    return _mouth_blocked(_plan(cfg))


@lru_cache(maxsize=64)
def _mouth_blocked(plan: tuple) -> float:
    mouth, (cx, cy), c4_exit, radius = plan
    edges, blocked, step = _edges(mouth), 0.0, 0.5
    for k in range(round(360 / step)):  # what is in the hole of every thin sector round C4
        turn = (k + 0.5) * step
        (c, s), near, far = polar(1, turn), 0.0, RIM if abs((turn - c4_exit + 180) % 360 - 180) < WINDOW else radius
        for nx, ny, d in edges:
            slope, left = nx * c + ny * s, d - nx * cx - ny * cy
            if abs(slope) < 1e-12:
                far = far if left > 0 else 0.0
            elif slope > 0:
                far = min(far, left / slope)
            else:
                near = max(near, left / slope)
        blocked += max(0.0, far * abs(far) - near * near) / 2 * radians(step)
    return 100 * blocked / area(mouth)


def area(corners: Outline) -> float:
    """Inside of an outline."""
    return sum(ax * by - bx * ay for (ax, ay), (bx, by) in zip(corners, [*corners[1:], corners[0]])) / 2


def motor_outline(cfg: SorterConfig, name: str) -> Outline:
    """Corners of the motor of a channel from above, in the machine."""
    (cx, cy, _), (r, bearing, turned) = cfg.channel_at(name), MOTOR_SPOTS[name]
    exit_ = cfg.c3_bearing - 180 if name == "C3" else cfg.chute_angle + cfg.c4_exit
    (x, y), out = polar(r, exit_ + bearing), [polar(NEMA17 / sqrt(2), exit_ + turned + 45 + 90 * k) for k in range(4)]
    return [(cx + x + u, cy + y + v) for u, v in out]


def beam_entry_margins(cfg: SorterConfig) -> tuple[float, float, float]:
    """How far a flat 1 x 15 beam that falls just outside C4, along the tangent at its exit, can go in X and in Y before it touches the edge of the hole,
    and what it leaves at its corners in the throat under the mouth."""
    (long, wide, _), (x0, y0) = BEAM, cfg.beam_entry
    c, s = cos(radians(cfg.c4_exit - 90)), sin(radians(cfg.c4_exit - 90))
    ends = [(x0 + i * long / 2 * c - k * wide / 2 * s, y0 + i * long / 2 * s + k * wide / 2 * c) for i in (-1, 1) for k in (-1, 1)]
    edges = _edges(cfg.mouth)
    along = [min((far - nx * x - ny * y) / abs(n[i]) for x, y in ends for n in edges for nx, ny, far in (n,) if abs(n[i]) > 1e-9) for i in (0, 1)]
    near, _, far, _ = cfg.throat
    return *along, min(min(x - near, far - x, cfg.half_width(1) - abs(y)) for x, y in ends)


def flat_yaw(cfg: SorterConfig, size: tuple[float, float, float], room: float = 1.0) -> tuple[int, int, float, list[tuple[float, float]]]:
    """How far a flat part that falls outside the rotor of C4 may be turned from the tangent at the middle of the exit, either way in whole degrees, and still
    drop past rotor, stator and the edges of the hole with `room` all round. Then its room along the tangent, and where it falls when turned as far as it goes. It is followed from there
    degree by degree to the place with the most room nearby, so the span may be wider than that, but no narrower. (0, 0) if it does not even fit there."""
    return _flat_yaw(_plan(cfg), size, room)


def _plan(cfg: SorterConfig) -> tuple:
    """All that counts from above. Both machines share it, but for the last bits of the floats, so what is searched for in it is searched for once."""
    return tuple((round(x, 9), round(y, 9)) for x, y in cfg.mouth), cfg.c4_at, cfg.c4_exit, cfg.channel_od / 2


@lru_cache(maxsize=64)
def _flat_yaw(plan: tuple, size: tuple[float, float, float], room: float) -> tuple[int, int, float, list[tuple[float, float]]]:
    long, wide = size[0] / 2, size[1] / 2
    mouth, (cx, cy), c4_exit, radius = plan
    edges, ends = _edges(mouth), []
    for a in (c4_exit - WINDOW, c4_exit + WINDOW):
        ends.append([(cx + x, cy + y) for x, y in (polar(RIM + (radius - RIM) * k / 4, a) for k in range(5))])

    def free(x, y, yaw, beat=-inf):  # exact only if that is more than `beat`
        a = radians(c4_exit + 90 + yaw)
        c, s = cos(a), sin(a)

        def off(px, py):  # from the part, whose sides are square in its own frame, and the nearest point of it
            u, v = (px - x) * c + (py - y) * s, (py - y) * c - (px - x) * s
            nu, nv = max(-long, min(long, u)), max(-wide, min(wide, v))
            return hypot(u - nu, v - nv), x + nu * c - nv * s, y + nu * s + nv * c

        least = min(far - nx * x - ny * y - abs(nx * c + ny * s) * long - abs(ny * c - nx * s) * wide for nx, ny, far in edges)
        d, px, py = off(cx, cy)
        inside = abs((degrees(atan2(py - cy, px - cx)) - c4_exit + 180) % 360 - 180) < WINDOW  # there the stator is open
        least = min(least, d - (RIM if inside else radius))
        if least < beat:  # not at a tie: that would win as the later of two spots, unchecked
            return least
        corners = [(x + i * long * c - k * wide * s, y + i * long * s + k * wide * c) for i in (-1, 1) for k in (-1, 1)]
        return min(least, *(off(*p)[0] for points in ends for p in points), *(_to_segment(*p, points[0], points[-1]) for points in ends for p in corners))

    def settle(spot, yaw, enough=inf):
        best, step = (free(*spot, yaw), spot), 8.0
        while step > 0.4 and best[0] < enough:
            before, (x, y) = best
            for there in ((x + i * step, y + k * step) for i in (-1, 0, 1) for k in (-1, 0, 1) if i or k):
                best = max(best, (free(*there, yaw, best[0]), there))
            if best[0] <= before:
                step /= 2
        return best

    x, y = polar(radius + wide + room, c4_exit)
    start = settle((cx + x, cy + y), 0)
    span, spots = [], []
    for way in (-1, 1):
        spot, yaw = start[1], 0
        while start[0] >= room and abs(yaw) < 90:
            got, at = settle(spot, yaw + way, room + 1.5)  # a little more than enough, so that the next degree starts well
            for turn in (0, -20, 20, -40, 40):  # if stuck beside an end of the stator, once more from round the exit
                if got < room:
                    x, y = polar(radius + 30, c4_exit + turn)
                    got, at = settle((cx + x, cy + y), yaw + way, room + 1.5)
            if got < room:
                break
            spot, yaw = at, yaw + way
        span.append(yaw)
        spots.append(spot)
    for yaw, spot in zip(span, spots) if start[0] >= room else ():  # the search trusts `free`, which looks at a few points of each end of the stator: this looks at all
        if (clear := flat_clearance(plan, size, yaw, spot)) < room - 1e-6:
            raise RuntimeError(f"flat_yaw: a part of {size} turned by {yaw} deg at {spot} clears C4 and the mouth by {clear:.4f} mm, not by {room}")
    return *span, start[0], spots


def flat_clearance(plan: tuple, size: tuple[float, float, float], yaw: float, spot: tuple[float, float]) -> float:
    """Least distance from above between a flat part and rotor, stator, both ends of the stator and the edges of the mouth, worked out exactly and without what
    `_flat_yaw` uses. Zero or less where it meets one of them."""
    mouth, (cx, cy), c4_exit, radius = plan
    along, (long, wide, _) = c4_exit + 90 + yaw, size
    (u, v), (s, t) = polar(long / 2, along), polar(wide / 2, along + 90)
    corners = [(spot[0] + i * u + k * s, spot[1] + i * v + k * t) for i, k in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    sides, least = _edges(corners), min(far - nx * x - ny * y for x, y in corners for nx, ny, far in _edges(mouth))
    if all(nx * cx + ny * cy <= far for nx, ny, far in sides):
        return -RIM  # right over the axis of C4
    for (ax, ay), (bx, by) in zip(corners, [*corners[1:], corners[0]]):  # the point of every side that is nearest to the axis of C4
        k = min(1.0, max(0.0, ((cx - ax) * (bx - ax) + (cy - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)))
        x, y = ax + k * (bx - ax) - cx, ay + k * (by - ay) - cy
        open_ = abs((degrees(atan2(y, x)) - c4_exit + 180) % 360 - 180) < WINDOW  # there the ends of the stator are nearer than its wall
        least = min(least, hypot(x, y) - (RIM if open_ else radius))
    for a in (c4_exit - WINDOW, c4_exit + WINDOW):
        end = [(cx + x, cy + y) for x, y in (polar(RIM, a), polar(radius, a))]
        low, high = 0.0, 1.0  # what of that end lies in the part
        for nx, ny, far in sides:
            p, q = (nx * x + ny * y - far for x, y in end)
            if p > 0 and q > 0:
                low, high = 1.0, 0.0
            elif p * q < 0:
                low, high = (low, min(high, p / (p - q))) if q > 0 else (max(low, p / (p - q)), high)
        least = min(least, 0.0 if low <= high else gap(corners, end))
    return least


def throat_yaw(cfg: SorterConfig, size: tuple[float, float, float]) -> int:
    """And how far it may be turned from square to the throat, either way, while it still drops flat through that."""
    (near, _, far, _), (long, wide, _) = cfg.throat, size

    def fits(a):
        return long * cos(a) + wide * sin(a) <= 2 * cfg.half_width(1) and long * sin(a) + wide * cos(a) <= far - near

    return next((yaw for yaw in range(90) if not fits(radians(yaw + 1))), 90)


def flap_1(cfg: SorterConfig) -> dict[str, tuple[float, float]]:
    """For its rest and its open position: the largest ball that rolls down it, past the other end of the throat and, at rest, between its hinge and the outer wall,
    and the slit between its tip and the end of the inner wall, or the outer wall."""
    (hx, hz), (x0, z0, x1, z1), r, long = cfg.hinge(1), cfg.throat, cfg.flap_barrel, cfg.flap_1_length
    out = {}
    for name, slope, way, tip, wall in (("rest", cfg.flap_1_rest, -1, (x0, z0), (x1, z1)), ("open", cfg.flap_1_open, 1, (x1, z1), (x0, z0))):
        c, s = cos(radians(slope)), sin(radians(slope))
        (along, over), (_, across) = (((x - hx) * way * c + (z - hz) * s, (z - hz) * c - (x - hx) * way * s) for x, z in (tip, wall))
        out[name] = across - r, min(_to_segment(along, over, (long - cfg.tip_ridge, side), (long, 0.0)) for side in (-r, r))
    return out | {"rest": (min(out["rest"][0], cfg.chute_far - hx - r), out["rest"][1])}


def shaft_ball(cfg: SorterConfig) -> float:
    """Largest ball that passes between the lowest flap, at rest, and the outer wall."""
    return cfg.chute_far - cfg.hinge(cfg.levels - 1)[0] - cfg.flap_barrel


@lru_cache(maxsize=256)
def bin_room(cfg: SorterConfig, size: tuple[float, float, float], yaw: float, level: int = 1) -> tuple[float, tuple[float, float]]:
    """Room all round a flat part on the floor of a bin of that level, turned by `yaw` from the middle of the bin, and the spot in the frame of the bin where it has
    the most. Below zero it does not fit."""
    c, s = cos(radians(yaw)), sin(radians(yaw))
    lines = [(nx, ny, far - abs(nx * c + ny * s) * size[0] / 2 - abs(ny * c - nx * s) * size[1] / 2) for nx, ny, far in _edges(cfg.bin_floor(cfg.bin_counts[level - 1], cfg.cardboard))]
    best = -inf, (0.0, 0.0)
    for (a, b, d), (e, f, g), (h, i, j) in combinations(lines, 3):  # the best spot is as far from three walls, and farther from the others
        det = a * (f - i) - b * (e - h) + e * i - f * h
        if abs(det) > 1e-9:
            x = (d * (f - i) - b * (g - j) + g * i - f * j) / det
            y = (a * (g - j) - d * (e - h) + e * j - g * h) / det
            best = max(best, (min(far - nx * x - ny * y for nx, ny, far in lines), (x, y)))
    return best


def beam_landing(cfg: SorterConfig, turn: float) -> float:
    """From a flat 1 x 15 beam that comes down into bin 1 as it left C4, never turned, to the nearest wall of that bin."""
    (long, wide, _), (_, x, y, _), c, s = BEAM, cfg.beam_drop(turn), cos(radians(turn)), sin(radians(turn))
    return min(far - nx * x - ny * y - abs(nx * c + ny * s) * long / 2 - abs(ny * c - nx * s) * wide / 2
               for nx, ny, far in _edges(cfg.bin_floor(cfg.bin_counts[0], cfg.cardboard)))


def beam_to_cheek(cfg: SorterConfig, turn: float) -> float:
    """From the same beam, as it falls over the lip, to the nearer cheek of the chute. The cheeks open upwards, so what counts is their lower edge."""
    (long, wide, _), (_, x, y, _), c, s, (a, b) = BEAM, cfg.beam_drop(turn), cos(radians(turn)), sin(radians(turn)), cfg.cheek_face
    beam = [(x + i * long / 2 * c - k * wide / 2 * s, y + i * long / 2 * s + k * wide / 2 * c) for i, k in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    # Offset the first edge by the bevel distance in the cheek plane.
    # Project (rise, 0, 1) onto that plane to get the change of height per mm.
    (xa, za), (xb, zb), tip = cfg.cheek_low
    rise = (za - zb) / (xb - xa)
    dz = CHEEK_BEVEL * (1 + rise**2 - (rise * a + LEAN_IN)**2 / (1 + a**2 + LEAN_IN**2))**0.5
    edge = [(u, a * u + LEAN_IN * z + b) for u, z in ((xa, za + dz), (xb + dz / rise, zb), tip)]
    if any(abs(v) >= a * u + LEAN_IN * cfg.cheek_low[-1][1] + b for u, v in beam if u >= edge[0][0]):
        return 0.0
    return min(gap(beam, [(p, way * q), (u, way * v)]) for way in (-1, 1) for (p, q), (u, v) in zip(edge, edge[1:]))


def beam_bin_spare(cfg: SorterConfig) -> float:
    """Free length of the floor of a bin of level 1 beyond a 1 x 15 beam that lies flat in it and points at the axis."""
    return cfg.front_wall(1, BEAM[1] / 2) - cfg.bin_back_radius - cfg.cardboard - BEAM[0]


def delivery(cfg: SorterConfig, level: int) -> dict[str, float]:
    """Side margin and exact angular error to first contact with either inner wall.
    Both lower bins have one flat front facet. Use the nominal outer face, just inside the actual outer corners.
    """
    a, y = radians(180 / cfg.bin_counts[level - 1]), cfg.half_width(level)
    inset = cfg.bin_gap / 2 + cfg.cardboard
    result = {}
    for station, x in (("lip", cfg.lip(level)[0]), ("inward", cfg.front_wall(level, 0) + cfg.cardboard - 15)):
        result[f"{station}_mm"] = (x * sin(a) - inset) / cos(a) - y
        result[f"{station}_deg"] = degrees(a - atan2(y, x) - asin(inset / hypot(x, y)))
    return result


def cheek_slack(cfg: SorterConfig) -> float:
    """How many degrees the drum may stop off before what slides down a cheek of the chute could meet a wall of bin 1."""
    a, out = radians(180 / cfg.bin_counts[0]), []
    for k in range(41):
        x = cfg.lip(1)[0] - k
        y = min(cfg.half_width(1), cfg.bin_inside(x) - cfg.cheek_spare)
        out.append(degrees((cfg.bin_inside(x) - y) * cos(a) / hypot(x, y)))
    return min(out)


def outer_face(cfg: SorterConfig) -> Outline:
    """Both ends of the back wall where it is widest, just under the plate. The flare is on -Y only."""
    x, t = cfg.chute_far + cfg.chute_wall, cfg.chute_wall
    return [cfg.from_chute(x, y) for y in (cfg.mouth[0][1] - t, cfg.half_width(1) + t)]


def plate_edges(cfg: SorterConfig) -> tuple[float, float, float]:
    """Least width of plate left round the hole, and distances from the outside of the chute to the nearer one of the long top beams and to the posts at +X."""
    (x0, x1), (y0, y1), e = cfg.frame_x, cfg.frame_y, cfg.ext
    border = min(margins(bounds([cfg.from_chute(*p) for p in cfg.mouth]), (x0, x1, y0, y1)))
    posts = [[(x1 - e, low), (x1, low), (x1, low + e), (x1 - e, low + e)] for low in (y0, y1 - e)]
    near = cfg.mouth[0][0] - cfg.chute_wall * hypot(1, 1 / cfg.funnel)  # outside of the inner wall at the plate
    sides = [y for _, y in (*outer_face(cfg), cfg.from_chute(near, cfg.mouth[0][1] - cfg.chute_wall), cfg.from_chute(near, cfg.half_width(1) + cfg.chute_wall))]
    to_beam = min(min(sides) - y0 - e, y1 - e - max(sides))
    return border, to_beam, min(gap(post, outer_face(cfg)) for post in posts)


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
    """Box round all of the mini helix in the machine: tilted barrel, pinion, motor, rollers, and the cradle down to the plate. Heights over the feeder plate."""
    (cx, cy, _), h, a = cfg.channel_at("C3"), radians(cfg.helical_heading), radians(HELIX_CONTACT)
    (bx, by, bz), (ax, _, az), (ux, _, uz) = cfg.helix_axis
    out, side, down = NEMA17 / 2, (HELIX_TRACK + HELIX_ROLLER) * sin(a), (HELIX_TRACK + HELIX_ROLLER) * cos(a)

    def at(under, along, beside=0.0):  # a point that far under the axis of the barrel, square to it, in the frame of C3
        return bx + along * ax - under * ux, by + beside, bz + along * az - under * uz

    def block(unders, alongs, half):
        return [at(d, z, s * half) for d in unders for z in alongs for s in (-1, 1)]

    points = block((HELIX_AXES - out, HELIX_AXES + out), (HELIX_YOKE[0] - NEMA17_LONG, HELIX_YOKE[0]), out)  # the motor
    points += [at(-x, z, y) for x, y in front_profile(down, side) for z in HELIX_YOKE]
    points += block((-15, 110), HELIX_REAR, 48)
    ends = at(110, HELIX_REAR[1])[0], at(124, HELIX_YOKE[0])[0]-8
    points += [(x, by+s*42, 0) for x in ends for s in (-1, 1)]
    round_ = [((HELIX_BODY, 0, 0), (0, HELIX_LENGTH)), ((HELIX_RING, 0, 0), HELIX_RING_Z), ((HELIX_PINION, HELIX_AXES, 0), HELIX_RING_Z),
              ((HELIX_ROLLER, 0, 0), (1.1, 8.1)), *(((HELIX_ROLLER, down, s * side), (HELIX_RING_Z[0] - 7.5, HELIX_RING_Z[0] - 0.5)) for s in (-1, 1))]

    def turned(v):
        return v[0] * cos(h) - v[1] * sin(h), v[0] * sin(h) + v[1] * cos(h), v[2]

    axis = turned((ax, 0.0, az))
    spans = [(turned(p), 0.0) for p in points] + [(turned(at(under, z, beside)), r) for (r, under, beside), alongs in round_ for z in alongs]
    return tuple(way * max(way * (p[i] + (cx, cy, 0)[i]) + r * sqrt(max(0.0, 1 - axis[i] ** 2)) for p, r in spans) + 0.0 for i in range(3) for way in (-1, 1))


def envelope(cfg: SorterConfig) -> tuple[float, float, float]:
    """Over all, from the desk up; the frame and the plate, unless the turned chute stands out."""
    corners, top = outer_face(cfg), cfg.feeder_plate_top + max(cfg.c3_drop + LAMP[1], helix_bounds(cfg)[5])
    x0, x1, y0, y1 = bounds([*corners, *zip(cfg.frame_x, cfg.frame_y)])
    return x1 - x0, y1 - y0, top


def check(name: str, cfg: SorterConfig | None = None) -> dict:
    """What `check-layout` prints. `slack` says how far every number is from its limit, in its own unit: below zero its check fails."""
    cfg = cfg or PRESETS[name]
    arc, hole, helix = exit_arc_bounds(cfg), bounds(cfg.mouth), helix_bounds(cfg)
    ball, at = vertical_ball(cfg)
    beam, arc_margin, travel, rim, spare = beam_entry_margins(cfg), exit_arc_margin(cfg), travel_deg(cfg), barrel_to_c3_rim(cfg), beam_bin_spare(cfg)
    plate, slope = (*cfg.frame_x, *cfg.frame_y), degrees(atan(cfg.funnel))
    cuts = Counter((kind, round(length, 6)) for kind, _, _, length in [*cfg.bars, ("shaft_2020", None, "z", cfg.shaft_z[1] - cfg.shaft_z[0])])
    size, (border, to_beam, to_post), flap = envelope(cfg), plate_edges(cfg), flap_1(cfg)
    hole_area = area(cfg.mouth) / 100
    (low, high, room, _), (panel_low, panel_high, panel_room, _) = flat_yaw(cfg, BEAM), flat_yaw(cfg, PANEL)
    sweep, r = cfg.under_plate - cfg.hinge(1)[1] - cfg.flap_1_length, cfg.channel_od / 2
    yaws = {yaw: bin_room(cfg, BEAM, yaw)[0] for yaw in range(0, 91, 5)}
    landing, to_cheek = ([f(cfg, turn) for turn in cfg.beam_turns] for f in (beam_landing, beam_to_cheek))
    worst, shaft, cheek = min(yaws, key=yaws.get), shaft_ball(cfg), cheek_slack(cfg)
    channels, masts, motor = inf, inf, motor_outline(cfg, "C4")
    for name_ in ("C3", "C4"):
        (x, y, _), (u, v) = cfg.channel_at(name_), polar(MAST_RADIUS, MASTS[name_])
        channels = min(channels, *margins((x - r, x + r, y - r, y + r), plate))
        masts = min(masts, min(margins((x + u, x + u, y + v, y + v), plate)) - MAST_POST_RADIUS)
    bay = cfg.corner_keepouts["electronics"]
    # Conservative separation along X from the complete helix, including its cradle.
    deck_gaps = {"electronics_to_plate_edge": min(margins(bay[:4], plate)), "electronics_to_helix": helix[0] - bay[1]}
    delivery_gaps = {f"L{i}": delivery(cfg, i) for i in range(2, cfg.levels + 1)}
    required = {"lip_mm": 6, "lip_deg": 1.6, "inward_mm": 3.5, "inward_deg": 1}
    drum_gaps = {key: hypot(max(x0, -x1, 0), max(y0, -y1, 0)) - cfg.drum_outer_radius
                 for key, (x0, x1, y0, y1, *_) in cfg.corner_keepouts.items() if key != "electronics"}
    across, _, _, reach = cfg.beam_drop(90)
    # flat_clearance measures yaw relative to the tangent. The crosswise beam stays at 90 degrees in chute coordinates.
    cross_gap = min(flat_clearance(_plan(cfg), BEAM, -cfg.c4_exit, cfg.beam_across_entry),
                    across - cfg.throat[0] - reach, cfg.chute_far - across - reach, cfg.half_width(1) - BEAM[0] / 2)
    blocked = mouth_blocked(cfg)
    # Distance to the actual hole at the deck, and signed projection beyond its left lip.
    projected = min(x for x, _ in cfg.mouth) - max(x*cos(radians(cfg.chute_angle))+y*sin(radians(cfg.chute_angle)) for x,y in motor)
    opening = [cfg.from_chute(*p) for p in cfg.mouth]
    apart = any(all(nx*x + ny*y > d for x, y in other)
                for outline, other in ((opening, motor), (motor, opening)) for nx, ny, d in _edges(outline))
    to_motor = hypot(gap(motor, opening) if apart else 0, MOTOR_FACE)
    sx, sy, _ = cfg.channel_at("C3")
    stand = [(sx+x, sy+y) for a in STAND_ANGLES for u, v in ((10, 3), (3, 14))
             for dx in (-u, u) for dy in (-v, v)
             for x, y in [polar(hypot(STAND_RADIUS+dx, dy), cfg.c3_bearing-180+a+degrees(atan2(dy, STAND_RADIUS+dx)))]]
    panel_l2 = {yaw: bin_room(cfg, FRAME_5X7, yaw, 2)[0] for yaw in range(0, 91, 5)} if cfg.levels == 3 else {}

    def short(values):
        return [round(v, 2) for v in values]

    limits = {
        "exit_arc_in_opening": {"exit_arc_margin": arc_margin - 25, "exit_arc_over_throat": min(arc[0] - cfg.throat[0], cfg.throat[2] - arc[1])},
        "ball_drops_from_c4": {"vertical_ball": ball - 115},
        "beam_enters_flat": {"beam_entry": min(beam) - 11, "beam_entry_across": cross_gap - 3, "beam_yaw_span": high - low - 150},
        "panel_enters_flat": {"panel_yaw_span": panel_high - panel_low - 150},
        "beam_lies_flat_in_l1": {"beam_bin_spare": spare - 15, "beam_bin_any_yaw": yaws[worst] - 5} | ({"frame_5x7_l2_any_yaw": min(panel_l2.values()) - 4} if panel_l2 else {}),
        "beam_lands_in_bin_1": {"beam_landing_along": landing[0] - 13.5, "beam_landing_across": landing[1] - 3, "beam_to_cheek": to_cheek[0] - 40, "beam_to_cheek_across": to_cheek[1] - 3},
        "c4_leaves_the_mouth_free": {"c4_mouth_blocked": 25 - blocked, "c4_motor_to_mouth": to_motor - 5},
        "mouth_is_steep_and_wide": {"mouth_slope": slope - 48, "mouth_area": hole_area - 170},
        "flap_1_is_steep": {"flap_1_rest_slope": cfg.flap_1_rest - 48, "flap_1_open_slope": cfg.flap_1_open - 38},
        "flap_1_seals": {f"flap_1_{k}_slit": 2.5 - slit for k, (_, slit) in flap.items()},
        "flap_1_lets_balls_pass": {f"flap_1_{k}_ball": size_ - cfg.ball_upper for k, (size_, _) in flap.items()},
        "shaft_lets_balls_pass": {"shaft_ball": shaft - cfg.ball_upper},
        "bin_1_is_easy_to_hit": {"cheek_angle": cheek - 1.5},
        "flap_1_swings_under_plate": {"flap_1_swing": sweep - 1},
        "plate_holds_the_mouth": {"plate_border": border - 20, "mouth_to_top_beam": to_beam - 15, "mouth_to_post": to_post - 20},
        "chute_in_frame": {"chute_to_frame_x": cfg.frame_x[1] - max(x for x, _ in outer_face(cfg))},
        "lower_bin_delivery": {f"{level}_{k}": value - required[k] for level, gaps in delivery_gaps.items() for k, value in gaps.items()},
        "electronics_on_deck": {"electronics_to_plate_edge": deck_gaps["electronics_to_plate_edge"], "electronics_to_helix": deck_gaps["electronics_to_helix"] - 40},
        "corner_clears_drum": {f"{key}_to_drum": d - (10 if key == "wiring" else 18) for key, d in drum_gaps.items()},
        "channels_over_plate": {"c3_stand_to_plate_edge": min(margins(bounds(stand), plate))-15, "c3_motor_to_plate_edge": min(margins(bounds(motor_outline(cfg, "C3")), plate))-15, "channels_to_plate_edge": channels - 15, "c4_motor_to_plate_edge": min(margins(bounds(motor), plate)) - 15, "masts_to_plate_edge": masts - 15},
        "helix_over_plate": {"helix_to_plate_edge": min(margins(helix[:4], plate)) - 15},
        "helix_clears_c3": {"barrel_to_c3_rim": rim - 5},
        "travel": {"c3_travel_min": travel["C3"] - 260, "c3_travel_max": 295 - travel["C3"], "c4_travel_min": travel["C4"] - 240, "c4_travel_max": 270 - travel["C4"]},
        "whole_mm_cuts": {"whole_mm_cuts": -max(abs(length - round(length)) for _, length in cuts)},
        "footprint": {"footprint_x": 606 - size[0], "footprint_y": 512 - size[1], "plate_height": (515 if cfg.levels == 3 else 375) - cfg.under_plate},
    }
    # rounded down, so that whatever is under its limit shows; what the last bit of a float is short by does not count
    limits = {k: {name_: floor(v * 100 + 1e-6) / 100 for name_, v in some.items()} for k, some in limits.items()}
    ok = {k: all(v >= 0 for v in some.values()) for k, some in limits.items()}
    return {
        "variant": name, "ok": all(ok.values()), "checks": ok, "slack": {k: v for some in limits.values() for k, v in some.items()},
        "c4_exit_arc_mm": {"x": short(arc[:2]), "y": short(arc[2:]), "opening_x": short(hole[:2]), "opening_y": short(hole[2:]), "margins": short(margins(arc, hole)), "least_margin": round(arc_margin, 2)},
        "c4_mouth_blocked_pct": round(blocked, 1),
        "bench_targets": {"c4_motor_projection_margin_mm": round(projected, 2), "c4_motor_projection_ok": projected >= 3,
                          "c4_motor_vertical_gap_mm": round(cfg.c3_drop - MOTOR_FACE - NEMA17_LONG, 3),
                          "c4_motor_vertical_gap_ok": cfg.c3_drop - MOTOR_FACE - NEMA17_LONG >= 5},
        "vertical_ball_under_c4_mm": {"diameter": round(ball, 2), "at": short(at)},
        "lower_bin_delivery": {level: {k: round(v, 2) for k, v in gaps.items()} for level, gaps in delivery_gaps.items()},
        "deck_clearance_mm": {k: round(v, 2) for k, v in deck_gaps.items()},
        "corner_to_drum_in_plan_mm": {key: round(d, 2) for key, d in drum_gaps.items()},
        "beam_1x15_mm": {"entry_margin_x": round(beam[0], 2), "entry_margin_y": round(beam[1], 2), "throat_margin": round(beam[2], 2),
                         "entry_margin_across": round(cross_gap, 2), "bin_l1_spare": round(spare, 2),
                         "bin_l1_room_by_yaw": {str(yaw): round(v, 2) for yaw, v in yaws.items()}, "bin_l1_least_room": round(yaws[worst], 2), "bin_l1_worst_yaw_deg": worst,
                         "landing_along_exit_tangent": round(landing[0], 2), "landing_across": round(landing[1], 2),
                         "beam_to_cheek_mm": round(to_cheek[0], 2), "beam_to_cheek_across_mm": round(to_cheek[1], 2)},
        "frame_5x7_in_l2_least_room_mm": round(min(panel_l2.values()), 2) if panel_l2 else None,
        "flat_yaw_deg": {"beam_1x15": [low, high], "beam_1x15_in_throat": throat_yaw(cfg, BEAM), "panel_5x11": [panel_low, panel_high], "panel_5x11_in_throat": throat_yaw(cfg, PANEL)},
        "flat_room_at_exit_mm": {"beam_1x15": round(room, 2), "panel_5x11": round(panel_room, 2)},
        "mouth": {"area_cm2": round(hole_area, 1), "height_mm": round(cfg.under_plate - max(cfg.throat[1::2]), 2), "slope_deg": round(slope, 1),
                  "throat_mm": [round(cfg.throat[2] - cfg.throat[0], 2), 2 * cfg.half_width(1)]},
        "outer_wall": {"x_inside": round(cfg.chute_far, 2), "x_at_plate": round(cfg.throat[2], 2), "z_at_foot": round(cfg.foot[0][1], 2), "step_mm": round(cfg.chute_far - cfg.throat[2], 2),
                       "largest_ball_behind_flaps": round(shaft, 2), "to_frame_x": round(cfg.frame_x[1] - max(x for x, _ in outer_face(cfg)), 2)},
        "l1_cheek_slack_deg": round(cheek, 2), "index_deg": [cfg.index_deg(level) for level in range(1, cfg.levels + 1)],
        "flap_1_mm": {k: {"largest_ball": round(size_, 2), "slit": round(slit, 2)} for k, (size_, slit) in flap.items()} | {"swing_to_plate": round(sweep, 2)},
        "plate_mm": {"border": round(border, 2), "mouth_to_top_beam": round(to_beam, 2), "mouth_to_post": round(to_post, 2), "c4_motor_to_mouth": round(to_motor, 2), "c4_motor_to_edge": round(min(margins(bounds(motor), plate)), 2),
                     "channels_to_edge": round(channels, 2), "masts_to_edge": round(masts, 2)},
        "mini_helical_mm": {"x": short(helix[:2]), "y": short(helix[2:4]), "z_over_plate": short(helix[4:]), "margins_to_plate": short(margins(helix[:4], plate))},
        "travel_deg": {k: round(v, 2) for k, v in travel.items()}, "barrel_to_c3_rim_mm": round(rim, 2),
        "cuts_2020": [{"part": kind, "mm": length, "count": n} for (kind, length), n in cuts.items()], "feeder_plate_top_mm": cfg.feeder_plate_top, "envelope_mm": short(size),
    }
