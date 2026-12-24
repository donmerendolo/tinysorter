"""Bill of materials, counted on the assembly itself.

Every solid of `build_sorter` has to end up in exactly one row. A part that nobody has classified
stops the build, so the list cannot fall behind the model. Only prices, and what the CAD does not
model at all (electronics, glue, tape), are written by hand here.
"""

import json
import multiprocessing
import re
from collections import Counter, defaultdict
from collections.abc import Iterable
from concurrent.futures import ProcessPoolExecutor
from html import escape
from importlib.metadata import version
from importlib.resources import files
from math import ceil
from pathlib import Path

from build123d import Compound, GeomType, Plane

from .assembly import build_sorter
from .core import MATERIALS, STOCK_CODE, leaves
from .export import laser_sheets
from .feeder import tube_frame
from .params import PRESETS, SorterConfig

CATEGORIES = ("2020 extrusion", "Sawn boards", "Laser-cut plywood", "Printed parts", "Fasteners",
              "Motion, bearings and sensors", "Helical cartridge and cradle", "V2 feeder", "Electronics",
              "Consumables")
EXTRUSION, SAWN, LASER, PRINTED, FASTENERS, MOTION, HELICAL, V2, ELECTRONICS, CONSUMABLES = CATEGORIES
TITLES = {"c1_c4": "V2 C1–C4 feeder", "helical": "Lift-off helical cartridge, then V2 C2–C4"}
ESTIMATE = ("All prices are rough estimates [E] in EUR, VAT included, for generic parts from EU and global shops in "
            "the quantities used. Whole packs, shipping, tools and the laser service are not included.")

# Prices: every one is an estimate [E] ------------------------------------------------

EUR_2020_PER_M = 4.9
EUR_FASTENER = {"cap": (0.05, 0.10), "csk": (0.05, 0.10), "button": (0.05, 0.09), "grub": (0.04, 0.08),
                "nut": (0.02, 0.04), "locknut": (0.04, 0.06), "tnut": (0.08, 0.12)}  # up to M3, M5
EUR_BOARD_PER_M2 = {6: 18.0, 9: 13.0, 12: 17.0}  # by thickness, with offcuts
EUR_NEST = {3: 1.2, 6: 2.0}  # 400 x 300 mm of birch plywood, half a sheet of 600 x 400 mm
EUR_FILAMENT_PER_KG = {"PLA": 12.0, "PETG": 14.0}

HEAT = "NEMA 23 heat or clamp load: PETG, ABS or ASA, not PLA"
PETG = {  # printed parts that must not creep, and why
    "motor_bracket": HEAT, "tensioner_slide": HEAT, "bearing_housing": HEAT, "as5600_holder": HEAT,
    "top_collar": HEAT, "magnet_cap": HEAT,
    "drive_wheel_188t": "belt and clamp load; opaque, for the optical sensor",
    "flap_panel": "its clamp jaws flex, so PETG here as well",
}
SECTIONS = {"helix": "longer than a bed: print in sections and glue them in the tube",
            "roller_core": "print in two halves on the shaft"}

# What is bought whole: kind -> (row, category, EUR, note). Kinds that share a row are one product,
# counted by its first kind.
BOUGHT = {
    "corner_bracket": ("2020 corner bracket, 25 mm legs", FASTENERS, 0.45, "aluminium, for slot 6"),
    "foot": ("Rubber foot Ø28 × 10 mm", FASTENERS, 0.50, "with a recess for the M5 head"),
    "motor_body": ("NEMA 23 stepper, 1.2 N·m, shaft ≥ 24 mm", MOTION, 22.0, "Ø6.35 mm shaft, about 2 A"),
    "motor_shaft": ("NEMA 23 stepper, 1.2 N·m, shaft ≥ 24 mm", MOTION, 22.0, ""),
    "gt2_belt": ("Closed belt 960-2GT-10", MOTION, 7.0, "480 teeth, 10 mm wide; 950-2GT-10 also fits"),
    "pulley_20t": ("GT2 pulley 20T, 10 mm belt, Ø6.35 bore", MOTION, 2.5, "with its own set screws"),
    "bearing_6807": ("Bearing 6807, 35 × 47 × 7 mm", MOTION, 5.0, ""),
    "lazy_susan_lower": ("Turntable (Lazy Susan) 200 mm, 10 mm high", MOTION, 15.0,
                         "aluminium; drill four Ø5.5 holes in each ring, countersink the lower ones"),
    "turntable_upper": ("Turntable (Lazy Susan) 200 mm, 10 mm high", MOTION, 15.0, ""),
    "as5600_pcb": ("AS5600 magnetic encoder board, 23 × 23 mm", MOTION, 2.5, ""),
    "as5600_chip": ("AS5600 magnetic encoder board, 23 × 23 mm", MOTION, 2.5, ""),
    "encoder_magnet": ("Magnet Ø8 × 2.5 mm, diametrically magnetised", MOTION, 1.0, "not an axial one"),
    "index_sensor": ("Slotted optical sensor, 4 mm slot, with ears", MOTION, 1.5, ""),
    "servo": ("Servo MG995", MOTION, 4.5, "metal gears"),
    "servo_horn": ("Servo horn, pin at 16 mm", MOTION, 1.0, "aluminium, 25T, drilled Ø3"),
    "crank_arm": ("Crank arm for Ø3 rod, pin at 16 mm", MOTION, 1.5, "aluminium, tapped M3 for its grub screw"),
    "pushrod": ("RC pushrod, 45 mm between eyes", MOTION, 1.5, "Ø3 eyes, for the 16 mm levers"),
    "rod_collar": ("Shaft collar 3 × 9 × 5 mm", MOTION, 0.6, "tapped M3 for its grub screw"),
    "pivot_rod": ("Steel rod Ø3 × 121 mm", MOTION, 0.5, "file two flats 0.5 mm deep; nothing to drill"),
    "flanged_bushing": ("Flanged bushing 3 × 7 mm, or 683ZZ bearing", MOTION, 0.5, ""),
    "tube": ("PVC pipe Ø200 × 500 mm", HELICAL, 5.0, "an offcut will do"),
    "friction_roller": ("Rubber sleeve Ø50 for a roller", HELICAL, 2.5, "298 mm long, 4 mm thick"),
    "roller_shaft": ("Steel shaft Ø8 for a roller", HELICAL, 2.5, "334 and 344 mm"),
    "bearing_608": ("Bearing 608", HELICAL, 0.6, "pressed into the yokes"),
    "thrust_roller": ("Bearing 608 as end-stop roller", HELICAL, 0.6, ""),
    "thrust_axle": ("Steel pin Ø8 × 18 mm", HELICAL, 0.4, "pressed into the end stop"),
    "roller_nema17": ("NEMA 17 stepper, 0.4 N·m", HELICAL, 9.0, "turns the cartridge"),
    "roller_coupler": ("Shaft coupler 5 × 8 mm", HELICAL, 1.5, ""),
    "motor_spacer": ("Spacer Ø6 × 14 mm, M3 clear", HELICAL, 0.15, ""),
}
SECOND_HALF = {"motor_shaft", "turntable_upper", "as5600_chip"}  # in the box with another kind
BOARDS = ("feeder_plate", "base_board", "yoke_low", "yoke_high")
HEADS = {"cap": "socket head", "csk": "countersunk", "button": "button head", "grub": "grub screw",
         "nut": "hexagon nut", "locknut": "locknut, nylon ring", "tnut": "T-nut for 2020 slot"}


def _row(category: str, key: str, name: str, qty: float, eur: float, unit: str = "pcs", spec: str = "",
         note: str = "", **more) -> dict:
    return {"id": key, "category": category, "name": name, "spec": spec, "qty": qty, "unit": unit,
            "unit_eur": round(eur, 3), "total_eur": round(eur * qty, 2), "note": note, **more}


def _size(solid, cfg: SorterConfig) -> list[float]:
    """Smallest box round a part, longest side first: along its own axes, along the tilted tube, or
    along its largest flat face and the longest straight edge of that face."""
    flat = max(solid.faces().filter_by(GeomType.PLANE), key=lambda f: f.area)
    lines = flat.edges().filter_by(GeomType.LINE)
    along = max(lines, key=lambda e: e.length).tangent_at(0) if lines else None
    frames = Plane.XY, tube_frame(cfg), Plane(flat.center(), x_dir=along, z_dir=flat.normal_at())
    boxes = [frame.to_local_coords(solid).bounding_box().size for frame in frames]
    best = min(boxes, key=lambda v: round(v.X * v.Y * v.Z))
    return [round(v, 1) for v in sorted(best, reverse=True)]


def _by(text: Iterable[float], digits: int = 0) -> str:
    return " × ".join(f"{v:.{digits}f}" for v in text)


def _nodes(node: Compound) -> Iterable[str]:
    yield node.label
    for c in node.children:
        yield from _nodes(c)


def fasteners(parts: Iterable) -> Counter:
    """Every modelled screw and nut by its code, T-nuts apart from their screws."""
    return Counter(code for s in parts for code in s.stock if not code.startswith("2020_"))


def sheet_quantities(cfg: SorterConfig, sorter: Compound, sheets: dict) -> dict[str, int]:
    """How often each DXF has to be cut for this machine. The gauge is a tool: once."""
    names, kinds = list(_nodes(sorter)), Counter(s.kind for s in leaves(sorter))

    def nodes(pattern):
        return sum(bool(re.fullmatch(pattern, n)) for n in names)

    def shared(file, kind):  # parts in the machine over parts on the sheet
        return ceil(kinds[kind] / sum(f.label == kind for f in sheets[file]))

    mouths = nodes(r"hood_\d+")
    upper = sum(len(range(0, 360, a)) for a in cfg.upper_bin_angles if a == 45)
    if upper != nodes(r"bin_L\d+_\d+"):
        raise ValueError("only 45 deg upper bins have a DXF")
    return {"bin_45deg_3mm": upper, f"bin_{cfg.bottom_bin_angle}deg_bottom_3mm": nodes(r"bin_B_\d+"),
            "chute_upper_3mm": kinds["chute_upper_side_left"], "chute_lower_3mm": kinds["chute_lower_inner_wall"],
            "hood_3mm": mouths - 1, "hood_top_3mm": 1, "hub_assembly_gauge_3mm": 1,
            "bottom_deck_locators_3mm": shared("bottom_deck_locators_3mm", "locator_inner"),
            "deck_ribs_6mm": shared("deck_ribs_6mm", "deck_rib"), "bottom_deck_6mm": kinds["bottom_deck"],
            "hub_rings_3mm": kinds["hub_ledge"]}


def _laser_rows(cfg: SorterConfig, sorter: Compound) -> tuple[list[dict], dict, set[str]]:
    sheets, rows = laser_sheets(cfg), []
    net, nests, larger = defaultdict(float), Counter(), Counter()
    for name, qty in sheet_quantities(cfg, sorter, sheets).items():
        faces, t = sheets[name], int(name[-3])
        size = sorted(tuple(Compound(children=list(faces)).bounding_box().size)[:2], reverse=True)
        fits = size[0] <= 400 and size[1] <= 300
        area = sum(f.area for f in faces) / 1e6
        gross = 0.12 if fits else ceil(size[0] / 100) * ceil(size[1] / 100) / 100
        net[t] += area * qty
        nests[t] += qty if fits else 0
        larger[t] += 0 if fits else qty
        rows.append(_row(
            LASER, name, f"{name}.dxf", qty, EUR_NEST[t] * gross / 0.12, "×",
            f"{_by(size)} mm, {len(faces)} parts, {t} mm birch",
            "fits 400 × 300 mm" if fits else "needs a larger bed, or a router",
            file=f"{name}.dxf", sheet_mm=[round(v, 1) for v in size], thickness_mm=t, fits_400x300=fits,
            net_m2=round(area * qty, 4), gross_m2=round(gross * qty, 4)))
    gross = {t: round(sum(r["gross_m2"] for r in rows if r["thickness_mm"] == t), 3) for t in (3, 6)}
    # A 1220 x 2440 mm sheet gives 24 nests of 400 x 300 mm, or 8 blanks of 600 x 600 mm. The deck is
    # the only larger one of 6 mm; the walls of a 3+1 chute take a 600 x 400 mm sheet of their own.
    totals = {"net_m2": {str(t): round(net[t], 3) for t in (3, 6)},
              "gross_m2": {str(t): gross[t] for t in (3, 6)},
              "sheets_600x400": {"3": ceil(nests[3] / 2) + larger[3], "6": ceil(nests[6] / 2)},
              "deck_blanks_600x600": larger[6],
              "sheets_1220x2440": {str(t): ceil(nests[t] / 24 + larger[t] / 8) for t in (3, 6)}}
    return rows, totals, {f.label for faces in sheets.values() for f in faces}


def _electronics(steppers: int, servos: int) -> list[dict]:
    """Not modelled, so listed by hand; the counts that follow from the machine are passed in."""
    items = (
        ("board", "5-axis stepper control board", 1, 18.0, "the choice of board is still open"),
        ("tmc2209", "TMC2209 stepper driver", steppers, 2.5, "one per motor; limit the NEMA 23 to about 1 A"),
        ("pca9685", "PCA9685 servo board", 1, 3.0, f"for {servos} servos"),
        ("psu", "Certified 24 V 120 W external power supply", 1, 30.0, "do not save here"),
        ("mains", "Mains lead", 1, 3.0, ""),
        ("buck", "24 V to 5 V converter, 5 A", 1, 3.5, "servos and logic"),
        ("usb", "USB hub and cables", 1, 9.0, ""),
        ("wire", "Wire, connectors and sleeves", 1, 10.0, ""),
        ("guard", "Clear guard with interlock switch", 1, 18.0, "before anybody else uses the machine"),
    )
    return [_row(ELECTRONICS, f"e_{key}", name, qty, eur, note=note) for key, name, qty, eur, note in items]


def _v2_rows(kinds: Counter) -> list[dict]:
    """V2 channels are space envelopes here, so their prints are listed as sets, not measured."""
    channels = sorted(k[:2] for k in kinds if k.endswith("_stator"))
    details = {
        "C1": (18.0, "stator, rotor, bulk cap (~0.9 kg), layout guide, 3 dovetail adapters; ~1.5 kg total, no camera",
               "stator (240 mm), layout guide (249 × 233 mm; 240 mm at 45°) and bulk cap (247 × 247 × 244 mm) exceed a 235 × 235 mm bed"),
        "C2": (9.0, "stator, rotor, layout guide, 3 printed legs (148 mm), 3 adapters, camera lamp; ~0.7 kg",
               "stator (240 mm) and layout guide (249 × 233 mm; 240 mm at 45°) exceed a 235 × 235 mm bed"),
        "C3": (8.0, "stator, rotor, layout guide, 3 printed legs (68 mm), 3 adapters, camera lamp; ~0.6 kg",
               "stator (240 mm) and layout guide (249 × 233 mm; 240 mm at 45°) exceed a 235 × 235 mm bed"),
        "C4": (7.0, "stator, finned rotor + cap, camera lamp; ~0.5 kg, sits flat on plate (no stand)",
               "stator (240 mm) is 5 mm too wide for a 235 × 235 mm bed"),
    }
    rows = []
    for c in channels:
        eur, spec, note = details[c]
        rows.append(_row(V2, f"v2_{c.lower()}", f"Channel {c}, printed set", 1, eur, "set", spec, note))
    if "C1" in channels:
        rows.append(_row(V2, "v2_c1_2020_legs", "C1 support legs: 2020 extrusion, 228 mm", 3,
                         0.228 * EUR_2020_PER_M, spec="ext-2020-c1 (0.68 m total)",
                         note="V2 C1 stand uses commercial 2020 legs; optional M5×16 + T-nut pinning"))
    motors = sum(n for k, n in kinds.items() if re.fullmatch(r"C\d_nema17", k))
    cameras = sum(n for k, n in kinds.items() if k.endswith("_camera_ring"))
    return rows + [
        _row(V2, "v2_nema17", "NEMA 17 stepper", motors, 9.0, note="one per channel"),
        _row(V2, "v2_bearings", "Channel bearings and small hardware", len(channels), 3.0, "set",
             note="see the V2 bill of materials for the exact parts"),
        _row(V2, "v2_camera", "USB camera module", cameras, 8.5, note="C2, C3 and C4"),
        _row(V2, "v2_leds", "24 V LED ring", cameras, 2.5, note="cut from a strip")]


def variant_bom(cfg: SorterConfig) -> dict:
    """Rows and totals for one configuration."""
    sorter = build_sorter(cfg)
    parts = list(leaves(sorter))
    kinds, sample = Counter(s.kind for s in parts), {s.kind: s for s in _own(sorter)}
    laser, laser_totals, laser_kinds = _laser_rows(cfg, sorter)
    rows = []

    cuts = Counter(float(code[5:]) for s in parts for code in s.stock if code.startswith("2020_"))
    for length, qty in sorted(cuts.items(), reverse=True):
        names = sorted({s.kind for s in parts if f"2020_{length:g}" in s.stock})
        rows.append(_row(EXTRUSION, f"2020_{length:g}", f"2020 extrusion, {length:g} mm", qty,
                         length / 1000 * EUR_2020_PER_M, spec=", ".join(names),
                         note="tap M5 in one end" if "post" in names else
                         "tap M5 in both ends" if "cradle_rail" in names else "square cuts",
                         length_mm=length, total_m=round(length * qty / 1000, 3)))

    for kind in BOARDS:
        if kinds[kind]:
            size = _size(sample[kind], cfg)
            t = round(size[-1])
            rows.append(_row(SAWN, kind, kind, kinds[kind], size[0] * size[1] / 1e6 * EUR_BOARD_PER_M2[t],
                             spec=f"{_by(size)} mm plywood", note="sawn and drilled, not laser-cut", size_mm=size))
    rows += laser

    printed = sorted({s.kind for s in parts if s.mat in ("print", "print_flap", "helix")})
    for kind in printed:
        solid = sample[kind]
        grams = solid.volume * MATERIALS[solid.mat].density * 1e-6
        size, plastic = _size(solid, cfg), "PETG" if kind in PETG else "PLA"
        fits = size[0] <= 235
        rows.append(_row(PRINTED, kind, kind, kinds[kind], grams / 1000 * EUR_FILAMENT_PER_KG[plastic],
                         spec=f"{grams:.0f} g, {_by(size)} mm, {plastic}{'/ABS/ASA' if plastic == 'PETG' else ''}",
                         note=PETG.get(kind) or SECTIONS.get(kind, ""), grams_each=round(grams, 1),
                         size_mm=size, fits_235x235=fits, filament=plastic))

    for code, qty in sorted(fasteners(parts).items()):
        _, _, thread, kind, length = STOCK_CODE.fullmatch(code).groups()
        rows.append(_row(FASTENERS, code, f"{thread.upper()}{f' × {length}' if length else ''} {HEADS[kind]}", qty,
                         EUR_FASTENER[kind][thread == "m5"], spec=code,
                         note="cuts its own thread in the holder" if thread == "m2" else ""))
    bought = {re.sub(r"_\d+$", "", k) if k.startswith("servo_") else k for k in kinds}
    for kind, (name, category, eur, note) in BOUGHT.items():
        qty = sum(n for k, n in kinds.items() if k == kind or re.fullmatch(kind + r"_\d+", k) and kind == "servo")
        if qty and kind not in SECOND_HALF:
            rows.append(_row(category, kind, name, qty, eur, note=note))

    v2 = {k for k in kinds if re.match(r"C\d_", k)}
    counted = {s.kind for s in parts if s.stock} | set(BOARDS) | laser_kinds | set(printed) | set(BOUGHT) | v2
    if lost := bought - counted:
        raise ValueError(f"not in the bill of materials: {sorted(lost)}")
    rows += _v2_rows(kinds)
    steppers = sum(n for k, n in kinds.items() if k == "motor_body" or k.endswith("nema17"))
    servos = sum(n for k, n in kinds.items() if re.fullmatch(r"servo_\d+", k))
    rows += _electronics(steppers, servos)
    rows += [_row(CONSUMABLES, "c_tape", "PTFE or UHMW-PE tape, 0.13–0.25 mm × 25 mm", 2, 1.5, "m",
                  note="inside of the chute sides and cheeks, next to the flaps"),
             _row(CONSUMABLES, "c_glue", "Wood glue", 1, 3.0,
                  note="tabs of the bins and mouths, deck ribs and locating rings")]
    rows.sort(key=lambda r: CATEGORIES.index(r["category"]))

    in_category = {c: round(sum(r["total_eur"] for r in rows if r["category"] == c), 2) for c in CATEGORIES}
    grams = {p: round(sum(r["grams_each"] * r["qty"] for r in rows if r.get("filament") == p))
             for p in ("PLA", "PETG")}
    return {"title": TITLES[cfg.feeder], "bins": cfg.bin_count, "rows": rows, "totals": {
        "eur": round(sum(in_category.values()), 2), "eur_by_category": {k: v for k, v in in_category.items() if v},
        "extrusion_m": round(sum(r["total_m"] for r in rows if "total_m" in r), 3), "laser": laser_totals,
        "sawn_m2": round(sum(r["size_mm"][0] * r["size_mm"][1] * r["qty"] / 1e6 for r in rows
                             if r["category"] == SAWN), 3),
        "printed_g": grams | {"all": sum(grams.values())}, "fasteners": sum(fasteners(parts).values())}}


def _own(node: Compound) -> Iterable:
    """Leaves in their own frame, where the parts of the drum are square to the axes at any angle."""
    for c in node.children:
        yield from _own(c) if c.children else (c,)


def _delta(base: dict, more: dict) -> dict:
    """What a third upper level changes: rows by quantity, new and dropped ones included."""
    old, new = ({r["id"]: r for r in b["rows"]} for b in (base, more))
    none, every = {"qty": 0}, list(dict.fromkeys([*new, *old]))
    rows = [{"id": k, "name": (new.get(k) or old[k])["name"], "qty": n} for k in every
            if (n := new.get(k, none)["qty"] - old.get(k, none)["qty"])]
    return {"note": "3+1 machine against 2+1, C1–C4 feeder: one more upper level of eight 45° bins. The long "
                    "chute walls then no longer fit a 400 × 300 mm bed.",
            "bins": more["bins"], "eur": round(more["totals"]["eur"] - base["totals"]["eur"], 2), "rows": rows}


CONFIGS = {**PRESETS, "3+1": PRESETS["c1_c4"].with_(upper_bin_angles=(45, 45, 45))}


def full_bom(boms: dict[str, dict]) -> dict:
    """Both variants and the step to three upper levels, from `variant_bom` of every entry in CONFIGS."""
    return {"version": version("tinysorter-cad"), "baseline": "2+1", "estimate": ESTIMATE,
            "variants": {name: boms[name] for name in PRESETS}, "delta_3plus1": _delta(boms["c1_c4"], boms["3+1"])}


def build_boms() -> dict[str, dict]:
    with ProcessPoolExecutor(max_workers=len(CONFIGS), mp_context=multiprocessing.get_context("spawn")) as pool:
        return dict(zip(CONFIGS, pool.map(variant_bom, CONFIGS.values()), strict=True))


def write_bom(boms: dict[str, dict], out: Path) -> list[Path]:
    """bom.json, the interactive page and the landing page, all of them without outside resources."""
    out.mkdir(parents=True, exist_ok=True)
    bom, pages = full_bom(boms), files("tinysorter_cad")
    (out / "bom.json").write_text(json.dumps(bom, indent=1, ensure_ascii=False), encoding="utf-8")
    page = pages.joinpath("bom.html").read_text(encoding="utf-8")
    data = json.dumps(bom, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
    (out / "bom.html").write_text(page.replace("/*BOM*/null", data), encoding="utf-8")
    base = bom["variants"]["c1_c4"]
    items = "\n".join(
        f'      <li><a href="{escape(r["file"])}" download>{escape(r["file"])}</a>'
        f'<span>{escape(r["spec"])} · cut {r["qty"]}×</span></li>' for r in base["rows"] if "file" in r)
    page = pages.joinpath("index.html").read_text(encoding="utf-8")
    for mark, text in (("VERSION", bom["version"]), ("BINS", str(base["bins"])), ("DXFS", items)):
        page = page.replace(f"<!--{mark}-->", text)
    (out / "index.html").write_text(page, encoding="utf-8")
    return [out / name for name in ("bom.json", "bom.html", "index.html")]


def summary(bom: dict) -> str:
    """Totals of both variants, for the terminal."""
    lines = []
    for name, v in bom["variants"].items():
        t, laser = v["totals"], v["totals"]["laser"]
        lines += [f"{name}: {t['eur']:.0f} EUR [E]", f"  2020 extrusion  {t['extrusion_m']:.2f} m",
                  f"  birch, net      {laser['net_m2']['3']:.2f} m2 of 3 mm, {laser['net_m2']['6']:.2f} m2 of 6 mm",
                  f"  birch, gross    {laser['gross_m2']['3']:.2f} m2 of 3 mm, {laser['gross_m2']['6']:.2f} m2 of 6 mm",
                  f"  sawn boards     {t['sawn_m2']:.2f} m2",
                  f"  printed         {t['printed_g']['PLA']} g PLA, {t['printed_g']['PETG']} g PETG/ABS/ASA",
                  f"  fasteners       {t['fasteners']}"]
    return "\n".join([*lines, f"3+1: {bom['delta_3plus1']['eur']:+.0f} EUR [E]"])
