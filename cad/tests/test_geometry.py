"""Checks on the real solids: interference, clearances, retention, physics and exports."""

import base64
import json
import re
import struct
import subprocess
import sys
from collections import Counter
from functools import lru_cache
from importlib.resources import files
from itertools import combinations
from math import atan2, cos, degrees, hypot, pi, radians, sin, tan

import ezdxf
import pytest
from build123d import Axis, Box, Compound, Edge, GeomType, Location, Plane, Pos, Vector, Vertex, extrude, import_step
from nanocct.OSD import OSD_ThreadPool

from tinysorter_cad import analysis, bom, short_helical as short, thumbs
from tinysorter_cad.assembly import SUBASSEMBLIES, build_sorter, sub
from tinysorter_cad.bins import (
    bin_centers, bin_panels, bin_solids, bottom_spec, flat_sheet, forward_payload, nest, payload,
    upper_spec, write_dxf,
)
from tinysorter_cad.channels import V2_CHANNELS, build_channel, channel_center, channel_names, exit_angle
from tinysorter_cad.chute import (
    build_chute, hinge, hood_roof, hood_throat, joint_z, open_flap_face, set_flaps, sill_low,
)
from tinysorter_cad.core import MATERIALS, MODULES, STOCK_CODE, box, child, cyl, leaves, part
from tinysorter_cad.drum import assembly_gauges, build_drum, deck_sketch, hub, hub_ring_sketches
from tinysorter_cad.export import (
    export_glb, export_step_file, laser_sheets, viewer_scene, write_viewer,
)
from tinysorter_cad.feeder import KEYS_AT, drill_template, feeder_sheets, kits, plate_bolts
from tinysorter_cad.frame import NEMA23_BOLT, SHIM, beside, bracket_z, build_drive, tensioner_axis
from tinysorter_cad.params import FEEDERS as FEEDER_NAMES, PRESETS, SorterConfig

# pytest already runs one process per core; kernel threads on top of that only compete
OSD_ThreadPool.DefaultPool_s().Init(1)

CFG = PRESETS["c1_c4"]
SHORT = [name for name in PRESETS if name != "c1_c4"]  # the three lift-off cartridges
STAVE, CAPPED, ROLLED = (PRESETS[name] for name in SHORT)
STATIONARY = [n for n in SUBASSEMBLIES if n != "drum"]


TALL = CFG.with_(upper_bin_angles=(45, 45, 45))  # the 3+1 machine
LEVELS = (1, 2)


def solids(sorter, *names):
    return [s for n in names for s in leaves(sub(sorter, n))]


def by_label(node, label):
    return next(s for s in leaves(node) if s.label == label)


def _close(a, b, limit: float) -> bool:
    ba, bb = a.bounding_box(optimal=False), b.bounding_box(optimal=False)
    if (ba.min.X > bb.max.X + limit or bb.min.X > ba.max.X + limit
            or ba.min.Y > bb.max.Y + limit or bb.min.Y > ba.max.Y + limit
            or ba.min.Z > bb.max.Z + limit or bb.min.Z > ba.max.Z + limit):
        return False
    return a.distance_to(b) < limit


@lru_cache(maxsize=None)
def _drive_at(shift: float = 0.0) -> Compound:
    return build_drive(CFG.with_(motor_shift=shift))


@lru_cache(maxsize=1)
def _own_chute():
    return build_chute(CFG)


def posed_chute(level=None, angle=None):
    """One chute per process at its own origin, posed anew for every test."""
    chute = _own_chute()
    set_flaps(CFG, chute, level, angle)
    return chute


@pytest.fixture(scope="session", params=list(PRESETS))
def variant(request):
    return request.param


# Interference ------------------------------------------------------------

@pytest.mark.parametrize("angle", [-30, -22.5, -15, -7.5, 0, 7.5, 22.5])
def test_drum_never_touches_the_fixed_machine(angle):
    """Every flap closed, then each one open. An open flap is the only part that moves, so it
    alone is checked again."""
    sorter = build_sorter(CFG, angle)
    drum = solids(sorter, "drum")
    assert analysis.interferences(drum, solids(sorter, *STATIONARY)) == []
    for level in LEVELS:
        chute = sub(build_sorter(CFG, angle, level), "chute")
        flap = [s for n in ("flap", "linkage") for s in leaves(child(chute, f"{n}_{level}"),
                                                              chute.location)]
        assert flap[0].bounding_box().size.X > 80, "the flap did not open"
        assert analysis.interferences(drum, flap) == []


def test_interference_check_detects_a_real_clash():
    """Positive control. At 0 deg the bin walls point at the hoods, 4.2 mm away."""
    sorter = build_sorter(CFG, 0)

    def hits(shift):
        chute = [s.moved(Location((-shift, 0, 0))) for s in solids(sorter, "chute")]
        return {b[:4] for _, b, _ in analysis.interferences(solids(sorter, "drum"), chute)}

    assert hits(3) == set()
    assert "hood" in hits(6)


def test_joint_really_turns_the_drum():
    def spot(angle):
        drum = sub(build_sorter(CFG, angle), "drum")
        return next(s for s in leaves(drum) if s.label == "locator_outer_1").center()

    start = spot(0)
    assert (start.rotate(Axis.Z, 22.5) - spot(22.5)).length < 1e-6
    assert (start - spot(22.5)).length > 50


@pytest.mark.parametrize("name", STATIONARY)
def test_fixed_parts_do_not_overlap(variant, name):
    cfg = PRESETS[variant]
    sorter = build_sorter(cfg, open_flap=2)
    parts = solids(sorter, name)
    assert analysis.self_interferences(parts) == []
    for other in STATIONARY[STATIONARY.index(name) + 1:]:
        assert analysis.interferences(parts, solids(sorter, other)) == [], other


@pytest.mark.parametrize("angle", [45, 60, 90])
def test_bin_panels_and_hub_fit_together(angle):
    parts = list(bin_solids(CFG, upper_spec(CFG, angle)))
    first, second = bin_centers(angle)[:2]
    here = [s.moved(Location((0, 0, 0), (0, 0, first))) for s in parts]
    neighbour = [s.moved(Location((0, 0, 0), (0, 0, second))) for s in parts]
    assert analysis.self_interferences(here) == []
    assert analysis.interferences(here, [*neighbour, *leaves(hub(CFG))]) == []


@pytest.mark.parametrize("angle", [30, 45, 60, 90])
def test_bottom_bin_panels_fit_together(angle):
    parts = bin_solids(CFG, bottom_spec(CFG.with_(bottom_bin_angle=angle)))
    assert analysis.self_interferences(parts) == []


@pytest.mark.parametrize("angle", [45, 60])
def test_optional_tilted_floor_still_fits(angle):
    cfg = CFG.with_(bin_floor_tilt=5)
    parts = bin_solids(cfg, upper_spec(cfg, angle))
    assert analysis.self_interferences(parts) == []
    floor = next(s for s in parts if s.label == "floor").bounding_box()
    assert floor.min.Z > CFG.bin_floor_z - 0.6 and floor.size.Z > 7


def test_foam_is_optional_and_never_on_the_bottom_back_wall():
    assert CFG.eva_thickness == 0
    for spec in (upper_spec(CFG, 45), bottom_spec(CFG)):
        assert all(s.label != "eva_pad" for s in bin_solids(CFG, spec))
    lined = CFG.with_(eva_thickness=4)
    spec = bottom_spec(lined)
    parts = bin_solids(lined, spec)
    pad = next(s for s in parts if s.label == "eva_pad")
    assert pad.bounding_box().size.Z == pytest.approx(4)  # lies flat on the floor
    assert pad.bounding_box().max.Z < 12
    assert analysis.interferences([pad, payload(lined, spec)], [s for s in parts if s is not pad]) == []


# Bin retention -----------------------------------------------------------

def _shifted_bin(out, up):
    turn = Location((0, 0, 0), (0, 0, bin_centers(45)[0])) * Location((out, 0, up))
    return [s.moved(turn) for s in bin_solids(CFG, upper_spec(CFG, 45))]


def test_hooks_hold_until_the_bin_is_lifted():
    fixed = list(leaves(hub(CFG)))
    for up in (0, 8):
        hits = analysis.interferences(_shifted_bin(4, up), fixed)
        assert any("hook_ring" in b for _, b, _ in hits), f"free to slide out at lift {up}"
    for out in (0, 4, 30, 90):
        assert analysis.interferences(_shifted_bin(out, 11), fixed) == []
    assert 9 <= CFG.hook_drop <= 11


def test_there_is_headroom_to_lift_a_bin():
    above = [s.moved(Location((0, 0, CFG.level_pitch))) for s in leaves(hub(CFG))]
    above += [s.moved(Location((0, 0, CFG.level_pitch))) for s in _shifted_bin(0, 0)]
    assert analysis.clearance(_shifted_bin(0, 11), above) > 15
    # and it comes straight out from under the level above
    for out in (30, 60, 110):
        assert analysis.clearance(_shifted_bin(out, 11), above) > 10


def test_bin_weight_rests_on_the_ledge_not_on_the_hook():
    parts, ring = _shifted_bin(0, 0), by_label(hub(CFG), "hub_hook_ring")
    ledge = by_label(hub(CFG), "hub_ledge")
    assert analysis.clearance(parts, [ledge]) < 1e-6
    sides = [s for s in parts if s.label.startswith("side")]
    assert all(s.moved(Location((0, 0, -0.4))).distance_to(ring) > 0 for s in sides)


# Chute -------------------------------------------------------------------

def test_chute_is_a_straight_90_mm_column_down_to_the_bottom_bin():
    """No narrowing with every flap closed, and nothing but the bin floor below."""
    sorter = build_sorter(CFG, CFG.bottom_index_deg)
    column = analysis.drop_stream(CFG)
    everything = solids(sorter, "frame", "shaft_and_drive", "drum", "chute")
    assert analysis.interferences([column], everything) == []
    below = column.moved(Location((0, 0, -1)))
    below.label = "stream"
    assert {b for _, b, _ in analysis.interferences([below], everything)} == {"floor"}


def test_drop_column_clears_the_30_deg_dividers():
    """Plane geometry first, then the solids. The tight corner is the innermost drop edge."""
    x, y = CFG.chute_x - CFG.chute_inner / 2, CFG.chute_inner / 2
    h = radians(15)
    expected = x * sin(h) - y * cos(h) - (CFG.bin_gap / 2 + CFG.ply)
    measured = analysis.stream_to_divider(CFG)["measured_mm"]
    assert expected == pytest.approx(1.95, abs=0.01)
    assert measured == pytest.approx(expected, abs=0.01)
    # the same drop column does not fit a 30 deg bin at the radius of the upper levels
    upper = 150 * sin(h) - y * cos(h) - (CFG.bin_gap / 2 + CFG.ply)
    assert upper < 0


@pytest.mark.parametrize("level", LEVELS)
def test_open_flap_rests_on_the_outer_wall(level):
    chute = posed_chute(level)
    flaps = {c.label: next(leaves(c)) for c in chute.children if c.label.startswith("flap")}
    wall = by_label(chute, "chute_upper_outer_wall")
    gaps = {name: f.distance_to(wall) for name, f in flaps.items()}
    assert 0 < gaps.pop(f"flap_{level}") < 0.5
    assert all(gap > 85 for gap in gaps.values())
    # bottom hinged: the open tip stays above the hinge, sloping towards the drum
    bb = flaps[f"flap_{level}"].bounding_box()
    x, z = hinge(CFG, level)
    assert bb.max.X > x + 80 and bb.min.Z > z - 4 and bb.max.Z > z + 70
    # the sliding face, measured between its ends, is about as steep as the lip that follows
    (x0, z0), (x1, z1) = open_flap_face(CFG)
    assert (z1 - z0) / (x1 - x0) == pytest.approx(tan(radians(CFG.flap_slope)), rel=1e-3)
    assert 38 <= CFG.lip_slope <= 42 and 0 <= CFG.flap_slope - CFG.lip_slope <= 3


def test_reposing_is_repeatable():
    for flap in (1, 2, None):
        chute = sub(build_sorter(CFG, 10, flap), "chute")
        assert chute.bounding_box().min.Z == pytest.approx(CFG.chute_bottom_z, abs=0.01)
        assert chute.location.position.X == pytest.approx(CFG.chute_x)


def test_shingle_lip_hides_the_gap():
    """The lip laps over the rim of the bin, and the nose of the open flap laps over the lip."""
    sorter = build_sorter(CFG, open_flap=2)
    panel = next(p for p in bin_panels(CFG, upper_spec(CFG, 45)) if p.name == "front_1")
    wall = panel.solid(CFG.ply).bounding_box()
    chute = sub(sorter, "chute")
    lip = by_label(child(chute, "hood_2"), "hood_lip").moved(chute.location)
    assert wall.max.Z == pytest.approx(CFG.bin_front_height, abs=0.05)  # no tab above the rim
    box_ = lip.bounding_box()
    assert 10 <= wall.max.X - CFG.lip_tip_x <= 15
    assert box_.min.X == pytest.approx(CFG.lip_tip_x, abs=0.01)
    assert 5 <= box_.min.Z - CFG.level_z(2) - wall.max.Z <= 6

    # Shingle at the hinge: walking down the slide there is no gap in plan and no step up
    flap = by_label(child(chute, "flap_2"), "flap_panel").moved(chute.location)
    nose = flap.bounding_box().min.X
    assert box_.max.X - nose >= 2.5, "the flap does not reach over the lip"

    def top(solid, x):
        return max(v.Z for v in solid.intersect(Axis((x, 0, 2000), (0, 0, -1))).vertices())

    assert 2 < top(flap, nose + 0.05) - top(lip, nose + 0.05) < 7
    heights = [max(top(s, x) for s in (flap, lip) if s.bounding_box().min.X < x < s.bounding_box().max.X)
               for x in [CFG.lip_tip_x + 0.5 + k for k in range(120)]]
    assert all(b > a for a, b in zip(heights, heights[1:]))
    # the chute mouth dips below the rim of the bottom bin
    rim = max(s.bounding_box().max.Z for s in solids(sorter, "drum") if s.label == "front_1"
              and s.center().Z < CFG.lowest_upper_z)
    assert 10 <= rim - sub(sorter, "chute").bounding_box().min.Z <= 15


@pytest.mark.parametrize("level", LEVELS)
def test_hood_encloses_the_window(level):
    """From any point over the lip, straight up and both ways sideways end in the hood.
    The feeder plate closes the top of the first one."""
    sorter = build_sorter(CFG)
    chute, plate = sub(sorter, "chute"), by_label(sorter, "feeder_plate")
    hood = [s for s in leaves(child(chute, f"hood_{level}"), chute.location)
            if s.label.startswith("hood")]
    assert len(hood) == 5 and {s.mat for s in hood} == {"ply"}
    z0 = CFG.level_z(level)
    for x in (CFG.lip_tip_x - 7, CFG.lip_tip_x + 1, 165, 180):
        for y in (-43, 0, 43):
            lip = CFG.lip_tip_z + max(0, x - CFG.lip_tip_x) * tan(radians(CFG.lip_slope))
            start = Vector(x, y, z0 + lip + 20)
            for way in (Vector(0, 0, 150), Vector(0, 100, 0), Vector(0, -100, 0)):
                ray = Edge.make_line(start, start + way)
                lid = [plate] if level == 1 and way.Z else []
                assert min(ray.distance_to(s) for s in hood + lid) < 1e-6, (x, y, way)
    # and the plate over the closed flap leaves no open window above the lip
    flap = next(leaves(child(chute, f"flap_{level}"), chute.location)).bounding_box()
    assert max(s.bounding_box().max.Z for s in hood) >= min(flap.max.Z, CFG.under_plate) - 0.25
    # The roof is one straight board that leaves the chute wall and ends over the lip
    roof, under = hood_roof(CFG)
    assert len(roof) == 2 and roof[-1][0] < CFG.lip_tip_x
    assert 48 + 6 <= hood_throat(CFG) <= 48 + 8
    # the sill of each mouth reaches down to the closed flap below: no recess to catch a piece
    if level < CFG.upper_levels:
        below = next(leaves(child(chute, f"flap_{level + 1}"), chute.location)).bounding_box()
        sill = by_label(child(chute, f"hood_{level}"), "hood_sill").bounding_box()
        assert 0 < sill.min.Z - below.max.Z < 1.5


@pytest.mark.parametrize("angle", [0, 7.5, 11.25, 22.5])
def test_running_clearance(angle):
    sorter = build_sorter(CFG, angle, 2)
    drum, chute = solids(sorter, "drum"), solids(sorter, "chute")
    assert analysis.clearance(drum, chute, 4.2) >= 4
    # the lip region, where pieces cross: hood below the bins of the next level
    z = CFG.level_z(2)
    zone = box(100, 183, -60, 60, z, z + CFG.level_pitch - 1)
    lip = [p for s in chute if s.label.startswith("hood")
           for p in (s.intersect(zone) or [])]
    own = [s for s in drum if z - 1 < s.bounding_box().min.Z < z + 20]
    assert lip and analysis.clearance(own, lip, 5.2) >= 5


def test_45_deg_mouth_clears_the_chute_by_20_mm_per_side():
    assert analysis.bin_mouth(CFG)["margin_vs_96mm_chute"] >= 20


# Passability: a solid ball is carried along the whole way of a piece ------------

def _machine(cfg, angle, flap, *names):
    return solids(build_sorter(cfg, angle, flap), *names)


@pytest.mark.parametrize("flight", [0.0, 1.5], ids=["rolls over the lip", "flies off the lip"])
@pytest.mark.parametrize("level", LEVELS)
def test_sphere_passability_upper_levels(level, flight):
    """48 mm: down the chute, over the open flap, through the closed mouth, onto the bin floor."""
    machine = _machine(CFG, CFG.upper_index_deg, level, "frame", "shaft_and_drive", "drum", "chute")
    path = analysis.ball_path_upper(CFG, level, 48, flight=flight)
    hits, gap = analysis.ball_passage(path, 48, machine)
    assert hits == [] and gap > 0.05
    assert max((b - a).length for a, b in zip(path, path[1:])) <= 4.001
    assert path[0].Z == CFG.feeder_plate_top
    seat = CFG.level_z(level) + CFG.bin_floor_z + CFG.ply + 24
    assert path[-1].Z == pytest.approx(seat, abs=0.2) and 99 < path[-1].X < 110


def test_sphere_passability_detects_a_blocked_mouth():
    """Positive controls: a 60 mm ball is wider than the mouth, and a 48 mm ball meets a brick that
    is stuck on the lip or a flap that did not open."""
    machine = [s for s in _machine(CFG, CFG.upper_index_deg, 2, "chute") if s.label.startswith("hood")]
    assert analysis.ball_passage(analysis.ball_path_upper(CFG, 2, 60), 60, machine)[0]
    path, x = analysis.ball_path_upper(CFG, 2, 48), CFG.lip_tip_x + 10
    brick = box(x, x + 8, -8, 8, CFG.level_z(2) + CFG.lip_tip_z, CFG.level_z(2) + CFG.lip_tip_z + 18)
    brick.label = "brick"
    assert analysis.ball_passage(path, 48, [brick])[0]
    shut = [s for s in _machine(CFG, CFG.upper_index_deg, None, "chute") if s.label == "flap_panel"]
    assert analysis.ball_passage(path, 48, shut)[0]


def test_sphere_passability_bottom_level():
    """80 mm: straight down the 90 x 90 chute to the floor of a 30 deg bottom bin."""
    machine = _machine(CFG, CFG.bottom_index_deg, None, "frame", "shaft_and_drive", "drum", "chute")
    path = analysis.ball_path_bottom(CFG, 80)
    hits, gap = analysis.ball_passage(path, 80, machine)
    assert hits == [] and gap > 0.05
    assert path[-1].Z == pytest.approx(CFG.deck_top + 7 + 40, abs=0.2)


@pytest.mark.parametrize("name", SHORT)
def test_sphere_passability_into_c2(name):
    """80 mm: through the whole helix, over the lip, under the camera ring and down to the far side of C2."""
    cfg = PRESETS[name]
    feeder = sub(build_sorter(cfg), "feeder")
    machine = [s for c in feeder.children if c.label not in ("c4", "c3_stand") for s in leaves(c, feeder.location)]
    assert {"C2_stator", "C2_camera_ring", "C3_camera_ring"} <= {s.label for s in machine}
    path = analysis.ball_path_discharge(cfg, 80, 8)
    hits, gap = analysis.ball_passage(path, 80, machine)
    assert hits == [] and gap > 0.03
    # landing: inside the rim, with most of a turn ahead of it before the exit to C3
    c2 = channel_center(cfg, "C2") + Vector(cfg.chute_x, 0, 0)
    end = path[-1] - Vector(c2.X, c2.Y, 0)
    assert hypot(end.X, end.Y) + 40 < cfg.channel_od / 2 - 3
    assert end.Z - 40 == pytest.approx(cfg.feeder_plate_top + c2.Z + 18, abs=0.2)
    # positive control: 30 mm further back over the rim the stator is in the way
    out = Vector(end.X, end.Y, 0).normalized() * 30
    stator = [s for s in machine if s.label == "C2_stator"]
    assert analysis.ball_passage([p + out for p in path[-12:]], 80, stator)[0]


def test_travel_round_the_channels_is_close_to_v2():
    """The longer a piece rides, the more time the cameras have to see it alone."""
    v2 = analysis.channel_travel(CFG)
    assert v2 == {"C2": 255, "C3": 255, "C4": 279}
    for cfg in (STAVE, CAPPED, ROLLED):
        ours = analysis.channel_travel(cfg)
        assert ours["C2"] >= 255 and ours["C3"] >= 250 and ours["C4"] >= 270, ours


# Chute: joints, fastening, flaps and linkage ----------------------------------------

def by_label_in(solids_, label):
    return next(s for s in solids_ if s.label == label)


def test_chute_panels_lock_together():
    """Every joint: the tabs lie in their slots with no more play than the fit, never in contact."""
    chute = posed_chute()
    walls = {s.label: s for s in leaves(child(chute, "chute_walls"))}
    pairs = [(walls[f"chute_{half}_side_{side}"], walls[f"chute_{half}_{wall}"])
             for half, wall in (("upper", "outer_wall"), ("lower", "outer_wall"), ("lower", "inner_wall"))
             for side in ("left", "right")]
    for level in LEVELS:
        hood = {s.label: s for s in leaves(child(chute, f"hood_{level}"))}
        cheeks = hood["hood_cheek_left"], hood["hood_cheek_right"]
        pairs += [(c, hood[p]) for c in cheeks for p in ("hood_roof", "hood_lip", "hood_sill")]
        pairs += [(w, hood["hood_sill"]) for w in (walls["chute_upper_side_left"], walls["chute_upper_side_right"])]
    for a, b in pairs:
        assert analysis.common_volume(a, b) < 1e-3
        assert a.distance_to(b) <= CFG.joint_fit + 0.02, (a.label, b.label)
        # a tab really is inside: pulling the parts 2 mm apart along the tab does not free it,
        # moving them across it does clash
        assert analysis.common_volume(a, b.moved(Location((0, 0, 1)))) > 1, (a.label, b.label)
    for s in walls.values():
        if s.label.startswith("m3"):
            continue
        assert min(s.bounding_box().size) >= 3 - 1e-6


def test_chute_is_bolted_to_the_plate_and_to_the_post():
    sorter = build_sorter(CFG)
    chute = sub(sorter, "chute")
    mounts = list(leaves(child(chute, "chute_mounts"), chute.location))
    plate, post = by_label(sorter, "feeder_plate"), by_label(sorter, "chute_post")
    walls = [s for s in leaves(child(chute, "chute_walls"), chute.location) if s.label.startswith("chute")]
    screws = [s for s in mounts if s.label.startswith("m3_csk")]
    for name in ("chute_flange_left", "chute_flange_right"):
        flange = by_label_in(mounts, name)
        assert flange.distance_to(plate) < 1e-6
        both = [s for s in screws if s.distance_to(flange) < 0.2]
        assert sum(s.distance_to(plate) < 0.2 for s in both) == 2
        assert sum(min(s.distance_to(w) for w in walls) < 0.2 for s in both) == 2
    for name, count in (("chute_bracket_1", 4), ("chute_bracket_2", 2)):  # the first clamps the joint
        bracket = by_label_in(mounts, name)
        assert bracket.distance_to(post) < 0.3
        assert sum(s.distance_to(bracket) < 0.2 for s in screws) == count
    assert sum(s.label.startswith("t_slot") and s.distance_to(post) < 0.5 for s in mounts) == 2


def test_chute_comes_out_without_loosening_the_frame():
    """Bins off, mounting screws out, joint left alone: down below the top beams, sideways past the post, in and out."""
    sorter = build_sorter(CFG)
    loose = ("m3", "t_slot")
    chute = [s for s in solids(sorter, "chute") if not s.label.startswith(loose)]
    fixed = solids(sorter, "frame", "shaft_and_drive")
    fixed += [s for s in solids(sorter, "drum") if s.label.startswith(("hub", "shaft", "deck", "bottom"))]
    path = [(0, 0, -10), (0, 0, -20), (0, 0, -32), (0, 20, -32), (0, 45, -32), (-25, 60, -32)]
    path += [(-25, y, -32) for y in range(100, 520, 60)]
    for step in path:
        assert analysis.interferences([s.moved(Location(step)) for s in chute], fixed) == [], step


def test_the_cuff_comes_off_alone():
    """The six lower screws of the joint out, with the bottom bins off: down 30 mm, then sideways.
    Upper chute, mouths, splice plates, brackets and upper bins stay where they are."""
    sorter = build_sorter(CFG)
    chute = [s for s in solids(sorter, "chute") if not s.label.startswith("m3")]
    cuff = [s for s in chute if s.label.startswith("chute_lower")]
    assert len(cuff) == 4
    drum = sub(sorter, "drum")
    rest = [s for c in child(drum, "bottom_ring").children if c.label.startswith("bin")
            for s in leaves(c, drum.location)]
    assert analysis.interferences([s.moved(Location((0, 0, -30))) for s in cuff], rest) != []  # so: bins off
    below = CFG.deck_top + CFG.bottom_wall_height + 1
    fixed = [s for s in chute if s not in cuff] + solids(sorter, "frame", "shaft_and_drive")
    fixed += [s for s in solids(sorter, "drum")
              if s.bounding_box().min.Z > below - 1 or s.label.startswith(("shaft", "deck", "bottom", "locator"))]
    path = [(0, 0, -3), (0, 0, -8), (0, 0, -15), (0, 0, -30), *((0, y, -30) for y in range(20, 520, 40))]
    for step in path:
        assert analysis.interferences([s.moved(Location(step)) for s in cuff], fixed) == [], step


def test_chute_joint_is_flush_and_positively_held():
    """Upper chute and cuff butt together, and inside they are one straight 90 x 90 mm bore."""
    walls = {s.label: s for s in leaves(child(posed_chute(), "chute_walls"))}
    joint = joint_z(CFG)
    rim, lowest = CFG.deck_top + CFG.bottom_wall_height, CFG.lowest_upper_z + sill_low(CFG)
    assert rim + 20 < joint < lowest
    for name in ("side_left", "side_right", "outer_wall"):
        upper, lower = walls[f"chute_upper_{name}"], walls[f"chute_lower_{name}"]
        assert upper.bounding_box().min.Z == pytest.approx(joint, abs=1e-6)
        assert upper.distance_to(lower) < 1e-6 and analysis.common_volume(upper, lower) < 1e-3
    # no step: one plank as wide as the bore touches both halves all along and enters neither
    h = CFG.chute_inner / 2
    bore = box(-h, h, -h, h, joint - 15, joint + 8)
    for s in walls.values():
        assert analysis.common_volume(bore, s) < 1e-3, s.label
    for z in (joint - 0.5, joint + 0.5):
        half = "upper" if z > joint else "lower"
        for name in (f"{half}_side_left", f"{half}_side_right", f"{half}_outer_wall", "lower_inner_wall"):
            slice_ = box(-h, h, -h, h, z - 0.1, z + 0.1)
            gap = slice_.distance_to(walls[f"chute_{name}"])
            assert gap < 1e-6, (name, z)
    # positive hold: a splice plate over each side, four bolts in it, two in either half
    for side in ("left", "right"):
        plate = walls[f"chute_splice_{side}"]
        screws = [s for s in leaves(child(posed_chute(), "chute_walls")) if s.label.startswith("m3_csk")
                  and s.distance_to(plate) < 0.2]
        assert len(screws) == 4
        for half in ("upper", "lower"):
            wall = walls[f"chute_{half}_side_{side}"]
            assert plate.distance_to(wall) < 1e-6
            assert sum(s.distance_to(wall) < 0.2 for s in screws) == 2
    # the cuff passes the rim of the bottom bins with the section it always had
    cut = [walls[f"chute_lower_{n}"].intersect(box(-60, 60, -60, 60, rim - 1, rim))[0].bounding_box()
           for n in ("side_left", "side_right", "outer_wall", "inner_wall")]
    assert max(b.max.Y for b in cut) == pytest.approx(48) and min(b.min.Y for b in cut) == pytest.approx(-48)
    assert max(b.max.X for b in cut) == pytest.approx(48)
    assert hypot(CFG.chute_x + 48, 48) + CFG.chute_ring_clearance <= CFG.bottom_ring_outer_radius


@pytest.mark.parametrize("level", LEVELS[::-1])
def test_a_mouth_slides_off_towards_the_drum(level):
    """Four nuts off and the flap open, it comes away past the bushings, the rod and the crank. From
    the bottom up, because each roof covers the joint with the sill above."""
    chute = posed_chute(level)
    hood = [s for s in leaves(child(chute, f"hood_{level}")) if s.label.startswith("hood")]
    off = [f"hood_{k}" for k in range(level, CFG.upper_levels + 1)]
    rest = [s for c in chute.children if c.label not in off for s in leaves(c)]
    for out in (1, 3, 6, 10, 15, 25, 40, 60):
        assert analysis.interferences([s.moved(Location((-out, 0, 0))) for s in hood], rest) == [], out


@pytest.mark.parametrize("angle", [0, 12, 24, 36, None], ids=str)
def test_flap_and_linkage_move_freely(angle):
    """From closed to fully open (None) nothing touches, and the pins of horn and crank stay one
    pushrod apart."""
    chute = posed_chute(2, angle)
    moving = [*leaves(child(chute, "flap_2")), *leaves(child(chute, "linkage_2"))]
    rest = [s for c in chute.children if c.label not in ("flap_2", "linkage_2") for s in leaves(c)]
    assert analysis.self_interferences(moving) == analysis.interferences(moving, rest) == []
    screws = [s for s in moving if s.label.startswith("m3_cap_12")]  # crank pin and horn pin
    apart = screws[1].center() - screws[0].center()
    assert (apart.X, apart.Y, apart.Z) == pytest.approx((CFG.servo_offset, 0, 0), abs=1e-6)
    rod = by_label_in(moving, "pushrod")
    assert all(s.distance_to(rod) < 0.1 for s in screws)


def test_pivot_is_a_3_mm_rod_in_7_mm_seats():
    chute = posed_chute()
    rod = by_label(child(chute, "flap_2"), "pivot_rod")
    assert rod.bounding_box().size.X == pytest.approx(3) and rod.bounding_box().size.Y > 96 + 10
    x, z = hinge(CFG, 2)
    for name in ("chute_upper_side_left", "chute_upper_side_right"):
        side = by_label(chute, name)
        bore = [f for f in side.faces().filter_by(GeomType.CYLINDER)
                if hypot(f.axis_of_rotation.position.X - x, f.axis_of_rotation.position.Z - z) < 0.01]
        assert [round(f.radius * 2, 2) for f in bore] == [7.1]
        # a 683ZZ bearing, 3 x 7 x 3 mm, drops into the same seat
        bearing = Plane(origin=(x, side.bounding_box().min.Y, z), z_dir=(0, 1, 0)) * cyl(3.5, 0, 3)
        assert analysis.common_volume(bearing, side) < 1e-3
    assert len(list(leaves(child(chute, "bushings")))) == 2 * CFG.upper_levels


def test_flap_edge_cannot_wedge_a_thin_panel():
    """0.5 mm a side, less than the thinnest LEGO panel of about 1.2 mm, held by narrow lands; the
    rebate between them is wider than such a panel, so nothing can jam along the edge."""
    chute = posed_chute()
    flap = by_label(child(chute, "flap_2"), "flap_panel")
    x, z = hinge(CFG, 2)
    for name in ("chute_upper_side_left", "chute_upper_side_right"):
        assert flap.distance_to(by_label(chute, name)) == pytest.approx(0.5, abs=0.01)

    def half_width(px):
        ray = Axis((px, 200, z + 60), (0, -1, 0))
        return max(v.Y for v in flap.intersect(ray).vertices())

    faces = flap.intersect(Plane.XY.offset(z + 60))[0].bounding_box()
    middle = (faces.min.X + faces.max.X) / 2
    assert half_width(faces.min.X + 0.3) == pytest.approx(44.5, abs=0.01)
    assert half_width(faces.max.X - 0.3) == pytest.approx(44.5, abs=0.01)
    assert 45 - half_width(middle) > 1.6


# Shaft and frame ---------------------------------------------------------

def test_2020_shaft_passes_through_the_6807_bearing():
    sorter = build_sorter(CFG)
    shaft = by_label(sorter, "shaft_2020")
    bearing = by_label(sorter, "bearing_6807")
    size = bearing.bounding_box().size
    assert (CFG.bearing_id, round(size.X, 3), round(size.Z, 3)) == (35, 47, 7)
    assert shaft.bounding_box().max.Z > bearing.bounding_box().max.Z
    assert by_label(sorter, "top_collar").distance_to(bearing) == pytest.approx(0.05, abs=0.01)
    assert round(analysis.collar_min_wall(CFG), 2) >= 3.79


def _angles_of_walls(parts):
    """Direction, modulo 180 deg, of the large upright faces of flat radial parts."""
    out = []
    for s in parts:
        normal = s.faces().sort_by(lambda f: f.area)[-1].normal_at()
        assert abs(normal.Z) < 1e-9
        out.append((degrees(atan2(normal.Y, normal.X)) + 90) % 180)
    return out


def test_shaft_slots_lie_on_the_shared_grid_lines():
    """The four T-slots of the shaft, four upper and four bottom dividers and four deck ribs share
    their planes, in the frame of the drum and at every drum angle."""
    for turn in (0, CFG.upper_index_deg, CFG.bottom_index_deg):
        sorter = build_sorter(CFG, turn)
        drum = sub(sorter, "drum")
        shaft = by_label(sorter, "shaft_2020")
        # a slot is open from the surface to 4.3 mm from the axis, but only on its own axis
        for k in range(4):
            a = radians(turn + 90 * k)

            def rod(off, r0):
                p, q = Vector(cos(a), sin(a)), Vector(-sin(a), cos(a)) * off
                return Edge.make_line(p * r0 + q + Vector(0, 0, 300), p * 12 + q + Vector(0, 0, 300))

            assert rod(0, 4.5).distance_to(shaft) > 0.1 and rod(0, 4).distance_to(shaft) < 1e-6
            assert rod(3, 8.5).distance_to(shaft) == pytest.approx(rod(-3, 8.5).distance_to(shaft), abs=1e-6)
            assert rod(3, 8.5).distance_to(shaft) < 0.11
        ribs = list(leaves(child(drum, "bottom_ring", "deck_ribs"), drum.location))
        upper, bottom = ([s for s in leaves(drum) if s.label.startswith("side")
                          and (s.center().Z > CFG.lowest_upper_z) == high] for high in (True, False))
        for parts, each in ((ribs, 1), (upper, 2 * CFG.upper_levels), (bottom, 2)):
            found = _angles_of_walls(parts)
            for line in (0, 90):
                error = [abs((f - turn - line + 90) % 180 - 90) for f in found]
                # both ends of a line through the axis, with one rib or two neighbouring walls each
                assert sum(e < 1e-6 for e in error) == 2 * each, (line, each)


def test_square_bores_are_aligned_with_the_shaft():
    """Four equal flats at 0, 90, 180 and 270 deg in the frame of the drum, on every part."""
    parts = {s.label: s for s in solids(build_sorter(CFG, 0), "drum")}
    names = ["hub_ledge", "hub_step", "hub_hook_ring", "shaft_collar_1", "shaft_collar_2", "bottom_deck",
             "drive_wheel_188t", "shaft_coupler", "top_collar", "magnet_cap"]
    for name in names:
        flats = {}
        for f in parts[name].faces().filter_by(GeomType.PLANE):
            n, c = f.normal_at(), f.center()
            # the nut pocket of the cap splits one flat in two, so its centres lie off the axis
            if abs(n.Z) < 1e-9 and 10 < -n.dot(c) < 10.5 and hypot(c.X, c.Y) < 13:
                flats.setdefault(round(degrees(atan2(-n.Y, -n.X))) % 360, []).append(-n.dot(c))
        assert set(flats) == {0, 90, 180, 270}, name
        reach = [r for group in flats.values() for r in group]
        assert 10 < min(reach) and max(reach) - min(reach) < 1e-6 and max(reach) <= 10.21, name


def test_hook_ring_bridges_are_strong_enough():
    assert analysis.hook_ring_ligament(CFG) >= 6.5


def test_encoder_sits_over_the_magnet():
    for angle in (0, 30):
        sorter = build_sorter(CFG, angle)
        magnet, chip = by_label(sorter, "encoder_magnet"), by_label(sorter, "as5600_chip")
        assert 0.5 <= chip.distance_to(magnet) <= 3  # AS5600 datasheet range
        offset = chip.center() - magnet.center()
        assert (offset.X**2 + offset.Y**2) ** 0.5 < 0.25
        assert magnet.bounding_box().min.Z > by_label(sorter, "shaft_2020").bounding_box().max.Z
        rotor = [s for s in solids(sorter, "drum") if s.label.startswith(("magnet", "encoder"))]
        encoder = [s for s in solids(sorter, "shaft_and_drive") if s.label.startswith("as5600")]
        assert analysis.clearance(rotor, encoder, 5) >= 0.5


def test_index_flag_interrupts_the_optical_sensor_once_per_turn():
    def in_slot(angle):
        sorter = build_sorter(CFG, angle)
        wheel, sensor = by_label(sorter, "drive_wheel_188t"), by_label(sorter, "index_sensor")
        beam = Vector(0, CFG.index_flag_radius - 3, CFG.wheel_z + 1)  # of light, up through the slot
        assert not sensor.is_inside(beam)
        assert all(sensor.is_inside(beam + Vector(0, 0, k)) for k in (-3, 3))
        return wheel.is_inside(beam)

    assert in_slot(0) and not in_slot(15) and not in_slot(180)


def test_ribs_support_the_deck_under_every_bottom_wall():
    drum = sub(build_sorter(CFG), "drum")
    ribs = list(leaves(child(drum, "bottom_ring", "deck_ribs")))
    deck = by_label(drum, "bottom_deck")
    wheel = by_label(drum, "drive_wheel_188t")
    assert len(ribs) == 360 // CFG.bottom_bin_angle
    for rib in ribs:
        assert rib.distance_to(deck) < 1e-6 and rib.distance_to(wheel) < 1e-6
    assert analysis.deck_stiffness_gain(CFG) > 3


def test_base_covers_the_drum():
    sorter = build_sorter(CFG)
    drum, frame = sub(sorter, "drum").bounding_box(), sub(sorter, "frame").bounding_box()
    assert 2 * CFG.frame_half >= 2 * CFG.bottom_ring_outer_radius
    assert frame.min.X < drum.min.X and frame.max.Y > drum.max.Y


def test_sensor_holder_registers_on_the_bearing_housing():
    """Position and height come from the spigot and its seat alone; no measuring."""
    sorter = build_sorter(CFG)
    drive = solids(sorter, "shaft_and_drive")
    holder, housing = by_label_in(drive, "as5600_holder"), by_label_in(drive, "bearing_housing")
    chip, magnet = by_label_in(drive, "as5600_chip"), by_label(sorter, "encoder_magnet")
    assert holder.distance_to(housing) < 1e-6 and analysis.common_volume(holder, housing) < 1e-3
    for push in ((0.3, 0, 0), (-0.3, 0, 0), (0, 0.3, 0), (0, -0.3, 0), (0, 0, -0.2)):
        assert analysis.common_volume(holder.moved(Location(push)), housing) > 1, push
    assert chip.distance_to(magnet) == pytest.approx(CFG.magnet_gap, abs=0.01)
    size = magnet.bounding_box().size
    assert size.X == pytest.approx(8) and size.Z == pytest.approx(2.5)
    # the cap embraces the shaft end and seats on it
    cap, shaft = by_label(sorter, "magnet_cap"), by_label(sorter, "shaft_2020")
    assert cap.distance_to(shaft) < 1e-6 and analysis.common_volume(cap, shaft) < 1e-3
    assert analysis.common_volume(cap.moved(Location((0.3, 0, 0))), shaft) > 1
    assert analysis.common_volume(cap.moved(Location((0, 0, 0), (0, 0, 3))), shaft) > 1
    # with its four screws out, sensor and holder lift over the magnet and leave by the window
    moving = [s for s in drive if s.label.startswith("as5600")]
    still = [s for s in drive if s not in moving and not s.label.startswith(("m3", "m2"))]
    still += solids(sorter, "drum", "frame")
    for step in [(0, 0, 5), (0, 0, 11.3), *((x, 0, 11.3) for x in (15, 40, 70, 110))]:
        assert analysis.interferences([s.moved(Location(step)) for s in moving], still) == [], step


def test_printed_walls_are_thick_enough():
    parts = {s.label: s for s in solids(build_sorter(CFG), "shaft_and_drive", "drum")}
    for name, least in (("bearing_housing", 5.0), ("motor_bracket", 5.0), ("tensioner_slide", 5.0),
                        ("top_collar", 3.79), ("magnet_cap", 4.0)):
        wall, spot = analysis.min_wall(parts[name])
        assert wall >= least, (name, spot)
    # positive control: the 2 mm roof that v0.3 had over the bearing
    thin = box(0, 40, 0, 40, 0, 20) - box(10, 30, 10, 30, 2, 21)
    assert analysis.min_wall(thin)[0] == pytest.approx(2, abs=0.01)


def _printed(cfg):
    """One solid of every printed kind, drum at 0 deg and flaps closed, the feeder in the frame of its kit."""
    found = {s.kind: s for s in solids(build_sorter(cfg, 0), *SUBASSEMBLIES) if s.mat.startswith("print")}
    for kit in kits(cfg).values():
        found |= {s.kind: s.moved(kit.place.inverse()) for s in kit.parts() if s.mat.startswith("print")}
    return found


def test_printed_parts_need_no_supports(variant):
    """Nothing starts over the bed that faces down by more than 45 deg, flat or curved, in the
    orientation that the bill of materials gives for the part."""
    parts = _printed(PRESETS[variant])
    assert set(parts) <= set(analysis.PRINT_ORIENTATION) == set(bom.ON_THE_BED)
    assert ({"drive_pinion", "discharge_guide"} <= set(parts)) == (variant != "c1_c4") and len(parts) >= 14
    for kind, solid in parts.items():
        assert len(solid.solids()) == 1, kind
        assert analysis.unsupported(solid, analysis.PRINT_ORIENTATION[kind]) == [], kind
        if variant == "c1_c4":  # the plain rule once more, face by face
            up = Vector(*analysis.PRINT_ORIENTATION[kind])
            floor = min(v.center().dot(up) for v in solid.vertices())
            assert not [f for f in solid.faces().filter_by(GeomType.PLANE) if f.area > 10
                        and f.normal_at().dot(up) < -0.71 and f.center().dot(up) > floor + 0.8], kind
    # positive controls: the other way up the bracket needs support, and so does a table on one leg
    assert analysis.unsupported(parts["motor_bracket"], (0, 0, 1))
    assert analysis.unsupported(box(-5, 5, -5, 5, 0, 20) + box(-20, 20, -20, 20, 20, 25), (0, 0, 1))
    assert not analysis.unsupported(box(0, 10, 0, 10, 0, 10) - cyl(2, -1, 11, 5, 5), (0, 0, 1))
    pipe = cyl(12, 0, 40).rotate(Axis.X, 90)
    assert analysis.unsupported(pipe, (0, 0, 1)) and not analysis.unsupported(pipe, (0, 1, 0))


@pytest.mark.parametrize("shift", [-9, 0, 9])
def test_motor_slides_along_the_belt(shift):
    """The whole stroke of the slots, 9 mm each way, at both ends and in the middle."""
    assert 8 <= CFG.belt_slot_travel <= 10
    unit = _drive_at(shift)
    drive = list(leaves(unit))
    moving = ("nema23", "motor_bolts", "pulley_20t", "belt_tensioner")
    motor = [s for n in moving for s in leaves(child(unit, n)) if s.label != "m5_cap_40"]
    assert len(motor) == 2 + 8 + 1 + 2  # the last two are the slide of the tensioner and its nut
    around = [s for c in unit.children if c.label not in moving for s in leaves(c)]
    around += [by_label(unit, "m5_cap_40"), *solids(build_sorter(CFG), "frame", "drum")]  # that screw stays put
    assert {"motor_bracket", "base_board", "post_1", "m5_cap_40"} <= {s.label for s in around}
    assert analysis.interferences(motor, around) == analysis.self_interferences(motor) == []
    body, bracket = by_label_in(drive, "motor_body"), by_label_in(drive, "motor_bracket")
    shim = by_label_in(drive, "motor_shim")
    assert body.distance_to(shim) < 1e-6 and shim.distance_to(bracket) < 1e-6  # flat on the shim, and that on the plate
    axis = by_label_in(drive, "motor_shaft").center()
    assert hypot(axis.X, axis.Y) == pytest.approx(CFG.motor_offset * 2**0.5 + shift, abs=0.01)
    assert axis.X == pytest.approx(axis.Y)
    # two nuts lie on the plate, two in the slide, which lies on the plate, and all are on their bolts
    slide = by_label_in(drive, "tensioner_slide")
    assert slide.distance_to(bracket) < 1e-6
    nuts = [s for s in motor if s.label.startswith("m5_nut_")]
    assert sorted(min(s.distance_to(bracket), 1) < 1e-6 for s in nuts) == [False, False, True, True]
    assert sum(s.distance_to(slide) < 1e-6 for s in nuts) == 2
    for n in nuts:
        bolt = min((s for s in motor if s.label.startswith("m5_cap_")), key=n.distance_to)
        assert bolt.bounding_box().min.Z < n.bounding_box().min.Z  # through the whole nut
    # the shaft holds the pulley over the full width of the belt
    shaft, belt = by_label_in(drive, "motor_shaft"), by_label_in(drive, "gt2_belt")
    assert shaft.bounding_box().min.Z < belt.center().Z - 3


def test_motor_slots_end_where_they_should():
    """Positive control: 2 mm past the stroke the bolts run into the bracket and the pilot into the shim."""
    still = [by_label(build_sorter(CFG), n) for n in ("motor_bracket", "motor_shim")]
    for way in (-1, 1):
        drive = _drive_at(11 * way)
        motor = [s for n in ("nema23", "motor_bolts") for s in leaves(child(drive, n))
                 if s.label.startswith(("motor_body", "m5_cap"))]
        hits = {a for a, _, _ in analysis.interferences(motor, still)}
        assert "motor_body" in hits and sum(h.startswith("m5") for h in hits) == 4


def test_motor_bracket_is_reinforced():
    drive = _drive_at(0.0)
    bracket = by_label(drive, "motor_bracket")
    low, top = bracket_z(CFG)
    assert top - low == 9
    m = -CFG.motor_offset
    # 6 mm of flat plate under the shim of birch, and nothing cut into it from above or below
    ray = Edge.make_line((m - 12, m + 12, top + 5), (m - 12, m + 12, low - 1))
    met = [v.Z for v in (ray & bracket).vertices()]
    assert max(met) == pytest.approx(top - SHIM) and min(met) == pytest.approx(low)
    # two screws in each base beam, at least 50 mm apart, head seated on 6 mm of plastic
    screws = [s.center() for s in leaves(child(drive, "bracket_screws"))]
    for beam in ([s.Y for s in screws if s.X < -319], [s.X for s in screws if s.Y < -319]):
        assert len(beam) == 2 and abs(beam[0] - beam[1]) >= 50
    assert len(screws) == 4
    # ribs: right under the plate they reach 60 mm out from the legs, at the foot only the legs are left
    for name, there in (("on x", lambda d, z: (-310 + d, -216, z)), ("on y", lambda d, z: (-216, -310 + d, z)),
                        ("middle", lambda d, z: (-260, -310 + d, z))):
        far = 25 if name == "middle" else 60
        assert bracket.is_inside(there(far, low - 1)) and bracket.is_inside(there(1, CFG.base_top + 2)), name
        assert not bracket.is_inside(there(far, CFG.base_top + 2)), name


@pytest.mark.parametrize("shift", [-9, 0, 9])
def test_drive_corner_clears_the_drum_at_every_angle(shift):
    """The whole volume that the bottom ring sweeps, not a few poses of it."""
    drum = solids(build_sorter(CFG), "drum")
    wide = [s for s in drum if max(hypot(v.X, v.Y) for v in s.vertices()) > 180.1]
    boxes = [s.bounding_box() for s in wide]
    r = CFG.bottom_ring_outer_radius
    assert max(hypot(v.X, v.Y) for s in wide for v in s.vertices()) <= r + 1e-6
    swept = cyl(r, min(b.min.Z for b in boxes), max(b.max.Z for b in boxes))
    names = ("motor", "m5", "tensioner", "t_slot", "pulley")
    corner = [s for c in _drive_at(shift).children if c.label != "base_bolts"
              for s in leaves(c) if s.label.startswith(names) and s.center().Z < 200]
    assert {"motor_body", "motor_bracket", "tensioner_slide", "m5_cap_40"} <= {s.label for s in corner}
    gaps = {s.label: s.distance_to(swept) for s in corner}
    assert min(gaps.values()) >= 10 and gaps["tensioner_slide"] > 45 and gaps["m5_cap_40"] > 80


@pytest.mark.parametrize("shift", [-9, 0, 9])
def test_tensioner_pulls_along_the_belt_with_free_access(shift):
    drive = _drive_at(shift)
    parts = list(leaves(drive))
    unit = child(drive, "belt_tensioner")
    screw, nut_, slide = (by_label(unit, n) for n in ("m5_cap_40", "m5_nut", "tensioner_slide"))
    bracket, axis = by_label_in(parts, "motor_bracket"), tensioner_axis(CFG)
    assert tuple(axis.z_dir) == pytest.approx((-(0.5**0.5), -(0.5**0.5), 0))  # square to the drum axis
    assert screw.distance_to(bracket) < 1e-6 and nut_.distance_to(slide) < 1e-6
    # the nut is on the screw over its whole height, sits against the outer wall and cannot turn
    along = [axis.to_local_coords(v.center()).Z for v in nut_.vertices()]
    assert min(along) >= -40 and max(along) <= -5
    assert analysis.common_volume(nut_.moved(Location(axis.z_dir * 0.5)), slide) > 1
    turned = nut_.rotate(Axis(nut_.center(), axis.z_dir), 15)
    assert analysis.common_volume(turned, slide) > 0.1
    # the line of pull passes between the two motor bolts in the slide
    y = (axis.origin + axis.z_dir * axis.to_local_coords(nut_.center()).Z).Y
    m = -CFG.motor_offset - shift * 0.5**0.5
    assert m - NEMA23_BOLT + 10 < y < m + NEMA23_BOLT - 10
    # a straight 4 mm key, 6 mm wide with its play, and 150 mm of it
    key = axis * cyl(3, 5.01, 155)
    key.label = "key"
    rest = parts + solids(build_sorter(CFG), "frame", "drum")
    assert analysis.interferences([key], rest) == []
    assert analysis.clearance([key], rest[len(parts):], 5) >= 2
    # positive control: on the belt axis itself the corner post is in the way
    blocked = beside(434, 584, -3, 3, 54, 60)
    blocked.label = "key"
    assert "post_1" in {b for _, b, _ in analysis.interferences([blocked], rest)}


@pytest.mark.parametrize("shift", [-9, 0, 9])
def test_bracket_screws_and_free_nuts_can_be_reached(shift):
    """Keys on the four base screws from above, and a 14 mm socket on both open nuts from below."""
    drive = _drive_at(shift)
    parts = list(leaves(drive))
    around = parts + solids(build_sorter(CFG), "frame")
    tools = [cyl(2, s.bounding_box().max.Z + 0.01, 180, s.center().X, s.center().Y)
             for s in leaves(child(drive, "bracket_screws"))]
    low, m = bracket_z(CFG)[0], -CFG.motor_offset - shift * 0.5**0.5
    for s in (-1, 1):
        x, y = m + NEMA23_BOLT, m + s * NEMA23_BOLT
        tools.append(cyl(7, low - 12, low - 0.01, x, y) - cyl(4.7, low - 13, low, x, y))
    for t in tools:
        t.label = "tool"
    assert analysis.interferences(tools, around) == []


def test_stock_belts_fit_the_slots():
    """Pitch length against a direct sum: two tangents and two arcs, from the points of contact."""
    for shift in (-9, 0, 9):
        c = CFG.motor_offset * 2**0.5 + shift
        big, small = 188 / pi, 20 / pi
        tangent = (c**2 - (big - small) ** 2) ** 0.5
        wrap = 2 * atan2(big - small, tangent)
        by_hand = 2 * tangent + big * (pi + wrap) + small * (pi - wrap)
        assert analysis.belt_pitch_length_mm(CFG, shift) == pytest.approx(by_hand, abs=1e-6)
    fit = analysis.belt_fit(CFG)
    assert fit["pitch_length_mm"] == pytest.approx({"-9": 938.97, "+0": 956.78, "+9": 974.60}, abs=0.01)
    assert fit["motor_shift_for_stock_belt_mm"] == pytest.approx(
        {"950-2GT-10": -3.43, "960-2GT-10": 1.63}, abs=0.01)


def test_hub_rings_share_their_outline_with_the_dxf():
    rings = hub_ring_sketches(CFG)
    parts = {s.label: s for s in leaves(hub(CFG))}
    plain = {f.label: f for f in nest(CFG, rings.items(), 298, kerf=0)}
    cut = {f.label: f for f in laser_sheets(CFG)["hub_rings_3mm"]}
    assert set(rings) == set(plain) == set(cut) == {"hub_ledge", "hub_step", "hub_hook_ring"}
    assert len(rings["hub_hook_ring"].inner_wires()) == 1 + 2 + 48
    for name, sketch in rings.items():
        solid = parts[name]
        low = solid.bounding_box().min.Z
        # sketch and solid are the same: extruded in place, neither has anything the other lacks
        again = extrude(Pos(0, 0, low) * sketch, amount=CFG.ply)
        assert solid.volume == pytest.approx(sketch.area * CFG.ply, rel=1e-9)
        assert analysis.common_volume(again, solid) == pytest.approx(solid.volume, rel=1e-9)
        assert plain[name].area == pytest.approx(sketch.area, rel=1e-9)
        # half the kerf: the rim grows, the bore and every slot shrink
        assert cut[name].bounding_box().size.X == pytest.approx(sketch.bounding_box().size.X + CFG.kerf, abs=1e-6)
        before = sorted(sketch.inner_wires(), key=lambda w: w.length)
        after = sorted(cut[name].inner_wires(), key=lambda w: w.length)
        shrink = [pi if len(w.edges()) == 1 else 4 for w in before]  # round screw holes and square slots
        assert shrink.count(pi) == 2, "a hub ring has two holes for M3 screws"
        assert [b.length - a.length for a, b in zip(after, before, strict=True)] == pytest.approx(
            [k * CFG.kerf for k in shrink])
        bore = after[-1].bounding_box().size
        assert (bore.X, bore.Y) == pytest.approx((20.4 - CFG.kerf,) * 2, abs=1e-6)  # still square to the sheet


def test_assembly_gauge_sets_the_hub_heights():
    """The comb slips over a ledge, its hook ring and the next ledge, and shows a 0.5 mm error."""
    gauges = assembly_gauges(CFG)
    comb = extrude(Plane.XZ * gauges["level_gauge"], amount=1.5, both=True)
    comb = comb.rotate(Axis.Z, 7.5).solids()[0]
    comb.label = "gauge"

    def stack(ring=0.0, level=0.0):
        first = [s.moved(Location((0, 0, ring if s.label == "hub_hook_ring" else 0)))
                 for s in leaves(hub(CFG))]
        return first + [s.moved(Location((0, 0, CFG.level_pitch + level))) for s in leaves(hub(CFG))]

    assert analysis.interferences([comb], stack()) == []
    for wrong in ({"ring": 0.5}, {"ring": -0.5}, {"level": 0.5}, {"level": -0.5}):
        assert analysis.interferences([comb], stack(**wrong)), wrong
    spacer = gauges["first_level_spacer"].bounding_box().size.Y
    assert CFG.deck_top + spacer == pytest.approx(CFG.lowest_upper_z - CFG.ply)
    assert all(not s.label.endswith(("gauge", "spacer")) for s in leaves(build_sorter(CFG)))


# Parts that need no screw of their own, and what holds them instead
HELD_OTHERWISE = {
    "glued": ("deck_rib", "locator", "hood_roof", "hood_lip", "hood_sill"),
    "press fit or clamped between other parts": (
        "bearing_6807", "flanged_bushing", "bearing_608", "encoder_magnet", "servo_standoff",
        "chute_lower_inner_wall", "motor_shaft", "roller_core_ply", "friction_tire"),
    "with its own set screws or solder": (
        "pulley_20t", "as5600_chip"),
    "hooked, slotted in or laid on without tools": (
        "front", "back", "floor", "side", "gt2_belt", "flight", "stand_key", "baffle_riser"),
}


def test_every_part_is_fastened(variant):
    """A bolt or a nut touches every part, or runs through it with the play of its hole, unless the
    part is listed above. The V2 channels are envelopes and are left out."""
    sorter = build_sorter(PRESETS[variant])
    free = tuple(n for names in HELD_OTHERWISE.values() for n in names)
    parts = [s for s in leaves(sorter) if not re.match(r"C\d_", s.kind)]
    screws = [s for s in parts if STOCK_CODE.fullmatch(s.kind) or s.kind == "t_slot_screw"]
    boxes = [(s, s.bounding_box()) for s in screws]
    assert len(screws) > 200

    def fastened(part):
        b = part.bounding_box()
        return any(all(getattr(b.min, k) - 0.4 <= getattr(c.max, k) and getattr(c.min, k) - 0.4 <= getattr(b.max, k)
                       for k in "XYZ") and part.distance_to(s) <= 0.3 for s, c in boxes)

    loose = [s.label for s in parts if s not in screws and not s.kind.startswith(free) and not fastened(s)]
    assert loose == []


def test_corner_brackets_and_boards_are_screwed_to_the_profiles():
    frame = sub(build_sorter(CFG), "frame")
    brackets = list(leaves(child(frame, "aluminum_frame", "corner_brackets")))
    screws = list(leaves(child(frame, "aluminum_frame", "corner_screws")))
    profiles = [s for s in leaves(frame) if any(c.startswith("2020_") for c in s.stock)]
    assert (len(brackets), len(screws), len(profiles)) == (24, 48, 16)
    for b in brackets:
        assert sum(_close(p, b, 1e-6) for p in profiles) == 2  # flat on both legs
        assert sum(_close(s, b, 0.3) for s in screws) == 2
    # each profile of the frame is held by brackets at both ends; the corner posts by four
    held = Counter(p.label for p in profiles for b in brackets if _close(p, b, 1e-6))
    assert len(held) == 16 and min(held.values()) >= 2
    boards = {n: by_label(frame, n) for n in ("base_board", "feeder_plate")}
    panel = list(leaves(child(frame, "plywood_panels", "panel_screws")))
    assert [sum(_close(s, b, 0.3) for s in panel) for b in boards.values()] == [4, 8]
    assert max(s.bounding_box().max.Z for s in panel) <= CFG.feeder_plate_top + 1e-6  # flush


@pytest.mark.parametrize("level", LEVELS)
def test_flap_is_clamped_on_its_rod_without_cross_drilling(level):
    """Two jaws pinch two hand-filed flats of the rod. The rod has no hole, and it cannot turn in
    the flap, nor slide out of it."""
    flap = child(posed_chute(level), f"flap_{level}")
    panel, rod = by_label(flap, "flap_panel"), by_label(flap, "pivot_rod")
    middle, half = rod.center(), rod.bounding_box().size.Y / 2
    assert all(rod.is_inside(middle + Vector(0, 0.5 * k, 0)) for k in range(-int(2 * half) + 1, int(2 * half)))
    assert {f.geom_type for f in rod.faces()} == {GeomType.PLANE, GeomType.CYLINDER}
    screws, nuts = ([s for s in leaves(flap) if s.kind == k] for k in ("m3_csk_5", "m3_nut"))
    assert len(screws) == len(nuts) == 2
    assert analysis.common_volume(panel, rod) < 1e-3
    axis = Axis(rod.center(), (0, 1, 0))
    for turn in (-15, 15):
        assert analysis.common_volume(panel, rod.rotate(axis, turn)) > 0.1, "the rod slips in the flap"


def test_fasteners_have_no_helical_threads(variant):
    """House rule: smooth cylinders, cones and hexagonal prisms only."""
    found = [s for s in leaves(build_sorter(PRESETS[variant]))
             if any(not code.startswith("2020_") for code in s.stock)]
    assert len(found) > 200
    smooth = {GeomType.PLANE, GeomType.CYLINDER, GeomType.CONE}
    for s in found:
        assert {f.geom_type for f in s.faces()} <= smooth and len(s.faces()) <= 30, s.label


def test_no_heat_set_inserts(variant):
    """Every thread is a nut, a T-nut, a tapped metal part or plastic: nothing is melted in."""
    names = [s.label for s in leaves(build_sorter(PRESETS[variant]))]
    assert not [n for n in names if re.search("insert|heat_set|spring_pin", n)]
    housing = [n for n in names if n.startswith("m3_nut")]
    assert len(housing) >= 57
    source = "".join(p.read_text(encoding="utf-8") for p in files("tinysorter_cad").iterdir()
                     if p.name.endswith(".py"))
    assert "heat_set" not in source


# Bill of materials -------------------------------------------------------

@lru_cache(maxsize=None)
def _bom(name):
    return bom.variant_bom(bom.CONFIGS[name])


@lru_cache(maxsize=None)
def _visuals(name):
    rows, sorter = _bom(name)["rows"], build_sorter(PRESETS[name])  # in this order: a new pose takes the parts of the old
    return thumbs.visuals(PRESETS[name], sorter, rows, bom.row_ids(PRESETS[name], sorter))


def test_bom_matches_cad_parts_and_fasteners(variant):
    """Counted again here on the solids, in another way than `bom.py` does it."""
    parts = list(leaves(build_sorter(PRESETS[variant])))
    rows = {r["id"]: r for r in _bom(variant)["rows"]}
    assert len(rows) == len(_bom(variant)["rows"]), "two rows share an id"

    def quantities(category):
        return {k: r["qty"] for k, r in rows.items() if r["category"] == category}

    # fasteners by label; a T-slot screw brings its T-nut
    names = Counter(re.sub(r"(m\d_(?:nut|locknut|[a-z]+_\d+)|t_slot_screw|corner_bracket|foot)(_\d+)?$", r"\1", s.label)
                    for s in parts)
    slot = names["t_slot_screw"]
    listed = quantities(bom.FASTENERS)
    assert listed.pop("corner_bracket") == names["corner_bracket"] == 24 and listed.pop("foot") == 4
    assert listed.pop("m5_tnut") == slot
    in_slots = Counter(s.stock[0] for s in parts if s.kind == "t_slot_screw")
    assert sum(in_slots.values()) == slot
    plain = Counter({k: n for k, n in names.items() if re.match(r"m\d_", k)})
    assert listed == dict(plain + in_slots)
    assert _bom(variant)["totals"]["fasteners"] == sum(plain.values()) + 2 * slot

    # 2020 lengths measured on the solids
    profiles = [s for s in parts if s.mat == "aluminium" and any(c.startswith("2020_") for c in s.stock)]
    lengths = Counter(round(max(e.length for e in s.edges())) for s in profiles)
    cuts = quantities(bom.EXTRUSION)
    assert {round(rows[k]["length_mm"]): n for k, n in cuts.items()} == dict(lengths)
    assert _bom(variant)["totals"]["extrusion_m"] == pytest.approx(
        sum(k * n for k, n in lengths.items()) / 1000, abs=0.002)

    printed = Counter(s.kind for s in parts if s.mat in ("print", "print_flap"))
    assert quantities(bom.PRINTED) == dict(printed)
    grams = sum(rows[k]["grams_each"] * n for k, n in printed.items())
    volume = sum(s.volume for s in parts if s.kind in printed)
    assert grams == pytest.approx(volume * 0.75e-3, rel=0.01)  # 1.25 g/cm3 at 60 %

    # sheets cut times parts on a sheet gives every plywood part, with whole sheets only
    sheets, cut = laser_sheets(PRESETS[variant]), quantities(bom.LASER)
    assert set(cut) == set(sheets)
    tools = Counter(f.label for faces in sheets.values() for f in faces if f.label in ("table_sieve", *drill_template(STAVE), *assembly_gauges(CFG)))
    assert tools == {k: 1 + (k == "drill_template_key_x") for k in tools} and len(tools) == (2 if variant == "c1_c4" else 7)
    supply = sum(cut[n] * len(f) for n, f in sheets.items()) - tools.total()
    wood = [s for s in parts if s.mat in ("ply", "ply_front", "chute", "board", "pp")]
    assert supply == len(wood) - sum(quantities(bom.SAWN).values())
    # outlines carry half a kerf, so the sheets are a little larger than the parts
    net = sum(rows[n]["net_m2"] for n in cut if n != "hub_assembly_gauge_3mm")
    solid = sum(s.volume / min(s.bounding_box().size.Z, 6) for s in wood if s.kind == "bottom_deck")
    assert net > solid / 1e6 and rows["bottom_deck_6mm"]["net_m2"] == pytest.approx(solid / 1e6, rel=0.01)
    assert {k for k, r in rows.items() if r.get("fits_400x300") is False} == {"bottom_deck_6mm"}
    assert quantities(bom.SAWN) == {"base_board": 1, "feeder_plate": 1}

    # what the comparison says about this feeder
    m = _bom(variant)["metrics"]
    assert {r["file"] for r in rows.values() if "file" in r} == {f"{n}.dxf" for n in sheets}
    assert sum(m["feeder_beds"].values()) == len(feeder_sheets(PRESETS[variant])) == len(sheets) - 11
    assert m["feeder_print_g"] == pytest.approx(0 if variant == "c1_c4" else 37, abs=2)
    assert m["machine_print_g"] == 719 and m["feeder_print_h"] == pytest.approx(m["feeder_print_g"] / 14, abs=0.1)
    assert m["v2_print_g"] == (3300 if variant == "c1_c4" else 1550)
    assert m["over_235mm"] == ({"V2 stator": 4, "V2 layout guide": 3, "V2 bulk cap": 1} if variant == "c1_c4"
                               else {"V2 stator": 3})


def test_bom_totals_and_unknown_parts(monkeypatch):
    v = _bom("c1_c4")
    assert v["totals"]["eur"] == pytest.approx(sum(r["qty"] * r["unit_eur"] for r in v["rows"]), abs=0.5)
    assert v["totals"]["eur"] == pytest.approx(sum(v["totals"]["eur_by_category"].values()), abs=0.01)
    # positive control: a part that nobody has classified stops the build
    monkeypatch.delitem(bom.BOUGHT, "gt2_belt")
    with pytest.raises(ValueError, match="gt2_belt"):
        bom.variant_bom(CFG)


def test_comparison_prices_only_what_the_feeders_do_not_share():
    boms = {name: _bom("c1_c4") for name in PRESETS} | {STAVE.feeder: _bom(STAVE.feeder)}
    one, other = (next(c for c in bom.comparison(boms) if c["id"] == n) for n in ("c1_c4", STAVE.feeder))
    assert one["feeder_eur"] - other["feeder_eur"] == pytest.approx(one["total_eur"] - other["total_eur"], abs=0.02)
    assert 20 < one["feeder_eur"] < 60 and 20 < other["feeder_eur"] < 60
    rows = {r["id"]: r for r in _bom(STAVE.feeder)["rows"]}
    own = sum(rows[k]["total_eur"] for k in ("roller_nema17", "feeder_subplate_6mm", "feeder_stands_6mm"))
    assert own < other["feeder_eur"] and all("chlorine" not in r["note"] for r in rows.values())  # nothing but birch
    assert "chlorine" in next(r for r in _bom(ROLLED.feeder)["rows"] if r["id"].endswith("pp_1mm"))["note"]
    assert rows["table_sieve_3mm"]["qty"] == rows["drill_template_3mm"]["qty"] == 1 and "a tool" in rows["drill_template_3mm"]["note"]
    assert set(bom.VERDICTS) == set(bom.TITLES) == set(FEEDER_NAMES) == set(PRESETS)
    assert all(len(v) == 4 and all(v) for v in bom.VERDICTS.values())


def test_packs_and_kits_replace_rows_once_and_keep_the_guard():
    """The exact list stays; a pack only counts if it is cheaper than the pieces it stands for."""
    v = _bom(STAVE.feeder)
    k, rows = v["packs"], {r["id"]: r for r in v["rows"]}
    replaced = [i for line in k["lines"] for i in line["rows"]]
    assert len(replaced) == len(set(replaced)) and set(replaced) <= set(rows)
    assert {i for i in rows if re.search(r"_[36]mm$", i)} <= set(replaced)  # every birch bed is on some sheet
    for line in k["lines"]:
        assert line["instead_of_eur"] == pytest.approx(sum(rows[i]["total_eur"] for i in line["rows"]), abs=0.01)
        assert line["used"] == (line["eur"] < line["instead_of_eur"]) and line["note"]
    saved = sum(line["instead_of_eur"] - line["eur"] for line in k["lines"] if line["used"])
    assert k["per_piece_eur"] == v["totals"]["eur"] and k["pack_eur"] == pytest.approx(k["per_piece_eur"] - saved, abs=0.01)
    assert k["adult_prototype_eur"] < k["further_eur"] < k["pack_eur"] < k["per_piece_eur"] - 40
    for kept in ("motor_body", "e_guard", "e_psu", "e_pca9685", "v2_c2", "v2_c3", "v2_c4"):
        assert kept in rows and kept not in replaced
    adult = [c for c in k["further"] if c["adult_only"]]
    assert len(adult) == 1 and any("NEVER" in c["note"] and "classroom" in c["note"] for c in adult)
    assert not any("power supply" in c["name"].lower() or "psu" in c["name"].lower() for c in k["further"])


def test_every_row_has_both_pictures(variant):
    """A part and its place for each row, and as many solids marked as the row counts."""
    rows, machine = _bom(variant)["rows"], _visuals(variant)
    sheets, seen = laser_sheets(PRESETS[variant]), machine["rows"]
    assert set(seen) == {r["id"] for r in rows}
    for r in rows:
        v = seen[r["id"]]
        assert v["part"].count("<path") and "<path" in v["where"], r["id"]
        assert not re.search(r"nan|inf|https?:|xmlns", v["part"] + v["where"]), r["id"]
        if r["category"] in (bom.ELECTRONICS, bom.CONSUMABLES) or r["id"] in ("v2_camera", "v2_bearings"):
            assert v["count"] == 0 and v["remarks"] == ["not in 3D CAD", "approx. zone (not modeled)"], r["id"]
        elif r["category"] == bom.LASER:
            assert "#b3261e" in v["part"] and not v["remarks"][0], r["id"]  # its cutting layout
            tools = {"table_sieve_3mm": 1, "drill_template_3mm": 5, "hub_assembly_gauge_3mm": 2}.get(r["id"], 0)
            assert v["count"] == r["qty"] * len(sheets[r["id"]]) - tools and bool(v["remarks"][1]) == bool(tools), r["id"]
        elif not re.fullmatch(r"v2_c\d|motor_body|lazy_susan_lower|as5600_pcb", r["id"]):  # one leaf a piece
            assert v["count"] == r["qty"] and v["remarks"] == ["", ""], r["id"]
        else:
            assert v["count"] > 1, r["id"]
    # what is a few pixels large has a dot for every piece, and a lone one has rings
    assert seen["encoder_magnet"]["where"].count("ring") == 2 and "dot" in seen["encoder_magnet"]["where"]
    assert "dot" in seen["m3_nut"]["where"] and "dot" not in seen["feeder_plate"]["where"]


def test_a_part_without_a_row_or_a_picture_stops_the_build(monkeypatch):
    """Positive controls."""
    rows, sorter = _bom("c1_c4")["rows"], build_sorter(CFG)
    ids = bom.row_ids(CFG, sorter)
    with pytest.raises(ValueError, match="without a row.*gt2_belt"):
        thumbs.visuals(CFG, sorter, [r for r in rows if r["id"] != "gt2_belt"], ids)
    with pytest.raises(ValueError, match="no picture for new_gadget"):
        thumbs.visuals(CFG, sorter, [{"id": "new_gadget", "category": bom.ELECTRONICS}, *rows], ids)
    monkeypatch.delitem(bom.BOUGHT, "gt2_belt")
    with pytest.raises(ValueError, match="gt2_belt"):
        bom.row_ids(CFG, sorter)


def test_near_parts_are_painted_over_far_ones():
    view = thumbs.View(30)
    plate, block = box(0, 100, 0, 100, 0, 2), box(20, 40, 20, 40, 10, 60)
    items, over = thumbs.paint_order(thumbs.facets([part(block, "block", "ply"), part(plate, "plate", "steel")], view, lambda m, _: m))
    assert ("steel", "ply") in {(items[a].colour, items[b].colour) for a, b in over} and all(a < b for a, b in over)
    hidden = thumbs.facets([part(box(0, 9, 0, 9, 0, 9), "in", "steel"), part(box(-9, 99, -9, 99, -9, 99), "out", "ply")], view, lambda m, _: m)
    assert {f.colour for f in thumbs.paint_order(hidden)[0]} == {"ply"}


def test_build_needs_no_development_packages():
    """The pages are built on a machine without them, so their import is made to fail here. Pillow cannot
    be blocked, as build123d loads it itself, but only the review sheets may use it."""
    for path in files("tinysorter_cad").iterdir():
        if path.name.endswith(".py") and path.name != "render.py":
            assert not re.search(r"^\s*(from|import) (PIL|pyvista|vtk)", path.read_text(encoding="utf-8"), re.M), path.name
    code = ("import sys; sys.modules |= dict.fromkeys(('pyvista', 'vtk', 'vtkmodules', 'pytest')); "
            "import tinysorter_cad.bom, tinysorter_cad.export, tinysorter_cad.thumbs, tinysorter_cad.cli")
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stderr


def test_bom_and_index_have_no_external_resources(tmp_path):
    pages = {name: (_bom(name), _visuals(name)) for name in PRESETS} | {"3+1": (_bom("c1_c4"), None)}
    written = bom.write_bom(pages, tmp_path)
    assert [p.name for p in written] == ["bom.json", "bom.html", "index.html"]
    for path in written:
        page = path.read_text(encoding="utf-8")
        assert not re.search(r"https?://|src=|@import|fetch\(|XMLHttp|import\(|url\(", page), path.name
        assert "*/null" not in page and "<!--" not in page.replace("<!DOCTYPE", "")
    data = json.loads(written[0].read_text(encoding="utf-8"))
    assert set(data["variants"]) == {c["id"] for c in data["comparison"]} == set(PRESETS) and data["version"]
    assert all(v["packs"]["lines"] for v in data["variants"].values())
    page, landing = (p.read_text(encoding="utf-8") for p in written[1:])
    for wanted in ('id="search"', 'id="category"', 'id="csv"', 'id="variants"', "localStorage", "max-width: 640px",
                   'id="compare"', 'id="matrix"', "Smart EU pack / kit buying [E]"):
        assert wanted in page, wanted
    assert page.index('id="compare"') < page.index('id="list"'), "the comparison comes first"
    assert '<dialog id="zoom"' in page and "Highlight in 3D viewer" in page
    assert "viewer.html?variant=${name}&focus=${encodeURIComponent(r.id)}" in page
    # small enough for a phone: every backdrop is there once and equal pictures are shared
    assert len(page.encode()) <= 2.5e6 and "MEDIA" not in data and "<path" not in written[0].read_text(encoding="utf-8")
    media = json.loads(re.search(r"^const MEDIA = (.*);  //", page, re.M)[1])
    assert set(media["ghosts"]) == set(media["rows"]) == set(PRESETS)
    for ghost in media["ghosts"].values():
        assert len(ghost["paths"]) > 200 and page.count(json.dumps(ghost["paths"], separators=(",", ":"))) == 1
    assert len(set(media["pictures"])) == len(media["pictures"]) < sum(map(len, media["rows"].values())) * 2
    assert {i for rows in media["rows"].values() for r in rows.values() for i in r[:2]} == set(range(len(media["pictures"])))
    links = set(re.findall(r'href="([^"]+)"', landing))
    assert links == {"viewer.html", "bom.html", "bom.html#compare", "bom.json",
                     *(f"{n}.dxf" for cfg in PRESETS.values() for n in laser_sheets(cfg))}


# Configuration -----------------------------------------------------------

def test_bin_grid():
    assert CFG.bin_count == STAVE.bin_count == 28 and TALL.bin_count == 36
    assert CFG.with_(upper_bin_angles=(45, 60, 90)).bin_count == 8 + 6 + 4 + 12
    for angle in (30, 45, 60, 90):
        walls = [c + angle / 2 for c in bin_centers(angle)]
        assert all(w % 15 == pytest.approx(0) for w in walls)
    assert 22.5 in bin_centers(45) and 15 in bin_centers(30)
    assert (CFG.upper_index_deg, CFG.bottom_index_deg) == (-22.5, -15)
    with pytest.raises(ValueError):
        SorterConfig(upper_bin_angles=(30, 45, 45))
    with pytest.raises(ValueError):
        SorterConfig(bottom_bin_angle=15)
    with pytest.raises(ValueError):
        SorterConfig(motor_position="top")
    for angle in (30, 45, 60, 90):
        turn = SorterConfig(bottom_bin_angle=angle).bottom_index_deg
        assert abs(turn) <= angle / 2
        assert any((c + turn) % 360 == pytest.approx(0) for c in bin_centers(angle))


def test_smaller_bottom_ring_still_builds_without_direct_drop():
    small = CFG.with_(bottom_ring_outer_radius=240)
    assert CFG.direct_drop and not small.direct_drop
    sorter = build_sorter(small, open_flap=2)
    assert analysis.interferences(solids(sorter, "drum"), solids(sorter, *STATIONARY)) == []


def test_minimal_hub_without_big_spool():
    parts = list(leaves(hub(CFG)))
    assert all("spool" not in s.label for s in leaves(sub(build_sorter(CFG), "drum")))
    printed = [s for s in parts if s.mat.startswith("print")]
    assert [s.label for s in printed] == ["shaft_collar_1", "shaft_collar_2"]
    assert all(s.bounding_box().size.Z <= 12 for s in printed)
    assert analysis.hub_print_mass(CFG) < 0.025
    shaft = by_label(build_sorter(CFG, 0), "shaft_2020").moved(Location((0, 0, -CFG.level_z(2))))
    for i, s in enumerate(parts):  # the screws grip the T-slots, nothing cuts into the shaft
        assert analysis.interferences([s], [*parts[i + 1:], shaft]) == []


def _bottom_ring(cfg=CFG):
    ring = child(sub(build_sorter(cfg), "drum") if cfg == CFG else build_drum(cfg), "bottom_ring")
    fixed = [s for c in ring.children if not c.label.startswith("bin") for s in leaves(c)]
    return fixed, [s for c in ring.children if c.label.startswith("bin") for s in leaves(c)]


def test_bottom_bins_have_no_floor_holes():
    spec = bottom_spec(CFG)
    floor = next(p for p in bin_panels(CFG, spec) if p.name == "floor").sketch
    assert len(floor.inner_wires()) == 0
    fixed, bins = _bottom_ring()
    floors = [s for s in bins if s.label == "floor"]
    assert len(floors) == 12
    for f in floors:  # two flat faces and the edge all round: any hole would add an inner wire
        assert all(not face.inner_wires() for face in f.faces())
    top = max(s.bounding_box().max.Z for s in fixed)
    assert top < CFG.deck_top + CFG.bin_floor_z - 0.5  # nothing on the deck reaches the floors


@pytest.mark.parametrize("angle", [30, 45, 60, 90])
def test_locator_rings_are_keyed_to_the_deck(angle):
    """Rib tabs go through the deck and the rings with `joint_fit` all round. Nothing overlaps, in
    any bin layout, and a segment that is shifted or turned a little does not go on."""
    cfg = CFG.with_(bottom_bin_angle=angle)
    fixed, bins = _bottom_ring(cfg)
    assert analysis.self_interferences(fixed) == []
    assert analysis.interferences(fixed, bins) == []
    rings = [s for s in fixed if s.label.startswith("locator")]
    deck, ribs = by_label_in(fixed, "bottom_deck"), [s for s in fixed if s.label.startswith("deck_rib")]
    assert len(rings) == 2 * 360 // (angle * CFG.locator_bins)  # 12 parts, not 24 loose strips
    walls = 360 // angle
    assert len(deck_sketch(cfg).inner_wires()) == 1 + 2 * walls + 4  # shaft, two slots per wall, four bolts
    tabs = [s for s in ribs if s.bounding_box().max.Z > cfg.deck_top + 1]
    assert len(tabs) == walls
    for tab in tabs:  # each tab ends flush with the rings, and passes through one or two of them
        assert tab.bounding_box().max.Z == pytest.approx(cfg.deck_top + cfg.ply)
        gaps = sorted(tab.distance_to(r) for r in rings)
        assert 0.05 < gaps[0] <= cfg.joint_fit + 1e-6 and gaps[1] <= cfg.joint_fit + 1e-6
    for ring in rings[:1] + rings[-1:]:
        assert ring.distance_to(deck) < 1e-6
        for move in (Location((0.6, 0, 0)), Location((0, 0.6, 0)), Location((0, 0, 0), (0, 0, 0.5))):
            assert analysis.interferences([ring.moved(move)], tabs)


def test_locators_hold_bottom_bins_until_they_are_lifted():
    rings = [s for s in _bottom_ring()[0] if s.label.startswith("locator")]
    first = bin_centers(CFG.bottom_bin_angle)[0]

    def placed(dx, dy, up, turn=0):
        where = Location((0, 0, CFG.deck_top), (0, 0, first + turn)) * Location((dx, dy, up))
        return [s.moved(where) for s in bin_solids(CFG, bottom_spec(CFG))]

    def hits(*move):
        return analysis.interferences(placed(*move), rings)

    assert hits(0, 0, 0) == []
    assert 0.3 <= analysis.clearance(placed(0, 0, 0), rings) <= CFG.locator_play + 1e-6
    for push in ((1.5, 0, 0), (-1.5, 0, 0), (0, 1.5, 0), (0, -1.5, 0), (0, 0, 0, 0.5)):
        assert hits(*push), push
    assert hits(0, 0, 4) == hits(60, 0, 4) == []
    for up in (1, 2, 3):  # straight up, no hook and no snagging
        assert hits(0, 0, up) == []


def test_gt2_belt_10mm_width():
    sorter = build_sorter(CFG)
    belt = by_label(sorter, "gt2_belt").bounding_box()
    assert belt.size.Z == pytest.approx(10)
    # the belt lies between the flanges of wheel and pulley
    wheel, pulley = by_label(sorter, "drive_wheel_188t"), by_label(sorter, "pulley_20t")
    assert wheel.bounding_box().max.Z - 2 >= belt.max.Z and wheel.bounding_box().min.Z + 3 <= belt.min.Z
    assert pulley.bounding_box().min.Z < belt.min.Z and pulley.bounding_box().max.Z > belt.max.Z


# Physics -----------------------------------------------------------------

def test_mass_properties_against_a_hand_calculation():
    props = analysis.solid_props(Pos(100, 0, 0) * Box(30, 40, 50), 1000)
    assert props.mass == pytest.approx(0.06)
    assert props.inertia_z == pytest.approx(0.06 * ((0.03**2 + 0.04**2) / 12 + 0.1**2))


def test_bin_volumes():
    assert 0.50 <= payload(CFG, upper_spec(CFG, 45)).volume / 1e6 <= 0.65
    assert payload(CFG, bottom_spec(CFG)).volume / 1e6 >= 1.2


def test_full_bin_stable_on_flat_table():
    spec = upper_spec(CFG, 45)
    full, empty = (analysis.table_margins(CFG, spec, load) for load in ("full", "empty"))
    assert full["front"] >= 15 and empty["front"] >= 15
    assert full["back"] >= 15 and full["side"] >= 15
    # against a hand calculation of the front edge: outer face of the walls at the table
    edge = (CFG.drum_outer_radius * cos(radians(22.5))
            - CFG.bin_front_height * tan(radians(CFG.bin_front_slant)))
    assert full["front"] == pytest.approx(edge - analysis.full_bin(CFG, spec).cog.X, abs=1.5)
    # positive control: at the lean of 33 deg a full bin fails the limit
    steep = CFG.with_(bin_front_slant=33)
    assert analysis.table_margins(steep, upper_spec(steep, 45))["front"] < 15


def test_front_shifted_bin_stable_on_flat_table():
    """LEGO packed against the slanted front, at 25 %, at 50 % and brim-full with a flat top."""
    spec = upper_spec(CFG, 45)
    table = analysis.bin_on_a_table(CFG, spec)
    full = table["full"]
    assert full["litres"] >= 0.50
    for share in (25, 50):
        assert table[f"front_{share}"]["litres"] == pytest.approx(full["litres"] * share / 100, rel=0.02)
    # a flat top level with the rim is less than a heap, because the heap grows only at the back
    assert 0.85 * full["litres"] < table["front_100"]["litres"] < full["litres"]
    for load in ("front_25", "front_50", "front_100"):
        assert table[load]["cog_mm"][0] > full["cog_mm"][0], "the load is not in front"
        assert min(table[load]["margins_mm"].values()) >= 8, load
    # no other share is much worse than the ones reported
    lego = [analysis.solid_props(forward_payload(CFG, spec, k / 100), CFG.lego_density_kg_l * 1000)
            for k in (12, 18, 32, 40)]
    empty = analysis.full_bin(CFG, spec, "empty")
    edge = empty.cog.X + analysis.table_margins(CFG, spec, "empty")["front"]
    assert min(edge - (empty + p).cog.X for p in lego) >= 14
    # positive control: at a lean of 33 deg the partly filled bin loses the reserve
    steep = CFG.with_(bin_front_slant=33)
    assert analysis.table_margins(steep, upper_spec(steep, 45), "front_25")["front"] < 5


def test_payload_stays_inside_the_bin():
    for spec in (upper_spec(CFG, 45), upper_spec(CFG, 90), bottom_spec(CFG)):
        heaps = [payload(CFG, spec), *(forward_payload(CFG, spec, f) for f in (0.25, 1.0))]
        for heap in heaps:
            heap.label = "lego"
            assert analysis.interferences([heap], bin_solids(CFG, spec)) == []


def test_report(variant):
    r = analysis.report(variant)
    assert r["loading_mouth_height_mm"] == pytest.approx(
        1163 if variant == "c1_c4" else 764, abs=1)
    assert r["hopper_litres"] >= 2.2 and list(r["channel_travel_deg"]) == ["C2", "C3", "C4"]
    assert r["bins"] == 28 and r["feeder_plate_height_mm"] == 658
    assert max(r["bounding_box_mm"][:2]) <= 700  # the frame alone is 688 with its feet
    assert r["nema23_margin_loaded"]["180deg_2s"] >= 2
    assert r["belt_180deg_2s"]["margin"] >= 1.3
    assert r["belt_fit"]["motor_shift_for_stock_belt_mm"]["960-2GT-10"] == 1.63
    assert min(r["min_wall_mm"][n] for n in ("motor_bracket", "tensioner_slide")) >= 5
    assert r["drum_mass_loaded_kg"] < 22.7  # 200 mm Lazy Susan rating
    for case in ("tipping_empty", "tipping_worst_single_column"):
        assert r[case]["edge_margin_mm"] > 100
    assert r["all_new_printed_parts_fit_220mm"]
    if variant != "c1_c4":
        drive = r["feeder_drive"]
        assert drive["nema17_margin"] >= 2.5 and drive["teeth_hold_down_margin"] >= 4 and "dust" in drive["slip_margin"]
        assert drive["gear_ratio"] == 4.2 and r["hopper_litres"] <= 0.8 * r["litres_to_the_lip"]  # turns without spilling
        assert len(r["feeder_plate_holes_x_y_d_mm"]) == len(plate_bolts(PRESETS[variant])) >= 10

@pytest.mark.parametrize("name", PRESETS)
def test_three_upper_levels_still_build(name):
    """The 3+1 machine: one more level_pitch, and nothing else changes."""
    cfg = PRESETS[name].with_(upper_bin_angles=(45, 45, 45))
    assert cfg.bin_count == 36 and cfg.feeder_plate_top == PRESETS[name].feeder_plate_top + cfg.level_pitch
    assert cfg.chute_bottom_z == CFG.chute_bottom_z and joint_z(cfg) == joint_z(CFG)
    assert hood_throat(cfg) == pytest.approx(hood_throat(CFG))
    poses = (cfg.upper_index_deg, 3), (cfg.bottom_index_deg, None), (0, 1)  # drum and chute know no feeder
    for angle, flap in poses if name == "c1_c4" else poses[2:]:
        sorter = build_sorter(cfg, angle, flap)
        drum = solids(sorter, "drum")
        fixed = {n: solids(sorter, n) for n in STATIONARY}
        assert analysis.interferences(drum, [s for v in fixed.values() for s in v]) == []
        assert analysis.self_interferences(fixed["chute"]) == []
        assert analysis.interferences(fixed["chute"], fixed["frame"] + fixed["shaft_and_drive"]) == []


@pytest.mark.parametrize("level", [1, 2, 3])
def test_sphere_passes_every_mouth_of_three_levels(level):
    machine = _machine(TALL, TALL.upper_index_deg, level, "drum", "chute")
    hits, gap = analysis.ball_passage(analysis.ball_path_upper(TALL, level, 48), 48, machine)
    assert hits == [] and gap > 0.05


def test_report_of_three_levels():
    r = analysis.report("c1_c4", TALL)
    assert (r["bins"], r["feeder_plate_height_mm"]) == (36, 852)
    assert r["loading_mouth_height_mm"] == pytest.approx(1357, abs=2)
    assert r["drum_mass_loaded_kg"] < 22.7 and r["nema23_margin_loaded"]["180deg_2s"] >= 2
    assert r["belt_180deg_2s"]["margin"] >= 1.3 and r["bottom_stream_to_divider"]["measured_mm"] == 1.95
    assert r["tipping_worst_single_column"]["edge_margin_mm"] > 100


# Plywood feeders ----------------------------------------------------------

def _feeder(name):
    """The feeder itself, and everything else that stands on or carries the plate."""
    sorter = build_sorter(PRESETS[name])
    feeder = sub(sorter, "feeder")
    own = {c.label: list(leaves(c, feeder.location * child(feeder, name).location)) for c in child(feeder, name).children}
    rest = [s for c in feeder.children if c.label != name for s in leaves(c, feeder.location)]
    return own, rest + solids(sorter, "frame")


@pytest.mark.parametrize("name", SHORT)
def test_new_layout_keeps_the_v2_chain(name):
    """The drops of 80 mm and the centre distances are V2's; only the bearings differ."""
    cfg = PRESETS[name]
    for a, b in (("C2", "C3"), ("C3", "C4")):
        d = channel_center(cfg, a) - channel_center(cfg, b)
        v = channel_center(CFG, a) - channel_center(CFG, b)
        assert d.Z == pytest.approx(80) and d.length == pytest.approx(v.length)
    (x, y), _ = V2_CHANNELS["C4"]
    assert channel_center(cfg, "C4").length == pytest.approx(hypot(x, y))
    assert {n: round(channel_center(cfg, n).Z) for n in channel_names(cfg)} == {"C2": 160, "C3": 80, "C4": 0}


@pytest.mark.parametrize("name", ["C2", "C3"])
def test_birch_stands_seat_the_v2_adapters(name):
    """Three cross-shaped tongues fill the 20 mm sockets, and hold them against a push any way."""
    cfg = STAVE
    wood = [s for s in kits(cfg)[f"{name.lower()}_stand"].parts() if s.mat == "ply"]
    clips = [s for s in leaves(build_channel(cfg, name)) if s.kind == f"{name}_adapter"]
    assert len(clips) == 3 and len(wood) == 5 and analysis.interferences(wood, clips) == []
    seat = channel_center(cfg, name).Z
    for c in clips:
        assert min(c.distance_to(w) for w in wood) < 0.02 and c.bounding_box().max.Z == pytest.approx(seat)
        for push in ((0.6, 0, 0), (-0.6, 0, 0), (0, 0.6, 0), (0, -0.6, 0), (0, 0, -0.6)):
            assert analysis.interferences([c.moved(Location(push))], wood), push
    assert max(s.bounding_box().max.Z for s in wood) <= seat
    assert exit_angle(cfg, name) != exit_angle(CFG, name)


@pytest.mark.parametrize("name, turn", [(STAVE.feeder, 17.5), (CAPPED.feeder, 40.1), (ROLLED.feeder, 70.3)])
def test_cartridge_turns_free(name, turn):
    """The cartridge in another position than the one shown, and the pinion with it. Any other angle of the
    teeth is covered by `test_teeth_mesh_at_every_angle`."""
    cfg = PRESETS[name]
    units = short.short_helical(cfg, turn).units()
    cartridge = [s for some in units["helical_cartridge"] for s in some]
    around = [s for n in ("roller_cradle", "discharge_guide") for some in units[n] for s in some]
    around += [s for c in ("C2", "C3", "C4") for s in leaves(build_channel(cfg, c))]
    around += [s for n in ("c2_stand", "c3_stand") for s in kits(cfg)[n].parts()]
    shown = kits(cfg)[name].units()["helical_cartridge"][0]
    moved = max((a.center() - b.center()).length for a, b in zip(shown, units["helical_cartridge"][0], strict=True))
    assert moved > 10, "nothing moved"  # what is round stays where it is
    assert analysis.interferences(cartridge, around) == []


@pytest.mark.parametrize("name", SHORT)
def test_feeder_boards_and_sheets_share_their_outlines(name, tmp_path):
    """Every board of the solid model is on a sheet, grown by half the kerf. Everything fits 400 x 300."""
    cfg = PRESETS[name]
    sheets, boards = feeder_sheets(cfg), Counter()
    for kit in kits(cfg).values():
        boards.update(label for label, *_ in kit.sketches())
        parts = [(s.kind, s.mat, s.volume) for s in kit.parts()]
        for b in kit.boards:  # each solid is its sketch, less only by countersinks
            volume, blank = b.solid().volume, b.sketch.area * b.t
            assert (volume == pytest.approx(blank, rel=1e-6)) if not b.sinks else 0.95 * blank < volume < blank, b.name
            assert any(k == b.name and m == b.material and v == pytest.approx(volume, rel=1e-6) for k, m, v in parts)
    on_sheets = [f for faces in sheets.values() for f in faces]
    assert Counter(f.label for f in on_sheets) == boards + Counter(["table_sieve", *drill_template(cfg), "drill_template_key_x"])
    plain = [(label, sketch.area + cfg.kerf / 2 * sum(w.length for w in sketch.wires()))
             for kit in kits(cfg).values()
             for label, _, _, sketch in [*kit.sketches(), ("table_sieve", 3, "ply", short.table_sieve()),
                                         *((n, 3, "ply", f) for n, f in drill_template(cfg).items())]]
    for f in on_sheets:
        assert any(n == f.label and f.area == pytest.approx(grown, rel=1e-3) for n, grown in plain), f.label
    for file, faces in sheets.items():
        size = sorted(Compound(children=list(faces)).bounding_box().size)[1:]
        assert size[0] <= 300 and size[1] <= 400, file
        assert all(a.distance_to(b) > 2 for a, b in combinations(faces, 2)), file
        write_dxf(faces, tmp_path / f"{file}.dxf")
        entities = list(ezdxf.readfile(tmp_path / f"{file}.dxf").modelspace())
        assert len(entities) == sum(len(w.edges()) for f in faces for w in f.wires()), file
        assert {e.dxf.layer for e in entities} == {"CUT"}
    assert {"feeder_stands_6mm", "feeder_subplate_6mm", "table_sieve_3mm", "drill_template_3mm"} <= set(sheets)
    assert not any("acrylic" in n for n in sheets)


@pytest.mark.parametrize("name", SHORT)
def test_boards_keep_wood_between_their_cuts(name):
    """At least 3 mm between any two holes and slots of a board, and between them and its edge."""
    done = set()
    for kit in kits(PRESETS[name]).values():
        for label, _, _, sketch in (*kit.sketches(), *((n, 3, "ply", f) for n, f in drill_template(PRESETS[name]).items())):
            if (key := (label, round(sketch.area, 1))) in done or not sketch.inner_wires():
                continue
            done.add(key)
            rim, holes = sketch.outer_wire(), sketch.inner_wires()
            pairs = [(rim, h) for h in holes] if label == "cartridge_gear_hoop" else combinations([rim, *holes], 2)
            assert min(a.distance_to(b) for a, b in pairs) >= 3, label


@pytest.mark.parametrize("name", SHORT)
def test_plate_screws_miss_the_beams(name):
    """Every hole that a feeder needs in the plate is there, and its head stays off the 2020 frame."""
    sorter = build_sorter(PRESETS[name])
    plate = by_label(sorter, "feeder_plate")
    heads = [s for s in solids(sorter, "feeder") if s.kind.startswith(("m3_cap", "m5_nut")) and s.distance_to(plate) < 0.3]
    assert Counter(s.kind[:3] for s in heads) == {"m3_": 6, "m5_": 4} and len(plate_bolts(PRESETS[name])) == 10
    beams = [s for s in solids(sorter, "frame") if any(c.startswith("2020_") for c in s.stock)]
    assert analysis.clearance(heads, beams, 5) >= 0.5


# Short helical cartridges ---------------------------------------------------

def _cartridge(cfg):
    own, rest = _feeder(cfg.feeder)
    return own["helical_cartridge"], [s for k, v in own.items() if k != "helical_cartridge" for s in v] + rest


def _tube_at(cfg, *point):
    """Machine position of a point in the frame of the tube, and the same in the frame of C2."""
    where = Location((cfg.chute_x, 0, cfg.feeder_plate_top)) * short.place(cfg)
    here = short.tube_frame(cfg).location * Pos(*point)
    return (where * here).position, here.position


def _guide(cfg):
    return next(s for s in kits(cfg)[cfg.feeder].parts() if s.kind == "discharge_guide").moved(short.place(cfg).inverse())


@pytest.mark.parametrize("name", SHORT)
def test_cartridge_rests_on_a_pinion_and_three_idlers_only(name):
    cfg = PRESETS[name]
    tube, others = _cartridge(cfg)
    tube = [s for s in tube if s.kind not in ("flight", "cartridge_baffle", "baffle_riser")]  # inside, and slow to measure
    near = [s for s in others if s.center().Z > cfg.feeder_plate_top and s.kind != "discharge_guide"]
    solid = [s for s in tube if s.kind != "cartridge_gear_hoop"]  # the teeth take minutes to measure
    # the pinion and the yokes are slow too, and the two pushes below would find them
    touching = [s.kind for s in near
                if s.kind != "drive_pinion" and "yoke" not in s.kind and analysis.clearance(solid, [s], 1) < 0.05]
    assert sorted(touching) == ["friction_tire", "friction_tire", "friction_tire"]
    # 0.1 mm lower the geared hoop would run into its idler and the plain shoulder of the pinion
    hoop = [s for s in tube if s.kind == "cartridge_gear_hoop"]
    z = _tube_at(cfg, 0, 0, 0)[0]
    sink = (_tube_at(cfg, -1, 0, 0)[0] - z).normalized() * 0.1
    hits = {b for _, b, _ in analysis.interferences([s.moved(Location(sink)) for s in hoop], near)}
    assert len(hits) == 2 and "drive_pinion" in hits and any("tire" in h for h in hits)
    # the flange leans on the same two: 1 mm further down the slope it would run into them
    down = (z - _tube_at(cfg, 0, 0, 1)[0]).normalized()
    flange = [s for s in tube if s.kind == "cartridge_flange"]
    hits = {b for _, b, _ in analysis.interferences([s.moved(Location(down)) for s in flange], near)}
    assert len(hits) == 2 and "drive_pinion" in hits
    guide = [s for s in others if s.label == "discharge_guide"]
    assert len(guide) == 1 and analysis.clearance(tube, guide) >= 3
    assert analysis.clearance(guide, [s for s in others if s.label == "C2_stator"]) >= 2


@lru_cache(maxsize=None)
def _teeth(turn):
    """1 mm of the hoop round its pinion, which sits below on the left."""
    x, y = -0.85 * 130 * cos(radians(short.CONTACT)), -0.85 * 130 * sin(radians(short.CONTACT))
    return extrude(short.hoop_gear().rotate(Axis.Z, turn), amount=1).intersect(extrude(short.disc(30, x, y), amount=1))


@lru_cache(maxsize=1)
def _pinion():
    return extrude(short.gear(short.PINION, short.ROLLER - 0.4, short.ROLLER + short.ADDENDUM, 0.3, 4), amount=1).solids()[0]


def _mesh(turn, lift=0.0, roll=0.0) -> float:
    """Overlap in mm3 of 1 mm of hoop and pinion, with the hoop turned and lifted and the pinion rolled on."""
    at, away = radians(short.CONTACT), short.HOOP + short.ROLLER + 0.02
    spin = 180 + short.CONTACT + short.pinion_turn(turn) + roll
    pinion = Pos(-away * cos(at) - lift, -away * sin(at)) * _pinion().rotate(Axis.Z, spin)
    return sum(analysis.common_volume(h, pinion) for h in _teeth(turn))


def test_teeth_mesh_at_every_angle():
    """One tooth of the hoop passes in 4.29 deg; after that everything repeats."""
    pitch = 360 / short.TEETH
    assert short.MODULE * short.TEETH / 2 == short.HOOP and short.MODULE * short.PINION / 2 == short.ROLLER
    for k in range(8):
        assert _mesh(pitch * k / 8) < 1e-3, k
    # the pinion can only turn by its backlash: 0.3 mm on the pitch circle are 0.7 deg
    play = degrees(short.BACKLASH / short.ROLLER)
    assert 0.5 < play < 1
    for way in (-1, 1):
        assert _mesh(1.0, roll=way * 0.4 * play) < 1e-3 and _mesh(1.0, roll=way * 2 * play) > 0.01
    # a pair of teeth takes over before the last one lets go: length of the line of action over the base pitch
    r, tip, base = short.ROLLER, short.ROLLER + short.ADDENDUM, short.ROLLER * cos(short.PRESSURE)
    action = (tip**2 - base**2) ** 0.5 - r * sin(short.PRESSURE)
    assert action / (pi * short.MODULE * cos(short.PRESSURE)) > 1.05


def test_pinion_leaves_the_teeth_as_the_cartridge_is_lifted():
    """With the motor off the pinion rolls along until the teeth are apart, after about 6 mm."""
    for lift in (1, 2.5, 4):
        rolls = [degrees(lift * sin(radians(short.CONTACT)) / short.ROLLER) * s + d for s in (-1, 1) for d in (0, -1, 1, -2, 2)]
        assert any(_mesh(0, lift, roll) < 0.01 for roll in rolls), lift
    assert _mesh(0, 7, 9) == _mesh(0, 7, 0) == 0


def test_gear_centre_distance_on_the_solids():
    for cfg in (STAVE, CAPPED, ROLLED):
        parts = {s.kind: s for s in kits(cfg)[cfg.feeder].parts()}
        axis = kits(cfg)[cfg.feeder].place * short.tube_frame(cfg).location
        back = axis.inverse()
        pinion, hoop = parts["drive_pinion"].moved(back), parts["cartridge_gear_hoop"].moved(back)
        bore = next(f for f in pinion.faces().filter_by(GeomType.CYLINDER) if f.radius == pytest.approx(2.55))
        centre = bore.axis_of_rotation.position
        assert hypot(centre.X, centre.Y) == pytest.approx(short.HOOP + short.ROLLER, abs=0.05)
        assert max(hypot(v.X, v.Y) for v in hoop.vertices()) == pytest.approx(short.HOOP, abs=0.01)
        a, b = pinion.bounding_box(), hoop.bounding_box()
        assert min(a.max.Z, b.max.Z) - max(a.min.Z, b.min.Z) == pytest.approx(b.size.Z, abs=0.1)  # teeth and shoulder


def test_cartridges_pack_flat():
    """Nothing in any cartridge is printed. A stave barrel is all flat birch and screws; in the rolled one a flight
    has the edge lengths of its helix."""
    parts = {cfg.feeder: kits(cfg)[cfg.feeder].units()["helical_cartridge"][0] for cfg in (STAVE, CAPPED, ROLLED)}
    kinds = {name: Counter(s.kind for s in some) for name, some in parts.items()}
    rings = {"cartridge_gear_hoop": 1, "cartridge_flange": 1}
    staves = rings | {"cartridge_stave": 8, "cartridge_baffle": 13, "baffle_riser": 12}
    assert kinds[STAVE.feeder] == staves | {"cartridge_end": 1}
    assert kinds[CAPPED.feeder] == staves | {"cartridge_rear_hoop": 1, "cartridge_rear_lock": 1, "cartridge_back_cap": 1}
    assert kinds[ROLLED.feeder] == rings | {"cartridge_end": 1, "cartridge_comb": 3, "clear_sheet": 1, "flight": 3}
    assert {s.mat for name in (STAVE.feeder, CAPPED.feeder) for s in parts[name]} == {"ply"}
    face, low, high = short.flat_flight()
    turn = (360 + short.LAPPED) / 360
    for r, flat_r in ((short.FLIGHT_IN, low), (short.FLIGHT_OUT, high)):
        helix = hypot(2 * pi * r, short.PITCH) * turn
        assert helix < 2 * pi * flat_r < 1.06 * helix  # an open ring, nearly closed
    size = face.bounding_box().size
    assert max(size.X, size.Y) < 195 and high - low == pytest.approx(short.FLIGHT_OUT - short.FLIGHT_IN)
    solid = next(s for s in kits(ROLLED)[ROLLED.feeder].parts() if s.kind == "flight")
    assert solid.volume == pytest.approx(face.area, rel=0.03)  # 1 mm thick


@pytest.mark.parametrize("name", SHORT)
def test_no_pocket_behind_the_first_flight(name):
    """The helix starts on the closed end, so that no piece can hide behind it, and leaves no gap at the wall."""
    cfg = PRESETS[name]
    back = (kits(cfg)[name].place * short.tube_frame(cfg).location).inverse()
    parts = [s.moved(back) for s in kits(cfg)[name].units()["helical_cartridge"][0]]
    end = next(s for s in parts if s.kind == ("cartridge_back_cap" if cfg is CAPPED else "cartridge_end"))
    assert len([f for f in end.faces().filter_by(GeomType.PLANE) if f.area > 1000]) == 2  # flat inside and outside
    floor = end.bounding_box().max.Z
    fins = [s for s in parts if s.kind in ("flight", "cartridge_baffle")]
    first = min(fins, key=lambda s: s.center().Z)
    assert first.distance_to(end) < 0.6 and floor == pytest.approx(0 if cfg is CAPPED else short.T, abs=1e-6)
    start = short.helix(cfg)[0]
    for r in (70, 80):  # behind its start there is less room than the thinnest plate, 3.2 mm
        x, y = r * cos(radians(start - 1)), r * sin(radians(start - 1))
        if cfg is not ROLLED:  # the straight edge at the start of the first stave
            x, y = short.HALF - 1.5, -r
        low = min(v.Z for v in (Edge.make_line((x, y, floor - 1), (x, y, 60)) & first).vertices())
        assert low - floor < 3.2, r
    if cfg is not ROLLED:  # tabs run through the staves, and the edge lies on them over the whole length
        staves = [s for s in parts if s.kind == "cartridge_stave"]
        assert all(min(f.distance_to(s) for s in staves) < 1e-3 for f in fins)
        assert all(min(a.distance_to(b) for b in fins if b is not a) < 1.5 for a in fins)


def _upright(cfg):
    """The cartridge in the frame of its tube, closed end down: boards by name, in the order they were made, and screws."""
    back = (kits(cfg)[cfg.feeder].place * short.tube_frame(cfg).location).inverse()
    boards, screws = kits(cfg)[cfg.feeder].units()["helical_cartridge"]
    out = {}
    for s in boards:
        out.setdefault(s.kind, []).append(s.moved(back))
    return out, [s.moved(back) for s in screws]


def _span(solid, x, y) -> tuple[float, float]:
    """Where a line along the tube goes in and out of a solid."""
    zs = [v.Z for v in (Edge.make_line((x, y, -50), (x, y, 400)) & solid).vertices()]
    return min(zs), max(zs)


@pytest.mark.parametrize("cfg", [STAVE, CAPPED], ids=lambda c: c.feeder)
def test_baffles_overlap_like_shingles(cfg):
    """At each of the twelve laps a piece on its way to the mouth only ever steps down, from the crest to the wall, and
    also with birch 0.3 mm off its thickness. Nothing passes through under a lap: the riser closes
    it down to a slit of 2 mm at the crest."""
    parts, _ = _upright(cfg)
    fins, risers = parts["cartridge_baffle"], parts["baffle_riser"]
    crest = (short.FACE_IN - short.FIN) / short.COS
    wall, off = short.FACE_IN / short.COS, 0.3
    assert len(fins) == short.FINS == 13 and len(risers) == 12
    for j, riser in enumerate(risers):
        turn = 270 - 45 * (j + 0.5)
        steps, gaps = [], []
        for r in (crest + 1.5, crest + 4, crest + 5.5, crest + 7, crest + 12, wall - 1):
            x, y = r * cos(radians(turn)), r * sin(radians(turn))
            (low, top), (_, start) = _span(fins[j], x, y), _span(fins[j + 1], x, y)
            steps.append(top - start)
            gaps.append(low - start)
            if low - start > 2.1:  # a line across the lap, half way up; any slit below that is too thin for a plate of 3.2
                u = Vector(-sin(radians(turn)), cos(radians(turn)), 0) * 10
                m = Vector(x, y, (low + start) / 2)
                assert Edge.make_line(m - u, m + u).distance_to(riser) < 1e-6, (j, r)
        assert steps == sorted(steps) and 3.3 <= steps[0] < 4.7 and 11 < steps[-1] < 13.5, steps
        assert steps[0] - 2 * off / 2 / cos(short.shingles(cfg).lean) > 2.5  # one board thin, the other thick
        assert gaps[0] > 0.3 and gaps[-1] > 3.2, "without the riser the thinnest plate would slip through"
        # what is left open round the riser, and that it cannot fall out: the boards draw together towards the axis
        assert max(riser.distance_to(b) for b in fins[j:j + 2]) < 0.2
        assert max(sorted(riser.distance_to(s) for s in parts["cartridge_stave"])[:2]) < 0.2
        inwards = Vector(cos(radians(turn)), sin(radians(turn)), 0) * -2
        assert sum(analysis.common_volume(riser.moved(Location(inwards)), b) for b in fins[j:j + 2]) > 1
    top = max(s.bounding_box().max.Z for s in parts["cartridge_stave"])
    assert top == pytest.approx(short.LENGTH) and max(f.bounding_box().max.Z for f in fins) < short.LENGTH


@pytest.mark.parametrize("cfg", [STAVE, CAPPED], ids=lambda c: c.feeder)
def test_staves_are_locked_along_the_tube(cfg):
    """The flange slides on between the corners, turns by 22.5 deg into the notches of the staves and holds them both
    ways. The baffles follow from the inside, so the order of assembly works."""
    parts, _ = _upright(cfg)
    staves, half = parts["cartridge_stave"], 180 / short.SIDES

    def overlap(solid, z=0.0, turn=0.0):
        moved = solid.moved(Location((0, 0, z), (0, 0, turn)))
        return sum(analysis.common_volume(moved, s) for s in staves)

    locks = [(parts["cartridge_flange"][0], 1)] + [(s, -1) for s in parts.get("cartridge_rear_lock", [])]
    assert len(locks) == (2 if cfg is CAPPED else 1)
    for ring, way in locks:
        assert all(overlap(ring, way * z, half) < 1e-3 for z in (0, 1, 5, 20, 60)), "it does not slide on"
        assert all(overlap(ring, 0, a) < 1e-3 for a in (0, 5, 11, 17, half)), "it does not turn"
        assert overlap(ring, 0.5) > 5 and overlap(ring, -0.5) > 5, "it does not lock"
    out = [Vector(cos(radians(270 - 45 * j)), sin(radians(270 - 45 * j)), 0) for j in range(short.FINS)]
    fins = parts["cartridge_baffle"]
    for j, fin in enumerate(fins):  # one after the other from the closed end, straight out of its slots, then free to shift
        for pull, z in ((1, 0), (2, 0), (3.2, -0.5), (6, -0.5)):
            moved = fin.moved(Location(out[j] * -pull + Vector(0, 0, z)))
            assert sum(analysis.common_volume(moved, s) for s in (*staves, *fins[:j])) < 1e-3, (j, pull)


def test_the_two_closed_ends():
    """A: 16 closed slots and four flush screws in one board. B: a cap on four axial screws, which leaves
    the barrel whole as it comes off, and nothing but the cap behind the staves."""
    end = next(b for b in kits(STAVE)[STAVE.feeder].boards if b.name == "cartridge_end")
    assert Counter("slot" if w.length > 20 else "hole" for w in end.sketch.inner_wires()) == {"slot": 16, "hole": 4} and end.t == 6
    parts, screws = _upright(CAPPED)
    cap = parts.pop("cartridge_back_cap")[0]
    assert (cap.bounding_box().min.Z, cap.bounding_box().max.Z) == pytest.approx((-short.THIN, 0), abs=1e-6)
    own = [s for s in screws if s.kind == "m3_csk_16"]
    assert len(own) == 4 and all(s.distance_to(cap) < 0.3 and s.bounding_box().min.Z >= -short.THIN - 0.01 for s in own)
    barrel = [s for some in parts.values() for s in some] + [s for s in screws if s not in own and s.kind != "m3_nut"]
    for back in (0.5, 3, 10, 30):
        away = [s.moved(Location((0, 0, -back))) for s in (cap, *own)]
        assert analysis.interferences(away, barrel) == [], back
    assert sum(s.kind == "m3_csk_12" for s in screws) == 4  # these keep hoop and lock ring together
    low = {k: min(s.bounding_box().min.Z for s in v) for k, v in parts.items()}
    assert (low["cartridge_stave"], low["cartridge_rear_hoop"]) == pytest.approx((0, 0), abs=1e-6)


def test_table_sieve_passes_nothing_over_80_mm():
    """It lies loose on the mouth of any cartridge while that stands on a table."""
    face = short.table_sieve()
    size = face.bounding_box().size
    assert size.X == pytest.approx(210, abs=0.01) == size.Y and len(face.faces()) == 1
    openings = [w.bounding_box().size for w in face.inner_wires()]
    assert len(openings) == 4 and all(75 <= max(o.X, o.Y) <= 80 for o in openings)
    for cfg in (STAVE, CAPPED, ROLLED):
        back = (kits(cfg)[cfg.feeder].place * short.tube_frame(cfg).location).inverse()
        tube = [s.moved(back) for s in kits(cfg)[cfg.feeder].units()["helical_cartridge"][0]]
        sieve = Pos(0, 0, short.LENGTH) * extrude(face, amount=short.THIN)
        sieve.label = "sieve"
        assert analysis.interferences([sieve], tube) == [] and min(sieve.distance_to(s) for s in tube) < 1e-3
        assert max(s.bounding_box().max.Z for s in tube) == pytest.approx(short.LENGTH)
        assert "table_sieve_3mm" in feeder_sheets(cfg) and "sieve" not in {s.kind for s in tube}


def test_guide_turns_pieces_away_from_the_exit():
    """Lines from the middle of the mouth meet the wall on the exit side, and nothing towards the loading side."""
    guide = _guide(STAVE)

    def blocked(degrees_, z=262):  # 0 is the heading of the tube, positive to the left
        a = radians(degrees_)
        ray = Edge.make_line((-90, 0, z), (-90 + 100 * cos(a), 100 * sin(a), z))
        return ray.distance_to(guide) < 1e-6

    assert all(blocked(a) for a in (-90, -70, -50, -30))
    assert not any(blocked(a) for a in (0, 20, 45, 70))


@pytest.mark.parametrize("name", SHORT)
def test_guide_catches_what_falls_from_the_lower_mouth(name):
    """Straight down from the lower mouth, as far up as LEGO rides, a piece meets the guide or lands inside C2,
    never on the feeder plate."""
    cfg, guide = PRESETS[name], _guide(PRESETS[name])
    for deg in range(-40, 41, 5):
        p = _tube_at(cfg, -84 * cos(radians(deg)), -84 * sin(radians(deg)), short.LENGTH + 4)[1]
        inside = hypot(p.X, p.Y) < cfg.channel_od / 2 - 3
        assert inside or Edge.make_line(p, (p.X, p.Y, 0)).distance_to(guide) < 1e-6, deg


@pytest.mark.parametrize("name", SHORT)
def test_cameras_of_c3_and_c4_see_their_whole_channel(name):
    """Nothing of the feeder stands in the cone from a camera to the rotor below it. The guide hides a strip of C2."""
    cfg = PRESETS[name]
    own = [s for n in (name, "c2_stand", "c3_stand") for s in kits(cfg)[n].parts()]
    for channel in ("C3", "C4"):
        c = channel_center(cfg, channel)
        for k in range(24):
            for r in (45, 98):
                x, y = r * cos(radians(15 * k)), r * sin(radians(15 * k))
                ray = Edge.make_line((c.X, c.Y, c.Z + 190), (c.X + x, c.Y + y, c.Z + 19))
                box_ = ray.bounding_box()
                assert not [s.kind for s in own if _close(ray, s, 0.01)], (channel, k, r, box_)


@pytest.mark.parametrize("way", ["straight up", "square to the tube"])
@pytest.mark.parametrize("name", SHORT)
def test_cartridge_lifts_off_without_touching_anything(name, way):
    """One hand, no fastener, no belt. How the pinion lets go of the teeth is tested on its own."""
    cfg = PRESETS[name]
    tube, others = _cartridge(cfg)
    up = Vector(0, 0, 1) if way == "straight up" else (_tube_at(cfg, 1, 0, 0)[0] - _tube_at(cfg, 0, 0, 0)[0]).normalized()
    others = [s for s in others if s.bounding_box().max.Z > cfg.feeder_plate_top - 1]
    tube = [s for s in tube if s.kind not in ("flight", "cartridge_baffle", "baffle_riser")]  # inside the barrel
    for step in (2, 10, 25, 50, 100, 150, 200, 260):
        lifted = [s.moved(Location(up * step)) for s in tube]
        for s, original in zip(lifted, tube):
            s.label = original.label
        assert analysis.interferences(lifted, others if step > 8 else [s for s in others if s.kind != "drive_pinion"]) == [], step
    assert analysis.clearance(lifted, others, 30) > 20


@pytest.mark.parametrize("name", SHORT)
def test_cartridge_stands_on_its_flat_closed_end(name):
    cfg = PRESETS[name]
    end = next(b for b in kits(cfg)[name].boards if b.name in ("cartridge_end", "cartridge_back_cap"))
    assert not [w for w in end.sketch.inner_wires() if w.length > 40]  # joints only; boxes of curves grow once a part is meshed
    back = (kits(cfg)[name].place * short.tube_frame(cfg).location).inverse()
    tube = [s.moved(back) for some in kits(cfg)[name].units()["helical_cartridge"] for s in some]
    assert min(s.bounding_box().min.Z for s in tube) == pytest.approx(-short.THIN if cfg is CAPPED else 0, abs=0.01)  # its screws are flush
    # and does not fall over: its centre of gravity lies near the middle of a foot of 210 mm
    props = sum((analysis.solid_props(s, MATERIALS[s.mat].density) for s in tube), analysis.MassProps())
    assert hypot(props.cog.X, props.cog.Y) < 5 and props.cog.Z < short.HOOP_Z < 200
    assert max(hypot(v.X, v.Y) for s in tube for v in s.vertices()) <= short.FLANGE + 0.01


# Feeder plate: sub-plate, room for C1 and drill template ---------------------

@pytest.mark.parametrize("name", SHORT)
def test_sub_plate_frees_the_whole_feeder(name):
    """Four M5 bolts on a rectangle hold it, clear of the beams, of the chute and of the stand of C2."""
    cfg = PRESETS[name]
    kit, sorter = kits(cfg)[name], build_sorter(cfg)
    units, bolts = kit.units(), sorted((round(x, 6), round(y, 6)) for x, y, r in kit.holes() if r == 2.6)
    assert len(bolts) == len(kit.holes()) == 4 and bolts == sorted(short.SUBPLATE_BOLTS)
    assert len({x for x, _ in bolts}) == len({y for _, y in bolts}) == 2
    foot, screws = units["feeder_subplate"]
    assert Counter(s.kind for s in screws if s.kind.startswith("m5")) == {"m5_cap_20": 4, "m5_nut": 4}
    plate, box_ = foot[0], foot[0].bounding_box()
    assert (box_.min.Z, box_.max.Z) == pytest.approx((0, cfg.deck_ply), abs=1e-6) and cfg.deck_ply == 6
    inner = cfg.frame_half - cfg.ext / 2
    assert inner == 310 and max(abs(box_.min.X + cfg.chute_x), abs(box_.max.X + cfg.chute_x), abs(box_.min.Y), abs(box_.max.Y)) < inner - 10
    rim = cfg.chute_outer / 2 + 0.5
    assert analysis.clearance([plate], [box(-rim, rim, -rim, rim, -20, 20)]) > 10
    assert analysis.clearance([plate], kits(cfg)["c2_stand"].parts(), 40) >= 8
    # the cradle is held from below by four flush screws in the sub-plate, not in the feeder plate
    flush = [s for some in units["roller_cradle"] for s in some if s.kind == "m3_csk_16"]
    assert len([s for s in flush if s.distance_to(plate) < 0.3 and s.bounding_box().min.Z >= -1e-6]) == 4
    # bolts out, it comes straight up with cradle, motor and guide on it
    up = [s for some in units.values() for pair in some for s in pair if not s.kind.startswith("m5")]
    rest = solids(sorter, "frame", "chute")
    back = Location((-cfg.chute_x, 0, -cfg.feeder_plate_top))
    rest = [s.moved(back) for s in rest] + [s for c in ("C2", "C3", "C4") for s in leaves(build_channel(cfg, c))]
    rest += [s for n in ("c2_stand", "c3_stand") for s in kits(cfg)[n].parts()]
    slow = ("cartridge_gear_hoop", "cartridge_baffle", "baffle_riser", "flight")
    for lift in (0.2, 5, 40):
        assert analysis.interferences([s.moved(Location((0, 0, lift))) for s in up if s.kind not in slow], rest) == [], lift


def test_v2_c1_fits_on_the_same_four_bolts():
    """On a sub-plate of its own, 200.5 mm from C2 and as far before its exit as in V2."""
    r = analysis.c1_on_the_bolts(STAVE)
    gaps = r["gaps_mm"]
    assert r["centre_distance_mm"] == 200.5 and r["centre_x_y_mm"] == [116.1, -178.9]
    assert gaps["body_to_C2"] == pytest.approx(2.5, abs=0.1) and gaps["body_to_beams_in_plan"] == pytest.approx(11.1, abs=0.1)
    assert min(gaps[k] for k in ("body_to_C3", "body_to_C4", "legs_to_C3", "legs_to_C4")) >= 40
    assert gaps["legs_to_chute_opening"] == pytest.approx(38.7, abs=0.1)
    assert r["leg_circle_free_of_c2_deg"] >= 270 and r["v2_legs_to_c2_mm"] >= 40
    # its centre lies among the bolts, so one flat board reaches from them to every leg
    (x0, y0), (x1, y1) = min(short.SUBPLATE_BOLTS), max(short.SUBPLATE_BOLTS)
    x, y = r["centre_x_y_mm"]
    assert x0 < x - STAVE.chute_x < x1 and y0 < y < y1


def _round_holes(face):
    """Centre and radius of every round hole of a flat face."""
    arcs = [e for w in face.inner_wires() for e in w.edges() if len(w.edges()) <= 2 and e.geom_type == GeomType.CIRCLE]
    return [(e.arc_center, e.radius) for e in arcs]


@pytest.mark.parametrize("name", SHORT)
def test_drill_template_matches_the_feeder_plate(name):
    """Laid on the real plate by the chute opening alone, each of its ten holes is over one of the plate."""
    cfg = PRESETS[name]
    plate = by_label(build_sorter(cfg), "feeder_plate")
    top = max(plate.faces().filter_by(GeomType.PLANE), key=lambda f: (round(f.center().Z, 3), f.area))
    corners = next([v.center() for v in w.vertices()] for w in top.inner_wires() if w.length == pytest.approx(4 * 97, abs=1e-3))
    xs, ys = sorted(v.X for v in corners), sorted(v.Y for v in corners)
    assert len(corners) == 4 and (xs[-1] - xs[0], ys[-1] - ys[0]) == pytest.approx((97, 97), abs=1e-3)
    opening = Vector((xs[0] + xs[-1]) / 2, (ys[0] + ys[-1]) / 2, top.center().Z)
    t = drill_template(cfg)
    left, right, *keys = t.values()
    cross = next(w.bounding_box() for w in right.inner_wires() if len(w.edges()) == 20)  # the slots of the three keys
    shift = opening - cross.center()
    holes = [(c + shift, r) for f in (left, right) for c, r in _round_holes(f)]
    real = [(c, r) for c, r in _round_holes(top)]
    assert len(holes) == 10 and len(set((round(c.X, 2), round(c.Y, 2)) for c, _ in holes)) == 10
    for c, r in holes:
        off, radius = min((hypot(c.X - p.X, c.Y - p.Y), q) for p, q in real)
        assert off <= 0.01 and r < radius, (c, off)
    # the three keys go through the slots into the opening and rest on the template. There they fit, and hold it both
    # ways and square: a little shift or turn runs into the plate
    lay_at = Location(opening)
    placed = [extrude(plane * key, amount=1.5, both=True) for key, planes in zip(keys, (
        (Plane.XZ.offset(-KEYS_AT), Plane.XZ.offset(KEYS_AT)), (Plane.YZ,))) for plane in planes]
    assert len(placed) == 3 and all(analysis.common_volume(a, b) < 1e-3 for a, b in combinations(placed, 2))
    assert all(analysis.common_volume(k, extrude(right, amount=3)) < 1e-3 and k.bounding_box().min.Z == pytest.approx(-8) for k in placed)

    def clash(x=0.0, y=0.0, turn=0.0):
        return sum(analysis.common_volume(k.moved(lay_at * Location((x, y, 0), (0, 0, turn))), plate) for k in placed)

    assert clash() < 1e-3
    assert all(clash(*move) > 0.5 for move in ((0.2, 0), (-0.2, 0), (0, 0.2), (0, -0.2), (0, 0, 0.3), (0, 0, -0.3)))
    lay = extrude(left, amount=3), extrude(right, amount=3)
    assert analysis.common_volume(*lay) < 1e-3 and lay[0].distance_to(lay[1]) < 0.1  # the dovetails
    a, b = lay[0].moved(Location((-1.5, 0, 0))), lay[1]
    assert analysis.common_volume(a, b) > 1, "the halves can be pulled apart in the plane"
    # and the DXF is these very halves: distances between the holes, and the bed
    faces = feeder_sheets(cfg)["drill_template_3mm"]
    sheet = {f.label: f for f in faces}

    def distances(face):
        return sorted((a - b).length for (a, _), (b, _) in combinations(_round_holes(face), 2))

    assert set(sheet) == set(t)
    for part_ in ("drill_template_left", "drill_template_right"):
        assert distances(sheet[part_]) == pytest.approx(distances(t[part_]), abs=0.01)
    size = Compound(children=list(faces)).bounding_box().size
    assert size.X <= 400 and size.Y <= 300


# Manufacturing and exports -----------------------------------------------

SHEETS = {  # parts on each sheet and the bed it needs
    "bin_45deg_3mm": (5, 300, 300), "bin_30deg_bottom_3mm": (6, 400, 300),
    "chute_upper_3mm": (2, 398, 298), "chute_lower_3mm": (7, 398, 298),
    "hood_3mm": (5, 400, 300), "hood_top_3mm": (5, 400, 300),
    "bottom_deck_locators_3mm": (6, 400, 300), "bottom_deck_6mm": (1, 600, 600),
    "deck_ribs_6mm": (12, 400, 300),
    "hub_rings_3mm": (3, 398, 298), "hub_assembly_gauge_3mm": (3, 300, 300)}


def test_only_the_deck_needs_more_than_a_400_mm_bed():
    big = []
    for name, faces in laser_sheets(CFG).items():
        size = Compound(children=faces).bounding_box().size
        if max(size.X, size.Y) > 400 or min(size.X, size.Y) > 300:
            big.append(name)
    assert big == ["bottom_deck_6mm"] and len(laser_sheets(CFG)) == 11


def test_every_plywood_part_has_a_dxf():
    """Compared by area: each flat wooden part of drum and chute is on a sheet. The square base
    board, the feeder plate and the yokes of the cradle are sawn, not laser-cut."""
    drawn = [f.area for faces in laser_sheets(CFG.with_(kerf=1e-9)).values() for f in faces]
    cut = [s for s in solids(build_sorter(CFG), "drum", "chute") if s.mat in ("ply", "ply_front", "board")]
    assert len(cut) == 195
    lost = {s.label for s in cut
            if not any(abs(s.volume / t - a) < 0.001 * a for t in (3, 6) for a in drawn)}
    assert lost == set()


def test_every_laser_sheet_is_exported(tmp_path):
    sheets = laser_sheets(CFG)
    assert set(sheets) == set(SHEETS)
    for name, faces in sheets.items():
        count, wide, tall = SHEETS[name]
        path = tmp_path / f"{name}.dxf"
        write_dxf(faces, path)
        entities = list(ezdxf.readfile(path).modelspace())
        assert {e.dxf.layer for e in entities} == {"CUT"}
        assert len(faces) == count
        # a line or an arc for every edge of every part
        assert len(entities) == sum(len(w.edges()) for f in faces for w in f.wires()), name
        points = [p for e in entities if e.dxftype() == "LINE" for p in (e.dxf.start, e.dxf.end)]
        for axis, limit in enumerate((wide, tall)):
            values = [p[axis] for p in points]
            assert 100 < max(values) - min(values) <= limit, name
        for a, b in combinations(faces, 2):
            assert a.distance_to(b) > 2


def test_kerf_grows_outlines_and_shrinks_slots():
    spec = upper_spec(CFG, 45)
    nominal = {f.label: f for f in flat_sheet(CFG, spec, kerf=0)}
    for face in flat_sheet(CFG, spec, kerf=0.2):
        plain = nominal[face.label]
        # 0.1 a side; the sharp corner at the slanted front reaches a little further
        assert 0.199 < face.bounding_box().size.X - plain.bounding_box().size.X < 0.31
        length = sum(w.length for w in plain.wires())
        assert face.area - plain.area == pytest.approx(0.1 * length, rel=0.02)


def test_step_export_is_ap242_and_reads_back(tmp_path):
    path = tmp_path / "chute.step"
    chute = sub(build_sorter(CFG), "chute")
    export_step_file(chute, path)
    assert "AP242_MANAGED_MODEL_BASED_3D_ENGINEERING" in path.read_text()[:2000]
    back = import_step(path)
    assert [c.label for c in child(back, "chute").children] == [c.label for c in chute.children]
    assert {"hood_roof", "hood_lip", "hood_sill", "hood_cheek_left", "pivot_rod", "pushrod",
            "crank_arm", "servo_2"} <= {s.label for s in leaves(back)}
    assert len(list(leaves(back))) == len(list(leaves(chute)))
    assert back.volume == pytest.approx(sum(s.volume for s in leaves(chute)), rel=1e-6)
    assert (back.bounding_box().center() - chute.bounding_box().center()).length < 0.01


def test_glb_keeps_names_and_colours(tmp_path):
    path = tmp_path / "sorter.glb"
    export_glb(build_sorter(CFG), path)
    raw = path.read_bytes()
    gltf = json.loads(raw[20:20 + struct.unpack("<I", raw[12:16])[0]])
    nodes = gltf["nodes"]

    def below(name, among):
        node = next(nodes[i] for i in among if nodes[i].get("name") == name)
        return node.get("children", [])

    every = range(len(nodes))
    assert set(SUBASSEMBLIES) <= {n.get("name") for n in nodes}
    drum = below("drum", every)
    assert {nodes[i]["name"] for i in drum} == {
        "shaft_rotor", "level_1", "level_2", "bottom_ring"}
    assert below("side_left", below("bin_L1_1", below("level_1", drum))) is not None
    assert len(below("bottom_ring", drum)) == 15
    assert len(gltf["materials"]) >= 10


PAGE = files("tinysorter_cad").joinpath("viewer.html").read_text(encoding="utf-8")


def test_viewer_has_no_external_resources():
    assert not re.search(r"https?://|src=|@import|fetch\(|XMLHttp|import\(", PAGE)
    assert {PAGE.count(f"/*{name}*/null") for name in ("SCENES", "TREES", "MESHES")} == {1}


def test_viewer_mobile_toggle_present():
    """A narrow screen gets a button that hides the panel; both other pages are one tap away."""
    narrow = PAGE[PAGE.index("@media (max-width: 640px)"):PAGE.index("</style>")]
    assert "#toggle { display: block; }" in narrow and "body.collapsed #panel { display: none; }" in narrow
    assert '<button type="button" id="toggle"' in PAGE and 'off ? "Controls" : "Hide"' in PAGE
    assert '<a href="index.html">Home</a>' in PAGE and '<a href="bom.html">BOM</a>' in PAGE


def test_viewer_defaults_to_orthographic_and_catia():
    assert 'proj = q.get("proj") === "persp" ? "persp" : "ortho"' in PAGE
    assert 'nav = q.get("nav") === "standard" ? "standard" : "catia"' in PAGE
    for event in ("mousedown", "auxclick", "contextmenu"):
        handler = PAGE[PAGE.index(f'addEventListener("{event}"'):][:260]
        assert "preventDefault()" in handler, event


def test_viewer_opens_on_an_upper_bin():
    scene = viewer_scene(CFG, [])
    assert (scene["upperIndex"], scene["bottomIndex"], scene["levels"]) == (-22.5, -15, 2)
    assert 'q.has("angle") ? +q.get("angle") || 0 : upperIndex' in PAGE
    assert "[[upperIndex, " in PAGE and "[bottomIndex, " in PAGE


def test_viewer_has_catia_cursors_and_rotation_circle():
    """Presence only; the gestures themselves were driven in a browser, see the README."""
    for name in ("idle", "pan", "orbit", "roll", "zoom"):
        assert re.search(rf"^  {name}: \[\"M", PAGE, re.M) and f"var(--{name})" in PAGE
    assert "data:image/svg+xml," in PAGE and '<canvas id="overlay"' in PAGE
    assert "0.38 * Math.min(W, H)" in PAGE


def test_viewer_focuses_every_part_of_a_bom_row(variant):
    """`?focus=<row>` finds the same number of parts as the bill of materials marks in its picture."""
    assert 'q.get("focus") || q.get("select")' in PAGE and "(g.b || []).includes(wanted)" in PAGE
    scene = viewer_scene(PRESETS[variant], [])
    names = {n for node in scene["tree"][:-1] for path, _ in _tree_leaves(node) for n in path.split("/")}
    assert {k for k, _ in scene["tools"].values()} <= names  # the parts that loose tools are used on
    assert set(scene["tools"]) == ({"table_sieve_3mm", "drill_template_3mm"} if variant != "c1_c4" else set())
    assert variant != CAPPED.feeder or {"cartridge_rear_hoop", "cartridge_rear_lock", "cartridge_back_cap"} <= names
    for wanted in ('id="focusBar"', 'id="focusClear"', "if (wanted) clearFocus()", "frameFocus()", "unfoldTo(first)"):
        assert wanted in PAGE, wanted
    found = Counter(i for node in scene["tree"][:-1] for _, leaf in _tree_leaves(node) for i in leaf["b"])
    qty = {r["id"]: r["qty"] for r in _bom(variant)["rows"]}
    assert set(found) <= set(qty)
    one_leaf = [k for k in found if not re.search(r"mm$|v2_c\d$|lazy_susan", k)]
    assert len(one_leaf) > 50 and {k: found[k] for k in one_leaf} == {k: qty[k] for k in one_leaf}
    assert found["bin_45deg_3mm"] == 16 * 5 and found["lazy_susan_lower"] == 2 and found["v2_leds"] == 3


MOUTH = {"hood_roof", "hood_lip", "hood_sill", "hood_cheek_left", "hood_cheek_right", "fasteners"}
FLAP = {"flap_panel", "pivot_rod", "m3_csk_5_1", "m3_csk_5_2", "m3_nut_1", "m3_nut_2", "crank_arm", "m3_cap_12",
        "m3_locknut", "m3_grub_3_1", "m3_grub_3_2", "rod_collar"}
LINKAGE = {"horn", "pushrod", "servo_standoff_1", "servo_standoff_2", "fasteners"}
TREE = {
    "frame": {"aluminum_frame", "plywood_panels", "feet"},
    "frame/aluminum_frame": {"posts", "base_beams", "top_beams", "gantry_beam", "corner_brackets",
                              "corner_screws"},
    "frame/plywood_panels": {"base_board", "feeder_plate", "panel_screws"},
    "shaft_and_drive": {
        "nema23", "motor_bolts", "motor_bracket", "motor_shim", "bracket_screws", "belt_tensioner", "pulley_20t", "gt2_belt",
        "lazy_susan_lower", "base_bolts", "bearing_6807", "bearing_housing", "as5600_module", "as5600_holder",
        "head_screws", "index_sensor"},
    "shaft_and_drive/belt_tensioner": {"tensioner_slide", "m5_cap_40", "m5_nut"},
    "drum": {"shaft_rotor", "level_1", "level_2", "bottom_ring"},
    "drum/shaft_rotor": {
        "shaft_2020", "top_collar", "magnet_cap", "encoder_magnet", "m3_grub_12", "m3_nut",
        "drive_wheel_188t", "turntable_upper", "shaft_coupler", "rotor_screws"},
    "drum/bottom_ring": {"bottom_deck", "deck_ribs", "deck_locators",
                         *(f"bin_B_{i}" for i in range(1, 13))},
    "drum/level_2": {"hub", *(f"bin_L2_{i}" for i in range(1, 9))},
    "drum/level_2/hub": {"hub_ledge", "hub_step", "hub_hook_ring", "shaft_collar_1", "shaft_collar_2",
                         *(f"{n}_{i}" for n in ("t_slot_screw", "m3_nut") for i in range(1, 5)),
                         *(f"m3_cap_{n}_{i}" for n in (12, 16) for i in (1, 2))},
    "chute": {"chute_walls", "chute_mounts", "bushings",
              *(f"{n}_{k}" for n in ("hood", "flap", "linkage") for k in LEVELS)},
    "chute/chute_walls": {
        "chute_upper_side_left", "chute_upper_side_right", "chute_upper_outer_wall",
        "chute_lower_side_left", "chute_lower_side_right", "chute_lower_outer_wall",
        "chute_lower_inner_wall", "chute_splice_left", "chute_splice_right", "fasteners"},
    "chute/hood_1": MOUTH, "chute/hood_2": MOUTH, "chute/flap_2": FLAP,
    "chute/linkage_2": {"servo_2", *LINKAGE},
}
STANDS = {"c2_stand", "c3_stand", "c2", "c3", "c4"}
FEEDERS = {"c1_c4": {"c1", "c2", "c3", "c4"}, **{name: {name, *STANDS} for name in SHORT}}
UNITS = {
    name: {"roller_cradle", "discharge_guide", "helical_cartridge", "feeder_subplate"} for name in SHORT}


def test_viewer_tree_is_the_assembly_tree(variant, tmp_path):
    meshes = []
    scene = viewer_scene(PRESETS[variant], meshes)
    assert [n["n"] for n in scene["tree"]] == [*SUBASSEMBLIES, "human_1600mm"]
    assert "c" not in scene["tree"][-1]  # one leaf: the page hides it by its path

    def at(path):
        node = {"c": scene["tree"]}
        for name in path.split("/"):
            node = next(c for c in node["c"] if c["n"] == name)
        return node

    expected = TREE | {"feeder": FEEDERS[variant]}
    if variant in UNITS:
        expected[f"feeder/{variant}"] = UNITS[variant]
    for path, names in expected.items():
        assert {c["n"] for c in at(path)["c"]} == names, path
    # 16 equal bins share the meshes of their five panels
    panels = {p["m"] for k in LEVELS for b in at(f"drum/level_{k}")["c"] if b["n"] != "hub"
              for p in b["c"]}
    assert len(panels) == 5
    path = tmp_path / "viewer.html"
    write_viewer({variant: scene}, meshes, path)
    page = path.read_text(encoding="utf-8")
    assert "*/null" not in page and not re.search(r"https?://", page) and scene["name"] == FEEDER_NAMES[variant]
    # a machine that shares its sub-assemblies with another one adds next to nothing
    alone = path.stat().st_size
    write_viewer({variant: scene, "twin": scene}, meshes, path)
    assert 0 < path.stat().st_size - alone < 500


# Bought or bonded units that may show more than one material as a single leaf
INDIVISIBLE = ("nema23", "as5600_module", "servo_")


def _tree_leaves(node, path=""):
    path = f"{path}/{node['n']}"
    if "c" not in node:
        yield path, node
    for c in node.get("c", ()):
        yield from _tree_leaves(c, path)


def test_no_mixed_material_leaf_nodes(variant):
    """Every leaf of the viewer is one part of one material, and the viewer, the CAD tree and so
    the GLB and STEP files have the same parts under names of their own."""
    meshes, cfg = [], PRESETS[variant]
    tree = viewer_scene(cfg, meshes)["tree"][:-1]
    found = [leaf for node in tree for leaf in _tree_leaves(node)]
    for path, leaf in found:
        ranges = meshes[leaf["m"]]["ranges"]
        assert len(ranges) == 1 or path.split("/")[-1].startswith(INDIVISIBLE), path
    paths = [path for path, _ in found]
    assert len(set(paths)) == len(paths), "two parts share a name, so they would toggle together"
    assert MODULES <= {p.split("/")[-1] for p in paths} and all(m in INDIVISIBLE for m in MODULES)

    def parts(node, path=""):
        path = f"{path}/{node.label}"
        if not node.children or node.label in MODULES:
            return {path: list(leaves(node))}
        return {k: v for c in node.children for k, v in parts(c, path).items()}

    cad = {k: v for n in SUBASSEMBLIES for k, v in parts(sub(build_sorter(cfg), n)).items()}
    assert set(cad) == set(paths)
    for path, solids_ in cad.items():
        assert len(solids_) == 1 or path.split("/")[-1] in MODULES, path


def test_viewer_mesh_cache_never_merges_different_parts():
    """The v0.2 bug: parts of equal size but another shape or colour were drawn as one mesh."""
    from tinysorter_cad.export import _pack
    twins = [part(box(0, 10, 0, 10, 0, 10), "a", "steel"), part(box(0, 10, 0, 10, 0, 10), "b", "ply"),
             part(box(0, 10, 0, 10, 0, 10) - cyl(2, -1, 11, 3, 5), "c", "steel"),
             part(box(0, 10, 0, 10, 0, 10) - cyl(2, -1, 11, 7, 5), "d", "steel")]
    packed = [json.dumps(_pack([s])) for s in twins]
    assert len(set(packed)) == 4


def test_viewer_moves_the_whole_linkage():
    """The page turns flap and horn about their own axes and shifts the pushrod; the same motion as
    in the CAD pose with the flap open."""
    scene = viewer_scene(CFG, [])
    chute = next(n for n in scene["tree"] if n["n"] == "chute")
    linkage = {c["n"]: c for n in chute["c"] if n["n"] == "linkage_2" for c in n["c"]}
    flap = next(n for n in chute["c"] if n["n"] == "flap_2")
    assert flap["pivot"] != linkage["horn"]["pivot"] and linkage["horn"]["flap"] == flap["flap"] == 2

    def rod(open_flap):
        chute_ = sub(build_sorter(CFG, open_flap=open_flap), "chute")
        return next(s for s in leaves(child(chute_, "linkage_2")) if s.label == "pushrod").center()

    moved = rod(2) - rod(None)
    assert [moved.X, moved.Z] == pytest.approx(linkage["pushrod"]["shift"], abs=1e-6)
    assert "parent.flap" in PAGE and "g.shift" in PAGE


def test_viewer_draws_every_part_where_the_cad_has_it(variant):
    meshes = []
    tree = viewer_scene(PRESETS[variant], meshes)["tree"]
    sorter = build_sorter(PRESETS[variant], 0)  # the page turns the drum itself

    def bounds(points):
        return [f(axis) for axis in zip(*points, strict=True) for f in (min, max)]

    def check(node, part, parent):
        if "c" in node:
            for c, solid in zip(node["c"], part.children, strict=True):
                check(c, solid, parent * part.location)
            return
        raw = base64.b64decode(meshes[node["m"]]["v"])
        flat = [v / 16 for v in struct.unpack(f"<{len(raw) // 2}h", raw)]
        x = node["x"]
        drawn = [[sum(x[4 * k + r] * p[k] for k in range(3)) + x[12 + r] for r in range(3)]
                 for p in zip(flat[::3], flat[1::3], flat[2::3], strict=True)]
        real = [tuple(p) for s in leaves(part, parent) for p in s.tessellate(0.25, 0.35)[0]]
        assert bounds(drawn) == pytest.approx(bounds(real), abs=0.1), node["n"]

    for name, node in zip(SUBASSEMBLIES, tree, strict=False):
        check(node, sub(sorter, name), Location())
