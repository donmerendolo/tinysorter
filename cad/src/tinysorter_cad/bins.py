"""Folded cardboard bins, as solids. Bin frame: the drum axis is Z, the bin points along +X and stands on z = 0."""

from functools import lru_cache
from math import cos, radians, tan

from build123d import Plane, Solid

from .core import part, prism
from .params import SorterConfig

BIN_LABEL = {6: "bin_60deg", 12: "bin_30deg", 16: "bin_22p5deg"}
LOW_FRONT = 6.0  # the walls are down to the height of the front rim this far inside the reach of a lip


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
    """LEGO in a full bin: 4 mm under the front rim, rising inwards at the angle of repose up to 8 mm under the walls."""
    t, high, low = cfg.cardboard, cfg.wall_height(level) - 8, cfg.front_height(level) - 4
    x = low_from(cfg, level)  # no higher than the rim where the side walls are low
    top = x - (high - low) / tan(radians(cfg.repose_deg))
    profile = [(300, t + 0.1), (300, low), (x, low)] + ([(top, high), (0, high)] if top > 0 else [(0, low + x * tan(radians(cfg.repose_deg)))]) + [(0, t + 0.1)]
    heap = prism(cfg.bin_floor(cfg.bin_counts[level - 1], t + 0.1), Plane.XY, 200) & prism(profile, Plane.XZ, 300, both=True)
    return heap.solids()[0]
