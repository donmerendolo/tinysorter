"""Folded cardboard bins, as solids. Bin frame: the drum axis is Z, the bin points along +X and stands on z = 0."""

from functools import lru_cache
from math import cos, radians, tan

from build123d import Cone, Edge, Face, Plane, Pos, Solid, Vector

from .core import MID, MIN, part, polygon, prism
from .layout import area
from .params import LOW_FRONT, SorterConfig

BIN_LABEL = {8: "bin_45deg", 12: "bin_30deg", 16: "bin_22p5deg"}


def bin_centers(cfg: SorterConfig, level: int) -> list[float]:
    """Drum angles of the middles of the bins; a wall of every level points along +X."""
    angle = cfg.bin_angle(level)
    return [angle * (i + 0.5) for i in range(cfg.bin_counts[level - 1])]


def low_from(cfg: SorterConfig, level: int) -> float:
    """x in the frame of the bin beyond which its walls are no higher than the front rim: there lips and cheeks pass."""
    return (cfg.lip(level)[0] - LOW_FRONT) * cos(radians(cfg.bin_angle(level) / 2))


@lru_cache(maxsize=None)
def bin_solid(cfg: SorterConfig, level: int) -> Solid:
    """A folded bin as one solid. Its floor is whole and smooth."""
    count, t = cfg.bin_counts[level - 1], cfg.cardboard
    high, low, x = cfg.wall_height(level), cfg.front_height(level), low_from(cfg, level)
    body = prism(cfg.bin_floor(count), Plane.XY, high) - prism(cfg.bin_floor(count, t), Plane.XY.offset(t), high)
    body -= prism([(x - high + low, high), (x, low), (250, low), (250, high + 1), (x - high + low, high + 1)], Plane.XZ, 200, both=True)
    return part(body, f"{BIN_LABEL[count]}_cardboard", "cardboard")


@lru_cache(maxsize=None)
def payload(cfg: SorterConfig, level: int) -> Solid:
    """LEGO in a full bin: a cone at the angle of repose under the middle of where pieces drop, between the back wall and where the side walls come down. It is
    as high as it can be while it stays 4 mm under the front rim from there on, and no higher than 8 mm under the walls."""
    t, x, slope = cfg.cardboard, low_from(cfg, level), tan(radians(cfg.repose_deg))
    middle = (x + cfg.bin_back_radius + t) / 2
    peak = cfg.front_height(level) - 4 + (x - middle) * slope
    inside = prism(cfg.bin_floor(cfg.bin_counts[level - 1], t + 0.1), Plane.XY.offset(t + 0.1), cfg.wall_height(level) - 8 - t - 0.1)
    return (inside & Pos(middle, 0, 0) * Cone(peak / slope, 0, peak, align=(MID, MID, MIN))).solids()[0]


def bin_pattern(cfg: SorterConfig, level: int) -> tuple[Face, list[Edge]]:
    """The flat piece of a bin and its fold lines, for scoring only."""
    count, t = cfg.bin_counts[level - 1], cfg.cardboard
    high, low, x_low = cfg.wall_height(level), cfg.front_height(level), low_from(cfg, level)
    corners = [Vector(*p) for p in cfg.bin_floor(count)]
    face, folds = polygon(corners), []
    for p, q in zip(corners, corners[1:] + corners[:1]):
        along, length = (q - p).normalized(), (q - p).length
        out = Vector(along.Y, -along.X)

        def flat(points):
            return polygon([(v.X, v.Y) for v in (p + along * s + out * h for s, h in points)])

        if abs(along.X) > 0.5:  # a side wall; s runs outwards on one of them and inwards on the other
            folds.append(Edge.make_line(p, q))
            c = abs(along.X)
            down, up = (x_low - cfg.bin_back_radius) / c, (x_low - high + low - cfg.bin_back_radius) / c

            def s(v):  # from the back corner
                return v if along.X > 0 else length - v

            face += flat([(s(0), 0), (s(length), 0), (s(length), low), (s(down), low), (s(up), high), (s(0), high)])
            for end, way, top in ((0, -1, high - t), (length, 1, low - t)):
                # Allow a centre gap even on the narrow back of the 16-bin tier.
                tab = min(14.0, abs(p.Y if s(end) == 0 else q.Y) - 0.5)
                face += flat([(s(end), 1), (s(end + way * tab), 8), (s(end + way * tab), top - 4), (s(end), top)])
                folds.append(Edge.make_line(*(p + along * s(end) + out * h for h in (1, top))))
        else:  # back and front stand between the side walls; two facets of a front meet at a mitre
            back = p.X < cfg.bin_back_radius + 1 and q.X < cfg.bin_back_radius + 1
            ends = [0.2 if abs(v.Y) < 1e-6 else t + 0.2 for v in (p, q)]
            folds.append(Edge.make_line(p + along * ends[0], q - along * ends[1]))
            face += flat([(ends[0], 0), (length - ends[1], 0), (length - ends[1], high if back else low), (ends[0], high if back else low)])
    out = face.clean().face()
    out.label = f"{BIN_LABEL[count]}_cardboard"
    return out, folds


def flat_litres(cfg: SorterConfig, level: int) -> float:
    """What a bin holds when it is filled level, up to 4 mm under its front rim."""
    return area(cfg.bin_floor(cfg.bin_counts[level - 1], cfg.cardboard)) * (cfg.front_height(level) - 4 - cfg.cardboard) / 1e6
