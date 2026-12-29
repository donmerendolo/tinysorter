"""Does the machine fit together, move, pass its pieces, and can it be made? Everything is measured on the solids of both presets."""

import json
import re
import shutil
import subprocess
from functools import lru_cache
from importlib.metadata import version
from importlib.resources import files
from itertools import product
from math import cos, hypot, radians, sin

import pytest
from build123d import Axis, CenterOf, Compound, Edge, GeomType, Location, Plane, Pos, Rot, extrude

from tinysorter_cad import analysis as an
from tinysorter_cad import bom, chute, electronics, export, feeder, frame, mini_helical as mini
from tinysorter_cad.assembly import SUBASSEMBLIES, build_sorter, sub
from tinysorter_cad.bins import bin_centers, bin_pattern, bin_solid
from tinysorter_cad.channels import LAMP, channel_center, exit_arc, travel
from tinysorter_cad.core import PROFILE_2020, STOCK_CODE, box, cyl, leaves, pieces, polygon, tube
from tinysorter_cad.drum import top_bearing_z
from tinysorter_cad.params import PRESETS, VIEW_ANGLES, SorterConfig

LOW, HIGH = PRESETS["desktop_2lvl"], PRESETS["desktop_3lvl"]
FLAPS = [(name, level) for name, cfg in PRESETS.items() for level in range(1, cfg.levels)]
LEVELS = [(name, level) for name, cfg in PRESETS.items() for level in range(1, cfg.levels + 1)]


@pytest.fixture(params=PRESETS)
def cfg(request) -> SorterConfig:
    return PRESETS[request.param]


def solids(cfg, *names, angle=0.0, flap=None) -> list:
    """Of the named sub-assemblies, or of the whole machine. They are placed copies, which stay where they are when the machine is posed again."""
    return [s for name in names or SUBASSEMBLIES for s in _placed(cfg, name, angle, flap)]


@lru_cache(maxsize=None)
def _placed(cfg, name, angle, flap) -> list:
    return list(leaves(sub(build_sorter(cfg, angle, flap), name)))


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
    where = Location((0, 0, cfg.feeder_plate_top)) * mini.place(cfg) * mini.tube_frame(cfg).location
    sweep = [where * s for s in mini.barrel_sweep()]
    around = [s for s in solids(cfg, "feeder", "electronics", "frame", "shaft_and_drive") if s.kind != "helical_barrel"]
    pinion, bearings = of(around, "drive_pinion"), of(around, "bearing_608")
    others = [s for s in around if s.kind not in ("drive_pinion", "bearing_608")]
    assert an.interferences([where * s for s in mini.barrel_sweep(0.4)], others) == []
    bearing_set = an.StaticSet(bearings)
    assert len(bearings) == 3 and bearing_set.interferences(sweep) == []
    touch = [where * s for s in mini.barrel_sweep(0.1)]
    assert all(an.interferences(touch, [b]) for b in bearings)  # it lies on all of them (< 0.1 mm)
    channels = [s for s in others if s.kind.startswith(("C3", "C4", "c3_stand", "stand_key"))]
    assert an.interferences([where * s for s in mini.barrel_sweep(5.0)], channels) == []
    assert an.is_valid(pinion[0])


@pytest.mark.parametrize("name,level", FLAPS)
def test_flap_swings_free(name, level):
    cfg = PRESETS[name]
    base_still = solids(cfg, "drum", "frame")
    node = sub(build_sorter(cfg, 0.0), "chute")
    mount = Location((0, 0, 0), (0, 0, cfg.chute_angle))  # `set_flaps` leaves the chute at its own origin
    chute.set_flaps(cfg, node, None)
    chute_box = node.moved(mount).bounding_box()
    near = (*[v - 20 for v in chute_box.min], *[v + 20 for v in chute_box.max])
    base_near = [s for s, b in an._boxes(base_still) if not an._apart(b, near)]
    still = []
    for c in node.children:
        for g in c.children if c.label == f"linkage_{level}" else [c]:
            if g.label not in (f"flap_{level}", "horn", "pushrod"):
                still.extend(leaves(g, mount if g is c else mount * c.location))
    static_all = an.StaticSet(base_near + still)
    for turn in (0, 13, 26, 39, chute.open_angle(cfg)):
        chute.set_flaps(cfg, node, level, turn)
        moving = []
        for c in node.children:
            if c.label == f"linkage_{level}":
                for g in c.children:
                    if g.label in (f"flap_{level}", "horn", "pushrod"):
                        moving.extend(leaves(g, mount * c.location))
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
    chute_faces = [(f, fb) for s in chute_parts for f, fb in an._boxes(s.faces())
                   if hypot(max(fb[0], 0), max(fb[1], -fb[4], 0)) < cfg.drum_outer_radius + 3.9]  # no part of the drum reaches beyond its radius
    min_x = min(fb[0] for _, fb in chute_faces)
    min_y = min(fb[1] for _, fb in chute_faces)
    max_y = max(fb[4] for _, fb in chute_faces)
    drum0 = solids(cfg, "drum", angle=0.0)
    bin_idx = [i for i, s in enumerate(drum0) if s.kind.endswith("_cardboard")]
    # Every shelf with its clips stays inside a plain disc of 190 mm, whose clearance to the chute is the same at every angle
    rims = of(drum0, "shelf_half", "bin_clip")
    assert max(v.X**2 + v.Y**2 for s in rims for v in s.vertices()) <= (cfg.drum_outer_radius + 1e-6) ** 2
    discs = [cyl(cfg.drum_outer_radius, cfg.level_z(level) - cfg.deck_ply, cfg.level_z(level) + 4.5) for level in range(1, cfg.levels + 1)]
    assert an.clearance_to_faces(discs, chute_faces, 3.9) >= 3.9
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
    """Lifted by 5 mm over its clips and straight out through an open side, past its neighbours, the posts and the electronics."""
    cfg = PRESETS[name]
    middle = min(bin_centers(cfg, level), key=lambda a: abs(a - 270))
    sorter = build_sorter(cfg, 270 - middle)
    all_leaves = list(leaves(sorter))
    mine = next(s for s in all_leaves if s.label == f"bin_L{level}_{bin_centers(cfg, level).index(middle) + 1}")
    mb = mine.bounding_box(optimal=False)
    z0, z1 = cfg.level_z(level) - 5, cfg.level_z(level) + cfg.wall_height(level) + 10
    rest = [s for s, (ax, ay, az, bx, _, bz) in an._boxes(all_leaves) if s.label != mine.label
            and bz > z0 and az < z1 and bx >= mb.min.X - 1 and ax <= mb.max.X + 1 and ay <= mb.max.Y + 1]
    static_rest = an.StaticSet(rest)
    for out, up in [(0, 0), (0, 2.5), *((out, 5) for out in range(0, 170, 24))]:
        assert static_rest.interferences([mine.moved(Location((0, -out, up)))]) == [], (out, up)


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
        here = Location((0, 0, cfg.feeder_plate_top))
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
    assert {"chute_top", "chute_lower", "helical_barrel", "bottom_journal", "top_journal", "shelf_hub", "drive_pinion"} <= {s.kind for s in parts}
    for s in {s.kind: s for s in parts}.values():
        up = an.print_up(cfg, s)
        assert an.unsupported(s, up) == [], s.label
        assert max(an.print_size(s, up)) <= an.PRINTER, s.label
        assert an.is_valid(s), s.label


def test_lower_shell_stands_on_its_outer_wall(cfg):
    """Its centre of mass lies over what touches the bed, and the first line of its ramp rests on the flange, not on air."""
    turn = Location((0, 0, 0), (0, 0, -cfg.chute_angle))
    shell, = (s.moved(turn) for s in of(prints(cfg), "chute_lower"))
    x = cfg.chute_far + cfg.chute_wall
    feet = [b for f, b in an._boxes(shell.faces()) if b[0] > x - 1e-3]
    assert min(b[2] for b in feet) + 5 < shell.center(CenterOf.MASS).Z < max(b[5] for b in feet) - 5
    z = chute.joint_z(cfg)
    assert an.filled(shell, [_solid(box(cfg.chute_far + 0.1, x - 0.1, -40, 40, z - chute.JOINT + 0.1, z - 0.1))])


@pytest.mark.parametrize("kind", ["bottom_journal", "top_journal", "bottom_bearing_housing", "top_bearing_housing", "shelf_hub",
                                  "shelf_clamp_ring", "bin_clip", "hood_visor", "switch_guard", "buck_clip"])
def test_prints_have_walls(cfg, kind):
    part, *_ = of(prints(cfg), kind)
    assert an.min_wall(part)[0] >= (1.5 if kind == "bin_clip" else 1.1)  # three lines of a 0.4 mm nozzle


def test_laser_sheets(cfg):
    sheets = export.laser_sheets(cfg)
    names = {8: "bin_45deg_cardboard", 12: "bin_30deg_cardboard", 16: "bin_22p5deg_cardboard"}
    assert {names[n] for n in cfg.bin_counts} == {n for n in sheets if n.startswith("bin_")}
    assert all(re.fullmatch(r"birch_6mm_\d+|calibration_6mm", n) for n in sheets if not n.startswith("bin_"))  # one thickness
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


def test_one_beam_carries_the_lower_bearing(cfg):
    parts = solids(cfg)
    (beam,), (housing,) = of(parts, "base_cross_beam"), of(parts, "bottom_bearing_housing")
    assert abs(beam.center().X) < 1e-6
    assert len(of(parts, "base_beam")) == 3 and len(of(parts, "rubber_foot_body")) == 4  # none across the side of the chute
    assert beam.bounding_box().max.Z == pytest.approx(cfg.base_top) and housing.bounding_box().min.Z == pytest.approx(cfg.base_top)
    ends = [b.center() for b in of(parts, "corner_bracket") if abs(b.center().X) < 30 and b.center().Z < cfg.base_top]
    assert sorted((c.X > 0, c.Y > 0) for c in ends) == [(False, False), (False, True), (True, False), (True, True)]


# Size, drive and electronics ----------------------------------------------------------

def test_size(cfg):
    box_, lamp = an.envelope(build_sorter(cfg)), cfg.feeder_plate_top + cfg.c3_drop + LAMP[1]
    plate, top = (364, 662) if cfg.levels == 2 else (480, 778)
    assert cfg.feeder_plate_top == plate and lamp <= top and box_.max.Z <= top
    assert box_.size.X <= 512 and box_.size.Y <= 395 + 1e-6 and abs(box_.min.Z) < 1e-6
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
    # 18 mm off the drum all round: nothing under the plate reaches into a cylinder that is wider by that
    low = [s for s, b in an._boxes(solids(cfg, "electronics")) if b[2] < cfg.under_plate]
    assert len(low) > 20 and an.interferences(low, [cyl(cfg.drum_outer_radius + 18, 0, cfg.under_plate)]) == []
    # neither supply nor converter hangs on zip ties: no slot of one is under them, nor in the boards of the cradle
    for (u, v), wide, high in ((electronics.PSU, 67, 167), (electronics.BUCK, 44, 84)):
        assert not any(abs(x - u) < wide / 2 + 8 and abs(y - v) < high / 2 + 8 for x, y in electronics.TIES)
    cradle = [face for name, face in birch(cfg).items() if name.startswith("psu_cradle")]
    assert len(cradle) == 4
    assert not any(sorted(round(d, 1) for d in w.bounding_box().size)[1:] == [2.5, 5.0] for face in cradle for w in face.inner_wires())


def test_flag_passes_the_sensor(cfg):
    """It fills the slot at one angle only, and nothing else of the drum comes within 4 mm over the sensor."""
    switch, = of(solids(cfg, "shaft_and_drive"), "index_sensor_switch")
    b = switch.bounding_box()
    slot = box(b.min.X, b.max.X, b.min.Y, b.max.Y, b.max.Z - 1, b.max.Z)
    journal, = of(solids(cfg, "drum", angle=0.0), "bottom_journal")
    assert [hit[0] for hit in an.StaticSet([slot]).check_rotation([journal], range(0, 360, 15))] == [60]
    low = cfg.level_z(cfg.levels) - cfg.deck_ply - 6.0  # underside of the flange
    screws = [b[2] for s, b in an._boxes(solids(cfg, "drum")) if s.kind.startswith("m5_") and hypot(s.center().X, s.center().Y) > 25 and b[2] > low - 15]
    assert min(low, *screws) - b.max.Z >= 4


# Guardrails of v0.19 ------------------------------------------------------------------

@lru_cache(maxsize=None)
def birch(cfg) -> dict:
    """Outline of every kind of board; both machines share most of them."""
    return {name: face for name, _, face in export.birch(cfg)}


def test_c4_drops_into_the_shaft_alone(cfg):
    """All of the 44 deg exit of C4 lies over the clear shaft, and the hole of the plate shows neither the end of a closed flap, nor the sill, nor its lip, nor a bin."""
    corners = frame.opening(cfg)
    hole = polygon(corners)
    exit_ = exit_arc(cfg)
    foot = min(exit_.faces().filter_by(Plane.XY), key=lambda f: f.center().Z)
    assert 170 < foot.area < 1300
    inside = Pos(0, 0, foot.center().Z) * hole
    assert sum(f.area for f in foot.intersect(inside)) == pytest.approx(foot.area, rel=1e-6)
    a = radians(cfg.chute_angle)
    assert min(x * cos(a) + y * sin(a) for x, y in corners) >= cfg.hinge(1)[0] - cfg.flap_barrel + cfg.flap_panel + 1.0
    low = cfg.lip(1)[1] - 30
    shaft = Pos(0, 0, low) * extrude(hole, amount=cfg.feeder_plate_top - low)
    parts = [s for s in solids(cfg, "drum", "chute", "frame") if s.kind.startswith(("sill_1", "hood_visor", "bin_45", "bin_L1", "shelf"))]
    assert an.interferences([_solid(shaft)], parts) == []


def test_closed_flap_1_seals_level_1_and_passes_1x15_beam(cfg):
    """What falls down the shaft finds no way sideways into level 1, whose window the closed flap covers from its sill to the feeder plate. And a 1 x 15 beam
    that leaves C4 along its tangent falls through the plate without tilting."""
    back = Location((0, 0, 0), (0, 0, -cfg.chute_angle))
    parts = [s.moved(back) for name in ("chute", "frame") for s in solids(cfg, name)]
    (flap,), (sill,), (shell,) = of(parts, "flap_panel_1"), of(parts, "sill_1"), of(parts, "chute_top")
    plates, f, s = of(parts, "feeder_plate"), flap.bounding_box(), sill.bounding_box()
    assert 0 < cfg.under_plate - f.max.Z <= 2.5 and f.min.Z < s.max.Z - 2
    x_shaft, x_bin, w = (cfg.hinge(1)[0] + cfg.flap_barrel + cfg.chute_far) / 2, cfg.lip(1)[0], cfg.half_width(1)
    # one flat face without a hole, from side to side and from below the root of the lip up: it stops every level line across it
    seal = max(flap.faces().filter_by(Axis.X), key=lambda face: face.area)
    b = seal.bounding_box()
    assert b.size.Y >= 2 * (w - cfg.flap_side_gap) - 1e-6 and b.min.Z < s.max.Z - 2 and b.max.Z >= cfg.under_plate - 2.5
    assert seal.area == pytest.approx(b.size.Y * b.size.Z, rel=1e-6)
    low = cfg.lip(1)[1] + 0.5
    for y, k in product((1 - w, 0, w - 1), range(6)):  # and so do flap and sill together, down to the lip
        z = low + (f.max.Z - 0.5 - low) * k / 5
        probe = Edge.make_line((x_shaft, y, z), (x_bin, y, z))
        assert flap.intersect(probe) or sill.intersect(probe), (y, z)
    # over its end only a slit is left, and the plate reaches over it
    edge = _solid(box(f.min.X, f.min.X + cfg.flap_panel, -w + 3, w - 3, cfg.under_plate + 0.5, cfg.feeder_plate_top - 0.5))
    assert an.filled(of(plates, "feeder_plate_right")[0], [edge])
    assert not an.interferences([shell], [flap])
    # the outer wall behind the flap is closed, from the joint, or the end of the ramp of level 2, to the plate
    x, last = cfg.chute_far + cfg.chute_wall, cfg.levels
    wall = _solid(box(cfg.chute_far + 0.1, x - 0.1, -24, 24, max(chute.joint_z(cfg), cfg.ramp_z(last, x)) + 0.1, cfg.under_plate - 0.1))
    assert an.filled(shell, [wall])

    size, turn = (119.2, 8.0, 7.4), radians(cfg.c4_exit - 90)
    x, y = (size[0] * abs(cos(turn)) + size[1] * abs(sin(turn))) / 2, (size[0] * abs(sin(turn)) + size[1] * abs(cos(turn))) / 2
    hole = [(back * Pos(*p)).position for p in frame.opening(cfg)]
    x0, x1, y1 = min(p.X for p in hole), max(p.X for p in hole), max(p.Y for p in hole)
    assert (x1 - x0) / 2 - x >= 4.5 and y1 - y >= 2.2
    long, wide = size[0] / 2, size[1] / 2
    for z in (cfg.feeder_plate_top - size[2], cfg.under_plate - 12, cfg.under_plate - 60):  # in the plate, and on in the shaft
        beam = Pos((x0 + x1) / 2, 0, z) * Rot(0, 0, cfg.c4_exit - 90) * box(-long, long, -wide, wide, 0, size[2])
        assert an.interferences([_solid(beam)], [*plates, flap, sill, shell]) == [], z


def _solid(shape):
    from tinysorter_cad.core import part
    return part(shape, "probe", "steel")


def test_boards_have_ligaments(cfg):
    """2 mm of wood between any two cutouts, and to the edge. Only the feedthrough of the D type has less by its standard: Ø24 mm, and M3 at 19 x 24 mm."""
    for name, face in birch(cfg).items():
        if cfg is LOW and name in birch(HIGH) and not name.startswith(("feeder_plate", "shelf")):
            continue  # the same board
        boxed = an._boxes(face.wires())
        for i, (a, box_a) in enumerate(boxed):
            for b, box_b in boxed[i + 1:]:
                if not an._apart(box_a, box_b, 2.0):
                    usb = name == "electronics_plate" and any(abs(w.bounding_box().size.X - 2 * electronics.USB_HOLE) < 0.1 for w in (a, b))
                    assert a.distance_to(b) >= (1.7 if usb else 2.0), (name, a.center(), b.center())


def test_boards_have_no_countersinks(cfg):
    boards = [s for s in solids(cfg) if s.mat in ("ply", "board")]
    assert len(boards) >= 20
    assert not [s.label for s in boards if any(f.geom_type == GeomType.CONE for f in s.faces())]
    assert not [s.label for s in solids(cfg, "frame", "feeder", "electronics") if any("csk" in c for c in s.stock)]


def test_wire_slot_is_outside_the_drum(cfg):
    u, v, wide, long = frame.WIRE_SLOT
    r = min(hypot(u + a, v + b) for a in (-wide / 2, wide / 2) for b in (-long / 2, long / 2))
    assert (wide, long) == (20, 44) and r >= cfg.drum_outer_radius + 10
    assert any(hypot(w.bounding_box().center().X - u, w.bounding_box().center().Y - v) < 0.1 for w in birch(cfg)["feeder_plate_left"].inner_wires())


def test_no_cutout_is_blocked_by_a_beam(cfg):
    """But the holes of the T-slot screws, no cutout of either plate ends on aluminium."""
    beams = [b for s, b in an._boxes(solids(cfg, "frame")) if any(c.startswith("2020_") for c in s.stock)]
    for name in ("feeder_plate_left", "feeder_plate_right", "electronics_plate"):
        board, = of(solids(cfg, "frame", "electronics"), name)
        axis = 2 if name.startswith("feeder") else 0
        (lo, hi), across = (board.bounding_box().min, board.bounding_box().max), [k for k in range(3) if k != axis]
        flat = [b for b in beams if abs(b[axis] - tuple(hi)[axis]) < 0.01 or abs(b[axis + 3] - tuple(lo)[axis]) < 0.01]
        assert len(flat) >= 3, name
        side = max((f for f in board.faces() if f.geom_type == GeomType.PLANE), key=lambda f: f.area)
        checked = 0
        for w, b in an._boxes(side.inner_wires()):
            size = [b[k + 3] - b[k] for k in across]
            under = [m for m in flat if all(b[k] < m[k + 3] - 1e-6 and b[k + 3] > m[k] + 1e-6 for k in across)]
            if max(size) == pytest.approx(5.5, abs=1e-3):  # M5 into a T-nut
                assert under, (name, b)
            else:
                assert not under, (name, b)
                checked += 1
        assert checked > 5, name


def test_chute_bolts_have_walls_and_a_straight_key(cfg):
    """A 2.5 mm hex key goes straight to every screw of the sills and between the shells, and each hole has a closed wall."""
    parts, near, turn = solids(cfg, "chute"), cfg.chute_near, Location((0, 0, 0), (0, 0, cfg.chute_angle))
    keys = []
    rings = {"chute_top": [turn * tube(1.6 + 2.5, 1.65, cfg.under_plate - chute.FLANGE, cfg.under_plate - 0.1, x, y) for x, y in chute.flange_holes(cfg)]}
    assert len(rings["chute_top"]) == 3
    for level in range(1, cfg.levels):
        faces = [Plane(origin=(near, y, z), z_dir=(1, 0, 0)) for _, y, z in chute._lugs(cfg, level)]
        rings[f"sill_{level}"] = [turn * (f * tube(1.6 + 2.5, 1.65, 0.1, cfg.chute_wall - 0.1)) for f in faces]
        keys += [turn * (f * cyl(1.6, -120, -4.5)) for f in faces]
    z, holes = chute.joint_z(cfg), chute.joint_holes(cfg)
    rings["chute_top"] += [turn * tube(1.6 + 3, 1.65, z + 0.1, z + chute.JOINT - 0.1, x, y) for x, y in holes]
    rings["chute_lower"] = [turn * tube(1.6 + 3, 1.65, z - chute.JOINT + 0.1, z - 0.1, x, y) for x, y in holes]
    keys += [turn * cyl(1.6, z - chute.JOINT - 100, z - chute.JOINT - 4.5, x, y) for x, y in holes]
    for kind, some in rings.items():
        shell, = of(parts, kind)
        assert an.filled(shell, [_solid(r) for r in some]), kind
    assert len(keys) == 4 * cfg.levels
    assert an.interferences([_solid(k) for k in keys], parts) == []


@pytest.mark.parametrize("name,level", LEVELS)
def test_clips_hold_the_bins(name, level):
    """Flat on its shelf a bin can neither fly out nor turn; its floor is smooth."""
    cfg = PRESETS[name]
    face, _ = bin_pattern(cfg, level)
    assert not face.inner_wires()
    drum = solids(cfg, "drum", angle=0.0)
    clips = of(drum, "bin_clip")
    assert len(clips) == cfg.bin_count and not [s for s in solids(cfg) if "rib" in s.kind]
    mine = next(s for s in drum if s.label == f"bin_L{level}_1")
    a, low = radians(bin_centers(cfg, level)[0]), cfg.level_z(level)
    near = [s for s, b in an._boxes(clips) if abs(b[2] + 5.8 - low) < 1]
    assert len(near) == cfg.bin_counts[level - 1]
    assert an.interferences([mine], near) == []
    for moved in (Pos(cos(a), sin(a), 0), Rot(0, 0, 1.5), Rot(0, 0, -1.5)):
        assert an.interferences([_solid(moved * mine)], near)
        assert an.interferences([_solid(Pos(0, 0, 5) * moved * mine)], near) == []


def test_shelves_are_clamped_between_hub_and_ring(cfg):
    """Shelves of 6 mm on a wide flange, with six M5 under the bins that hold both halves."""
    drum = solids(cfg, "drum", angle=0.0)
    journal, = of(drum, "bottom_journal")
    hubs, rings, halves = of(drum, "shelf_hub"), of(drum, "shelf_clamp_ring"), of(drum, "shelf_half")
    assert (len(hubs), len(rings), len(halves)) == (cfg.levels - 1, cfg.levels, 2 * cfg.levels)
    for level in range(1, cfg.levels + 1):
        z, = {round(h.bounding_box().max.Z, 4) for h in halves if abs(h.bounding_box().max.Z - cfg.level_z(level)) < 0.1}
        shelf = [h for h in halves if abs(h.bounding_box().max.Z - z) < 0.01]
        assert len(shelf) == 2 and all(h.bounding_box().size.Z == pytest.approx(6.0) for h in shelf)
        under = journal if level == cfg.levels else next(h for h in hubs if abs(h.bounding_box().max.Z - z + 6) < 0.01)
        assert an.filled(under, [_solid(tube(55, 42, z - 11.5, z - 6.1))])  # all round, right under the wood
        ring, = [r for r in rings if abs(r.bounding_box().min.Z - z) < 0.01]
        assert ring.bounding_box().size.X == pytest.approx(80, abs=0.01)
        bolts = [s for s in drum if s.kind == "m5_cap_20" and z - 25 < s.center().Z < z + 5 and abs(hypot(s.center().X, s.center().Y) - 33) < 0.1]
        assert len(bolts) == 6 and hypot(33) + 4.3 < cfg.bin_back_radius
        assert sorted(sum(an._boxes([b])[0][1][1] > 0 for b in bolts) for _ in "x") == [3]


def test_cradle_stands_on_one_half_of_the_plate(cfg):
    """All four slots of the mini helix are in the right half, under its stringers, and neither of these crosses the seam."""
    def slots(half):
        return [w for w in birch(cfg)[half].inner_wires() if sum(e.length for e in w.edges()) == pytest.approx(2 * 3.14159 * 1.6 + 20, abs=0.01)]
    assert len(slots("feeder_plate_right")) == 4 and not slots("feeder_plate_left")
    assert all(b[0] > frame.SEAM + 5 for _, b in an._boxes(of(solids(cfg, "feeder"), "stringer")))


@pytest.mark.parametrize("name,level", FLAPS)
def test_flap_overlaps_its_lip(name, level):
    """Open, its end lies over the root of the lip: no gap to fall into, and the way leads down."""
    cfg = PRESETS[name]
    turn = Location((0, 0, 0), (0, 0, -cfg.chute_angle))
    parts = [s.moved(turn) for s in solids(cfg, "chute", flap=level)]
    (flap,), (sill,) = of(parts, f"flap_panel_{level}"), of(parts, f"sill_{level}")
    end, root = flap.bounding_box().min.X, sill.bounding_box().max.X
    assert end <= cfg.chute_near + cfg.chute_wall - 2.0 and root >= cfg.chute_near + cfg.chute_wall - 1e-6
    for x in (end + 0.05, end + 0.6):  # the end of the flap is higher than the lip under it
        column = _solid(box(x - 0.02, x + 0.02, -5, 5, cfg.ramp_z(level, x) - 8, cfg.ramp_z(level, x) + 20))
        over, below = column.intersect(flap)[0].bounding_box(), column.intersect(sill)[0].bounding_box()
        assert over.min.Z >= below.max.Z and over.max.Z - below.max.Z < 6


# Guardrails for the fast checkers ------------------------------------------------------

def test_self_check_catches_real_clash():
    """Up to v0.18 the check of a list against itself compared nothing."""
    a, b, c = (_solid(box(x, x + 10, 0, 10, 0, 10)) for x in (0, 9.85, 30))
    assert an.self_interferences([a, c]) == []
    assert len(an.self_interferences([a, b, c])) == 1
    assert an.filled(a, [_solid(box(1, 9, 1, 9, 1, 9))]) and not an.filled(a, [_solid(box(1, 10.1, 1, 9, 1, 9))])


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
             "bin_45deg_cardboard": 8, "bin_22p5deg_cardboard": 16, "birch_6mm_1": 1, "bin_clip": cfg.bin_count, "shelf_clamp_ring": cfg.levels, "shelf_hub": cfg.levels - 1, "usb_c_panel": 1, "corner_bracket": kinds.count("corner_bracket"), "m5_tnut": kinds.count("t_slot_screw")}
    assert {k: qty.get(k) for k in names} == names
    assert qty.get("e_pca9685", 0) == cfg.levels - 2 and qty.get("bin_30deg_cardboard", 0) == (12 if cfg.levels == 3 else 0)
    assert all(r["order"] >= r["qty"] > 0 and r["unit_eur"] > 0 for r in v["rows"])
    assert v["totals"]["order_eur"] >= v["packs"]["pack_eur"] >= v["packs"]["further_eur"] > 0
    assert all("bin_clip" not in line["rows"] for line in (*v["packs"]["lines"], *v["packs"]["further"]))
    if cfg.levels == 3:
        assert any("birch_6mm_10" in line["rows"] for line in v["packs"]["lines"])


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
                axes[kind] = (axis.position - (0, 0, cfg.feeder_plate_top), way)

        def turned(kind, angle):
            rel, way = axes[kind]
            at = rel + (0, 0, cfg.feeder_plate_top)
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
        assert {p.stem for p in paths if p.parent.name == name} >= {f"tinysorter_{name}", "bin_45deg_cardboard", "bin_22p5deg_cardboard", "birch_6mm_1", "calibration_6mm"}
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
    assert list(data["SCENES"]) == list(PRESETS) and [s["flaps"] for s in data["SCENES"].values()] == [2, 1]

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
