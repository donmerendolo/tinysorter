"""GLB, STEP, the laser sheets, the self-contained HTML viewer and the page that links them all, with the bill of materials of bom.py."""

import base64
import json
import multiprocessing
import re
import struct
from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import ProcessPoolExecutor
from copy import copy
from functools import lru_cache
from importlib.metadata import version
from importlib.resources import files
from itertools import groupby
from math import radians, tan
from os import fsdecode
from pathlib import Path

from build123d import Compound, Edge, Face, GeomType, Location, Plane, Shape, Solid, Unit, Vector
from build123d.exporters3d import _create_xde
from nanocct.BRepMesh import BRepMesh_IncrementalMesh
from nanocct.BRepTools import BRepTools
from nanocct.DESTEP import DESTEP_Parameters
from nanocct.IFSelect import IFSelect_ReturnStatus
from nanocct.Message import Message, Message_Gravity, Message_ProgressRange
from nanocct.NCollection import NCollection_IndexedDataMap
from nanocct.RWGltf import RWGltf_CafWriter
from nanocct.STEPCAFControl import STEPCAFControl_Writer
from nanocct.TCollection import TCollection_AsciiString
from nanocct.TopLoc import TopLoc_Location

from . import mini_helical as mini
from .assembly import build_sorter
from .bins import grow, pattern_sheet, write_dxf
from .chute import crank_pin, open_angle, servo_axis
from .core import MATERIALS, is_module, leaves, pieces
from .drum import rib_sketch, shelf_half
from .electronics import plate_sketch
from .feeder import calibration_coupon, kits, tilted_frame
from .frame import feeder_plate_sketches
from .panels import pack
from .params import PRESETS, VIEW_ANGLES, SorterConfig

TOLERANCE, ANGULAR = 0.25, 0.35
STEP_PER_MM = 16  # viewer vertices are 16-bit integers, 1/16 mm
VIEW_HALF_ANGLE = 14.0  # deg, of the camera of the viewer


def export_glb(sorter: Compound, path: Path) -> None:
    """Binary GLB via OCCT directly, meshing each unique solid TShape once in parallel instead of re-meshing every assembly node."""
    original_location = sorter.location
    unique, seen = [], set()
    for s in leaves(sorter):
        key = s.wrapped.TShape()
        if key not in seen:
            seen.add(key)
            unique.append(Solid(s.wrapped.Located(TopLoc_Location())))
    meshed = Compound(children=unique)
    sorter.location = Location((0, 0, 0), (1, 0, 0), -90) * original_location
    try:
        BRepMesh_IncrementalMesh(meshed.wrapped, TOLERANCE, False, ANGULAR, True)
        doc = _create_xde(sorter, Unit.MM, auto_naming=False)
        writer = RWGltf_CafWriter(theFile=TCollection_AsciiString(fsdecode(path)), theIsBinary=True)
        writer.SetParallel(True)
        writer.SetForcedUVExport(True)
        index_map = NCollection_IndexedDataMap[TCollection_AsciiString, TCollection_AsciiString]()
        messenger = Message.DefaultMessenger_s()
        for printer in messenger.Printers():
            printer.SetTraceLevel(Message_Gravity.Message_Fail)
        if not writer.Perform(doc, index_map, Message_ProgressRange()):
            raise RuntimeError(f"could not write {path.name}")
    finally:
        sorter.location = original_location
        BRepTools.Clean_s(meshed.wrapped)


def export_step_file(sorter: Compound, path: Path) -> None:
    """STEP AP242. build123d 0.15 can only write AP214, so the kernel writer is called here."""
    options = DESTEP_Parameters()
    options.WriteSchema = DESTEP_Parameters.WriteMode_StepSchema.WriteMode_StepSchema_AP242DIS
    writer = STEPCAFControl_Writer()
    writer.SetNameMode(True)
    writer.SetColorMode(True)
    document = _create_xde(sorter, Unit.MM, auto_naming=True)
    if not (writer.Transfer(document, options)
            and writer.Write(str(path)) == IFSelect_ReturnStatus.IFSelect_RetDone):
        raise RuntimeError(f"could not write {path.name}")


def birch(cfg: SorterConfig) -> list[tuple[str, float, Face]]:
    """Name, thickness and outline of every piece of plywood in the machine, as often as it is there."""
    out = [("shelf_half", cfg.ply, shelf_half(cfg, level)) for level in range(1, cfg.levels + 1) for _ in range(2)]
    out += [("shelf_rib", cfg.ply, rib_sketch(cfg))] * cfg.bin_count
    out += [(name, cfg.deck_ply, face) for name, face in feeder_plate_sketches(cfg).items()]
    out += [("electronics_plate", cfg.deck_ply, plate_sketch(cfg))]
    return out + [(name, t, face) for kit in kits(cfg).values() for name, t, _, face in kit.sketches()]


@lru_cache(maxsize=None)
def _grown_face(tshape, face: Face, amount: float) -> Face:
    return grow(face, amount)


@lru_cache(maxsize=None)
def _coupon_cached(t: float, ply: float, deck_ply: float, dry_fit: float, joint_fit: float) -> dict[str, Face]:
    cfg = SorterConfig(ply=ply, deck_ply=deck_ply, dry_fit=dry_fit, joint_fit=joint_fit)
    return calibration_coupon(cfg, t)


@lru_cache(maxsize=None)
def laser_sheets(cfg: SorterConfig) -> dict[str, tuple[list[Face], list[Edge]]]:
    """Every laser file by name, as outlines already grown by half the kerf, and fold lines. There is one file for each kind of bin,
    to be cut once for every bin; the birch is nested on beds of 400 x 300 mm."""
    out = {}
    for level in range(1, cfg.levels + 1):
        face, folds = pattern_sheet(cfg, level)
        out[face.label] = [face], folds

    def cut(name, face):
        grown = copy(_grown_face(face.wrapped.TShape(), face, cfg.kerf / 2))
        grown.label = name
        return grown

    pieces = birch(cfg)
    grown = {id(face): cut(name, face) for name, _, face in pieces}  # the ribs are one and the same face
    for t, some in groupby(sorted(pieces, key=lambda b: b[1]), key=lambda b: b[1]):
        for i, bed in enumerate(pack([grown[id(face)] for *_, face in some]), start=1):
            out[f"birch_{t:g}mm_{i}"] = bed, []
    for t in (cfg.ply, cfg.deck_ply):
        bed, = pack([cut(*item) for item in _coupon_cached(t, cfg.ply, cfg.deck_ply, cfg.dry_fit, cfg.joint_fit).items()])
        out[f"calibration_{t:g}mm"] = bed, []
    return out


def build_variant(name: str, out: Path, step: bool = False) -> list[Path]:
    """Files of one machine in a folder of its own: its bins have other heights than those of the other machine."""
    cfg, folder = PRESETS[name], out / name
    folder.mkdir(parents=True, exist_ok=True)
    sorter = build_sorter(cfg)
    written = [folder / f"tinysorter_{name}.glb"]
    export_glb(sorter, written[0])
    if step:
        written.append(folder / f"tinysorter_{name}.step")
        export_step_file(sorter, written[1])
    for sheet, (faces, folds) in laser_sheets(cfg).items():
        written.append(folder / f"{sheet}.dxf")
        write_dxf(faces, written[-1], folds)
    return written


# Viewer ------------------------------------------------------------------------------

def edge_segments(shape: Shape) -> list[tuple]:
    """Straight pieces of every B-rep edge, for crisp outlines."""
    out = []
    for edge in shape.edges():
        if edge.geom_type == GeomType.LINE:
            points = [edge @ 0, edge @ 1]
        else:
            n = max(12, min(600, int(edge.length / 6)))
            points = [edge @ (i / n) for i in range(n + 1)]
        out += zip(points, points[1:])
    return out


def _pack(solids) -> dict:
    """Merge solids into one quantised mesh with a draw range for each colour."""
    vertices, triangles, lines, ranges = [], [], [], []
    for material, members in groupby(sorted(solids, key=lambda s: s.mat), key=lambda s: s.mat):
        start = len(triangles)
        for s in members:
            points, faces = s.tessellate(TOLERANCE, ANGULAR)
            base = len(vertices)
            vertices += points
            triangles += [base + i for face in faces for i in face]
            lines += [p for pair in edge_segments(s) for p in pair]
        ranges.append([start, len(triangles) - start, [round(c, 3) for c in MATERIALS[material].rgb]])
    if len(vertices) > 65535:
        raise ValueError(f"{solids[0].label}: too many vertices for 16-bit indices")

    def ints(points):
        flat = [round(v * STEP_PER_MM) for p in points for v in p]
        return base64.b64encode(struct.pack(f"<{len(flat)}h", *flat)).decode()

    return {"v": ints(vertices), "l": ints(lines), "ranges": ranges,
            "i": base64.b64encode(struct.pack(f"<{len(triangles)}H", *triangles)).decode()}


def mesher(meshes: list[dict]) -> Callable[[list[Shape]], int]:
    """What gives the number of the mesh of some solids, appended to `meshes` if there is none like it. Copies of one solid share
    their kernel shape, so most are never meshed at all."""
    by_shape, by_data = {}, {}

    def mesh(solids) -> int:
        key = (solids[0].wrapped.TShape(), solids[0].mat) if len(solids) == 1 else None
        if key in by_shape:
            return by_shape[key]
        data = _pack(solids)
        i = by_data.setdefault(json.dumps(data), len(meshes))
        if i == len(meshes):
            meshes.append(data)
        if key:
            by_shape[key] = i
        return i

    return mesh


def _node(node: Compound, parent: Location, mesh, ids: Iterator[tuple[str, ...]]) -> dict:
    """A node of the page with the label and nesting of the CAD assembly. Every part is a leaf with a mesh in its own frame, placed by its
    matrix; a product of `MODULES`, which nobody takes apart, is one leaf in the frame of its first solid. `ids` has the rows of the bill of
    materials of each leaf, for `?focus=`."""
    if node.children and not is_module(node):
        here = parent * node.location
        return {"n": node.label, "c": [_node(c, here, mesh, ids) for c in node.children]}
    first, *rest = leaves(node)
    t, back = (parent * first.location).wrapped.Transformation(), first.location.inverse()
    matrix = [round(t.Value(r, c), 6) if r < 4 else float(c == 4) for c in range(1, 5) for r in range(1, 5)]
    return {"n": node.label, "m": mesh([first.located(Location()), *(s.moved(back) for s in rest)]), "x": matrix} | ({"b": rows} if (rows := list(next(ids, ()))) else {})


def viewer_scene(cfg: SorterConfig, mesh: Callable[[list[Shape]], int], ids: Iterable[tuple[str, ...]] = ()) -> dict:
    """`ids` are the rows of the bill of materials of each of `pieces`. The assembly tree with the drum at 0 deg and every flap closed, and how the page moves it: `spin` turns with the drum, `flap` turns
    about a `pivot` (x, z) or moves by a `shift` (x, z), and `helix` names an axis of the scene and its ratio."""
    sorter = build_sorter(cfg, 0.0)
    ids = iter(ids)
    tree = [_node(c, Location(), mesh, ids) for c in sorter.children]

    def find(*path):
        nodes = tree
        for name in path:
            node = next(n for n in nodes if n["n"] == name)
            nodes = node.get("c", ())
        return node

    find("drum")["spin"] = 1
    for level in range(1, cfg.levels):
        for path, pivot in (((f"flap_{level}",), cfg.hinge(level)), ((f"linkage_{level}", "horn"), servo_axis(cfg, level))):
            find("chute", *path).update(flap=level, pivot=pivot)
        # the pushrod stays parallel to itself and follows the pins
        (x0, z0), (x1, z1) = (crank_pin(cfg, level, turn) for turn in (0, open_angle(cfg)))
        find("chute", f"linkage_{level}", "pushrod").update(flap=level, shift=[x1 - x0, z1 - z0])

    axis = Plane(Location((cfg.chute_x, 0, cfg.feeder_plate_top)) * tilted_frame(cfg).location)
    pinion = axis.from_local_coords(Vector(-mini.AXES, 0, 0))
    screws = [n for n in find("feeder", "mini_helical", "roller_cradle", "fasteners")["c"] if n["n"].startswith(("m3_grub", "m3_nut"))
              and (Vector(*n["x"][12:15]) - pinion).cross(axis.z_dir).length < 12]
    if len(screws) != 2:
        raise RuntimeError(f"expected the grub screw of the pinion and its nut, found {[n['n'] for n in screws]}")
    find("feeder", "mini_helical", "helical_barrel")["helix"] = "barrel"
    for n in (find("feeder", "mini_helical", "roller_cradle", "drive_pinion"), *screws):
        n["helix"] = "pinion"

    box = sorter.bounding_box()
    return {"name": title(cfg), "tree": tree, "flapAngle": open_angle(cfg), "flaps": cfg.levels - 1,
            "snaps": [cfg.index_deg(level) for level in range(1, cfg.levels + 1)],
            "helix": {"barrel": [*axis.origin, *axis.z_dir, 1], "pinion": [*pinion, *axis.z_dir, -mini.TEETH / mini.PINION]},
            # as far off that the diagonal of the machine just fits, from wherever one looks
            "center": [round(v, 1) for v in box.center()], "dist": round(box.diagonal / 2 / tan(radians(VIEW_HALF_ANGLE)))}


def title(cfg: SorterConfig) -> str:
    return f"{cfg.levels} levels · {cfg.bin_count} bins"


def merge_scene(scene: dict, own: list[dict], shared: list[dict]) -> dict:
    """Point a scene built on its own at the shared mesh list, adding what is new."""
    known = {json.dumps(m): i for i, m in enumerate(shared)}
    where = []
    for m in own:
        where.append(known.setdefault(json.dumps(m), len(shared)))
        if where[-1] == len(shared):
            shared.append(m)

    def fix(node):
        if "m" in node:
            node["m"] = where[node["m"]]
        for c in node.get("c", ()):
            fix(c)

    for node in scene["tree"]:
        fix(node)
    return scene


def write_page(name: str, marks: dict[str, str], path: Path) -> Path:
    page = files("tinysorter_cad").joinpath(name).read_text(encoding="utf-8")
    for mark, text in marks.items():
        if mark not in page:
            raise ValueError(f"{name} has no {mark}")
        page = page.replace(mark, text)
    path.write_text(page, encoding="utf-8", newline="\n")
    return path


def build_viewer(scenes: dict[str, dict], meshes: list[dict], out: Path) -> Path:
    """The page with all of its data in it."""
    data = {"SCENES": scenes, "MESHES": meshes, "VIEWS": VIEW_ANGLES, "HALF_ANGLE": VIEW_HALF_ANGLE}
    return write_page("viewer.html", {"<!--VERSION-->": version("tinysorter-cad")}
                 | {f"/*{name}*/null": json.dumps(value, separators=(",", ":")) for name, value in data.items()}, out / "viewer.html")


def _sheet_notes(cfg: SorterConfig) -> dict[str, str]:
    """What the page says about each laser file: the bins come first there, in the order of their levels."""
    out = {}
    for i, (name, (faces, _)) in enumerate(laser_sheets(cfg).items()):
        size = Compound(children=[copy(f) for f in faces]).bounding_box().size
        stock = f"corrugated cardboard up to {cfg.cardboard:g} mm" if i < cfg.levels else f"{name.split('_')[1].removesuffix('mm')} mm birch plywood"
        out[f"{name}.dxf"] = f"{size.X:.0f} × {size.Y:.0f} mm, {stock} · cut {cfg.bin_counts[i] if i < cfg.levels else 1}×"
    return out


def build_index(written: dict[str, list[Path]], notes: dict[str, dict[str, str]], out: Path) -> Path:
    """The page that links the viewer and every file of both machines."""
    kinds = {".glb": "3D model for any glTF viewer", ".step": "3D model for CAD, STEP AP242"}
    rows = []
    for name, paths in written.items():
        rows += [f"  <h2>{title(PRESETS[name])} <small>{name}</small></h2>", "  <ul>"]
        rows += [f'    <li><a href="{p.relative_to(out).as_posix()}" download>{p.name}</a><span>{notes[name].get(p.name) or kinds[p.suffix]}</span></li>' for p in paths]
        rows.append("  </ul>")
    bins = " or ".join(str(PRESETS[name].bin_count) for name in written)
    return write_page("index.html", {"<!--VERSION-->": version("tinysorter-cad"), "<!--BINS-->": bins, "<!--FILES-->": "\n".join(rows)}, out / "index.html")


def _build_job(name: str, out: Path, step: bool) -> tuple[list[Path], dict[str, str], tuple[dict, dict], dict, list[dict]]:
    from .bom import NEAR, page_data, row_ids  # here, because it needs this module
    cfg, meshes = PRESETS[name], []
    written, sorter = build_variant(name, out, step), build_sorter(cfg, 0.0)
    # what the model does not have marks the parts that it belongs to. All of this comes first: posing the machine again empties `sorter`
    near = [tuple(key for key, (kinds, _) in NEAR.items() if re.fullmatch(kinds, p.kind)) for p in pieces(sorter)]
    ids = row_ids(cfg, sorter)
    page = page_data(name, ids)
    scene = viewer_scene(cfg, mesher(meshes), [a + b for a, b in zip(ids, near, strict=True)])
    return written, _sheet_notes(cfg), page, scene | {"near": {key: remark for key, (_, remark) in NEAR.items()}}, meshes


def build_all(out: Path, step: bool = False) -> list[Path]:
    """One process for each machine, as they share nothing until the pages are written."""
    from .bom import write_bom
    written, notes, pages, scenes, meshes = {}, {}, {}, {}, []
    with ProcessPoolExecutor(max_workers=len(PRESETS), mp_context=multiprocessing.get_context("spawn")) as pool:
        for name, job in {name: pool.submit(_build_job, name, out, step) for name in PRESETS}.items():
            written[name], notes[name], pages[name], scene, own = job.result()
            scenes[name] = merge_scene(scene, own, meshes)
    return [*(p for paths in written.values() for p in paths), build_viewer(scenes, meshes, out), *write_bom(pages, out), build_index(written, notes, out)]
