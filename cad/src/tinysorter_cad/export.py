"""GLB, STEP, DXF and the self-contained HTML viewer."""

import base64
import json
import struct
from importlib.resources import files
from pathlib import Path

from build123d import Compound, GeomType, Location, Shape, Unit, export_gltf
from build123d.exporters3d import _create_xde
from nanocct.DESTEP import DESTEP_Parameters
from nanocct.IFSelect import IFSelect_ReturnStatus
from nanocct.STEPCAFControl import STEPCAFControl_Writer

from .assembly import SUBASSEMBLIES, build_sorter, sub
from .bins import export_bin_dxf
from .chute import hinge
from .core import MATERIALS, box, cyl, group, leaves, part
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


def viewer_scene(cfg: SorterConfig) -> dict:
    """Groups in world coordinates with the drum at 0 deg and every flap closed."""
    sorter = build_sorter(cfg)
    groups = []
    for name in SUBASSEMBLIES:
        node = sub(sorter, name)
        if name == "chute":
            body = [s for c in node.children if c.label == "chute_body"
                    for s in leaves(c, node.location)]
            groups.append({"part": name, **_pack(body)})
            for level in range(1, cfg.upper_levels + 1):
                x, z = hinge(cfg, level)
                flap = next(c for c in node.children if c.label == f"flap_{level}")
                groups.append({"part": name, "flap": level, "pivot": [x + cfg.chute_x, z],
                               **_pack(leaves(flap, node.location))})
        elif name == "drum":
            for child in node.children:
                kind = "bins" if child.label != "shaft_rotor" else "drum"
                hubs = [s for c in child.children if c.label == "hub"
                        for s in leaves(c, node.location * child.location)]
                if kind == "drum":
                    groups.append({"part": "drum", "spin": 1,
                                   **_pack(leaves(child, node.location))})
                    continue
                if hubs:
                    groups.append({"part": "drum", "spin": 1, **_pack(hubs)})
                solids = [s for c in child.children if c.label != "hub"
                          for s in leaves(c, node.location * child.location)]
                groups.append({"part": "bins", "spin": 1, **_pack(solids)})
        else:
            groups.append({"part": name, **_pack(leaves(node))})
    figure = [s.moved(FIGURE_SPOT) for s in leaves(human())]
    groups.append({"part": "human", **_pack(figure)})
    return {"groups": groups, "flapAngle": cfg.flap_open_angle, "levels": cfg.upper_levels}


def write_viewer(scenes: dict[str, dict], path: Path) -> None:
    page = files("tinysorter_cad").joinpath("viewer.html").read_text(encoding="utf-8")
    data = json.dumps(scenes, separators=(",", ":"))
    path.write_text(page.replace("/*SCENES*/null", data), encoding="utf-8")


def build_all(out: Path, step: bool = False) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    written, scenes = [], {}
    for name, cfg in PRESETS.items():
        sorter = build_sorter(cfg)
        export_glb(sorter, out / f"tinysorter_{name}.glb")
        written.append(out / f"tinysorter_{name}.glb")
        if step:
            export_step_file(sorter, out / f"tinysorter_{name}.step")
            written.append(out / f"tinysorter_{name}.step")
        scenes[name] = viewer_scene(cfg)
    export_bin_dxf(PRESETS["c1_c4"], out / "bin_45deg_3mm.dxf")
    write_viewer(scenes, out / "viewer.html")
    return [*written, out / "bin_45deg_3mm.dxf", out / "viewer.html"]
