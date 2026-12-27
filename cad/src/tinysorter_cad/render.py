"""PNG review sheets, rendered off-screen with VTK and annotated in true millimetres."""

import multiprocessing
import re
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from math import cos, degrees, pi, radians, sin
from pathlib import Path

import matplotlib
import numpy as np
import pyvista as pv
from build123d import Axis, Location, Plane, Pos, Solid, Vector, extrude
from PIL import Image, ImageDraw, ImageFont

from . import short_helical as flat
from .analysis import (
    PRINT_ORIENTATION, ball_path_bottom, ball_path_discharge, ball_path_upper, bin_load, bin_on_a_table, c1_on_the_bolts, channel_travel,
    collar_min_wall, envelope, hook_ring_ligament, hub_print_mass, loading_height, solid_props, stream_to_divider,
)
from .assembly import build_sorter, sub
from .bins import bin_solids, payload, upper_spec
from .channels import channel_center, laser_stands
from .chute import D_FLAT, hinge, hood_roof, hood_throat, hood_visor, joint_z, tie_heights
from .core import MATERIALS, STOCK_CODE, box, child, cyl, is_reference, leaves, part
from .drum import RIM_REACH, WHEEL_RIM, assembly_gauges, bearing_z, bottom_bearing_z, deck_sides, hub, magnet_top, thrust_z
from .electronics import BOARD, BOX, BUCK, COIL, FAN, HOST, HUB, PICOS, PORT, SWITCH, PSU, SERVO_BOLTS, SERVO_BUCK, SERVOS, SHELF, SHELF_BOLTS, plate_face
from .export import edge_segments, laser_sheets
from .feeder import KEYS_AT, drill_template, plate_bolts
from .frame import CLIP_AXIS, CLIP_BORE, CLIP_GAP, CLIP_WALL, DECK_SADDLES, HOLDER_SCREWS, SADDLES, WIRE_SLOT, _plan, beside, bracket_z, tensioner_axis, wire_routes
from .params import ELECTRONICS_CONFIGS, FEEDERS, GRID_ORIGIN_DEG, PRESETS, SorterConfig, polar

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
    bb = envelope(sorter)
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
    """The one printed part of the feeder as it lies on the bed of the printer."""
    solid = next(s for s in kit_parts(cfg) if s.kind == "drive_pinion").moved(_kit_place(cfg, plate=False).inverse())
    laid = Plane(solid.center(), z_dir=PRINT_ORIENTATION["drive_pinion"]).to_local_coords(solid)
    bb = laid.bounding_box()
    laid = part(Pos(-bb.center().X, -bb.center().Y, -bb.min.Z) * laid, "drive_pinion", solid.mat)
    v = View((0, 0, 8), -62, 32, 72, size)
    image = shoot([part(box(-40, 40, -40, 40, -1, 0), "bed", "feeder"), laid], [v])[0]
    grams = solid.volume * MATERIALS[solid.mat].density * 1e-6
    callout(image, v, (0, -flat.ROLLER, 3), f"{flat.PINION} teeth, 20\u00b0 involute, on the bed", (330, 900))
    callout(image, v, (flat.ROLLER * 0.7, -flat.ROLLER * 0.7, 9), "smooth shoulder: rolls on the\ntrack and carries the weight", (930, 820))
    callout(image, v, (0, 0, bb.size.Z), f"drive_pinion, {grams:.0f} g, no support", (600, 60))
    return image


def kit_parts(cfg: SorterConfig) -> list:
    return flat.short_helical(cfg).parts()


def _cartridge_tiles(cfg: SorterConfig, sorter):
    """The cartridge on its rollers, taken off, over C2, on a table, and as the flat sheets that it is made of."""
    feeder = sub(sorter, "feeder")
    unit = child(feeder, cfg.feeder)
    here = feeder.location * unit.location
    tube_parts, cradle = (list(leaves(child(unit, n), here)) for n in ("helical_cartridge", "roller_cradle"))
    foot = list(leaves(child(unit, "feeder_subplate"), here))
    plate = [s for s in leaves(sub(sorter, "frame")) if s.label == "feeder_plate"]
    where = _kit_place(cfg)

    def at(x, y, z):
        return _at(cfg, x, y, z)

    def over_c2(x, y, z):  # the same in the frame of C2
        return tuple((where * Pos(x, y, z)).position)

    a, away = radians(flat.CONTACT), flat.HOOP + flat.ROLLER
    end, v, zc = _mesh_tile(cfg, tube_parts + cradle, 330, (-30, 0))
    callout(end, v, at(-away * cos(a), -away * sin(a), zc), "pinion on the NEMA 17:\nturns and carries", (980, 900))
    callout(end, v, at(*polar(flat.HOOP - 2, 170 - 90), zc), f"{flat.TEETH} teeth, module {flat.MODULE}, 20\u00b0, in the birch hoop", (330, 60))
    callout(end, v, at(*polar(flat.FACE_IN + 1.5, 0), zc), "8 flat staves, 3 mm birch,\nedge to edge", (600, 170))
    callout(end, v, at(*polar(72, 180), zc), "straight baffles", (600, 560))

    up = Location((0, 0, 150))
    v = View(at(-60, 0, 150)[:2] + (cfg.feeder_plate_top + 250,), cfg.tube_heading + 90, 14, 720)
    off = shoot([s.moved(up) for s in tube_parts] + cradle + foot + plate, [v])[0]
    lifted = [Vector(*at(*p)) + Vector(0, 0, 150) for p in ((-88, 0, flat.LENGTH), (0, 0, 0), (flat.HOOP, 0, flat.HOOP_Z + 9))]
    callout(off, v, tuple(lifted[0]), "mouth: fill and exit end", (200, 420))
    callout(off, v, tuple(lifted[1]), "flat closed end:\nstands on a table", (1040, 330))
    callout(off, v, tuple(lifted[2]), "round rolling track\nbeside the gear", (330, 90))
    callout(off, v, at(*polar(flat.THRUST_R, 180 - flat.THRUST), -14), "two 608 thrust rollers\nbehind the cap", (1060, 700))
    callout(off, v, at(-150, 45, flat.HIGH_YOKE[0]), "two yokes, two stringers", (900, 930))

    names = ("c2", "c3", "c2_stand", "c3_stand")
    near = tube_parts + cradle + foot + plate + [s for n in names for s in leaves(child(feeder, n), feeder.location)]
    path = ball_path_discharge(cfg, 80)
    # cut lengthwise through the middle, and looking down with the tube cut open along its axis
    v1 = View(over_c2(-150, 0, 205), cfg.tube_heading - 90, 0, 450)
    long = _cut([s for s in near if "camera" not in s.label], where * box(-600, 200, 0, 300, -20, 420))
    g = shoot([*long, *_ball_row(cfg, path)], [v1])[0]
    callout(g, v1, at(-30, 0, -3), "removable cap, 3 mm", (200, 930))
    callout(g, v1, at(flat.HOOP, 0, flat.HOOP_Z + 3), "gear hoop and rolling track", (500, 90))
    callout(g, v1, tuple(path[-1]), "\u00d880 ball in C2", (960, 930))
    v2 = View(over_c2(-45, 0, 200), cfg.tube_heading - 90, 90, 330)
    low = _cut([s for s in near if "camera" not in s.label], where * box(-600, 300, -400, 400, 0, 300))
    b = shoot([*low, *_ball_row(cfg, path)], [v2])[0]
    callout(b, v2, tuple(path[-1]), f"\u00d880 ball lands {channel_travel(cfg)['C2']}\u00b0 before the exit", (330, 90))
    out = channel_center(cfg, "C3") - channel_center(cfg, "C2")
    p = feeder.location * Pos(*(channel_center(cfg, "C2") + out.normalized() * 118))
    callout(b, v2, tuple(p.position), "exit to C3", (960, 930))

    # upright on a table, sieve on the open mouth
    sieve = part(Pos(0, 0, flat.LENGTH) * extrude(flat.table_sieve(), amount=flat.THIN), "table_sieve", "ply_front")
    v4 = View((0, 0, 140), 40, 30, 400)
    t = shoot([*_upright(cfg), sieve, part(box(-170, 170, -170, 170, -11, -3), "table", "feeder")], [v4])[0]
    callout(t, v4, (60, 60, flat.LENGTH + 3), "table sieve: lets 79 mm through", (900, 90))
    callout(t, v4, (flat.HOOP * 0.7, flat.HOOP * 0.7, 3), "stands on the closed end", (260, 930))

    stands = [s for n in ("c2_stand", "c3_stand") for s in leaves(child(feeder, n), feeder.location)]
    clips = [s for s in near if s.kind.endswith("_adapter")]
    middle = feeder.location * Pos(*((channel_center(cfg, "C2") + channel_center(cfg, "C3")) * 0.5))
    v3 = View((middle.position.X, middle.position.Y, cfg.feeder_plate_top + 75), 60, 28, 430)
    s = shoot(stands + clips + plate, [v3])[0]
    for n, drop, text, spot in (("C2", 60, "C2: 160 mm seat", (950, 90)), ("C3", 30, "C3: 80 mm seat", (250, 90))):
        callout(s, v3, tuple((feeder.location * Pos(*channel_center(cfg, n)) * Pos(0, 0, -drop)).position), text, spot)
    return [("Section through the teeth", end),
            ("Cartridge lifted straight off, no fastener or belt", off),
            ("Cut lengthwise with an \u00d880 ball", g),
            ("From above, cut open: the ball starts on the far side of C2", b),
            ("Filled on a table, through the loose sieve", t),
            ("Birch stands of C2 and C3 with the six V2 adapters", s),
            _sheet_tile(cfg, "stave_helical_1_3mm", "DXF, staves and baffles", (400, 300)),
            _sheet_tile(cfg, "stave_helical_1_6mm", "DXF, 6 mm birch", (400, 300))]


def _ball_row(cfg: SorterConfig, path) -> list:
    """The test ball each time it passes the lowest line of the tube, and where it lands."""
    back, picks = _kit_place(cfg).inverse(), [path[-1]]
    for p in reversed(path):
        q = (back * Pos(*p)).position
        if (p - picks[-1]).length > 84 and abs(q.Y) < 14 and flat.tube_frame(cfg).to_local_coords(q).X < 0:
            picks.append(p)
    return [part(Solid.make_sphere(40).moved(Location(p)), "ball", "ball") for p in picks]


def _upright(cfg: SorterConfig) -> list:
    """The cartridge alone, standing on its closed end: the axis of the tube is z."""
    solids, screws = flat.short_helical(cfg).units()["helical_cartridge"]
    back = (_kit_place(cfg, plate=False) * flat.tube_frame(cfg).location).inverse()
    return [s.moved(back) for s in (*solids, *screws)]


def _rear_tiles(cfg: SorterConfig):
    """The closed end taken apart from behind, its bayonet in the notches, and the roller behind the cap."""
    parts, z = _upright(cfg), flat.T
    rear = [s for s in parts if s.bounding_box().min.Z < z + 6]

    def moved(s):  # apart along the tube: cap with its long screws, short screws, hoop; the lock ring stays
        way = {"cartridge_back_cap": -120, "m3_csk_16": -150, "m3_csk_12": -80, "cartridge_rear_hoop": -45}
        return s.moved(Pos(0, 0, way.get(s.kind, 0)))

    v = View((0, 0, -45), -60, -34, 370)
    a = shoot([*(moved(s) for s in rear if "nut" not in s.kind and "washer" not in s.kind),
               *(s for s in parts if s.kind == "cartridge_stave" and s not in rear)], [v])[0]
    callout(a, v, (*polar(60, 250), -123), "cartridge_back_cap, 3 mm", (180, 640))
    callout(a, v, (*polar(96.2, 270 + 11.25), -150), "4 M3 \u00d7 16: through cap,\nhoop and lock ring", (250, 920))
    callout(a, v, (*polar(96.2, 315 + 11.25), -80), "4 M3 \u00d7 12: keep hoop and lock ring\ntogether when the cap is off", (900, 930))
    callout(a, v, (*polar(101, 345), -45), "cartridge_rear_hoop, 6 mm", (1000, 640))
    callout(a, v, (*polar(100, 15), z + 1), "cartridge_rear_lock, in the notches", (1000, 230))

    v = View((*polar(88, 292.5), z + 2), 292.5, -40, 62)
    b = shoot([s for s in parts if s.kind in ("cartridge_stave", "cartridge_rear_lock", "cartridge_baffle")], [v])[0]
    callout(b, v, (*polar(91, 292.5), z + 0.1), "tooth of the lock ring, across the corner\nof two staves, in the notch of each", (640, 90))
    callout(b, v, (*polar(93.5, 270), z + 0.1), "gap: here the ring slid over", (260, 900))
    callout(b, v, (*polar(85.5, 281), 0), "stave", (960, 850))

    kit = [s.moved(_kit_place(cfg, plate=False).inverse()) for s in kit_parts(cfg)]
    f = flat.tube_frame(cfg)
    centre = f.from_local_coords(Vector(-30, 0, 0))
    v = View((centre.X, 0, centre.Z), 90, 0, 230)
    thrust = f.from_local_coords(Vector(*polar(flat.THRUST_R, 180 + flat.THRUST), -14))
    c = shoot(_cut(kit, box(-600, centre.X + 170, -300, thrust.Y, 0, 400)), [v])[0]
    callout(c, v, tuple(thrust), "one of two 608 on M8 bolts that point\nat the axis: they take the thrust", (690, 90))
    callout(c, v, tuple(f.from_local_coords(Vector(*polar(flat.ARM + 3, 180 + flat.THRUST), -14))), "thrust_arm, 6 mm birch", (980, 560))
    callout(c, v, tuple(f.from_local_coords(Vector(-124, 0, 12))), "yoke_low", (240, 900))
    callout(c, v, tuple(f.from_local_coords(Vector(50, 5, -1.5))), "cap: nothing over it or\nin front, so it lifts off", (250, 90))
    return [("Rear end apart: cap, hoop, bayonet ring, staves", a), ("Bayonet: teeth of the lock ring in the notches", b),
            ("Cut through one of the two thrust rollers behind the cap", c)]


def _gear_tiles(cfg: SorterConfig):
    """Teeth in mesh, and the round track beside them."""
    a, away = radians(flat.CONTACT), flat.AWAY
    parts = [s.moved(Location((cfg.chute_x, 0, cfg.feeder_plate_top))) for s in kit_parts(cfg)]
    mesh, v, zc = _mesh_tile(cfg, parts, 46, (-(flat.HOOP + 2) * cos(a), -(flat.HOOP + 2) * sin(a)))
    callout(mesh, v, _at(cfg, -(away - 8) * cos(a), -(away - 8) * sin(a), zc), f"printed pinion, {flat.PINION} teeth,\ntip {flat.pinion_tip():.2f} mm", (930, 900))
    callout(mesh, v, _at(cfg, *polar(flat.HOOP - 7, 180 + flat.CONTACT + 3), zc), f"6 mm birch hoop, {flat.TEETH} teeth", (300, 60))
    callout(mesh, v, _at(cfg, *polar(flat.HOOP, 180 + flat.CONTACT), zc), f"module {flat.MODULE}, 20\u00b0 involute,\ncontact ratio {flat.contact_ratio():.2f}", (260, 900))

    back = (_kit_place(cfg, plate=False) * flat.tube_frame(cfg).location).inverse()
    kinds = ("cartridge_gear_hoop", "cartridge_flange", "cartridge_track", "drive_pinion", "roller_core_ply", "friction_tire", "cartridge_stave", "bearing_608")
    near = [s.moved(back) for s in kit_parts(cfg) if s.kind in kinds]
    spot = polar(flat.HOOP + 8, 180 + flat.CONTACT)
    v = View((*spot, flat.HOOP_Z + 6), 180 + flat.CONTACT - 55, 34, 95)
    b = shoot([s for s in near if s.center().Z > 100 or s.kind == "cartridge_stave"], [v])[0]
    callout(b, v, (*polar(flat.HOOP, 180 + flat.CONTACT - 22), flat.HOOP_Z + 12), "smooth track, \u00d8210: the pinion's shoulder\nand the idler roll on it", (420, 70))
    callout(b, v, (*polar(flat.HOOP + 1, 180 + flat.CONTACT - 18), flat.HOOP_Z + 3), "teeth: torque only,\nthey carry no weight", (260, 930))
    callout(b, v, (*polar(flat.AWAY + 12, 180 + flat.CONTACT - 6), flat.HOOP_Z + 11.9), "shoulder on the pitch circle", (930, 930))
    return [("Hoop and pinion in mesh, cut square to the tube", mesh), ("Gear hoop with the rolling track beside it", b)]


def _baffle_tiles(cfg: SorterConfig):
    """One corner of the barrel from the inside, and half of the barrel: straight boards and no loose wedges."""
    j, s = 5, flat.baffles()
    turn = 270 - 360 / flat.SIDES * (j + 0.5)
    z = s.middle(j) + s.climb / 2
    v = View((*polar(80, turn), z), turn + 180, 24, 70)
    keep = Location((0, 0, 0), (0, 0, turn)) * box(40, 130, -70, 70, z - 60, z + 45)
    wood = [p for p in _upright(cfg) if p.kind in ("cartridge_stave", "cartridge_baffle")]
    a = shoot(_cut(wood, keep), [v])[0]
    callout(a, v, (*polar(flat.FACE_IN / flat.COS - 1, turn), z + 1.5), f"steps down {flat.STEP} mm at the wall,\ntowards the mouth", (300, 70))
    crest = (flat.FACE_IN - flat.FIN) / flat.COS
    callout(a, v, (*polar(crest + 1, turn), z + 1), f"slit at the crest 1.5 mm at most:\nno riser needed. The next board stands\n{-s.step(flat.FIN):.1f} mm higher here", (860, 930))
    v = View((0, 0, 140), -90, 18, 320)
    b = shoot(_cut([p for p in _upright(cfg) if not p.stock], box(-130, 130, 0, 130, -10, 300)), [v])[0]
    callout(b, v, (0, flat.FACE_IN - 8, s.middle(4)), f"{flat.FINS} flat baffles, leaning {degrees(s.lean):.1f}\u00b0,\nmitred edge to edge", (300, 900))
    callout(b, v, (-40, 30, 1), "the removable cap closes the far end", (900, 930))
    return [("One mitre of the baffles, from the axis", a), ("Half of the barrel: stepped baffles, no loose part", b)]


def detail_cartridge(path: Path) -> Path:
    """Close-ups of what turns the cartridge and the drum."""
    cfg = PRESETS["stave_helical"]
    sorter = build_sorter(cfg, 0.0)
    drive = {n.label: n for n in sub(sorter, "shaft_and_drive").children}
    return sheet("Close-ups: cartridge, gear, drum motor, casters, sensor holder, bottom bearings and coupons  (mm)", [
        *_rear_tiles(cfg), *_gear_tiles(cfg), *_baffle_tiles(cfg), ("The only print of the feeder, on the bed", _printed_tile(cfg)),
        *_motor_tiles(cfg, sorter, drive), *_corner_tiles(cfg, sorter, drive), *_holder_tiles(cfg, drive, sub(sorter, "drum")), *_bottom_tiles(cfg, sorter, drive),
        _sheet_tile(cfg, "calibration_3mm", "DXF, calibration coupon of 3 mm", (100, 100)), _sheet_tile(cfg, "calibration_6mm", "DXF, calibration coupon of 6 mm", (100, 100))], path)


def detail_feeder(path: Path) -> Path:
    """What lies on the feeder plate: the drill template, the removable sub-plate, the room for V2's C1, the stands."""
    cfg = PRESETS["stave_helical"]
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
    v = View(on_plate(-135, 25), -90, 90, 570)
    a = shoot(plate + template, [v])[0]
    for i, text, at in ((0, "4 pilot holes of the sub-plate, M5", (430, 930)), (4, "3 pilot holes of C2", (170, 700)), (8, "3 pilot holes of C3", (190, 90))):
        callout(a, v, on_plate(*holes[i], 3), text, at)
    callout(a, v, on_plate(0, 0, 14), "three keys centre and square\nit in the chute opening", (990, 330))
    v = View(on_plate(-55, -20, 5), -60, 30, 270)
    b = shoot(plate + [s.moved(Pos(0, 0, 45)) if s.label in ("x", "y") else s for s in template], [v])[0]
    callout(b, v, on_plate(40, KEYS_AT, 52), "three halved keys drop through\nthe template into the opening", (860, 90))
    callout(b, v, on_plate(-115, 13, 3), "two dovetails join the halves", (330, 930))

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
    callout(c, v, on_plate(x, y), "holes 130 \u00d7 130 mm apart", (240, 930))

    # V2's C1 in plan over the same four bolts
    cx, cy = c1_on_the_bolts(cfg)["centre_x_y_mm"]
    cx -= cfg.chute_x
    v = View(on_plate(-100, 0), -90, 90, 740)
    names = {"C2": (190, 760), "C3": (190, 90), "C4": (1010, 90)}  # in the same places under both feeders
    round_c1 = [s for n in ("c2", "c3", "c4") for s in leaves(child(feeder, n), feeder.location)]
    d = shoot(plate + round_c1 + foot, [v])[0]
    draw = ImageDraw.Draw(d)
    for r, colour in ((120, ACCENT), (100, (20, 96, 107))):
        draw.line([v.pixel(on_plate(*(np.array(polar(r, q)) + (cx, cy)))) for q in range(0, 361, 5)], fill=colour, width=4)
    for n, spot in names.items():
        callout(d, v, tuple((feeder.location * Pos(*channel_center(cfg, n))).position), n, spot)
    callout(d, v, on_plate(cx, cy + 120), "body of C1, r 120", (1000, 330))
    callout(d, v, on_plate(cx - 100, cy), "circle of its legs, r 100", (250, 930))
    callout(d, v, (*SHELF_BOLTS[1], z), "four Ø5.5 holes for\nthe laptop shelf", (170, 420))

    middle = feeder.location * Pos(*((channel_center(cfg, "C2") + channel_center(cfg, "C3")) * 0.5))
    v = View((middle.position.X, middle.position.Y, z + 75), 60, 28, 430)
    clips = [s for n in ("c2", "c3") for s in leaves(child(feeder, n), feeder.location) if s.kind.endswith("_adapter")]
    e = shoot(stands + clips + plate, [v])[0]
    callout(e, v, tuple((feeder.location * Pos(*channel_center(cfg, "C2")) * Pos(0, 0, -60)).position), "crossed 6 mm birch panels", (900, 90))

    # The wires on top, from C4 to the slot, with the channels away
    x0, y0, _, _ = WIRE_SLOT
    deck = [s for s in leaves(child(sub(sorter, "frame"), "cable_saddles")) if s.bounding_box().max.Z > z + 1]
    shelf = list(leaves(child(sub(sorter, "electronics"), "laptop_stand")))
    v = View(on_plate(-230, 0), -90, 90, 700)
    f = shoot(plate + deck + stands + foot + shelf, [v])[0]
    draw, way = ImageDraw.Draw(f), [(x, y) for x, y, _ in DECK_SADDLES]
    for route, colour in (([(300, 262), (225, 268), (150, 225), (118, 90), (130, 40), *way, (x0, y0)], ACCENT), ([(5, 165), (-12, 95), (0, 54), (60, 42), (116, 24), way[0]], (20, 96, 107)),
                          ([(-10, -50), way[2]], (20, 96, 107)), ([(60, -190), way[3]], (20, 96, 107))):
        draw.line([v.pixel((*p, z + 9)) for p in route], fill=colour, width=4)
    callout(f, v, (*way[0], z + 7), "C4 and C3 join here", (960, 420))
    callout(f, v, (*way[2], z + 7), "C2 joins", (430, 420))
    callout(f, v, (*way[3], z + 7), "C1 or the cradle joins", (420, 930))
    callout(f, v, (x0, y0, z), "wire slot", (130, 930))
    callout(f, v, (-290, 100, z + 6), "laptop_shelf", (170, 90))
    v = View((*way[2], z), -60, 28, 62)
    near = box(way[2][0] - 26, way[2][0] + 26, way[2][1] - 20, way[2][1] + 20, z - 20, z + 20)
    g = shoot(_cut([*plate, *deck], near), [v])[0]
    callout(g, v, (*way[2], z + 7), "M3 \u00d7 16 from below,\nwasher and nut on the saddle", (330, 90))
    return sheet("On the feeder plate: drill template, sub-plate, stands, wires and the room for V2's C1  (mm)", [
        ("Drill template on the feeder plate, from above", a), ("How the template finds the chute opening", b),
        ("The bulk feeder comes off with its sub-plate", c), ("C2 to C4 where both feeders have them, and the room for V2's C1", d),
        ("Stands of C2 and C3", e), ("Way of the feeder wires over four saddles, channels away", f), ("cable_tie_saddle on top of the feeder plate", g),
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
        label, room = face.label.replace("hood_", "").replace("chute_", ""), bb.size.X * view.size[1] / view.height
        size = 22 if room > 13 * len(label) else 14
        if font(size).getlength(label) > room:  # one word to a line, so that it stays on its own piece
            label = label.replace("_", "\n")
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
    callout(h, v0, (30, -52, cfg.hub_step_z), f"hub_step, {cfg.hub_step_z:.0f} mm up", (250, 800))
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
    callout(b, v2, (40, 0, cfg.hub_step_z + 1.5), "hub_step", (345, 560))
    callout(b, v2, (17, 0, cfg.hub_step_z / 2), "hub_spacer", (345, 640))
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
    up += [s.moved(Location((0, 0, 48))) for s in leaves(drive["head_screws"]) if s.label.startswith("m3_nut")]
    v8 = View((0, 0, zb + 34), -40, 28, 175)
    x = shoot(low + up, [v8])[0]
    callout(x, v8, (30, -16, zb + 66), "holder: spigot, four M3 screws from below,\nnuts captive in its roof", (820, 930))
    callout(x, v8, (4, 0, magnet), "magnet in its cap", (180, 560))
    callout(x, v8, (12, -46, zb + 37), "pillars up to the gantry beam", (240, 930))
    callout(x, v8, (16.7, 19.9, zb + 13), "round register", (1040, 700))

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

    return sheet("Hub on the bare 2020 shaft, laser-cut bins and shaft head  (mm)", [
        ("Hub level with four of eight bins", a),
        ("The hub alone: plywood rings on two small collars", h),
        ("Section along a side wall: hook, ledge and tabs", b),
        ("45\u00b0 bin seen from the front", c),
        ("Normal full bin on a flat table, cut in half", tables[0]),
        ("Worst cases on a flat table: LEGO packed against the front", tables[1]),
        ("Section through the shaft head", e),
        ("Sensor holder lifted off its register", x),
        ("Assembly gauge between two levels", g),
        _sheet_tile(cfg, "bin_45deg_3mm", "DXF, upper 45\u00b0 bin", (300, 300)),
        _sheet_tile(cfg, "bin_30deg_bottom_3mm", "DXF, bottom 30\u00b0 bin", (400, 300)),
        ("Drum in plan, one quarter: dividers, ribs and shaft share a grid", q),
        _sheet_tile(cfg, "deck_ribs_6mm", "DXF, deck ribs", (400, 300)),
        _sheet_tile(cfg, "hub_rings_3mm", "DXF, rings of one hub", (400, 300))], path)


def _motor_tiles(cfg: SorterConfig, sorter, drive):
    """The motor bracket and its belt tensioner: from above, from below, from outside and cut."""
    low, face = bracket_z(cfg)
    names = ("motor_bracket", "motor_shim", "gt2_belt", "pulley_20t", "bracket_screws", "belt_tensioner")
    base = [s for n in names for s in leaves(drive[n])]
    beams = [s for s in leaves(sub(sorter, "frame")) if s.label.startswith(("post", "base_beam"))]
    motor = [s for n in ("drum_nema17", "motor_bolts") for s in leaves(drive[n])]
    foot = cfg.feet  # underside of the frame
    corner = box(-345, -165, -345, -165, foot - 5, foot + 140)

    def at(u, v, z):
        """Point `u` mm from the drum axis along the belt axis and `v` mm beside it."""
        return (*_plan(u, v), z)

    centre = cfg.motor_offset * 2**0.5
    v1 = View((-255, -255, foot + 60), -90, 90, 200)
    a = shoot(_cut([s for s in base if s.label != "motor_shim"] + beams, corner), [v1])[0]
    callout(a, v1, at(centre + 15.5, -15.5, face), f"four M3 slots, \u00b1{cfg.belt_slot_travel:.0f} along the belt", (330, 930))
    callout(a, v1, at(centre - 20, 0, low), "slot for shaft and pulley", (860, 90))
    callout(a, v1, (-320, -214, foot + 30), "four M5 screws,\ntwo in each beam", (150, 250))

    v2 = View((-262, -262, foot + 52), 28, -38, 195)
    b = shoot(_cut(base, corner) + motor, [v2])[0]
    callout(b, v2, (-275, -218, foot + 42), "edge rib, one on each leg", (930, 930))
    callout(b, v2, at(centre + 15.5, 15.5, low - 6), "slide: two motor screws go through it", (330, 930))
    callout(b, v2, at(centre - 15.5, -15.5, low - 1), "wide washers over the slots", (900, 90))

    # from outside, with a 4 mm key in the screw
    seat = tensioner_axis(cfg)
    key = part(seat * cyl(2.3, 6, 90), "key", "print_flap")
    outside = [s for s in leaves(sub(sorter, "frame"))
               if s.label.startswith(("post", "base_beam", "corner_bracket"))]
    v3 = View((-290, -290, foot + 68), -146, 20, 190)
    c = shoot(_cut(base + outside, corner) + motor + [key], [v3])[0]
    callout(c, v3, (seat * Pos(0, 0, 70)).position, "4 mm key goes straight in,\npast the corner post", (300, 930))
    callout(c, v3, at(centre, 0, face + 30), "NEMA 17, 42.3 mm square", (930, 90))
    callout(c, v3, at(centre + 21.2, 12, face - 1.5), "3 mm birch shim", (180, 250))

    # cut on the belt axis: the belt between wheel, ribs and bracket
    drum = [s for s in leaves(sub(sorter, "drum")) if s.label.startswith(("drive_wheel", "deck_rib", "bottom_deck", "bottom_collar"))]
    v4 = View(at(330, 0, foot + 56), 135, 0, 150, (1200, 1000))
    air = shoot(_cut(base + motor + outside + drum, beside(20, 470, -130, 0, foot - 5, foot + 150)), [v4])[0]
    belt_low, belt_top = cfg.belt_z
    callout(air, v4, at(centre, 0, face + 25), "NEMA 17", (760, 90))
    callout(air, v4, at(centre, 0, belt_low + 3), "20T pulley, belt in its middle", (860, 930))
    callout(air, v4, at(340, 0, belt_top), "GT2 belt, raised", (380, 930))
    # cut on the axis of the drum, at the rim of the wheel
    r = cfg.wheel_teeth / pi
    v5 = View((r - 3, 0, (belt_low + belt_top) / 2), -90, 0, 34)
    rim = shoot(_cut([*base, *drum], box(r - 40, r + 30, 0, 40, foot + 20, foot + 100)), [v5])[0]
    dimension(rim, v5, (r + 0.7, 0, cfg.wheel_z + 3), (r + 0.7, 0, belt_low), f"{belt_low - cfg.wheel_z - 3:.1f}", (90, 0))
    dimension(rim, v5, (r + RIM_REACH, 0, cfg.wheel_top - WHEEL_RIM), (r + RIM_REACH, 0, cfg.wheel_top), f"rim {WHEEL_RIM}", (330, 0))
    dimension(rim, v5, (r + 0.7, 0, belt_top), (r + 0.7, 0, cfg.wheel_top), f"{cfg.wheel_top - belt_top:.1f} to the ribs", (150, 0))
    callout(rim, v5, (r + 0.7, 0, (belt_low + belt_top) / 2), "belt, 10 wide", (950, 600))
    return [("Drum motor bracket from above, motor and shim removed", a), ("From below: ribs, wide washers and slide", b),
            ("Belt tensioner from outside the frame, key in place", c), ("Cut along the belt: motor, pulley and belt", air),
            ("Air over and under the belt, at the rim of the wheel", rim)]


def _corner_tiles(cfg: SorterConfig, sorter, drive):
    """What stands round the drum: the guard of the belt, a caster under its corner plates, and the electronics plate."""
    frame, foot, half = list(leaves(sub(sorter, "frame"))), cfg.feet, cfg.frame_half + cfg.ext / 2
    profiles = [s for s in frame if s.kind in ("post", "base_beam", "corner_bracket", "t_slot_screw")]
    unit = [s for n in ("motor_bracket", "motor_shim", "drum_nema17", "gt2_belt", "pulley_20t") for s in leaves(drive[n])]
    top = next(s for s in unit if s.kind == "motor_bracket").bounding_box().max.Z
    v = View((-245, -245, foot + 50), 20, 40, 230)
    a = shoot(_cut(unit + profiles, box(-345, -130, -345, -130, foot - 5, foot + 140)), [v])[0]
    callout(a, v, (*_plan(311, 0), top), "belt guard, one with motor_bracket:\nits plate reaches 5.5 mm from the ring", (330, 900))
    callout(a, v, (*_plan(320, 26), top - 14), "4 mm skirt on either side", (900, 90))

    casters = [s for s in frame if s.kind.startswith(("caster", "m5_cap", "m5_locknut", "m5_washer")) and s.center().Z < foot + 10]
    v = View((40 - half, 40 - half, foot - 18), -120, 16, 170)
    b = shoot(_cut(casters + profiles, box(-345, -215, -345, -215, -1, foot + 50)), [v])[0]
    callout(b, v, (40 - half, -half, foot - 3), "two equal caster_plate, 6 mm", (330, 90))
    callout(b, v, (50 - half, -half, foot - 9), "M5 \u00d7 16, flush, through both into the slots", (880, 930))
    callout(b, v, (63 - half, 45 - half, 14), "\u00d840 PU wheel with total lock", (300, 930))

    v = View((-half, -130, cfg.under_plate - 150), 0, 0, 360)
    c = shoot([s for s in frame if s.kind in ("post", "top_beam", "electronics_plate", "cable_clip_2020", "t_slot_screw") and s.bounding_box().max.X < -200], [v])[0]
    low = cfg.under_plate - 1 - 296
    callout(c, v, (-half, 96 - half, low + 185), "mini-PC: VESA 75 or 100,\nRaspberry Pi 5, Orange Pi 5", (280, 560))
    callout(c, v, (-half, 300 - half, low + 195), "control board", (930, 560))
    callout(c, v, (-half, 120 - half, low + 55), "slots for zip ties round the supply", (330, 930))
    return [("Belt guard over the drum motor's belt", a), ("Caster under its two bolted corner plates", b), ("Electronics plate, seen from the drum", c)]


def _holder_tiles(cfg: SorterConfig, drive, drum):
    """The holder of the AS5600: from above, from below, and cut through two of its screws."""
    parts = [s for n in ("as5600_holder", "as5600_module", "head_screws") for s in leaves(drive[n]) if "t_slot" not in s.label and s.kind != "m5_washer"]
    housing = [s for n in ("bearing_housing", "bearing_6807") for s in leaves(drive[n])]
    top = next(s for s in parts if s.label == "as5600_holder").bounding_box().max.Z
    v = View((0, 0, top - 5), -52, 48, 92)
    a = shoot(parts, [v])[0]
    x, y = HOLDER_SCREWS[2]
    callout(a, v, (x, y, top), "M3 nut captive in the roof", (960, 900))
    callout(a, v, (8.75, 8.75, top + 4), "M3 \u00d7 10 from below hold the board", (900, 90))
    callout(a, v, (-25, -20, top), "closed roof, 3 mm", (230, 90))
    v = View((0, 0, top - 6), -52, -48, 92)
    b = shoot([s for s in parts if "csk" not in s.label], [v])[0]
    callout(b, v, (0, 0, top - 2), "pocket for the chip and the magnet", (600, 90))
    callout(b, v, (23, -10, top - 17), "round spigot sets the centre", (930, 930))
    v = View((0, y, top - 12), -90, 0, 82)
    c = shoot(_cut(parts + housing, box(-60, 60, y, 60, top - 60, top + 10)), [v])[0]
    callout(c, v, (x, y, top - 1), "nut on a 45\u00b0 seat,\nunder the top", (1010, 90))
    callout(c, v, (-x, y, top - 25), "M3 \u00d7 35 from below", (230, 930))
    turned = [s.moved(Location((0, 0, 0), (0, 0, -45))) for s in [*parts, *housing, *(s for s in leaves(drum) if s.kind in ("magnet_cap", "encoder_magnet"))]]
    v = View((0, 0, top - 3), -90, 0, 38)
    d = shoot(_cut(turned, box(-60, 60, 0, 60, top - 30, top + 10)), [v])[0]
    callout(d, v, (12.4, 0, top + 2.8), "M3 \u00d7 10, washer and nut", (960, 90))
    callout(d, v, (12.4, 0, top - 2.5), "head flush with the ceiling,\n1 mm over the magnet cap", (900, 930))
    callout(d, v, (0, 0, top - 4), "magnet", (250, 930))
    return [("AS5600 holder from above", a), ("AS5600 holder from below", b), ("Cut through two screws of the holder", c),
            ("Cut through the two screws of the AS5600 board", d)]


def _bottom_tiles(cfg: SorterConfig, sorter, drive):
    """The two bearings under the drive wheel: cut on the axis of the drum, across the corner of the foot, and apart."""
    still = [*leaves(drive["bottom_bearings"]), *(s for s in leaves(drive["base_bolts"]) if s.kind.startswith("m5")),
             next(s for s in leaves(sub(sorter, "frame")) if s.kind == "base_board")]
    square = Location((0, 0, 0), (0, 0, -cfg.upper_index_deg))  # the drum as it stands at 0 deg
    turning = [s.moved(square) for s in leaves(sub(sorter, "drum")) if s.kind in ("drive_wheel_188t", "bottom_collar")]
    shaft = part(shaft_whole(sorter).moved(square) & box(-20, 20, -20, 20, 0, cfg.deck_top - 2), "shaft_2020", "aluminium")
    top, low = thrust_z(cfg), bottom_bearing_z(cfg)
    v = View((0, 0, 110), -90, 0, 80)
    a = shoot(_cut([*still, *turning, shaft], box(-70, 70, 0, 80, 80, 140)), [v])[0]
    callout(a, v, (-22, 0, top - 2), "51107, carries the drum:\nupper race turns, lower one stands", (260, 860))
    callout(a, v, (20.5, 0, low + 4), "6807-2RS, beside the belt:\npull of the belt only", (960, 860))
    callout(a, v, (18.5, 0, top + 0.6), "bottom_collar, 1.2 mm: on the inner ring only", (780, 950))
    callout(a, v, (-15, 0, 112), "journal, one with the wheel", (260, 70))
    callout(a, v, (29, 0, 106), "bottom_bearing_housing", (980, 70))
    turned = [s.moved(Location((0, 0, 0), (0, 0, -45))) for s in [*still, *turning, shaft]]
    v = View((30, 0, 104), -90, 0, 62)
    b = shoot(_cut(turned, box(-20, 85, 0, 80, 80, 140)), [v])[0]
    callout(b, v, (45.25, 0, 90), "M5 \u00d7 16 from below, nut held in the foot", (860, 930))
    callout(b, v, (49.2, 0, 91), "\u00d89.5 hole in the board under a wide washer:\n2 mm each way to centre on the drum", (900, 60))
    lift = {"drive_wheel_188t": 95, "bottom_collar": 32, "bearing_6807": 48, "bottom_bearing_housing": 18, "bearing_51107": 0}
    v = View((0, 0, 162), -60, 22, 185)
    c = shoot([s.moved(Location((0, 0, lift[s.kind]))) for s in _cut([*still, *turning], box(-120, 120, 0, 120, 60, 140)) if s.kind in lift], [v])[0]
    return [("Bottom bearings, cut on the axis of the drum", a), ("The same across a corner of the foot", b), ("Apart: bearing, housing, collar, bearing, wheel", c)]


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
    foot = cfg.feet  # underside of the frame
    section = _cut(near, box(-40, 345, 0, 330, foot - 5, foot + 550))
    v1 = View((170, 0, foot + 275), -90, 0, 590)
    a = shoot(section + balls([p for p in ball if p.Z < foot + 535], 48, 6), [v1])[0]
    lo, hi = cfg.chute_x - cfg.chute_inner / 2, cfg.chute_x + cfg.chute_inner / 2
    dimension(a, v1, (lo, 0, foot + 490), (hi, 0, foot + 490), "90 clear", (0, 0))
    callout(a, v1, (x + 60, 0, z + 55), "flap open against outer wall", (980, 560))
    callout(a, v1, (90, 0, zl + 6), f"bin, level {level}", (150, 620))
    callout(a, v1, (165, 0, zl + 212), "straight roof", (330, 300))
    callout(a, v1, (200, 0, cfg.deck_top - 12), "deck ribs", (330, 960))

    v2 = View((160, 0, zl + 115), 212, 16, 400)
    b = shoot(chute, [v2])[0]
    end = hood_roof(cfg)[0][-1]
    callout(b, v2, (170, 20, zl + 224), "one straight roof", (850, 90))
    callout(b, v2, (150, -51, zl + 125), "side cheek", (930, 760))
    callout(b, v2, (110, 0, zl + 150), "hood_visor", (200, 250))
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
    callout(c, v3, (161, 0, zl + 212), "roof parallel to the bin above", (330, 60))
    _, visor = hood_visor(cfg)
    middle = (Vector(*visor[0]) + Vector(*visor[1])) / 2
    callout(c, v3, (middle.X, 0, zl + middle.Y), "hood_visor: throws what bounces\nback into the bin", (300, 250))
    callout(c, v3, tuple(ball[-1]), "\u00d848 test ball", (250, 930))

    # Bottom ring with bins lifted off, to show floors and locating rings
    bottom = build_sorter(cfg, cfg.bottom_index_deg)
    ring = child(sub(bottom, "drum"), "bottom_ring")
    base = sub(bottom, "drum").location
    keep = [s for c_ in ring.children if c_.label in (
        "bottom_deck", "deck_ribs", "deck_locators", *(f"bin_B_{i}" for i in (2, 3, 4)))
            for s in leaves(c_, base)]
    lifted = [s.moved(Location((0, 0, 110))) for s in leaves(child(ring, "bin_B_5"), base)]
    v7 = View((25, 90, foot + 115), -45, 52, 740)
    k = shoot(keep + lifted, [v7])[0]
    callout(k, v7, polar3(166, 165, cfg.deck_top + 3), "locating rings, 3 high, hold\na bin from under its raised floor", (205, 60))
    callout(k, v7, polar3(229, 38, cfg.deck_top + 7), "floors without holes", (960, 90))
    turn = cfg.bottom_index_deg + GRID_ORIGIN_DEG
    callout(k, v7, polar3(284, turn, cfg.deck_top + 3), "rib tabs key the rings\nto the deck", (1010, 900))

    # Ball of 80 mm in the bottom bin
    near = [s for n in names for s in leaves(sub(bottom, n))]
    v8 = View((215, 0, foot + 180), -90, 0, 300)
    m = shoot(_cut(near, box(60, 345, 0, 330, foot - 5, foot + 335)) + balls(ball_path_bottom(cfg, 80)[-45:], 80, 3), [v8])[0]
    callout(m, v8, (cfg.chute_x, 0, cfg.deck_top + 47), "\u00d880 test ball on the floor", (330, 90))
    callout(m, v8, (161, 0, cfg.deck_top + 1.5), "locating ring under the floor", (330, 960))

    under = [s for s in near if not s.label.startswith(("base_", "m5", "t_slot"))
             and s.bounding_box().max.Z < cfg.lowest_upper_z - 1 and s.mat != "steel"]
    under += [s for s in near if s.label == "shaft_2020"]
    v5 = View((0, 0, foot + 50), 60, -40, 640)
    e = shoot([s for s in under if not s.label.startswith(("caster", "corner_bracket", "cable_clip"))], [v5])[0]
    callout(e, v5, polar3(230, GRID_ORIGIN_DEG + 90 + cfg.bottom_index_deg, cfg.deck_top - 12),
            f"{deck_sides(cfg)} ribs, one under every bin wall", (300, 90))
    callout(e, v5, (-138, -177, cfg.wheel_z + 4), f"GT2 belt, {cfg.belt_width:.0f} wide", (300, 930))

    # Plan view just below the chute exit, drum turned to serve a bottom bin
    zc = cfg.chute_bottom_z
    v4 = View((222, 0, 0), -90, 90, 260)
    d = shoot(_cut(near, box(60, 345, -160, 160, foot - 5, zc + 6)), [v4])[0]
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
    callout(s1, v9, (x + 2, 60, z + 6), "crank arm, its grub screw\non the flat of the D-shaft", (930, 130))
    callout(s1, v9, (x + 11, 63, z + 13.5), "pushrod", (600, 90))
    callout(s1, v9, (x + 45, 104, z + 12), "MG995 on two posts", (250, 930))
    callout(s1, v9, (x - 20, 51, z - 12), "cheek laps the chute side", (960, 900))

    cut = _cut([s for v in parts.values() for s in v], box(x - 60, x + 90, -80, 110, z - 40, z + 0.01))
    v10 = View((x + 20, 15, z), -90, 90, 150)
    s2 = shoot(cut, [v10])[0]
    callout(s2, v10, (x, 34, z), "D-shaft \u00d83 \u00d7 40, 20 mm of it\nin a blind D-socket", (640, 330))
    callout(s2, v10, (x, -40, z), "dowel pin \u00d83 \u00d7 20", (260, 760))
    callout(s2, v10, (x, 46.5, z), "flanged bushing in a \u00d87 seat", (240, 200))
    callout(s2, v10, (x, -52, z), "collar", (250, 930))
    callout(s2, v10, (x + 49, 59, z), "servo horn", (930, 200))

    # The closed flap with its pivots pulled out, and a cut through the socket of the D-shaft
    xc, zc1 = cfg.chute_x + hinge(cfg, 1)[0], hinge(cfg, 1)[1]
    flap = parts["flap_1"]
    pulled = [s.moved(Pos(0, next((d for k, d in (("pivot_shaft", 45), ("pivot_pin", -26), ("rod_collar", -26), ("crank_arm", 10)) if s.kind.startswith(k)), 0), 0))
              for s in flap if not STOCK_CODE.fullmatch(s.kind)]
    v15 = View((xc, 8, zc1 + 34), 208, 14, 165)
    s6 = shoot(pulled, [v15])[0]
    callout(s6, v15, (xc, 92, zc1), "D-shaft \u00d83 \u00d7 40 as sold:\n20 mm go into the flap", (260, 930))
    callout(s6, v15, (xc, 70, zc1 + 5), "crank arm", (200, 480))
    callout(s6, v15, (xc, -66, zc1), "dowel pin \u00d83 \u00d7 20\nand its collar", (980, 930))
    callout(s6, v15, (xc - 2, 5, zc1 + 40), "sliding face without a hole", (640, 90))
    v16 = View((xc, 30, zc1 + 3), -90, 0, 24)
    s7 = shoot(_cut(flap, box(xc - 20, xc + 20, 30, 40, zc1 - 15, zc1 + 25)), [v16])[0]
    callout(s7, v16, (xc - D_FLAT, 30, zc1), "flat towards the drum", (230, 850))
    callout(s7, v16, (xc + 2.2, 30, zc1), "1.5 mm of PETG all round", (930, 850))
    # The outer wall and the ears of the left side
    zt = tie_heights(cfg)[1]
    back = [s for v in parts.values() for s in v if s.label.startswith(("chute", "servo"))]
    v17 = View((cfg.chute_x + 50, 45, zt), 40, 18, 330)
    s8 = shoot(back, [v17])[0]
    callout(s8, v17, (cfg.chute_x + 58, 48, zt), "ears with slot pairs, 5 \u00d7 2.5 mm:\nservo wires go up outside the bore", (235, 620))
    callout(s8, v17, (cfg.chute_x + 61, -8, cfg.under_plate - 65), "zip-tie ears\nof the bracket", (150, 90))

    # The lowest mouth comes off first, with its flap open; the fastening behind the chute
    apart = [s for k, v in parts.items() if k != f"hood_{level}" for s in v]
    apart += [s.moved(Location((-75, 0, 0))) for s in parts[f"hood_{level}"] if s.label.startswith("hood")]
    v11 = View((165, 0, zl + 150), 232, 14, 330)
    s3 = shoot(apart, [v11])[0]
    callout(s3, v11, (186, -48, z - 20), "sill tabs drop into notches", (930, 900))
    callout(s3, v11, (x - 75, -51, z), "slot round the pivot pin", (260, 930))
    chute_leaves = [s for v in parts.values() for s in v]
    everything = [s for n in ("frame", "chute") for s in leaves(sub(sorter, n))]
    v12 = View((250, 0, cfg.under_plate - 45), 48, -24, 230)
    s4 = shoot([s for s in everything if not s.label.startswith("feeder")], [v12],
               [s for s in everything if s.label == "feeder_plate"])[0]
    callout(s4, v12, (250, 65, cfg.under_plate - 5), "flange, screwed to the feeder plate\n(translucent)", (860, 90))
    callout(s4, v12, (300, 16, cfg.under_plate - 70), "bracket on the chute post,\nwith two ears for zip ties", (900, 930))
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
        ("Flap with both stub pivots pulled out along the hinge", s6),
        ("Cut through the socket: the flat carries the torque", s7),
        ("Way of the servo wires, from outside", s8),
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
        _sheet_tile(cfg, "hub_assembly_gauge_3mm", "DXF, four assembly gauges and two shims", (400, 300))], path)


def detail_electronics(path: Path) -> Path:
    """The four choices of host and controller on the same plate, their covers, the room round them, the shelf of the laptop,
    the converter of the servos, and what holds the wires."""
    cfg = PRESETS["stave_helical"]
    face, tiles = plate_face(cfg), []

    def at(u, v, w=0.0):
        return tuple(face.from_local_coords((u, v, w)))

    middle, elsewhere = at(198, 148, 20), ("cameras", "laptop_ref", "laptop_stand", "servo_buck")

    def on_the_plate(node, covered=True):
        return [s for n in node.children if n.label not in elsewhere and (covered or n.label not in ("controller_box", "opi_cover")) for s in leaves(n)]

    hosts = {"laptop_5axis": "bay of the host stays free:\nthe laptop is on its shelf", "opi_5axis": "Orange Pi 5",
             "minipc_5axis": "mini-PC on its VESA plate", "opi_dual_pico": "Orange Pi 5"}
    for name, host in hosts.items():
        sorter = build_sorter(cfg.with_(electronics=name))
        frame = sub(sorter, "frame")
        plate = [s for s in leaves(child(frame, "electronics"), frame.location)]
        units = on_the_plate(sub(sorter, "electronics"), False)
        v = View(middle, 24, 24, 400)
        image = shoot(plate + units, [v])[0]
        callout(image, v, at(*HOST, 12 if "opi" in name else 44 if "mini" in name else 0), host, (290, 130))
        callout(image, v, at(*PSU, 35), "24 V 120 W supply, room for a\nright-angle mains plug", (250, 930))
        callout(image, v, at(PSU[0] + 30, 17.5, 32), "psu_cradle: ledge and two cheeks", (640, 960))
        callout(image, v, at(HUB[0], HUB[1], 18), "USB hub, ports down", (1050, 960))
        callout(image, v, at(*BUCK, 12), "24 to 5 V, 5 A,\nlogic and host", (1080, 760))
        callout(image, v, at(*PORT, 22 if "laptop" in name else 0), "panel USB port" if "laptop" in name else "D-type cutout, open", (520, 40))
        if name == "opi_dual_pico":
            callout(image, v, at(*PICOS[0], 10), "2 \u00d7 SKR Pico, drivers on board", (800, 90))
            callout(image, v, at(*PICOS[1], 10), "2 \u00d7 SKR Pico, drivers on board", (800, 90))
        else:
            callout(image, v, at(BOARD[0], BOARD[1] + 22, 32), "5-axis mainboard, 5 \u00d7 TMC2209", (800, 90))
            callout(image, v, at(*SERVOS, 18), "PCA9685", (600, 480))
        grams = sum(solid_props(s, MATERIALS[s.mat].density).mass for s in on_the_plate(sub(sorter, "electronics"))) * 1000
        tiles.append((f"{ELECTRONICS_CONFIGS[name]}, covers off: {grams:.0f} g on the plate with them", image))

    tiles += _cover_tiles(cfg, at, middle, on_the_plate)

    sorter = build_sorter(cfg)
    electronics, frame, feeder = (sub(sorter, n) for n in ("electronics", "frame", "feeder"))
    units = on_the_plate(electronics)
    left = box(-500, 0, -400, 400, 60, 730)
    near = _cut([*leaves(sub(sorter, "drum")), *(s for s in leaves(frame) if not s.kind.startswith(("corner", "t_slot", "m5", "cable")))],
                left.intersect(box(-500, 0, -345, 400, 60, 730))[0])
    v = View((-190, 0, 400), -90, 0, 700)
    a = shoot([*near, *units], [v])[0]
    x, low = face.origin.X, face.origin.Z
    ring = cfg.deck_top + cfg.bottom_wall_height
    dimension(a, v, (x, 0, 470), (-cfg.drum_outer_radius, 0, 470), f"{-x - cfg.drum_outer_radius:.0f}", (0, 0))
    dimension(a, v, (x + 12, 0, ring), (x + 12, 0, low), f"{low - ring:.0f} above the bottom ring", (0, 0))
    deep = max(s.bounding_box().max.X for s in units)
    dimension(a, v, (deep, 0, 640), (-cfg.drum_outer_radius, 0, 640), f"{-deep - cfg.drum_outer_radius:.0f}", (0, 0))
    tiles.append(("From \u2212Y: plate to drum, controller box to drum, and plate to bottom ring", a))

    v = View(at(PORT[0], PORT[1] + 25, -6), 205, 18, 230)
    hub = [s for s in units if not s.kind.startswith("m3")] + [s for s in leaves(electronics) if s.kind.startswith(("usb_panel", "laptop"))]
    p = shoot([*hub, *(s for s in units if re.fullmatch("m3_(csk|cap)_16", s.kind)), *(s for s in leaves(frame) if s.kind in ("post", "top_beam", "electronics_plate", "feeder_plate"))], [v])[0]
    callout(p, v, at(*PORT, -9), "usb_panel_port, drawn with USB-C;\nUSB-B is the safer choice", (330, 900))
    callout(p, v, at(*SWITCH, -9), "24 V master switch, KCD1", (900, 160))
    tiles.append(("Panel USB port and 24 V switch under the laptop, from outside the machine", p))

    laptop = [s for s in leaves(electronics) if is_reference(s)]
    boards = [s for s in leaves(frame) if s.kind in ("feeder_plate", "electronics_plate")]
    c2 = [s for n in ("c2", "c2_stand") for s in leaves(child(feeder, n), feeder.location)]
    weight = sum((solid_props(s, MATERIALS[s.mat].density) for s in laptop[1:]), solid_props(laptop[0], MATERIALS["laptop"].density))
    top, cog, edge = cfg.feeder_plate_top, weight.cog, -cfg.frame_half - cfg.ext / 2
    stand = list(leaves(child(electronics, "laptop_stand")))
    v = View((-210, 0, top + 95), -90, 0, 420)
    b = shoot([*laptop, *stand, *boards, *c2], [v])[0]
    dimension(b, v, (edge, 0, top - 30), (cog.X, 0, top - 30), f"{cog.X - edge:.0f}", (0, 60))
    callout(b, v, tuple(cog), "centre of gravity,\ninside the edge of the plate", (300, 330))
    front, back = SHELF[0]
    dimension(b, v, (front, 0, top), (back, 0, top), f"{back - front:.0f} shelf under the whole base", (0, 230))
    callout(b, v, (front + 7, 0, top + 11), "laptop_lip, 6 mm proud", (190, 440))
    callout(b, v, (SHELF_BOLTS[0][0], 0, top - 14), "4 \u00d7 M5 \u00d7 25, flush,\nlocknuts below", (820, 760))
    screen, rim = laptop[1].bounding_box().max.X, min(s.bounding_box().min.X for s in c2)
    callout(b, v, (screen, 0, top + 200), f"{rim - screen:.1f} mm to C2", (520, 120))
    tiles.append(("14 inch laptop, for its size only, on its bolted shelf, from \u2212Y", b))

    v = View((-130, -40, top + 60), -90, 90, 720)
    c = shoot([*laptop, *stand, *boards, *leaves(feeder)], [v])[0]
    callout(c, v, (-275, -210, top), "wire slot stays free", (250, 930))
    callout(c, v, (-300, 20, top + 15), "laptop faces \u2212X", (190, 90))
    tiles.append(("The same from above, with the stave cartridge", c))

    spot = Vector(*channel_center(cfg, "C2")) + Vector(cfg.chute_x, 0, top)
    half = box(spot.X - 200, spot.X + 200, spot.Y, spot.Y + 200, spot.Z - 5, spot.Z + 230)
    v = View((spot.X, spot.Y, spot.Z + 110), -90, 8, 260)
    camera = [s for s in leaves(electronics) if s.kind.startswith("C2_camera")]
    d = shoot([*_cut([s for s in c2 if s.kind in ("C2_stator", "C2_rotor", "C2_camera_ring", "C2_camera_mast")], half), *camera], [v])[0]
    dimension(d, v, (spot.X - 90, spot.Y, spot.Z + 18), (spot.X - 90, spot.Y, spot.Z + 186), "168 lens to rotor", (0, 0))
    callout(d, v, (spot.X, spot.Y, spot.Z + 204), "OV9732 module, lens down,\nin the middle of the ring", (860, 90))
    tiles.append(("Camera in the ring of C2, cut open", d))
    tiles += _servo_buck_tiles(cfg, sorter) + _wire_tiles(cfg, sorter)
    tiles += [_sheet_tile(cfg, "electronics_plate_6mm", "DXF, one plate for all four", (400, 300)),
              _sheet_tile(cfg, "electronics_box_3mm", "DXF, controller box, servo converter", (400, 300)),
              _sheet_tile(cfg, "laptop_shelf_6mm", "DXF, only with a laptop", (400, 300)),
              _sheet_tile(cfg.with_(electronics="opi_5axis"), "opi_box_3mm", "DXF, only with an Orange Pi 5", (400, 300))]
    return sheet("Electronics: four choices on one plate, covers, laptop shelf, servo converter, wires and camera  (mm)", tiles, path)


def _cover_tiles(cfg: SorterConfig, at, middle, on_the_plate) -> list:
    """Both covers in place, taken off, and the controller box cut through its fan."""
    sorter = build_sorter(cfg.with_(electronics="opi_5axis"))
    frame, node = sub(sorter, "frame"), sub(sorter, "electronics")
    plate = list(leaves(child(frame, "electronics"), frame.location))
    v = View(middle, 24, 24, 400)
    a = shoot(plate + on_the_plate(node), [v])[0]
    (u, w), us = FAN, BOX[0]
    callout(a, v, at(u, w, 50), "4010 fan, 24 V, blows\non the drivers", (1010, 90))
    callout(a, v, at(us[0] + 4.7, 98, 50), "4 \u00d7 M3 \u00d7 12 on washers\nopen each lid from the front", (420, 945))
    callout(a, v, at(232, 125, 50), "vents 4 mm wide", (960, 960))
    callout(a, v, at(HOST[0], HOST[1] + 10, 33), "opi_cover", (290, 130))
    callout(a, v, at(154, 185, 12), "Ethernet and USB", (300, 700))

    names = ("controller_box", "opi_cover")
    lids = [s for n in names for s in leaves(child(node, n)) if s.kind.endswith("_lid") or s.kind.startswith("fan")]
    screws = [s for n in names for s in leaves(child(node, n)) if s.kind == "m3_cap_12"]
    walls = [s for n in names for s in leaves(child(node, n)) if s.kind.startswith(names) and not s.kind.endswith("_lid") or s.kind == "m3_nut" and s.center().X < at(0, 0, 45)[0]]
    v = View(at(215, 165, 50), 40, 24, 430)
    b = shoot([*plate, *on_the_plate(node, False), *walls, *(s.moved(Pos(110, 0, 0)) for s in lids), *(s.moved(Pos(150, 0, 0)) for s in screws)], [v])[0]
    callout(b, v, tuple(max((s.center() for s in screws), key=lambda c: (c.Y, c.Z)) + Vector(150, 0, 0)), "out with four screws, and the lid\ncomes off with its fan", (960, 90))
    callout(b, v, at(294, 271, 47), "walls stay: tabs in closed slots, no glue", (480, 32))

    v = View(at(u, w - 32, 22), 0, 90, 210)
    level = at(0, w)[2]
    drum = [s for s in leaves(sub(sorter, "drum")) if s.bounding_box().max.Z > level]
    c = shoot(_cut([*plate, *on_the_plate(node), *drum], box(-340, 60, -330, 80, level - 90, level)), [View((-250, u - 330, level), -90, 90, 210)])[0]
    v = View((-250, u - 330, level), -90, 90, 210)
    dimension(c, v, (at(0, 0, 0)[0], 60, level), (at(0, 0, 50)[0], 60, level), "50", (0, 0))
    callout(c, v, at(u, w, 42), "fan under the lid", (900, 420))
    callout(c, v, at(u, w, 26), "heatsinks of the TMC2209", (900, 620))
    callout(c, v, at(u, w, -3), "electronics_plate", (190, 90))
    return [("Orange Pi 5 with both covers on", a), ("Both lids taken off from the front", b), *_box_plan(cfg, at),
            ("Controller box cut level with the fan, from above", c), ("Lower plate: cradle, coil of the 24 V lead and hub", _supply_tile(cfg, at))]


def _box_plan(cfg: SorterConfig, at) -> list:
    """Both controllers in the open box, square on, with the room round their terminals."""
    tiles, inner = [], ((BOX[0][0] + 6.2, BOX[0][1] - 6.2), (BOX[1][0] + 6.2, BOX[1][1] - 6.2))
    for name, title in (("opi_5axis", "5-axis board"), ("opi_dual_pico", "two SKR Pico")):
        sorter = build_sorter(cfg.with_(electronics=name))
        node, plate = sub(sorter, "electronics"), list(leaves(child(sub(sorter, "frame"), "electronics"), sub(sorter, "frame").location))
        walls = [s for s in leaves(child(node, "controller_box")) if re.fullmatch("controller_box_(left|right|top|bottom)", s.kind)]
        v = View(at(294.5, 180, 0), 0, 0, 215)
        image = shoot([*(s for s in plate if s.kind == "electronics_plate"), *walls, *(s for n in node.children if n.label.startswith(("mainboard", "tmc", "pca", "skr", "buck")) for s in leaves(n))], [v])[0]

        def across(a, b, high=30):
            gap = abs(b[0] - a[0]) + abs(b[1] - a[1])
            dimension(image, v, at(*a, high), at(*b, high), f"{gap:.1f}", (0, 0))

        (u, w), (left, right), (low, top) = BUCK, *inner
        across((u + 30, w + 4), (right, w + 4))
        across((u + 6, low), (u + 6, w - 11))
        if name == "opi_dual_pico":
            across((PICOS[0][0], PICOS[0][1] + 43), (PICOS[0][0], top))
            across((PICOS[0][0] + 24.5, PICOS[0][1] + 24), (PICOS[1][0] - 24.5, PICOS[1][1] + 24))
            across((left, PICOS[0][1] + 24), (PICOS[0][0] - 24.5, PICOS[0][1] + 24))
            across((u, w + 11), (u, PICOS[1][1] - 42))
        else:
            across((BOARD[0], BOARD[1] + 41), (BOARD[0], top))
            across((left, SERVOS[1] - 8), (SERVOS[0] - 21.5, SERVOS[1] - 8))
            across((SERVOS[0] + 21.5, SERVOS[1] - 6), (u - 30, SERVOS[1] - 6))
            across((SERVOS[0], SERVOS[1] + 12), (SERVOS[0], BOARD[1] - 42))
            across((SERVOS[0] + 16, low), (SERVOS[0] + 16, SERVOS[1] - 12))
        tiles.append((f"Room round terminals and pins, {title}", image))
    return tiles


def _supply_tile(cfg: SorterConfig, at):
    """The lower half of the plate, with the mains plug, the 24 V lead and its coil drawn by hand: none of them is modelled."""
    sorter = build_sorter(cfg)
    frame, node = sub(sorter, "frame"), sub(sorter, "electronics")
    plate = list(leaves(child(frame, "electronics"), frame.location))
    units = [s for n in node.children if n.label in ("power_supply", "usb_hub") for s in leaves(n)]
    walls = [s for s in leaves(child(node, "controller_box")) if s.kind.startswith("controller_box")]
    v = View(at(198, 62, 0), 0, 0, 330)
    image = shoot([*plate, *units, *walls], [v])[0]
    draw, (x, y) = ImageDraw.Draw(image), COIL
    for r in (24, 27, 30, 33):
        draw.line([v.pixel(at(x + p, y + q, 5)) for p, q in (polar(r, k) for k in range(0, 361, 10))], fill=(40, 44, 52), width=3)
    tip, half = PSU[0] + 83.5 + 22, HUB[0] - 47.5
    dimension(image, v, at(tip, PSU[1], 18), at(half, PSU[1], 18), f"{half - tip:.1f}", (0, 0))
    left = PSU[0] - 83.5
    draw.rectangle([*v.pixel(at(left - 26, PSU[1] + 14, 18)), *v.pixel(at(left, PSU[1] - 14, 18))], outline=ACCENT, width=3)
    draw.line([v.pixel(at(left - 17, PSU[1] - 14, 18)), v.pixel(at(left - 17, -40, 18))], fill=ACCENT, width=5)
    for d in (-33, -11, 11, 33):
        draw.line([v.pixel(at(HUB[0] + d, HUB[1] - 21, 9)), v.pixel(at(HUB[0] + d, HUB[1] - 21 - 35, 9))], fill=(20, 96, 107), width=5)
    callout(image, v, at(left - 13, PSU[1], 18), "right-angle C13 plug,\nlead down inside the frame", (220, 120))
    callout(image, v, at(PSU[0], 17.5, 32), "psu_cradle, 6 mm birch, no glue", (420, 960))
    callout(image, v, at(x - 20, y - 24, 5), "coil of the 24 V lead,\ntwo zip ties", (770, 880))
    callout(image, v, at(HUB[0] + 33, -5, 9), "35 mm and more\nfor USB plugs", (1080, 900))
    callout(image, v, at(145, 110, 0), "ties for the DIN adapter\nand four WAGO 221-415", (560, 120))
    return image


def _servo_buck_tiles(cfg: SorterConfig, sorter) -> list:
    """The converter of the servos on the chute post, whole and without its cover, and in plan beside the chute."""
    unit = list(leaves(child(sub(sorter, "electronics"), "servo_buck")))
    post = [s for s in leaves(sub(sorter, "frame")) if s.kind in ("chute_post", "cable_clip_2020") and s.center().X > 300]
    chute = list(leaves(sub(sorter, "chute")))
    x, z = SERVO_BUCK
    y = cfg.ext / 2
    v = View((290, 30, z), 52, 20, 330)
    a = shoot([*unit, *post, *chute], [v])[0]
    callout(a, v, (x, y + 31, z), "24 to 6 V, 5 A, for the servos,\nunder a vented cover,\ntwo screws in front", (980, 90))
    callout(a, v, (345, 0, 620), "cable_clip_2020: 24 V and\nPWM down the post", (980, 330))
    callout(a, v, (x + 9.5, y + 8, z - 50), "6 V out to both servos", (980, 910))
    bare = [s for s in unit if not s.kind.startswith("servo_buck_cover") and "m3" not in s.kind]
    v = View((x, y, z), 62, 16, 172)
    b = shoot([*bare, *post], [v])[0]
    callout(b, v, (x + 13.5, y + 3, z + SERVO_BOLTS), "M5 \u00d7 8 in the slot of the post", (900, 90))
    callout(b, v, (x - 13.5, y + 3, z - 33), "slots of two lengthwise zip ties:\none passes beside the post, one in its slot", (640, 930))
    level = z + 8
    c = shoot(_cut([*unit, *post, *chute], box(130, 345, -60, 120, level - 60, level)), [View((285, 15, level), -90, 90, 130)])[0]
    v = View((285, 15, level), -90, 90, 130)
    dimension(c, v, (282, 14, level), (285, 14, level), "3", (0, 110))
    dimension(c, v, (330, y, level), (330, y + 31, level), "31", (60, 0))
    callout(c, v, (280.5, -25, level), "chute_upper_outer_wall", (200, 880))
    callout(c, v, (320, 0, level), "chute_post", (1000, 880))
    return [("Converter of the servos on the chute post", a), ("The same without its cover", b), ("Plan section: clear of the chute, which slides out past it", c)]


def _wire_tiles(cfg: SorterConfig, sorter) -> list:
    """Section of the clip with a bundle in it, and the saddles from below."""
    frame = list(leaves(sub(sorter, "frame")))
    clip = next(s for s in frame if s.kind == "cable_clip_2020")  # x of the machine points away from the post
    half, z = cfg.frame_half, clip.center().Z
    spot = -half + CLIP_AXIS
    post = _cut([s for s in frame if s.kind == "post" and s.center().X < 0 and s.center().Y < 0], box(-340, -300, -340, -300, z - 5, z + 5))
    wires = [part(cyl(1.15, z - 14, z + 14, spot + x, -half + y), "wire", mat) for (x, y), mat in zip(((-2.6, 0), (0, 2.2), (0.2, -2.4), (2.3, 0)), ("magnet", "chip", "pcb_blue", "copper"))]
    v = View((-half + 10, -half, z), -90, 90, 46)
    a = shoot([clip, *post, *wires], [v])[0]
    r = CLIP_BORE + CLIP_WALL

    def round_(radius, turn):  # y of the machine is -x of the section
        q = radians(turn)
        return spot + radius * sin(q), -half - radius * cos(q), z + 5

    dimension(a, v, round_(r, 78), round_(r + CLIP_GAP, 78), f"{CLIP_GAP}", (0, 330))
    callout(a, v, round_(r + CLIP_GAP + 0.8, 60), "outer arm curls past the lip", (900, 90))
    callout(a, v, round_(r - 0.8, 105), "inner lip", (1040, 480))
    callout(a, v, (-half + 7.6, -half + 3.2, z + 5), "legs snap into the slot", (300, 90))

    under, plate = cfg.under_plate, [s for s in frame if s.kind == "feeder_plate"]
    seen = [s for s in frame if s.kind in ("top_beam", "gantry_beam", "post", "chute_post", "electronics_plate", "cable_tie_saddle") or s.kind.startswith("m3")]
    seen += [s for s in leaves(sub(sorter, "shaft_and_drive")) if s.kind in ("bearing_housing", "as5600_holder", "as5600_pcb")]
    box_, servo = (list(leaves(child(sub(sorter, "electronics"), n))) for n in ("controller_box", "servo_buck"))
    v = View((0, 0, under), -90, -89.9, 760)
    b = shoot([*plate, *_cut(seen, box(-400, 400, -400, 400, 560, 730)), *box_, *servo], [v])[0]
    draw = ImageDraw.Draw(b)
    for route, colour in wire_routes(cfg).values():
        draw.line([v.pixel(p) for p in route], fill=colour, width=4)
    length = {k: sum((Vector(*q) - Vector(*p)).length for p, q in zip(way, way[1:])) / 1000 for k, (way, _) in wire_routes(cfg).items()}
    callout(b, v, (*SADDLES[0], under - 7), f"AS5600, I\u00b2C: {length['encoder']:.2f} m, cut {length['encoder'] + 0.1:.2f} m", (330, 90))
    callout(b, v, (*SADDLES[3], under - 7), f"24 V and PWM to the servo\nconverter: {length['servos']:.2f} m, cut {length['servos'] + 0.1:.2f} m", (900, 910))
    v = View((SADDLES[0][0], SADDLES[0][1], under), -60, -28, 62)
    near = box(SADDLES[0][0] - 26, SADDLES[0][0] + 26, SADDLES[0][1] - 20, SADDLES[0][1] + 20, 700, 730)
    c = shoot(_cut([*plate, *(s for s in frame if s.kind == "cable_tie_saddle" or s.kind.startswith("m3"))], near), [v])[0]
    callout(c, v, (SADDLES[0][0] + 4.3, SADDLES[0][1] - 5, under - 3.6), "arch for a zip tie", (930, 880))
    callout(c, v, (SADDLES[0][0] - 3.2, SADDLES[0][1], under - 7), "M3 \u00d7 16 from above, flush,\nwasher and nut", (260, 880))
    return [("cable_clip_2020: a wire goes in round a bend", a), ("The feeder plate from below: its four saddles and both routes", b), ("cable_tie_saddle under the feeder plate", c)]


def polar3(radius, angle, z):
    return (*polar(radius, angle), z)


def render_all(out: Path) -> list[Path]:
    """One process per sheet: they share nothing, and VTK keeps to its own process. Three at a time, about 1 GB each."""
    out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=3, mp_context=multiprocessing.get_context("spawn")) as pool:
        jobs = [pool.submit(overview, name, out / f"overview_{name}.png") for name in PRESETS]
        jobs += [pool.submit(detail_bin, out / "detail_bin_and_hub.png"),
                 pool.submit(detail_chute, out / "detail_chute_and_bottom.png"),
                 pool.submit(detail_feeder, out / "detail_feeder_plate.png"),
                 pool.submit(detail_electronics, out / "detail_electronics.png"),
                 pool.submit(detail_cartridge, out / "detail_cartridge_and_drive.png")]
        return [job.result() for job in jobs]
