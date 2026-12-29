"""GLB, STEP, the self-contained HTML viewer and the page that links them all."""

import base64
import json
import multiprocessing
import struct
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from importlib.metadata import version
from importlib.resources import files
from math import radians, tan
from os import fsdecode
from pathlib import Path

from build123d import Axis, Compound, GeomType, Location, Plane, Shape, Solid, Unit, Vector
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
from .analysis import envelope
from .assembly import build_sorter
from .chute import open_angle
from .core import MATERIALS, leaves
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


def build_variant(name: str, out: Path, step: bool = False) -> list[Path]:
    """Files of one machine, in a folder of its own."""
    cfg, folder = PRESETS[name], out / name
    folder.mkdir(parents=True, exist_ok=True)
    sorter = build_sorter(cfg)
    written = [folder / f"tinysorter_{name}.glb"]
    export_glb(sorter, written[0])
    if step:
        written.append(folder / f"tinysorter_{name}.step")
        export_step_file(sorter, written[1])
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


def _pack(solid: Shape) -> dict:
    """One quantised mesh, with the draw ranges [start, count, rgb, alpha] of its material."""
    points, faces = solid.tessellate(TOLERANCE, ANGULAR)
    triangles, lines = [i for face in faces for i in face], [p for pair in edge_segments(solid) for p in pair]
    if len(points) > 65535:
        raise ValueError(f"{solid.label}: too many vertices for 16-bit indices")

    def ints(some):
        flat = [round(v * STEP_PER_MM) for p in some for v in p]
        return base64.b64encode(struct.pack(f"<{len(flat)}h", *flat)).decode()

    material = MATERIALS[solid.mat]
    return {"v": ints(points), "l": ints(lines), "ranges": [[0, len(triangles), [round(c, 3) for c in material.rgb], material.alpha]],
            "i": base64.b64encode(struct.pack(f"<{len(triangles)}H", *triangles)).decode()}


def mesher(meshes: list[dict]) -> Callable[[Shape], int]:
    """What gives the number of the mesh of a solid, appended to `meshes` if there is none like it. Copies of one solid share
    their kernel shape, so most are never meshed at all."""
    by_shape, by_data = {}, {}

    def mesh(solid) -> int:
        key = solid.wrapped.TShape(), solid.mat
        if key not in by_shape:
            data = _pack(solid)
            by_shape[key] = by_data.setdefault(json.dumps(data), len(meshes))
            if by_shape[key] == len(meshes):
                meshes.append(data)
        return by_shape[key]

    return mesh


def _node(node: Shape, parent: Location, mesh) -> dict:
    """A node of the page with the label and nesting of the CAD assembly. Every solid is a leaf with a mesh in its own frame, placed by its matrix."""
    if node.children:
        here = parent * node.location
        return {"n": node.label, "c": [_node(c, here, mesh) for c in node.children]}
    t = (parent * node.location).wrapped.Transformation()
    matrix = [round(t.Value(r, c), 6) if r < 4 else float(c == 4) for c in range(1, 5) for r in range(1, 5)]
    return {"n": node.label, "m": mesh(node.located(Location())), "x": matrix}


def viewer_scene(cfg: SorterConfig, mesh: Callable[[Shape], int]) -> dict:
    """The assembly tree with the drum at 0 deg and every flap closed, and how the page moves it: `spin` turns with the drum, `flap` turns
    by its own `turn` about a `pivot` and the `flapAxis`, and `helix` names an axis of the scene and its ratio."""
    sorter = build_sorter(cfg, 0.0)
    tree = [_node(c, Location(), mesh) for c in sorter.children]

    def find(*path):
        nodes = tree
        for name in path:
            node = next(n for n in nodes if n["n"] == name)
            nodes = node.get("c", ())
        return node

    find("drum")["spin"] = 1
    for level in range(1, cfg.levels):
        x, z = cfg.hinge(level)
        find("chute", f"flap_{level}").update(flap=level, turn=open_angle(cfg, level), pivot=[*cfg.from_chute(x, 0.0), z])
    axis = Plane(Location((0, 0, cfg.feeder_plate_top)) * mini.tilted_frame(cfg).location)
    find("feeder", "mini_helical", "helical_barrel")["helix"] = "barrel"
    find("feeder", "mini_helical", "drive_pinion")["helix"] = "pinion"

    box = envelope(sorter)  # keep-outs may stand out of the first view
    return {"name": title(cfg), "tree": tree, "flapAxis": [*Axis.Y.direction.rotate(Axis.Z, cfg.chute_angle)], "flaps": cfg.levels - 1,
            "snaps": [cfg.index_deg(level) for level in range(1, cfg.levels + 1)],
            "helix": {"barrel": [*axis.origin, *axis.z_dir, 1], "pinion": [*axis.from_local_coords(Vector(-mini.AXES, 0, 0)), *axis.z_dir, -mini.TEETH / mini.PINION]},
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


def build_index(written: dict[str, list[Path]], out: Path) -> Path:
    """The page that links the viewer and the files of both machines."""
    kinds = {".glb": "3D model for any glTF viewer, with keep-outs and flow probes as nodes of their own", ".step": "3D model for CAD, STEP AP242"}
    rows = []
    for name, paths in written.items():
        rows += [f"  <h2>{title(PRESETS[name])} <small>{name}</small></h2>", "  <ul>"]
        rows += [f'    <li><a href="{p.relative_to(out).as_posix()}" download>{p.name}</a><span>{kinds[p.suffix]}</span></li>' for p in paths]
        rows.append("  </ul>")
    bins = " or ".join(str(PRESETS[name].bin_count) for name in written)
    return write_page("index.html", {"<!--VERSION-->": version("tinysorter-cad"), "<!--BINS-->": bins, "<!--FILES-->": "\n".join(rows)}, out / "index.html")


def _build_job(name: str, out: Path, step: bool) -> tuple[list[Path], dict, list[dict]]:
    meshes = []
    return build_variant(name, out, step), viewer_scene(PRESETS[name], mesher(meshes)), meshes


def build_all(out: Path, step: bool = False) -> list[Path]:
    """One process for each machine, as they share nothing until the pages are written."""
    written, scenes, meshes = {}, {}, []
    with ProcessPoolExecutor(max_workers=len(PRESETS), mp_context=multiprocessing.get_context("spawn")) as pool:
        for name, job in {name: pool.submit(_build_job, name, out, step) for name in PRESETS}.items():
            written[name], scene, own = job.result()
            scenes[name] = merge_scene(scene, own, meshes)
    return [*(p for paths in written.values() for p in paths), build_viewer(scenes, meshes, out), build_index(written, out)]
