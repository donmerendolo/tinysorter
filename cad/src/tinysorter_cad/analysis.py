"""Engineering numbers measured on the solids themselves."""

from dataclasses import dataclass
from math import cos, hypot, pi, radians, sin

from build123d import Compound, Location, Shape, Vector

from .assembly import build_sorter, sub
from .bins import bin_centers, bin_panels, bottom_spec, flat_sheet, payload, upper_spec
from .core import MATERIALS, box, leaves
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


# Report ------------------------------------------------------------------

def tipping(cfg: SorterConfig, props: MassProps, push_height: float) -> dict:
    """Distance from the centre of gravity to the nearest edge of the foot rectangle, and
    the horizontal push at the loading mouth that would start to tip the machine."""
    c, half = props.cog, cfg.frame_half
    margin = half - max(abs(c.X), abs(c.Y))
    return {"cog_mm": [round(v, 1) for v in c], "edge_margin_mm": round(margin, 1),
            "tipping_push_at_mouth_n": round(props.mass * G * margin / push_height, 1)}


def loading_height(sorter: Compound) -> float:
    name = "C1_bulk_cap" if sorter.label.endswith("c1_c4") else "hopper_front"
    return next(s for s in leaves(sorter) if s.label == name).bounding_box().max.Z


def bin_mouth(cfg: SorterConfig) -> dict:
    """Mouth widths of a 45 deg bin, measured on its side walls."""
    spec = upper_spec(cfg, 45)
    walls = [p.solid(cfg.ply) for p in bin_panels(cfg, spec) if p.name.startswith("side")]
    left, right = walls
    outer = left.bounding_box().max.Y - right.bounding_box().min.Y
    # clear width where the lip releases the piece

    x = cfg.lip_tip_x
    cut = [w.intersect(box(x, x + 0.01, -200, 200, 20, 21))[0].bounding_box() for w in walls]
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
    for k in range(24):
        a = radians(15 * k)
        turned = MassProps()
        for p in column:
            r = hypot(p.moment[0], p.moment[1])

            turned += MassProps(p.mass, (r * cos(a), r * sin(a), p.moment[2]), 0)
        case = tipping(cfg, machine + turned, mouth)
        if worst is None or case["edge_margin_mm"] < worst["edge_margin_mm"]:
            worst = case | {"column_direction_deg": 15 * k}
    bb = sorter.bounding_box()
    sheet = flat_sheet(cfg, upper_spec(cfg, 45))
    boxes = [f.bounding_box() for f in sheet]
    fdm = fdm_parts(sorter)

    def margins(inertia):
        return {f"180deg_{s}s": round(motor_margin(cfg, inertia, s), 1) for s in (2, 3)}

    return {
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
        "tipping_empty": tipping(cfg, machine, mouth),
        "tipping_worst_single_column": worst,
        "direct_drop_into_bottom_ring": cfg.direct_drop,
        "bin_mouth_45deg": bin_mouth(cfg),
        "flap_open_slope_deg": round(cfg.flap_slope, 1),
        "laser_sheet_45deg_bin_mm": [round(max(b.max.X for b in boxes) - min(b.min.X for b in boxes), 1),
                                     round(max(b.max.Y for b in boxes) - min(b.min.Y for b in boxes), 1)],
        "laser_net_area_45deg_bin_cm2": round(sum(f.area for f in sheet) / 100, 1),
        "largest_new_printed_part_mm": max(fdm.items(), key=lambda kv: sorted(kv[1])[-2]),
        "all_new_printed_parts_fit_220mm": all(sorted(v)[-1] <= 220 for v in fdm.values()),
    }
