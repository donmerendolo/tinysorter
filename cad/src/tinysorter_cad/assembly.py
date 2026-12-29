"""Joins the sub-assemblies through build123d joints."""

from collections.abc import Iterator
from functools import lru_cache

from build123d import Compound, Shape

from .chute import build_chute, set_flaps
from .core import group, leaves
from .drum import build_drum
from .feeder import build_feeder
from .frame import build_drive, build_frame
from .params import SorterConfig
from .zones import build_keepouts, build_probes

MACHINE_SUBASSEMBLIES = ("frame", "shaft_and_drive", "drum", "chute", "feeder")
SUBASSEMBLIES = (*MACHINE_SUBASSEMBLIES, "keepouts", "flow_probes")  # the last two are drawn, but have no mass and are no part of the machine


@lru_cache(maxsize=None)
def _parts(cfg: SorterConfig) -> tuple[Compound, ...]:
    return tuple(build(cfg) for build in (build_frame, build_drive, build_drum, build_chute, build_feeder, build_keepouts, build_probes))


def build_sorter(cfg: SorterConfig, drum_angle: float | None = None, open_flap: int | None = None) -> Compound:
    """Pose the machine; by default with a bin of the top level square to the chute. The solids are cached and shared, so re-posing is cheap,
    but an assembly returned earlier for the same config moves with the new pose."""
    frame, drive, drum, chute, feeder, *zones = _parts(cfg)
    set_flaps(cfg, chute, open_flap)
    for name, node in (("drive", drive), ("chute", chute), ("feeder", feeder)):
        frame.joints[name].attach(node.joints["mount"])
    drive.joints["drum_axis"].attach(drum.joints["axis"], angle=cfg.index_deg(1) if drum_angle is None else drum_angle)
    return group(f"tinysorter_desktop_{cfg.levels}lvl", [frame, drive, drum, chute, feeder, *zones])


def sub(sorter: Compound, label: str) -> Compound:
    return next(c for c in sorter.children if c.label == label)


def machine_leaves(sorter: Compound) -> Iterator[Shape]:
    """Every solid of the machine itself."""
    return (s for name in MACHINE_SUBASSEMBLIES for s in leaves(sub(sorter, name)))
