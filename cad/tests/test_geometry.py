"""Does the machine fit together, move, pass its pieces, and can it be made? Everything is measured on the solids of both presets."""

import json
import re
import shutil
import subprocess
from functools import lru_cache
from importlib.metadata import version
from importlib.resources import files
from math import hypot

import pytest
from build123d import Compound, GeomType, Location, Pos, Rot

from tinysorter_cad import analysis as an
from tinysorter_cad import bom, chute, export, feeder, mini_helical as mini
from tinysorter_cad.assembly import SUBASSEMBLIES, build_sorter, sub
from tinysorter_cad.bins import bin_centers, bin_pattern, bin_solid
from tinysorter_cad.channels import LAMP, channel_center, travel
from tinysorter_cad.core import PROFILE_2020, STOCK_CODE, box, leaves, pieces
from tinysorter_cad.drum import top_bearing_z
from tinysorter_cad.params import PRESETS, VIEW_ANGLES, SorterConfig

LOW, HIGH = PRESETS["desktop_2lvl"], PRESETS["desktop_3lvl"]
FLAPS = [(name, level) for name, cfg in PRESETS.items() for level in range(1, cfg.levels)]
LEVELS = [(name, level) for name, cfg in PRESETS.items() for level in range(1, cfg.levels + 1)]


@pytest.fixture(params=PRESETS)
def cfg(request) -> SorterConfig:
    return PRESETS[request.param]


@lru_cache(maxsize=None)
def solids(cfg, *names, angle=0.0, flap=None) -> list:
    """Of the named sub-assemblies, or of the whole machine. They are placed copies, which stay where they are when the machine is posed again."""
    sorter = build_sorter(cfg, angle, flap)
    return [s for name in names for s in leaves(sub(sorter, name))] if names else list(leaves(sorter))


@lru_cache(maxsize=None)
def prints(cfg) -> list:
    return an.printed(cfg, build_sorter(cfg, 0.0))


def of(some, *kinds) -> list:
    found = [s for s in some if s.kind.startswith(kinds)]
    assert found, kinds
    return found


# Fit ------------------------------------------------------------------------------

@pytest.mark.parametrize("half", ["drum", "rest"])
def test_no_two_parts_overlap(cfg, half):
    """The barrel is left out here: it turns, so everything around it is held against its sweep below."""
    drum, rest = solids(cfg, "drum"), [s for name in SUBASSEMBLIES if name != "drum" for s in solids(cfg, name) if s.kind != "helical_barrel"]
    assert (an.interferences(drum, rest) + an.self_interferences(drum) if half == "drum" else an.self_interferences(rest)) == []


def test_helix_gears_mesh():
    """The teeth mesh: far into each other in plan, and nowhere in each other."""
    for turn in (0, 33):  # of the barrel; the pinion turns the other way
        ring = Rot(0, 0, turn) * mini.gear(mini.TEETH, mini.BACKLASH)
        wheel = Pos(-mini.AXES, 0) * Rot(0, 0, -turn * mini.TEETH / mini.PINION) * mini.gear(mini.PINION, 0)
        assert sum(f.area for f in (ring.intersect(wheel) or [])) < 1e-3, turn
    assert mini.contact_ratio() > 1.4


def test_barrel_turns_free_on_three_bearings(cfg):
    where = Location((cfg.chute_x, 0, cfg.feeder_plate_top)) * mini.place(cfg) * mini.tube_frame(cfg).location
    sweep = [where * s for s in mini.barrel_sweep()]
    around = [s for s in solids(cfg, "feeder", "electronics", "frame", "shaft_and_drive") if s.kind != "helical_barrel"]
    pinion, bearings = of(around, "drive_pinion"), of(around, "bearing_608")
    others = [s for s in around if s.kind not in ("drive_pinion", "bearing_608")]
    assert an.interferences([where * s for s in mini.barrel_sweep(0.4)], others) == []
    bearing_set = an.StaticSet(bearings)
    assert len(bearings) == 3 and bearing_set.interferences(sweep) == []
    touch = [where * s for s in mini.barrel_sweep(0.1)]
    assert all(an.interferences(touch, [b]) for b in bearings)  # it lies on all of them (< 0.1 mm)
    channels = [s for s in others if s.kind.startswith(("C3", "C4"))]
    assert an.interferences([where * s for s in mini.barrel_sweep(4.0)], channels) == []
    assert an.is_valid(pinion[0])


@pytest.mark.parametrize("name,level", FLAPS)
def test_flap_swings_free(name, level):
    cfg = PRESETS[name]
    base_still = solids(cfg, "drum", "frame")
    node = sub(build_sorter(cfg, 0.0), "chute")
    chute.set_flaps(cfg, node, None)
    chute_box = node.bounding_box()
    near = (*[v - 20 for v in chute_box.min], *[v + 20 for v in chute_box.max])
    base_near = [s for s, b in an._boxes(base_still) if not an._apart(b, near)]
    still = []
    for c in node.children:
        for g in c.children if c.label == f"linkage_{level}" else [c]:
            if g.label not in (f"flap_{level}", "horn", "pushrod"):
                still.extend(leaves(g))
    static_all = an.StaticSet(base_near + still)
    for turn in (0, 13, 26, 39, chute.open_angle(cfg)):
        chute.set_flaps(cfg, node, level, turn)
        moving = []
        for c in node.children:
            if c.label == f"linkage_{level}":
                for g in c.children:
                    if g.label in (f"flap_{level}", "horn", "pushrod"):
                        moving.extend(leaves(g))
        assert static_all.interferences(moving) == [], turn
    chute.set_flaps(cfg, node, None)


@pytest.mark.parametrize("name", PRESETS)
def test_drum_turns_free(name):
    """All the parts that stand still, over the 45 deg after which the drum looks the same."""
    cfg = PRESETS[name]
    still = [s for s, b in an._boxes(solids(cfg, "frame", "chute", "electronics", "shaft_and_drive")) if b[2] < cfg.under_plate]
    bearings = [s for s in still if s.kind == "bearing_6204"]
    chute_parts = of(still, "chute_", "sill_")
    assert len(bearings) == 2
    chute_faces = [(f, fb) for s in chute_parts for f, fb in an._boxes(s.faces()) if fb[0] < cfg.drum_outer_radius + 3.9]
    min_x = min(fb[0] for _, fb in chute_faces)
    min_y = min(fb[1] for _, fb in chute_faces)
    max_y = max(fb[4] for _, fb in chute_faces)
    drum0 = solids(cfg, "drum", angle=0.0)
    shelf_idx = [i for i, s in enumerate(drum0) if s.kind == "shelf_half"]
    bin_idx = [i for i, s in enumerate(drum0) if s.kind.startswith("bin_")]
    # Shelf halves form circular discs of radius 190 mm, so their clearance to the chute is angle-invariant.
    near_shelves = [drum0[i] for i in shelf_idx if drum0[i].bounding_box(optimal=False).max.X >= min_x - 3.9]
    assert an.clearance_to_faces(near_shelves, chute_faces, 3.9) >= 3.9
    static = an.StaticSet(still)
    assert static.check_rotation(drum0, [k * 2.8125 for k in range(16)]) == []
    for k in (0, 4, 8, 12):  # 0, 11.25, 22.5, 33.75 deg hit wall, quarter and centre phases for 8/12/16 bins
        angle = k * 2.8125
        rot_loc = Location((0, 0, 0), (0, 0, angle)) if angle else None
        near_bins = []
        for i in bin_idx:
            s = drum0[i].moved(rot_loc) if rot_loc is not None else drum0[i]
            b = s.bounding_box(optimal=False)
            if b.max.X >= min_x - 3.9 and b.max.Y >= min_y - 3.9 and b.min.Y <= max_y + 3.9:
                near_bins.append(s)
        assert an.clearance_to_faces(near_bins, chute_faces, 3.9) >= 3.9, angle


@pytest.mark.parametrize("name,level", LEVELS)
def test_bin_slides_out(name, level):
    """Straight out through an open side, level with its shelf, past its neighbours, the posts and the electronics."""
    cfg = PRESETS[name]
    middle = min(bin_centers(cfg, level), key=lambda a: abs(a - 270))
    sorter = build_sorter(cfg, 270 - middle)
    all_leaves = list(leaves(sorter))
    mine = next(s for s in all_leaves if s.label == f"bin_L{level}_{bin_centers(cfg, level).index(middle) + 1}")
    mb = mine.bounding_box(optimal=False)
    z0, z1 = cfg.level_z(level) - 5, cfg.level_z(level) + cfg.wall_height(level) + 5
    rest = [s for s, (ax, ay, az, bx, _, bz) in an._boxes(all_leaves) if s.label != mine.label
            and bz > z0 and az < z1 and bx >= mb.min.X - 1 and ax <= mb.max.X + 1 and ay <= mb.max.Y + 1]
    static_rest = an.StaticSet(rest)
    for out in range(0, 170, 24):
        assert static_rest.interferences([mine.moved(Location((0, -out, 0)))]) == [], out


def test_floating_and_fixed_bearing(cfg):
    """The lower bearing carries the drum; the upper one lets its journal slide."""
    drum, drive = solids(cfg, "drum"), solids(cfg, "shaft_and_drive")
    low, high = sorted(of(drive, "bearing_6204"), key=lambda s: s.center().Z)
    (bottom,), (top,) = of(drum, "bottom_journal"), of(drum, "top_journal")
    assert an.interferences([bottom], [low]) == []
    assert an.interferences([bottom.moved(Location((0, 0, -0.02)))], [low])  # rests on the inner ring
    lifted = [top.moved(Location((0, 0, dz))) for dz in (-1.0, 0.8)]
    assert an.interferences(lifted, [high, *of(drive, "top_bearing_housing")]) == []
    housing = of(drive, "bottom_bearing_housing")
    shifts = [(0, 0, -0.39), (0, 0, 0.39), (0.39, 0, 0), (-0.39, 0, 0), (0, 0.39, 0), (0, -0.39, 0),
              (0.275, 0, -0.275), (-0.275, 0, -0.275), (0.275, 0, 0.275), (-0.275, 0, 0.275)]
    assert an.interferences([bottom.moved(Location(d)) for d in shifts], housing) == []
    assert top_bearing_z(cfg) < cfg.under_plate


# Way of the pieces ------------------------------------------------------------------

@pytest.mark.parametrize("name,level", LEVELS)
def test_ball_reaches_its_bin(name, level):
    """64 mm for the levels with a flap and 40 mm for the lowest, which takes everything if the power fails."""
    cfg = PRESETS[name]
    last = level == cfg.levels
    size = cfg.ball_lower if last else cfg.ball_upper
    machine = solids(cfg, "drum", "chute", angle=cfg.index_deg(level), flap=None if last else level)
    frame = of(solids(cfg, "frame", angle=cfg.index_deg(level), flap=None if last else level), "feeder_plate")
    hits, gap = an.ball_passage(an.ball_path(cfg, level, size), size, machine + frame)
    assert hits == [] and gap >= 0


@pytest.mark.parametrize("drop", [80.0, 100.0])
def test_helix_pours_into_c3(drop):
    """At either height of C3: the drop is one number."""
    cfg = LOW.with_(c3_drop=drop)
    assert channel_center(cfg, "C3").Z == drop
    if drop == LOW.c3_drop:
        feeder_solids = solids(LOW, "feeder")
    else:
        here = Location((cfg.chute_x, 0, cfg.feeder_plate_top))
        feeder_solids = [s.moved(here) for s in leaves(feeder.build_feeder(cfg))]
    channels = [s for s in feeder_solids if s.kind.startswith(("C3_", "C4_"))]
    parts = [s for s in feeder_solids if not s.kind.startswith(("C3_", "C4_")) and s.kind != "helical_barrel"]
    hits, _ = an.ball_passage(an.ball_path_discharge(cfg, 40), 40, channels)
    assert hits == []
    lip, c3 = mini.lip(cfg), channel_center(cfg, "C3")
    assert 99 < ((lip.X - c3.X) ** 2 + (lip.Y - c3.Y) ** 2) ** 0.5 < 117 - 5  # over the outer groove
    assert travel(cfg, "C3", (lip.X, lip.Y)) >= 170 and 200 <= travel(cfg, "C4") <= 250
    assert an.interferences(parts, channels) == []


def test_beam_lies_flat_in_level_1(cfg):
    assert an.beam_spare(cfg) >= 15
    beam = Pos(cfg.bin_back_radius + cfg.cardboard + 0.2, -4, cfg.cardboard + 0.2) * box(0, 119 + 15, 0, 8, 0, 7)
    assert an.interferences([beam], [bin_solid(cfg, 1)]) == []


# Making it --------------------------------------------------------------------------

def test_prints_need_no_support_and_fit(cfg):
    parts = prints(cfg)
    assert {"chute_top", "helical_barrel", "bottom_journal", "top_journal", "shelf_hub", "drive_pinion"} <= {s.kind for s in parts}
    for s in {s.kind: s for s in parts}.values():
        up = an.print_up(cfg, s)
        assert an.unsupported(s, up) == [], s.label
        assert max(an.print_size(s, up)) <= an.PRINTER, s.label
        assert an.is_valid(s), s.label


@pytest.mark.parametrize("kind", ["bottom_journal", "top_journal", "bottom_bearing_housing", "top_bearing_housing", "shelf_hub"])
def test_prints_have_walls(cfg, kind):
    part, *_ = of(prints(cfg), kind)
    assert an.min_wall(part)[0] >= 1.1  # three lines of a 0.4 mm nozzle


def test_laser_sheets(cfg):
    sheets = export.laser_sheets(cfg)
    names = {8: "bin_45deg_cardboard", 12: "bin_30deg_cardboard", 16: "bin_22p5deg_cardboard"}
    assert {names[n] for n in cfg.bin_counts} == {n for n in sheets if n.startswith("bin_")}
    assert {"calibration_3mm", "calibration_6mm"} <= set(sheets)
    for name, (faces, folds) in sheets.items():
        size = Compound(children=list(faces)).bounding_box().size
        assert max(size.X, size.Y) <= 400 and min(size.X, size.Y) <= 300, name
        assert bool(folds) == name.startswith("bin_")
        boxes = [b for _, b in an._boxes(faces)]
        assert all(an._apart(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:]), name
    # every plywood solid of the machine is on a sheet, once, and nothing else is
    cut = sorted(f.label for name, (faces, _) in sheets.items() if name.startswith("birch") for f in faces)
    assert cut == sorted(s.kind for s in solids(cfg) if s.mat in ("ply", "board"))


@pytest.mark.parametrize("name,level", LEVELS)
def test_pattern_folds_into_its_bin(name, level):
    """Both come from the same floor. As thick as the board is, the flat piece has the volume of the walls, plus tabs and corners."""
    cfg = PRESETS[name]
    face, folds = bin_pattern(cfg, level)
    folded = bin_solid(cfg, level).volume / cfg.cardboard
    assert folded < face.area < 1.35 * folded
    assert len(folds) >= 4 and face.is_valid


def test_only_stock_fasteners_and_plain_aluminium(cfg):
    parts = solids(cfg)
    codes = {c for s in parts for c in s.stock}
    assert all(STOCK_CODE.fullmatch(c) for c in codes)
    assert {c.split("_")[0] for c in codes} == {"2020", "m3", "m5", "m8"}
    assert not any(re.search(r"insert|m2_|m4_|caster|belt|magnet|as5600", s.label, re.I) for s in parts)
    for s in parts:  # sawn to length and nothing more
        for code in s.stock:
            if code.startswith("2020_"):
                assert float(code[5:]).is_integer(), code
                assert s.volume == pytest.approx(PROFILE_2020.area * float(code[5:]), rel=1e-6)
    for s in parts:
        if s.mat == "ply" and min(s.bounding_box().size) < 3.01:
            assert not any(f.geom_type == GeomType.CONE for f in s.faces())


def test_one_beam_carries_the_lower_bearing(cfg):
    parts = solids(cfg)
    (beam,), (housing,) = of(parts, "base_cross_beam"), of(parts, "bottom_bearing_housing")
    assert abs(beam.center().X) < 1e-6
    assert beam.bounding_box().max.Z == pytest.approx(cfg.base_top) and housing.bounding_box().min.Z == pytest.approx(cfg.base_top)
    ends = [b.center() for b in of(parts, "corner_bracket") if abs(b.center().X) < 30 and b.center().Z < cfg.base_top]
    assert sorted((c.X > 0, c.Y > 0) for c in ends) == [(False, False), (False, True), (True, False), (True, True)]


# Size, drive and electronics ----------------------------------------------------------

def test_size(cfg):
    box_, lamp = an.envelope(build_sorter(cfg)), cfg.feeder_plate_top + cfg.c3_drop + LAMP[1]
    plate, top = ((295, 322), 615) if cfg.levels == 2 else ((395, 432), 725)
    assert plate[0] <= cfg.feeder_plate_top <= plate[1] and lamp <= top and box_.max.Z <= top
    assert box_.size.X <= 485 and box_.size.Y <= 395 + 1e-6 and abs(box_.min.Z) < 1e-6
    motor, = of(solids(cfg, "shaft_and_drive"), "nema17_pg5_motor")
    assert cfg.feeder_plate_top + cfg.c3_drop - motor.bounding_box().max.Z >= 18
    x0, x1 = cfg.frame_x
    b = sub(build_sorter(cfg), "feeder").bounding_box()
    assert b.min.X >= x0 - 1e-6 and b.max.X <= x1 + 1e-6 and max(-b.min.Y, b.max.Y) <= cfg.frame_y + 1e-6


def test_drives_have_torque(cfg):
    drum = an.drum_drive(cfg, an.loaded_inertia(cfg))
    helix = an.gear_drive(cfg)
    assert drum["margin"] >= 3 and helix["nema17_margin"] >= 2.5 and helix["least_roller_load_n"] > 0
    weight = (an.mass_props(sub(build_sorter(cfg), "drum")).mass + sum(p.mass for level in an.loads(cfg).values() for p in level)) * an.G
    assert weight < 0.5 * cfg.bearing_static_n / 10
    assert an.tipping(cfg, an.mass_props(build_sorter(cfg)), cfg.feeder_plate_top)["edge_margin_mm"] > 100


def test_electronics(cfg):
    sorter = build_sorter(cfg)
    kinds = [p.kind for p in pieces(sorter)]
    once = ["power_supply", "power_switch", "skr_pico", "buck_servo_6v", "index_sensor", "nema17_pg5", "jaw_coupler", "C3_camera", "C4_camera"]
    assert [kinds.count(k) for k in once] == [1] * len(once)
    assert kinds.count("pca9685") == cfg.levels - 2
    assert sum(k.startswith("servo_") and k[-1].isdigit() for k in kinds) == cfg.levels - 1
    assert an.psu_cuts(sorter) == 0


def test_flag_passes_the_sensor(cfg):
    """It fills the slot at one angle only."""
    switch, = of(solids(cfg, "shaft_and_drive"), "index_sensor_switch")
    b = switch.bounding_box()
    slot = box(b.min.X, b.max.X, b.min.Y, b.max.Y, b.max.Z - 1, b.max.Z)
    journal, = of(solids(cfg, "drum", angle=0.0), "bottom_journal")
    turns = [a for a in range(0, 360, 15) if an.interferences([journal.moved(Location((0, 0, 0), (0, 0, a)))], [slot])]
    assert turns == [90]


# Guardrails for the fast checkers ------------------------------------------------------

def test_ball_passage_catches_real_clash():
    """A 0.1 mm clear pass is clean; a 0.2 mm overlap into a wall is caught with exact OCCT volume."""
    from build123d import Vector
    from tinysorter_cad.core import part
    wall = part(box(20, 24, -10, 10, -10, 10), "wall", "steel")
    clear_hits, _ = an.ball_passage([Vector(-0.1, 0, -5), Vector(-0.1, 0, 5)], 40.0, [wall])
    clash_hits, _ = an.ball_passage([Vector(0.2, 0, -5), Vector(0.2, 0, 5)], 40.0, [wall])
    assert clear_hits == []
    assert clash_hits and clash_hits[0][2] > 0.1


def test_interference_engine_catches_real_clash():
    """Flush 0.000 mm contact is clean; a deliberate 0.15 mm overlap is caught with exact OCCT volume."""
    from tinysorter_cad.core import part
    a = part(box(0, 10, 0, 10, 0, 10), "a", "steel")
    flush = part(box(10, 20, 0, 10, 0, 10), "flush", "steel")
    clash = part(box(9.85, 19.85, 0, 10, 0, 10), "clash", "steel")
    assert an.interferences([a], [flush]) == []
    hits = an.interferences([a], [clash])
    assert len(hits) == 1 and hits[0][2] == pytest.approx(15.0, abs=1e-4)


def test_unsupported_catches_real_overhang():
    """A flat horizontal roof > 10 mm2 above the bed must be flagged."""
    from tinysorter_cad.core import part
    bridge = part(box(0, 5, 0, 5, 0, 10) + box(0, 20, 0, 5, 10, 12), "bridge", "print")
    found = an.unsupported(bridge, (0, 0, 1))
    assert found and sum(area for _, area, _ in found) == pytest.approx(75.0, abs=0.5)


# Bill of materials ----------------------------------------------------------------------

def test_bom_counts_the_machine(cfg):
    """Every piece in exactly one row, a T-slot screw in that of its nut as well, and every row with the right count."""
    sorter = build_sorter(cfg, 0.0)
    ids, parts = bom.row_ids(cfg, sorter), list(pieces(sorter))
    assert [len(i) for i in ids] == [2 if p.kind == "t_slot_screw" else 1 for p in parts]
    v = bom.variant_bom(cfg, sorter, ids)
    qty, kinds = {r["id"]: r["qty"] for r in v["rows"]}, [p.kind for p in parts]
    assert len(qty) == len(v["rows"]) and {i for some in ids for i in some} == set(qty) - set(bom.NEAR)
    names = {"bearing_6204": 2, "bearing_608": 3, "nema17_pg5": 1, "nema17": 3, "jaw_coupler": 1, "index_sensor": 1, "e_skr_pico": 1, "e_psu": 1, "v2_camera": 2, "servo": cfg.levels - 1,
             "bin_45deg_cardboard": 8, "bin_22p5deg_cardboard": 16, "birch_3mm_1": 1, "corner_bracket": kinds.count("corner_bracket"), "m5_tnut": kinds.count("t_slot_screw")}
    assert {k: qty.get(k) for k in names} == names
    assert qty.get("e_pca9685", 0) == cfg.levels - 2 and qty.get("bin_30deg_cardboard", 0) == (12 if cfg.levels == 3 else 0)
    assert all(r["order"] >= r["qty"] > 0 and r["unit_eur"] > 0 for r in v["rows"])
    assert v["totals"]["order_eur"] >= v["packs"]["pack_eur"] >= v["packs"]["further_eur"] > 0


def test_bom_stops_at_an_unknown_part():
    from tinysorter_cad.core import Piece, part
    with pytest.raises(ValueError, match="not in the bill of materials: gadget"):
        bom.own_row(Piece("gadget", [part(box(0, 1, 0, 1, 0, 1), "gadget", "steel")]))


def test_power_supply_is_never_cut():
    """Certified, bought whole, and on no list of packs or savings."""
    assert bom.BOUGHT["e_psu"][0].startswith("Certified")
    assert not [name for name, ids, *_ in (*bom.PACKS, *bom.FURTHER) if re.fullmatch(ids, "e_psu")]


# Files --------------------------------------------------------------------------------

def test_dxf_format(tmp_path):
    sheets = export.laser_sheets(LOW)
    out = tmp_path / "bin_45deg_cardboard.dxf"
    export.write_dxf(*sheets["bin_45deg_cardboard"][0:1], out, sheets["bin_45deg_cardboard"][1])
    text = out.read_text()
    assert out.stat().st_size > 1000 and "FOLD" in text and "CUT" in text


NODE = shutil.which("node")


def page_poses_many(items: list[tuple[str, dict, list[dict]]], folder) -> dict[str, list[list]]:
    """Path and matrix of every part across several scenes/poses, evaluated in one Node call using viewer.html's own `model()`."""
    page = files("tinysorter_cad").joinpath("viewer.html").read_text(encoding="utf-8")
    tree, moves = (page[page.index(a):page.index(b)] for a, b in (("for (const scene of", "// State -"), ("function multiply(", "function camera(")))
    scenes = {name: scene for name, scene, _ in items}
    requests = {name: poses for name, _, poses in items}
    script = folder / "poses.js"
    script.write_text(f"""const SCENES = {json.dumps(scenes)}, rad = d => d * Math.PI / 180;
{tree}
let variant, machine, spin, flap, helixSpin;
{moves}
const REQ = {json.dumps(requests)}, out = {{}};
for (const [name, poses] of Object.entries(REQ)) {{
  variant = name; machine = SCENES[name];
  out[name] = poses.map(p => {{
    [spin, flap, helixSpin] = [p.spin || 0, p.flap || 0, p.helix || 0];
    return machine.leaves.map(g => [g.path, Array.from(model(g))]); }});
}}
console.log(JSON.stringify(out));""", encoding="utf-8")
    return json.loads(subprocess.run([NODE, script], capture_output=True, check=True, encoding="utf-8").stdout)


def furthest(matrix: list[float], where: Location) -> float:
    """By how much the page misplaces four points of a part, up to 200 mm from its origin."""
    t = where.wrapped.Transformation()
    x, y, z, origin = ([matrix[4 * c + r] - t.Value(r + 1, c + 1) for r in range(3)] for c in range(4))
    return max(hypot(*(o + 200 * v for o, v in zip(origin, axis))) for axis in ((0, 0, 0), x, y, z))


@pytest.mark.skipif(not NODE, reason="runs the script of the page in Node.js")
def test_viewer_moves_like_the_machine(tmp_path):
    turn = 40.0
    items = []
    for name, cfg in PRESETS.items():
        scene = export.viewer_scene(cfg, lambda solids: 0)
        poses = [*({"spin": 37.0, "flap": f} for f in range(1, cfg.levels)), {"helix": turn}]
        items.append((name, scene, poses))
    results = page_poses_many(items, tmp_path)

    axes = {}
    for name, cfg in PRESETS.items():
        *posed, helix = results[name]
        for flap, shown in zip(range(1, cfg.levels), posed):
            real = [p.solids[0] for p in pieces(build_sorter(cfg, 37.0, flap))]
            assert len(real) == len(shown)
            for (path, matrix), s in zip(shown, real):
                assert furthest(matrix, s.location) < 0.1, (name, flap, path)

        still = [p.solids[0] for p in pieces(build_sorter(cfg, 0.0))]
        if not axes:
            for kind, radius in (("helical_barrel", mini.BODY), ("drive_pinion", 2.55)):
                s, = of(still, kind)
                axis = next(f.axis_of_rotation for f in s.faces() if f.geom_type == GeomType.CYLINDER and abs(f.radius - radius) < 1e-6)
                way = axis.direction * (1 if axis.direction.Z > 0 else -1)
                axes[kind] = (axis.position - (cfg.chute_x, 0, cfg.feeder_plate_top), way)

        def turned(kind, angle):
            rel, way = axes[kind]
            at = rel + (cfg.chute_x, 0, cfg.feeder_plate_top)
            return Pos(at) * Location((0, 0, 0), way, angle) * Pos(-at)

        barrel = turned("helical_barrel", turn)
        pinion = turned("drive_pinion", -turn * mini.TEETH / mini.PINION)
        moved = set()
        assert len(helix) == len(still)
        for (path, matrix), s in zip(helix, still):
            if furthest(matrix, s.location) > 0.1:
                moved.add(s.kind)
                assert furthest(matrix, (barrel if s.kind == "helical_barrel" else pinion) * s.location) < 0.1, (name, path)
        assert moved == {"helical_barrel", "drive_pinion", "m3_grub_8", "m3_nut"}, name


@pytest.mark.release
def test_files(tmp_path):
    """All that `build` writes: the files of both machines, and two pages whose links resolve and that need nothing from outside."""
    paths = export.build_all(tmp_path)
    assert all(p.stat().st_size > 1000 for p in paths)
    for name in PRESETS:
        assert {p.stem for p in paths if p.parent.name == name} >= {f"tinysorter_{name}", "bin_45deg_cardboard", "bin_22p5deg_cardboard", "birch_3mm_1", "calibration_6mm"}
        text = (tmp_path / name / "bin_45deg_cardboard.dxf").read_text()
        assert "FOLD" in text and "CUT" in text
    linked = set()
    for page in ("index.html", "bom.html", "viewer.html"):
        html = (tmp_path / page).read_text(encoding="utf-8")
        assert version("tinysorter-cad") in html and "<!--" not in html and "*/null" not in html
        assert set(re.findall(r"https?://[^\"'\s<]+", html)) == {"https://github.com/donmerendolo/tinysorter"}
        assert not re.search(r"\bsrc\s*=|@import|\bfetch\(|<link", html)
        links = {link for link in re.findall(r'href="([^"]+)"', html) if not link.startswith("https:")}
        inside = {link for link in links if link.startswith("#")}
        assert all(f'id="{link[1:]}"' in html for link in inside), inside
        links -= inside
        assert all((tmp_path / link).is_file() for link in links), links
        linked |= links
    assert linked == {p.relative_to(tmp_path).as_posix() for p in paths}
    data = {k: json.loads(v) for k, v in re.findall(r"^const (SCENES|MESHES|VIEWS) = (.+?);(?:  //.*)?$", html, re.M)}
    assert data["VIEWS"] == {k: list(v) for k, v in VIEW_ANGLES.items()}
    assert list(data["SCENES"]) == list(PRESETS) and [s["flaps"] for s in data["SCENES"].values()] == [1, 2]

    raw = (tmp_path / "bom.json").read_text(encoding="utf-8")
    listed = json.loads(raw)
    assert "http" not in raw and len(raw) < 120_000 and list(listed["variants"]) == list(PRESETS)
    drawn = json.loads(re.search(r"^const MEDIA = (.+?);  //", (tmp_path / "bom.html").read_text(encoding="utf-8"), re.M)[1].replace("<\\/", "</"))
    for name, v in listed["variants"].items():
        tags, rows = [], {r["id"]: r for r in v["rows"]}
        walk = list(data["SCENES"][name]["tree"])
        while walk:
            node = walk.pop()
            walk += node.get("c", ())
            tags += node.get("b", ())
        assert set(tags) == set(rows)  # so that `?focus=` finds something for every row, and nothing else
        assert set(drawn["rows"][name]) == set(rows) and drawn["ghosts"][name]["paths"]
        for key, (picture, place, count, *remarks) in drawn["rows"][name].items():
            assert drawn["pictures"][picture].startswith("<") and drawn["pictures"][place].startswith("<"), key
            assert count == (0 if key in bom.NEAR else tags.count(key)) and all(isinstance(r, str) for r in remarks), key
        assert all((tmp_path / name / r["file"]).is_file() for r in v["rows"] if "file" in r)
    if NODE:
        for page in ("bom", "viewer"):
            script = tmp_path / f"{page}.js"
            script.write_text(re.search(r"<script>(.*)</script>", (tmp_path / f"{page}.html").read_text(encoding="utf-8"), re.S)[1], encoding="utf-8")
            subprocess.run([NODE, "--check", script], check=True)


@pytest.mark.parametrize("change", [{"bin_counts": (8,)}, {"bin_counts": (8, 8)}, {"bin_counts": (16, 12, 8)}, {"bin_counts": (8, 10, 16)}])
def test_rejects_other_drums(change):
    with pytest.raises(ValueError):
        SorterConfig(**change)
