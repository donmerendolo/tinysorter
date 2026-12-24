"""Checks on the real solids: interference, clearances, retention, physics and exports."""

import base64
import json
import re
import struct
from collections import Counter
from functools import lru_cache
from importlib.resources import files
from itertools import combinations
from math import atan2, cos, degrees, hypot, pi, radians, sin, tan

import ezdxf
import pytest
from build123d import Axis, Box, Compound, Edge, GeomType, Location, Plane, Pos, Vector, Vertex, extrude, import_step
from nanocct.OSD import OSD_ThreadPool

from tinysorter_cad import analysis, bom
from tinysorter_cad.assembly import SUBASSEMBLIES, build_sorter, sub
from tinysorter_cad.bins import (
    bin_centers, bin_panels, bin_solids, bottom_spec, flat_sheet, forward_payload, nest, payload,
    upper_spec, write_dxf,
)
from tinysorter_cad.chute import (
    build_chute, hinge, hood_roof, hood_throat, joint_z, open_flap_face, set_flaps, sill_low,
)
from tinysorter_cad.core import MODULES, STOCK_CODE, box, child, cyl, leaves
from tinysorter_cad.drum import assembly_gauges, build_drum, deck_sketch, hub, hub_ring_sketches
from tinysorter_cad.export import (
    export_glb, export_step_file, laser_sheets, viewer_scene, write_viewer,
)
from tinysorter_cad.feeder import V2_CHANNELS, c2_frame, channel_center, tube_frame
from tinysorter_cad.frame import NEMA23_BOLT, beside, bracket_z, build_drive, tensioner_axis
from tinysorter_cad.params import PRESETS, SorterConfig

# pytest already runs one process per core; kernel threads on top of that only compete
OSD_ThreadPool.DefaultPool_s().Init(1)

CFG = PRESETS["c1_c4"]
HELICAL = PRESETS["helical"]
STATIONARY = [n for n in SUBASSEMBLIES if n != "drum"]


TALL = CFG.with_(upper_bin_angles=(45, 45, 45))  # the 3+1 machine
LEVELS = (1, 2)


def solids(sorter, *names):
    return [s for n in names for s in leaves(sub(sorter, n))]


def by_label(node, label):
    return next(s for s in leaves(node) if s.label == label)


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


def _fixed_parts(sorter, cfg, name):
    """Leaves of a fixed sub-assembly. The swept helix is slow to intersect, so it is shown
    to lie inside the tube bore and then replaced by a solid rod that fills the bore."""
    parts = solids(sorter, name)
    helix = next((s for s in parts if s.label == "helix"), None)
    if helix is None:
        return parts
    frame = Location((cfg.chute_x, 0, cfg.feeder_plate_top)) * tube_frame(cfg).location
    local = helix.moved(frame.inverse()).bounding_box()
    bore = cfg.tube_od / 2 - cfg.tube_wall
    assert max(abs(v) for v in (local.min.X, local.min.Y, local.max.X, local.max.Y)) <= bore
    assert local.max.Z < cfg.tube_length
    rod = cyl(bore - 0.01, local.min.Z, cfg.tube_length).moved(frame)
    rod.label = "helix"
    return [rod if s is helix else s for s in parts]


@pytest.mark.parametrize("name", STATIONARY)
def test_fixed_parts_do_not_overlap(variant, name):
    cfg = PRESETS[variant]
    sorter = build_sorter(cfg, open_flap=2)
    parts = _fixed_parts(sorter, cfg, name)
    assert analysis.self_interferences(parts) == []
    for other in STATIONARY[STATIONARY.index(name) + 1:]:
        assert analysis.interferences(parts, _fixed_parts(sorter, cfg, other)) == [], other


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


def test_sphere_passability_helical_to_c2():
    """80 mm: along the tube on the crests of the helix, over the lip and through the guide to
    the loading side of C2."""
    feeder = sub(build_sorter(HELICAL), "feeder")
    machine = solids(build_sorter(HELICAL), "frame", "chute", "feeder")
    helix = next(s for s in machine if s.label == "helix")
    path = analysis.ball_path_discharge(HELICAL, 80)
    hits, gap = analysis.ball_passage(path, 80, [s for s in machine if s is not helix])
    assert hits == [] and gap > 0.05
    assert {"discharge_guide", "tube", "C2_stator"} <= {s.label for s in machine}
    # the swept helix is slow to intersect; the distance to the ball's centre says the same
    assert min(helix.distance_to(Vertex(*p)) for p in path[::6]) > 40
    # landing: inside C2, left of the tube's heading; the exit to C3 is on the right
    here = (feeder.location * c2_frame(HELICAL)).inverse()
    end = (here * Pos(*path[-1])).position
    exit_ = (c2_frame(HELICAL).inverse() * Pos(*channel_center(HELICAL, "C3"))).position
    assert end.Y > 40 and exit_.Y < -40
    assert (end.X**2 + end.Y**2) ** 0.5 + 40 < HELICAL.channel_od / 2 - 3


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


@pytest.mark.parametrize("shift", [-9, 0, 9])
def test_motor_slides_along_the_belt(shift):
    """The whole stroke of the slots, 9 mm each way, at both ends and in the middle."""
    assert 8 <= CFG.belt_slot_travel <= 10
    unit = build_drive(CFG.with_(motor_shift=shift))
    drive = list(leaves(unit))
    moving = ("nema23", "motor_bolts", "pulley_20t", "belt_tensioner")
    motor = [s for n in moving for s in leaves(child(unit, n)) if s.label != "m5_cap_40"]
    assert len(motor) == 2 + 8 + 1 + 2  # the last two are the slide of the tensioner and its nut
    around = [s for c in unit.children if c.label not in moving for s in leaves(c)]
    around += [by_label(unit, "m5_cap_40"), *solids(build_sorter(CFG), "frame", "drum")]  # that screw stays put
    assert {"motor_bracket", "base_board", "post_1", "m5_cap_40"} <= {s.label for s in around}
    assert analysis.interferences(motor, around) == analysis.self_interferences(motor) == []
    body, bracket = by_label_in(drive, "motor_body"), by_label_in(drive, "motor_bracket")
    assert body.distance_to(bracket) < 1e-6  # lies flat on the plate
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
    """Positive control: 2 mm past the stroke the bolts and the pilot run into the bracket."""
    bracket = by_label(build_sorter(CFG), "motor_bracket")
    for way in (-1, 1):
        drive = build_drive(CFG.with_(motor_shift=11 * way))
        motor = [s for n in ("nema23", "motor_bolts") for s in leaves(child(drive, n))
                 if s.label.startswith(("motor_body", "m5_cap"))]
        hits = {a for a, _, _ in analysis.interferences(motor, [bracket])}
        assert "motor_body" in hits and sum(h.startswith("m5") for h in hits) == 4


def test_motor_bracket_is_reinforced():
    drive = build_drive(CFG)
    bracket = by_label(drive, "motor_bracket")
    low, top = bracket_z(CFG)
    assert top - low == 9
    m = -CFG.motor_offset
    # 7 mm left under the pilot recess, and nothing cut into the plate from below
    ray = Edge.make_line((m - 12, m + 12, top + 5), (m - 12, m + 12, low - 1))
    met = [v.Z for v in (ray & bracket).vertices()]
    assert max(met) == pytest.approx(top - 2) and min(met) == pytest.approx(low)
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
    corner = [s for c in build_drive(CFG.with_(motor_shift=shift)).children if c.label != "base_bolts"
              for s in leaves(c) if s.label.startswith(names) and s.center().Z < 200]
    assert {"motor_body", "motor_bracket", "tensioner_slide", "m5_cap_40"} <= {s.label for s in corner}
    gaps = {s.label: s.distance_to(swept) for s in corner}
    assert min(gaps.values()) >= 10 and gaps["tensioner_slide"] > 45 and gaps["m5_cap_40"] > 80


@pytest.mark.parametrize("shift", [-9, 0, 9])
def test_tensioner_pulls_along_the_belt_with_free_access(shift):
    drive = build_drive(CFG.with_(motor_shift=shift))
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
    drive = build_drive(CFG.with_(motor_shift=shift))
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
        "bearing_6807", "flanged_bushing", "bearing_608", "roller", "friction_roller", "encoder_magnet",
        "servo_standoff", "chute_lower_inner_wall", "motor_shaft", "thrust_axle", "thrust_roller"),
    "with its own set screws or solder": ("pulley_20t", "roller_coupler", "as5600_chip"),
    "hooked or laid on without tools": ("front", "back", "floor", "side", "gt2_belt", "tube", "helix", "bottom_cap"),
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
        assert sum(p.distance_to(b) < 1e-6 for p in profiles) == 2  # flat on both legs
        assert sum(s.distance_to(b) < 0.3 for s in screws) == 2
    # each profile of the frame is held by brackets at both ends; the corner posts by four
    held = Counter(p.label for p in profiles for b in brackets if p.distance_to(b) < 1e-6)
    assert len(held) == 16 and min(held.values()) >= 2
    boards = {n: by_label(frame, n) for n in ("base_board", "feeder_plate")}
    panel = list(leaves(child(frame, "plywood_panels", "panel_screws")))
    assert [sum(s.distance_to(b) < 0.3 for s in panel) for b in boards.values()] == [4, 8]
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

@lru_cache(maxsize=2)
def _bom(name):
    return bom.variant_bom(bom.CONFIGS[name])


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

    printed = Counter(s.kind for s in parts if s.mat in ("print", "print_flap", "helix"))
    assert quantities(bom.PRINTED) == dict(printed)
    grams = sum(rows[k]["grams_each"] * n for k, n in printed.items())
    volume = sum(s.volume for s in parts if s.kind in printed)
    assert grams == pytest.approx(volume * 0.75e-3, rel=0.01)  # 1.25 g/cm3 at 60 %

    # sheets cut times parts on a sheet gives every plywood part, with whole sheets only
    sheets, cut = laser_sheets(CFG), quantities(bom.LASER)
    assert set(cut) == set(sheets)
    supply = sum(cut[n] * len(f) for n, f in sheets.items()) - cut["hub_assembly_gauge_3mm"] * 2
    wood = [s for s in parts if s.mat in ("ply", "ply_front", "chute", "board")]
    assert supply == len(wood) - sum(quantities(bom.SAWN).values())
    # outlines carry half a kerf, so the sheets are a little larger than the parts
    net = sum(rows[n]["net_m2"] for n in cut if n != "hub_assembly_gauge_3mm")
    solid = sum(s.volume / min(s.bounding_box().size.Z, 6) for s in wood if s.kind == "bottom_deck")
    assert net > solid / 1e6 and rows["bottom_deck_6mm"]["net_m2"] == pytest.approx(solid / 1e6, rel=0.01)
    assert {k for k, r in rows.items() if r.get("fits_400x300") is False} == {"bottom_deck_6mm"}
    boards = {"base_board", "feeder_plate"} | ({"yoke_low", "yoke_high"} if variant == "helical" else set())
    assert quantities(bom.SAWN) == dict.fromkeys(boards, 1)


def test_bom_totals_and_unknown_parts(monkeypatch):
    v = _bom("c1_c4")
    assert v["totals"]["eur"] == pytest.approx(sum(r["qty"] * r["unit_eur"] for r in v["rows"]), abs=0.5)
    assert v["totals"]["eur"] == pytest.approx(sum(v["totals"]["eur_by_category"].values()), abs=0.01)
    # positive control: a part that nobody has classified stops the build
    monkeypatch.delitem(bom.BOUGHT, "gt2_belt")
    with pytest.raises(ValueError, match="gt2_belt"):
        bom.variant_bom(CFG)


def test_bom_and_index_have_no_external_resources(tmp_path):
    base = _bom("c1_c4")
    written = bom.write_bom({"c1_c4": base, "helical": base, "3+1": base}, tmp_path)
    assert [p.name for p in written] == ["bom.json", "bom.html", "index.html"]
    for path in written:
        page = path.read_text(encoding="utf-8")
        assert not re.search(r"https?://|src=|@import|fetch\(|XMLHttp|import\(|url\(", page), path.name
        assert "*/null" not in page and "<!--" not in page.replace("<!DOCTYPE", "")
    data = json.loads(written[0].read_text(encoding="utf-8"))
    assert set(data["variants"]) == set(PRESETS) and data["version"]
    page, landing = (p.read_text(encoding="utf-8") for p in written[1:])
    for wanted in ('id="search"', 'id="category"', 'id="csv"', 'id="variants"', "localStorage", "max-width: 640px"):
        assert wanted in page, wanted
    links = set(re.findall(r'href="([^"]+)"', landing))
    assert links == {"viewer.html", "bom.html", "bom.json", *(f"{n}.dxf" for n in laser_sheets(CFG))}
    assert len(links) == 14


# Configuration -----------------------------------------------------------

def test_bin_grid():
    assert CFG.bin_count == HELICAL.bin_count == 28 and TALL.bin_count == 36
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
        {"c1_c4": 1163, "helical": 667}[variant], abs=2)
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
    if variant == "helical":
        assert r["friction_drive"]["slip_margin"] >= 2
        assert r["friction_drive"]["nema17_margin"] >= 1.5
        assert r["friction_drive_dusty_rubber"]["slip_margin"] >= 1.2


@pytest.mark.parametrize("name", PRESETS)
def test_three_upper_levels_still_build(name):
    """The 3+1 machine: one more level_pitch, and nothing else changes."""
    cfg = PRESETS[name].with_(upper_bin_angles=(45, 45, 45))
    assert cfg.bin_count == 36 and cfg.feeder_plate_top == PRESETS[name].feeder_plate_top + cfg.level_pitch
    assert cfg.chute_bottom_z == CFG.chute_bottom_z and joint_z(cfg) == joint_z(CFG)
    assert hood_throat(cfg) == pytest.approx(hood_throat(CFG))
    for angle, flap in ((cfg.upper_index_deg, 3), (cfg.bottom_index_deg, None), (0, 1)):
        sorter = build_sorter(cfg, angle, flap)
        drum = solids(sorter, "drum")
        fixed = {n: _fixed_parts(sorter, cfg, n) for n in STATIONARY}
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


# Helical cartridge -------------------------------------------------------

def _cartridge():
    feeder = sub(build_sorter(HELICAL), "feeder")
    tube = [s for s in leaves(child(feeder, "helical_cartridge"), feeder.location)
            if s.label != "helix"]  # inside the bore, see _fixed_parts
    others = [s for c in feeder.children if c.label != "helical_cartridge"
              for s in leaves(c, feeder.location)]
    return tube, others


def test_helical_layout_keeps_the_v2_chain():
    for a, b in (("C2", "C3"), ("C3", "C4")):
        d = channel_center(HELICAL, a) - channel_center(HELICAL, b)
        v = channel_center(CFG, a) - channel_center(CFG, b)
        assert d.Z == pytest.approx(80) and d.length == pytest.approx(v.length)
    drop = channel_center(HELICAL, "C4")
    (x, y), _ = V2_CHANNELS["C4"]
    assert drop.length == pytest.approx((x * x + y * y) ** 0.5)


def test_cartridge_rests_on_two_rollers_and_the_end_stop():
    tube, others = _cartridge()
    touching = [s.label for s in others if analysis.clearance(tube, [s], 1) < 0.05]
    assert sorted(touching) == ["friction_roller_1", "friction_roller_2", "thrust_roller"]
    guide = [s for s in others if s.label == "discharge_guide"]
    assert len(guide) == 1 and analysis.clearance(tube, guide) >= 3
    assert analysis.clearance(guide, [s for s in others if s.label == "C2_stator"]) >= 2
    assert max(guide[0].bounding_box().size) < 220  # one print
    assert guide[0].volume > 65_000  # saddle, both flanks and arm: none was lost in a union


def test_guide_turns_pieces_away_from_the_exit():
    """Lines from the middle of the mouth meet the curved flank on the exit side and straight
    ahead of it, and nothing towards the loading side."""
    feeder = sub(build_sorter(HELICAL), "feeder")
    here = c2_frame(HELICAL).inverse()
    guide = by_label(child(feeder, "discharge_guide"), "discharge_guide").moved(here)

    def blocked(degrees_, z=270):  # 0 is the heading of the tube, positive to the left
        a = radians(degrees_)
        ray = Edge.make_line((-90, 0, z), (-90 + 90 * cos(a), 90 * sin(a), z))
        return ray.distance_to(guide) < 1e-6

    assert all(blocked(a) for a in (-90, -70, -50, -30))
    assert not any(blocked(a) for a in (0, 20, 45, 70))


def test_guide_catches_what_falls_from_the_lower_mouth():
    """Straight down from any point of the lower mouth, a piece meets the guide or lands inside
    C2, never on the feeder plate."""
    feeder = sub(build_sorter(HELICAL), "feeder")
    here = c2_frame(HELICAL).inverse()
    guide = by_label(child(feeder, "discharge_guide"), "discharge_guide").moved(here)
    r = HELICAL.tube_od / 2 - HELICAL.tube_wall
    for ahead in (0.5, 4):
        for deg in range(-55, 56, 5):
            at = Pos(-r * cos(radians(deg)), -r * sin(radians(deg)), HELICAL.tube_length + ahead)
            p = (here * tube_frame(HELICAL).location * at).position
            inside = (p.X**2 + p.Y**2) ** 0.5 < HELICAL.channel_od / 2 - 3
            fall = Edge.make_line(p, (p.X, p.Y, 0))
            assert inside or fall.distance_to(guide) < 1e-6, (ahead, deg)


@pytest.mark.parametrize("way", ["straight up", "square to the tube"])
def test_cartridge_lifts_off_without_touching_anything(way):
    tube, others = _cartridge()
    others += solids(build_sorter(HELICAL), "frame")
    up = Vector(0, 0, 1) if way == "straight up" else tube_frame(HELICAL).x_dir
    for step in (2, 10, 25, 50, 100, 150, 200, 260):
        lifted = [s.moved(Location(up * step)) for s in tube]
        for s, original in zip(lifted, tube):
            s.label = original.label
        assert analysis.interferences(lifted, others) == [], step
    assert analysis.clearance(lifted, others, 30) > 20


def test_cartridge_stands_on_its_flat_closed_cap():
    frame = tube_frame(HELICAL).location
    where = Location((HELICAL.chute_x, 0, HELICAL.feeder_plate_top)) * frame
    tube, _ = _cartridge()
    cap = next(s for s in tube if s.label == "bottom_cap").moved(where.inverse())
    base = cap.faces().sort_by(Axis.Z)[0]
    assert base.area == pytest.approx(3.14159 * 100**2, rel=1e-3)  # full disc, no hole
    assert cap.bounding_box().min.Z == pytest.approx(-HELICAL.cap_thickness, abs=0.01)


# Manufacturing and exports -----------------------------------------------

SHEETS = {  # parts on each sheet and the bed it needs
    "bin_45deg_3mm": (5, 300, 300), "bin_30deg_bottom_3mm": (6, 400, 300),
    "chute_upper_3mm": (2, 398, 298), "chute_lower_3mm": (7, 398, 298),
    "hood_3mm": (5, 400, 300), "hood_top_3mm": (5, 400, 300),
    "bottom_deck_locators_3mm": (6, 400, 300), "bottom_deck_6mm": (1, 600, 600),
    "deck_ribs_6mm": (12, 400, 300),
    "hub_rings_3mm": (3, 398, 298), "hub_assembly_gauge_3mm": (2, 300, 300)}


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
    assert PAGE.count("/*SCENES*/null") == PAGE.count("/*MESHES*/null") == 1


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
        "nema23", "motor_bolts", "motor_bracket", "bracket_screws", "belt_tensioner", "pulley_20t", "gt2_belt",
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
CRADLE = {"wood_yokes", "aluminum_rails", "roller_shafts", "roller_bearings", "rollers",
          "nema17_drive", "thrust_stop"}
FEEDERS = {"c1_c4": {"c1", "c2", "c3", "c4"},
           "helical": {"helical_cartridge", "roller_cradle", "discharge_guide", "c2", "c3", "c4"}}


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
    if variant == "helical":
        expected["feeder/roller_cradle"] = CRADLE
    for path, names in expected.items():
        assert {c["n"] for c in at(path)["c"]} == names, path
    # 16 equal bins share the meshes of their five panels
    panels = {p["m"] for k in LEVELS for b in at(f"drum/level_{k}")["c"] if b["n"] != "hub"
              for p in b["c"]}
    assert len(panels) == 5
    path = tmp_path / "viewer.html"
    write_viewer({variant: scene}, meshes, path)
    page = path.read_text(encoding="utf-8")
    assert "*/null" not in page and not re.search(r"https?://", page)


# Bought or bonded units that may show more than one material as a single leaf
INDIVISIBLE = ("nema23", "as5600_module", "servo_", "roller_nema17", "friction_roller",
               "C1_nema17", "C2_nema17", "C3_nema17", "C4_nema17")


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
    from tinysorter_cad.core import part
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
