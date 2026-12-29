"""PNG review sheets, rendered off-screen with VTK and annotated in true millimetres, and two clean pictures for the README."""

import multiprocessing
import re
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from math import cos, radians, sin
from pathlib import Path

import matplotlib
import numpy as np
import pyvista as pv
from build123d import Location, Pos, Solid, Vector
from PIL import Image, ImageDraw, ImageFont

from . import mini_helical as mini
from .analysis import ball_path, ball_path_discharge, envelope
from .assembly import build_sorter, sub
from .channels import channel_center
from .chute import crank_pin, servo_axis
from .core import MATERIALS, box, leaves, part
from .drum import FLAG_AT, FLAG_R, shaft_z, top_bearing_z
from .electronics import BUCK, PICO, PLATE, PSU, SERVOS, SWITCH, USB, plate_face
from .export import edge_segments, laser_sheets
from .params import PRESETS, VIEW_ANGLES, SorterConfig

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
    (faces, _), (width, height) = laser_sheets(cfg)[name], bed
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
        label, room = face.label, bb.size.X * view.size[1] / view.height
        size = 22 if room > 13 * len(label) else 14
        if font(size).getlength(label) > room:  # one word to a line, so that it stays on its own piece
            label = label.replace("_", "\n")
        draw.text(view.pixel(bb.center()), label, font=font(size), fill=INK, anchor="mm")
    return f"{title}, kerf {cfg.kerf} mm, grey frame {width} \u00d7 {height}", image


# Sheets ------------------------------------------------------------------

def near(solids, *patterns) -> list:
    """Those whose kind matches one of the patterns."""
    return [s for s in solids if any(re.fullmatch(p, s.kind) for p in patterns)]


def named(name: str, center, height: float, size=(1200, 1000)) -> View:
    """One of the views that the viewer has too."""
    return View(tuple(center), *VIEW_ANGLES[name], height, size)


def hero(name: str, path: Path) -> Path:
    """The whole machine from the front corner, with nothing written on it."""
    sorter = build_sorter(PRESETS[name])
    solids, bb = list(leaves(sorter)), envelope(sorter)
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
    overall = envelope(build_sorter(cfg)).size.X  # with every flap closed: their cranks stand out a little
    sorter = build_sorter(cfg, open_flap=1)
    solids, bb = list(leaves(sorter)), envelope(sorter)
    middle, tall = bb.center(), max(bb.size.Z, 560) * 1.3
    views = [named(v, middle, tall * (1.08 if v == "Isometric" else 1)) for v in ("Isometric", "Front", "Side", "Top")]
    iso, front, side, top = shoot(solids, views)
    (x0, x1), y, plate = cfg.frame_x, cfg.frame_y, cfg.feeder_plate_top
    v = views[1]  # +x is on the left here
    dimension(front, v, (x1, y, 0), (x1, y, plate), f"{plate:.0f} plate", (-90, 0))
    dimension(front, v, (x0, y, 0), (x0, y, bb.max.Z), f"{bb.max.Z:.0f}", (90, 0))
    dimension(front, v, (x0, y, 0), (x1, y, 0), f"{x1 - x0:.0f} frame, {overall:.0f} over all", (0, 45))
    r = cfg.drum_outer_radius
    dimension(front, v, (-r, 0, 0), (r, 0, 0), f"\u00d8{2 * r:.0f} drum", (0, 90))
    v = views[2]
    dimension(side, v, (0, -y, 0), (0, y, 0), f"{2 * y:.0f} frame", (0, 45))
    for level in range(1, cfg.levels + 1):
        z = cfg.level_z(level)
        dimension(side, v, (0, -y, z), (0, -y, z + cfg.wall_height(level)), f"level {level}: {cfg.bin_counts[level - 1]} bins", (-120, 0))
    v = views[3]
    dimension(top, v, (x0, y, 0), (x1, y, 0), f"{x1 - x0:.0f}", (0, 45))
    dimension(top, v, (x0, -y, 0), (x0, y, 0), f"{2 * y:.0f}", (60, 0))
    tiles = [("Isometric, flap 1 open", iso), ("Front (from +Y): chute left, electronics right", front), ("Side (from +X): chute side", side), ("Top", top)]
    return sheet(f"tinysorter {name}: {cfg.levels} levels, {cfg.bin_count} bins  (mm)", tiles, path)


def detail_drive(name: str, path: Path) -> Path:
    """Section through the axis: motor, both bearings, the one beam that carries the lower one, and the index sensor."""
    cfg = PRESETS[name]
    sorter = build_sorter(cfg, 0.0)
    frame, drive, drum = (list(leaves(sub(sorter, n))) for n in ("frame", "shaft_and_drive", "drum"))
    beams = near(frame, "base_.*", "gantry_beam", "post", "corner_bracket", "rubber_foot_body")
    plate, rotor = near(frame, "feeder_plate_.*"), near(drum, "bottom_journal", "top_journal", "shaft_2020", "coupling_shaft", "shelf_hub", "shelf_half")
    behind = box(-300, 300, -300, 0, -5, 800)
    top, zb, zt, cut = cfg.feeder_plate_top, cfg.bottom_bearing_z, top_bearing_z(cfg), _cut([*beams, *plate, *drive, *rotor], behind)

    v = named("Front", (0, 0, (top + 60) / 2), (top + 90) * 1.05)
    whole, = shoot(cut, [v])
    callout(whole, v, (15, 0, top + 45), "NEMA 17 PG5, 5:1,\nupright on the plate", (200, 90))
    callout(whole, v, (-12, 0, top - 20), "flexible jaw coupler:\ntorque only", (1000, 200))
    callout(whole, v, (18, 0, zt + 7), "upper 6204: floats", (180, 330))
    callout(whole, v, (-18, 0, zb + 7), "lower 6204:\ncarries the drum", (1010, 800))
    callout(whole, v, (0, 0, cfg.base_top - 10), "one base_cross_beam", (230, 940))
    dimension(whole, v, (-60, 0, zb), (-60, 0, zt), f"{zt - zb:.0f} between bearings", (110, 0))

    v = named("Front", (0, 0, cfg.base_top + 32), 120)
    low, = shoot(_cut([*beams, *drive, *rotor], behind), [v])
    callout(low, v, (-20, 0, zb + 7), "6204-ZZ, 20 \u00d7 47 \u00d7 14", (1030, 560))
    callout(low, v, (-26, -5, cfg.base_top + 4), "bottom_bearing_housing", (1020, 690))
    callout(low, v, (3, 0, cfg.base_top - 10), "base_cross_beam, 2020", (640, 950))
    callout(low, v, (FLAG_R, -8, cfg.base_top + 14), "index_sensor on the\near of the housing", (150, 420))
    callout(low, v, (0, 0, shaft_z(cfg)[0] + 14), "2020 shaft in its journal", (600, 90))

    v = View((10, 0, cfg.base_top + 14), -42, 4, 170)
    seat, = shoot([*near(frame, "base_cross_beam", "corner_bracket"), *near(drive, "bottom_bearing_housing", "bearing_6204", "index_sensor.*", "t_slot_screw", "m3_.*", "m5_.*"),
                   *near(drum, "bottom_journal")], [v])
    callout(seat, v, (FLAG_R * cos(radians(FLAG_AT)), FLAG_R * sin(radians(FLAG_AT)), cfg.base_top + 24), "index flag: one pulse a turn", (300, 90))
    callout(seat, v, (FLAG_R, 0, cfg.base_top + 14), "5 mm optical slot", (960, 860))
    callout(seat, v, (0, -35, cfg.base_top + 9), "two M5 into T-nuts,\nnothing drilled", (230, 860))

    v = View((0, 0, top - 10), 52, 24, 230)
    head, = shoot([*_cut(plate, box(-300, 300, -300, 0, 0, 800)), *near(frame, "gantry_beam"), *drive, *near(drum, "top_journal", "coupling_shaft", "shaft_2020")], [v])
    callout(head, v, (0, 21, top + 45), "PG5 motor", (250, 110))
    callout(head, v, (38, 0, zt + 5), "top_bearing_housing under\nthe two gantry beams", (260, 900))
    tiles = [(f"{name}: section through the axis", whole), ("Lower bearing on the middle beam", low), ("Housing, sensor and flag, shelf left out", seat), ("Head: plate cut open", head)]
    return sheet(f"Coaxial drive, {name}  (mm)", tiles, path)


def detail_chute(name: str, path: Path) -> Path:
    """How a piece falls into every level, and what moves the flaps."""
    cfg = PRESETS[name]
    # Drawn in the frame of the chute, so the whole machine is turned back by its angle
    x, tiles, back = (cfg.chute_near + cfg.chute_far) / 2, [], Location((0, 0, 0), (0, 0, -cfg.chute_angle))
    for level in range(1, cfg.levels + 1):
        last = level == cfg.levels
        size = cfg.ball_lower if last else cfg.ball_upper
        solids = list(leaves(build_sorter(cfg, cfg.index_deg(level), None if last else level), back))
        shown = [s for s in solids if s.kind.startswith(("bin_", "shelf_", "chute_", "sill_", "hood_visor", "flap_panel", "feeder_plate", "pivot", "C4_stator"))]
        v = View((x - 70, 0, cfg.under_plate / 2 + 20), -90, 0, cfg.under_plate * 1.2)
        behind = box(-10, 400, 0, 300, 0, 800)  # seen from -Y, so that the drum is on the left
        path_ = [(back * Pos(*p)).position for p in ball_path(cfg, level, size)]
        image, = shoot([*_cut(shown, behind), *balls(path_, size, 5)], [v])
        z = cfg.level_z(level) + cfg.front_height(level)
        callout(image, v, (cfg.lip(level)[0], 0, cfg.lip(level)[1]), f"{cfg.rim_clearance:g} over the rim", (300, round(v.pixel((0, 0, z))[1]) - 90))
        dimension(image, v, (cfg.drum_outer_radius, 0, 20), (cfg.chute_near, 0, 20), f"{cfg.chute_drum_clearance:g} to the drum", (0, 40))
        tiles.append((f"Level {level}: \u00d8{size:.0f} ball, " + ("every flap closed" if last else f"flap {level} open"), image))

    solids = list(leaves(build_sorter(cfg, cfg.index_deg(1)), back))
    chute = [s for s in solids if s.kind.startswith(("chute_", "sill_", "hood_visor", "flap_panel", "servo", "pushrod", "crank_arm", "pivot", "rod_collar", "flanged", "m3_"))
             and s.center().X > cfg.drum_outer_radius - 25 and s.center().Z < cfg.feeder_plate_top]
    middle = (x, 0, (cfg.hinge(1)[1] + 60) / 2 + 20)
    v = View(middle, 52, 14, cfg.under_plate * 1.12)
    outside, = shoot(chute, [v])
    v2 = View((x - 10, 0, middle[2]), 90, 0, cfg.under_plate * 1.12)
    side, = shoot(chute, [v2])
    for level in range(1, cfg.levels):
        (hx, hz), (sx, sz), out = cfg.hinge(level), servo_axis(cfg, level), cfg.half_width(level) + 30
        px, pz = crank_pin(cfg, level, 0)
        callout(side, v2, (hx, out, hz), f"hinge {level}", (150, round(v2.pixel((0, 0, hz))[1]) - 60))
        callout(side, v2, ((hx + sx) / 2 + px, out, (hz + sz) / 2 + pz), f"pushrod {level}, 36", (1010, round(v2.pixel((0, 0, hz))[1]) - 30))
        callout(side, v2, (sx, out, sz), f"servo {level}", (1010, round(v2.pixel((0, 0, sz))[1]) + 70))
    tiles += [("Stepped chute from outside", outside), ("Fixed servos and pushrods, from +Y", side)]
    v = View((x - 95, 0, 60), 90, 89.9, 400)
    low = cfg.levels
    parts_ = [s for s in solids if s.kind.startswith(("bin_22", "chute_", "sill_"))]
    plan, = shoot(_cut(parts_, box(0, 400, -200, 200, 0, cfg.level_z(low) + cfg.front_height(low) + 25)), [v])
    r = cfg.drum_outer_radius
    dimension(plan, v, (r, 0, 0), (cfg.chute_near, 0, 0), f"{cfg.chute_drum_clearance:g}", (0, 60))
    callout(plan, v, (120, 0, 100), f"{cfg.bin_counts[-1]} bins of {cfg.bin_angle(low):g}\u00b0", (900, 120))
    tiles.append((f"Level {low} under the end of the chute, cut open, from above", plan))
    return sheet(f"Chute, flaps and bins, {name}  (mm)", tiles, path)


def detail_feeder(path: Path) -> Path:
    """The mini helix, its drive and cradle, and both V2 channels. The same on both machines."""
    cfg: SorterConfig = PRESETS["desktop_2lvl"]
    sorter = build_sorter(cfg, 0.0)
    feeder, plate = list(leaves(sub(sorter, "feeder"))), near(leaves(sub(sorter, "frame")), "feeder_plate_.*")
    helix = list(leaves(next(c for c in sub(sorter, "feeder").children if c.label == "mini_helical"), sub(sorter, "feeder").location))
    here = Location((0, 0, cfg.feeder_plate_top)) * mini.place(cfg)
    tilted, turn = here * mini.tube_frame(cfg).location, cfg.helical_heading

    def at(x, y, z):  # along the barrel; x is up
        return tuple((tilted * Pos(x, y, z)).position)

    barrel = near(feeder, "helical_barrel")
    channels = [s for s in feeder if s.kind.startswith(("C3_", "C4_", "stand_key", "c3_stand"))]
    motor = near(leaves(sub(sorter, "shaft_and_drive")), "nema17_pg5.*")
    top = cfg.feeder_plate_top
    v1 = named("Isometric", (10, 0, top + 140), 620)
    v2 = named("Top", (10, 0, top), 560)
    all_, above = shoot([*feeder, *plate, *motor], [v1, v2])
    c3, c4 = (channel_center(cfg, n) + Vector(0, 0, top) for n in ("C3", "C4"))
    callout(all_, v1, at(mini.INNER, 0, mini.LENGTH), "mini_helical: fill here", (250, 90))
    callout(all_, v1, tuple(c4 + Vector(0, 119, 40)), "C4, on the plate", (960, 900))
    callout(all_, v1, tuple(c3 + Vector(0, 119, 30)), f"C3, {cfg.c3_drop:.0f} higher", (1040, 180))
    dimension(above, v2, tuple(c3), tuple(c4), f"{(Vector(c3.X, c3.Y) - Vector(c4.X, c4.Y)).length:.1f}")
    callout(above, v2, (*cfg.from_chute((cfg.chute_near + cfg.chute_far) / 2, 0), top), f"C4 drops into the chute,\nturned by {cfg.chute_angle:g}°", (260, 930))

    half = here * box(-600, 300, 0 + cfg.helical_lip_side, 400, -10, 420)  # cut along the barrel
    v = View(at(0, 0, mini.LENGTH / 2), turn - 90, 0, 330)
    balls_ = [s.moved(Location()) for s in balls(ball_path_discharge(cfg, 40), 40, 4)]
    long, = shoot([*_cut([*helix, *plate, *near(channels, "C3_stator", "C3_rotor")], half), *balls_], [v])
    callout(long, v, at(-mini.INNER + mini.FIN, 0, 95), "one printed inner flight", (330, 90))
    callout(long, v, at(-mini.TRACK, 0, sum(mini.TRACK_Z) / 2), "rolling track and gear", (700, 930))
    callout(long, v, at(0, 0, 5), "third 608: axis\nand thrust", (180, 420) if v.pixel(at(0, 0, 5))[0] < 600 else (1050, 420))
    callout(long, v, at(-mini.INNER, 0, mini.LENGTH), "lip over C3", (1000, 160) if v.pixel(at(0, 0, mini.LENGTH))[0] > 600 else (200, 160))

    zc = sum(mini.GEAR_Z) / 2
    slab = tilted * box(-300, 300, -300, 300, -60, zc)
    v = View(at(-35, 0, zc), turn, cfg.helical_tilt, 260)
    mesh, = shoot(_cut(helix, slab), [v])
    callout(mesh, v, at(mini.TRACK, 0, zc), f"{mini.TEETH} teeth, module {mini.MODULE:g}", (900, 90))
    callout(mesh, v, at(-mini.AXES, 0, zc), f"drive_pinion, {mini.PINION} teeth", (930, 930))
    a = radians(mini.CONTACT)
    for s, spot in ((-1, (1040, 700)), (1, (170, 700))):
        callout(mesh, v, at(-(mini.TRACK + mini.ROLLER) * cos(a), s * (mini.TRACK + mini.ROLLER) * sin(a), zc - 4), "608 under the track", spot)

    v = View(at(-60, 0, 70), turn + 128, 20, 330)
    cradle, = shoot([s for s in helix if s.kind != "helical_barrel"] + plate, [v])
    callout(cradle, v, at(0, 0, 3), "rear 608", (1050, 330))
    callout(cradle, v, at(-(mini.TRACK + mini.ROLLER) * cos(a), (mini.TRACK + mini.ROLLER) * sin(a), 118), "front 608", (640, 90))
    stand = [s.moved(tilted.inverse()) for s in barrel]
    v = View((0, 0, 75), 52, 38, 350)
    alone, = shoot([*stand, part(box(-110, 110, -110, 110, -1, 0), "bed", "feeder")], [v])
    callout(alone, v, (mini.INNER, 0, mini.LENGTH), f"Ø{2 * mini.BODY:.0f} × {mini.LENGTH:.0f}, one print, no support", (600, 60))
    tiles = [("Helix, C3 and C4 over the plate", all_), ("From above", above), ("Cut along the barrel, with a \u00d840 ball", long), ("Section through the teeth", mesh),
             ("Cradle and 3 \u00d7 608, barrel lifted out", cradle), ("The barrel as it prints, on a bed of 220 \u00d7 220", alone)]
    return sheet("Feeder: mini helix, C3 and C4, the same on both machines  (mm)", tiles, path)


def detail_electronics(path: Path) -> Path:
    """What hangs on the plate beside the drum."""
    tiles = []
    for name, cfg in PRESETS.items():
        sorter = build_sorter(cfg, 0.0)
        units = [s for s in leaves(sub(sorter, "electronics")) if "camera" not in s.kind]
        face = plate_face(cfg)

        def at(u, v_, w=0.0):
            return tuple(face.from_local_coords((u, v_, w)))

        v = View(at(PLATE[0] / 2, PLATE[1] / 2), 0, 0, 370)
        image, = shoot(units, [v])
        for (u, w), text, spot in ((PSU, "power_supply 24 V 120 W,\nwhole, in its cradle", (250, 60)), (SWITCH, "power_switch", (420, 950)), (PICO, "SKR Pico", (960, 940)),
                                   (BUCK, "24 to 6 V", (1080, 420)), (USB, "USB-C", (1050, 60)), *([(SERVOS, "PCA9685", (760, 60))] if cfg.levels == 3 else [])):
            callout(image, v, at(u, w, 20), text, spot)
        dimension(image, v, at(0, 0), at(PLATE[0], 0), f"{PLATE[0]:.0f}", (0, 25))
        tiles.append((f"{name}, seen from the drum", image))
        v = named("Isometric", at(PLATE[0] / 2, PLATE[1] / 2, 60), 640)
        drum = near(leaves(sub(sorter, "drum")), "bin_.*", "shelf_half")
        tiles.append((f"{name} in the frame, drum drawn faintly", shoot([*units, *near(leaves(sub(sorter, "frame")), "post", "base_.*", "top_beam", "gantry_beam")], [v], faded=drum)[0]))
    tiles.append(_sheet_tile(PRESETS["desktop_3lvl"], "birch_6mm_3", "DXF of the plate, the same for both", (400, 300)))
    return sheet("Electronics plate  (mm)", tiles, path)


SHEETS = {"overview": overview, "detail_drive": detail_drive, "detail_chute": detail_chute, "hero": hero}


def render_all(out: Path) -> list[Path]:
    """One process per sheet: they share nothing, and VTK keeps to its own process. Three at a time, about 1 GB each."""
    out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=3, mp_context=multiprocessing.get_context("spawn")) as pool:
        jobs = [pool.submit(draw, name, out / f"{sheet_}_{name}.png") for sheet_, draw in SHEETS.items() for name in PRESETS]
        jobs += [pool.submit(detail_feeder, out / "detail_feeder.png"), pool.submit(detail_electronics, out / "detail_electronics.png")]
        return [job.result() for job in jobs]
