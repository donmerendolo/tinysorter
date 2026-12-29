"""Folded cardboard bins, as solids. Bin frame: the drum axis is Z, the bin points along +X and stands on z = 0."""

from functools import lru_cache
from math import cos, radians, tan

from build123d import Cone, Plane, Pos, Solid

from .core import MID, MIN, part, prism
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


def flat_litres(cfg: SorterConfig, level: int) -> float:
    """What a bin holds when it is filled level, up to 4 mm under its front rim."""
    return area(cfg.bin_floor(cfg.bin_counts[level - 1], cfg.cardboard)) * (cfg.front_height(level) - 4 - cfg.cardboard) / 1e6
