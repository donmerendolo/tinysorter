"""Engineering numbers measured on the solids themselves."""

from dataclasses import dataclass
from math import acos, asin, atan2, ceil, cos, degrees, hypot, pi, radians, sin, tan

from build123d import BoundBox, Compound, GeomType, Location, Plane, Pos, Shape, Solid, Vector, Vertex
from nanocct.Bnd import Bnd_OBB
from nanocct.BRepBndLib import BRepBndLib
from nanocct.gp import gp_Dir, gp_Lin, gp_Pnt
from nanocct.IntCurvesFace import IntCurvesFace_ShapeIntersector

from . import short_helical as short
from .assembly import build_sorter, sub
from .bins import (
    BinSpec, bin_centers, bin_panels, bin_solids, bottom_spec, convex_hull, forward_payload,
    payload, upper_spec,
)
from .channels import V2_CHANNELS, build_channel, channel_center, exit_angle, laser_stands, travel
from .chute import hood_throat, open_flap_face
from .core import MATERIALS, box, cyl, is_reference, leaves, tube
from .drum import build_drum, deck_sides, hub, top_collar
from .export import laser_sheets
from .feeder import kits, plate_bolts, tilted_frame
from .frame import CASTER_AT, CASTER_TRAIL, motor_axis
from .params import PRESETS, SorterConfig, polar

G = 9.81


# Interference ------------------------------------------------------------

def _boxes(solids):
    out = []
    for s in solids:
        b = s.bounding_box(optimal=False)
        out.append((s, (*b.min, *b.max)))
    return out


def _apart(a, b, margin=0.0):
    return any(a[i] > b[i + 3] + margin or b[i] > a[i + 3] + margin for i in range(3))


class _Meet:
    """Whether two solids can have any volume in common: exact, and far cheaper than the Boolean that measures it.
    Without two faces that may touch, one of them would have to lie inside the other as a whole."""

    def __init__(self):
        self._known = {}

    def _of(self, solid):
        if id(solid) not in self._known:  # the solid is kept as well, so that its id stays its own
            self._known[id(solid)] = [solid, _tight(solid, -1e-6), None]
        return self._known[id(solid)]

    def _faces(self, solid, other_box):
        entry = self._of(solid)
        if entry[2] is None:
            entry[2] = [(box, _tight(f, 1e-4)) for f, box in _boxes(solid.faces())]
        return [f for f in entry[2] if not _apart(f[0], other_box)]

    def __call__(self, a, box_a, b, box_b) -> bool:
        if _apart(box_a, box_b, -1e-6) or self._of(a)[1].IsOut(self._of(b)[1]):
            return False
        others = self._faces(b, box_a)
        if any(not _apart(p, q) and not tight.IsOut(other) for p, tight in self._faces(a, box_b) for q, other in others):
            return True
        return _holds_a_corner(a, box_a, b) or _holds_a_corner(b, box_b, a)


def _tight(shape, more: float):
    """A box that is turned with the shape, `more` mm larger on each side. A board that leans has a very large upright
    one. A nanometre less, and two boards that lie flat on each other are apart."""
    b = Bnd_OBB()
    BRepBndLib.AddOBB_s(shape.wrapped, b, False, False, False)
    return Bnd_OBB(gp_Pnt(b.Center()), gp_Dir(b.XDirection()), gp_Dir(b.YDirection()), gp_Dir(b.ZDirection()),
                   *(max(half + more, 0) for half in (b.XHSize(), b.YHSize(), b.ZHSize())))


def _holds_a_corner(outer, box, inner) -> bool:
    corners = [Vector(s.vertices()[0]) for s in inner.solids()]
    return any(not _apart((*c, *c), box) and any(s.is_inside(c) for s in outer.solids()) for c in corners)


def common_volume(a: Shape, b: Shape) -> float:
    return sum(s.volume for s in a.intersect(b))


def interferences(first, second, tolerance: float = 1e-3) -> list[tuple[str, str, float]]:
    """Exact overlaps in mm3 between two sets of solids, filtered by bounding box."""
    second, meet = _boxes(second), _Meet()
    found = []
    for a, box_a in _boxes(first):
        for b, box_b in second:
            if meet(a, box_a, b, box_b):
                volume = common_volume(a, b)
                if volume > tolerance:
                    found.append((a.label, b.label, volume))
    return found


def self_interferences(parts, tolerance: float = 1e-3) -> list[tuple[str, str, float]]:
    """Overlaps among the solids of one set."""
    boxed, meet = _boxes(parts), _Meet()
    return [(a.label, b.label, volume) for i, (a, box_a) in enumerate(boxed)
            for b, box_b in boxed[i + 1:]
            if meet(a, box_a, b, box_b) and (volume := common_volume(a, b)) > tolerance]


def clearance(first, second, search: float = 40.0) -> float:
    """Smallest distance between two sets of solids, up to `search` mm. Exact, and taken between
    single faces whose boxes are close enough to matter, which is much faster than between whole
    panels. A solid buried inside another would go unnoticed: `interferences` is there for that."""
    faces, second, best = {}, _boxes(second), search

    def near(solid, other_box):
        if id(solid) not in faces:
            faces[id(solid)] = _boxes(solid.faces())
        return [f for f in faces[id(solid)] if not _apart(f[1], other_box, best)]

    for a, box_a in _boxes(first):
        for b, box_b in second:
            if _apart(box_a, box_b, best):
                continue
            others = near(b, box_a)
            for f, box_f in near(a, box_b):
                for g, box_g in others:
                    if not _apart(box_f, box_g, best):
                        best = min(best, f.distance_to(g))
    return best


# Mass properties ---------------------------------------------------------

@dataclass(frozen=True)
class MassProps:
    mass: float = 0.0  # kg
    moment: tuple[float, float, float] = (0.0, 0.0, 0.0)  # kg mm
    inertia_z: float = 0.0  # kg m2 about the drum axis

    def __add__(self, o):
        return MassProps(self.mass + o.mass, tuple(a + b for a, b in zip(self.moment, o.moment)),
                         self.inertia_z + o.inertia_z)

    @property
    def cog(self) -> Vector:
        return Vector(*self.moment) / self.mass


def solid_props(solid: Shape, density: float) -> MassProps:
    mass, c = solid.volume * density * 1e-9, solid.center()
    own = solid.matrix_of_inertia[2][2] * density * 1e-15
    return MassProps(mass, (c.X * mass, c.Y * mass, c.Z * mass),
                     own + mass * (c.X**2 + c.Y**2) * 1e-6)


def mass_props(node: Compound) -> MassProps:
    return sum((solid_props(s, MATERIALS[s.mat].density) for s in leaves(node) if not is_reference(s)), MassProps())


def envelope(sorter: Compound) -> BoundBox:
    """Of the machine itself, without the laptop that is only drawn for its size."""
    return Compound([s for s in leaves(sorter) if not is_reference(s)]).bounding_box()


def loads(cfg: SorterConfig) -> dict[str, list[MassProps]]:
    """LEGO in every full bin, by level."""
    out = {}
    levels = [(f"level_{n}", a, upper_spec(cfg, a), cfg.level_z(n))
              for n, a in enumerate(cfg.upper_bin_angles, start=1)]
    levels.append(("bottom_ring", cfg.bottom_bin_angle, bottom_spec(cfg), cfg.deck_top))
    for name, angle, spec, z in levels:
        heap = payload(cfg, spec)
        out[name] = [solid_props(heap.moved(Location((0, 0, z), (0, 0, a))),
                                 cfg.lego_density_kg_l * 1000) for a in bin_centers(angle)]
    return out


def motor_margin(cfg: SorterConfig, inertia: float, seconds: float) -> float:
    """Available over required torque for a 180 deg move, half accelerating, half braking."""
    needed = inertia * 4 * pi / seconds**2 + cfg.friction_nm
    return cfg.nema17_holding_nm * cfg.dynamic_torque_fraction * cfg.reduction / needed


def loaded_inertia(cfg: SorterConfig) -> float:
    """Of the drum with every bin full, kg m2 about its axis."""
    return mass_props(build_drum(cfg)).inertia_z + sum(p.inertia_z for level in loads(cfg).values() for p in level)


# Local strength and fits, measured on the solids ------------------------------

def collar_min_wall(cfg: SorterConfig) -> float:
    """Thinnest wall of the top journal: from the corners of the shaft bore to the bearing."""
    collar = top_collar(cfg)
    z = collar.bounding_box().max.Z - 3
    section = collar.intersect(Plane.XY.offset(z)).faces()[0]
    return section.outer_wire().distance_to(section.inner_wires()[0])


def min_wall(solid: Shape, step: float = 4.0) -> tuple[float, tuple[float, float, float]]:
    """Thinnest wall of a solid and where it is: from a grid of points on every face, straight in
    along the normal to the first face on the way out. Points within 0.3 mm of an edge are left
    out. A sampled measure: features smaller than `step` are met by the points on their own faces."""
    rays = IntCurvesFace_ShapeIntersector()
    rays.Load(solid.wrapped, 1e-6)
    best, spot = float("inf"), (0.0, 0.0, 0.0)
    for face in solid.faces():
        n = max(3, min(24, ceil(max(face.bounding_box().size) / step)))
        for i in range(n):
            for j in range(n):
                p = face.position_at((i + 0.5) / n, (j + 0.5) / n)
                inward = -face.normal_at(p)
                rays.PerformNearest(gp_Lin(gp_Pnt(*p), gp_Dir(*inward)), 1e-3, 1e4)
                if not rays.NbPnt() or rays.WParameter(1) >= best:
                    continue
                on_face = face.is_inside(p)  # slower, so only asked about candidates
                if on_face and min(w.distance_to(Vertex(*p)) for w in face.wires()) >= 0.3:
                    best, spot = rays.WParameter(1), tuple(round(v, 1) for v in p)
    return round(best, 6), spot


# Which way is up on the print bed, as a vector in the machine with the drum at 0 deg and the flaps closed.
# The pinion is given in the frame of its kit: x is the heading of the tube.
PRINT_ORIENTATION: dict[str, tuple[float, float, float]] = {
    "cable_clip_2020": (0, 0, 1),
    "motor_bracket": (0, 0, -1), "tensioner_slide": (0, 0, -1), "bearing_housing": (0, 0, 1),
    "as5600_holder": (0, 0, -1), "top_collar": (0, 0, 1), "magnet_cap": (0, 0, -1),
    "drive_wheel_188t": (0, 0, 1), "bottom_bearing_housing": (0, 0, 1), "bottom_collar": (0, 0, 1), "shaft_coupler": (0, 0, 1), "shaft_collar": (0, 0, -1), "hub_spacer": (0, 0, 1),
    "chute_flange_left": (1, 0, 0), "chute_flange_right": (1, 0, 0), "chute_bracket": (1, 0, 0),
    "flap_panel": (0, 0, -1), "servo_standoff": (0, 1, 0),
    "drive_pinion": short.PINION_UP,
}
STEEPEST = -0.71  # 45 deg, with a little room for rounding; 1 deg more on the facets of curved faces
BRIDGED_BORE = 4.0  # radius of a level hole that any printer closes without support


def unsupported(solid: Shape, up, above: float = 0.8) -> list[tuple[str, float, tuple]]:
    """Faces that would need support when `up` is up on the print bed: kind, mm2 and place of all that
    face down by more than 45 deg, start more than `above` mm over the bed and measure over 10 mm2.
    Curved faces are judged facet by facet, and level holes of up to 8 mm are let through."""
    up = Vector(*up).normalized()
    floor = min(v.dot(up) for v in solid.tessellate(0.1, 0.1)[0]) + above
    found = []
    for face in solid.faces():
        points, facets = face.tessellate(0.02, 0.05)
        if face.geom_type == GeomType.CYLINDER and face.radius <= BRIDGED_BORE:
            continue
        area, limit = 0.0, STEEPEST if face.geom_type == GeomType.PLANE else -0.72
        for corners in facets:
            p, q, r = (points[i] for i in corners)
            normal = (q - p).cross(r - p)
            if normal.length > 1e-9 and normal.dot(up) < limit * normal.length and (p + q + r).dot(up) / 3 > floor:
                area += normal.length / 2
        if area > 10:
            found.append((face.geom_type.name.lower(), round(area, 1), tuple(round(v, 1) for v in face.center())))
    return found


def hook_ring_ligament(cfg: SorterConfig) -> float:
    """Narrowest bridge of wood left in the hook ring between slots, bore and rim."""
    ring = next(s for s in leaves(hub(cfg)) if s.label == "hub_hook_ring")
    face = ring.faces().sort_by(lambda f: f.center().Z)[-1]
    wires = [face.outer_wire()]
    for w in face.inner_wires():
        c = w.bounding_box().center()  # the pattern repeats every 15 deg
        if hypot(c.X, c.Y) < 1 or -1 < degrees(atan2(c.Y, c.X)) < 32:
            wires.append(w)
    return min(a.distance_to(b) for i, a in enumerate(wires) for b in wires[i + 1:])


def hub_print_mass(cfg: SorterConfig) -> float:
    """Kilograms of printed plastic in the hub of one level."""
    return sum(solid_props(s, MATERIALS[s.mat].density).mass for s in leaves(hub(cfg))
               if s.mat.startswith("print"))


def drop_stream(cfg: SorterConfig) -> Shape:
    """The straight 90 x 90 mm column from the feeder plate to the bottom bin floor."""
    h, x = cfg.chute_inner / 2 - 0.001, cfg.chute_x
    floor = cfg.deck_top + cfg.bin_floor_z + cfg.ply + 0.05
    column = box(x - h, x + h, -h, h, floor, cfg.feeder_plate_top)
    column.label = "stream"
    return column


def stream_to_divider(cfg: SorterConfig) -> dict:
    """Gap between the drop column and the bottom dividers with a bin square under the chute.
    The innermost edge of the column is the tight spot, because the bin narrows inward."""
    drum = sub(build_sorter(cfg, cfg.bottom_index_deg), "drum")
    walls = [s for s in leaves(drum)
             if s.label.startswith("side") and s.center().Z < cfg.lowest_upper_z]
    gap = clearance([drop_stream(cfg)], walls)
    inner_r = cfg.chute_x - cfg.chute_inner / 2
    # turning by d moves the wall at the corner of the column by d times its radius
    return {"measured_mm": round(gap, 2),
            "at_radius_mm": round(inner_r, 1),
            "drum_angle_tolerance_deg": round(degrees(gap / hypot(inner_r, cfg.chute_inner / 2)), 2)}


def deck_stiffness_gain(cfg: SorterConfig) -> float:
    """Bending stiffness of deck plus rib over bare deck, for one rib's strip at 200 mm radius."""
    b, t = 2 * pi * 200 / deck_sides(cfg), cfg.bottom_deck_thickness
    w, h = cfg.deck_rib_width, cfg.deck_rib_height
    a1, a2, y1, y2 = b * t, w * h, h + t / 2, h / 2
    y = (a1 * y1 + a2 * y2) / (a1 + a2)
    bare = b * t**3 / 12
    return (bare + a1 * (y1 - y)**2 + w * h**3 / 12 + a2 * (y2 - y)**2) / bare


# Can a ball pass? ------------------------------------------------------------

PLAY = 0.1  # the ball is carried this far off every surface it rolls on


def _resample(points, step: float) -> list[Vector]:
    """Points along a polyline, no more than `step` apart."""
    out = [points[0]]
    for a, b in zip(points, points[1:]):
        n = max(1, ceil((b - a).length / step))
        out += [a + (b - a) * (i / n) for i in range(1, n + 1)]
    return out


def ball_path_upper(cfg: SorterConfig, level: int, diameter: float, step: float = 4.0,
                    flight: float = 0.0) -> list[Vector]:
    """Centre of a ball falling down the chute onto the open flap of a level, rolling along flap
    and lip and dropping into a 45 deg bin, down to its floor. With `flight` (m/s) it leaves the lip
    at that speed and flies to the back wall instead of rolling over the edge."""
    r, z0 = diameter / 2 + PLAY, cfg.level_z(level)
    (nx, nz), (ux, uz) = open_flap_face(cfg)
    fold, slide = atan2(uz - nz, ux - nx), radians(cfg.lip_slope)
    nose, tip = Vector(nx, 0, z0 + nz), Vector(cfg.lip_tip_x, 0, z0 + cfg.lip_tip_z)

    def off(point, slope):
        return point + Vector(-r * sin(slope), 0, r * cos(slope))

    start = off(nose, fold)
    on_flap = start.Z + (cfg.chute_x - start.X) * tan(fold)
    path = [Vector(cfg.chute_x, 0, cfg.feeder_plate_top), Vector(cfg.chute_x, 0, on_flap), start]
    # over the nose of the flap, which laps the lip, until the ball touches the lip
    step_down = (nose - tip).dot(Vector(-sin(slide), 0, cos(slide)))
    last = slide + acos(1 - step_down / r)
    path += [off(nose, fold + (last - fold) * k / 8) for k in range(1, 9)]
    edge = off(tip, slide)
    path.append(edge)
    floor = z0 + cfg.bin_floor_z + cfg.ply + r
    if flight:
        wall = cfg.bin_back_apothem + cfg.ply + r
        for k in range(1, 200):
            t = k * 0.002
            p = edge + Vector(-flight * cos(slide) * t, 0, -flight * sin(slide) * t - G / 2 * t * t) * 1000
            if p.X < wall or p.Z < floor:
                break
            path.append(p)
    else:
        for k in range(1, 13):
            a = slide + (pi / 2 - slide) * k / 12
            path.append(tip + Vector(-r * sin(a), 0, r * cos(a)))
        # it drops onto the slanted front of the 45 deg bin and rolls down that to the floor
        lean, top = radians(cfg.bin_front_slant), z0 + cfg.bin_front_height
        rim = (cfg.drum_outer_radius - cfg.slot_ligament) * cos(radians(22.5))
        rim -= (cfg.ply + r) / cos(lean)
        x = path[-1].X
        path += [Vector(x, 0, top - (rim - x) / tan(lean)),
                 Vector(rim - (top - floor) * tan(lean), 0, floor)]
    path.append(Vector(path[-1].X, 0, floor))
    return _resample(path, step)


def ball_path_bottom(cfg: SorterConfig, diameter: float, step: float = 4.0) -> list[Vector]:
    floor = cfg.deck_top + cfg.bin_floor_z + cfg.ply + diameter / 2 + PLAY
    return _resample([Vector(cfg.chute_x, 0, cfg.feeder_plate_top), Vector(cfg.chute_x, 0, floor)], step)


def ball_path_discharge(cfg: SorterConfig, diameter: float, step: float = 4.0) -> list[Vector]:
    """Centre of a ball that goes through a cartridge and falls into C2. The cartridge stands still, so the
    ball runs along its helix, just ahead of a flight, until that has turned it to the mouth. It leaves near the
    lowest line, tips over the lip and passes under the camera ring; the last leg is an assumed fall line."""
    r, frame, low = diameter / 2 + PLAY, short.tube_frame(cfg), 185.0
    start, z0, rise, free = short.helix()
    lead = r / cos(atan2(rise, 2 * pi * (free - r))) + 6

    def inside(angle, z, radius):
        return frame.from_local_coords(Vector(radius * cos(radians(angle)), radius * sin(radians(angle)), z))

    turns = (short.LENGTH - 20 - lead - z0) // rise + (start - low) % 360 / 360
    while z0 + rise * turns + lead > short.LENGTH - 2:
        turns -= 1
    n = ceil(turns * 72)
    path = [inside(low + 360 * turns * (1 - k / n), z0 + rise * turns * k / n + lead, free - r) for k in range(n + 1)]
    lip = inside(low, short.LENGTH, free)
    over = (inside(low, short.LENGTH, 0) - lip).normalized()
    path += [lip + over * r - frame.z_dir * 6]
    path += [lip + (over * cos(a) + Vector(1, 0, 0) * sin(a)).normalized() * (r + 1.5 * sin(a)**4) for a in (radians(5 * k) for k in range(19))]
    ground = channel_center(cfg, "C2").Z + 18 + r
    path += [Vector(path[-1].X, path[-1].Y, ground + 14), Vector(min(path[-1].X, -57), path[-1].Y, ground)]
    where = Location((cfg.chute_x, 0, cfg.feeder_plate_top)) * short.place(cfg)
    return [(where * Pos(*p)).position for p in _resample(path, step)]


def ball_passage(path, diameter: float, solids, reach: float = 30.0) -> tuple[list[tuple], float]:
    """Carry a solid ball along a path. Returns its overlaps with the machine in mm3 and its
    smallest gap, up to `reach`. The ball is intersected with every solid that comes within
    1 mm of it; anything further away is excluded by the exact distance to its centre."""
    r, ball = diameter / 2, Solid.make_sphere(diameter / 2)
    boxed, hits, gap = _boxes(solids), [], reach
    for i, p in enumerate(path):
        centre, where = Vertex(*p), (*p, *p)
        for solid, solid_box in boxed:
            if _apart(where, solid_box, r + gap):
                continue
            away = solid.distance_to(centre) - r
            gap = min(gap, away)
            if away < 1:
                volume = common_volume(solid, ball.moved(Location(p)))
                if volume > 1e-3:
                    hits.append((f"ball_{i}", solid.label, volume))
    return hits, gap


# Belt --------------------------------------------------------------------------

def belt(cfg: SorterConfig, inertia: float, seconds: float) -> dict:
    """Tension while turning a full drum by 180 deg, against the working tension of the belt."""
    torque = inertia * 4 * pi / seconds**2 + cfg.friction_nm
    pull = torque / (cfg.wheel_teeth / pi / 1000)
    rated = cfg.belt_rating_n_per_mm * cfg.belt_width
    motor = cfg.nema17_holding_nm * cfg.dynamic_torque_fraction / (cfg.pulley_teeth / pi / 1000)
    return {"width_mm": cfg.belt_width, "tension_n": round(pull, 1), "rated_n": round(rated, 1),
            "margin": round(rated / pull, 2), "tension_at_motor_limit_n": round(motor, 1),
            "tension_at_full_holding_torque_n": round(motor / cfg.dynamic_torque_fraction, 1)}


def belt_pitch_length_mm(cfg: SorterConfig, shift: float | None = None) -> float:
    """Exact pitch length of the open belt, with the motor moved `shift` mm along its slots."""
    if shift is not None:
        cfg = cfg.with_(motor_shift=shift)
    centres = hypot(motor_axis(cfg), motor_axis(cfg))
    big, small = cfg.wheel_teeth / pi, cfg.pulley_teeth / pi  # pitch radii of 2 mm teeth
    lean = asin((big - small) / centres)
    return 2 * centres * cos(lean) + pi * (big + small) + 2 * lean * (big - small)


def belt_shift_mm(cfg: SorterConfig, length: float) -> float:
    """Where the motor sits, along its slots, when a belt of this pitch length is taut."""
    low, high = -50.0, 50.0
    for _ in range(50):
        middle = (low + high) / 2
        low, high = (middle, high) if belt_pitch_length_mm(cfg, middle) < length else (low, middle)
    return low


STOCK_BELTS = {f"{length}-2GT-10": length for length in (950, 960)}


def belt_fit(cfg: SorterConfig) -> dict:
    t = cfg.belt_slot_travel
    return {"pitch_length_mm": {f"{s:+.0f}": round(belt_pitch_length_mm(cfg, s), 2)
                                for s in (-t, 0.0, t)},
            "motor_shift_for_stock_belt_mm": {name: round(belt_shift_mm(cfg, length), 2)
                                              for name, length in STOCK_BELTS.items()}}


# A full bin on a table -----------------------------------------------------------

# How a bin on a table can be loaded; see `forward_payload` for the last three
LOADS = ("full", "empty", "front_25", "front_50", "front_100")


def bin_load(cfg: SorterConfig, spec: BinSpec, load: str) -> Solid | None:
    if load == "empty":
        return None
    return payload(cfg, spec) if load == "full" else forward_payload(cfg, spec, int(load[6:]) / 100)


def full_bin(cfg: SorterConfig, spec: BinSpec, load: str = "full") -> MassProps:
    props = sum((solid_props(s, MATERIALS[s.mat].density) for s in bin_solids(cfg, spec)),
                MassProps())
    lego = bin_load(cfg, spec, load)
    return props + solid_props(lego, cfg.lego_density_kg_l * 1000) if lego else props


def bin_on_a_table(cfg: SorterConfig, spec: BinSpec) -> dict[str, dict]:
    """Every way of loading, with the front margin and the slope of a table that would tip it."""
    out = {}
    for load in LOADS:
        props, lego = full_bin(cfg, spec, load), bin_load(cfg, spec, load)
        gaps = table_margins(cfg, spec, load)
        out[load] = {"litres": round(lego.volume / 1e6, 3) if lego else 0.0,
                     "mass_kg": round(props.mass, 3), "cog_mm": [round(v, 1) for v in props.cog],
                     "margins_mm": gaps,
                     "tips_forward_at_deg": round(degrees(atan2(gaps["front"], props.cog.Z)), 1)}
    return out


def table_margins(cfg: SorterConfig, spec: BinSpec, load: str = "full") -> dict[str, float]:
    """Distances in plan from the centre of gravity to the edges of the base a bin stands on:
    the convex hull of every panel edge that touches the table."""
    c = full_bin(cfg, spec, load).cog
    touching = [(v.X, v.Y) for s in bin_solids(cfg, spec) for v in s.vertices() if abs(v.Z) < 1e-3]
    hull = convex_hull(touching)
    gaps = {}
    for (x0, y0), (x1, y1) in zip(hull, hull[1:] + hull[:1]):
        dx, dy = x1 - x0, y1 - y0
        side = "front" if dy > abs(dx) else "back" if -dy > abs(dx) else "side"
        gap = (dx * (c.Y - y0) - dy * (c.X - x0)) / hypot(dx, dy)
        gaps[side] = min(gap, gaps.get(side, gap))
    return {k: round(v, 1) for k, v in gaps.items()}


def hook_load(cfg: SorterConfig, spec: BinSpec) -> float:
    """Pull in newtons on the two hooks of a full bin, whose centre of gravity hangs outside
    the edge of the ledge it stands on."""
    props = full_bin(cfg, spec)
    lever = cfg.bin_side_height - cfg.hook_arm_height - cfg.hook_lift_play - cfg.ply / 2
    return max(0.0, props.mass * G * (props.cog.X - cfg.hub_ledge_radius) / lever)


# Bulk feeders: capacity and drives ---------------------------------------------

def hopper_litres(cfg: SorterConfig) -> float:
    """What the hopper of C1 holds, level with its rim. For a cartridge, what still tumbles freely."""
    if cfg.feeder == "c1_c4":  # inside of the bulk cap
        height = cfg.c1_rim_above_plate - V2_CHANNELS["C1"][1] - cfg.channel_height
        return round(pi * height * (115**2 + 115 * 120 + 120**2) / 3 / 1e6, 1)
    return cfg.cartridge_litres


def litres_to_the_lip(cfg: SorterConfig) -> float:
    """What lies still in the cartridge on its cradle before the first piece slides out over the lip,
    the volume of the helix not taken off."""
    r, a, n, total = short.LIP, radians(cfg.tube_tilt), 400, 0.0
    for i in range(n):
        z = short.T + (short.LENGTH - short.T) * (i + 0.5) / n
        half = acos(max(-1.0, min(1.0, 1 - (short.LENGTH - z) * tan(a) / r)))  # of the segment under the level
        total += r * r * (half - sin(half) * cos(half)) * (short.LENGTH - short.T) / n
    return round(total / 1e6, 1)


def channel_travel(cfg: SorterConfig) -> dict[str, int]:
    """Degrees that a piece rides round C2, C3 and C4, from where an 80 mm ball lands in C2 on."""
    spot = ball_path_discharge(cfg, 80)[-1] - Vector(cfg.chute_x, 0, 0) if laser_stands(cfg) else None
    return {n: round(travel(cfg, n, (spot.X, spot.Y) if n == "C2" and spot else None)) for n in ("C2", "C3", "C4")}


def c1_on_the_bolts(cfg: SorterConfig) -> dict:
    """Would a V2 C1 stand where the cartridge does, on another sub-plate with the same four bolts? It feeds C2 at V2's
    centre distance and as far before the exit as in V2. Gaps in mm, 40 being the most that is looked for: of its stator
    and hopper in space, and of the ring in which its legs stand, on the plate."""
    v2, c2, r = PRESETS["c1_c4"], channel_center(cfg, "C2"), cfg.channel_od / 2
    (x1, y1), z1 = V2_CHANNELS["C1"]
    away = hypot(x1 - V2_CHANNELS["C2"][0][0], y1 - V2_CHANNELS["C2"][0][1])
    bearing = exit_angle(cfg, "C2") + travel(v2, "C2")
    x, y = (c + d for c, d in zip((c2.X, c2.Y), polar(away, bearing)))
    top = cfg.c1_rim_above_plate
    body = [cyl(r, z1, z1 + cfg.channel_height, x, y), cyl(123, z1 + cfg.channel_height, top, x, y)]
    ring = [tube(109, 91, 0, z1, x, y)]
    others = {n: list(leaves(build_channel(cfg, n))) for n in ("C2", "C3", "C4")}
    stands = {n: kits(cfg)[f"{n.lower()}_stand"].parts() for n in ("C2", "C3")}
    gaps = {f"body_to_{n}": clearance(body, s) for n, s in others.items()}
    gaps |= {f"legs_to_{n}": clearance(ring, s + stands.get(n, [])) for n, s in others.items() if n != "C2"}
    rim = cfg.chute_outer / 2 + 0.5
    gaps["legs_to_chute_opening"] = clearance(ring, [box(-rim, rim, -rim, rim, -9, 1)])
    inner, mx = cfg.frame_half - cfg.ext / 2, x + cfg.chute_x  # of the top beams
    gaps["body_to_beams_in_plan"] = inner - max(abs(mx), abs(y)) - r
    # the legs may stand at any angle but where C2 or its stand is in the way
    leg = [[cyl(9, 0, z1, x + dx, y + dy)] for dx, dy in (polar(100, 5 * k) for k in range(72))]
    near = [*others["C2"], *stands["C2"]]
    free = [clearance(one, near) for one in leg]
    chosen = max(range(72), key=lambda k: min(free[(k + d) % 72] for d in (0, 18, 36)))  # 90 deg apart, as in V2
    return {"centre_x_y_mm": [round(mx, 1), round(y, 1)], "bearing_from_c2_deg": round(bearing % 360, 1), "centre_distance_mm": round(away, 1),
            "gaps_mm": {k: round(v, 1) for k, v in gaps.items()}, "leg_circle_free_of_c2_deg": 5 * sum(g > 2 for g in free),
            "v2_legs_at_deg": [(5 * chosen + d) % 360 for d in (0, 90, 180)],
            "v2_legs_to_c2_mm": round(min(free[(chosen + d) % 72] for d in (0, 18, 36)), 1)}


def gear_drive(cfg: SorterConfig) -> dict:
    """Can the pinion turn the loaded cartridge, and does gravity keep the teeth together?

    LEGO rides up the wall to its angle of repose in motion, so its weight acts off centre. The pinion
    supplies that moment plus rolling drag through its teeth, whatever dust lies on them. The teeth push
    the hoop away with the tangent of their pressure angle; only the share of the weight that rests on
    the pinion holds it down. Both senses of rotation are solved and the worse one is reported."""
    tilt, a, r = radians(cfg.tube_tilt), radians(short.CONTACT), short.HOOP / 1000
    frame = tilted_frame(cfg)
    solids = [s for some in kits(cfg)[cfg.feeder].units()["helical_cartridge"] for s in some]
    props = sum((solid_props(s.moved(frame.location.inverse()), MATERIALS[s.mat].density) for s in solids), MassProps())
    lego_kg = cfg.cartridge_litres * cfg.lego_density_kg_l
    # the load fills a segment of the bore; its level surface puts more of it at the low end
    bore, length = short.LIP / 1000, short.LENGTH / 1000
    area = cfg.cartridge_litres / 1000 / length
    lo, hi = 0.0, pi
    for _ in range(50):
        half = (lo + hi) / 2
        lo, hi = (half, hi) if bore**2 * (half - sin(half) * cos(half)) < area else (lo, half)
    centroid = 2 * bore * sin(half)**3 / (3 * (half - sin(half) * cos(half)))
    lego_z = short.LENGTH * 0.38  # assumed centre of the load along the tube
    lego, own = lego_kg * G * cos(tilt), props.mass * G * cos(tilt)
    weight, axial = lego + own, (lego_kg + props.mass) * G * sin(tilt)

    def share(load):  # of the weight on the rolling track, over the rollers of the closed end
        span = short.HOOP_Z + 2 * short.T
        # the thrust rollers push below the axis, so they take a little weight off the track
        lift = (load + own) * tan(tilt) * short.THRUST_R * cos(radians(short.THRUST))
        return (load * lego_z + own * props.cog.Z - lift) / (load + own) / span

    needed = (lego * centroid * sin(radians(cfg.repose_moving_deg)) + 0.02 * weight / cos(a) * r
              + 0.02 * axial * short.THRUST_R / 1000)  # the thrust rollers roll as well
    pull = needed / r
    held = min(((weight - s * pull * sin(a)) / cos(a) + s * pull * cos(a) / sin(a)) / 2
               for s in (1, -1)) * share(lego)
    motor = pull * short.ROLLER / 1000 / 0.9  # efficiency of one open pair of printed on wooden teeth
    return {
        "cartridge_kg": round(props.mass, 2), "lego_kg": round(lego_kg, 2),
        "centre_of_gravity_along_tube_mm": round(props.cog.Z, 1),
        "gear_ratio": short.TEETH / short.PINION, "gear_module_mm": short.MODULE,
        "pressure_angle_deg": round(degrees(short.PRESSURE), 1), "contact_ratio": round(short.contact_ratio(), 2),
        "pinion_tip_mm": round(short.pinion_tip(), 2),
        "weight_on_geared_hoop": round(share(lego), 2),
        "torque_needed_nm": round(needed, 2),
        "tooth_force_n": round(pull, 1),
        "slip_margin": "no limit: toothed, dust has no effect",
        "weight_on_pinion_n": round(held, 1),
        "teeth_hold_down_margin": round(held / (pull * tan(short.PRESSURE)), 1),
        "thrust_n": round(axial, 1),
        "nema17_torque_needed_nm": round(motor, 3),
        "nema17_margin": round(cfg.nema17_holding_nm * cfg.dynamic_torque_fraction / motor, 2),
    }


# Report ------------------------------------------------------------------

def tipping(cfg: SorterConfig, props: MassProps, push_height: float) -> dict:
    """Distance from the centre of gravity to the nearest edge of the square between the casters, all swivelled
    inwards, and the horizontal push at that height that would start to tip the machine."""
    c, half = props.cog, cfg.frame_half + cfg.ext / 2 - CASTER_AT - CASTER_TRAIL
    margin = half - max(abs(c.X), abs(c.Y))
    return {"cog_mm": [round(v, 1) for v in c], "edge_margin_mm": round(margin, 1),
            "tipping_push_at_feeder_top_n": round(props.mass * G * margin / push_height, 1)}


def loading_height(sorter: Compound) -> float:
    """Where the LEGO goes in: the rim of the C1 cap. For a cartridge, which is
    filled on a table, the height its bottom has to be lifted to."""
    parts = [s for s in leaves(sub(sorter, "feeder"))]
    if any(s.kind.startswith("cartridge") for s in parts):
        return min(s.bounding_box().min.Z for s in parts if s.kind.startswith("cartridge"))
    return next(s for s in parts if s.kind == "C1_bulk_cap").bounding_box().max.Z


def bin_mouth(cfg: SorterConfig) -> dict:
    """Mouth widths of a 45 deg bin, measured on its side walls."""
    spec = upper_spec(cfg, 45)
    walls = [p.solid(cfg.ply) for p in bin_panels(cfg, spec) if p.name.startswith("side")]
    left, right = walls
    outer = left.bounding_box().max.Y - right.bounding_box().min.Y
    # clear width where the lip releases the piece

    x = cfg.lip_tip_x
    cut = [w.intersect(box(x, x + 0.01, -200, 200, 60, 61))[0].bounding_box() for w in walls]
    clear = min(cut[0].min.Y, cut[0].max.Y) - max(cut[1].min.Y, cut[1].max.Y)
    return {
        "outer_mm": round(outer, 1),
        "margin_vs_96mm_chute": round((outer - cfg.chute_outer) / 2, 1),
        "clear_at_lip_tip_mm": round(clear, 1),
        "margin_vs_90mm_stream_at_lip_tip": round((clear - cfg.chute_inner) / 2, 1),
    }


def fdm_parts(sorter: Compound) -> dict[str, tuple[float, float, float]]:
    """Envelope of every new printed part (the V2 channels are not ours to print)."""
    return {s.label: tuple(round(v, 1) for v in s.bounding_box().size)
            for name in ("frame", "shaft_and_drive", "drum", "chute", "feeder")
            for s in leaves(sub(sorter, name)) if s.mat.startswith("print")}


def report(name: str, cfg: SorterConfig | None = None) -> dict:
    cfg = cfg or PRESETS[name]
    stream = stream_to_divider(cfg)  # poses the machine, so it goes before the default pose
    sorter = build_sorter(cfg)
    drum = mass_props(sub(sorter, "drum"))
    full = loads(cfg)
    lego = sum((p for level in full.values() for p in level), MassProps())
    bins_l = {k: round(v[0].mass / cfg.lego_density_kg_l, 2) for k, v in full.items()}
    loaded = drum + lego
    machine = mass_props(sorter)
    # Worst cases: every bin of one column full, column turned to each of 24 directions
    column = [level[-1] for level in full.values()]
    mouth, worst = loading_height(sorter), None
    push = sub(sorter, "feeder").bounding_box().max.Z  # worst place to lean on
    for k in range(24):
        a = radians(15 * k)
        turned = MassProps()
        for p in column:
            r = hypot(p.moment[0], p.moment[1])
            turned += MassProps(p.mass, (r * cos(a), r * sin(a), p.moment[2]), 0)
        case = tipping(cfg, machine + turned, push)
        if worst is None or case["edge_margin_mm"] < worst["edge_margin_mm"]:
            worst = case | {"column_direction_deg": 15 * k}
    bb = envelope(sorter)
    spec = upper_spec(cfg, 45)
    sheets = laser_sheets(cfg)
    printed = {s.label: s for name in ("shaft_and_drive", "drum") for s in leaves(sub(sorter, name))
               if s.label in ("bearing_housing", "motor_bracket", "tensioner_slide", "top_collar", "magnet_cap", "shaft_coupler", "bottom_bearing_housing")}
    fdm = fdm_parts(sorter)

    def margins(inertia):
        return {f"180deg_{s}s": round(motor_margin(cfg, inertia, s), 2) for s in (2, 3)}

    out = {
        "variant": name,
        "bins": cfg.bin_count,
        "bounding_box_mm": [round(v, 1) for v in bb.size],
        "bounding_box_no_electronics_mm": [round(v, 1) for v in Compound([s for c in sorter.children if c.label != "electronics" for s in leaves(c)]).bounding_box().size],
        "frame_footprint_mm": 2 * cfg.frame_half + cfg.ext,
        "feeder_plate_height_mm": cfg.feeder_plate_top,
        "loading_mouth_height_mm": round(mouth, 1),
        "machine_mass_empty_kg": round(machine.mass, 2),
        "feeder_mass_kg": round(mass_props(sub(sorter, "feeder")).mass, 2),
        "drum_mass_empty_kg": round(drum.mass, 2),
        "drum_mass_loaded_kg": round(loaded.mass, 2),
        "lego_litres": round(lego.mass / cfg.lego_density_kg_l, 1),
        "bin_litres": bins_l,
        "drum_inertia_empty_kg_m2": round(drum.inertia_z, 3),
        "drum_inertia_loaded_kg_m2": round(loaded.inertia_z, 3),
        "belt_reduction": round(cfg.reduction, 2),
        "nema17_margin_loaded": margins(loaded.inertia_z),
        "nema17_margin_loaded_3plus1": margins(loaded_inertia(cfg.with_(upper_bin_angles=(45, 45, 45)))),
        "belt_fit": belt_fit(cfg),
        "motor_bracket_g": round(printed["motor_bracket"].volume * MATERIALS["print"].density * 1e-6),
        "belt_180deg_3s": belt(cfg, loaded.inertia_z, 3),
        "45deg_bin_on_a_table": bin_on_a_table(cfg, spec),
        "45deg_bin_hook_load_n": round(hook_load(cfg, spec), 2),
        "printed_per_hub_g": round(hub_print_mass(cfg) * 1000, 1),
        "tipping_empty": tipping(cfg, machine, push),
        "tipping_worst_single_column": worst,
        "direct_drop_into_bottom_ring": cfg.direct_drop,
        "bottom_stream_to_divider": stream,
        "bin_mouth_45deg": bin_mouth(cfg),
        "hood_throat_mm": round(hood_throat(cfg), 1),
        "level_pitch_mm": cfg.level_pitch,
        "top_collar_min_wall_mm": round(collar_min_wall(cfg), 2),
        "min_wall_mm": {k: round(min_wall(s)[0], 2) for k, s in printed.items()},
        "belt_slot_travel_mm": [-cfg.belt_slot_travel, cfg.belt_slot_travel],
        "hook_ring_min_ligament_mm": round(hook_ring_ligament(cfg), 2),
        "ribbed_deck_stiffness_gain": round(deck_stiffness_gain(cfg), 1),
        "flap_open_slope_deg": round(cfg.flap_slope, 1),
        "lip_slope_deg": cfg.lip_slope,
        "laser_sheet_mm": {k: [round(v, 1) for v in tuple(Compound(children=faces).bounding_box().size)[:2]]
                           for k, faces in sheets.items()},
        "laser_net_area_cm2": {k: round(sum(f.area for f in faces) / 100, 1)
                               for k, faces in sheets.items()},
        "largest_new_printed_part_mm": max(fdm.items(), key=lambda kv: sorted(kv[1])[-2]),
        "all_new_printed_parts_fit_220mm": all(sorted(v)[-1] <= 220 for v in fdm.values()),
    }
    out["hopper_litres"] = hopper_litres(cfg)
    out["channel_travel_deg"] = channel_travel(cfg)
    if laser_stands(cfg):
        out["feeder_drive"] = gear_drive(cfg)
        out["litres_to_the_lip"] = litres_to_the_lip(cfg)
        out["c1_on_the_same_bolts"] = c1_on_the_bolts(cfg)
        out["feeder_plate_holes_x_y_d_mm"] = [[round(v, 1) for v in (x, y, 2 * r)] for x, y, r in plate_bolts(cfg)]
    return out
