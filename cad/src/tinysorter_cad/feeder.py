"""Everything that stands on the feeder plate: the mini helix, the columns of C3, and the V2 channels C3 and C4.
Local frame: the axis of the drum at the top of the feeder plate.
"""

from build123d import Compound, Location, RigidJoint

from .channels import NAMES, build_channel, columns
from .core import group
from .mini_helical import build_helix
from .params import SorterConfig


def build_feeder(cfg: SorterConfig) -> Compound:
    feeder = group("feeder", [build_helix(cfg), columns(cfg), *(build_channel(cfg, name) for name in NAMES)])
    RigidJoint("mount", feeder, Location((0, 0, 0)))
    return feeder
