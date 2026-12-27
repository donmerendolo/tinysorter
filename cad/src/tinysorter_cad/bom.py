"""Bill of materials, counted on the assembly itself.

Every solid of `build_sorter` has to end up in exactly one row. A part that nobody has classified
stops the build, so the list cannot fall behind the model. Only prices, and what the CAD does not
model at all (wires, guard, glue, tape), are written by hand here.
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

from .analysis import channel_travel, hopper_litres, loading_height
from .assembly import build_sorter, electronics_alone, sub
from .core import MATERIALS, MODULES, STOCK_CODE, Piece, is_module, is_reference, leaves, own_pieces, pieces
from .electronics import electronics_sheets, sheet_of
from .export import laser_sheets
from .feeder import feeder_sheets, tilted_frame
from .params import ELECTRONICS_CONFIGS, FEEDERS, PRESETS, SorterConfig
from .thumbs import media, visuals

CATEGORIES = ("2020 extrusion", "Sawn boards", "Laser-cut sheets", "Printed parts", "Fasteners",
              "Motion, bearings and sensors", "Feeder drive and hardware", "V2 channels", "Electronics",
              "Consumables")
EXTRUSION, SAWN, LASER, PRINTED, FASTENERS, MOTION, FEEDER, V2, ELECTRONICS, CONSUMABLES = CATEGORIES
TITLES = {"c1_c4": "V2 bulk feeder C1, then C2–C4 on V2's own legs",
          "stave_helical": "Short lift-off cartridge of birch staves with a removable cap, then V2 C2–C4 on birch stands"}
TOOLS = ("hub_assembly_gauge", "table_sieve", "drill_template", "calibration")
GRAMS_PER_HOUR = 14.0  # net, preparation and slow outer walls included: an assumption
BED_MM = 235.0
SHARED = ("feeder_stands", "feeder_subplate", "table_sieve")

# Judgements, not measurements: nothing of this has been built. (pros, cons, jam risk, iteration)
VERDICTS = {
    "c1_c4": ("Proven in V2; largest hopper; no new design.",
              "About 1.5 kg of extra prints, eight pieces over a 235 mm bed, and the highest loading point.",
              "Low to medium: known behaviour, pieces can bridge over the rotor",
              "Slow: a new hopper is 60 hours of printing"),
    "stave_helical": ("Filled on a table and set down at 0.83 m; all flat birch, nothing bent, glued or printed in the cartridge; four screws open "
                      "the whole closed end, so jams and test loads come out backwards.",
                      "Many small parts and M3 nuts; opaque, so the load shows only at the mouth.",
                      "Low to medium: no slit is wider than 1.5 mm and each baffle steps down 1.5 mm at the wall, but at its crest "
                      "the next one stands 4.6 mm higher, which may turn a flat piece over",
                      "Fast: slope and depth of the baffles are flat 3 mm birch, reached from either end once the cap is off"),
}
C1_PLYWOOD_HOPPER = (
    "Option for C1, not modelled: an eight-sided 3 mm birch hopper of the same 8.5 L instead of the printed bulk cap "
    "saves about 0.87 kg and 62 h of printing, and one part over 235 mm. It adds about four 400 × 300 mm beds and "
    "20 M3 screws with nuts: about 4 € less in all [E]. The loading height stays 1.23 m.")
ESTIMATE = ("All prices are rough estimates [E] in EUR, VAT included, for generic parts from EU and global shops in "
            "the quantities used. Whole packs, shipping, tools and the laser service are not included.")

# Prices: every one is an estimate [E] ------------------------------------------------

EUR_2020_PER_M = 4.9
EUR_FASTENER = {"cap": (0.05, 0.10, 0.35), "csk": (0.05, 0.10), "button": (0.05, 0.09), "grub": (0.04, 0.08),
                "nut": (0.02, 0.04, 0.10), "locknut": (0.04, 0.08), "tnut": (0.08, 0.12), "washer": (0.01, 0.02, 0.05), "penny": (0.02, 0.04)}  # up to M3, M5, M8
EUR_BOARD_PER_M2 = {6: 18.0, 9: 13.0, 12: 17.0}  # by thickness, with offcuts
EUR_NEST = {3: 1.2, 6: 2.0}  # birch, 400 x 300 mm by thickness, cutting not included
EUR_OFFCUT = 0.5  # a calibration coupon, up to 100 x 100 mm
EUR_FILAMENT_PER_KG = {"PLA": 12.0, "PETG": 14.0}

# Small hardware is ordered with a fifth to spare, in the next pack that shops sell
PACK_SIZES, SPARE = (5, 10, 20, 25, 50, 100), 1.2
SPARED = {"flanged_bushing", "bearing_608", "axle_shim", "pcb_standoff"}  # and all fasteners

HEAT = "motor heat or clamp load: PETG, ABS or ASA, not PLA"
PETG = {  # printed parts that must not creep, and why
    "motor_bracket": HEAT, "tensioner_slide": HEAT, "cable_clip_2020": "its legs snap into the slot, and its arms bend a little as wires go in", "bearing_housing": HEAT, "as5600_holder": HEAT,
    "top_collar": HEAT, "bottom_bearing_housing": "pull of the belt and clamp load", "bottom_collar": "carries the whole drum",
    "magnet_cap": f"{HEAT}. Its M3 grub screw and nut preferably of brass or nylon: steel beside the magnet bends the field that the encoder reads",
    "drive_wheel_188t": "belt and clamp load, and the journal of the bottom bearings; opaque, for the optical sensor",
    "flap_panel": "its thin D-shaped socket carries the torque of the servo and must not creep",
    "drive_pinion": "teeth and set screw: PETG, 100 % solid",
}
# How each print lies on the bed, in words: `PRINT_ORIENTATION` in analysis.py has the same as vectors, and
# a test measures that none of them needs support that way.
ON_THE_BED = {
    "motor_bracket": "upside down, motor plate on the bed", "tensioner_slide": "upside down, sliding face on the bed",
    "cable_clip_2020": "on its side, so that legs and arms flex along the layers",
    "bearing_housing": "as it hangs, slab on the bed", "as5600_holder": "upside down, flat top on the bed",
    "top_collar": "upright", "magnet_cap": "upside down, wide end up", "drive_wheel_188t": "flange with the flag on the bed",
    "bottom_bearing_housing": "as it stands, foot on the bed", "bottom_collar": "flat, either way up",
    "shaft_coupler": "upright, flange on the bed", "shaft_collar": "either way up", "hub_spacer": "standing on end",
    "chute_flange_left": "on end, its L on the bed", "chute_flange_right": "on end, its L on the bed",
    "chute_bracket": "on the face that lies on the chute wall", "flap_panel": "standing on its free edge, with a brim",
    "servo_standoff": "standing on end",
    "drive_pinion": "teeth on the bed, hub up",
}

# What is bought whole: kind of the solid or of the module -> (row, category, EUR, note)
BOUGHT = {
    "corner_bracket": ("2020 corner bracket, 25 mm legs", FASTENERS, 0.45, "aluminium, for slot 6"),
    "pcb_standoff": ("Nylon standoff M3, 8 mm", FASTENERS, 0.08, "clear bore: an M3 × 20 screw goes through plate, standoff and board"),
    "cable_tie_saddle": ("Nylon zip-tie saddle, screw mount, 15 × 10 × 7 mm", FASTENERS, 0.08,
                         "each with one M3 × 16 screw through the feeder plate: four under it, countersunk from above, for the encoder and the servo converter, and four on top, "
                         "socket heads from below, on the way of the feeder wires to the wire slot"),
    "caster": ("Swivel caster Ø40 mm, PU, total lock", MOTION, 3.0,
                     "56 mm high, 42 × 42 mm plate, holes 32 × 32 mm; the pedal locks wheel and swivel. For a tabletop build, bolt a "
                     "10 mm rubber foot to the middle hole of the same corner plates instead: the machine is then 46 mm lower"),
    "drum_nema17": ("NEMA 17 stepper, 0.4 N·m", MOTION, 9.0, "24 mm shaft Ø5; turns the drum. The same motor as in the feeder. Take a 1.5 m lead: 1 m does not reach the controller box"),
    "roller_nema17": ("NEMA 17 stepper, 0.4 N·m", FEEDER, 9.0, "24 mm shaft Ø5; turns the cartridge through the printed pinion"),
    "gt2_belt": ("Closed belt 960-2GT-10", MOTION, 7.0, "480 teeth, 10 mm wide; 950-2GT-10 also fits"),
    "pulley_20t": ("GT2 pulley 20T, 10 mm belt, Ø5 bore", MOTION, 2.5, "with its own set screws"),
    "bearing_6807": ("Radial bearing 6807-2RS, 35 × 47 × 7 mm", MOTION, 5.0, "one at the head of the shaft, one in the drive wheel beside the belt; neither carries weight"),
    "bearing_51107": ("Thrust ball bearing 51107, 35 × 52 × 12 mm", MOTION, 3.5,
                      "carries the whole drum, rated 20 kN. The race with the Ø35 bore goes on top, the one with Ø37 on the base board; grease it"),
    "as5600_module": ("AS5600 magnetic encoder board, 23 × 23 mm", MOTION, 2.5, ""),
    "encoder_magnet": ("Magnet Ø8 × 2.5 mm, diametrically magnetised", MOTION, 1.0, "not an axial one"),
    "index_sensor": ("Slotted optical sensor, 4 mm slot, with ears", MOTION, 1.5, ""),
    "servo": ("Servo MG995", MOTION, 4.5, "metal gears"),
    "servo_horn": ("Servo horn, pin at 16 mm", MOTION, 1.0, "aluminium, 25T, drilled Ø3. Its M3 × 8 centre screw comes in the bag of the servo"),
    "crank_arm": ("Crank arm for Ø3 rod, pin at 16 mm", MOTION, 1.5, "aluminium, tapped M3, sold with its M3 × 3 grub screw"),
    "pushrod": ("RC pushrod, 45 mm between eyes", MOTION, 1.5, "Ø3 eyes, for the 16 mm levers"),
    "rod_collar": ("Shaft collar 3 × 9 × 5 mm", MOTION, 0.6, "sold with its M3 × 3 grub screw; keeps the dowel pin from moving in, and pulls it out"),
    "pivot_shaft": ("Stainless D-shaft Ø3 × 40 mm, flat over its full length", MOTION, 0.6, "2.5 mm over the flat, as sold: nothing to cut or file. Servo side of a flap"),
    "pivot_pin": ("Stainless dowel pin Ø3 × 20 mm", MOTION, 0.15, "free side of a flap, a light press fit in the print"),
    "flanged_bushing": ("Flanged bushing 3 × 7 mm, or 683ZZ bearing", MOTION, 0.5, ""),
    "bearing_608": ("Bearing 608, 8 × 22 × 7 mm", FEEDER, 0.6, "three pressed into birch rollers, two bare behind the cap for the thrust"),
    "axle_shim": ("Shim ring 8 × 12 × 1 mm", FEEDER, 0.1, "touches only the inner ring of the bearing"),
    "friction_tire": ("Rubber ring 42 × 50 × 8 mm", FEEDER, 0.8, "stretched on its birch core"),
}
MAGNETIC = "in magnet_cap preferably brass or nylon, not magnetic: steel beside the encoder magnet adds angular error"
FASTENER_NOTES = {"m3_grub_8": f"One in drive_pinion, of steel. The one {MAGNETIC}", "m3_nut": f"The one {MAGNETIC}. So too the two on the AS5600 board",
                  "m3_csk_10": "The two on the AS5600 board preferably brass or nylon as well",
                  "m8_cap_40": "one length for all five axles; on the rear idlers it stands 14 mm out of its nut, in free air",
                  "m5_penny": "over the Ø9.5 holes of the base board, in which the bottom bearing housing finds its centre"}
BOARDS = ("feeder_plate", "base_board")
# Electronic units, by row: (name, EUR, note). `core.MODULES` says which module is in which row
UNITS = {
    "e_board": ("5-axis stepper control board", 18.0, "SKR 3, MKS TinyBee or Gen-L class: up to 110 × 85 mm with M3 holes 102 × 76 mm apart. Buy it first, and measure its holes and its USB, SD and terminal edges before "
                "you cut electronics_plate_6mm.dxf. These boards need custom firmware: only the SKR Pico runs that of Sorter V2 as it is. Most have servo PWM pins, which can make the PCA9685 optional"),
    "e_skr_pico": ("BTT SKR Pico, 4 axes, TMC2209 on board", 30.0, "56 × 85 mm. Two of them inherit the RP2040 firmware of Sorter V2 directly, for steppers and outputs. That firmware drives servos through a PCA9685 on I²C: "
                   "add one for 3 €, or change it to use the servo pins of the board"),
    "e_tmc2209": ("TMC2209 stepper driver", 2.5, "one per motor"),
    "e_pca9685": ("PCA9685 servo board", 3.0, "for {servos} servos. Optional once your final board is chosen, if it has two free servo PWM pins"),
    "e_opi5": ("Orange Pi 5, 8 GB", 195.0, "100 × 62 mm, M3 holes 94 × 56 mm apart; add a memory card"),
    "e_minipc": ("Mini-PC, N100 or NUC class", 240.0, "115 × 115 × 42 mm; its VESA plate, M4 screws and power brick come with it"),
    "e_psu": ("Certified 24 V 120 W external power supply", 30.0, "do not save here. Mean Well GST120A24 class, 167 × 67 × 35 mm, with an IEC C14 inlet"),
    "e_buck": ("24 V to 5 V converter, 5 A", 3.5, "logic and an Orange Pi 5, up to 4 A of it; no servo hangs on it. Up to 62 × 36 mm"),
    "e_buck_servo": ("24 V to 6 V converter, 5 A (servos)", 3.5,
                     "for {servos} servos alone, so that their peaks never reach the logic. On the chute post, up to 62 × 36 mm; set it to 6 V before you connect a servo"),
    "e_fan": ("Axial fan 40 × 40 × 10 mm, 24 V", 2.5, "under the lid of the controller box, blowing on the stepper drivers; straight from the 24 V supply. Leave its lead 150 mm of slack, so that the lid can be laid aside"),
    "e_switch_fuse": ("24 V rocker switch KCD1, and inline 2 A fuse", 4.0,
                      "The master switch, in the +24 V lead between DIN adapter and lever connectors, in a cutout of 19.2 × 13 mm beside the panel USB port. Take one rated 6 A or more at 24 V DC. Its clips are "
                      "made for thin panels: in 6 mm birch add a drop of hot glue from behind. The fuse holder (blade or 5 × 20 mm, 2 A slow-blow, not modelled) feeds the accessories alone: fan and both converters. "
                      "Pull the mains plug before you work on the wires"),
    "e_usb": ("USB 2.0 hub, 4 ports, with 5 V input, and cables", 11.0,
              "Feed its 5 V input from the 24 to 5 V converter right above it, so that three cameras and the controller never pull the port of the host down; take one that does not feed back into the host. "
              "Set the cameras to MJPEG, not YUYV: only then do three share the bandwidth of USB 2.0. Up to 95 × 42 mm. Its lead goes to the back of the panel port with a laptop, and straight to an Orange Pi 5 or a mini-PC. Camera leads of 1.5 to 2.0 m, down through the wire slot"),
    "e_usb_panel": ("Panel-mount D-type USB coupler, USB-B recommended", 4.0,
                    "Standard Neutrik D-type cutout (Ø24 mm, 2 × M3 at 19 × 24 mm). Take USB-B outside: square, sturdy, within the USB standard and only one way round; inside, USB-A female if your hub "
                    "has a fixed USB-A lead. Many passive USB-C female-to-female couplers connect in one orientation only: turned by 180° the plug fits and nothing works. "
                    "USB-C, RJ45 Ethernet and HDMI couplers fit the same cutout."),
}
HEADS = {"cap": "socket head", "csk": "countersunk", "button": "button head", "grub": "grub screw",
         "nut": "hexagon nut", "locknut": "locknut, nylon ring", "tnut": "T-nut for 2020 slot",
         "washer": "flat washer, DIN 125", "penny": "wide washer, DIN 9021"}


def order_quantity(used: int) -> int:
    """A fifth more than is used, rounded up to a pack of `PACK_SIZES`; over 100, to whole packs of 50."""
    need = ceil(used * SPARE - 1e-9)
    return next((n for n in PACK_SIZES if n >= need), 50 * ceil(need / 50))


def _row(category: str, key: str, name: str, qty: float, eur: float, unit: str = "pcs", spec: str = "",
         note: str = "", **more) -> dict:
    order = order_quantity(qty) if category == FASTENERS or key in SPARED else qty
    return {"id": key, "category": category, "name": name, "spec": spec, "qty": qty, "order": order, "unit": unit,
            "unit_eur": round(eur, 3), "total_eur": round(eur * qty, 2), "order_eur": round(eur * order, 2), "note": note, **more}


def _size(solid, cfg: SorterConfig) -> list[float]:
    """Smallest box round a part, longest side first: along its own axes, along the tilted tube, or
    along its largest flat face and the longest straight edge of that face."""
    flat = max(solid.faces().filter_by(GeomType.PLANE), key=lambda f: f.area)
    lines = flat.edges().filter_by(GeomType.LINE)
    along = max(lines, key=lambda e: e.length).tangent_at(0) if lines else None
    frames = Plane.XY, tilted_frame(cfg), Plane(flat.center(), x_dir=along, z_dir=flat.normal_at())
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
    """Every modelled screw, nut and washer by its code, T-nuts apart from their screws."""
    return Counter(code for s in parts for code in s.stock if not code.startswith("2020_"))


def sheet_quantities(cfg: SorterConfig, sorter: Compound, sheets: dict) -> dict[str, int]:
    """How often each DXF has to be cut for this machine. Gauge, sieve, drill template and calibration coupons are tools: once."""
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
            "caster_plates_6mm": 1, "electronics_plate_6mm": 1, **dict.fromkeys(electronics_sheets(cfg), 1),
            "bottom_deck_locators_3mm": shared("bottom_deck_locators_3mm", "locator_inner"),
            "deck_ribs_6mm": shared("deck_ribs_6mm", "deck_rib"), "bottom_deck_6mm": kinds["bottom_deck"],
            "hub_rings_3mm": kinds["hub_ledge"], **dict.fromkeys(feeder_sheets(cfg), 1),
            "calibration_3mm": 1, "calibration_6mm": 1}


def _paths(node: Compound, path: str = "") -> Iterable[str]:
    """Where each of `pieces(node)` is in the tree."""
    path = f"{path}/{node.label}"
    if not node.children or is_module(node):
        yield path
        return
    for c in node.children:
        yield from _paths(c, path)


# Panels of bins and mouths have the same names in two files, so their place tells which
PLACES = ((r"/bin_L\d", "bin_45deg_3mm"), (r"/bin_B_", "bin_{}deg_bottom_3mm"), (r"/hood_1/", "hood_top_3mm"),
          (r"/hood_\d+/", "hood_3mm"))


def own_row(piece: Piece) -> tuple[str, ...]:
    """The rows of a piece that is known by its codes or its name alone, boards of the electronics included. A reference silhouette has none."""
    if piece.kind in MODULES:
        return (MODULES[piece.kind],)
    s, = piece.solids
    if s.stock or is_reference(s):
        return tuple(s.stock)
    kind = re.sub(r"^servo_\d+$", "servo", s.kind)
    if not (row := sheet_of(kind)) and kind not in BOUGHT and kind not in BOARDS and not s.mat.startswith("print"):
        raise ValueError(f"not in the bill of materials: {kind}")
    return (row or kind,)


def row_ids(cfg: SorterConfig, sorter: Compound) -> list[tuple[str, ...]]:
    """The rows that each of `pieces(sorter)` belongs to, in the same order. A T-slot screw is in two,
    as is a camera ring of V2. Used by the pictures and by the viewer; the quantities are counted apart
    from this, and a test compares them."""
    parts, sheets = list(pieces(sorter)), laser_sheets(cfg)
    cut = sheet_quantities(cfg, sorter, sheets)
    # Boards of one name on several sheets differ in area or are interchangeable: matched by size
    slots, boards = defaultdict(list), defaultdict(list)
    for name, faces in sheets.items():
        for f in faces:
            slots[f.label] += [(f.area, name)] * cut[name]
    out: list[tuple[str, ...]] = []
    for i, (piece, path) in enumerate(zip(parts, _paths(sorter), strict=True)):
        kind, v2 = piece.kind, re.fullmatch(r"(C\d)_(\w+)", piece.kind)
        if v2 and kind not in MODULES:
            channel, what = v2.groups()
            ids = (("v2_nema17",) if what == "nema17" else ("v2_c1_2020_legs",) if (channel, what) == ("C1", "leg")
                   else (f"v2_{channel.lower()}", *(("v2_leds",) if what == "camera_ring" else ())))
        elif kind in slots:
            place = next((name for pattern, name in PLACES if re.search(pattern, path)), None)
            ids = (place.format(cfg.bottom_bin_angle),) if place else ()
            if not place:
                boards[kind].append((piece.solids[0].volume, i))
        else:
            ids = own_row(piece)
        out.append(ids)
    for key, found in boards.items():
        for (_, i), (_, name) in zip(sorted(found), sorted(slots[key]), strict=True):
            out[i] = (name,)
    return out


def _sheet_mm(faces) -> list[float]:
    return sorted(tuple(Compound(children=list(faces)).bounding_box().size)[:2], reverse=True)


def _sheet_spec(faces, t: int) -> str:
    return f"{_by(_sheet_mm(faces))} mm, {len(faces)} part{"s" * (len(faces) > 1)}, {t} mm birch"


def _laser_rows(cfg: SorterConfig, sorter: Compound) -> tuple[list[dict], dict, set[str]]:
    sheets, rows = laser_sheets(cfg), []
    net, nests, larger = defaultdict(float), Counter(), Counter()
    for name, qty in sheet_quantities(cfg, sorter, sheets).items():
        faces, t = sheets[name], int(name[-3])
        size = _sheet_mm(faces)
        fits = size[0] <= 400 and size[1] <= 300
        area = sum(f.area for f in faces) / 1e6
        offcut = name.startswith("calibration")
        gross = ceil(size[0] / 100) * ceil(size[1] / 100) / 100 if offcut or not fits else 0.12
        net[t] += area * qty
        nests[t] += qty if fits and not offcut else 0
        larger[t] += 0 if fits else qty
        rows.append(_row(
            LASER, name, f"{name}.dxf", qty, EUR_OFFCUT if offcut else EUR_NEST[t] * gross / 0.12, "×",
            _sheet_spec(faces, t),
            ("a tool, not a part of the machine; " if name.startswith(TOOLS) else "")
            + ("cut it first, from the sheet and with the settings of the machine; " if offcut else "")
            + ("fits 400 × 300 mm" if fits else "needs a larger bed, or a router"),
            file=f"{name}.dxf", sheet_mm=[round(v, 1) for v in size], thickness_mm=t, fits_400x300=fits,
            net_m2=round(area * qty, 4), gross_m2=round(gross * qty, 4)))
    gross = {t: round(sum(r["gross_m2"] for r in rows if r["thickness_mm"] == t), 3) for t in (3, 6)}
    # A 1220 x 2440 mm sheet gives 24 nests of 400 x 300 mm, or 8 blanks of 600 x 600 mm. The deck is
    # the only larger one of 6 mm; the walls of a 3+1 chute take a 600 x 400 mm sheet of their own.
    totals = {"net_m2": {str(t): round(net[t], 3) for t in (3, 6)},
              "gross_m2": {str(t): gross[t] for t in (3, 6)},
              "beds_400x300": {str(t): nests[t] for t in (3, 6)},
              "sheets_600x400": {"3": ceil(nests[3] / 2) + larger[3], "6": ceil(nests[6] / 2)},
              "deck_blanks_600x600": larger[6],
              "sheets_1220x2440": {str(t): ceil(nests[t] / 24 + larger[t] / 8) for t in (3, 6)}}
    return rows, totals, {f.label for faces in sheets.values() for f in faces}


def module_count(kinds: Counter, row: str) -> int:
    return sum(kinds[k] for k, r in MODULES.items() if r == row)


def _electronics(kinds: Counter) -> list[dict]:
    """Counted on the model, and after them what it does not contain."""
    servos = sum(n for k, n in kinds.items() if re.fullmatch(r"servo_\d+", k))
    rows = [_row(ELECTRONICS, key, name, qty, eur, note=note.format(servos=servos)) for key, (name, eur, note) in UNITS.items()
            if (qty := module_count(kinds, key))]
    items = (
        ("mains", "Mains lead, 90° right-angle IEC C13", 1, 3.0,
         "right-angle plug for the inlet of the power supply: it is within 31 mm of the end of the supply, so the lead runs down inside the frame"),
        ("din4_adapter", "Power DIN 4-pin female to screw terminals", 1, 3.0,
         "KPPX-4P / R7B, for the plug of the GST120A24: the certified supply and its lead stay whole. Check the two pins of +24 V and the two of GND with a meter first"),
        ("wago_24v", "Lever connectors, 5-way, WAGO 221-415", 4, 1.0,
         "two bridged for +24 V and two for GND, so 8 free ports on either rail: adapter, mainboard, fan, 5 V converter, servo converter, and spares for the interlock. On the + side the 2 A fuse is the bridge: "
         "switch and mainboard before it, fan and converters after it. Never the LED rings: they go to a PWM output of the mainboard"),
        ("wire", "Wire, ferrules, connectors and sleeves", 1, 14.0,
         "16–18 AWG for 24 V to the mainboard, with bootlace ferrules (punteras) on every strand in a 24 V or 5 V screw terminal; a kit of JST-XH and Dupont connectors, and heat-shrink. "
         "18 AWG USB-C power pigtail for an Orange Pi 5. The leads on an OV9732 are only 30–50 cm: order it with 2 m. Motor leads of 1.5 m for C4, drum and C1; if a NEMA 17 only buzzes, swap its two middle wires, "
         "with the power off. 0.48 m to the AS5600: SDA and SCL each twisted with GND. Feed it from the logic voltage of your board: 5 V on I²C kills 3.3 V pins. Many modules have 10 kΩ pull-ups: "
         "look before you add 2.2 kΩ. 24 V and PWM to the servo converter run under the feeder plate, at most 1.35 m"),
        ("guard", "Clear guard with interlock switch", 1, 18.0, "before anybody else uses the machine"),
    )
    return rows + [_row(ELECTRONICS, f"e_{key}", name, qty, eur, note=note) for key, name, qty, eur, note in items]


def _v2_rows(kinds: Counter) -> list[dict]:
    """V2 channels are space envelopes here, so their prints are listed as sets, not measured."""
    channels = sorted(k[:2] for k in kinds if k.endswith("_stator"))
    big = {"stator": 1, "layout guide": 1}
    details = {  # EUR, kg printed, contents, note, pieces over 235 mm
        "C1": (18.0, 1.5, "stator, rotor, bulk cap (~0.9 kg), layout guide, 3 dovetail adapters; ~1.5 kg total, no camera",
               "stator (240 mm), layout guide (249 × 233 mm; 240 mm at 45°) and bulk cap (247 × 247 × 244 mm) exceed a 235 × 235 mm bed", big | {"bulk cap": 1}),
        "C2": (9.0, 0.7, "stator, rotor, layout guide, 3 printed legs (148 mm), 3 adapters, camera lamp; ~0.7 kg",
               "stator (240 mm) and layout guide (249 × 233 mm; 240 mm at 45°) exceed a 235 × 235 mm bed", big),
        "C3": (8.0, 0.6, "stator, rotor, layout guide, 3 printed legs (68 mm), 3 adapters, camera lamp; ~0.6 kg",
               "stator (240 mm) and layout guide (249 × 233 mm; 240 mm at 45°) exceed a 235 × 235 mm bed", big),
        "C4": (7.0, 0.5, "stator, finned rotor + cap, camera lamp; ~0.5 kg, sits flat on plate (no stand)",
               "stator (240 mm) is 5 mm too wide for a 235 × 235 mm bed", {"stator": 1}),
    }
    if "C2_adapter" in kinds:  # on birch stands: no layout guide, no printed legs
        for c, eur, kg in (("C2", 7.5, 0.55), ("C3", 7.0, 0.5)):
            details[c] = (eur, kg, f"stator, rotor, 3 dovetail adapters (41 × 41 mm), camera lamp; ~{kg} kg, on a birch stand",
                          "stator (240 mm) is 5 mm too wide for a 235 × 235 mm bed", {"stator": 1})
    rows = []
    for c in channels:
        eur, kg, spec, note, over = details[c]
        rows.append(_row(V2, f"v2_{c.lower()}", f"Channel {c}, printed set", 1, eur, "set", spec, note,
                         print_g=round(kg * 1000), over_235={f"V2 {k}": n for k, n in over.items()}))
    if "C1" in channels:
        rows.append(_row(V2, "v2_c1_2020_legs", "C1 support legs: 2020 extrusion, 228 mm", 3,
                         0.228 * EUR_2020_PER_M, spec="ext-2020-c1 (0.68 m total)",
                         note="V2 C1 stand uses commercial 2020 legs; optional M5×16 + T-nut pinning"))
    motors = sum(n for k, n in kinds.items() if re.fullmatch(r"C\d_nema17", k))
    rings = sum(n for k, n in kinds.items() if k.endswith("_camera_ring"))
    return rows + [
        _row(V2, "v2_nema17", "NEMA 17 stepper", motors, 9.0, note="one per channel; 1.5 m leads for C4 and C1, 1 m does for the others"),
        _row(V2, "v2_bearings", "Channel bearings and small hardware", len(channels), 3.0, "set",
             note="see the V2 bill of materials for the exact parts"),
        _row(V2, "v2_camera", "USB camera module", module_count(kinds, "v2_camera"), 8.5, note="OV9732 class, 38 × 38 mm; C2, C3 and C4. USB leads of 1.5 to 2.0 m"),
        _row(V2, "v2_leds", "24 V LED ring", rings, 2.5, note="cut from a strip. Wire all three to a PWM MOSFET output of the mainboard (HB, HE0 or FAN), "
             "to dim and switch them by software. Never straight to the 24 V connectors: always at full power they soften PLA and blind the cameras")]


def _hardware_rows(parts: list, kinds: Counter) -> list[dict]:
    """Screws, nuts and washers, and everything in `BOUGHT`."""
    rows = []
    for code, qty in sorted(fasteners(parts).items()):
        _, _, thread, kind, length = STOCK_CODE.fullmatch(code).groups()
        rows.append(_row(FASTENERS, code, f"{thread.upper()}{f' × {length}' if length else ''} {HEADS[kind]}", qty,
                         EUR_FASTENER[kind][{"m5": 1, "m8": 2}.get(thread, 0)], spec=code,
                         note=FASTENER_NOTES.get(code, "")))
    for kind, (name, category, eur, note) in BOUGHT.items():
        qty = sum(n for k, n in kinds.items() if k == kind or re.fullmatch(kind + r"_\d+", k) and kind == "servo")
        if qty:
            rows.append(_row(category, kind, name, qty, eur, note=note))
    return rows


def _kinds(node: Compound) -> Counter:
    """How many there are of every piece."""
    return Counter(p.kind for p in pieces(node) if not is_reference(p.solids[0]))


def variant_bom(cfg: SorterConfig) -> dict:
    """Rows and totals for one configuration."""
    sorter = build_sorter(cfg)
    parts = [s for s in leaves(sorter) if not is_reference(s)]
    kinds, sample = _kinds(sorter), {p.kind: p.solids[0] for p in own_pieces(sorter)}
    laser, laser_totals, laser_kinds = _laser_rows(cfg, sorter)
    rows = []

    cuts = Counter(float(code[5:]) for s in parts for code in s.stock if code.startswith("2020_"))
    for length, qty in sorted(cuts.items(), reverse=True):
        names = sorted({s.kind for s in parts if f"2020_{length:g}" in s.stock})
        rows.append(_row(EXTRUSION, f"2020_{length:g}", f"2020 extrusion, {length:g} mm", qty,
                         length / 1000 * EUR_2020_PER_M, spec=", ".join(names),
                         note="square cuts, nothing to drill or tap",
                         length_mm=length, total_m=round(length * qty / 1000, 3)))

    for kind in BOARDS:
        if kinds[kind]:
            size = _size(sample[kind], cfg)
            t = round(size[-1])
            rows.append(_row(SAWN, kind, kind, kinds[kind], size[0] * size[1] / 1e6 * EUR_BOARD_PER_M2[t],
                             spec=f"{_by(size)} mm plywood", note="sawn and drilled, not laser-cut", size_mm=size))
    rows += laser

    printed = sorted({s.kind for s in parts if s.mat in ("print", "print_flap")})
    for kind in printed:
        solid = sample[kind]
        grams = solid.volume * MATERIALS[solid.mat].density * 1e-6
        size, plastic = _size(solid, cfg), "PETG" if kind in PETG else "PLA"
        fits = size[0] <= BED_MM
        rows.append(_row(PRINTED, kind, kind, kinds[kind], grams / 1000 * EUR_FILAMENT_PER_KG[plastic],
                         spec=f"{grams:.0f} g, {_by(size)} mm, {plastic}{'/ABS/ASA' if plastic == 'PETG' else ''}",
                         note=f"No support: {ON_THE_BED[kind]}" + (f". {PETG[kind]}" if kind in PETG else ""), grams_each=round(grams, 1),
                         size_mm=size, fits_235x235=fits, filament=plastic))

    rows += _hardware_rows(parts, kinds)
    bought = {re.sub(r"_\d+$", "", k) if k.startswith("servo_") else k for k in kinds}
    v2 = {k for k in kinds if re.match(r"C\d_", k)}
    counted = {s.kind for s in parts if s.stock} | set(BOARDS) | laser_kinds | set(printed) | set(BOUGHT) | v2 | set(MODULES)
    if lost := bought - counted:
        raise ValueError(f"not in the bill of materials: {sorted(lost)}")
    rows += _v2_rows(kinds)
    rows += _electronics(kinds)
    rows += [_row(CONSUMABLES, "c_tape", "PTFE or UHMW-PE tape, 0.13–0.25 mm × 25 mm", 2, 1.5, "m",
                  note="inside of the chute sides and cheeks, next to the flaps"),
             _row(CONSUMABLES, "c_glue", "Wood glue", 1, 3.0,
                  note="tabs of the bins and mouths, deck ribs, locating rings, and the lip of the laptop shelf. None for the covers over the electronics"),
             _row(CONSUMABLES, "c_ties", "Nylon zip ties 2.5 × 100 mm (pack of 100)", 1, 2.0, "pack",
                  note="wires at the chute and in the saddles under and on the feeder plate, and the coil of the 24 V lead; power supply, USB hub and both converters; join two or three round the power supply, which stands on its cradle"),
             _row(CONSUMABLES, "c_threadlocker", "Medium blue threadlocker (Loctite 243-type)", 1, 3.0,
                  note="grub screws of pulley, pinion, cranks and collars, and the motor bolts. Not on nylon locknuts, and keep it off the prints"),
             _row(CONSUMABLES, "c_cyanoacrylate", "Cyanoacrylate adhesive (small tube)", 1, 2.0,
                  note="encoder magnet in its magnet_cap: turn the shaft and read the encoder before you glue it")]
    rows.sort(key=lambda r: CATEGORIES.index(r["category"]))

    in_category = {c: round(sum(r["total_eur"] for r in rows if r["category"] == c), 2) for c in CATEGORIES}
    grams = {p: round(sum(r["grams_each"] * r["qty"] for r in rows if r.get("filament") == p))
             for p in ("PLA", "PETG")}
    return {"title": TITLES[cfg.feeder], "short": FEEDERS[cfg.feeder], "bins": cfg.bin_count, "rows": rows,
            "metrics": _metrics(cfg, sorter, rows), "packs": packs(rows), "totals": {
        "eur": round(sum(in_category.values()), 2), "order_eur": round(sum(r["order_eur"] for r in rows), 2), "eur_by_category": {k: v for k, v in in_category.items() if v},
        "extrusion_m": round(sum(r["total_m"] for r in rows if "total_m" in r), 3), "laser": laser_totals,
        "sawn_m2": round(sum(r["size_mm"][0] * r["size_mm"][1] * r["qty"] / 1e6 for r in rows
                             if r["category"] == SAWN), 3),
        "printed_g": grams | {"all": sum(grams.values())}, "fasteners": sum(fasteners(parts).values()),
        "small_hardware": {k: sum(r[q] for r in rows if r["category"] == FASTENERS or r["id"] in SPARED) for k, q in (("used", "qty"), ("order", "order"))}}}


# Smart EU pack and kit buying [E]. Every line replaces rows of the list above, and is only counted if it is
# cheaper than they are for one machine: (name, ids of the rows, EUR or EUR per sheet of 24 beds, note)
POPLAR = r"(bin|hood|chute).*_3mm"
PACKS = (
    ("5 × NEMA 17, EU warehouse", r"(v2|roller|drum)_nema17", 20.0, "All five steppers of the machine: four in the feeder and one on the drum"),
    ("5-axis printer mainboard with 5 × TMC2209", r"e_board|e_tmc2209", 26.0,
     "SKR or MKS class, 24–28 €. Check that it has free PWM pins for the servos; the PCA9685 stays in the list until then"),
    ("3 × OV9732 USB camera with cables, and a hub with a 5 V input", r"v2_camera|e_usb", 26.0,
     "18–20 € for the cameras. V2 has a 4K IMX415 over C4, so an OV9732 there waits for physical test P5"),
    ("Poplar plywood 3 mm in full sheets of 1220 × 2440 mm", POPLAR, 12.0,
     "For bins, hoods and chute walls. Ask the shop to saw it to 400 × 300 mm. Measure the thickness before cutting the slots"),
    ("Birch plywood 3 mm in full sheets", r"(?!bin|hood|chute).*_3mm", 35.0,
     "For hub rings, locators, cartridge, covers and drill template. Pays from the second machine on"),
    ("Birch plywood 6 mm in full sheets", r".*_6mm", 55.0, "For deck, ribs, stands, sub-plate, yokes, hoops and laptop shelf. Pays from the third machine on"),
    ("2020 corner kit, 40 pcs (or 2 × 20): brackets, T-nuts and M5 × 8 screws, and 50 more T-nuts", r"corner_bracket|m5_tnut|m5_button_8", 23.0,
     "The frame takes 32, so 8 are spare, with two T-nuts and two screws each. Boards, drive, drum and casters take the other T-nuts"),
    ("M3 assortment of screws, nuts and washers", r"m3_(?!grub|locknut|penny).*", 9.0, "Check the lengths against the list, above all M3 × 16, × 20, × 30 and × 35"),
    ("10 × bearing 608", r"bearing_608", 3.0, "Only for several machines: one needs five"),
)
# Further cuts, each with what it costs otherwise: (name, EUR saved, adult-only prototype, note)
FURTHER = (
    ("Bins of 3 mm corrugated cardboard", 11.0, False, "Same DXF with wider slots; leaves one sheet of poplar. They wear out"),
    ("Optional advanced cut: 2020 corners screwed into tapped M5 bores, no brackets", 7.0, False,
     "Needs an M5 tap and drilled access holes; the list as it stands needs no tapping at all. The frame is then only as square as the saw cuts"),
    ("USB hub from the drawer", 5.0, False, "Only one with a 5 V input. The camera set brings its own cables"),
    ("No guard and interlock yet", 18.0, True, "Bench tests by an adult alone. NEVER leave the guard out in a classroom"),
)


def packs(rows: list[dict]) -> dict:
    """The same machine bought in packs and kits, and what else could be saved. The rows stay as they are."""
    lines = []
    for name, ids, eur, note in PACKS:
        found = [r for r in rows if re.fullmatch(ids, r["id"])]
        if not found:
            continue
        if "full sheets" in name:
            beds = sum(ceil(r["gross_m2"] / 0.12 - 0.01) for r in found)
            sheets = ceil(beds / 24)
            eur, name = eur * sheets, f"{sheets} × {name[0].lower()}{name[1:]}"
            note = f"{beds} beds of 400 × 300 mm, {24 * sheets - beds} to spare. {note}"
        single = round(sum(r["total_eur"] for r in found), 2)
        lines.append({"name": name, "eur": eur, "instead_of_eur": single, "rows": [r["id"] for r in found],
                      "used": eur < single, "note": note})
    pieces = round(sum(r["total_eur"] for r in rows), 2)
    pack = round(pieces - sum(x["instead_of_eur"] - x["eur"] for x in lines if x["used"]), 2)
    cuts = [dict(zip(("name", "saves_eur", "adult_only", "note"), f, strict=True)) for f in FURTHER]
    further = round(pack - sum(c["saves_eur"] for c in cuts if not c["adult_only"]), 2)
    return {"per_piece_eur": pieces, "pack_eur": pack, "further_eur": further,
            "adult_prototype_eur": round(further - sum(c["saves_eur"] for c in cuts if c["adult_only"]), 2),
            "lines": lines, "further": cuts}


def _metrics(cfg: SorterConfig, sorter: Compound, rows: list[dict]) -> dict:
    """What tells the feeders apart, apart from their price: see `comparison`."""
    own = sum(s.volume * MATERIALS[s.mat].density * 1e-6 for s in leaves(sub(sorter, "feeder")) if s.mat.startswith("print"))
    every = sum(r["grams_each"] * r["qty"] for r in rows if "grams_each" in r)
    v2, over = sum(r.get("print_g", 0) for r in rows), Counter()
    for r in rows:
        over.update(r.get("over_235", {}))
        if r.get("fits_235x235") is False:
            over[r["name"]] += r["qty"]
    beds, files = Counter(), feeder_sheets(cfg)
    for r in rows:
        if r["id"] in files:
            beds[f"{r['thickness_mm']} mm birch"] += r["qty"]
    return {"loading_mm": round(loading_height(sorter)), "litres": hopper_litres(cfg),
            "feeder_print_g": round(own), "feeder_print_h": round(own / GRAMS_PER_HOUR, 1),
            "machine_print_g": round(every - own), "machine_print_h": round((every - own) / GRAMS_PER_HOUR, 1),
            "v2_print_g": v2, "v2_print_h": round(v2 / GRAMS_PER_HOUR),
            "over_235mm": dict(over), "feeder_beds": dict(beds), "travel_deg": channel_travel(cfg)}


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


def comparison(variants: dict[str, dict]) -> list[dict]:
    """One entry per feeder. The price of the feeder is what its machine costs above the rows that all
    machines share, so C2, C3 and C4 themselves are not in it but the way they stand is."""
    costs = {name: {r["id"]: r["total_eur"] for r in v["rows"]} for name, v in variants.items()}
    shared = sum(min(c.get(k, 0) for c in costs.values()) for k in costs["c1_c4"])
    keys = "pros", "cons", "jam_risk", "iteration"
    return [{"id": name, "name": v["short"], "feeder_eur": round(v["totals"]["eur"] - shared, 2),
             "total_eur": v["totals"]["eur"], "pack_eur": v["packs"]["pack_eur"], **v["metrics"], **dict(zip(keys, VERDICTS[name], strict=True))}
            for name, v in variants.items()]


# Host, controller, drivers and servos, and what to know before choosing it
ELECTRONICS_NOTES = {
    "laptop_5axis": ("Your own laptop, open on a shelf over the feeder plate", "One 5-axis mainboard", "5 × plug-in TMC2209; servos on a PCA9685",
                     "The parts list counts this one. The mainboard needs custom firmware. Nothing to buy for the host and the easiest to debug, but the laptop has to stay with the machine. "
                     "Its shelf is bolted to the plate and carries the whole base, with a lip in front so that it cannot slide off."),
    "opi_5axis": ("Orange Pi 5 on the plate", "One 5-axis mainboard", "5 × plug-in TMC2209; servos on a PCA9685",
                  "Runs without a laptop, under a vented cover of its own. The 5 A converter feeds the host, up to 4 A, and the logic; the servos have their own of 6 V."),
    "minipc_5axis": ("N100 or NUC class mini-PC on VESA 100", "One 5-axis mainboard", "5 × plug-in TMC2209; servos on a PCA9685",
                     "The same x86 software as on a laptop. It brings its own power brick, which is not modelled: one more plug."),
    "opi_dual_pico": ("Orange Pi 5 on the plate", "2 × BTT SKR Pico on USB", "8 × TMC2209 on board, five in use; servos on the pins of the boards",
                      "The only choice that runs the RP2040 firmware of Sorter V2 as it is, but for the servos: that firmware wants a PCA9685 for them. Three spare axes, and two boards to keep in step. Cover and converters are those of the other Orange Pi."),
}


def electronics_eur(name: str) -> float:
    """Of everything in the bill of materials that belongs to one choice of electronics, screws and laser-cut sheets included."""
    parts = [s for s in leaves(electronics_alone(name)) if not is_reference(s)]
    kinds = _kinds(electronics_alone(name))
    sheets = sum(EUR_NEST[int(file[-3])] for file in electronics_sheets(SorterConfig(electronics=name)))  # one bed each
    return sheets + sum(r["total_eur"] for r in [*_hardware_rows(parts, kinds), *_electronics(kinds)])


def electronics_configs() -> list[dict]:
    """The choices for the same plate, and what each costs more than the one in the parts list."""
    eur = {name: electronics_eur(name) for name in ELECTRONICS_NOTES}
    sheets = {name: set(electronics_sheets(SorterConfig(electronics=name))) for name in ELECTRONICS_NOTES}
    shared = set.intersection(*sheets.values())
    return [{"id": name, "name": ELECTRONICS_CONFIGS[name], "delta_eur": round(eur[name] - eur[SorterConfig.electronics], 2),
             "sheets": sorted(sheets[name] - shared), **dict(zip(("host", "controller", "drivers", "note"), notes, strict=True))} for name, notes in ELECTRONICS_NOTES.items()]


def full_bom(boms: dict[str, dict]) -> dict:
    """Both machines, their comparison and the step to three upper levels, from `variant_bom` of every entry in CONFIGS."""
    variants = {name: boms[name] for name in PRESETS}
    return {"version": version("tinysorter-cad"), "baseline": "2+1", "estimate": ESTIMATE,
            "print_g_per_hour": GRAMS_PER_HOUR, "comparison": comparison(variants), "electronics_configs": electronics_configs(),
            "c1_plywood_hopper": C1_PLYWOOD_HOPPER, "variants": variants, "delta_3plus1": _delta(boms["c1_c4"], boms["3+1"])}


def page_data(name: str) -> tuple[dict, dict | None]:
    """The rows of one of CONFIGS and, for a preset, its pictures."""
    cfg = CONFIGS[name]
    bom = variant_bom(cfg)
    if name not in PRESETS:
        return bom, None
    sorter = build_sorter(cfg)
    return bom, visuals(cfg, sorter, bom["rows"], row_ids(cfg, sorter))


def build_pages() -> dict[str, tuple[dict, dict | None]]:
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        return dict(zip(CONFIGS, pool.map(page_data, CONFIGS), strict=True))


def write_bom(pages: dict[str, tuple[dict, dict | None]], out: Path) -> list[Path]:
    """bom.json, the interactive page and the landing page, all of them without outside resources, from
    `page_data` of every entry in CONFIGS. The pictures are in the page only."""
    boms = {name: bom for name, (bom, _) in pages.items()}
    pictures = media({name: pages[name][1] for name in PRESETS})
    out.mkdir(parents=True, exist_ok=True)
    bom, source = full_bom(boms), files("tinysorter_cad")
    (out / "bom.json").write_text(json.dumps(bom, indent=1, ensure_ascii=False), encoding="utf-8")
    page = source.joinpath("bom.html").read_text(encoding="utf-8")
    for name, value in (("BOM", bom), ("MEDIA", pictures)):
        data = json.dumps(value, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
        page = page.replace(f"/*{name}*/null", data)
    (out / "bom.html").write_text(page, encoding="utf-8")
    base, seen, items = bom["variants"]["c1_c4"], set(), []
    for name, v in bom["variants"].items():
        new = [r for r in v["rows"] if "file" in r and r["file"] not in seen]
        seen |= {r["file"] for r in new}
        parts = {"Drum, chute and bins, for every machine": new} if name == "c1_c4" else {
            "Stands, sub-plate and table sieve, for the stave helix": [r for r in new if r["id"].startswith(SHARED)],
            v["short"]: [r for r in new if not r["id"].startswith(SHARED)]}
        for title, rows in parts.items():
            if rows:
                items += [f"  <h3>{escape(title)}</h3>", "  <ul>", *(
                    f'    <li><a href="{escape(r["file"])}" download>{escape(r["file"])}</a>'
                    f'<span>{escape(r["spec"])} · cut {r["qty"]}×</span></li>' for r in rows), "  </ul>"]
    for name in ELECTRONICS_CONFIGS:  # of the choices that the parts lists do not count
        for file, faces in electronics_sheets(SorterConfig(electronics=name)).items():
            if f"{file}.dxf" not in seen:
                seen.add(f"{file}.dxf")
                items += [f"  <h3>Only with electronics such as {escape(ELECTRONICS_CONFIGS[name])}</h3>", "  <ul>",
                          f'    <li><a href="{file}.dxf" download>{file}.dxf</a><span>{escape(_sheet_spec(faces, int(file[-3])))} · cut 1×</span></li>', "  </ul>"]
    page = source.joinpath("index.html").read_text(encoding="utf-8")
    for mark, text in (("VERSION", bom["version"]), ("BINS", str(base["bins"])), ("DXFS", "\n".join(items))):
        page = page.replace(f"<!--{mark}-->", text)
    (out / "index.html").write_text(page, encoding="utf-8")
    return [out / name for name in ("bom.json", "bom.html", "index.html")]


def summary(bom: dict) -> str:
    """Totals of every machine, for the terminal."""
    lines, feeder = [], {c["id"]: c["feeder_eur"] for c in bom["comparison"]}
    for name, v in bom["variants"].items():
        t, laser = v["totals"], v["totals"]["laser"]
        lines += [f"{name}: {t['eur']:.0f} EUR [E], {feeder[name]:.0f} of it for the feeder; with packs and kits {v['packs']['pack_eur']:.0f}, "
                  f"after further cuts {v['packs']['further_eur']:.0f}", f"  2020 extrusion  {t['extrusion_m']:.2f} m",
                  f"  birch, net      {laser['net_m2']['3']:.2f} m2 of 3 mm, {laser['net_m2']['6']:.2f} m2 of 6 mm",
                  f"  birch, gross    {laser['gross_m2']['3']:.2f} m2 of 3 mm, {laser['gross_m2']['6']:.2f} m2 of 6 mm",
                  f"  sawn boards     {t['sawn_m2']:.2f} m2",
                  f"  printed         {t['printed_g']['PLA']} g PLA, {t['printed_g']['PETG']} g PETG/ABS/ASA",
                  f"  small hardware  {t['small_hardware']['used']} used, {t['small_hardware']['order']} to order, which makes {t['order_eur']:.0f} EUR [E] in all"]
    return "\n".join([*lines, f"3+1: {bom['delta_3plus1']['eur']:+.0f} EUR [E]"])
