"""What both test files need: the presets, and placed copies of their solids."""

from functools import lru_cache

from tinysorter_cad.assembly import MACHINE_SUBASSEMBLIES, build_sorter, sub
from tinysorter_cad.core import leaves, part
from tinysorter_cad.params import PRESETS

NAMES = tuple(PRESETS)
cfg_of = PRESETS.__getitem__
FLAPS = [(name, level) for name, cfg in PRESETS.items() for level in range(1, cfg.levels)]
LEVELS = [(name, level) for name, cfg in PRESETS.items() for level in range(1, cfg.levels + 1)]


def solids(cfg, *names, angle=0.0, flap=None) -> list:
    """Of the named sub-assemblies, or of the whole machine. They are placed copies, which stay where they are when the machine is posed again."""
    return [s for name in names or MACHINE_SUBASSEMBLIES for s in _placed(cfg, name, angle, flap)]


@lru_cache(maxsize=None)
def _placed(cfg, name, angle, flap) -> list:
    return list(leaves(sub(build_sorter(cfg, angle, flap), name)))


def of(some, *starts) -> list:
    found = [s for s in some if s.kind.startswith(starts)]
    assert found, starts
    return found


def solid(shape):
    return part(shape, "probe", "steel")
