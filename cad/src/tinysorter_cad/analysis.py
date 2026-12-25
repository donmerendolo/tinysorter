"""Engineering numbers measured on the solids themselves."""

from dataclasses import dataclass
from math import acos, asin, atan2, ceil, cos, degrees, hypot, pi, radians, sin, tan

from build123d import Compound, Location, Plane, Pos, Shape, Solid, Vector, Vertex
from nanocct.gp import gp_Dir, gp_Lin, gp_Pnt
from nanocct.IntCurvesFace import IntCurvesFace_ShapeIntersector

from . import cleated_belt, flatpack_helical, paddle_wheel, step_feeder
from .assembly import build_sorter, sub
from .bins import (
    BinSpec, bin_centers, bin_panels, bin_solids, bottom_spec, convex_hull, forward_payload,
    payload, upper_spec,
)
from .channels import V2_CHANNELS, channel_center, channel_names, laser_stands, travel
from .chute import hood_throat, open_flap_face
from .core import MATERIALS, box, leaves
from .drum import deck_sides, hub, top_collar
from .export import laser_sheets
from .feeder import kits, plate_bolts
from .frame import motor_axis
from .params import PRESETS, SorterConfig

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


def common_volume(a: Shape, b: Shape) -> float:
    return sum(s.volume for s in a.intersect(b))


def interferences(first, second, tolerance: float = 1e-3) -> list[tuple[str, str, float]]:
    """Exact overlaps in mm3 between two sets of solids, filtered by bounding box."""
    second = _boxes(second)
    found = []
    for a, box_a in _boxes(first):
        for b, box_b in second:
            if not _apart(box_a, box_b):
                volume = common_volume(a, b)
                if volume > tolerance:
                    found.append((a.label, b.label, volume))
    return found


def self_interferences(parts, tolerance: float = 1e-3) -> list[tuple[str, str, float]]:
    """Overlaps among the solids of one set."""
    boxed = _boxes(parts)
    return [(a.label, b.label, volume) for i, (a, box_a) in enumerate(boxed)
            for b, box_b in boxed[i + 1:]
            if not _apart(box_a, box_b) and (volume := common_volume(a, b)) > tolerance]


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
    return sum((solid_props(s, MATERIALS[s.mat].density) for s in leaves(node)), MassProps())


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
    return cfg.nema23_holding_nm * cfg.dynamic_torque_fraction * cfg.reduction / needed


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
    return best, spot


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
    """Centre of a ball that leaves a plywood feeder, down to the rotor of C2: along the apron, the
    chute or the crests of the helix, or round the upper roller of the belt. The last leg is an
    assumed fall line. In the paddle wheel it starts at the clear pane."""
    r, c2 = diameter / 2 + PLAY, channel_center(cfg, "C2")
    ground = c2.Z + 18 + r
    where = Location((cfg.chute_x, 0, cfg.feeder_plate_top)) * Location((c2.X, c2.Y, 0))

    def slide(x, start, lip):  # along a slope and round its edge
        fall = atan2(start[1] - lip[1], lip[0] - start[0])
        off = Vector(0, sin(fall), cos(fall)) * r
        edge = Vector(x, *lip)
        path = [Vector(x, *start) + off, edge + off]
        path += [edge + Vector(0, sin(a), cos(a)) * r for a in (fall + (pi / 2 - fall) * k / 24 for k in range(1, 25))]
        return [*path, Vector(x, min(-54, path[-1].Y + 4), ground)]

    if cfg.feeder == "step_feeder":
        path = slide(0, step_feeder.APRON, step_feeder.LIP)
    elif cfg.feeder == "paddle_wheel":
        start = -140.0
        path = slide(sum(paddle_wheel.CHUTE) / 2, (start, paddle_wheel.chute_floor(start)), paddle_wheel.LIP)
    elif cfg.feeder == "cleated_belt":
        off, (y, z) = cleated_belt.ROLLER + cleated_belt.BAND + r, cleated_belt.HEAD
        climb = cleated_belt.CLIMB
        lean = [-climb + (climb + radians(48)) * k / 12 for k in range(13)]
        path = [Vector(0, y - 120 * cos(climb) + off * sin(lean[0]), z - 120 * sin(climb) + off * cos(climb))]
        path += [Vector(0, y + off * sin(a), z + off * cos(a)) for a in lean]
        path += [Vector(0, -73, 280), Vector(0, -56, 244), Vector(0, -55, ground)]
    else:
        where *= Location((0, 0, 0), (0, 0, cfg.tube_heading))
        frame, a = flatpack_helical.tube_frame(cfg), radians(25)  # up the side that the tube lifts
        off = flatpack_helical.FLIGHT_IN - r
        path = [frame.from_local_coords(Vector(-off * cos(a), -off * sin(a), flatpack_helical.LENGTH + z))
                for z in (-150, 26)]
        path += [Vector(-72, 32, ground + 66), Vector(-54, 42, ground + 32), Vector(-46, 46, ground)]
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
    motor = cfg.nema23_holding_nm * cfg.dynamic_torque_fraction / (cfg.pulley_teeth / pi / 1000)
    return {"width_mm": cfg.belt_width, "tension_n": round(pull, 1), "rated_n": round(rated, 1),
            "margin": round(rated / pull, 2), "tension_at_motor_limit_n": round(motor, 1)}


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
    """What the hopper holds, level with its rim. For the cartridge, what still tumbles freely."""
    if cfg.feeder == "c1_c4":  # inside of the bulk cap
        height = cfg.c1_rim_above_plate - V2_CHANNELS["C1"][1] - cfg.channel_height
        return round(pi * height * (115**2 + 115 * 120 + 120**2) / 3 / 1e6, 1)
    if cfg.feeder == "flatpack_helical":
        return cfg.cartridge_litres
    if cfg.feeder == "step_feeder":
        f, (low, high) = step_feeder, step_feeder.BAFFLE
        (y0, z0), (y1, z1) = f.FLOOR
        width = 2 * f.HALF

        def depth(y):
            floor = z0 + (y - y0) * (z1 - z0) / (y1 - y0)
            if y < low[0]:
                return f.RIM - floor
            board = low[1] + (y - low[0]) * (high[1] - low[1]) / (high[0] - low[0])
            return f.RIM - board + low[1] - (y - low[0]) * tan(radians(cfg.repose_deg)) - floor
    elif cfg.feeder == "paddle_wheel":
        f, width = paddle_wheel, 2 * paddle_wheel.HOPPER
        y0, y1 = f.REAR + f.THIN, f.WALL - f.T

        def depth(y):
            return f.RIM - f.FLOOR_LOW - (y1 - y) * tan(radians(f.FLOOR_SLOPE))
    else:
        f, width = cleated_belt, 2 * (cleated_belt.HALF - cleated_belt.T)
        y0, y1 = f.REAR, f.SEAM

        def depth(y):
            return f.RIM - (f.over_belt(y, f.ROLLER + f.BAND + f.CLEAT / 2) if y > f.TAIL[0] else f.TAIL[1])
    n = 200
    return round(sum(depth(y0 + (y1 - y0) * (i + 0.5) / n) for i in range(n)) * (y1 - y0) / n * width / 1e6, 1)


def channel_travel(cfg: SorterConfig) -> dict[str, int]:
    """Degrees that a piece rides round C2, C3 and C4, from where an 80 mm ball lands in C2 on."""
    spot = ball_path_discharge(cfg, 80)[-1] - Vector(cfg.chute_x, 0, 0) if laser_stands(cfg) else None
    return {n: round(travel(cfg, n, (spot.X, spot.Y) if n == "C2" and spot else None)) for n in ("C2", "C3", "C4")}


def _kilograms(solids) -> float:
    return sum(solid_props(s, MATERIALS[s.mat].density).mass for s in solids)


def friction_drive(cfg: SorterConfig, mu: float | None = None) -> dict:
    """Can one rubber roller of the four turn the loaded cartridge under gravity alone?

    LEGO rides up the wall to its angle of repose in motion, so its weight acts off centre. The
    driven roller must supply that moment plus rolling drag through friction, with only the share
    of the weight that rests on its hoop. Both senses of rotation are solved, the worse reported."""
    f, mu = flatpack_helical, cfg.rubber_mu if mu is None else mu
    tilt, a, r = radians(cfg.tube_tilt), radians(f.CONTACT), f.HOOP / 1000
    frame = f.place(cfg) * f.tube_frame(cfg).location
    solids = [s for pair in [kits(cfg)[cfg.feeder].units()["helical_cartridge"]] for some in pair for s in some]
    props = sum((solid_props(s.moved(frame.inverse()), MATERIALS[s.mat].density) for s in solids), MassProps())
    lego_kg = cfg.cartridge_litres * cfg.lego_density_kg_l
    # the load fills a segment of the bore; its level surface puts more of it at the low end
    bore, length = f.BORE / 1000, f.LENGTH / 1000
    area = cfg.cartridge_litres / 1000 / length
    lo, hi = 0.0, pi
    for _ in range(50):
        half = (lo + hi) / 2
        lo, hi = (half, hi) if bore**2 * (half - sin(half) * cos(half)) < area else (lo, half)
    centroid = 2 * bore * sin(half)**3 / (3 * (half - sin(half) * cos(half)))
    lego_z = f.LENGTH * 0.38  # assumed centre of the load along the tube
    lego, own = lego_kg * G * cos(tilt), props.mass * G * cos(tilt)
    share = (lego * lego_z + own * props.cog.Z) / (lego + own) / (f.HOOP_Z + 3)
    weight, axial = lego + own, (lego_kg + props.mass) * G * sin(tilt)
    needed = (lego * centroid * sin(radians(cfg.repose_moving_deg)) + 0.02 * weight / cos(a) * r
              + 0.05 * axial * f.FLANGE / 1000)
    pull = needed / r
    normal = min(((weight - s * pull * sin(a)) / cos(a) + s * pull * cos(a) / sin(a)) / 2
                 for s in (1, -1)) * share
    motor = pull * f.ROLLER / 1000
    return {
        "cartridge_kg": round(props.mass, 2), "lego_kg": round(lego_kg, 2), "mu": mu,
        "weight_on_driven_hoop": round(share, 2),
        "torque_needed_nm": round(needed, 2),
        "torque_before_slip_nm": round(mu * normal * r, 2),
        "slip_margin": round(mu * normal / pull, 2),
        "thrust_n": round(axial, 1),
        "nema17_torque_needed_nm": round(motor, 3),
        "nema17_margin": round(cfg.nema17_holding_nm * cfg.dynamic_torque_fraction / motor, 2),
    }


def feeder_drive(cfg: SorterConfig) -> dict:
    """Torque asked of the motor of each plywood feeder against half its holding torque. The LEGO
    loads are assumptions, said in the keys; the masses of the parts are measured."""
    if cfg.feeder == "flatpack_helical":
        return friction_drive(cfg)
    kit, usable = kits(cfg)[cfg.feeder], cfg.nema17_holding_nm * cfg.dynamic_torque_fraction
    if cfg.feeder == "step_feeder":
        solids = [s for some in kit.units()["steps"] for s in some]
        lone = _kilograms(s for s in solids if s.kind.startswith(("step_2", "yoke_2")))
        pair = _kilograms(s for s in solids if s.kind.startswith(("step_1", "step_3", "yoke_1")))
        load, drag = 0.15, 6.0  # kg of LEGO on two treads; N on tape, slots and against the heap
        force = (pair + load - lone) * G + drag
        torque, extra = force * step_feeder.STROKE / 2000 / 3 / 0.9, {
            "moving_kg": [round(pair, 2), round(lone, 2)], "lego_on_treads_kg": load, "drag_n": drag}
    elif cfg.feeder == "paddle_wheel":
        load = 0.4  # kg of LEGO that rides up on one side, at 0.6 of the radius of the shell
        rim = load * G * 0.6 * paddle_wheel.SHELL / paddle_wheel.RADIUS + 0.5
        torque, extra = rim * paddle_wheel.TIRE / 1000, {
            "lego_riding_kg": load, "rim_pull_n": round(rim, 1), "roller_preload_n": round(1.5 * rim / cfg.rubber_mu, 1)}
    else:
        heap = hopper_litres(cfg) * cfg.lego_density_kg_l
        climb, load = cleated_belt.CLIMB, 0.25  # kg between the cleats
        # carried load, heap sheared over the belt, and the belt on its bed and rollers
        pull = load * G * (sin(climb) + cfg.ply_mu * cos(climb)) + 0.6 * heap * G * cos(climb) + 4
        torque, extra = pull * (cleated_belt.ROLLER + cleated_belt.BAND) / 1000 / 3 / 0.9, {
            "lego_on_cleats_kg": load, "belt_pull_n": round(pull, 1)}
    return extra | {"nema17_torque_needed_nm": round(torque, 3), "nema17_margin": round(usable / torque, 2)}


# Report ------------------------------------------------------------------

def tipping(cfg: SorterConfig, props: MassProps, push_height: float) -> dict:
    """Distance from the centre of gravity to the nearest edge of the foot rectangle, and
    the horizontal push at that height that would start to tip the machine."""
    c, half = props.cog, cfg.frame_half
    margin = half - max(abs(c.X), abs(c.Y))
    return {"cog_mm": [round(v, 1) for v in c], "edge_margin_mm": round(margin, 1),
            "tipping_push_at_feeder_top_n": round(props.mass * G * margin / push_height, 1)}


def loading_height(sorter: Compound) -> float:
    """Where the LEGO goes in: the rim of the C1 cap or the pre-screen. For the cartridge, which is
    filled on a table, the height its bottom has to be lifted to."""
    parts = [s for s in leaves(sub(sorter, "feeder"))]
    if any(s.kind == "cartridge_end" for s in parts):
        return min(s.bounding_box().min.Z for s in parts if s.kind.startswith("cartridge"))
    return next(s for s in parts if s.kind in ("C1_bulk_cap", "grate")).bounding_box().max.Z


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
            for name in ("shaft_and_drive", "drum", "chute", "feeder")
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
    bb = sorter.bounding_box()
    spec = upper_spec(cfg, 45)
    sheets = laser_sheets(cfg)
    printed = {s.label: s for name in ("shaft_and_drive", "drum") for s in leaves(sub(sorter, name))
               if s.label in ("bearing_housing", "motor_bracket", "tensioner_slide", "top_collar", "magnet_cap")}
    fdm = fdm_parts(sorter)

    def margins(inertia):
        return {f"180deg_{s}s": round(motor_margin(cfg, inertia, s), 1) for s in (2, 3)}

    out = {
        "variant": name,
        "bins": cfg.bin_count,
        "bounding_box_mm": [round(v, 1) for v in bb.size],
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
        "nema23_margin_loaded": margins(loaded.inertia_z),
        "belt_fit": belt_fit(cfg),
        "motor_bracket_g": round(printed["motor_bracket"].volume * MATERIALS["print"].density * 1e-6),
        "belt_180deg_2s": belt(cfg, loaded.inertia_z, 2),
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
        out["feeder_drive"] = feeder_drive(cfg)
        out["feeder_plate_holes_x_y_d_mm"] = [[round(v, 1) for v in (x, y, 2 * r)] for x, y, r in plate_bolts(cfg)]
    if cfg.feeder == "flatpack_helical":
        out["friction_drive_dusty_rubber"] = friction_drive(cfg, mu=0.4)
    return out
