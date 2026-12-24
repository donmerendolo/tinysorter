"""GLB, STEP, DXF and the self-contained HTML viewer."""

import base64
import json
import struct
from concurrent.futures import ProcessPoolExecutor
from importlib.resources import files
from pathlib import Path

from build123d import Compound, GeomType, Location, Shape, Unit, export_gltf
from build123d.exporters3d import _create_xde
from nanocct.DESTEP import DESTEP_Parameters
from nanocct.IFSelect import IFSelect_ReturnStatus
from nanocct.STEPCAFControl import STEPCAFControl_Writer

from .assembly import SUBASSEMBLIES, build_sorter, sub
from .bins import bottom_spec, export_bin_dxf, upper_spec
from .chute import hinge
from .core import MATERIALS, box, cyl, group, part
from .params import PRESETS, SorterConfig

TOLERANCE, ANGULAR = 0.25, 0.35
FIGURE_SPOT = Location((-150, 760, 0))
STEP_PER_MM = 16  # viewer vertices are 16-bit integers, 1/16 mm


def export_glb(sorter: Compound, path: Path) -> None:
    if not export_gltf(sorter, str(path), binary=True, linear_deflection=TOLERANCE,
                       angular_deflection=ANGULAR):
        raise RuntimeError(f"could not write {path.name}")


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


def human() -> Compound:
    """1.60 m tall figure used only as a scale reference."""
    parts = [cyl(48, 0, 780, 0, y) for y in (-75, 75)]
    parts += [box(-85, 85, -165, 165, 780, 1330)]
    parts += [cyl(38, 760, 1300, 0, y) for y in (-208, 208)]
    parts += [cyl(45, 1330, 1390), cyl(88, 1390, 1600)]
    return group("human_1600mm", [part(p, "human", "feeder") for p in parts])


def edge_segments(shape: Shape) -> list[tuple]:
    """Straight pieces of every B-rep edge, for crisp outlines."""
    out = []
    for edge in shape.edges():
        if edge.geom_type == GeomType.LINE:
            points = [edge @ 0, edge @ 1]
        else:
            n = max(12, min(600, int(edge.length / 6)))
            points = [edge @ (i / n) for i in range(n + 1)]
        out += [(a, b) for a, b in zip(points, points[1:])]
    return out


def _pack(solids) -> dict:
    """Merge solids into one quantised mesh with per-colour draw ranges."""
    by_material: dict[str, list] = {}
    for s in solids:
        by_material.setdefault(s.mat, []).append(s)
    vertices, triangles, lines, ranges = [], [], [], []
    for material, members in by_material.items():
        start = len(triangles)
        for s in members:
            points, faces = s.tessellate(TOLERANCE, ANGULAR)
            base = len(vertices)
            vertices += [(p.X, p.Y, p.Z) for p in points]
            triangles += [base + i for face in faces for i in face]
            for a, b in edge_segments(s):
                lines += [(a.X, a.Y, a.Z), (b.X, b.Y, b.Z)]
        ranges.append([start, len(triangles) - start, [round(c, 3) for c in MATERIALS[material].rgb]])

    def ints(points):
        flat = [round(v * STEP_PER_MM) for p in points for v in p]
        return base64.b64encode(struct.pack(f"<{len(flat)}h", *flat)).decode()

    return {"v": ints(vertices), "l": ints(lines), "ranges": ranges,
            "i": base64.b64encode(struct.pack(f"<{len(triangles)}I", *triangles)).decode()}


def viewer_scene(cfg: SorterConfig, meshes: list[dict]) -> dict:
    """The assembly tree with the drum at 0 deg and every flap closed.

    Nodes keep the labels and nesting of the CAD assembly. A node whose children are all
    solids becomes one mesh in its own frame, appended to `meshes`; identical meshes, such as
    the bins of a level, are stored once and placed by the matrix of each node."""
    index = {json.dumps(m): i for i, m in enumerate(meshes)}

    def mesh(solids) -> int:
        data = _pack(solids)
        i = index.setdefault(json.dumps(data), len(meshes))
        if i == len(meshes):
            meshes.append(data)
        return i

    def walk(node: Compound, parent: Location) -> dict:
        here = parent * node.location
        if any(c.children for c in node.children):
            return {"n": node.label, "c": [walk(c, here) for c in node.children]}
        t = here.wrapped.Transformation()
        matrix = [round(t.Value(r, c), 6) if r < 4 else float(c == 4)
                  for c in range(1, 5) for r in range(1, 5)]
        return {"n": node.label, "m": mesh(list(node.children)), "x": matrix}

    sorter = build_sorter(cfg)
    tree = [walk(sub(sorter, name), Location()) for name in SUBASSEMBLIES]
    by_name = {node["n"]: node for node in tree}
    by_name["drum"]["spin"] = 1
    for level in range(1, cfg.upper_levels + 1):
        flap = next(c for c in by_name["chute"]["c"] if c["n"] == f"flap_{level}")
        x, z = hinge(cfg, level)
        flap["flap"], flap["pivot"] = level, [x + cfg.chute_x, z]
    figure = human()
    figure.location = FIGURE_SPOT
    tree.append(walk(figure, Location()))
    return {"tree": tree, "flapAngle": cfg.flap_open_angle, "levels": cfg.upper_levels,
            "bottomIndex": cfg.bottom_index_deg}


def write_viewer(scenes: dict[str, dict], meshes: list[dict], path: Path) -> None:
    page = files("tinysorter_cad").joinpath("viewer.html").read_text(encoding="utf-8")
    for name, value in (("SCENES", scenes), ("MESHES", meshes)):
        page = page.replace(f"/*{name}*/null", json.dumps(value, separators=(",", ":")))
    path.write_text(page, encoding="utf-8")


def _build_variant(name: str, out: Path, step: bool) -> tuple[list[Path], dict, list[dict]]:
    cfg, meshes = PRESETS[name], []
    sorter = build_sorter(cfg)
    written = [out / f"tinysorter_{name}.glb"]
    export_glb(sorter, written[0])
    if step:
        written.append(out / f"tinysorter_{name}.step")
        export_step_file(sorter, written[1])
    return written, viewer_scene(cfg, meshes), meshes


def merge_scene(scene: dict, own: list[dict], shared: list[dict]) -> dict:
    """Point a scene built on its own at the shared mesh list, adding what is new."""
    known = {json.dumps(m): i for i, m in enumerate(shared)}
    where = []
    for m in own:
        i = known.setdefault(json.dumps(m), len(shared))
        if i == len(shared):
            shared.append(m)
        where.append(i)

    def fix(node):
        if "m" in node:
            node["m"] = where[node["m"]]
        for child in node.get("c", ()):
            fix(child)

    for node in scene["tree"]:
        fix(node)
    return scene


def build_all(out: Path, step: bool = False) -> list[Path]:
    """One process per variant, as they share nothing until the viewer page is written."""
    out.mkdir(parents=True, exist_ok=True)
    written, scenes, meshes = [], {}, []
    with ProcessPoolExecutor(max_workers=len(PRESETS)) as pool:
        jobs = {name: pool.submit(_build_variant, name, out, step) for name in PRESETS}
        cfg = PRESETS["c1_c4"]
        sheets = {out / "bin_45deg_3mm.dxf": upper_spec(cfg, 45),
                  out / f"bin_{cfg.bottom_bin_angle}deg_bottom_3mm.dxf": bottom_spec(cfg)}
        for path, spec in sheets.items():
            export_bin_dxf(cfg, spec, path)
        for name, job in jobs.items():
            paths, scene, own = job.result()
            written += paths
            scenes[name] = merge_scene(scene, own, meshes)
    write_viewer(scenes, meshes, out / "viewer.html")
    return [*written, *sheets, out / "viewer.html"]
