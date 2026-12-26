"""Joins the sub-assemblies through build123d joints."""

from functools import lru_cache

from build123d import Compound

from .chute import build_chute, set_flaps
from .core import group
from .drum import build_drum
from .feeder import build_feeder
from .frame import build_drive, build_frame
from .params import SorterConfig

SUBASSEMBLIES = ("frame", "shaft_and_drive", "drum", "chute", "feeder")


@lru_cache(maxsize=None)
def _frame(cfg: SorterConfig) -> Compound:
    return build_frame(cfg)


@lru_cache(maxsize=None)
def _drive(cfg: SorterConfig) -> Compound:
    return build_drive(cfg)


@lru_cache(maxsize=None)
def _drum(cfg: SorterConfig) -> Compound:
    return build_drum(cfg)


@lru_cache(maxsize=None)
def _chute(cfg: SorterConfig) -> Compound:
    return build_chute(cfg)


@lru_cache(maxsize=None)
def _feeder(cfg: SorterConfig) -> Compound:
    return build_feeder(cfg)


def _parts(cfg: SorterConfig) -> tuple[Compound, ...]:
    shared = cfg.with_(feeder="c1_c4")
    return (_frame(shared), _drive(shared), _drum(shared), _chute(shared), _feeder(cfg))


def build_sorter(cfg: SorterConfig, drum_angle: float | None = None,
                 open_flap: int | None = None) -> Compound:
    """Pose the machine; by default with a bin of the top level square to the chute. The solids are cached and shared, so re-posing is cheap,
    but an assembly returned earlier for the same config moves with the new pose."""
    frame, drive, drum, chute, feeder = _parts(cfg)
    set_flaps(cfg, chute, open_flap)
    frame.joints["drive"].attach(drive.joints["mount"])
    frame.joints["chute"].attach(chute.joints["mount"])
    frame.joints["feeder"].attach(feeder.joints["mount"])
    drum_angle = cfg.upper_index_deg if drum_angle is None else drum_angle
    drive.joints["drum_axis"].attach(drum.joints["axis"], angle=drum_angle)
    return group(f"tinysorter_{cfg.feeder}", [frame, drive, drum, chute, feeder])


def sub(sorter: Compound, label: str) -> Compound:
    return next(c for c in sorter.children if c.label == label)
