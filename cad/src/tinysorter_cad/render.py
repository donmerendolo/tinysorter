"""PNG review sheets, rendered off-screen with VTK and annotated in true millimetres."""

from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from math import cos, radians, sin
from pathlib import Path

import matplotlib
import numpy as np
import pyvista as pv
from build123d import Location, Vector
from PIL import Image, ImageDraw, ImageFont

from .analysis import collar_min_wall, hook_ring_ligament, loading_height, stream_to_divider
from .assembly import build_sorter, sub
from .bins import bin_solids, flat_sheet, payload, upper_spec
from .chute import hinge, hood_throat
from .core import MATERIALS, box, child, leaves, part
from .drum import bearing_z, deck_sides, hub, magnet_top
from .export import edge_segments
from .feeder import tube_frame
from .params import GRID_ORIGIN_DEG, PRESETS, SorterConfig, polar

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


# Sheets ------------------------------------------------------------------

def overview(name: str, path: Path) -> Path:
    cfg = PRESETS[name]
    helical = name == "helical"
    sorter = build_sorter(cfg, open_flap=2)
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
              f"{mouth:.0f} cartridge seat" if helical else f"{mouth:.0f} loading", (-95, 0))
    dimension(front, v, (half + 22, 0, 0), (half + 22, 0, cfg.feeder_plate_top),
              f"{cfg.feeder_plate_top:.0f} plate", (100, 0))
    dimension(front, v, (left, 0, 0), (bb.max.X, 0, 0), f"{bb.size.X:.0f} overall", (0, 75))
    r = cfg.bottom_ring_outer_radius
    dimension(front, v, (-r, 0, 0), (r, 0, 0), f"\u00d8{2 * r:.0f} bottom ring", (0, 34))
    v = views[2]
    dimension(side, v, (0, -half, 0), (0, half, 0), f"{2 * half:.0f} frame", (0, 45))
    dimension(side, v, (0, -half, 0), (0, -half, cfg.level_z(1) + cfg.bin_side_height),
              f"{cfg.level_z(1) + cfg.bin_side_height:.0f} top of bins", (-90, 0))
    v = views[3]
    dimension(top, v, (left, bb.min.Y, 0), (bb.max.X, bb.min.Y, 0), f"{bb.size.X:.0f}", (0, 50))
    dimension(top, v, (bb.max.X, bb.min.Y, 0), (bb.max.X, bb.max.Y, 0), f"{bb.size.Y:.0f}",
              (60, 0))
    titles = {"c1_c4": "V2 C1\u2013C4 feeder", "helical": "lift-off helical cartridge replacing C1"}
    tiles = [("Isometric, flap 2 open", iso),
             ("Front (from \u2212Y): drum left, chute right", front),
             ("Side (from +X): chute side", side), ("Top", top)]
    if helical:
        tiles += _cartridge_tiles(cfg, sorter)
    return sheet(f"tinysorter 3+1, {cfg.bin_count} bins, {titles[name]}  (mm)", tiles, path)


def _cartridge_tiles(cfg: SorterConfig, sorter):
    feeder = sub(sorter, "feeder")
    where = feeder.location
    tube_parts = list(leaves(child(feeder, "helical_cartridge"), where))
    cradle = list(leaves(child(feeder, "roller_cradle"), where))
    plate = [s for s in leaves(sub(sorter, "frame")) if s.label == "feeder_plate"]
    f = tube_frame(cfg)

    def at(x, y, z):
        """Machine position of a point given in tube coordinates."""
        p = f.from_local_coords(Vector(x, y, z))
        return p.X + cfg.chute_x, p.Y, p.Z + cfg.feeder_plate_top

    # Cut square to the axis at mid roller, seen along the tube from its mouth
    zc, r, rr = 200, cfg.tube_od / 2, cfg.roller_radius
    slab = box(-400, 400, -400, 400, -100, zc)
    slab = slab.moved(Location((cfg.chute_x, 0, cfg.feeder_plate_top)) * f.location)
    cut = [part(s.intersect(slab)[0], s.label, s.mat) for s in tube_parts + cradle
           if s.label != "helix" and s.intersect(slab)]
    v = View(at(-22, 0, zc), cfg.tube_heading, cfg.tube_tilt, 285)
    end = shoot(cut, [v])[0]
    a = radians(cfg.roller_contact_deg)
    for s, text, pos in ((1, "driven rubber roller", (190, 620)), (-1, "idler roller", (1040, 620))):
        callout(end, v, at(-(r + rr) * cos(a), s * (r + rr) * sin(a), zc), text, pos)
    callout(end, v, at(-r * cos(a), r * sin(a), zc),
            f"line contact, \u00b1{cfg.roller_contact_deg:.0f}\u00b0", (170, 480))
    callout(end, v, at(-cfg.thrust_roller_offset, 0, -5), "flat closed cap", (600, 380))
    lift = [s.moved(Location((0, 0, 170))) for s in tube_parts]
    v = View((cfg.chute_x - 150, -110, cfg.feeder_plate_top + 280), cfg.tube_heading + 90, 12, 780)
    off = shoot(lift + cradle + plate, [v])[0]
    callout(off, v, at(-(r + rr) * cos(a), 0, 210), "roller cradle", (230, 700))
    callout(off, v, at(-cfg.thrust_roller_offset, 0, -14), "end-stop roller", (1040, 700))
    p = at(-r + 4, 0, cfg.tube_length)
    callout(off, v, (p[0], p[1], p[2] + 170), "open mouth: fill and exit end", (240, 420))
    p = at(0, 0, -5)
    callout(off, v, (p[0], p[1], p[2] + 170), "flat cap: stands on a table", (980, 250))
    return [("Section square to the tube: gravity on two rollers", end),
            ("Cartridge lifted straight off, no fastener or belt", off)]


def _cut(solids, keep):
    """Real B-rep section: keep only what lies inside the box `keep`."""
    out = []
    for s in solids:
        for piece in s.intersect(keep):
            if piece.volume > 0.5:
                out.append(part(piece, s.label, s.mat))
    return out


def detail_bin(path: Path) -> Path:
    cfg: SorterConfig = PRESETS["c1_c4"]
    spec = upper_spec(cfg, 45)
    solids = bin_solids(cfg, spec)
    hub_parts = list(leaves(hub(cfg)))
    front = cfg.bin_front_height

    def placed(angle, dx=0.0, dz=0.0):
        turn = Location((0, 0, 0), (0, 0, angle)) * Location((dx, 0, dz))
        return [s.moved(turn) for s in solids]

    v1 = View((35, -30, 60), -38, 32, 390)
    scene = hub_parts + placed(90) + placed(135) + placed(45) + placed(0, 60, 9)
    a = shoot(scene, [v1])[0]
    callout(a, v1, (222, 20, front), "bin lifted 9 mm and pulled out", (880, 930))
    callout(a, v1, (0, -100, 0), "lower ledge \u00d8200", (330, 930))
    ring_text = f"hook ring \u00d8143, 48 slots,\nbridges \u2265 {hook_ring_ligament(cfg):.1f}"
    callout(a, v1, (40, -58, 107), ring_text, (240, 330))

    # Section along the left side wall of the bin at 0 deg, seen square on
    turn = Location((0, 0, 0), (0, 0, -22.5))  # wall plane becomes XZ
    wall_y = -(cfg.bin_gap / 2 + cfg.ply / 2)
    keep = box(-60, 200, wall_y, 200, -10, 140)
    section = _cut([s.moved(turn) for s in hub_parts + placed(0) + placed(45)], keep)
    v2 = View((92, 0, 58), -90, 0, 185)
    b = shoot(section, [v2])[0]
    ring = cfg.bin_side_height - cfg.hook_arm_height - cfg.hook_lift_play
    r1, r2 = cfg.hook_radii[0]
    tip = ring - cfg.hook_drop
    dimension(b, v2, (r2, 0, ring), (r2, 0, tip), f"{cfg.hook_drop:.0f} drop-in", (130, 0))
    dimension(b, v2, (180, 0, 0), (180, 0, front), f"{front:.0f}", (45, 0))
    callout(b, v2, ((r1 + r2) / 2, 0, tip + 2), "hook through ring slot", (330, 330))
    callout(b, v2, (80, 0, 0), "bottom corner rests on ledge", (640, 900))
    callout(b, v2, (71, 0, 1.5), "step ring stops the corner", (210, 800))
    callout(b, v2, (110, 0, 5.5), "floor tab in closed slot", (700, 640))
    callout(b, v2, (166, 0, 28), f"front wall tab, {cfg.bin_front_slant:.0f}\u00b0 slant", (860, 500))

    v3 = View((122, 0, 52), 38, 28, 215)
    c = shoot(solids, [v3])[0]
    litres = payload(cfg, spec).volume / 1e6
    callout(c, v3, (165, 0, front - 5), f"front {front:.0f} high: {litres:.2f} L of loose LEGO", (420, 930))
    callout(c, v3, (75, 0, 70), "bare plywood, no foam", (1000, 150))

    sheet_faces = flat_sheet(cfg, spec)
    v4 = View((150, 150, 0), -90, 90, 330)
    d = Image.new("RGB", v4.size, PAPER)
    draw = ImageDraw.Draw(d)
    draw.rectangle([*v4.pixel((0, 300, 0)), *v4.pixel((300, 0, 0))], outline=(190, 198, 206), width=2)
    for face in sheet_faces:
        for wire in face.wires():
            for p, q in edge_segments(wire):
                draw.line([*v4.pixel(p), *v4.pixel(q)], fill=ACCENT, width=2)
        m = face.bounding_box().center()
        draw.text(v4.pixel(m), face.label, font=font(22), fill=INK, anchor="mm")

    # Shaft head, cut on the XZ plane
    sorter = build_sorter(cfg)
    zb = bearing_z(cfg)
    head = _cut([s for n in ("frame", "shaft_and_drive", "drum") for s in leaves(sub(sorter, n))],
                box(-90, 90, 0, 60, zb - 30, cfg.feeder_plate_top + 5))
    # A cut on the bore axis runs through its flats, so the corner wall is quoted, not drawn
    v5 = View((0, 0, zb + 14), -90, 0, 92)
    e = shoot(head, [v5])[0]
    callout(e, v5, (20, 0, zb + 3.5), "6807 bearing, 35 \u00d7 47 \u00d7 7", (930, 760))
    callout(e, v5, (14.5, 0, zb + 1), f"printed journal, \u2265 {collar_min_wall(cfg):.1f} wall\nat the 2020 corners",
            (900, 920))
    magnet = magnet_top(cfg)
    callout(e, v5, (1.5, 0, magnet - 1), "magnet on the shaft end", (210, 460))
    callout(e, v5, (9, 0, magnet + cfg.magnet_gap + 2.3), "AS5600 board, chip down", (980, 420))
    callout(e, v5, (0, 0, zb + 33), "gantry beam", (200, 180))
    v6 = View((0, 0, zb + 14), -28, 18, 110)
    housing = [s for s in leaves(sub(sorter, "shaft_and_drive")) if s.center().Z > zb - 5]
    rotor = [s for s in leaves(child(sub(sorter, "drum"), "shaft_rotor"), Location())
             if s.bounding_box().max.Z > zb - 10]
    rotor = _cut(rotor, box(-60, 60, -60, 60, zb - 30, zb + 60))
    g = shoot(housing + rotor, [v6])[0]
    callout(g, v6, (11.5, 0, magnet + cfg.magnet_gap + 2.3), "AS5600", (1000, 260))
    callout(g, v6, (3, 0, magnet - 0.5), "magnet, 1.5 mm below", (1000, 480))
    return sheet("Compact hub, laser-cut 45\u00b0 bin and shaft head  (mm)", [
        ("Hub level with four of eight bins", a),
        ("Section along a side wall: hook, ledge and tabs", b),
        ("Bin seen from the front", c),
        (f"DXF sheet, kerf {cfg.kerf} mm, grey frame 300 \u00d7 300", d),
        ("Section through the shaft head", e),
        ("Shaft head from the side, beam hidden", g)], path)


def detail_chute(path: Path) -> Path:
    cfg: SorterConfig = PRESETS["c1_c4"]
    level = cfg.upper_levels
    names = ("frame", "shaft_and_drive", "drum", "chute")
    sorter = build_sorter(cfg, open_flap=level)
    near = [s for n in names for s in leaves(sub(sorter, n))]
    chute = list(leaves(sub(sorter, "chute")))
    x, z = hinge(cfg, level)
    x += cfg.chute_x
    zb, zl = cfg.deck_top, cfg.level_z(level)
    section = _cut(near, box(-40, 345, 0, 330, 5, 500))
    v1 = View((170, 0, 250), -90, 0, 520)
    a = shoot(section, [v1])[0]
    lo, hi = cfg.chute_x - cfg.chute_inner / 2, cfg.chute_x + cfg.chute_inner / 2
    dimension(a, v1, (lo, 0, 470), (hi, 0, 470), "90 clear", (0, 0))
    callout(a, v1, (x + 40, 0, z + 37), "flap open against outer wall", (1000, 330))
    callout(a, v1, (120, 0, zl + 6), "bin, level 3", (330, 420))
    callout(a, v1, (150, 0, zl + 132), "closed hood", (330, 250))
    callout(a, v1, (200, 0, cfg.deck_top - 12), "deck ribs", (330, 960))
    callout(a, v1, (320, 0, 300), "chute post", (1110, 460))

    v2 = View((160, 0, zl + 95), 212, 20, 330)
    b = shoot(chute, [v2])[0]
    callout(b, v2, (cfg.hood_reach_radius + 3, 20, zl + 126), "cover shelters the mouth", (880, 180))
    callout(b, v2, (150, -48, zl + 100), "side cheek", (900, 760))
    callout(b, v2, (cfg.lip_tip_x + 6, 0, zl + 87), "30\u00b0 shingle lip", (250, 830))
    callout(b, v2, (184, 30, zl + 200), "window closed up to the next hood", (330, 90))

    v3 = View((172, 0, zl + 98), -90, 0, 165)
    c = shoot(_cut(near, box(80, 300, 0, 60, zl - 10, zl + 200)), [v3])[0]
    front = (cfg.drum_outer_radius - cfg.slot_ligament) * cos(radians(22.5))
    rim = zl + cfg.bin_front_height
    dimension(c, v3, (cfg.lip_tip_x, 0, rim), (front, 0, rim), f"{cfg.lip_overlap:.1f} overlap",
              (0, 190))
    dimension(c, v3, (cfg.lip_tip_x, 0, rim), (cfg.lip_tip_x, 0, rim + cfg.lip_clearance),
              f"{cfg.lip_clearance:.1f} gap", (-190, 0))
    callout(c, v3, (165, 0, zl + 92), f"shingle lip, {cfg.lip_slope:.0f}\u00b0", (160, 560))
    callout(c, v3, (x + 18, 0, z + 17), f"flap slope {cfg.flap_slope:.0f}\u00b0", (1010, 520))
    callout(c, v3, (front - 2, 0, zl + 50), f"front wall {cfg.bin_front_height:.0f} high", (850, 960))
    callout(c, v3, (145, 0, zl + 132.5), f"cover, {hood_throat(cfg):.0f} mm throat", (220, 200))

    under = [s for s in near if s.label not in ("base_beam", "base_cross_beam", "base_board")
             and s.bounding_box().max.Z < cfg.lowest_upper_z and s.mat != "steel"]
    under += [s for s in near if s.label == "shaft_2020"]
    v5 = View((0, 0, 60), 60, -40, 640)
    e = shoot([s for s in under if s.label not in ("foot", "corner_bracket")], [v5])[0]
    callout(e, v5, polar3(230, GRID_ORIGIN_DEG + 60, zb - 12),
            f"{deck_sides(cfg)} ribs, one under every bin wall", (300, 90))
    callout(e, v5, (0, 108, cfg.wheel_z + 5), "index flag in optical sensor", (930, 930))

    # A bin wall passing under the lip, nothing cut away
    turned = build_sorter(cfg, 22.5)
    drum = [s for s in leaves(sub(turned, "drum")) if s.center().Z > cfg.lowest_upper_z]
    v6 = View((165, -30, zl + 105), -62, 24, 330)
    g = shoot(drum + list(leaves(sub(turned, "chute"))), [v6])[0]
    callout(g, v6, (158, -48, zl + 112), "cheek and cover close the mouth", (330, 930))

    # Plan view just below the chute exit, drum turned to serve a bottom bin
    sorter = build_sorter(cfg, cfg.bottom_index_deg)
    near = [s for n in names for s in leaves(sub(sorter, n))]
    zc = cfg.chute_bottom_z
    v4 = View((222, 0, 0), -90, 90, 260)
    d = shoot(_cut(near, box(60, 345, -160, 160, 5, zc + 6)), [v4])[0]
    dimension(d, v4, (lo, -48, zc), (hi, -48, zc), "90", (0, 60))
    callout(d, v4, (290, 25, zc), "two-facet front, \u00d8600", (1000, 120))
    gap = stream_to_divider(cfg)["measured_mm"]
    callout(d, v4, (lo, 46.5, zc), f"divider {gap:.2f} mm outside the 90 mm stream", (420, 120))
    return sheet("Straight 90 \u00d7 90 chute, closed hoods and direct drop  (mm)", [
        (f"Section through the chute centre, flap {level} open", a),
        (f"Hoods seen from the drum side, flap {level} open", b),
        (f"Lip, hood and flap at level {level}", c),
        (f"Plan at the chute exit, drum at \u2212{-cfg.bottom_index_deg}\u00b0", d),
        ("Bottom ring from below, base hidden", e),
        ("Hoods in place, drum at 22.5\u00b0", g)], path)


def polar3(radius, angle, z):
    return (*polar(radius, angle), z)


def render_all(out: Path) -> list[Path]:
    """One process per sheet: they share nothing, and VTK keeps to its own process."""
    out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(overview, name, out / f"overview_{name}.png") for name in PRESETS]
        jobs += [pool.submit(detail_bin, out / "detail_bin_and_hub.png"),
                 pool.submit(detail_chute, out / "detail_chute_and_bottom.png")]
        return [job.result() for job in jobs]
