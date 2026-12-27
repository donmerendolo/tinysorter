"""Everything that stands on the feeder plate: the mini helix, the stand of C3, and the V2 channels C3 and C4.
Local frame: origin on the chute centre line at the top of the feeder plate.
"""

from build123d import Compound, Face, Location, Plane, RigidJoint

from .channels import NAMES, build_channel, stand
from .core import group
from .mini_helical import cradle, place, placed_barrel, tube_frame
from .panels import TAB, Kit, facing_y
from .params import SorterConfig


def kits(cfg: SorterConfig) -> dict[str, Kit]:
    """What is cut for the feeder, by the name of its node in the tree."""
    return {"roller_cradle": cradle(cfg), "c3_stand": stand(cfg)}


def plate_bolts(cfg: SorterConfig) -> list[tuple[float, float, float]]:
    """Machine x and y, and radius, of the holes for what stands on the feeder plate."""
    return [(x + cfg.chute_x, y, r) for kit in kits(cfg).values() for x, y, r in kit.holes()]


def tilted_frame(cfg: SorterConfig) -> Plane:
    """Along the barrel, for measuring its parts."""
    return Plane(place(cfg) * tube_frame(cfg).location)


def calibration_coupon(cfg: SorterConfig, t: float) -> dict[str, Face]:
    """Tools to cut before anything else, from the same sheet and with the same settings: a strip and a tab that plugs into it. The joint is made
    by `Kit.join`, like those of the machine: a slot with `dry_fit`, a hole of 3.2 mm and a captured M3 nut; beside it is a hole for an M5.
    In 3 mm the strip has a slot with `joint_fit` too, as the shelves have for their ribs."""
    kit = Kit(cfg)
    strip = kit.board("calibration_strip", t, Plane.XY, [(0, 0), (92, 0), (92, 24), (0, 24)])
    tab = kit.board("calibration_tab", t, facing_y(12 + t / 2), [(2, t), (48, t), (48, t + 24), (2, t + 24)])
    kit.join(strip, tab, (2, 12, t), (48, 12, t), tabs=(12,), screws=(33,))
    strip.drill((82, 12, 0), 2.75)
    if t == cfg.ply:
        a, b = TAB / 2 + cfg.joint_fit, t / 2 + cfg.joint_fit
        strip.cut([(62 - a, 12 - b, 0), (62 + a, 12 - b, 0), (62 + a, 12 + b, 0), (62 - a, 12 + b, 0)])
    return {b.name: b.sketch for b in kit.boards}


def _tree(name: str, kit: Kit) -> Compound:
    (solids, screws), = kit.units().values()
    return group(name, [*solids, group("fasteners", screws)])


def build_feeder(cfg: SorterConfig) -> Compound:
    cradle_, stand_ = (_tree(name, kit) for name, kit in kits(cfg).items())
    feeder = group("feeder", [group("mini_helical", [cradle_, placed_barrel(cfg)]), stand_, *(build_channel(cfg, name) for name in NAMES)])
    RigidJoint("mount", feeder, Location((0, 0, 0)))
    return feeder
