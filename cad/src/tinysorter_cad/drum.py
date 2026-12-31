"""Everything that rotates: the 2020 shaft, its two journals, one round shelf for each level and the bins. Nothing electric turns with it."""

from copy import copy

from build123d import Compound, Location, RigidJoint, Rot, Solid

from .bins import bin_centers, bin_solid
from .core import bar, box, cyl, group, part
from .params import SorterConfig

COLLAR = 22.0  # radius of a journal round the shaft
SLEEVE = 28.0  # how far the upper journal reaches down from its bearing: 20 mm of it are round the shaft, and it stays clear of the uppermost shelf
JOURNAL_PLAY = 0.05  # on the radius, in the bore of a bearing
SHOULDER = 13.0  # radius: touches only the inner ring of the lower bearing
FLANGE = (40.0, 6.0)  # radius and thickness of the flange of the lower journal under the lowest shelf
FLAG_R, FLAG_WIDE = 29.5, 8.0  # index finger centre radius and tangential width
FLAG_AT = -60.0  # its direction with the drum at 0 deg


def _socket(z0: float, z1: float) -> Solid:
    """The square end of the shaft."""
    return box(-10, 10, -10, 10, z0, z1)


def bottom_journal(cfg: SorterConfig) -> Solid:
    """Carries the drum on the inner ring of the lower bearing."""
    zb, seat, top = cfg.bottom_bearing_z, cfg.bottom_bearing_z + cfg.bearing_width, cfg.level_z(cfg.levels) - cfg.deck_ply
    body = cyl(cfg.bearing_id / 2 - JOURNAL_PLAY, zb + 0.5, seat + 1) + cyl(SHOULDER, seat, seat + 2) + cyl(COLLAR, seat + 1.5, top) + cyl(FLANGE[0], top - FLANGE[1], top)
    return part(body - _socket(cfg.shaft_z[0], top + 1), "bottom_journal", "print")


def coupling_z(cfg: SorterConfig) -> float:
    """Where the top journal meets the coupler, which hangs 24 mm under the motor."""
    return cfg.under_plate - cfg.pg5_length - 24.0


def top_journal(cfg: SorterConfig) -> Solid:
    """Turns the shaft into the journal of the upper bearing, in which it may slide, and goes on to the coupler."""
    zt, end = cfg.top_bearing_z, cfg.shaft_z[1]
    body = cyl(COLLAR, zt - SLEEVE, zt - 3.6) + cyl(cfg.bearing_id / 2 - JOURNAL_PLAY, zt - 4, zt + cfg.bearing_width - 0.2)
    body += cyl(4, zt, coupling_z(cfg))
    # The arm runs below the fork. Only the upright finger enters the optical slot.
    half = FLAG_WIDE / 2
    flag = box(COLLAR - 1, FLAG_R + 1.5, -half, half, zt - 27, zt - 22)
    flag += box(FLAG_R - 1.5, FLAG_R + 1.5, -half, half, zt - 23, zt - 9)
    body += Rot(0, 0, FLAG_AT) * flag
    return part(body - _socket(zt - SLEEVE - 5, end), "top_journal", "print")


def shelf(cfg: SorterConfig) -> Solid:
    """Its top at z = 0."""
    return part(cyl(cfg.drum_outer_radius, -cfg.deck_ply, 0) - _socket(-10, 1), "shelf", "ply")


def build_drum(cfg: SorterConfig) -> Compound:
    z0, z1 = cfg.shaft_z
    nodes = [group("shaft_rotor", [bar((0, 0, z0), "z", z1 - z0, "shaft_2020"), bottom_journal(cfg), top_journal(cfg)])]
    disc = shelf(cfg)
    for level in range(1, cfg.levels + 1):
        solid, bins = bin_solid(cfg, level), []
        for i, a in enumerate(bin_centers(cfg, level), start=1):
            one = copy(solid)
            one.location = Location((0, 0, cfg.level_z(level)), (0, 0, a))
            one.label = f"bin_L{level}_{i}"
            bins.append(one)
        plate = copy(disc)
        plate.location = Location((0, 0, cfg.level_z(level)))
        nodes.append(group(f"level_{level}", [plate, group("bins", bins)]))
    drum = group("drum", nodes)
    RigidJoint("axis", drum, Location((0, 0, 0)))
    return drum
