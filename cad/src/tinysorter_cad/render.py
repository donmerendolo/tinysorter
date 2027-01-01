"""PNG review sheets, rendered off-screen with VTK and annotated in true millimetres, and two clean pictures for the README. Phase 1: envelopes, keep-outs and flow probes."""

import multiprocessing
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from math import cos, radians, sin
from pathlib import Path
from textwrap import wrap

import matplotlib
import numpy as np
import pyvista as pv
from build123d import Location, Pos, Solid, Vector
from nanocct.BRepTools import BRepTools
from PIL import Image, ImageDraw, ImageFont

from . import mini_helical as mini
from .analysis import ball_path_discharge, envelope
from .assembly import build_sorter, machine_leaves, sub
from .channels import channel_center
from .core import MATERIALS, box, leaves, part
from .export import edge_segments
from .inspect import match_solids, placed
from .layout import bounds, vertical_ball
from .params import PRESETS, VIEW_ANGLES, SorterConfig
from .zones import ball_path, ball_size

INK, ACCENT, PAPER, PROBE = (29, 39, 51), (176, 42, 28), (255, 255, 255), (140, 51, 158)
FADED = 0.22  # opacity of what `snap` shows only for orientation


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
    """Render the same solids from several views. Keep-outs and probes are translucent by their material, and `faded` solids are on top of that."""
    plotter = pv.Plotter(off_screen=True, window_size=views[0].size)
    plotter.set_background("white")
    plotter.enable_anti_aliasing("ssaa")
    for material, mesh, lines in _mesh(solids):
        rgb, opacity = MATERIALS[material].rgb, MATERIALS[material].alpha
        plotter.add_mesh(mesh, color=rgb, opacity=opacity, ambient=0.35, diffuse=0.7, specular=0.05, smooth_shading=False)
        plotter.add_mesh(lines, color=(0.10, 0.13, 0.17) if opacity == 1 else tuple(0.6 * c for c in rgb), line_width=1.6, lighting=False)
    for material, mesh, lines in _mesh(faded):
        rgb, opacity = MATERIALS[material].rgb, FADED * MATERIALS[material].alpha
        plotter.add_mesh(mesh, color=rgb, opacity=opacity, ambient=0.35, diffuse=0.7, specular=0.05, smooth_shading=False)
        plotter.add_mesh(lines, color=(0.10, 0.13, 0.17), opacity=opacity, line_width=1.0, lighting=False)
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
    return [part(Solid.make_sphere(diameter / 2).moved(Location(p)), "ball", "flow_ball") for p in picks]


def _cut(solids, keep):
    """Real B-rep section: keep only what lies inside the box `keep`."""
    out = []
    for s in solids:
        for piece in s.intersect(keep):
            if piece.volume > 0.5:
                out.append(part(piece, s.label, s.mat))
    return out


# Sheets ------------------------------------------------------------------

def near(solids, *starts) -> list:
    """Those whose kind starts with one of these."""
    return [s for s in solids if s.kind.startswith(starts)]


def named(name: str, center, height: float, size=(1200, 1000)) -> View:
    """One of the views that the viewer has too."""
    return View(tuple(center), *VIEW_ANGLES[name], height, size)


def hero(name: str, path: Path) -> Path:
    """The whole machine from the front corner, with nothing written on it."""
    sorter = build_sorter(PRESETS[name])
    solids, bb = list(machine_leaves(sorter)), envelope(sorter)
    view = named("Isometric", bb.center(), 1, (1600, 1600))
    right, up, _ = view.axes
    corners = [np.array((x, y, z)) - np.array(tuple(bb.center())) for x in (bb.min.X, bb.max.X) for y in (bb.min.Y, bb.max.Y) for z in (bb.min.Z, bb.max.Z)]
    wide, high = (max(abs(c @ axis) for c in corners) * 2.06 for axis in (right, up))
    k = 1600 / max(wide, high)
    image, = shoot(solids, [named("Isometric", bb.center(), high, (round(wide * k), round(high * k)))])
    ink = np.argwhere(np.asarray(image).min(axis=2) < 250)
    (y0, x0), (y1, x1) = ink.min(axis=0) - 40, ink.max(axis=0) + 40
    image.crop((max(x0, 0), max(y0, 0), min(x1, image.width), min(y1, image.height))).save(path)
    return path


def overview(name: str, path: Path) -> Path:
    cfg = PRESETS[name]
    sorter = build_sorter(cfg, open_flap=1)
    solids, bb = [*machine_leaves(sorter), *leaves(sub(sorter, "keepouts"))], envelope(sorter)
    middle, tall = bb.center(), max(bb.size.Z, 560) * 1.34
    views = [named(v, middle, tall * (1.08 if v == "Isometric" else 1)) for v in ("Isometric", "Front", "Side", "Top")]
    iso, front, side, top = shoot(solids, views)
    (x0, x1), (y0, y1), plate = cfg.frame_x, cfg.frame_y, cfg.feeder_plate_top
    v = views[1]  # +x is on the left here
    dimension(front, v, (x1, y1, 0), (x1, y1, plate), f"{plate:.0f} plate", (-90, 0))
    dimension(front, v, (x0, y1, 0), (x0, y1, bb.max.Z), f"{bb.max.Z:.0f}", (90, 0))
    dimension(front, v, (x0, y1, 0), (x1, y1, 0), f"{x1 - x0:.0f} frame", (0, 45))
    r = cfg.drum_outer_radius
    dimension(front, v, (-r, 0, 0), (r, 0, 0), f"\u00d8{2 * r:.0f} drum", (0, 90))
    v = views[2]
    dimension(side, v, (0, y0, 0), (0, y1, 0), f"{y1 - y0:.0f} frame", (0, 45))
    for level in range(1, cfg.levels + 1):
        z = cfg.level_z(level)
        dimension(side, v, (0, y0, z), (0, y0, z + cfg.wall_height(level)), f"level {level}: {cfg.bin_counts[level - 1]} bins", (-120, 0))
    v = views[3]
    dimension(top, v, (x0, y1, 0), (x1, y1, 0), f"{x1 - x0:.0f}", (0, 45))
    dimension(top, v, (x0, y0, 0), (x0, y1, 0), f"{y1 - y0:.0f}", (60, 0))
    boxes = {z_.label: z_.bounding_box() for z_ in leaves(sub(sorter, "keepouts"))}
    pull = boxes["keepout_bin_pullout"].size
    for image, v, label, shift, at in ((top, views[3], "keepout_electronics", (0, 0, 0), (1050, 120)), (top, views[3], "keepout_wiring", (0, 0, 0), (820, 50)),
                                       (side, views[2], f"keepout_servo_{cfg.levels - 1}", (0, 0, 10), (190, 60)), (iso, views[0], "keepout_bin_pullout", (pull.X / 2, 20 - pull.Y / 2, 0), (190, 110)),
                                       (iso, views[0], "keepout_psu", (0, 0, 0), (1060, 530))):
        callout(image, v, tuple(boxes[label].center() + Vector(*shift)), label, at)
    tiles = [("Flap 1 open, upright PSU on the -X wall", iso), ("Front from +Y, top-deck electronics at right", front), ("Side from +X, chute in front of drum", side), ("Top, electronics and 24 x 16 mm grommet", top)]
    return sheet(f"tinysorter {name}: {cfg.levels} levels, {cfg.bin_count} bins  (mm)", tiles, path)


def detail_chute(name: str, path: Path) -> Path:
    """How a piece falls into every level, what C4 drops, and the way of a 1 x 15 beam."""
    cfg = PRESETS[name]
    # Drawn in the frame of the chute, so the whole machine is turned back by its angle
    x, tiles, back = (cfg.chute_near + cfg.chute_far) / 2, [], Location((0, 0, 0), (0, 0, -cfg.chute_angle))
    behind = box(-10, 400, 0, 300, 0, 800)  # seen from -Y, so that the drum is on the left
    for level in range(1, cfg.levels + 1):
        last, size = level == cfg.levels, ball_size(cfg, level)
        sorter = build_sorter(cfg, cfg.index_deg(level), None if last else level)
        shown = near(leaves(sorter, back), "bin_", "shelf", "feeder_plate", "C4_stator") + list(leaves(sub(sorter, "chute"), back))
        probes = near(leaves(sorter, back), "probe_c4")
        v = View((x - 70, 0, cfg.under_plate / 2 + 20), -90, 0, cfg.under_plate * 1.2)
        path_ = [(back * Pos(*p)).position for p in ball_path(cfg, level, size)]
        image, = shoot([*_cut([*shown, *probes], behind), *balls(path_, size, 5)], [v])
        z = cfg.level_z(level) + cfg.front_height(level)
        callout(image, v, (cfg.lip(level)[0], 0, cfg.lip(level)[1]), f"{cfg.rim_clearance:g} over the rim", (300, round(v.pixel((0, 0, z))[1]) - 90))
        dimension(image, v, (cfg.drum_outer_radius, 0, 20), (cfg.chute_near, 0, 20), f"{cfg.chute_drum_clearance:g} to the drum", (0, 40))
        tiles.append((f"Level {level}, {2 * cfg.half_width(level):g} mm wide: \u00d8{size:.0f} ball, " + ("every flap at rest" if last else f"flap {level} open"), image))

    sorter = build_sorter(cfg, cfg.index_deg(1))
    solids = list(leaves(sorter, back))
    chute = list(leaves(sub(sorter, "chute"), back)) + near(solids, "keepout_servo")
    v = View((x, 0, cfg.under_plate / 2 + 30), -38, 14, cfg.under_plate * 1.12)
    outside, = shoot(chute, [v])
    for level in range(1, cfg.levels):
        hx, hz = cfg.hinge(level)
        callout(outside, v, (hx + 20, -cfg.half_width(level) - 60, hz + 20), f"keepout_servo_{level}", (190, round(v.pixel((hx, -60, hz))[1]) + 60))
    callout(outside, v, (cfg.chute_far + cfg.chute_wall, 15, (cfg.throat[3] + cfg.foot[0][1]) / 2), "outer wall: flat and vertical\nfrom the plate to the lowest ramp", (960, 420))
    tiles.append(("Bonded chute sections, fixed servo cradle and pivot shafts", outside))

    top, low = cfg.feeder_plate_top, cfg.level_z(1) + cfg.front_height(1) + 20
    near_, far, low_y, high_y = bounds(cfg.mouth)
    v = View(((near_ + far) / 2, (low_y + high_y) / 2, 0), 90, 89.9, 230)
    plan, = shoot([*near(solids, "feeder_plate", "C4_stator", "C4_rotor", "flap_panel_1"), *near(solids, "probe_c4", "probe_beam_1x15_entry")], [v])
    dimension(plan, v, (near_, high_y, top), (far, high_y, top), f"{far - near_:.1f}", (0, 45))
    dimension(plan, v, (far, low_y, top), (far, high_y, top), f"{high_y - low_y:.1f}", (-65, 0))
    ball, (bx, by) = vertical_ball(cfg)
    draw, edge = ImageDraw.Draw(plan), [v.pixel((*p, top)) for p in cfg.mouth]
    draw.line([*edge, edge[0]], fill=INK, width=3)
    draw.line([v.pixel((bx + ball / 2 * cos(k / 20), by + ball / 2 * sin(k / 20), top)) for k in range(127)], fill=PROBE, width=4)
    callout(plan, v, (bx, by, top), f"\u00d8{ball:.1f} falls\nstraight down", (330, 130))
    callout(plan, v, (cfg.c4_at[0] + 109 * cos(radians(cfg.c4_exit)), cfg.c4_at[1] + 109 * sin(radians(cfg.c4_exit)), top), "exit arc of C4: 44\u00b0,\nall of it over the hole", (1000, 700))
    tiles.append(("The hole in the plate from above, with a 1 \u00d7 15 beam", plan))
    v = View((130, 0, 0), 90, 89.9, 300)
    parts_ = near(solids, "bin_45", "shelf", "probe_beam_1x15_bin1") + list(leaves(sub(sorter, "chute"), back))
    plan, = shoot(_cut(parts_, box(0, 400, -200, 200, cfg.level_z(1) - 6, low)), [v])
    for turn, text, at in zip(cfg.beam_turns, ("1 \u00d7 15 beam, flat, still\nturned as it left C4", "and square across:\nthe two worst ways in"), ((900, 140), (330, 930))):
        _, x, y, _ = cfg.beam_drop(turn)
        callout(plan, v, (x, y, low), text, at)
    tiles.append(("Level 1 under the lip, cut open, from above: a bin of 45\u00b0", plan))
    return sheet(f"Chute, flaps and flow probes, {name}  (mm)", tiles, path)


def detail_feeder(path: Path) -> Path:
    """The mini helix and both V2 channels. The same on both machines."""
    cfg: SorterConfig = PRESETS["desktop_2lvl"]
    sorter = build_sorter(cfg, 0.0)
    feeder, plate = list(leaves(sub(sorter, "feeder"))), near(leaves(sub(sorter, "frame")), "feeder_plate")
    helix = near(feeder, "helical_", "roller_", "yoke_", "stringer", "drive_pinion")
    top = cfg.feeder_plate_top
    here = Location((0, 0, top)) * mini.place(cfg)
    tilted, turn = here * mini.tube_frame(cfg).location, cfg.helical_heading

    def at(x, y, z):  # along the barrel; x is up
        return tuple((tilted * Pos(x, y, z)).position)

    x, y = sum(cfg.frame_x) / 2, sum(cfg.frame_y) / 2
    v1, v2 = named("Isometric", (x, y, top + 120), 700), named("Top", (x, y, top), 600)
    all_, above = shoot([*feeder, *plate, *near(leaves(sorter), "keepout_wiring", "keepout_electronics")], [v1, v2])
    c3, c4 = (channel_center(cfg, n) + Vector(0, 0, top) for n in ("C3", "C4"))
    callout(all_, v1, at(mini.INNER, 0, mini.LENGTH), "mini_helical: fill here", (250, 90))
    callout(all_, v1, tuple(c4 + Vector(0, 119, 40)), "C4, on the plate", (850, 930))
    callout(all_, v1, tuple(c3 + Vector(0, 119, 30)), f"C3, {cfg.c3_drop:.0f} higher", (1040, 180))
    dimension(above, v2, tuple(c3), tuple(c4), f"{(Vector(c3.X, c3.Y) - Vector(c4.X, c4.Y)).length:.1f}")
    callout(above, v2, (*cfg.from_chute(cfg.chute_far - 30, -40), top), "C4 drops into the\naligned chute", (250, 130))

    half = here * box(-600, 300, cfg.helical_lip_side, 400, -10, 420)  # cut along the barrel
    v = View(at(0, 0, mini.LENGTH / 2), turn - 90, 0, 330)
    balls_ = balls(ball_path_discharge(cfg, 40), 40, 4)
    long, = shoot([*_cut([*helix, *plate, *near(feeder, "C3_stator", "C3_rotor")], half), *balls_], [v])
    callout(long, v, at(-mini.INNER + mini.FIN, 0, 95), "one inner flight", (330, 90))
    callout(long, v, at(0, 0, -4), "third roller: axis\nand thrust", (170, 800))
    callout(long, v, at(-mini.INNER, 0, mini.LENGTH), "lip over C3", (1050, 420))

    zc = sum(mini.RING_Z) / 2
    v = View(at(-35, 0, zc), turn, cfg.helical_tilt, 260)
    drive, = shoot(_cut(helix, tilted * box(-300, 300, -300, 300, -60, zc)), [v])
    callout(drive, v, at(mini.TRACK, 0, zc), f"79T involute ring,\n\u00d8{2 * mini.RING:g}", (900, 90))
    callout(drive, v, at(-mini.AXES, 0, zc), f"20T pinion, \u00d8{2 * mini.PINION_R:g}", (930, 930))
    tiles = [("Helix, C3 and C4 over the plate", all_), ("Electronics and feeder from above", above), ("Cut along the barrel, with a \u00d840 ball", long), ("Section through ring and pinion", drive)]
    return sheet("Feeder: mini helix, C3 and C4, the same on both machines  (mm)", tiles, path)


def _kinds(solids, most: int = 6) -> str:
    names = [f"{kind} \u00d7{n}" if n > 1 else kind for kind, n in Counter(s.kind for s in solids).items()]
    return ", ".join(names[:most] + [f"+{len(names) - most} more"] * (len(names) > most))


def _legend(image, header: str, entries) -> Image.Image:
    """The image with a strip under it: a line of text, and then a swatch for every (colour, text)."""
    small, row, pad = font(13), 20, 10
    room = 0.97 * (image.width - 2 * pad - 20)
    spots, x, y = [], pad, pad
    for i, (rgb, text) in enumerate([(None, header), *entries]):
        for k, line in enumerate(wrap(text, int(room * len(text) / small.getlength(text)))):
            wide = 20 + small.getlength(line) + 16
            if x > pad and (i == 1 or k or x + wide > image.width):  # the header has its line for itself
                x, y = pad, y + row
            spots.append((x, y, None if k else rgb, line))
            x += wide
    page = Image.new("RGB", (image.width, image.height + y + row + pad // 2), PAPER)
    page.paste(image, (0, 0))
    draw = ImageDraw.Draw(page)
    draw.line([0, image.height, image.width, image.height], fill=(205, 212, 219), width=1)
    for x, y, rgb, line in spots:
        if rgb:
            draw.rectangle([x, image.height + y + 1, x + 13, image.height + y + 14], fill=rgb, outline=INK)
        draw.text((x + (20 if rgb else 0), image.height + y), line, font=small, fill=INK)
    return page


def _on_paper(material: str) -> tuple[int, ...]:
    look = MATERIALS[material]
    return tuple(round(255 * (1 - look.alpha * (1 - c))) for c in look.rgb)


def snap(patterns, path: Path, preset: str = "desktop_3lvl", view=("Isometric", VIEW_ANGLES["Isometric"]), angle: float = 0.0, flap: int | None = None,
         frame: str = "world", context=(), section=None, size: tuple[int, int] = (800, 600)) -> Path:
    """One small picture of the solids that match, which fill it, with a legend made from what is in it. `context` is faint and does not widen the view."""
    solids = placed(preset, angle, flap, frame)
    shown = match_solids(solids, patterns)
    faded = [s for s in match_solids(solids, context) if not any(s is t for t in shown)] if context else []
    if section:
        def cut(some):
            pieces = [(s, piece) for s in some for piece in _cut([s], box(*section))]
            for s, piece in pieces:
                piece.kind = s.kind  # the legend counts kinds
            return [piece for _, piece in pieces]
        shown, faded = cut(shown), cut(faded)
        if not shown:
            raise ValueError("the section leaves nothing of the solids that match")
    name, (azimuth, elevation) = view
    axes = np.array(View((0, 0, 0), azimuth, elevation, 1).axes)
    bounds = [s.bounding_box() for s in shown]
    corners = np.array([(x, y, z) for b in bounds for x in (b.min.X, b.max.X) for y in (b.min.Y, b.max.Y) for z in (b.min.Z, b.max.Z)])
    low, high = (corners @ axes.T).min(axis=0), (corners @ axes.T).max(axis=0)
    wide, tall, _ = high - low
    height = max(tall, wide * size[1] / size[0], 1.0) * 1.08
    image, = shoot(shown, [View(tuple((low + high) / 2 @ axes), azimuth, elevation, height, size)], faded)
    for s in (*shown, *faded):
        BRepTools.Clean_s(s.wrapped)  # a cut piece shares edges with the cached part, whose edges would measure wrong with the mesh of the piece
    extent = " \u00d7 ".join(f"{v:.1f}" for v in np.ptp(corners, axis=0))
    header = f"{preset}  |  {name}  |  frame {frame}  |  drum {angle:g}\u00b0, flap {flap or 'closed'}  |  target {extent} mm" + "  |  section" * bool(section)
    groups = {}
    for s in shown:
        groups.setdefault(s.mat, []).append(s)
    entries = [(_on_paper(mat), f"{mat}: {_kinds(some)}") for mat, some in groups.items()]
    entries += [((232, 235, 238), f"faded context: {_kinds(faded)}")] if faded else []
    path.parent.mkdir(parents=True, exist_ok=True)
    _legend(image, header, entries).quantize(256, Image.Quantize.MAXCOVERAGE).save(path, optimize=True)  # a third of the size, in true colours
    return path


DRAW = {"hero": hero, "overview": overview, "chute": detail_chute}


def render_all(out: Path, only) -> list[Path]:
    """Serialize VTK on Windows to avoid exhausting framebuffer memory during a full render."""
    out.mkdir(parents=True, exist_ok=True)
    workers = 1 if sys.platform == "win32" else 3
    with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn")) as pool:
        jobs = [pool.submit(draw, name, out / f"{'detail_' * (key == 'chute')}{key}_{name}.png") for key, draw in DRAW.items() if key in only for name in PRESETS]
        jobs += [pool.submit(detail_feeder, out / "detail_feeder.png")] if "feeder" in only else []
        return [job.result() for job in jobs]
