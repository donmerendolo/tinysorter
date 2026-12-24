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
from math import ceil, cos, degrees, radians, sin, sqrt, tan

from build123d import (
    Axis, Circle, ExportDXF, Face, Kind, Plane, Pos, Rot, Shape, Solid, Unit, Vector, extrude,
    offset,
)

from .core import part, polygon, prism
from .params import GRID_ORIGIN_DEG, SorterConfig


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
    peg_x: float | None = None  # floor holes for the deck pegs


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
    )


def bottom_spec(cfg: SorterConfig) -> BinSpec:
    return BinSpec(
        cfg.bottom_bin_angle, cfg.bottom_ring_outer_radius, cfg.bottom_ring_back_apothem,
        cfg.bottom_wall_height, cfg.bottom_divider_height, cfg.bottom_wall_height,
        facet_max=15, peg_x=cfg.bottom_ring_outer_radius - 36,
    )


def _hull(points):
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

    side_slots, panels = [], []

    # Side tabs of the front wall
    front_tabs = [(13.0, 33.0)] if spec.front_h < 80 else [(20.0, 45.0), (70.0, 92.0)]
    for v1, v2 in front_tabs:
        corners = product((v1 - fit, v2 + fit), (-fit, t + fit), (w_out, w_in))
        side_slots.append(_hull(
            (side_s(front_d(v, q), w, delta), front_z(v, q)) for v, q, w in corners))

    # Front facets
    z0, z1 = cfg.bin_floor_z, cfg.bin_floor_z + t
    slot_lo = (z0 - t * sin(beta)) / cos(beta) - fit
    slot_hi = z1 / cos(beta) + fit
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
        sketch = polygon(outline) - polygon(
            [(-10 - fit, slot_lo), (10 + fit, slot_lo), (10 + fit, slot_hi), (-10 - fit, slot_hi)])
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
        side_slots.append(_hull(
            (side_s(d, w, h), z) for d, w, z in product(
                (spec.back_x - fit, spec.back_x + t + fit), (w_out, w_in), (v1 - fit, v2 + fit))))
    edge_pts.append((half_body, spec.back_h))
    back = polygon(edge_pts + [(-x, z) for x, z in reversed(edge_pts)]) - polygon(
        [(-10 - fit, z0 - fit), (10 + fit, z0 - fit), (10 + fit, z1 + fit), (-10 - fit, z1 + fit)])
    panels.append(Panel("back", back.face(), Plane(
        origin=(spec.back_x, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))))

    # Floor
    x_back = spec.back_x + t + fit
    d_floor = front_d((z0 - t * sin(beta)) / cos(beta), t) - fit  # inner front face at floor level

    def y_side(x, w):
        return x * tan(h) - w / cos(h)

    # outermost facet line meets the inner side face
    s_corner = side_s(d_floor, w_in + fit, delta)
    corner = (s_corner * cos(h) + (w_in + fit) * sin(h), s_corner * sin(h) - (w_in + fit) * cos(h))
    span = corner[0] - x_back
    right = [(x_back, y_side(x_back, w_in + fit))]
    for a, b in ((0.12, 0.38), (0.62, 0.88)):
        x1, x2 = x_back + a * span, x_back + b * span
        right += [(x1, y_side(x1, w_in + fit)), (x1, y_side(x1, w_out + fit)),
                  (x2, y_side(x2, w_out + fit)), (x2, y_side(x2, w_in + fit))]
        side_slots.append(_hull(
            (side_s(x, w, h), z) for x, w, z in product(
                (x1 - fit, x2 + fit), (w_out, w_in), (z0 - fit, z1 + fit))))
    right.append(corner)
    inner = []
    for j in range(count - 1, 0, -1):  # vertices between facets
        psi, r = -h + 2 * delta * j, d_floor / cos(delta)
        inner.append((r * cos(psi), r * sin(psi)))
    floor = polygon(right + inner + [(x, -y) for x, y in reversed(right)])
    floor += polygon([(x_back + 1, -10), (x_back + 1, 10), (spec.back_x + 0.1, 10),
                      (spec.back_x + 0.1, -10)])
    d_tab = front_d(z0 / cos(beta), 0) - 0.1
    front_tab = polygon([(d_floor - 1, -10), (d_tab, -10), (d_tab, 10), (d_floor - 1, 10)])
    for phi in phis:
        floor += Rot(0, 0, degrees(phi)) * front_tab
    if spec.peg_x:
        for y in (-35, 35):
            floor -= Pos(spec.peg_x, y) * Circle(3.6)
    panels.append(Panel("floor", floor.face(), Plane.XY.offset(z0)))

    # Side walls: the cantilever beams of the bin
    s_in = spec.back_x / cos(h) - 5.2
    s_out = sqrt(spec.r_out**2 - w_in**2)
    s_bot = s_out - spec.front_h * tan(beta) / cos(delta)
    top = [(s_out, min(spec.front_h, spec.side_h))]
    if spec.step_r:
        top += [(spec.step_r, spec.front_h), (spec.shoulder_r, spec.side_h)]
    for sign, name, hook in ((1, "side_left", 0), (-1, "side_right", 1)):
        outline = [(s_in, 0.0), (s_bot, 0.0), *top]
        if spec.hooks:
            r1, r2 = cfg.hook_radii[hook]
            arm = spec.side_h - cfg.hook_arm_height
            tip = arm - cfg.hook_lift_play - cfg.hook_drop
            outline += [(r1 + fit, spec.side_h), (r1 + fit, tip), (r2 - fit, tip),
                        (r2 - fit, arm), (s_in, arm)]
        else:
            outline.append((s_in, spec.side_h))
        sketch = polygon(outline)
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
    h = radians(spec.angle / 2)
    x0 = spec.back_x + cfg.ply + 0.1
    half = x0 * tan(h) - (cfg.bin_gap / 2 + cfg.ply) / cos(h) - 0.4
    pad = prism([(-half, cfg.bin_floor_z + cfg.ply + 0.2), (half, cfg.bin_floor_z + cfg.ply + 0.2),
                 (half, spec.back_h - 4), (-half, spec.back_h - 4)],
                Plane(origin=(x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)), cfg.eva_thickness)
    return (*solids, part(pad, "eva_pad", "eva"))


@lru_cache(maxsize=None)
def payload(cfg: SorterConfig, spec: BinSpec) -> Solid:
    """Loose LEGO in a full bin: level at the front rim, rising inward at the repose angle."""
    t = cfg.ply
    floor = next(p for p in bin_panels(cfg, spec) if p.name == "floor")
    h, count = radians(spec.angle / 2), ceil(spec.angle / spec.facet_max - 1e-9)
    beta, delta = radians(spec.slant), h / count
    x_front = floor.sketch.bounding_box().max.X
    d = ((spec.r_out - cfg.slot_ligament) * cos(delta) - spec.front_h * tan(beta)) - t - 1
    x0 = spec.back_x + t + cfg.eva_thickness + 0.5
    w = cfg.bin_gap / 2 + t + 0.1

    def y(x):
        return x * tan(h) - w / cos(h)

    s = (d - w * sin(delta)) / cos(delta)
    corner = (s * cos(h) + w * sin(h), s * sin(h) - w * cos(h))
    mids = [(d / cos(delta) * cos(-h + 2 * delta * j), d / cos(delta) * sin(-h + 2 * delta * j))
            for j in range(count - 1, 0, -1)]
    base = [(x0, y(x0)), corner, *mids, (corner[0], -corner[1]), (x0, -y(x0))]
    z0 = cfg.bin_floor_z + t
    rim = min(spec.front_h, spec.side_h) - 5
    cap = min(spec.side_h, spec.back_h) - 8
    column = prism(base, Plane.XY.offset(z0), cap - z0)
    rise = tan(radians(cfg.repose_deg))
    x_cap = x_front - (cap - rim) / rise
    profile = [(0, z0 - 1), (x_front + 5, z0 - 1), (x_front + 5, rim), (x_front, rim)]
    profile += [(x_cap, cap), (0, cap)] if x_cap > 0 else [(0, rim + x_front * rise)]
    heap = prism(profile, Plane.XZ, 400, both=True)
    return (column & heap).solids()[0]


def bin_centers(angle: int) -> list[float]:
    """Drum angles of the bin centres; walls always fall on the 15 deg grid."""
    return [(GRID_ORIGIN_DEG + angle * (i + 0.5)) % 360 for i in range(360 // angle)]


def _grow(face: Face, amount: float) -> Face:
    try:
        return offset(face, amount=amount, kind=Kind.INTERSECTION).face()
    except RuntimeError:  # the kernel rejects some near-flat corners; arcs always work
        return offset(face, amount=amount, kind=Kind.ARC).face()


def flat_sheet(cfg: SorterConfig, spec: BinSpec, kerf: float | None = None,
               width: float = 298.0, gap: float = 5.0) -> list[Face]:
    """All panels of one bin on one sheet, outlines grown by half the kerf.

    Panels are stood upright and placed on shelves, tallest first.
    """
    kerf = cfg.kerf if kerf is None else kerf
    upright = []
    for panel in bin_panels(cfg, spec):
        face = _grow(panel.sketch, kerf / 2) if kerf else panel.sketch
        if face.bounding_box().size.X > face.bounding_box().size.Y:
            face = face.rotate(Axis.Z, 90)
        face.label = panel.name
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


def export_bin_dxf(cfg: SorterConfig, path) -> list[Face]:
    faces = flat_sheet(cfg, upper_spec(cfg, 45))
    dxf = ExportDXF(unit=Unit.MM)
    dxf.add_layer("CUT", color="red")
    for face in faces:
        dxf.add_shape(face, layer="CUT")
    dxf.write(str(path))
    return faces
