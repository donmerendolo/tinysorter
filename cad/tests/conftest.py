"""Speed only: every process needs the same machine, and building it takes longer than most of the tests."""

import pickle
import sys
import time
from functools import lru_cache
from hashlib import sha256

import pytest

from tinysorter_cad import analysis, assembly, bom, export, feeder, thumbs
from tinysorter_cad.params import PRESETS

FOLDER = None  # shared by the processes of this run alone, so nothing is ever left over from an older model


def pytest_collection_modifyitems(items):
    """Tests that need the same things run next to each other."""
    def block(item):
        if item.get_closest_marker("bom") or item.get_closest_marker("export"):
            return 0  # the bills of materials and the viewer
        if item.get_closest_marker("feeder"):
            return 1  # the cartridge
        return 2 if "stave_helical" in item.name else 3  # the whole machine; the drum and the chute

    items.sort(key=lambda item: ("-feeder]" not in item.name, block(item), not item.get_closest_marker("slow")))  # the longest first


def _file(build, key):
    return FOLDER / f"{build.__name__}_{sha256(repr(key).encode()).hexdigest()[:16]}.pickle"


def _make(build, key) -> bool:
    """Build one thing for all, unless another process is at it. If that one fails, its lock goes all the same."""
    path = _file(build, key)
    lock = path.with_suffix(".lock")
    try:
        lock.mkdir()
    except OSError:
        return False
    try:
        if not path.exists():
            path.with_suffix(".part").write_bytes(pickle.dumps(build(key), -1))
            path.with_suffix(".part").replace(path)
    finally:
        lock.rmdir()
    return True


PARTS = {n: getattr(assembly, n) for n in ("_drum", "_chute", "_drive", "_frame", "_feeder", "_electronics")}
JOBS = [(build, cfg) for build in PARTS.values() for cfg in PRESETS.values()
        if build.__name__ == "_feeder" or cfg == PRESETS["c1_c4"]]


def once(build):
    """Like `lru_cache`, for a function of one argument and all processes."""
    @lru_cache(maxsize=None)
    def get(key):
        if FOLDER is None:  # a single process
            return build(key)
        path = _file(build, key)
        while not path.exists():
            if not _make(build, key):  # another one makes it: meanwhile, make something else that will be needed
                spare = next((j for j in JOBS if j != (build, key) and not _file(*j).exists() and not _file(*j).with_suffix(".lock").exists()), None)
                if build not in PARTS.values() or not spare or not _make(*spare):
                    time.sleep(0.05)
        return pickle.loads(path.read_bytes())
    return get


@pytest.fixture(scope="session", autouse=True)
def build_once(tmp_path_factory, worker_id):
    global FOLDER
    if worker_id != "master":
        FOLDER = tmp_path_factory.getbasetemp().parent
        for name, build in PARTS.items():
            setattr(assembly, name, once(build))
        sheets = once(export.laser_sheets)
        for user in (analysis, bom, export, thumbs, sys.modules["test_geometry"]):
            user.laser_sheets = sheets
        turned = feeder.short_helical

        def cartridge(cfg):  # as it is shown, with the solids of its boards
            kit = turned(cfg)
            kit.units()
            return kit

        shown = once(cartridge)
        feeder.short_helical = lambda cfg, turn=0.0: turned(cfg, turn) if turn else shown(cfg)
