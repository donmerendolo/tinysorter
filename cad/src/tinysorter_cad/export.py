"""GLB, STEP, DXF and the self-contained HTML viewer."""

import base64
import json
import multiprocessing
import struct
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from importlib.metadata import version
from importlib.resources import files
from pathlib import Path

from build123d import Axis, Compound, Face, GeomType, Location, Plane, Pos, Shape, Unit, export_gltf
from build123d.exporters3d import _create_xde
from nanocct.DESTEP import DESTEP_Parameters
from nanocct.IFSelect import IFSelect_ReturnStatus
from nanocct.STEPCAFControl import STEPCAFControl_Writer

from .assembly import SUBASSEMBLIES, build_sorter, electronics_alone, sub
from .bins import bottom_spec, flat_sheet, grow, nest, upper_spec, write_dxf
from .chute import chute_panels, crank_pin, hinge, hood_panels, servo_axis
from .core import MATERIALS, box, cyl, group, is_module, leaves, part, pieces
from .drum import (
    assembly_gauges, deck_sides, deck_sketch, hub_ring_sketches, locator_rings, rib_sketch,
)
from .electronics import electronics_sheets, psu_cradle
from .feeder import calibration_coupon, feeder_sheets
from .frame import bearing_shim_sketch, caster_plate_sketch, electronics_plate_sketch, motor_shim_sketch
from .panels import pack
from .params import ELECTRONICS_CONFIGS, FEEDERS, PRESETS, SorterConfig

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


@lru_cache(maxsize=8)
def laser_sheets(cfg: SorterConfig) -> dict[str, list[Face]]:
    """Every laser-cut sheet by file name, outlines already grown by half the kerf."""
    def panels(*names_and_sketches, width):
        return nest(cfg, names_and_sketches, width)

    def named(source):
        return [(p.name, p.sketch) for p in source]

    def mouth(source):  # its small panels only fit beside and above the cheeks if some lie down
        faces = [grow(p.sketch, cfg.kerf / 2) for p in source]
        for p, face in zip(source, faces):
            face.label = p.name
        sheet, = pack(faces)
        return sheet

    # Turn the ring segments so that they lie along the sheet; half a set fits on one
    half = -cfg.bottom_bin_angle * cfg.locator_bins / 2
    rings = [(n, s.rotate(Axis.Z, half)) for n, s in locator_rings(cfg).items()
             for _ in range(180 // (cfg.bottom_bin_angle * cfg.locator_bins))]
    ribs = [("deck_rib", rib_sketch(cfg))] * deck_sides(cfg)
    deck = deck_sketch(cfg).rotate(Axis.Z, 180 / deck_sides(cfg))  # flat sides along the sheet
    # Three walls of 96 x 396 mm do not fit one bed, so the upper outer wall goes with the cuff
    upper = [p for p in chute_panels(cfg) if p.name.startswith("chute_upper_side")]
    lower = [p for p in chute_panels(cfg) if p not in upper]
    # The small rings stacked beside the ledge: nested upright on 298 mm, then laid along the bed
    hub_rings = [f.moved(Location((0, 298, 0), (0, 0, -90)))
                 for f in panels(*hub_ring_sketches(cfg).items(), width=298)]
    return {
        "bin_45deg_3mm": flat_sheet(cfg, upper_spec(cfg, 45)),
        f"bin_{cfg.bottom_bin_angle}deg_bottom_3mm": flat_sheet(cfg, bottom_spec(cfg)),
        "chute_upper_3mm": panels(*named(upper), width=398),
        "chute_lower_3mm": panels(*named(lower), width=398),
        "hood_3mm": mouth(hood_panels(cfg)),
        "hood_top_3mm": mouth(hood_panels(cfg, True)),
        "bottom_deck_locators_3mm": panels(*rings, width=398),
        "bottom_deck_6mm": panels(("bottom_deck", deck), width=610),
        "deck_ribs_6mm": panels(*ribs, width=398),
        "hub_rings_3mm": hub_rings,
        "hub_assembly_gauge_3mm": panels(*assembly_gauges(cfg).items(), ("motor_shim", motor_shim_sketch()),
                                         *[("bearing_shim", bearing_shim_sketch())] * 2, width=398),
        "caster_plates_6mm": panels(*[("caster_plate", caster_plate_sketch())] * 8, *((k, s) for k, _, _, s in psu_cradle(cfg).sketches()), width=398),
        "electronics_plate_6mm": panels(("electronics_plate", electronics_plate_sketch()), width=398),
        **electronics_sheets(cfg),
        **feeder_sheets(cfg),
        "calibration_3mm": panels(*calibration_coupon(cfg, cfg.ply).items(), width=98),
        "calibration_6mm": panels(*calibration_coupon(cfg, cfg.deck_ply).items(), width=98),
    }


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

    if len(vertices) > 65535:
        raise ValueError(f"{solids[0].label}: too many vertices for 16-bit indices")

    def ints(points):
        flat = [round(v * STEP_PER_MM) for p in points for v in p]
        return base64.b64encode(struct.pack(f"<{len(flat)}h", *flat)).decode()

    return {"v": ints(vertices), "l": ints(lines), "ranges": ranges,
            "i": base64.b64encode(struct.pack(f"<{len(triangles)}H", *triangles)).decode()}


def _walker(meshes: list[dict], rows: Iterator[tuple[str, ...]]):
    """What turns a CAD node into a node of the page. Nodes keep the labels and nesting of the CAD assembly. Every part is a leaf with its own mesh,
    in its own frame and appended to `meshes`; only the products in `MODULES`, which nobody
    takes apart, are one leaf made of several solids, in the frame of the first. Identical meshes, such as the panels of equal
    bins or screws of one length, are stored once and placed by the matrix of each node. `b` of a leaf are its rows in the bill
    of materials, for `?focus=`, taken from `rows`: one entry for each of `pieces`."""
    index = {json.dumps(m): i for i, m in enumerate(meshes)}

    def mesh(solids) -> int:
        data = _pack(solids)
        i = index.setdefault(json.dumps(data), len(meshes))
        if i == len(meshes):
            meshes.append(data)
        return i

    def walk(node: Compound, parent: Location) -> dict:
        if node.children and not is_module(node) and node.label != "human_1600mm":
            here = parent * node.location
            return {"n": node.label, "c": [walk(c, here) for c in node.children]}
        first, *rest = leaves(node)
        t, back = (parent * first.location).wrapped.Transformation(), first.location.inverse()
        matrix = [round(t.Value(r, c), 6) if r < 4 else float(c == 4)
                  for c in range(1, 5) for r in range(1, 5)]
        ids = next(rows, ())
        return {"n": node.label, "m": mesh([first.located(Location()), *(s.moved(back) for s in rest)]), "x": matrix} | ({"b": list(ids)} if ids else {})

    return walk


def viewer_scene(cfg: SorterConfig, meshes: list[dict]) -> dict:
    """The assembly tree with the drum at 0 deg, to be turned by the page, and every flap closed. The electronics are not in
    it: the page adds one of `viewer_electronics`. A loose tool marks the part that it is used on."""
    from .bom import row_ids  # here, because they need `laser_sheets`
    from .thumbs import LOOSE
    sorter = build_sorter(cfg.with_(electronics="none"), 0.0)
    walk = _walker(meshes, iter(row_ids(cfg, sorter)))
    tree = [walk(sub(sorter, name), Location()) for name in SUBASSEMBLIES if name != "electronics"]
    by_name = {node["n"]: node for node in tree}
    by_name["drum"]["spin"] = 1
    for level in range(1, cfg.upper_levels + 1):
        nodes = {c["n"]: c for c in by_name["chute"]["c"]}
        linkage = {c["n"]: c for c in nodes[f"linkage_{level}"]["c"]}
        for node, (x, z) in ((nodes[f"flap_{level}"], hinge(cfg, level)),
                             (linkage["horn"], servo_axis(cfg, level))):
            node["flap"], node["pivot"] = level, [x + cfg.chute_x, z]
        # the pushrod stays level and follows the pins
        (x0, z0), (x1, z1) = (crank_pin(cfg, a) for a in (0, cfg.flap_open_angle))
        linkage["pushrod"]["flap"], linkage["pushrod"]["shift"] = level, [x1 - x0, z1 - z0]
    helix: dict[str, list[float]] = {}
    if cfg.feeder == "stave_helical":
        from . import short_helical as sh
        feeder_node = sub(sorter, "feeder")
        world = feeder_node.location * sh.place(cfg)
        cart_plane = Plane(world * sh.tube_frame(cfg).location)
        pinion_o = (world * Pos(sh.pinion_origin(cfg))).position
        axis_v = cart_plane.z_dir
        axis = [round(v, 6) for v in axis_v]
        helix = {
            "cart": [round(cart_plane.origin.X, 4), round(cart_plane.origin.Y, 4), round(cart_plane.origin.Z, 4), *axis, 1.0],
            "pinion": [round(pinion_o.X, 4), round(pinion_o.Y, 4), round(pinion_o.Z, 4), *axis, -sh.TEETH / sh.PINION],
        }
        stave_cad = next(c for c in feeder_node.children if c.label == "stave_helical")
        cradle_cad = next(c for c in stave_cad.children if c.label == "roller_cradle")
        fast_cad = next(c for c in cradle_cad.children if c.label == "fasteners")
        acc = feeder_node.location * stave_cad.location * cradle_cad.location * fast_cad.location
        nut_hits = [
            c.label for c in fast_cad.children
            if (c.label == "m3_nut" or c.label.startswith("m3_nut_"))
            and ((acc * Pos(c.center())).position - pinion_o).cross(axis_v).length < 12.0
        ]
        if len(nut_hits) != 1:
            raise RuntimeError(f"expected 1 pinion m3_nut, found {nut_hits}")
        stave_tree = next(c for c in by_name["feeder"]["c"] if c["n"] == "stave_helical")
        kit_nodes = {c["n"]: c for c in stave_tree["c"]}
        kit_nodes["helical_cartridge"]["helix"] = "cart"
        cradle_nodes = {c["n"]: c for c in kit_nodes["roller_cradle"]["c"]}
        cradle_nodes["drive_pinion"]["helix"] = "pinion"
        fast_nodes = {c["n"]: c for c in cradle_nodes["fasteners"]["c"]}
        fast_nodes["m3_grub_8"]["helix"] = "pinion"
        fast_nodes[nut_hits[0]]["helix"] = "pinion"
    figure = human()
    figure.location = FIGURE_SPOT
    tree.append(walk(figure, Location()))
    scene = {"name": FEEDERS[cfg.feeder], "tree": tree, "flapAngle": cfg.flap_open_angle, "levels": cfg.upper_levels,
             "upperIndex": cfg.upper_index_deg, "bottomIndex": cfg.bottom_index_deg,
             "tools": {k: v for k, v in LOOSE.items() if k in laser_sheets(cfg)}}
    if helix:
        scene["helix"] = helix
    return scene


def viewer_electronics(meshes: list[dict]) -> dict[str, dict]:
    """The tree of every choice of electronics. They stand in the same place under either feeder."""
    from .bom import own_row
    nodes = {name: electronics_alone(name) for name in ELECTRONICS_CONFIGS}
    walk = _walker(meshes, (own_row(p) for node in nodes.values() if node for p in pieces(node)))
    return {name: {"name": ELECTRONICS_CONFIGS[name], "tree": [walk(node, Location())] if node else []} for name, node in nodes.items()}


def write_viewer(scenes: dict[str, dict], meshes: list[dict], path: Path, electronics: dict[str, dict] | None = None) -> None:
    """The page with its data. Sub-assemblies that several machines share are written once."""
    page = files("tinysorter_cad").joinpath("viewer.html").read_text(encoding="utf-8")
    trees: dict[str, int] = {}
    scenes, electronics = ({name: scene | {"tree": [trees.setdefault(json.dumps(n, separators=(",", ":")), len(trees))
                                                    for n in scene["tree"]]} for name, scene in some.items()}
                           for some in (scenes, electronics or {}))
    page = page.replace("<!--VERSION-->", version("tinysorter-cad"))
    for name, value in (("SCENES", scenes), ("ELECTRONICS", electronics), ("TREES", [json.loads(t) for t in trees]), ("MESHES", meshes)):
        page = page.replace(f"/*{name}*/null", json.dumps(value, separators=(",", ":")))
    path.write_text(page, encoding="utf-8")


def _build_variant(name: str, out: Path, step: bool) -> tuple[list[Path], dict, list[dict], tuple]:
    from .bom import page_data  # here, because it needs `laser_sheets`
    cfg, meshes = PRESETS[name], []
    sorter = build_sorter(cfg)
    written = [out / f"tinysorter_{name}.glb"]
    export_glb(sorter, written[0])
    if step:
        written.append(out / f"tinysorter_{name}.step")
        export_step_file(sorter, written[1])
    return written, viewer_scene(cfg, meshes), meshes, page_data(name)


def _build_electronics() -> tuple[dict, list[dict]]:
    meshes: list[dict] = []
    return viewer_electronics(meshes), meshes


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


def all_laser_sheets() -> dict[str, list[Face]]:
    """Every laser-cut sheet across all presets (shared machine sheets and preset feeder sheets) and all choices of electronics."""
    sheets = {name: faces for cfg in PRESETS.values() for name, faces in laser_sheets(cfg).items()}
    return sheets | {name: faces for choice in ELECTRONICS_CONFIGS for name, faces in electronics_sheets(SorterConfig(electronics=choice)).items()}


def build_all(out: Path, step: bool = False) -> list[Path]:
    """One process per variant, as they share nothing until the pages are written. Each does everything
    for its machine, because building the solids and nesting the sheets takes longest."""
    from .bom import CONFIGS, page_data, write_bom  # here, because it needs `laser_sheets`
    out.mkdir(parents=True, exist_ok=True)
    written, scenes, meshes, pages = [], {}, [], {}
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        jobs = {name: pool.submit(_build_variant, name, out, step) for name in PRESETS}
        choices = pool.submit(_build_electronics)
        others = {name: pool.submit(page_data, name) for name in CONFIGS if name not in PRESETS}
        sheets = {out / f"{name}.dxf": faces for name, faces in all_laser_sheets().items()}
        for path, faces in sheets.items():
            write_dxf(faces, path)
        for name, job in jobs.items():
            paths, scene, own, pages[name] = job.result()
            written += paths
            scenes[name] = merge_scene(scene, own, meshes)
        electronics, own = choices.result()
        electronics = {name: merge_scene(scene, own, meshes) for name, scene in electronics.items()}
        pages |= {name: job.result() for name, job in others.items()}
    write_viewer(scenes, meshes, out / "viewer.html", electronics)
    return [*written, *sheets, out / "viewer.html", *write_bom(pages, out)]
