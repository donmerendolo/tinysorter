"""Engineering numbers measured on the solids themselves."""

from dataclasses import dataclass
from math import atan2, cos, degrees, hypot, pi, radians, sin

from build123d import Compound, Location, Plane, Shape, Vector

from .assembly import build_sorter, sub
from .bins import bin_centers, bin_panels, bottom_spec, flat_sheet, payload, upper_spec
from .chute import hood_throat
from .core import MATERIALS, box, child, leaves
from .drum import deck_sides, hub, top_collar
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


def clearance(first, second, search: float = 40.0) -> float:
    """Smallest distance between two sets of solids, up to `search` mm."""
    second, best = _boxes(second), search
    for a, box_a in _boxes(first):
        for b, box_b in second:
            if not _apart(box_a, box_b, best):
                best = min(best, a.distance_to(b))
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


# Friction drive of the helical cartridge --------------------------------------

def friction_drive(cfg: SorterConfig, tube_kg: float, mu: float | None = None) -> dict:
    """Can one rubber roller turn the loaded tube under gravity alone?

    LEGO rides up the wall to its angle of repose in motion (40 deg assumed), so its weight
    acts off centre. The roller must supply that moment plus rolling drag through friction.
    Both senses of rotation are solved and the worse one, load on the idler side, reported."""
    mu = cfg.rubber_mu if mu is None else mu
    tilt, a, r = radians(cfg.tube_tilt), radians(cfg.roller_contact_deg), cfg.tube_od / 2000
    bore = r - cfg.tube_wall / 1000
    # centroid of the circular segment the load fills, spread over the tube length
    area = cfg.cartridge_load_kg / (cfg.lego_density_kg_l * 1000) / (cfg.tube_length / 1000)
    lo, hi = 0.0, pi
    for _ in range(50):
        half = (lo + hi) / 2
        lo, hi = (half, hi) if bore**2 * (half - sin(half) * cos(half)) < area else (lo, half)
    centroid = 2 * bore * sin(half)**3 / (3 * (half - sin(half) * cos(half)))
    lego = cfg.cartridge_load_kg * G * cos(tilt)
    weight = lego + tube_kg * G * cos(tilt)
    axial = (cfg.cartridge_load_kg + tube_kg) * G * sin(tilt)
    needed = (lego * centroid * sin(radians(40)) + 0.02 * weight / cos(a) * r
              + 0.02 * axial * cfg.thrust_roller_offset / 1000)
    pull = needed / r
    normal = min(((weight - s * pull * sin(a)) / cos(a) + s * pull * cos(a) / sin(a)) / 2
                 for s in (1, -1))
    motor = pull * cfg.roller_radius / 1000
    return {
        "tube_kg": round(tube_kg, 2), "lego_kg": cfg.cartridge_load_kg, "mu": mu,
        "torque_needed_nm": round(needed, 2),
        "torque_before_slip_nm": round(mu * normal * r, 2),
        "slip_margin": round(mu * normal / pull, 2),
        "end_stop_load_n": round(axial, 1),
        "nema17_torque_needed_nm": round(motor, 3),
        "nema17_margin": round(cfg.nema17_holding_nm * cfg.dynamic_torque_fraction / motor, 2),
    }


# Report ------------------------------------------------------------------

def tipping(cfg: SorterConfig, props: MassProps, push_height: float) -> dict:
    """Distance from the centre of gravity to the nearest edge of the foot rectangle, and
    the horizontal push at that height that would start to tip the machine."""
    c, half = props.cog, cfg.frame_half
    margin = half - max(abs(c.X), abs(c.Y))
    return {"cog_mm": [round(v, 1) for v in c], "edge_margin_mm": round(margin, 1),
            "tipping_push_at_feeder_top_n": round(props.mass * G * margin / push_height, 1)}


def loading_height(sorter: Compound) -> float:
    """Rim of the C1 cap; for the cartridge, the height its bottom has to be lifted to."""
    if sorter.label.endswith("c1_c4"):
        return next(s for s in leaves(sorter) if s.label == "C1_bulk_cap").bounding_box().max.Z
    cap = next(s for s in leaves(sorter) if s.label == "bottom_cap")
    return cap.bounding_box().min.Z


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
    """Envelope of every new printed part (the V2 feeder envelope is not ours to print)."""
    out = {}
    for name in ("shaft_and_drive", "drum", "chute"):
        for s in leaves(sub(sorter, name)):
            if s.mat.startswith("print"):
                out[s.label] = tuple(round(v, 1) for v in s.bounding_box().size)
    return out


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
    sheet = flat_sheet(cfg, upper_spec(cfg, 45))
    boxes = [f.bounding_box() for f in sheet]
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
        "tipping_empty": tipping(cfg, machine, push),
        "tipping_worst_single_column": worst,
        "direct_drop_into_bottom_ring": cfg.direct_drop,
        "bottom_stream_to_divider": stream,
        "bin_mouth_45deg": bin_mouth(cfg),
        "hood_throat_mm": round(hood_throat(cfg), 1),
        "top_collar_min_wall_mm": round(collar_min_wall(cfg), 2),
        "hook_ring_min_ligament_mm": round(hook_ring_ligament(cfg), 2),
        "ribbed_deck_stiffness_gain": round(deck_stiffness_gain(cfg), 1),
        "flap_open_slope_deg": round(cfg.flap_slope, 1),
        "laser_sheet_45deg_bin_mm": [round(max(b.max.X for b in boxes) - min(b.min.X for b in boxes), 1),
                                     round(max(b.max.Y for b in boxes) - min(b.min.Y for b in boxes), 1)],
        "laser_net_area_45deg_bin_cm2": round(sum(f.area for f in sheet) / 100, 1),
        "largest_new_printed_part_mm": max(fdm.items(), key=lambda kv: sorted(kv[1])[-2]),
        "all_new_printed_parts_fit_220mm": all(sorted(v)[-1] <= 220 for v in fdm.values()),
    }
    if cfg.feeder == "helical":
        tube_kg = mass_props(child(sorter, "feeder", "helical_cartridge")).mass
        out["friction_drive"] = friction_drive(cfg, tube_kg)
        out["friction_drive_dusty_rubber"] = friction_drive(cfg, tube_kg, mu=0.4)
    return out
