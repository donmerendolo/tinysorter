"""Bill of materials, counted on the assembly itself.

Every piece of `build_sorter` ends up in exactly one row; only a T-slot screw, which the model draws as one solid with its nut, is in two.
A part that nobody has classified stops the build, so the list cannot fall behind the model. Only prices, and what the CAD does not
model at all (wires, guard, glue, tape), are written by hand here.
"""

import json
import multiprocessing
import re
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from copy import copy
from importlib.metadata import version
from math import ceil
from pathlib import Path

from build123d import Compound

from . import export
from .analysis import PRINT_ORIENTATION, PRINTER, envelope, payload, print_size, print_up, solid_props
from .assembly import build_sorter
from .core import MATERIALS, MODULES, STOCK_CODE, Piece, pieces
from .mini_helical import lip
from .params import PRESETS, SorterConfig
from .thumbs import media, visuals

CATEGORIES = ("2020 extrusion", "Laser-cut birch", "Cardboard bins", "Printed parts", "Fasteners", "Motion, bearings and sensors",
              "V2 channels", "Electronics", "Consumables and safety")
EXTRUSION, BIRCH, BINS, PRINTED, FASTENERS, MOTION, V2, ELECTRONICS, CONSUMABLES = CATEGORIES
GRAMS_PER_HOUR = 14.0  # net, preparation and slow outer walls included: an assumption
ESTIMATE = ("All prices are rough estimates [E] in EUR, VAT included, for generic parts from EU and global shops, last looked at in December 2026. "
            "Shipping, tools, the laser and the laptop are not included. Nothing has been bought or built yet.")

# Prices: every one is an estimate [E] ------------------------------------------------

EUR_2020_PER_M, EUR_SAW_CUT = 4.9, 0.4  # shops that cut to length charge for every piece
EUR_FASTENER = {"cap": (0.05, 0.10, 0.35), "csk": (0.05, 0.10), "button": (0.05, 0.09), "grub": (0.04, 0.08), "nut": (0.02, 0.04, 0.10),
                "locknut": (0.04, 0.08), "tnut": (0.08, 0.12), "washer": (0.01, 0.02, 0.05), "penny": (0.02, 0.04)}  # M3, M5, M8
EUR_BED = 3.2  # laser-grade birch, 400 x 300 x 6 mm, cutting not included
EUR_OFFCUT, EUR_BLANK = 0.5, 0.35  # for a coupon, and of corrugated board, 400 x 300 mm
EUR_FILAMENT_PER_KG = {"PLA": 15.0, "PETG": 16.0}

# Small hardware is ordered with a fifth to spare, in the next pack that shops sell
PACK_SIZES, SPARE = (5, 10, 20, 25, 50, 100), 1.2
SPARED = {"flanged_bushing", "bearing_608", "axle_shim", "pcb_standoff", "pivot_pin", "e_wago"}  # and all fasteners but the brackets

PETG = {  # printed parts that must not creep, and why
    "bottom_journal": "clamp load, and it carries the whole drum", "top_journal": "clamp load, and the torque of the motor", "shelf_hub": "clamp load on the shaft",
    "shelf_clamp_ring": "clamp load of six screws", "bin_clip": "a press fit that must not creep",
    "bottom_bearing_housing": "carries the bearing of the whole drum", "top_bearing_housing": "sits under the motor",
    "flap_panel": "its thin D-shaped socket carries the torque of the servo", "drive_pinion": "teeth and grub screw beside a warm motor: 100 % solid",
}
# How each print lies on the bed, in words: `PRINT_ORIENTATION` in analysis.py has the same as vectors, and a test measures that none needs support
ON_THE_BED = {
    "bottom_journal": "upside down, on the face that carries the shelf", "top_journal": "upright", "shelf_hub": "upside down, flange on the bed",
    "shelf_clamp_ring": "flat", "bin_clip": "upside down, on its T: all of them in one go", "hood_visor": "upside down, on its top",
    "switch_guard": "as it stands on the plate", "buck_clip": "upside down",
    "bottom_bearing_housing": "as it stands, foot on the bed", "top_bearing_housing": "as it hangs, floor on the bed",
    "chute_top": "on its outer wall", "chute_lower": "on its outer wall", "sill": "standing on end", "flap_panel": "standing on end, with a brim",
    "servo_standoff": "standing on end", "helical_barrel": "standing on its closed back", "drive_pinion": "teeth on the bed, hub up",
}

# What is bought whole: row -> (name, category, EUR, note)
BOUGHT = {
    "corner_bracket": ("2020 corner bracket, 25 mm legs", FASTENERS, 0.45, "aluminium, for slot 6"),
    "pcb_standoff": ("Nylon standoff M3, 8 mm", FASTENERS, 0.08, "clear bore: an M3 × 20 screw goes through plate, standoff and board"),
    "rubber_foot": ("Rubber foot Ø20 × 10 mm with a steel washer inside", MOTION, 0.4, "each on one M5 × 8 screw and a T-nut in the base"),
    "nema17_pg5": ("NEMA 17 stepper with 5:1 planetary gearbox, Ø8 mm D-shaft", MOTION, 33.0,
                   "17HS15-1684S-PG5 class, 60 mm long over its flange; stands on the feeder plate and turns the drum. Many are 5.18:1: measure the steps of one turn"),
    "jaw_coupler": ("Flexible jaw coupler Ø25 mm, 8 to 8 mm bore", MOTION, 3.5, "carries torque only; with its rubber spider and its own set screws"),
    "coupling_shaft": ("Steel D-shaft Ø8 × 30 mm", MOTION, 1.5, "from the coupler into the top journal"),
    "bearing_6204": ("Radial bearing 6204-ZZ or 6204-2RS, 20 × 47 × 14 mm", MOTION, 4.0, "the lower one carries the drum, in the upper one the journal may slide. 2RS turns stiffer until it has run in"),
    "index_sensor": ("Slotted optical sensor, 5 mm slot, on a board with M3 holes", MOTION, 2.0, "finds the zero of the drum once a turn; take one with a 3.3 V output"),
    "nema17": ("NEMA 17 stepper, 0.4 N·m, 40 mm long", MOTION, 10.0, "one each for the mini helix, C3 and C4: 24 mm shaft Ø5"),
    "bearing_608": ("Bearing 608, 8 × 22 × 7 mm", MOTION, 0.6, "two under the rolling track of the barrel, one behind it for the thrust"),
    "axle_shim": ("Shim ring 8 × 12 × 1 mm", MOTION, 0.1, "touches only the inner ring of a 608"),
    "servo": ("Servo MG995", MOTION, 6.0, "metal gears; one for every flap"),
    "servo_horn": ("Servo horn, pin at 16 mm", MOTION, 1.0, "aluminium, 25T, drilled Ø3. Its M3 × 8 centre screw comes in the bag of the servo"),
    "crank_arm": ("Crank arm for Ø3 rod, pin at 16 mm", MOTION, 1.5, "aluminium, tapped M3, sold with its M3 × 3 grub screw"),
    "pushrod": ("RC pushrod, 36 mm between eyes", MOTION, 1.5, "Ø3 eyes"),
    "rod_collar": ("Shaft collar 3 × 9 × 5 mm", MOTION, 0.6, "sold with its M3 × 3 grub screw; keeps the dowel pin from moving in, and pulls it out"),
    "pivot_shaft": ("Stainless D-shaft Ø3 × 40 mm, flat over its full length", MOTION, 0.6, "2.5 mm over the flat, as sold: nothing to cut or file. Servo side of a flap"),
    "pivot_pin": ("Stainless dowel pin Ø3 × 20 mm", MOTION, 0.15, "free side of a flap, a light press fit in the print"),
    "flanged_bushing": ("Flanged bushing 3 × 7 mm, or 683ZZ bearing", MOTION, 0.5, ""),
    "v2_c3": ("Channel C3 of Sorter V2, printed set", V2, 7.5, "print the unmodified V2 files: stator, rotor, 3 dovetail adapters, camera lamp and mast, about 0.5 kg. The stator is 240 mm wide: it needs a 256 mm bed"),
    "v2_c4": ("Channel C4 of Sorter V2, printed set", V2, 7.5, "print the unmodified V2 files: stator, finned rotor, camera lamp and mast, about 0.5 kg. The stator is 240 mm wide: it needs a 256 mm bed"),
    "v2_camera": ("USB camera module OV9732, 720p, with 2 m lead", V2, 10.0, "one over C3 and one over C4. Whether C4 needs 1080p, 2K or 4K instead is open until bench test B4: do not buy that one yet"),
    "e_psu": ("Certified external power supply 24 V 120 W", ELECTRONICS, 45.0, "Mean Well GST120A24-R7B class, 167 × 67 × 35 mm. Stands whole in its birch cradle: never open it, and never save on it"),
    "e_skr_pico": ("BTT SKR Pico, 4 axes, TMC2209 on board", ELECTRONICS, 30.0, "helix, C3, C4 and drum. Runs the RP2040 firmware of Sorter V2; its one servo pin drives the flap of the machine with two levels"),
    "e_pca9685": ("PCA9685 servo board", ELECTRONICS, 4.0, "on I²C, for the two servos of three levels"),
    "e_buck_servo": ("24 V to 6 V converter, 5 A", ELECTRONICS, 4.0, "for the servos alone. Set it to 6 V before you connect one"),
    "e_switch": ("Rocker switch KCD1, 19.2 × 13 mm cutout", ELECTRONICS, 1.0, "the master switch in the +24 V lead: take one rated 6 A or more at 24 V DC"),
    "usb_c_panel": ("USB-C feedthrough, D-type flange 26 × 31 mm", ELECTRONICS, 4.0, "Neutrik NAUSB class or a generic one: Ø24 mm hole and two M3 screws. A short lead goes on to the SKR Pico"),
}
V2_PRINT_G = {"v2_c3": 500, "v2_c4": 500}  # [E], and not on our own bed

# What the model does not contain: row -> (name, category, EUR, quantity, unit, note, kinds of the pieces that it belongs to, for the pictures)
EXTRA = {
    "v2_bearings": ("Channel bearings and small hardware", V2, 3.0, 2, "set", "see the V2 bill of materials for the exact parts", r"C\d_rotor"),
    "v2_leds": ("24 V LED ring", V2, 2.5, 2, "pcs", "cut from a strip. Wire both to a PWM output of the SKR Pico, never straight to 24 V: always at full power they soften PLA and blind the cameras", r"C\d_camera_ring"),
    "e_mains": ("Mains lead with IEC C13 plug", ELECTRONICS, 4.0, 1, "pcs", "right-angle plug, into the inlet at the top of the supply", "power_supply"),
    "e_din4": ("Power DIN 4-pin socket to screw terminals", ELECTRONICS, 5.0, 1, "pcs", "KPPX-4P / R7B, so that supply and lead stay whole. Check both +24 V and both GND pins with a meter first", "power_supply"),
    "e_fuse": ("Inline blade fuse holder with 5 A fuse", ELECTRONICS, 2.0, 1, "pcs", "in the +24 V lead, before the switch", "power_switch"),
    "e_wago": ("Lever connector, 5-way, WAGO 221-415", ELECTRONICS, 0.7, 2, "pcs", "one for +24 V and one for GND: mainboard, servo converter and spares", "power_switch|buck_servo_6v"),
    "e_wire": ("Wire, JST-XH and Dupont connectors, sleeves, USB-C lead", ELECTRONICS, 14.0, 1, "set",
               "16–18 AWG for 24 V, 0.25 mm² for the rest. Motor leads of 1.5 m. If a motor only buzzes, swap its two middle wires with the power off", "electronics_plate"),
    "e_ferrules": ("Bootlace ferrules, 0.25–1.5 mm²", ELECTRONICS, 3.0, 1, "set", "on every strand in a screw terminal; needs a crimping tool", "skr_pico|buck_servo_6v"),
    "guard": ("Clear guard with interlock switch", CONSUMABLES, 25.0, 1, "set", "a must before a classroom, or anybody under age, uses the machine", "post"),
    "c_glue": ("Wood glue", CONSUMABLES, 3.0, 1, "pcs", "tabs of the cardboard bins; nothing else in the machine is glued", "bin_.*cardboard"),
    "c_ties": ("Nylon zip ties 2.5 × 100 mm, 100 pcs", CONSUMABLES, 2.0, 1, "pack", "for wires alone: supply and converter have holders of their own", "electronics_plate|stringer|c3_stand_.*"),
    "c_tape": ("PTFE or UHMW-PE tape, 25 mm wide", CONSUMABLES, 1.5, 1, "m", "only where pieces hang: on lips and flaps", r"flap_panel_\d|sill_\d"),
    "c_threadlocker": ("Medium blue threadlocker", CONSUMABLES, 3.0, 1, "pcs", "set screws of coupler, pinion, cranks and collars. Not on nylon locknuts, and keep it off the prints", "jaw_coupler|crank_arm|rod_collar|drive_pinion"),
}
LOOSE = {"calibration_6mm": ("shelf_half|yoke_.*|stringer|c3_stand_.*|stand_key|psu_cradle_.*", "loose tool, cut first: fits of every sheet")}
NEAR = {**{key: (kinds, "not in the model: marked is where it goes") for key, (*_, kinds) in EXTRA.items()}, **LOOSE}
HEADS = {"cap": "socket head", "csk": "countersunk", "button": "button head", "grub": "grub screw", "nut": "hexagon nut", "locknut": "locknut, nylon ring",
         "tnut": "T-nut for 2020 slot", "washer": "flat washer, DIN 125", "penny": "wide washer, DIN 9021"}


# Packs and kits [E]. Each replaces rows of the list, and only counts if it is cheaper than they are, spares included: (name, rows, EUR, how many
# of those rows' pieces one pack covers or None for all, note)
PACKS = (
    ("NEMA 17, box of 3", "nema17", 26.0, 3, "Same model for all three; the geared one of the drum is bought apart"),
    ("M5 T-nuts for slot 6, bag of 100", "m5_tnut", 8.0, 100, "Roll-in or hammer nuts; both fit"),
    ("M3 assortment of cap screws, nuts and washers, 500 pcs or more", r"m3_cap_\d+|m3_nut|m3_washer", 12.0, None, "Check that it has enough M3 × 12 and × 16, and 100 washers"),
    ("Corrugated board, sheet of 1200 × 800 mm", "bin_.*cardboard", 1.6, 8, "Eight blanks of 400 × 300 mm each. Single wall, 3 mm or thinner"),
    ("Birch 6 mm, full sheet of 1220 × 2440 mm", r"birch_6mm_\d+", 60.0, 24, "Pays only for several machines"),
)
# Further cuts, as the rows that then cost nothing: (name, rows, adult-only prototype, note). The certified power supply is never one of them
FURTHER = (
    ("Bins from old shipping boxes", "bin_.*cardboard", False, "Flat, clean single wall board of 3 mm or less"),
    ("Glue, tape, zip ties and threadlocker from the drawer", "c_.*", False, "If you have them"),
    ("No guard and interlock yet", "guard", True, "Bench tests by an adult alone. NEVER leave the guard out in a classroom"),
)


def order_quantity(used: int) -> int:
    """A fifth more than is used, rounded up to a pack of `PACK_SIZES`; over 100, to whole packs of 50."""
    need = ceil(used * SPARE - 1e-9)
    return next((n for n in PACK_SIZES if n >= need), 50 * ceil(need / 50))


def _row(category: str, key: str, name: str, qty: float, eur: float, unit: str = "pcs", spec: str = "", note: str = "", **more) -> dict:
    order = order_quantity(qty) if (category == FASTENERS and key != "corner_bracket") or key in SPARED else qty
    return {"id": key, "category": category, "name": name, "spec": spec, "qty": qty, "order": order, "unit": unit,
            "unit_eur": round(eur, 3), "total_eur": round(eur * qty, 2), "order_eur": round(eur * order, 2), "note": note, **more}


# Which row a piece is in --------------------------------------------------------------

def own_row(piece: Piece) -> tuple[str, ...]:
    """The row of a piece that is known by its codes or its name alone, so of all but the sheets."""
    kind, solid = piece.kind, piece.solids[0]
    if kind in MODULES:
        return (MODULES[kind],)
    if solid.stock:
        return tuple(solid.stock)
    if kind.endswith("_nema17"):
        return ("nema17",)
    if v2 := re.fullmatch(r"(C\d)_(stator|rotor|adapter|camera_ring|camera_mast)", kind):
        return (f"v2_{v2[1].lower()}",)
    kind = re.sub(r"^servo_\d$", "servo", kind)
    if kind in BOUGHT or (solid.mat.startswith("print") and kind in PRINT_ORIENTATION):
        return (kind,)
    raise ValueError(f"not in the bill of materials: {piece.kind}")


def row_ids(cfg: SorterConfig, sorter: Compound) -> list[tuple[str, ...]]:
    """The row of each of `pieces(sorter)`, in the same order: one, or the two of a T-slot screw and its nut."""
    slots, boards, out = defaultdict(list), defaultdict(list), []
    for name, (faces, _) in export.laser_sheets(cfg).items():
        if name not in LOOSE:
            for f in faces:
                slots[f.label].append((name, f))
    for i, piece in enumerate(pieces(sorter)):
        if piece.kind in slots and piece.solids[0].mat in ("ply", "board", "cardboard"):
            boards[piece.kind].append((i, piece.solids[0]))
            out.append(())
        else:
            out.append(own_row(piece))
    for kind, found in boards.items():
        names = [name for name, _ in slots[kind]]
        if kind.startswith("bin_"):  # one file, cut once for every bin
            names *= len(found)
        elif len(set(names)) > 1:  # shelves of one name on several sheets differ in area, or are interchangeable
            names = [name for name, _ in sorted(slots[kind], key=lambda s: s[1].area)]
            found = sorted(found, key=lambda s: solid_props(s[1], 1.0).mass)
        for (i, _), name in zip(found, names, strict=True):
            out[i] = (name,)
    return out


# Rows ---------------------------------------------------------------------------------

def _sheet_rows(cfg: SorterConfig, count: Counter) -> list[dict]:
    rows = []
    for name, (faces, _) in export.laser_sheets(cfg).items():
        size = tuple(Compound(children=[copy(f) for f in faces]).bounding_box().size)[:2]
        spec = f"{size[0]:.0f} × {size[1]:.0f} mm, " + ", ".join(f"{n}× {k}" for k, n in Counter(f.label for f in faces).items())
        area = sum(f.area for f in faces) / 1e6
        if name.startswith("bin_"):
            rows.append(_row(BINS, name, f"{name}.dxf", count[name], EUR_BLANK, "×", f"{size[0]:.0f} × {size[1]:.0f} mm flat",
                             f"cut once for every bin, fold along the scored lines and glue the tabs. Corrugated board, {cfg.cardboard:g} mm at most",
                             file=f"{name}.dxf", net_m2=round(area * count[name], 4)))
            continue
        t = int(name.split("_")[1][0])
        if name in LOOSE:
            rows.append(_row(BIRCH, name, f"{name}.dxf", 1, EUR_OFFCUT, "×", spec, "a tool, not a part of the machine. Cut it first, from the same sheet and with the same settings",
                             file=f"{name}.dxf", thickness_mm=t, net_m2=round(area, 4)))
            continue
        if count[name] != len(faces):
            raise ValueError(f"{name}: {len(faces)} pieces cut, {count[name]} in the machine")
        rows.append(_row(BIRCH, name, f"{name}.dxf", 1, EUR_BED, "×", spec, f"one bed of 400 × 300 mm, {t} mm birch plywood",
                         file=f"{name}.dxf", thickness_mm=t, net_m2=round(area, 4), beds=1))
    return rows


def _printed_row(cfg: SorterConfig, kind: str, qty: int, solid) -> dict:
    base = re.sub(r"_\d$", "", kind)
    grams, plastic = solid_props(solid, MATERIALS[solid.mat].density).mass * 1000, "PETG" if base in PETG else "PLA"
    x, y, z = size = print_size(solid, print_up(cfg, solid))
    if max(size) > PRINTER:
        raise ValueError(f"{kind} does not fit the printer: {size}")
    return _row(PRINTED, kind, kind, qty, grams / 1000 * EUR_FILAMENT_PER_KG[plastic], spec=f"{grams:.0f} g, {x:.0f} × {y:.0f} × {z:.0f} mm, {plastic}",
                note=f"No support: {ON_THE_BED[base]}" + (f". PETG, not PLA: {PETG[base]}" if base in PETG else ""), grams_each=round(grams, 1), filament=plastic)


def variant_bom(cfg: SorterConfig, sorter: Compound | None = None, ids: list[tuple[str, ...]] | None = None) -> dict:
    """Rows and totals of one machine, all quantities from `row_ids`. A posed `sorter` has its drum at 0 deg and its flaps closed."""
    sorter = sorter or build_sorter(cfg, 0.0)
    ids = ids or row_ids(cfg, sorter)
    count = Counter(i for some in ids for i in some)
    kinds, first = defaultdict(set), {}
    for piece, some in zip(pieces(sorter), ids, strict=True):
        for i in some:
            kinds[i].add(piece.kind)
            first.setdefault(i, piece.solids[0])

    rows = _sheet_rows(cfg, count)
    for key, qty in sorted(count.items()):
        if code := STOCK_CODE.fullmatch(key):
            bar, length, thread, head, long = code.groups()
            if bar:
                rows.append(_row(EXTRUSION, key, f"2020 extrusion, {length} mm", qty, float(length) / 1000 * EUR_2020_PER_M + EUR_SAW_CUT, spec=", ".join(sorted(kinds[key])),
                                 note="slot 6, straight cuts: nothing to drill or tap", total_m=round(float(length) * qty / 1000, 3)))
            else:
                rows.append(_row(FASTENERS, key, f"{thread.upper()}{f' × {long}' if long else ''} {HEADS[head]}", qty, EUR_FASTENER[head][{"m3": 0, "m5": 1, "m8": 2}[thread]], spec=key))
        elif key in PRINT_ORIENTATION:
            rows.append(_printed_row(cfg, key, qty, first[key]))
    for key, (name, category, eur, note) in BOUGHT.items():
        if count[key]:
            rows.append(_row(category, key, name, count[key], eur, note=note) | ({"print_g": V2_PRINT_G[key]} if key in V2_PRINT_G else {}))
            if key in V2_PRINT_G:
                rows[-1].update(qty=1, order=1, unit="set", total_eur=eur, order_eur=eur)  # many solids, one set of prints
    rows += [_row(category, key, name, qty, eur, unit, note=note) for key, (name, category, eur, qty, unit, note, _) in EXTRA.items()]
    if lost := set(count) - {r["id"] for r in rows}:
        raise ValueError(f"modelled, but without a row: {sorted(lost)}")
    rows.sort(key=lambda r: (CATEGORIES.index(r["category"]), -r["total_m"] / r["qty"] if "total_m" in r else 0))

    def total(key, some=rows):
        return round(sum(r[key] for r in some), 2)

    small = [r for r in rows if r["category"] == FASTENERS or r["id"] in SPARED]
    return {"short": f"{cfg.levels} levels · {cfg.bin_count} bins", "rows": rows, "packs": packs(rows), "totals": {
        "eur": total("total_eur"), "order_eur": total("order_eur"),
        "eur_by_category": {c: total("total_eur", [r for r in rows if r["category"] == c]) for c in CATEGORIES},
        "extrusion_m": round(sum(r.get("total_m", 0) for r in rows), 3),
        "birch_beds": sum(r.get("beds", 0) for r in rows), "birch_net_m2": round(sum(r["net_m2"] for r in rows if "thickness_mm" in r), 3),
        "bin_blanks": sum(r["qty"] for r in rows if r["category"] == BINS),
        "printed_g": {p: round(sum(r["grams_each"] * r["qty"] for r in rows if r.get("filament") == p)) for p in EUR_FILAMENT_PER_KG},
        "v2_print_g": sum(r.get("print_g", 0) for r in rows),
        "fasteners": sum(r["qty"] for r in rows if STOCK_CODE.fullmatch(r["id"]) and r["category"] == FASTENERS),
        "small_hardware": {"used": sum(r["qty"] for r in small), "order": sum(r["order"] for r in small)}}}


def packs(rows: list[dict]) -> dict:
    """The same order bought in packs and kits, and what else could be saved. The rows stay as they are."""
    lines, open_ = [], {r["id"]: r["order_eur"] for r in rows}  # what each row still costs
    for name, ids, eur, covers, note in PACKS:
        found = [r for r in rows if re.fullmatch(ids, r["id"])]
        n = ceil(sum(r["qty"] for r in found) / covers) if covers else 1
        single = round(sum(r["order_eur"] for r in found), 2)
        lines.append({"name": f"{n} × {name}", "eur": round(n * eur, 2), "instead_of_eur": single, "rows": [r["id"] for r in found], "used": n * eur < single, "note": note})
        if lines[-1]["used"]:
            open_.update(dict.fromkeys(lines[-1]["rows"], 0.0) | {found[0]["id"]: n * eur})
    order, pack = round(sum(r["order_eur"] for r in rows), 2), round(sum(open_.values()), 2)
    cuts = [{"name": name, "saves_eur": round(sum(v for k, v in open_.items() if re.fullmatch(ids, k)), 2), "rows": [k for k in open_ if re.fullmatch(ids, k)],
             "adult_only": adult, "note": note} for name, ids, adult, note in FURTHER]
    further = round(pack - sum(c["saves_eur"] for c in cuts if not c["adult_only"]), 2)
    return {"order_eur": order, "pack_eur": pack, "further_eur": further,
            "adult_prototype_eur": round(further - sum(c["saves_eur"] for c in cuts if c["adult_only"]), 2), "lines": lines, "further": cuts}


# Both machines ------------------------------------------------------------------------

def metrics(cfg: SorterConfig, sorter: Compound, bom: dict) -> dict[str, str]:
    """What tells the machines apart, by the label of its line in the comparison."""
    size, t = envelope(sorter).size, bom["totals"]
    litres = sum(payload(cfg, level).volume * n / 1e6 for level, n in enumerate(cfg.bin_counts, start=1))
    own = sum(t["printed_g"].values())
    return {"Bins, from the top level down": " + ".join(map(str, cfg.bin_counts)), "Width × depth × height, mm": " × ".join(f"{v:.0f}" for v in size),
            "Top of the feeder plate, mm": f"{cfg.feeder_plate_top:.0f}", "Lip of the mini helix, mm": f"{cfg.feeder_plate_top + lip(cfg).Z:.0f}",
            "All bins filled, L": f"{litres:.1f}", "Flaps with a fixed servo": f"{cfg.levels - 1}",
            "Our prints [E]": f"{own} g, {own / GRAMS_PER_HOUR:.0f} h", "V2 prints, C3 and C4 [E]": f"{t['v2_print_g']} g, {t['v2_print_g'] / GRAMS_PER_HOUR:.0f} h",
            "Birch beds of 400 × 300 × 6 mm": f"{t['birch_beds']}", "2020 extrusion, m": f"{t['extrusion_m']:.2f}",
            "Used, exact count [E]": f"{t['eur']:.0f} €", "Order, with spares [E]": f"{t['order_eur']:.0f} €", "Order in packs and kits [E]": f"{bom['packs']['pack_eur']:.0f} €"}


def full_bom(variants: dict[str, dict]) -> dict:
    """Both machines, and what the third level changes."""
    pair = [next(v for name, v in variants.items() if PRESETS[name].levels == n) for n in (2, 3)]
    low, high = ({r["id"]: r for r in v["rows"]} for v in pair)
    none = {"qty": 0}
    rows = [{"id": k, "name": (high.get(k) or low[k])["name"], "qty": n} for k in dict.fromkeys([*high, *low]) if (n := high.get(k, none)["qty"] - low.get(k, none)["qty"])]
    eur = [v["totals"]["order_eur"] for v in pair]
    return {"version": version("tinysorter-cad"), "estimate": ESTIMATE, "print_g_per_hour": GRAMS_PER_HOUR, "variants": variants,
            "delta": {"order_eur": round(eur[1] - eur[0], 2), "rows": rows}}


def page_data(name: str, ids: list[tuple[str, ...]] | None = None) -> tuple[dict, dict]:
    """The rows of one machine and its pictures."""
    cfg = PRESETS[name]
    sorter = build_sorter(cfg, 0.0)
    ids = ids or row_ids(cfg, sorter)
    bom = variant_bom(cfg, sorter, ids)
    return {**bom, "metrics": metrics(cfg, sorter, bom)}, visuals(cfg, sorter, bom["rows"], ids, NEAR)


def build_pages() -> dict[str, tuple[dict, dict]]:
    with ProcessPoolExecutor(max_workers=len(PRESETS), mp_context=multiprocessing.get_context("spawn")) as pool:
        return dict(zip(PRESETS, pool.map(page_data, PRESETS), strict=True))


def write_bom(pages: dict[str, tuple[dict, dict]], out: Path) -> list[Path]:
    """bom.json, and the interactive page, which needs nothing from outside. The pictures are in the page only."""
    out.mkdir(parents=True, exist_ok=True)
    data, pictures = (json.dumps(v, separators=(",", ":"), ensure_ascii=False) for v in (
        full_bom({name: bom for name, (bom, _) in pages.items()}), media({name: drawn for name, (_, drawn) in pages.items()})))
    (out / "bom.json").write_text(data, encoding="utf-8", newline="\n")
    marks = {f"/*{name}*/null": text.replace("</", "<\\/") for name, text in (("BOM", data), ("MEDIA", pictures))}
    return [out / "bom.json", export.write_page("bom.html", marks, out / "bom.html")]


def summary(pages: dict[str, tuple[dict, dict]]) -> str:
    """Totals of both machines, for the terminal."""
    lines = []
    for name, (v, _) in pages.items():
        t, k = v["totals"], v["packs"]
        lines += [f"{name}: used {t['eur']:.2f}, order {t['order_eur']:.2f}, packs and kits {k['pack_eur']:.2f}, after further cuts {k['further_eur']:.2f} EUR [E]",
                  f"  2020 extrusion  {t['extrusion_m']:.2f} m", f"  birch beds      {t['birch_beds']} of 6 mm",
                  f"  bin blanks      {t['bin_blanks']}", f"  printed         {t['printed_g']['PLA']} g PLA, {t['printed_g']['PETG']} g PETG, and {t['v2_print_g']} g of V2 parts",
                  f"  small hardware  {t['small_hardware']['used']} used, {t['small_hardware']['order']} to order"]
    return "\n".join(lines)
