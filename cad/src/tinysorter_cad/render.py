"""PNG review sheets, rendered off-screen with VTK and annotated in true millimetres."""

import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from math import cos, radians, sin
from pathlib import Path

import matplotlib
import numpy as np
import pyvista as pv
from build123d import Axis, Location, Plane, Pos, Rot, Solid, Vector, extrude
from PIL import Image, ImageDraw, ImageFont

from . import short_helical as flat
from .analysis import (
    PRINT_ORIENTATION, ball_path_bottom, ball_path_discharge, ball_path_upper, bin_load, bin_on_a_table, c1_on_the_bolts, channel_travel,
    collar_min_wall, hook_ring_ligament, hopper_litres, hub_print_mass, loading_height, stream_to_divider,
)
from .assembly import build_sorter, sub
from .bins import bin_solids, payload, upper_spec
from .channels import channel_center, laser_stands
from .chute import hinge, hood_roof, hood_throat, joint_z
from .core import MATERIALS, box, child, cyl, leaves, part
from .drum import assembly_gauges, bearing_z, deck_sides, hub, magnet_top
from .export import edge_segments, laser_sheets
from .feeder import KEYS_AT, drill_template, plate_bolts
from .frame import SCREW_SIDE, beside, bracket_z, tensioner_axis
from .params import FEEDERS, GRID_ORIGIN_DEG, PRESETS, SorterConfig, polar

INK, ACCENT, PAPER = (29, 39, 51), (176, 42, 28), (255, 255, 255)


def font(size):
    # DejaVu ships with matplotlib, a pyvista dependency, and has the symbols we need
    return ImageFont.truetype(Path(matplotlib.get_data_path()) / "fonts/ttf/DejaVuSans.ttf", size)


@dataclass(frozen=True)
class View:
    """Parallel projection: looks at `center` from azimuth/elevation, `height` mm tall."""

    center: tuple[float, float, float]
    azimuth: float
    elevation: float
    height: float
    size: tuple[int, int] = (1200, 1000)

    @property
    def axes(self):
        a, e = radians(self.azimuth), radians(self.elevation)
        back = np.array([cos(e) * cos(a), cos(e) * sin(a), sin(e)])
        right = np.array([-sin(a), cos(a), 0.0])
        return right, np.cross(back, right), back

    def pixel(self, point) -> tuple[float, float]:
        right, up, _ = self.axes
        d, k = np.array(tuple(point)) - np.array(self.center), self.size[1] / self.height
        return self.size[0] / 2 + float(d @ right) * k, self.size[1] / 2 - float(d @ up) * k


def _mesh(solids):
    by_material = {}
    for s in solids:
        by_material.setdefault(s.mat, []).append(s)
    for material, members in by_material.items():
        points, faces, lines_p = [], [], []
        for s in members:
            vs, ts = s.tessellate(0.15, 0.12)
            base = len(points)
            points += [tuple(v) for v in vs]
            faces += [(3, base + a, base + b, base + c) for a, b, c in ts]
            lines_p += [tuple(p) for seg in edge_segments(s) for p in seg]
        lines = pv.PolyData(np.array(lines_p), lines=np.array(
            [(2, i, i + 1) for i in range(0, len(lines_p), 2)]).ravel())
        yield material, pv.PolyData(np.array(points), np.array(faces).ravel()), lines


def shoot(solids, views: list[View], faded=()) -> list[Image.Image]:
    """Render the same solids from several views; `faded` solids are drawn translucent."""
    plotter = pv.Plotter(off_screen=True, window_size=views[0].size)
    plotter.set_background("white")
    plotter.enable_anti_aliasing("ssaa")
    for group, opacity in ((solids, 1.0), (faded, 0.16)):
        for material, mesh, lines in _mesh(group):
            plotter.add_mesh(mesh, color=MATERIALS[material].rgb, opacity=opacity, ambient=0.35,
                             diffuse=0.7, specular=0.05, smooth_shading=False)
            if opacity == 1.0:
                plotter.add_mesh(lines, color=(0.10, 0.13, 0.17), line_width=1.6, lighting=False)
    images = []
    for view in views:
        right, up, back = view.axes
        center = np.array(view.center)
        plotter.camera.parallel_projection = True
        plotter.camera.position = center + back * 4000
        plotter.camera.focal_point = center
        plotter.camera.up = up
        plotter.camera.parallel_scale = view.height / 2
        plotter.renderer.ResetCameraClippingRange()
        plotter.render()  # screenshot() alone reuses the previous frame
        images.append(Image.fromarray(plotter.screenshot(None, return_img=True)).convert("RGB"))
    plotter.close()
    return images


# Annotation --------------------------------------------------------------

def _label(draw, xy, text, size=24, fill=INK, anchor="mm"):
    bounds = draw.textbbox(xy, text, font=font(size), anchor=anchor)
    draw.rectangle([bounds[0] - 5, bounds[1] - 3, bounds[2] + 5, bounds[3] + 3], fill=PAPER)
    draw.text(xy, text, font=font(size), fill=fill, anchor=anchor)


def dimension(image, view, a, b, text, shift=(0, 0)):
    """Dimension line between two points, moved by `shift` pixels off the part."""
    draw = ImageDraw.Draw(image)
    pa, pb = np.array(view.pixel(a)), np.array(view.pixel(b))
    qa, qb = pa + shift, pb + shift
    for p, q in ((pa, qa), (pb, qb)):
        draw.line([*p, *q], fill=ACCENT, width=1)
    draw.line([*qa, *qb], fill=ACCENT, width=3)
    d = (qb - qa) / max(np.linalg.norm(qb - qa), 1)
    n = np.array([-d[1], d[0]])
    for q, s in ((qa, 1), (qb, -1)):
        draw.polygon([tuple(q), tuple(q + s * 13 * d + 5 * n), tuple(q + s * 13 * d - 5 * n)],
                     fill=ACCENT)
    _label(draw, tuple((qa + qb) / 2), text, fill=ACCENT)


def callout(image, view, point, text, at):
    """Text at pixel position `at` with a leader to a 3D point."""
    draw = ImageDraw.Draw(image)
    p = view.pixel(point)
    draw.line([*at, *p], fill=INK, width=2)
    draw.ellipse([p[0] - 5, p[1] - 5, p[0] + 5, p[1] + 5], fill=ACCENT)
    _label(draw, at, text, 22)


def sheet(title, tiles, path: Path):
    """Two tiles per row; tiles are (caption, image)."""
    w, h = tiles[0][1].size
    rows = -(-len(tiles) // 2)
    page = Image.new("RGB", (2 * w + 60, rows * (h + 50) + 90), PAPER)
    draw = ImageDraw.Draw(page)
    draw.text((30, 24), title, font=font(40), fill=INK)
    for i, (caption, image) in enumerate(tiles):
        x, y = 20 + (i % 2) * (w + 20), 90 + (i // 2) * (h + 50)
        page.paste(image, (x, y + 40))
        draw.text((x + 10, y + 2), caption, font=font(28), fill=INK)
        draw.rectangle([x, y + 40, x + w, y + 40 + h], outline=(205, 212, 219), width=2)
    page.save(path)
    return path


def balls(path, diameter, count):
    """A few positions of a test ball along its path, first and last included."""
    picks = [path[round(i * (len(path) - 1) / (count - 1))] for i in range(count)]
    return [part(Solid.make_sphere(diameter / 2).moved(Location(p)), "ball", "ball") for p in picks]


# Sheets ------------------------------------------------------------------

def overview(name: str, path: Path) -> Path:
    cfg = PRESETS[name]
    helical = laser_stands(cfg)
    level = cfg.upper_levels
    sorter = build_sorter(cfg, open_flap=level)
    solids = list(leaves(sorter))
    bb = sorter.bounding_box()
    cx, cz, tall = (bb.min.X + bb.max.X) / 2, bb.max.Z / 2, max(bb.max.Z, 1100) * 1.28
    views = [View((cx, 0, cz), -118 if helical else -52, 26, tall * 1.08),
             View((cx, 0, cz), -90, 0, tall),
             View((cx, 0, cz), 0, 0, tall), View((cx, 0, cz), -90, 90, tall)]
    iso, front, side, top = shoot(solids, views)
    mouth, half = loading_height(sorter), cfg.frame_half + cfg.ext / 2
    v = views[1]
    left = bb.min.X
    dimension(front, v, (left, 0, 0), (left, 0, mouth),
              f"{mouth:.0f} cartridge seat" if helical else f"{mouth:.0f} loading", (-125, 0))
    dimension(front, v, (half + 22, 0, 0), (half + 22, 0, cfg.feeder_plate_top),
              f"{cfg.feeder_plate_top:.0f} plate", (100, 0))
    dimension(front, v, (left, 0, 0), (bb.max.X, 0, 0), f"{bb.size.X:.0f} overall", (0, 75))
    r = cfg.bottom_ring_outer_radius
    dimension(front, v, (-r, 0, 0), (r, 0, 0), f"\u00d8{2 * r:.0f} bottom ring", (0, 34))
    v = views[2]
    dimension(side, v, (0, -half, 0), (0, half, 0), f"{2 * half:.0f} frame", (0, 45))
    dimension(side, v, (0, -half, 0), (0, -half, cfg.level_z(1) + cfg.bin_side_height),
              f"{cfg.level_z(1) + cfg.bin_side_height:.0f} top of bins", (-110, 0))
    v = views[3]
    dimension(top, v, (left, bb.min.Y, 0), (bb.max.X, bb.min.Y, 0), f"{bb.size.X:.0f}", (0, 50))
    dimension(top, v, (bb.max.X, bb.min.Y, 0), (bb.max.X, bb.max.Y, 0), f"{bb.size.Y:.0f}",
              (60, 0))
    tiles = [(f"Isometric, flap {level} open", iso),
             ("Front (from \u2212Y): drum left, chute right", front),
             ("Side (from +X): chute side", side), ("Top", top)]
    if helical:
        tiles += _cartridge_tiles(cfg, sorter)
    return sheet(f"tinysorter {level}+1, {cfg.bin_count} bins, {FEEDERS[name]} feeder  (mm)", tiles, path)


def _kit_place(cfg: SorterConfig, plate: bool = True) -> Location:
    """Frame of the feeder in the machine, or on the feeder plate: the axis of C2, turned with the cartridge."""
    c2 = channel_center(cfg, "C2")
    turn = cfg.tube_heading if laser_stands(cfg) else 0
    x, z = (cfg.chute_x, cfg.feeder_plate_top) if plate else (0, 0)
    return Location((x + c2.X, c2.Y, z), (0, 0, turn))


def _at(cfg: SorterConfig, x, y, z):
    """Machine position of a point given in tube coordinates."""
    return tuple((_kit_place(cfg) * flat.tube_frame(cfg).location * Pos(x, y, z)).position)


def _mesh_tile(cfg: SorterConfig, solids, height: float, middle, size=(1200, 1000)):
    """Cut square to the axis through the teeth, seen along the tube from its mouth."""
    zc = flat.HOOP_Z + 2
    slab = _kit_place(cfg) * flat.tube_frame(cfg).location * box(-400, 400, -400, 400, -100, zc)
    v = View(_at(cfg, *middle, zc), cfg.tube_heading, cfg.tube_tilt, height, size)
    return shoot(_cut(solids, slab), [v])[0], v, zc


def _printed_tile(cfg: SorterConfig, size=(1200, 1000)):
    """Both printed parts of the feeder as they lie on the bed of the printer."""
    shown, x = [part(box(-117.5, 117.5, -117.5, 117.5, -2, 0), "bed", "feeder")], 0
    for kind, spot, turn in (("discharge_guide", (-5, 25), 0), ("drive_pinion", (45, -65), 0)):
        solid = next(s for s in kit_parts(cfg) if s.kind == kind).moved(_kit_place(cfg, plate=False).inverse())
        laid = Plane(solid.center(), z_dir=PRINT_ORIENTATION[kind]).to_local_coords(solid)
        bb = laid.bounding_box()
        shown.append(part(Pos(spot[0] - bb.center().X, spot[1] - bb.center().Y, -bb.min.Z) * laid, kind, solid.mat))
    v = View((0, 0, 12), -62, 24, 190, size)
    image = shoot(shown, [v])[0]
    callout(image, v, tuple(shown[1].bounding_box().center() - Vector(0, 10, 12)), "discharge_guide: wall flat on the bed,\nno face over 45\u00b0", (size[0] * 0.27, size[1] * 0.13))
    callout(image, v, tuple(shown[2].bounding_box().center() + Vector(0, 0, 5)), "drive_pinion: teeth down,\nevery step above is smaller", (size[0] * 0.72, size[1] * 0.9))
    return image


def kit_parts(cfg: SorterConfig) -> list:
    return flat.short_helical(cfg).parts()


def _cartridge_tiles(cfg: SorterConfig, sorter):
    """The cartridge on its rollers, taken off, over C2, on a table, and as the flat sheets that it is made of."""
    feeder, staves = sub(sorter, "feeder"), cfg.feeder != "short_rolled_helical"
    unit = child(feeder, cfg.feeder)
    here = feeder.location * unit.location
    tube_parts, cradle, guide = (list(leaves(child(unit, n), here))
                                 for n in ("helical_cartridge", "roller_cradle", "discharge_guide"))
    plate = [s for s in leaves(sub(sorter, "frame")) if s.label == "feeder_plate"]
    where = _kit_place(cfg)

    def at(x, y, z):
        return _at(cfg, x, y, z)

    def beside(x, y, z):  # the same in the frame of C2
        return tuple((where * Pos(x, y, z)).position)

    a, away = radians(flat.CONTACT), flat.HOOP + flat.ROLLER
    end, v, zc = _mesh_tile(cfg, tube_parts + cradle, 330, (-30, 0))
    callout(end, v, at(-away * cos(a), -away * sin(a), zc), "pinion on the NEMA 17,\ncarries and turns", (980, 900))
    callout(end, v, at(-away * cos(a), away * sin(a), zc), "birch core, rubber ring, 608", (250, 930))
    callout(end, v, at(*polar(flat.HOOP - 2, 170 - 90), zc), f"{flat.TEETH} teeth, module {flat.MODULE}, in the birch hoop", (300, 60))
    if staves:
        callout(end, v, at(*polar(flat.FACE_IN + 1.5, 0), zc), "8 flat staves, 3 mm birch", (600, 170))
        callout(end, v, at(*polar(72, 180), zc), "straight baffles, each laps over\nthe next one like a shingle", (600, 540))
    else:
        callout(end, v, at(*polar(flat.BORE - 6, flat.COMBS[1]), zc), "comb: 3 mm birch", (780, 170))
        callout(end, v, at(*polar(flat.BORE + 0.5, 80), zc), "1 mm clear sheet", (170, 330))
        callout(end, v, at(*polar(flat.FLIGHT_IN + 14, 180), zc), "1 mm PP flight", (560, 620))

    up = Location((0, 0, 150))
    v = View(at(-60, 0, 150)[:2] + (cfg.feeder_plate_top + 235,), cfg.tube_heading + 90, 14, 640)
    off = shoot([s.moved(up) for s in tube_parts] + cradle + guide + plate, [v])[0]
    lifted = [Vector(*at(*p)) + Vector(0, 0, 150) for p in ((-88, 0, flat.LENGTH), (0, 0, 0), (flat.FLANGE, 0, flat.HOOP_Z + 8))]
    callout(off, v, tuple(lifted[0]), "mouth: fill and exit end", (200, 420))
    callout(off, v, tuple(lifted[1]), "flat closed end:\nstands on a table", (1040, 330))
    callout(off, v, tuple(lifted[2]), "flange: leans on\nroller and pinion", (330, 90))
    callout(off, v, at(-150, 45, flat.HIGH_YOKE[0]), "two yokes, two stringers", (900, 930))

    # from the loading side, camera ring of C2 hidden
    names = ("c2", "c3", "c2_stand", "c3_stand")
    near = tube_parts + cradle + guide + plate + [s for n in names for s in leaves(child(feeder, n), feeder.location)]
    v1 = View(beside(-70, -20, 245), cfg.tube_heading + 50, 34, 330)
    g = shoot([s for s in near if s.label not in ("C2_camera_ring", "C2_camera_mast")], [v1])[0]
    callout(g, v1, beside(-40, -56, 270), "guide: one flat wall on the exit side", (330, 90))
    callout(g, v1, beside(-60, 40, 178), "all of C2 stays open below", (330, 930))

    # looking down with the tube cut open along its axis
    path = ball_path_discharge(cfg, 80)
    v2 = View(beside(-45, 0, 200), cfg.tube_heading - 90, 90, 330)
    low = _cut([s for s in near if "camera" not in s.label and s.kind != "flight"], where * box(-600, 300, -400, 400, 0, 300))
    b = shoot([*low, *_ball_row(cfg, path)], [v2])[0]
    callout(b, v2, tuple(path[-1]), f"\u00d880 ball lands {channel_travel(cfg)['C2']}\u00b0 before the exit", (330, 90))
    out = channel_center(cfg, "C3") - channel_center(cfg, "C2")
    p = feeder.location * Pos(*(channel_center(cfg, "C2") + out.normalized() * 118))
    callout(b, v2, tuple(p.position), "exit to C3", (960, 930))

    # upright on a table, sieve on the open mouth
    upright = [s.moved((where * flat.tube_frame(cfg).location).inverse()) for s in tube_parts]
    sieve = part(Pos(0, 0, flat.LENGTH) * extrude(flat.table_sieve(), amount=flat.THIN), "table_sieve", "ply_front")
    v4 = View((0, 0, 140), 40, 30, 400)
    t = shoot([*upright, sieve, part(box(-170, 170, -170, 170, -8, 0), "table", "feeder")], [v4])[0]
    callout(t, v4, (60, 60, flat.LENGTH + 3), "table sieve: lets 79 mm through", (900, 90))
    callout(t, v4, (flat.HOOP * 0.7, flat.HOOP * 0.7, 3), "stands on the closed end", (260, 930))

    stands = [s for n in ("c2_stand", "c3_stand") for s in leaves(child(feeder, n), feeder.location)]
    clips = [s for s in near if s.kind.endswith("_adapter")]
    middle = feeder.location * Pos(*((channel_center(cfg, "C2") + channel_center(cfg, "C3")) * 0.5))
    v3 = View((middle.position.X, middle.position.Y, cfg.feeder_plate_top + 75), 60, 28, 430)
    s = shoot(stands + clips + plate, [v3])[0]
    for n, drop, text, spot in (("C2", 60, "C2: 160 mm seat", (950, 90)), ("C3", 30, "C3: 80 mm seat", (250, 90))):
        callout(s, v3, tuple((feeder.location * Pos(*channel_center(cfg, n)) * Pos(0, 0, -drop)).position), text, spot)
    drawn = ((f"{cfg.feeder}_1_3mm", "DXF, staves, baffles and risers"), (f"{cfg.feeder}_1_6mm", "DXF, 6 mm birch")) if staves else (
        ("short_rolled_helical_3mm", "DXF, the combs and flange"), ("short_rolled_helical_1_pp_1mm", "DXF, two of three flights, 1 mm PP"))
    return [("Section through the teeth: gravity on a pinion and three idlers", end),
            ("Cartridge lifted straight off, no fastener or belt", off),
            ("Discharge guide, camera of C2 hidden", g),
            ("From above, cut open: the ball starts on the far side of C2", b),
            ("Filled on a table, through the loose sieve", t),
            ("Birch stands of C2 and C3 with the six V2 adapters", s),
            *(_sheet_tile(cfg, file, title, (400, 300)) for file, title in drawn)]


def _ball_row(cfg: SorterConfig, path) -> list:
    """The test ball each time it passes the lowest line of the tube, and where it lands."""
    back, picks = _kit_place(cfg).inverse(), [path[-1]]
    for p in reversed(path):
        q = (back * Pos(*p)).position
        if (p - picks[-1]).length > 84 and abs(q.Y) < 14 and flat.tube_frame(cfg).to_local_coords(q).X < 0:
            picks.append(p)
    return [part(Solid.make_sphere(40).moved(Location(p)), "ball", "ball") for p in picks]


TILE = (800, 740)


def _upright(cfg: SorterConfig) -> list:
    """The cartridge alone, standing on its closed end: the axis of the tube is z."""
    solids, screws = flat.short_helical(cfg).units()["helical_cartridge"]
    back = (_kit_place(cfg, plate=False) * flat.tube_frame(cfg).location).inverse()
    return [s.moved(back) for s in (*solids, *screws)]


def _rear_tile(cfg: SorterConfig):
    """The closed end from behind; that of B with its cap taken off."""
    v = View((0, 0, 0), -60, -38, 330, TILE)
    parts, fixed = _upright(cfg), cfg.feeder == "short_stave_fixed"
    if fixed:
        image = shoot(parts, [v])[0]
        callout(image, v, (*polar(flat.FACE_IN + 1.5, 270 + 10), 0), "16 tabs of 8 staves\nin closed slots", (170, 660))
        k = flat.SCREWED[0]
        callout(image, v, (*polar(flat.FACE_IN + 1.5, 270 - 45 * k), 0), "4 flush M3 screws", (150, 90))
        callout(image, v, (0, 0, 0), "cartridge_end:\none closed 6 mm board", (590, 60))
        return image
    def off(s):  # the cap and the four screws that hold it
        return s.kind == "cartridge_back_cap" or s.kind == "m3_csk_16"
    image = shoot([s.moved(Pos(0, 0, -95)) if off(s) else s for s in parts], [v])[0]
    callout(image, v, (*polar(60, 250), -98), "cartridge_back_cap, 3 mm:\nfour flush M3 screws", (210, 690))
    callout(image, v, (*polar(100, 300), 0), "cartridge_rear_hoop", (640, 560))
    return image


def _lock_tile(cfg: SorterConfig):
    """Notches of the staves, with the flange turned back and lifted off over them."""
    z = flat.HOOP_Z
    v = View((62, 62, z + 26), 45, 34, 125, TILE)
    keep = [s for s in _upright(cfg) if s.kind in ("cartridge_stave", "cartridge_gear_hoop")]
    flange = next(s for s in _upright(cfg) if s.kind == "cartridge_flange")
    image = shoot([*keep, flange.moved(Pos(0, 0, 42) * Rot(0, 0, 180 / flat.SIDES))], [v])[0]
    callout(image, v, (*polar((flat.FACE_IN + 1.5) / flat.COS, 22.5), z + 7.5), "notch in the edge\nof every stave", (150, 650))
    callout(image, v, (*polar(100, 40), z + 6), "geared hoop, octagonal bore", (560, 690))
    callout(image, v, (*polar(flat.TOOTH, 48), z + 51), "flange: slides down over the flats, turns\n22.5\u00b0 into the notches, then four M3", (400, 60))
    return image


def _shingle_tile(cfg: SorterConfig):
    """One corner of the barrel from the inside: what a piece on its way to the mouth slides over."""
    j, s = 5, flat.shingles(cfg)
    turn = 270 - 360 / flat.SIDES * (j + 0.5)
    z = s.middle(j) + s.climb / 2
    v = View((*polar(80, turn), z - 4), turn + 180 + 28, 32, 84, TILE)
    keep = Location((0, 0, 0), (0, 0, turn)) * box(48, 130, -70, 70, z - 60, z + 45)
    image = shoot(_cut([p for p in _upright(cfg) if p.kind in ("cartridge_stave", "cartridge_baffle", "baffle_riser")], keep), [v])[0]
    crest = (flat.FACE_IN - flat.FIN) / flat.COS
    callout(image, v, (*polar(crest + 1, turn), z - flat.FIN * flat.SIN / flat.COS * s.climb / 2 / flat.HALF + 1.5),
            f"steps down {flat.LAP_STEP} mm at the crest,\n{s.step:.0f} mm at the wall, never up", (400, 60))
    callout(image, v, (*polar(crest + 14, turn), z - 9), "baffle_riser closes\nthe wedge under the lap", (600, 690))
    return image


def _compare_tiles(name: str) -> dict[str, Image.Image]:
    """One machine from the front; for a cartridge also a lengthwise section with the test ball and the feeder
    as a whole, and what tells its barrel apart."""
    cfg = PRESETS[name]
    sorter = build_sorter(cfg)
    bb, mouth = sorter.bounding_box(), loading_height(sorter)
    v = View((0, 0, 560), -90, 0, 1340, (800, 1000))
    front = shoot(list(leaves(sorter)), [v])[0]
    dimension(front, v, (-343, 0, 0), (-343, 0, mouth), f"{mouth:.0f}", (-50, 0))
    dimension(front, v, (343, 0, 0), (343, 0, cfg.feeder_plate_top), f"{cfg.feeder_plate_top:.0f}", (50, 0))
    dimension(front, v, (bb.min.X, 0, 0), (bb.max.X, 0, 0), f"{bb.size.X:.0f}", (0, 45))
    out = {"front": front}
    if name == "c1_c4":
        return out

    feeder, where = sub(sorter, "feeder"), _kit_place(cfg)
    own = list(leaves(child(feeder, name), feeder.location))
    c2 = [s for n in ("c2", "c2_stand") for s in leaves(child(feeder, n), feeder.location)]
    plate = [s for s in leaves(sub(sorter, "frame")) if s.label == "feeder_plate"]
    v = View(tuple((where * Pos(-190, 0, 200)).position), cfg.tube_heading - 105, 24, 520, TILE)
    out["whole"] = shoot(own + [s for s in c2 if "camera" not in s.label], [v])[0]

    # Cut lengthwise through the middle, with a ball of 80 mm on its way into C2
    v = View(tuple((where * Pos(-150, 0, 205)).position), cfg.tube_heading - 90, 0, 450, TILE)
    cut = _cut([s for s in own if s.kind != "flight"] + c2 + plate, where * box(-600, 200, 0, 300, -20, 420))
    out["section"] = shoot([*cut, *(s for s in own if s.kind == "flight"), *_ball_row(cfg, ball_path_discharge(cfg, 80))], [v])[0]
    if name == "short_rolled_helical":
        return out
    out["rear"] = _rear_tile(cfg)
    if name == "short_stave_removable":
        return out | {"lock": _lock_tile(cfg), "shingle": _shingle_tile(cfg)}
    a, away = radians(flat.CONTACT), flat.HOOP + flat.ROLLER
    parts = [s for s in own if s.kind != "discharge_guide"]
    mesh, v, zc = _mesh_tile(cfg, parts, 78, (-away * cos(a) + 12, -away * sin(a) + 6), TILE)
    callout(mesh, v, _at(cfg, -away * cos(a), -away * sin(a), zc), f"printed pinion,\n{flat.PINION} teeth, on the motor shaft", (570, 660))
    p = polar(flat.HOOP - 5, 180 + flat.CONTACT + 9)
    callout(mesh, v, _at(cfg, *p, zc), f"6 mm birch hoop, {flat.TEETH} teeth", (250, 60))
    return out | {"mesh": mesh, "prints": _printed_tile(cfg, TILE)}


def compare_sheet(tiles: dict[str, dict[str, Image.Image]], path: Path) -> Path:
    """Four machines at one scale above; below, the insides of the cartridges, both closed ends, the lock and the
    laps of the stave barrels, and the drive and prints that all cartridges share."""
    (w, h), (cw, ch), gap = tiles["c1_c4"]["front"].size, TILE, 20
    page = Image.new("RGB", (4 * (w + gap) + gap, 150 + h + 3 * (ch + 60)), PAPER)
    draw = ImageDraw.Draw(page)
    draw.text((30, 22), "Four bulk feeders on the same 2+1 machine: loading height at the left, feeder plate at the right  (mm)",
              font=font(36), fill=INK)
    a, b, rolled = (tiles[n] for n in ("short_stave_fixed", "short_stave_removable", "short_rolled_helical"))
    rows = [
        [(m["front"], f"{FEEDERS[n]}: {hopper_litres(PRESETS[n]):.1f} L") for n, m in tiles.items()],
        [(a["section"], "A cut lengthwise, \u00d880 ball"), (b["section"], "B cut lengthwise, \u00d880 ball"),
         (rolled["section"], "Rolled barrel cut lengthwise, \u00d880 ball"), (a["mesh"], "Hoop and pinion in mesh, cut square")],
        [(a["rear"], "A from behind: fixed closed end"), (b["rear"], "B from behind: cap taken off"),
         (b["lock"], "A and B: notched staves, flange lifted off"), (b["shingle"], "A and B: a lap of the baffles, from inside")],
        [(a["whole"], "A over C2, camera hidden"), (b["whole"], "B over C2, camera hidden"),
         (rolled["whole"], "Rolled helix over C2, camera hidden"), (a["prints"], "The two prints of A, B and rolled, no support")]]
    y = 90
    for row in rows:
        for i, (image, caption) in enumerate(row):
            x = gap + i * (w + gap)
            draw.text((x + 8, y), caption, font=font(27), fill=INK)
            page.paste(image, (x, y + 40))
            draw.rectangle([x, y + 40, x + image.width, y + 40 + image.height], outline=(205, 212, 219), width=2)
        y += 55 + row[0][0].height
    page.save(path)
    return path


def detail_feeder(path: Path) -> Path:
    """What lies on the feeder plate: the drill template, the removable sub-plate, the room for V2's C1, the stands."""
    cfg = PRESETS["short_stave_removable"]
    sorter = build_sorter(cfg)
    feeder, z = sub(sorter, "feeder"), cfg.feeder_plate_top
    plate = [s for s in leaves(sub(sorter, "frame")) if s.label == "feeder_plate"]

    def on_plate(x, y, h=0.0):  # from the centre of the chute opening
        return cfg.chute_x + x, y, z + h

    lay, t = Pos(*on_plate(0, 0)), drill_template(cfg)
    template = [part(lay * extrude(t[f"drill_template_{n}"], amount=cfg.ply), n, "ply_front") for n in ("left", "right")]
    template += [part(lay * extrude(plane * t[f"drill_template_key_{n}"], amount=cfg.ply / 2, both=True), n, "print_flap")
                 for n, plane in (("x", Plane.XZ.offset(KEYS_AT)), ("x", Plane.XZ.offset(-KEYS_AT)), ("y", Plane.YZ))]
    holes = [(x - cfg.chute_x, y) for x, y, _ in plate_bolts(cfg)]
    v = View(on_plate(-135, -20), -90, 90, 490)
    a = shoot(plate + template, [v])[0]
    for i, text, at in ((0, "4 pilot holes of the sub-plate, M5", (430, 930)), (4, "3 pilot holes of C2", (170, 700)), (8, "3 pilot holes of C3", (190, 90))):
        callout(a, v, on_plate(*holes[i], 3), text, at)
    callout(a, v, on_plate(0, 0, 14), "three keys centre and square\nit in the chute opening", (990, 330))
    v = View(on_plate(-55, -20, 5), -60, 30, 270)
    b = shoot(plate + [s.moved(Pos(0, 0, 45)) if s.label in ("x", "y") else s for s in template], [v])[0]
    callout(b, v, on_plate(40, KEYS_AT, 52), "three halved keys drop through\nthe template into the opening", (860, 90))
    callout(b, v, on_plate(-145, -50, 3), "two dovetails join the halves", (330, 930))

    unit = child(feeder, cfg.feeder)
    here = feeder.location * unit.location
    foot = list(leaves(child(unit, "feeder_subplate"), here))
    rest = [s.moved(Pos(0, 0, 70)) for s in foot if s.kind != "m5_nut"]
    stands = [s for n in ("c2_stand", "c3_stand") for s in leaves(child(feeder, n), feeder.location)]
    cradle = [s.moved(Pos(0, 0, 70)) for s in leaves(child(unit, "roller_cradle"), here)]
    v = View(on_plate(-90, -120, 110), -50, 26, 480)
    c = shoot(plate + stands + rest + cradle, [v])[0]
    x, y = flat.SUBPLATE_BOLTS[2]
    callout(c, v, on_plate(x, y, 76), "feeder_subplate, 6 mm:\nfour M5 bolts free the feeder", (850, 930))
    callout(c, v, on_plate(x, y), "holes 180 \u00d7 130 mm apart", (240, 930))

    # V2's C1 in plan over the same four bolts
    cx, cy = c1_on_the_bolts(cfg)["centre_x_y_mm"]
    cx -= cfg.chute_x
    v = View(on_plate(-100, -40), -90, 90, 700)
    round_c1 = [s for n in ("c2", "c3", "c4") for s in leaves(child(feeder, n), feeder.location)]
    d = shoot(plate + round_c1 + foot, [v])[0]
    draw = ImageDraw.Draw(d)
    for r, colour in ((120, ACCENT), (100, (20, 96, 107))):
        draw.line([v.pixel(on_plate(*(np.array(polar(r, q)) + (cx, cy)))) for q in range(0, 361, 5)], fill=colour, width=4)
    callout(d, v, on_plate(cx, cy + 120), "body of C1, r 120", (1000, 330))
    callout(d, v, on_plate(cx - 100, cy), "circle of its legs, r 100", (250, 930))

    middle = feeder.location * Pos(*((channel_center(cfg, "C2") + channel_center(cfg, "C3")) * 0.5))
    v = View((middle.position.X, middle.position.Y, z + 75), 60, 28, 430)
    clips = [s for n in ("c2", "c3") for s in leaves(child(feeder, n), feeder.location) if s.kind.endswith("_adapter")]
    e = shoot(stands + clips + plate, [v])[0]
    callout(e, v, tuple((feeder.location * Pos(*channel_center(cfg, "C2")) * Pos(0, 0, -60)).position), "crossed 6 mm birch panels", (900, 90))
    return sheet("On the feeder plate: drill template, sub-plate, stands and the room for V2's C1  (mm)", [
        ("Drill template on the feeder plate, from above", a), ("How the template finds the chute opening", b),
        ("The bulk feeder comes off with its sub-plate", c), ("V2's C1 in plan, seated on C2: which plate room it takes", d),
        ("Stands of C2 and C3", e),
        _sheet_tile(cfg, "drill_template_3mm", "DXF, a tool, cut once", (400, 300)),
        _sheet_tile(cfg, "feeder_stands_6mm", "DXF, both stands", (400, 300)),
        _sheet_tile(cfg, "feeder_subplate_6mm", "DXF, sub-plate", (400, 300))], path)


def _cut(solids, keep):
    """Real B-rep section: keep only what lies inside the box `keep`."""
    out = []
    for s in solids:
        for piece in s.intersect(keep):
            if piece.volume > 0.5:
                out.append(part(piece, s.label, s.mat))
    return out


def _sheet_tile(cfg, name, title, bed):
    """Flat DXF outlines inside a grey frame of the raw sheet."""
    faces, (width, height) = laser_sheets(cfg)[name], bed
    view = View((width / 2, height / 2, 0), -90, 90, max(1.06 * height, 0.88 * width))
    image = Image.new("RGB", view.size, PAPER)
    draw = ImageDraw.Draw(image)
    draw.rectangle([*view.pixel((0, height, 0)), *view.pixel((width, 0, 0))],
                   outline=(190, 198, 206), width=2)
    for face in faces:
        for wire in face.wires():
            for p, q in edge_segments(wire):
                draw.line([*view.pixel(p), *view.pixel(q)], fill=ACCENT, width=2)
    for face in faces:
        bb = face.bounding_box()
        label = face.label.replace("hood_", "").replace("chute_", "")
        size = 22 if bb.size.X * view.size[1] / view.height > 13 * len(label) else 14
        middle = bb.center() - Vector(0, 22 if label.startswith("hub_") else 0)  # clear of bore and holes
        draw.text(view.pixel(middle), label, font=font(size), fill=INK, anchor="mm")
    return f"{title}, kerf {cfg.kerf} mm, grey frame {width} \u00d7 {height}", image


def detail_bin(path: Path) -> Path:
    cfg: SorterConfig = PRESETS["c1_c4"]
    spec = upper_spec(cfg, 45)
    solids = bin_solids(cfg, spec)
    sorter = build_sorter(cfg, 0.0)  # shaft square to the view
    front, side = cfg.bin_front_height, cfg.bin_side_height
    ring = side - cfg.hook_arm_height - cfg.hook_lift_play
    shaft = next(s for s in leaves(sub(sorter, "drum")) if s.label == "shaft_2020")
    shaft = part((shaft & box(-20, 20, -20, 20, cfg.level_z(2) - 40, cfg.level_z(2) + 185)).moved(
        Location((0, 0, -cfg.level_z(2)))), "shaft_2020", "aluminium")
    hub_parts = [*leaves(hub(cfg)), shaft]

    def placed(angle, dx=0.0, dz=0.0):
        turn = Location((0, 0, 0), (0, 0, angle)) * Location((dx, 0, dz))
        return [s.moved(turn) for s in solids]

    v1 = View((35, -30, 66), -38, 32, 410)
    square = Location((0, 0, 0), (0, 0, cfg.upper_index_deg))
    scene = [s.moved(square) for s in hub_parts] + placed(90) + placed(135) + placed(45) + placed(0, 70, 11)
    a = shoot(scene, [v1])[0]
    callout(a, v1, (225, 20, front), "bin lifted 11 mm and pulled out", (860, 930))
    callout(a, v1, (0, -100, 0), "plywood ledge \u00d8200", (330, 930))
    callout(a, v1, (10, -9, 40), "bare 2020 shaft", (250, 560))

    v0 = View((0, 0, 52), -52, -22, 270)
    h = shoot(hub_parts, [v0])[0]
    grams = hub_print_mass(cfg) * 1000
    callout(h, v0, (13, -15, ring - 9), f"printed clamp collars, {cfg.collar_height:.0f} mm tall,\n"
            f"{grams:.0f} g per level in all", (930, 560))
    callout(h, v0, (13, -15, -10), "second collar under the ledge", (900, 930))
    callout(h, v0, (24, 0, ring - 8), "T-slot screw", (1040, 330))
    callout(h, v0, (0, -15, ring - 12), "two M3 screws a collar,\nnuts held in the print", (250, 560))
    callout(h, v0, (-40, -58, ring - 3), f"hook ring \u00d8143, 48 slots,\nbridges \u2265 {hook_ring_ligament(cfg):.1f}",
            (230, 130))

    # Section along the left side wall of a bin on the grid line at 0 deg, square to the shaft
    wall_y = -(cfg.bin_gap / 2 + cfg.ply / 2)
    keep = box(-60, 200, wall_y, 200, -20, 160)
    section = _cut(hub_parts + placed(-22.5) + placed(22.5), keep)
    v2 = View((85, 0, 62), -90, 0, 200)
    b = shoot(section, [v2])[0]
    r1, r2 = cfg.hook_radii[0]
    tip = ring - cfg.hook_drop
    dimension(b, v2, (r2, 0, ring), (r2, 0, tip), f"{cfg.hook_drop:.0f} drop-in", (150, 0))
    dimension(b, v2, (180, 0, 0), (180, 0, front), f"{front:.0f}", (45, 0))
    callout(b, v2, ((r1 + r2) / 2, 0, tip + 2), "hook through ring slot", (420, 380))
    callout(b, v2, (80, 0, 0), "bottom corner rests on ledge", (640, 930))
    callout(b, v2, (110, 0, 5.5), "floor tab in closed slot", (700, 620))
    callout(b, v2, (152, 0, 30), f"front wall tab, {cfg.bin_front_slant:.0f}\u00b0 slant", (860, 500))

    v3 = View((122, 0, 62), 38, 28, 235)
    c = shoot(solids, [v3])[0]
    litres = payload(cfg, spec).volume / 1e6
    callout(c, v3, (162, 0, front - 5), f"front {front:.0f} high: {litres:.2f} L of loose LEGO", (420, 930))

    table = bin_on_a_table(cfg, spec)
    tables = [_table_tile(cfg, spec, table, loads) for loads in (("full",), ("front_25", "front_50", "front_100"))]

    # Shaft head, cut on the XZ plane
    zb = bearing_z(cfg)
    everything = [s for n in ("frame", "shaft_and_drive", "drum") for s in leaves(sub(sorter, n))]
    head = _cut(everything, box(-90, 90, 0, 60, zb - 30, cfg.feeder_plate_top + 5))
    # A cut on the bore axis runs through its flats, so the corner wall is quoted, not drawn
    v5 = View((0, 0, zb + 18), -90, 0, 104)
    e = shoot(head, [v5])[0]
    magnet = magnet_top(cfg)
    callout(e, v5, (20, 0, zb + 3.5), "6807 bearing, 35 \u00d7 47 \u00d7 7", (1010, 690))
    callout(e, v5, (14.5, 0, zb + 1), f"printed journal, \u2265 {collar_min_wall(cfg):.1f} wall\nat the 2020 corners",
            (900, 920))
    callout(e, v5, (-21.8, 0, zb - 10.5), "two T-slot screws\nclamp the journal", (150, 780))
    callout(e, v5, (-14, 0, zb + 12), "magnet cap on the shaft end", (230, 940))
    callout(e, v5, (-2.5, 0, magnet - 1), f"\u00d8{cfg.magnet_diameter:.0f} magnet", (150, 330))
    callout(e, v5, (9, 0, magnet + cfg.magnet_gap + 2.3), "AS5600 board, chip down", (980, 330))
    callout(e, v5, (-25.9, 0, zb + 13), "round register: sets\ncentre and height", (170, 620))
    callout(e, v5, (32, 0, zb + 16.5), "separate sensor holder", (1010, 560))
    callout(e, v5, (0, 0, zb + 50), "gantry beam", (200, 90))

    # The same head, holder lifted off its register
    drive = {n.label: n for n in sub(sorter, "shaft_and_drive").children}
    names = ("bearing_housing", "bearing_6807")
    low = [s for n in names for s in leaves(drive[n])]
    low += [s for s in leaves(sub(sorter, "drum")) if s.label in ("magnet_cap", "encoder_magnet", "top_collar")]
    low += [part((shaft_whole(sorter) & box(-20, 20, -20, 20, zb - 30, zb + 40)), "shaft_2020", "aluminium")]
    up = [s.moved(Location((0, 0, 48))) for n in ("as5600_holder", "as5600_module") for s in leaves(drive[n])]
    up += [s.moved(Location((0, 0, 48))) for s in leaves(drive["head_screws"]) if s.label.startswith(("m3_nut", "m2"))]
    v8 = View((0, 0, zb + 34), -40, 28, 175)
    x = shoot(low + up, [v8])[0]
    callout(x, v8, (30, -16, zb + 66), "holder: spigot, four M3 screws from below", (860, 930))
    callout(x, v8, (4, 0, magnet), "magnet in its cap", (180, 560))
    callout(x, v8, (12, -46, zb + 37), "pillars up to the gantry beam", (240, 930))
    callout(x, v8, (16.7, 19.9, zb + 13), "round register", (1040, 700))

    motor_tiles = _motor_tiles(cfg, sorter, drive)

    # Gauge on the shaft
    comb = extrude(Plane.XZ * assembly_gauges(cfg)["level_gauge"], amount=cfg.ply / 2, both=True)
    comb = part(comb.rotate(Axis.Z, -37.5), "gauge", "print_flap")
    second = [s.moved(Location((0, 0, cfg.level_pitch))) for s in leaves(hub(cfg))]
    long = part((shaft_whole(sorter) & box(-20, 20, -20, 20, cfg.level_z(2) - 40, cfg.level_z(2) + 330)).moved(
        Location((0, 0, -cfg.level_z(2)))), "shaft_2020", "aluminium")
    v10 = View((20, 0, 110), -90, 8, 350)
    g = shoot([*leaves(hub(cfg)), *second, long, comb], [v10])[0]
    callout(g, v10, (75, -75, 60), "3 mm plywood gauge, a tool:\nslide it off when the screws are tight", (850, 560))
    dimension(g, v10, (-100, 0, 0), (-100, 0, cfg.level_pitch), f"{cfg.level_pitch:.0f} pitch", (-90, 0))
    dimension(g, v10, (-71, 0, 0), (-71, 0, ring), f"{ring:.1f}", (-60, 0))

    # One quarter of the drum in plan: the grid lines at 0 and 90 deg are square to the shaft
    drum = list(leaves(sub(sorter, "drum")))
    top = cfg.level_z(cfg.upper_levels) + 60
    walls = [s for s in drum if s.label.startswith(("side", "deck_rib")) and s.center().Z < top + 40]
    plan = _cut([*walls, shaft_whole(sorter)], box(-10.3, 305, -10.3, 305, 0, top))
    v13 = View((130, 130, 0), -90, 90, 345)
    q = shoot(plan, [v13])[0]
    callout(q, v13, (9, 0, top), "T-slot on the grid line", (420, 960))
    callout(q, v13, (125, 0, top), "upper and bottom dividers and a deck rib\nin one plane with the slot", (800, 780))
    callout(q, v13, polar3(130, 45, top), "every other upper divider\nlies between two ribs", (330, 330))

    return sheet("Hub on the bare 2020 shaft, laser-cut bins, shaft head and motor bracket  (mm)", [
        ("Hub level with four of eight bins", a),
        ("The hub alone: plywood rings on two small collars", h),
        ("Section along a side wall: hook, ledge and tabs", b),
        ("45\u00b0 bin seen from the front", c),
        ("Normal full bin on a flat table, cut in half", tables[0]),
        ("Worst cases on a flat table: LEGO packed against the front", tables[1]),
        ("Section through the shaft head", e),
        ("Sensor holder lifted off its register", x),
        *motor_tiles,
        ("Assembly gauge between two levels", g),
        _sheet_tile(cfg, "bin_45deg_3mm", "DXF, upper 45\u00b0 bin", (300, 300)),
        _sheet_tile(cfg, "bin_30deg_bottom_3mm", "DXF, bottom 30\u00b0 bin", (400, 300)),
        ("Drum in plan, one quarter: dividers, ribs and shaft share a grid", q),
        _sheet_tile(cfg, "deck_ribs_6mm", "DXF, deck ribs", (400, 300)),
        _sheet_tile(cfg, "hub_rings_3mm", "DXF, rings of one hub", (400, 300))], path)


def _motor_tiles(cfg: SorterConfig, sorter, drive):
    """The motor bracket and its belt tensioner: from above, from below, from outside and cut."""
    m, (low, top) = -cfg.motor_offset, bracket_z(cfg)
    names = ("motor_bracket", "motor_shim", "gt2_belt", "pulley_20t", "bracket_screws", "belt_tensioner")
    base = [s for n in names for s in leaves(drive[n])]
    beams = [s for s in leaves(sub(sorter, "frame")) if s.label.startswith(("post", "base_beam"))]
    motor = [s for n in ("nema23", "motor_bolts") for s in leaves(drive[n])]
    corner = box(-345, -165, -345, -165, 5, 150)

    def at(u, v, z):
        """Point `u` mm from the drum axis along the belt axis and `v` mm beside it."""
        return -(u + v) * 0.5**0.5, -(u - v) * 0.5**0.5, z

    centre = -m * 2**0.5
    v1 = View((-255, -255, 70), -90, 90, 200)
    a = shoot(_cut(base + beams, corner), [v1])[0]
    callout(a, v1, at(centre, -33.3, top), f"M5 slot, \u00b1{cfg.belt_slot_travel:.0f} along the belt", (860, 930))
    callout(a, v1, at(centre, 19, top - 2), "3 mm birch shim round the pilot;\nthe print below it is flat", (960, 560))
    callout(a, v1, at(centre - 12, 0, low), "shaft slot", (560, 90))
    for x, y in ((-320, -196), (-320, -256)):
        callout(a, v1, (x, y, 40), "four M5 screws,\ntwo in each beam", (130, 350))

    v2 = View((-262, -262, 62), 28, -38, 195)
    b = shoot(_cut(base, corner) + motor, [v2])[0]
    callout(b, v2, (-275, -212, 52), "edge rib, one on each leg", (930, 930))
    callout(b, v2, (-256, -300, 46), "middle rib", (190, 90))
    callout(b, v2, (-275.6, -245, 52), "slide: holds the nuts of two motor\nbolts and of the tensioner", (330, 930))

    # from outside, with a 4 mm key in the screw
    seat = tensioner_axis(cfg)
    key = part(seat * cyl(2.3, 5, 90), "key", "print_flap")
    outside = [s for s in leaves(sub(sorter, "frame"))
               if s.label.startswith(("post", "base_beam", "corner_bracket"))]
    v3 = View((-290, -290, 68), -146, 20, 190)
    c = shoot(_cut(base + outside, corner) + motor + [key], [v3])[0]
    callout(c, v3, (seat * Pos(0, 0, 70)).position, "4 mm key goes straight in,\npast the corner post", (300, 930))
    callout(c, v3, (-320, -196, 38), "base screw, reached\nfrom above", (170, 330))

    # cut along the screw, seen square to the belt axis
    v4 = View(at(405, SCREW_SIDE, 60), 135, 0, 100)
    d = shoot(_cut(base + motor + outside, beside(300, 470, -60, SCREW_SIDE, 5, 130)) + [key], [v4])[0]
    z = seat.origin.Z
    callout(d, v4, at(423, SCREW_SIDE, z - 6), "boss of the bracket", (900, 760))
    callout(d, v4, at(400.3, SCREW_SIDE, z - 3.5), "M5 nut in the slide", (560, 900))
    callout(d, v4, at(431, SCREW_SIDE, z + 2), "head of the M5 \u00d7 40 screw:\ntightening it pulls the motor out", (900, 90))
    callout(d, v4, at(389, SCREW_SIDE, z), "room for the end", (190, 800))
    return [("Motor bracket from above, motor removed", a),
            ("Motor bracket from below: ribs and belt tensioner", b),
            ("Belt tensioner from outside the frame, key in place", c),
            ("Section along the tensioner screw", d)]


def shaft_whole(sorter):
    return next(s for s in leaves(sub(sorter, "drum")) if s.label == "shaft_2020")


def _table_tile(cfg, spec, table, loads):
    """A bin on a table, cut along its middle, with the centre of gravity of every load given. The
    LEGO drawn is that of the first one."""
    v = View((122, 0, 62), -90, 0, 175)
    heap = part(bin_load(cfg, spec, loads[0]), "lego", "ball")
    top = part(box(40, 215, 0, 90, -4, 0), "table", "feeder")
    image = shoot(_cut([*bin_solids(cfg, spec), heap], box(0, 300, 0, 100, -1, 200)) + [top], [v])[0]
    draw = ImageDraw.Draw(image)
    names = {"full": "normal full load", "front_25": "25 % packed forward", "front_50": "50 % packed forward",
             "front_100": "brim-full, flat top"}
    if len(loads) > 1:
        loads = (*loads, "full")
    for k, load in enumerate(loads):
        case, colour = table[load], ACCENT if load != "full" or len(loads) == 1 else INK
        x, _, z = case["cog_mm"]
        margin = case["margins_mm"]["front"]
        px, pz = v.pixel((x, 0, z))
        if k == 0:
            dimension(image, v, (x, 0, 0), (x + margin, 0, 0), f"{margin:.1f} margin", (0, 75))
            draw.line([px, pz, *v.pixel((x, 0, 0))], fill=colour, width=3)
        at = (215, 330 + 105 * k)
        draw.line([*at, px, pz], fill=colour, width=2)
        draw.ellipse([px - 9, pz - 9, px + 9, pz + 9], fill=PAPER, outline=colour, width=4)
        draw.line([px - 9, pz, px + 9, pz], fill=colour, width=2)
        draw.line([px, pz - 9, px, pz + 9], fill=colour, width=2)
        _label(draw, at, f"{names[load]}\n{case['litres']:.2f} L, {case['mass_kg'] * 1000:.0f} g\n"
                         f"margin {margin:.1f} mm", 22, colour)
    front = table[loads[0]]
    callout(image, v, (front["cog_mm"][0] + front["margins_mm"]["front"], 0, 0),
            "front edge of the flat base", (960, 760))
    return image


def detail_chute(path: Path) -> Path:
    cfg: SorterConfig = PRESETS["c1_c4"]
    level = cfg.upper_levels
    names = ("frame", "shaft_and_drive", "drum", "chute")
    sorter = build_sorter(cfg, open_flap=level)
    near = [s for n in names for s in leaves(sub(sorter, n))]
    chute = list(leaves(sub(sorter, "chute")))
    x, z = hinge(cfg, level)
    x += cfg.chute_x
    zl = cfg.level_z(level)
    ball = ball_path_upper(cfg, level, 48)
    section = _cut(near, box(-40, 345, 0, 330, 5, 560))
    v1 = View((170, 0, 285), -90, 0, 590)
    a = shoot(section + balls([p for p in ball if p.Z < 545], 48, 6), [v1])[0]
    lo, hi = cfg.chute_x - cfg.chute_inner / 2, cfg.chute_x + cfg.chute_inner / 2
    dimension(a, v1, (lo, 0, 500), (hi, 0, 500), "90 clear", (0, 0))
    callout(a, v1, (x + 60, 0, z + 55), "flap open against outer wall", (980, 560))
    callout(a, v1, (90, 0, zl + 6), f"bin, level {level}", (150, 620))
    callout(a, v1, (165, 0, zl + 212), "straight roof", (330, 300))
    callout(a, v1, (200, 0, cfg.deck_top - 12), "deck ribs", (330, 960))

    v2 = View((160, 0, zl + 115), 212, 16, 400)
    b = shoot(chute, [v2])[0]
    end = hood_roof(cfg)[0][-1]
    callout(b, v2, (170, 20, zl + 224), "one straight roof", (850, 90))
    callout(b, v2, (150, -48, zl + 125), "side cheek", (930, 760))
    callout(b, v2, (cfg.lip_tip_x + 6, 0, zl + 109), f"{cfg.lip_slope:.0f}\u00b0 shingle lip", (250, 850))

    v3 = View((178, 0, zl + 128), -90, 0, 215)
    c = shoot(_cut(near, box(60, 300, 0, 60, zl - 10, zl + 290)) + balls(ball[-52:], 48, 5), [v3])[0]
    front = (cfg.drum_outer_radius - cfg.slot_ligament) * cos(radians(22.5))
    rim, tip = zl + cfg.bin_front_height, zl + cfg.lip_tip_z
    dimension(c, v3, (cfg.lip_tip_x, 0, rim), (front, 0, rim), f"{cfg.lip_overlap:.1f} overlap",
              (0, 190))
    dimension(c, v3, (cfg.lip_tip_x, 0, tip), (end[0] + 2.8, 0, zl + end[1] - 1.2),
              f"{hood_throat(cfg):.0f} clear", (0, 0))
    callout(c, v3, (x + 30, 0, z + 28), f"flap slope {cfg.flap_slope:.0f}\u00b0", (1010, 620))
    callout(c, v3, (x - 4.9, 0, z - 0.4), "nose of the flap laps\nover the lip", (1040, 760))
    callout(c, v3, (165, 0, tip + 9), f"lip {cfg.lip_slope:.0f}\u00b0, {cfg.lip_clearance:.1f} above the rim", (900, 850))
    callout(c, v3, (161, 0, zl + 203), "roof parallel to the bin above", (330, 60))
    callout(c, v3, tuple(ball[-1]), "\u00d848 test ball", (250, 930))

    # Bottom ring with bins lifted off, to show floors and locating rings
    bottom = build_sorter(cfg, cfg.bottom_index_deg)
    ring = child(sub(bottom, "drum"), "bottom_ring")
    base = sub(bottom, "drum").location
    keep = [s for c_ in ring.children if c_.label in (
        "bottom_deck", "deck_ribs", "deck_locators", *(f"bin_B_{i}" for i in (2, 3, 4)))
            for s in leaves(c_, base)]
    lifted = [s.moved(Location((0, 0, 110))) for s in leaves(child(ring, "bin_B_5"), base)]
    v7 = View((25, 90, 100), -45, 52, 640)
    k = shoot(keep + lifted, [v7])[0]
    callout(k, v7, polar3(166, 165, cfg.deck_top + 3), "locating rings, 3 high, hold\na bin from under its raised floor", (205, 60))
    callout(k, v7, polar3(229, 38, cfg.deck_top + 7), "floors without holes", (960, 90))
    turn = cfg.bottom_index_deg + GRID_ORIGIN_DEG
    callout(k, v7, polar3(284, turn, cfg.deck_top + 3), "rib tabs key the rings\nto the deck", (1010, 900))

    # Ball of 80 mm in the bottom bin
    near = [s for n in names for s in leaves(sub(bottom, n))]
    v8 = View((215, 0, 190), -90, 0, 300)
    m = shoot(_cut(near, box(60, 345, 0, 330, 5, 345)) + balls(ball_path_bottom(cfg, 80)[-45:], 80, 3), [v8])[0]
    callout(m, v8, (cfg.chute_x, 0, cfg.deck_top + 47), "\u00d880 test ball on the floor", (330, 90))
    callout(m, v8, (161, 0, cfg.deck_top + 1.5), "locating ring under the floor", (330, 960))

    under = [s for s in near if not s.label.startswith(("base_", "m5", "t_slot"))
             and s.bounding_box().max.Z < cfg.lowest_upper_z - 1 and s.mat != "steel"]
    under += [s for s in near if s.label == "shaft_2020"]
    v5 = View((0, 0, 60), 60, -40, 640)
    e = shoot([s for s in under if not s.label.startswith(("foot", "corner_bracket"))], [v5])[0]
    callout(e, v5, polar3(230, GRID_ORIGIN_DEG + 90 + cfg.bottom_index_deg, cfg.deck_top - 12),
            f"{deck_sides(cfg)} ribs, one under every bin wall", (300, 90))
    callout(e, v5, (-138, -177, cfg.wheel_z + 4), f"GT2 belt, {cfg.belt_width:.0f} wide", (300, 930))

    # Plan view just below the chute exit, drum turned to serve a bottom bin
    zc = cfg.chute_bottom_z
    v4 = View((222, 0, 0), -90, 90, 260)
    d = shoot(_cut(near, box(60, 345, -160, 160, 5, zc + 6)), [v4])[0]
    dimension(d, v4, (lo, -48, zc), (hi, -48, zc), "90", (0, 60))
    callout(d, v4, (290, 25, zc), "two-facet front, \u00d8600", (1000, 120))
    gap = stream_to_divider(cfg)["measured_mm"]
    callout(d, v4, (lo, 46.5, zc), f"divider {gap:.2f} mm outside the 90 mm stream", (420, 120))

    # A bin wall passing under the lip, nothing cut away
    turned = build_sorter(cfg, 0.0)
    drum = [s for s in leaves(sub(turned, "drum")) if s.center().Z > cfg.lowest_upper_z]
    v6 = View((165, -30, zl + 130), -62, 22, 400)
    g = shoot(drum + list(leaves(sub(turned, "chute"))), [v6])[0]

    # Servo side of the open level, seen square on, and the pivot from the side
    sorter = build_sorter(cfg, open_flap=level)  # posed again: the solids are shared
    parts = {c_.label: list(leaves(c_, sub(sorter, "chute").location)) for c_ in sub(sorter, "chute").children}
    v9 = View((x + 22, 0, z + 14), 62, 24, 165)
    s1 = shoot([s for v in parts.values() for s in v], [v9])[0]
    callout(s1, v9, (x + 2, 60, z + 6), "crank arm on the \u00d83 rod", (930, 130))
    callout(s1, v9, (x + 11, 63, z + 13.5), "pushrod", (600, 90))
    callout(s1, v9, (x + 45, 104, z + 12), "MG995 on two posts", (250, 930))
    callout(s1, v9, (x - 20, 51, z - 12), "cheek laps the chute side", (960, 900))

    cut = _cut([s for v in parts.values() for s in v], box(x - 60, x + 90, -80, 110, z - 40, z + 0.01))
    v10 = View((x + 20, 15, z), -90, 90, 150)
    s2 = shoot(cut, [v10])[0]
    callout(s2, v10, (x, 0, z), "\u00d83 rod through the flap", (300, 560))
    callout(s2, v10, (x, 46.5, z), "flanged bushing in a \u00d87 seat", (240, 200))
    callout(s2, v10, (x + 2.3, 26, z), "jaw of the flap, on a\nhand-filed flat of the rod", (640, 330))
    callout(s2, v10, (x, -52, z), "collar", (250, 930))
    callout(s2, v10, (x + 49, 59, z), "servo horn", (930, 200))

    # The closed flap from the side of the chute, and a cut through one of its two jaws
    xc, zc1 = cfg.chute_x + hinge(cfg, 1)[0], hinge(cfg, 1)[1]
    flap = parts["flap_1"]
    v15 = View((xc, 8, zc1 + 34), 28, 18, 130)
    s6 = shoot(flap, [v15])[0]
    callout(s6, v15, (xc + 3, 30, zc1 + 3), "two slit jaws, squeezed\nby an M3 \u00d7 5 each", (960, 470))
    callout(s6, v15, (xc, -56, zc1), "collar with grub screw", (230, 930))
    callout(s6, v15, (xc, 62, zc1), "crank arm with grub screw", (930, 930))
    jaw = _cut(flap, box(xc - 20, xc + 20, 30, 40, zc1 - 15, zc1 + 25))
    v16 = View((xc, 30, zc1 + 3), -90, 0, 24)
    s7 = shoot(jaw, [v16])[0]
    callout(s7, v16, (xc, 30, zc1), "\u00d83 rod with a filed flat,\nno hole in it", (230, 850))

    # The lowest mouth comes off first, with its flap open; the fastening behind the chute
    apart = [s for k, v in parts.items() if k != f"hood_{level}" for s in v]
    apart += [s.moved(Location((-75, 0, 0))) for s in parts[f"hood_{level}"] if s.label.startswith("hood")]
    v11 = View((165, 0, zl + 150), 232, 14, 330)
    s3 = shoot(apart, [v11])[0]
    callout(s3, v11, (186, -48, z - 20), "sill tabs drop into notches", (930, 900))
    callout(s3, v11, (x - 75, -51, z), "slot round the pivot", (260, 930))
    chute_leaves = [s for v in parts.values() for s in v]
    everything = [s for n in ("frame", "chute") for s in leaves(sub(sorter, n))]
    v12 = View((250, 0, cfg.under_plate - 45), 48, -24, 230)
    s4 = shoot([s for s in everything if not s.label.startswith("feeder")], [v12],
               [s for s in everything if s.label == "feeder_plate"])[0]
    callout(s4, v12, (250, 65, cfg.under_plate - 5), "flange, screwed to the feeder plate\n(translucent)", (860, 90))
    callout(s4, v12, (300, 16, cfg.under_plate - 70), "bracket on the chute post", (900, 930))
    # The joint, from outside, with the cuff taken down
    def cuff(s):
        return s.label.startswith("chute_lower")

    zj = joint_z(cfg)
    low = [s.moved(Location((0, 0, -75))) if cuff(s) else s for s in chute_leaves
           if cuff(s) or s.label.startswith(("chute_splice", "chute_bracket_1"))]
    low += _cut([s for s in chute_leaves if s.label.startswith("chute_upper")],
                box(0, 400, -100, 100, 0, zj + 60))
    v14 = View((236, 0, zj - 45), 38, 30, 270)
    s5 = shoot(low, [v14])[0]
    callout(s5, v14, (230, 51, zj - 10), "splice plate, one a side,\nstays on the upper chute", (1010, 130))
    callout(s5, v14, (287, -20, zj + 5), "lower bracket clamps\nthe outer wall", (170, 480))
    callout(s5, v14, (250, 48, zj - 125), "cuff, 96 \u00d7 96 outside", (980, 880))
    callout(s5, v14, (189, 38, zj - 67), "inner wall runs on past\nthe joint and centres it", (1020, 480))
    return sheet("Laser-cut 90 \u00d7 90 chute, closed mouths, linkage and direct drop  (mm)", [
        (f"Section, flap {level} open, \u00d848 ball on its way", a),
        (f"Mouths seen from the drum side, flap {level} open", b),
        (f"Mouth of level {level} with the \u00d848 ball", c),
        ("Mouths in place, a divider pointing at the chute", g),
        (f"Servo linkage of level {level}, flap open", s1),
        (f"Plan section through the pivot of level {level}", s2),
        ("Flap clamped on its rod, nothing cross-drilled", s6),
        ("Cut through one jaw: flat, screw and captured nut", s7),
        (f"Mouth of level {level} taken off, flap open: four nuts", s3),
        ("Fastening to the plate and to the post, from below", s4),
        ("Bottom ring: one bin lifted off, eight hidden", k),
        ("Direct drop of an \u00d880 ball into the bottom ring", m),
        (f"Plan at the chute exit, drum at \u2212{-cfg.bottom_index_deg:.0f}\u00b0", d),
        ("Bottom ring from below, base hidden", e),
        (f"Joint of the chute at {zj:.0f} mm, cuff lowered, screws hidden", s5),
        _sheet_tile(cfg, "chute_upper_3mm", "DXF, upper chute sides", (400, 300)),
        _sheet_tile(cfg, "chute_lower_3mm", "DXF, cuff, splices, upper outer wall", (400, 300)),
        _sheet_tile(cfg, "hood_3mm", "DXF, mouth of a lower level", (400, 300)),
        _sheet_tile(cfg, "bottom_deck_locators_3mm", "DXF, half a set of rings (cut twice)", (400, 300)),
        _sheet_tile(cfg, "hub_assembly_gauge_3mm", "DXF, assembly gauge and motor shim", (300, 300))], path)


def polar3(radius, angle, z):
    return (*polar(radius, angle), z)


def render_all(out: Path) -> list[Path]:
    """One process per sheet: they share nothing, and VTK keeps to its own process."""
    out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=5, mp_context=multiprocessing.get_context("spawn")) as pool:
        machines = {name: pool.submit(_compare_tiles, name) for name in PRESETS}
        jobs = [pool.submit(overview, name, out / f"overview_{name}.png") for name in PRESETS]
        jobs += [pool.submit(detail_bin, out / "detail_bin_and_hub.png"),
                 pool.submit(detail_chute, out / "detail_chute_and_bottom.png"),
                 pool.submit(detail_feeder, out / "detail_feeder_plate.png")]
        compared = compare_sheet({name: job.result() for name, job in machines.items()}, out / "compare_helical.png")
        return [compared, *(job.result() for job in jobs)]
