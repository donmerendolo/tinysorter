"""Speed only: cache built B-rep solids via compact BinTools bundles with shared TShapes, across runs and workers."""

import gc
import io
import os
import pickle
import shutil
import sys
import time
from functools import lru_cache
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path

import build123d
import pytest
from build123d import Axis, Color, Compound, Location, RevoluteJoint, RigidJoint, Solid
from nanocct.BinTools import BinTools, BinTools_FormatVersion
from nanocct.BRep import BRep_Builder
from nanocct.gp import gp_Trsf
from nanocct.TopAbs import TopAbs_Orientation
from nanocct.TopLoc import TopLoc_Location
from nanocct.TopoDS import TopoDS_Compound, TopoDS_Iterator, TopoDS_Shape

from tinysorter_cad import analysis, assembly, core, export, feeder, mini_helical
from tinysorter_cad.params import PRESETS

SRC_DIR = Path(__file__).resolve().parents[1] / "src" / "tinysorter_cad"
CACHE_DIR = Path(__file__).resolve().parents[1] / ".pytest_cache" / "cad_build_cache"
BARREL_SOURCES = ("core.py", "panels.py", "mini_helical.py")
NON_GEOM_SOURCES = {"analysis.py", "cli.py", "bom.py", "render.py", "thumbs.py"}
_USE_BUILD_CACHE = True


def _source_digest(paths) -> str:
    h = sha256()
    h.update(f"{sys.version}|{build123d.__version__}|{version('manifold3d')}|".encode())
    for p in sorted(paths, key=lambda x: x.name):
        h.update(p.name.encode())
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


def pytest_addoption(parser):
    parser.addoption("--exact", action="store_true", default=False, help="use pure OCCT B-rep intersection checks instead of Manifold prefilter")
    parser.addoption("--no-build-cache", action="store_true", default=False, help="bypass the on-disk SHA-256 build cache")


def pytest_configure(config):
    global _USE_BUILD_CACHE
    gc.set_threshold(50_000, 20, 100)  # the cached trees stay for the whole run: walking them at every turn costs a second
    analysis.EXACT_OCCT = bool(config.getoption("--exact"))
    clear = bool(getattr(config.option, "cacheclear", False))
    no_cache = bool(config.getoption("--no-build-cache"))
    _USE_BUILD_CACHE = not no_cache
    if (clear or no_cache) and not hasattr(config, "workerinput") and CACHE_DIR.exists():
        shutil.rmtree(CACHE_DIR, ignore_errors=True)


def _cached_bytes(path: Path, make_bytes) -> bytes:
    """Atomically read or build a cache file across xdist workers."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = path.with_suffix(".lock")
    while not path.exists():
        try:
            lock.mkdir()
        except FileExistsError:
            if lock.exists() and time.time() - lock.stat().st_mtime > 120:
                shutil.rmtree(lock, ignore_errors=True)
            else:
                time.sleep(0.05)
            continue
        try:
            if not path.exists():
                data = make_bytes()
                part = path.with_suffix(f".{id(data)}.part")
                part.write_bytes(data)
                part.replace(path)
                return data
        finally:
            lock.rmdir()
    return path.read_bytes()


def once(build, folder: Path, tag: str):
    """Like `lru_cache`, persisted on disk under `tag` (SHA-256 of sources) and shared across runs and workers."""
    safe_name = "".join(c if c.isalnum() or c in "_-" else "_" for c in build.__name__)
    @lru_cache(maxsize=None)
    def get(key):
        if not _USE_BUILD_CACHE:
            return build(key)
        path = folder / f"{safe_name}_{tag}_{sha256(repr(key).encode()).hexdigest()[:16]}.pickle"
        return pickle.loads(_cached_bytes(path, lambda: pickle.dumps(build(key), -1)))
    return get


def _trsf_tuple(loc: TopLoc_Location) -> tuple[float, ...] | None:
    if loc.IsIdentity():
        return None
    t = loc.Transformation()
    return tuple(t.Value(r, c) for r in range(1, 4) for c in range(1, 5))


def _tuple_to_loc(vals: tuple[float, ...] | None) -> TopLoc_Location:
    if vals is None:
        return TopLoc_Location()
    t = gp_Trsf()
    t.SetValues(*vals)
    return TopLoc_Location(t)


def _pack_roots(roots_list: list[list[Compound]]) -> bytes:
    """Serialize one or more lists of build123d Compound trees via a single BinTools compound of unique TShapes."""
    unique_map: dict = {}
    unique_bases: list[TopoDS_Shape] = []
    unique_is_print: list[bool] = []
    all_leaves: list[Solid] = []

    def pack_node(node):
        if node.children:
            joints_meta = []
            for jname, j in getattr(node, "joints", {}).items():
                if isinstance(j, RigidJoint):
                    joints_meta.append(("rigid", jname, _trsf_tuple(j.relative_location.wrapped)))
                elif isinstance(j, RevoluteJoint):
                    ref = tuple(j.angle_reference) if getattr(j, "_angle_reference_provided", False) else None
                    joints_meta.append(("rev", jname, tuple(j.relative_axis.position), tuple(j.relative_axis.direction), ref, tuple(j.angular_range)))
                else:
                    raise TypeError(f"Unsupported joint type: {type(j)}")
            return ("C", node.label, getattr(node, "kind", None), _trsf_tuple(node.wrapped.Location()), joints_meta, [pack_node(c) for c in node.children])
        all_leaves.append(node)
        ts = node.wrapped.TShape()
        idx = unique_map.get(ts)
        if idx is None:
            idx = len(unique_bases)
            unique_map[ts] = idx
            unique_bases.append(node.wrapped.Located(TopLoc_Location()).Oriented(TopAbs_Orientation.TopAbs_FORWARD))
            unique_is_print.append(False)
        if node.mat.startswith("print"):
            unique_is_print[idx] = True
        return ("S", node.label, node.kind, node.mat, node.stock, _trsf_tuple(node.wrapped.Location()), int(node.wrapped.Orientation().value), idx)

    trees_meta = [[pack_node(root) for root in roots] for roots in roots_list]
    analysis._warm_meshes(all_leaves)

    builder = BRep_Builder()
    comp = TopoDS_Compound()
    builder.MakeCompound(comp)
    unique_data = []
    for base, is_print in zip(unique_bases, unique_is_print):
        builder.Add(comp, base)
        ts = base.TShape()
        bm = analysis._BASE_MESH.get(ts)
        lp = analysis._LOCAL_PROPS.get(ts)
        valid = analysis.is_valid(Solid(base)) if is_print else None
        unique_data.append((bm[0], bm[1], lp, valid) if bm is not None else (None, None, lp, valid))
    brep_bytes = BinTools.Write_s(comp, False, False, BinTools_FormatVersion.BinTools_FormatVersion_VERSION_4)
    return pickle.dumps((brep_bytes, unique_data, trees_meta), -1)


def _unpack_roots(blob: bytes) -> list[list[Compound]]:
    brep_bytes, unique_data, trees_meta = pickle.loads(blob)
    raw = TopoDS_Shape()
    BinTools.Read_s(raw, io.BytesIO(brep_bytes))
    base_shapes: list[TopoDS_Shape] = []
    it = TopoDS_Iterator(raw)
    while it.More():
        base_shapes.append(it.Value())
        it.Next()
    for base, (verts, tris, lp, valid) in zip(base_shapes, unique_data):
        ts = base.TShape()
        if verts is not None and ts not in analysis._BASE_MESH:
            analysis._BASE_MESH[ts] = (verts, tris, analysis._UNBUILT)
        if lp is not None and ts not in analysis._LOCAL_PROPS:
            analysis._LOCAL_PROPS[ts] = lp
        if valid is not None and ts not in analysis._IS_VALID:
            analysis._IS_VALID[ts] = valid

    def unpack_node(meta):
        if meta[0] == "C":
            _, label, kind, loc_vals, joints_meta, kids = meta
            node = Compound(label=label, children=[unpack_node(c) for c in kids])
            if loc_vals is not None:
                node.location = Location(_tuple_to_loc(loc_vals))
            if kind is not None:
                node.kind = kind
            for jmeta in joints_meta:
                if jmeta[0] == "rigid":
                    _, jname, jloc = jmeta
                    RigidJoint(jname, node, Location(_tuple_to_loc(jloc)))
                else:
                    _, jname, pos, direction, ref, ang_range = jmeta
                    RevoluteJoint(jname, node, axis=Axis(pos, direction), angle_reference=ref, angular_range=ang_range)
            return node
        _, label, kind, mat, stock, loc_vals, ori_val, idx = meta
        solid = Solid(base_shapes[idx].Oriented(TopAbs_Orientation(ori_val)).Located(_tuple_to_loc(loc_vals)))
        solid.label = label
        solid.kind = kind
        solid.mat = mat
        solid.color = Color(*core.MATERIALS[mat].rgb)
        solid.stock = stock
        return solid

    return [[unpack_node(meta) for meta in roots] for roots in trees_meta]


MEASURES = (analysis._MIN_WALL_CACHE, analysis._UNSUPPORTED_CACHE, analysis._COMMON)


def _numbered(roots_list) -> dict:
    """The shapes of a bundle by their order in it, which is the same in every run."""
    return {s: i for i, s in enumerate(dict.fromkeys(s.wrapped.TShape() for roots in roots_list for root in roots for s in core.leaves(root)))}


def _load_measures(path: Path, roots_list) -> None:
    """What `analysis.py` measured on these very shapes in an earlier run. The file is keyed on the sources of the geometry and on `analysis.py`."""
    if path.exists():
        shapes = list(_numbered(roots_list))
        for cache, stored in zip(MEASURES, pickle.loads(path.read_bytes()), strict=True):
            cache.update({(*(shapes[i] for i in who), *rest): value for (who, rest), value in stored.items()})


def _save_measures(path: Path, roots_list) -> None:
    number, out = _numbered(roots_list), []
    for cache, shapes in zip(MEASURES, (1, 1, 2), strict=True):  # a key starts with one shape, or with two
        out.append({(tuple(number[k] for k in key[:shapes]), key[shapes:]): v for key, v in cache.items() if all(k in number for k in key[:shapes])})
    known = pickle.loads(path.read_bytes()) if path.exists() else [{}] * len(out)
    if any(new.keys() - old.keys() for new, old in zip(out, known, strict=True)):
        part = path.with_suffix(f".{os.getpid()}.part")
        part.write_bytes(pickle.dumps([{**old, **new} for new, old in zip(out, known, strict=True)], -1))
        part.replace(path)


def _find_barrel(roots_list: list[list[Compound]]) -> Solid | None:
    for roots in roots_list:
        for root in roots:
            for s in core.leaves(root):
                if s.kind == "helical_barrel":
                    base = Solid(s.wrapped.Located(TopLoc_Location()))
                    base.label = s.label
                    base.kind = s.kind
                    base.mat = s.mat
                    base.color = Color(*core.MATERIALS[s.mat].rgb)
                    base.stock = s.stock
                    return base
    return None


@pytest.fixture(scope="session", autouse=True)
def build_once():
    barrel_tag = _source_digest(SRC_DIR / n for n in BARREL_SOURCES)
    geom_tag = _source_digest(p for p in SRC_DIR.glob("*.py") if p.name not in NON_GEOM_SOURCES)
    orig_barrel = mini_helical.barrel
    orig_gear = mini_helical.gear
    orig_parts = assembly._parts
    orig_build_feeder = feeder.build_feeder
    orig_laser_sheets, orig_birch = export.laser_sheets, export.birch

    def _barrel(_):
        return orig_barrel()

    def _gear(args):
        return orig_gear(*args)

    shared_barrel = once(_barrel, CACHE_DIR, barrel_tag)
    shared_gear = once(_gear, CACHE_DIR, barrel_tag)
    bundle_barrel: list[Solid | None] = [None]

    def get_barrel():
        if bundle_barrel[0] is not None:
            return bundle_barrel[0].moved(Location())
        return shared_barrel(None)

    low, high = PRESETS["desktop_2lvl"], PRESETS["desktop_3lvl"]
    bundle_path = CACHE_DIR / f"presets_bundle_{geom_tag}.pickle"
    measures_path = CACHE_DIR / f"measures_{geom_tag}_{_source_digest([SRC_DIR / 'analysis.py'])}.pickle"

    @lru_cache(maxsize=None)
    def load_bundle(_):
        if not _USE_BUILD_CACHE:
            roots = [list(orig_parts(low)), list(orig_parts(high))]
        else:
            blob = _cached_bytes(bundle_path, lambda: _pack_roots([list(orig_parts(low)), list(orig_parts(high))]))
            roots = _unpack_roots(blob)
            _load_measures(measures_path, roots)
        bundle_barrel[0] = _find_barrel(roots)
        return tuple(roots[0]), tuple(roots[1])

    @lru_cache(maxsize=None)
    def get_tree(name: str, cfg):
        if not _USE_BUILD_CACHE:
            return orig_parts(cfg) if name == "parts" else orig_build_feeder(cfg)
        key = sha256(repr(cfg).encode()).hexdigest()[:16]
        path = CACHE_DIR / f"{name}_{geom_tag}_{key}.pickle"
        if name == "parts":
            blob = _cached_bytes(path, lambda: _pack_roots([list(orig_parts(cfg))]))
            return tuple(_unpack_roots(blob)[0])
        blob = _cached_bytes(path, lambda: _pack_roots([[orig_build_feeder(cfg)]]))
        return _unpack_roots(blob)[0][0]

    def get_parts(cfg):
        if cfg == low:
            return load_bundle(None)[0]
        if cfg == high:
            return load_bundle(None)[1]
        return get_tree("parts", cfg)

    mini_helical.barrel = get_barrel
    mini_helical.gear = lambda teeth, backlash: shared_gear((teeth, backlash))
    assembly._parts = get_parts
    feeder.build_feeder = lambda cfg: get_tree("feeder", cfg)
    analysis.laser_sheets = export.laser_sheets = once(orig_laser_sheets, CACHE_DIR, geom_tag)
    export.birch = once(orig_birch, CACHE_DIR, geom_tag)
    yield
    if _USE_BUILD_CACHE and bundle_barrel[0] is not None:
        _save_measures(measures_path, load_bundle(None))
