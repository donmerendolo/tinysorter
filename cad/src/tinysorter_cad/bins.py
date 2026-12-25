"""Laser-cut 3 mm plywood bins with tab-and-slot joints.

Each panel is one flat sketch plus the plane that places it, so the 3D solid and the
DXF outline cannot disagree. Bin frame: the drum axis is Z, the bin points along +X
and z = 0 is the lower edge of its walls.

Load path: the floor hangs on tabs in closed slots of the side walls, and the side walls
carry the hooks. No glue line works in tension.
"""

from dataclasses import dataclass
from functools import lru_cache
from itertools import product
from math import ceil, cos, radians, sin, sqrt, tan

from build123d import (
    Axis, ExportDXF, Face, Kind, Plane, Pos, Shape, Solid, Unit, Vector, extrude,
    offset,
)

from .core import box, part, polygon, prism, rounded
from .params import GRID_ORIGIN_DEG, SorterConfig


CORNER = 2.5  # radius of every plywood corner that a hand can touch: no splinters, no burnt tips
RIM = 2.0  # front corner of the side walls: with it the mouth keeps 20 mm on either side of the chute
HOOK_TIP, HOOK_ROOT = 2.0, 0.8  # of a hook; the root stays clear of the edge of its slot
ARM_ROOT = 1.0  # where the arm of the hooks leaves the side wall


@dataclass(frozen=True)
class BinSpec:
    angle: int
    r_out: float
    back_x: float
    back_h: float
    side_h: float
    front_h: float
    facet_max: float  # widest front facet, degrees
    slant: float = 0.0
    shoulder_r: float | None = None  # where a tall side starts to slope down
    step_r: float | None = None  # where it reaches front height
    hooks: bool = False
    tilt: float = 0.0  # floor, falling towards the front
    pad_on_floor: bool = False  # where the optional EVA goes; otherwise on the back wall
    notches: tuple[tuple[float, float], ...] = ()  # under the side walls, for the deck locators


@dataclass(frozen=True)
class Panel:
    name: str
    sketch: Face
    plane: Plane  # +z is the thickness direction
    material: str = "ply"

    def solid(self, thickness: float) -> Solid:
        return part(extrude(self.plane * self.sketch, amount=thickness), self.name, self.material)


def upper_spec(cfg: SorterConfig, angle: int) -> BinSpec:
    return BinSpec(
        angle, cfg.drum_outer_radius, cfg.bin_back_apothem, cfg.bin_back_height,
        cfg.bin_side_height, cfg.bin_front_height, facet_max=45, slant=cfg.bin_front_slant,
        shoulder_r=cfg.side_shoulder_radius, step_r=cfg.side_step_radius, hooks=True,
        tilt=cfg.bin_floor_tilt,
    )


def bottom_spec(cfg: SorterConfig) -> BinSpec:
    return BinSpec(
        cfg.bottom_bin_angle, cfg.bottom_ring_outer_radius, cfg.bottom_ring_back_apothem,
        cfg.bottom_wall_height, cfg.bottom_divider_height, cfg.bottom_wall_height,
        facet_max=15, pad_on_floor=True, notches=locator_necks(cfg),
    )


NECK_REACH = 6.0  # a neck runs this far to either side of its grid line, into the pads


def locator_necks(cfg: SorterConfig) -> tuple[tuple[float, float], tuple[float, float]]:
    """Radii between which the inner and the outer locating ring cross a grid line."""
    h, n = radians(cfg.bottom_bin_angle / 2), cfg.locator_neck
    inner = (cfg.bottom_ring_back_apothem + cfg.ply + cfg.locator_play) / cos(h) + 0.6
    apothem, delta = locator_front(cfg)
    outer = apothem / cos(delta) - NECK_REACH * tan(delta)
    return (inner, inner + n), (outer - n, outer)


def locator_front(cfg: SorterConfig) -> tuple[float, float]:
    """Apothem of the outer locating ring and half the angle of one front facet of a bin."""
    h = radians(cfg.bottom_bin_angle / 2)
    delta = h / ceil(cfg.bottom_bin_angle / 15)
    rim = (cfg.bottom_ring_outer_radius - cfg.slot_ligament) * cos(delta)
    return rim - cfg.ply - cfg.locator_play, delta


def convex_hull(points):
    """Convex hull, counter-clockwise (monotone chain)."""
    pts = sorted(set((round(x, 6), round(y, 6)) for x, y in points))

    def half(seq):
        out = []
        for p in seq:
            while len(out) > 1 and (
                (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1])
                - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])
            ) <= 1e-9:
                out.pop()
            out.append(p)
        return out[:-1]

    return half(pts) + half(reversed(pts))


@lru_cache(maxsize=None)
def bin_panels(cfg: SorterConfig, spec: BinSpec) -> tuple[Panel, ...]:
    t, fit = cfg.ply, cfg.joint_fit
    h = radians(spec.angle / 2)
    w_out, w_in = cfg.bin_gap / 2, cfg.bin_gap / 2 + t  # side wall faces, from the sector plane
    beta = radians(spec.slant)
    count = ceil(spec.angle / spec.facet_max - 1e-9)
    delta = h / count  # half angle of one front facet
    phis = [-h + delta * (2 * j + 1) for j in range(count)]

    # Front facet: v runs up the slope, q runs inward through the thickness.
    apothem_top = (spec.r_out - cfg.slot_ligament) * cos(delta)
    v_max = (spec.front_h - t * sin(beta)) / cos(beta)
    apothem_bot = apothem_top - v_max * sin(beta)

    def front_d(v, q):
        return apothem_bot + v * sin(beta) - q * cos(beta)

    def front_z(v, q):
        return v * cos(beta) + q * sin(beta)

    def side_s(d, w, half):
        """Distance along the side wall where depth w meets a plane at distance d."""
        return (d - w * sin(half)) / cos(half)

    # Floor. (x, q) is a point of the floor: x along the radius on its underside, q through its
    # thickness. The underside is at z0 where it meets the front wall and rises inward.
    z0 = cfg.bin_floor_z
    tau = radians(spec.tilt)
    d_floor = front_d((z0 - t * sin(beta)) / cos(beta), t) - fit  # inner front face at z0

    def floor_x(x, q):
        return x + q * sin(tau)

    def floor_z(x, q):
        return z0 + (d_floor - x) * tan(tau) + q * cos(tau)

    side_slots, panels = [], []

    # Side tabs of the front wall
    front_tabs = [(15.0, 45.0)] if spec.hooks else [(20.0, 45.0), (70.0, 92.0)]
    for v1, v2 in front_tabs:
        corners = product((v1 - fit, v2 + fit), (-fit, t + fit), (w_out, w_in))
        side_slots.append(convex_hull(
            (side_s(front_d(v, q), w, delta), front_z(v, q)) for v, q, w in corners))

    # Front facets

    def front_slot(phi):
        """Slot of one facet for the floor tab, as (across, up the slope) points."""
        corners = []
        for x, q, side in product((-10 - fit, 10 + fit), (0, t), (-1, 1)):
            v = z0 / cos(beta)
            for _ in range(4):  # the height of a tilted floor depends on where v puts us
                radius = front_d(v, q) * cos(phi) - x * sin(phi)
                height = z0 + (d_floor - radius) * tan(tau) + (t / cos(tau) if side > 0 else 0)
                v = (height - q * sin(beta)) / cos(beta)
            corners.append((x, v + side * fit))
        return convex_hull(corners)

    for j, phi in enumerate(phis):
        e = Vector(cos(phi), sin(phi), 0)
        tangent = Vector(-sin(phi), cos(phi), 0)
        slope = e * sin(beta) + Vector(0, 0, cos(beta))
        normal = e * cos(beta) - Vector(0, 0, sin(beta))

        def edge(outermost):
            """(v, half width) pairs up one edge of the facet, tabs included."""
            def body(v):
                gap = w_in / cos(delta) + fit if outermost else 0.05
                return front_d(v, t) * tan(delta) - gap

            def tab(v):
                return front_d(v, t) * tan(delta) - w_out / cos(delta) - fit

            points = [(0.0, body(0.0))]
            for v1, v2 in front_tabs if outermost else []:
                points += [(v1, body(v1)), (v1, tab(v1)), (v2, tab(v2)), (v2, body(v2))]
            return points + [(v_max, body(v_max))]

        right, left = edge(j == count - 1), edge(j == 0)
        outline = [(x, v) for v, x in right] + [(-x, v) for v, x in reversed(left)]
        outline = polygon(outline)
        free = [(x, v_max) for x, end in ((right[-1][1], j == count - 1), (-left[-1][1], j == 0)) if end]
        if free:  # the outer top corners; between two facets the edge runs on
            outline = rounded(outline, CORNER, *free)
        sketch = outline - polygon(front_slot(phi))
        plane = Plane(origin=e * apothem_bot - normal * t, x_dir=tangent, z_dir=normal)
        assert (plane.y_dir - slope).length < 1e-6
        panels.append(Panel(f"front_{j + 1}", sketch.face(), plane, "ply_front"))

    # Back wall, held by the side walls
    back_tabs = [(18.0, 38.0), (68.0, 88.0)]
    half_body = spec.back_x * tan(h) - w_in / cos(h) - fit
    half_tab = spec.back_x * tan(h) - w_out / cos(h) - fit
    edge_pts = [(half_body, 0.0)]
    for v1, v2 in back_tabs:
        edge_pts += [(half_body, v1), (half_tab, v1), (half_tab, v2), (half_body, v2)]
        side_slots.append(convex_hull(
            (side_s(d, w, h), z) for d, w, z in product(
                (spec.back_x - fit, spec.back_x + t + fit), (w_out, w_in), (v1 - fit, v2 + fit))))
    edge_pts.append((half_body, spec.back_h))
    lo, hi = floor_z(spec.back_x + t, 0) - fit, floor_z(spec.back_x, t) + fit
    back = polygon(edge_pts + [(-x, z) for x, z in reversed(edge_pts)])
    back = rounded(back, CORNER, (half_body, spec.back_h), (-half_body, spec.back_h))
    back -= polygon(
        [(-10 - fit, lo), (10 + fit, lo), (10 + fit, hi), (-10 - fit, hi)])
    panels.append(Panel("back", back.face(), Plane(
        origin=(spec.back_x, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))))

    # Floor, drawn in plan and stretched along the slope at the end
    x_back = spec.back_x + t + fit

    def y_side(x, w):
        return x * tan(h) - w / cos(h)

    # outermost facet line meets the inner side face
    s_corner = side_s(d_floor, w_in + fit, delta)
    corner = (s_corner * cos(h) + (w_in + fit) * sin(h), s_corner * sin(h) - (w_in + fit) * cos(h))
    span = corner[0] - x_back
    right = [(x_back, y_side(x_back, w_in + fit))]
    # In bottom bins both tabs make room for the notches of the locating rings, with 3 mm of wood between
    for a, b in ((0.135, 0.395), (0.54, 0.80)) if spec.notches else ((0.12, 0.38), (0.62, 0.88)):
        x1, x2 = x_back + a * span, x_back + b * span
        right += [(x1, y_side(x1, w_in + fit)), (x1, y_side(x1, w_out + fit)),
                  (x2, y_side(x2, w_out + fit)), (x2, y_side(x2, w_in + fit))]
        side_slots.append(convex_hull(
            (side_s(floor_x(x, q), w, h), floor_z(x, q)) for x, w, q in product(
                (x1 - fit, x2 + fit), (w_out, w_in), (-fit, t + fit))))
    right.append(corner)
    inner = []
    for j in range(count - 1, 0, -1):  # vertices between facets
        psi, r = -h + 2 * delta * j, d_floor / cos(delta)
        inner.append((r * cos(psi), r * sin(psi)))

    def flat(points):
        return polygon([(d_floor + (x - d_floor) / cos(tau), y) for x, y in points])

    floor = flat(right + inner + [(x, -y) for x, y in reversed(right)])
    floor += flat([(x_back + 1, -10), (x_back + 1, 10), (spec.back_x + 0.1, 10),
                   (spec.back_x + 0.1, -10)])
    d_tab = front_d(z0 / cos(beta), 0) - 0.1
    for phi in phis:
        floor += flat([(d * cos(phi) - y * sin(phi), d * sin(phi) + y * cos(phi)) for d, y in (
            (d_floor - 1, -10), (d_tab, -10), (d_tab, 10), (d_floor - 1, 10))])
    slope = Vector(cos(tau), 0, -sin(tau))
    panels.append(Panel("floor", floor.face(), Plane(
        origin=Vector(d_floor, 0, z0) - slope * d_floor, x_dir=slope,
        z_dir=(sin(tau), 0, cos(tau)))))

    # Side walls: the cantilever beams of the bin
    s_in = spec.back_x / cos(h) - 5.2
    s_out = sqrt(spec.r_out**2 - w_in**2)
    s_bot = s_out - spec.front_h * tan(beta) / cos(delta)
    top = [(s_out, min(spec.front_h, spec.side_h))]
    if spec.step_r:
        top += [(spec.step_r, spec.front_h), (spec.shoulder_r, spec.side_h)]
    for sign, name, hook in ((1, "side_left", 0), (-1, "side_right", 1)):
        outline = [(s_in, 0.0)]
        for s1, s2 in spec.notches:
            a, b, high = s1 - cfg.locator_play, s2 + cfg.locator_play, t + 0.4
            outline += [(a, 0.0), (a, high), (b, high), (b, 0.0)]
        outline += [(s_bot, 0.0), *top]
        if spec.hooks:
            r1, r2 = cfg.hook_radii[hook]
            arm = spec.side_h - cfg.hook_arm_height
            tip = arm - cfg.hook_lift_play - cfg.hook_drop
            outline += [(r1 + fit, spec.side_h), (r1 + fit, tip), (r2 - fit, tip),
                        (r2 - fit, arm), (s_in, arm)]
        else:
            outline.append((s_in, spec.side_h))
        sketch = rounded(polygon(outline), RIM, top[0])
        if spec.hooks:
            sketch = rounded(sketch, CORNER, (r1 + fit, spec.side_h))
            sketch = rounded(sketch, HOOK_TIP, (r1 + fit, tip), (r2 - fit, tip))
            sketch = rounded(sketch, HOOK_ROOT, (r2 - fit, arm))
            sketch = rounded(sketch, ARM_ROOT, (s_in, arm))
        else:
            sketch = rounded(sketch, CORNER, (s_in, spec.side_h))
        for slot in side_slots:
            sketch -= polygon(slot)
        u = Vector(cos(h), sign * sin(h), 0)
        inward = Vector(sin(h), -sign * cos(h), 0)
        plane = Plane(origin=inward * (w_out if sign > 0 else w_in), x_dir=u,
                      z_dir=inward * sign)
        panels.append(Panel(name, sketch.face(), plane))
    return tuple(panels)


@lru_cache(maxsize=None)
def bin_solids(cfg: SorterConfig, spec: BinSpec) -> tuple[Shape, ...]:
    solids = [p.solid(cfg.ply) for p in bin_panels(cfg, spec)]
    eva = cfg.eva_thickness
    if eva:
        if spec.pad_on_floor:
            z0 = cfg.bin_floor_z + cfg.ply + 0.1
            pad = _interior(cfg, spec, 0.1) & box(-400, 400, -400, 400, z0, z0 + eva)
        else:
            x0 = spec.back_x + cfg.ply + 0.1
            pad = _interior(cfg, spec, 0.1) & box(x0, x0 + eva, -400, 400, 0, spec.back_h - 4)
        solids.append(part(pad, "eva_pad", "eva"))
    return tuple(solids)


def between_walls(cfg: SorterConfig, spec: BinSpec, margin: float) -> Shape:
    """Space between the four walls of a bin from z = 0 up, `margin` clear of the plywood."""
    t, h = cfg.ply, radians(spec.angle / 2)
    count = ceil(spec.angle / spec.facet_max - 1e-9)
    beta, delta = radians(spec.slant), h / count
    x0, x1, top = spec.back_x + t + margin, spec.r_out + 20, 150.0
    w = cfg.bin_gap / 2 + t + margin
    y0, y1 = (x * tan(h) - w / cos(h) for x in (x0, x1))
    space = prism([(x0, -y0), (x1, -y1), (x1, y1), (x0, y0)], Plane.XY, top)
    apothem = (spec.r_out - cfg.slot_ligament) * cos(delta)

    def inner(z):  # inner front face at height z
        return apothem - (spec.front_h - z) * tan(beta) - (t + margin) / cos(beta)

    for j in range(count):
        phi = -h + delta * (2 * j + 1)
        plane = Plane(origin=(0, 0, 0), x_dir=(cos(phi), sin(phi), 0),
                      z_dir=(sin(phi), -cos(phi), 0))  # its y points up
        space &= prism([(-300, 0), (inner(0), 0), (inner(top), top), (-300, top)], plane, 400,
                       both=True)
    return space


def _interior(cfg: SorterConfig, spec: BinSpec, margin: float) -> Shape:
    """Space above the floor of a bin, open upwards, `margin` clear of the plywood."""
    space = between_walls(cfg, spec, margin)
    floor = next(p for p in bin_panels(cfg, spec) if p.name == "floor").plane
    origin = floor.origin + floor.z_dir * (cfg.ply + margin)
    above = Plane(origin=origin, x_dir=floor.x_dir, z_dir=floor.z_dir)
    return space & above * box(-400, 400, -400, 400, 0, 300)


@lru_cache(maxsize=None)
def payload(cfg: SorterConfig, spec: BinSpec) -> Solid:
    """Loose LEGO in a full bin: 5 mm below the front rim, then rising inward at the repose
    angle. The rise starts where it keeps the heap 2 mm below the side walls everywhere, so
    nothing spills sideways."""
    pad = cfg.eva_thickness
    rim = min(spec.front_h, spec.side_h) - 5
    cap = min(spec.side_h, spec.back_h) - 8
    rise = tan(radians(cfg.repose_deg))
    start = spec.r_out
    if spec.step_r:  # the heap may gain 3 mm by the radius where the side walls start to rise
        start = spec.step_r * cos(radians(spec.angle / 2)) + 3 / rise
    x_cap = start - (cap - rim) / rise
    profile = [(0, 0), (400, 0), (400, rim), (start, rim)]
    profile += [(x_cap, cap), (0, cap)] if x_cap > 0 else [(0, rim + start * rise)]
    heap = _interior(cfg, spec, 0.3) & prism(profile, Plane.XZ, 400, both=True)
    if pad and spec.pad_on_floor:
        heap &= box(0, 400, -400, 400, cfg.bin_floor_z + cfg.ply + pad + 0.3, 300)
    elif pad:
        heap &= box(spec.back_x + cfg.ply + pad + 0.3, 400, -400, 400, 0, 300)
    return heap.solids()[0]


@lru_cache(maxsize=None)
def forward_payload(cfg: SorterConfig, spec: BinSpec, fill: float) -> Solid:
    """The worst place for LEGO in a bin on a table: packed against the slanted front wall.

    The free surface always starts at the rim of the front wall. With `fill` = 1 it is flat and the
    bin is brim-full; a normal heap holds more, but all of the extra lies towards the back. With
    less it falls inward, as steeply as it takes to keep that share of a normal full load forward.
    Loose LEGO would slide back from such a slope, so real margins are larger."""
    delta = radians(spec.angle / 2) / ceil(spec.angle / spec.facet_max - 1e-9)
    rim = (spec.r_out - cfg.slot_ligament) * cos(delta) - (cfg.ply + 0.3) / cos(radians(spec.slant))
    space, top = _interior(cfg, spec, 0.3), spec.front_h

    def below(slope):
        x, z = rim - 400 * cos(slope), top - 400 * sin(slope)
        profile = [(rim, top), (x, z), (x, -500), (400, -500), (400, top)]
        return space & prism(profile, Plane.XZ, 400, both=True)

    if fill >= 1:
        return below(0.0).solids()[0]
    target = fill * payload(cfg, spec).volume
    flat, steep = 0.0, radians(89)
    for _ in range(14):
        middle = (flat + steep) / 2
        held = sum(s.volume for s in below(middle).solids())
        flat, steep = (middle, steep) if held > target else (flat, middle)
    return below(flat).solids()[0]


def bin_centers(angle: int) -> list[float]:
    """Drum angles of the bin centres; walls always fall on the 15 deg grid."""
    return [(GRID_ORIGIN_DEG + angle * (i + 0.5)) % 360 for i in range(360 // angle)]


def grow(face: Face, amount: float) -> Face:
    """Outline moved outwards, and holes inwards, by half a kerf."""
    try:
        return offset(face, amount=amount, kind=Kind.INTERSECTION).face()
    except RuntimeError:  # the kernel rejects some near-flat corners; arcs always work
        return offset(face, amount=amount, kind=Kind.ARC).face()


def flat_sheet(cfg: SorterConfig, spec: BinSpec, kerf: float | None = None) -> list[Face]:
    """All panels of one bin on a sheet of 300 x 300 mm, or 400 x 300 mm when that is too small."""
    faces = [(p.name, p.sketch) for p in bin_panels(cfg, spec)]
    small = nest(cfg, faces, 298.0, kerf)
    fits = max(f.bounding_box().max.Y for f in small) <= 298
    return small if fits else nest(cfg, faces, 398.0, kerf)


def nest(cfg: SorterConfig, sketches, width: float, kerf: float | None = None,
         gap: float = 5.0) -> list[Face]:
    """Named sketches on one sheet, outlines grown by half the kerf. They are stood upright, or laid
    down when too long for the 300 mm side of a bed, and placed on shelves, tallest first."""
    kerf = cfg.kerf if kerf is None else kerf
    upright = []
    for name, sketch in sketches:
        face = grow(sketch, kerf / 2) if kerf else sketch
        size = face.bounding_box().size
        if (size.Y >= size.X) == (max(size) > 298):
            face = face.rotate(Axis.Z, 90)
        face.label = name
        upright.append(face)
    upright.sort(key=lambda f: -f.bounding_box().size.Y)

    shelves, placed, y = [], [], 0.0  # shelf: [next free x, y]
    for face in upright:
        bb = face.bounding_box()
        shelf = next((s for s in shelves if s[0] + bb.size.X <= width), None)
        if shelf is None:
            shelf = [0.0, y]
            shelves.append(shelf)
            y += bb.size.Y + gap
        spot = Pos(shelf[0] - bb.min.X, shelf[1] - bb.min.Y) * face
        spot.label = face.label
        placed.append(spot)
        shelf[0] += bb.size.X + gap
    return placed


def write_dxf(faces: list[Face], path) -> None:
    dxf = ExportDXF(unit=Unit.MM)
    dxf.add_layer("CUT", color="red")
    for face in faces:
        dxf.add_shape(face, layer="CUT")
    dxf.write(str(path))
