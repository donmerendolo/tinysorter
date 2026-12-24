"""Checks on the real solids: interference, clearances, retention, physics and exports."""

import base64
import json
import re
import struct
from importlib.resources import files
from itertools import combinations
from math import cos, radians, sin, tan

import ezdxf
import pytest
from build123d import Axis, Box, Edge, Location, Pos, Vector, Vertex, import_step
from nanocct.OSD import OSD_ThreadPool

from tinysorter_cad import analysis
from tinysorter_cad.assembly import SUBASSEMBLIES, build_sorter, sub
from tinysorter_cad.bins import (
    bin_centers, bin_panels, bin_solids, bottom_spec, export_bin_dxf, flat_sheet, payload,
    upper_spec,
)
from tinysorter_cad.chute import build_chute, hinge, hood_roof, hood_throat, set_flaps
from tinysorter_cad.core import box, child, cyl, leaves
from tinysorter_cad.drum import hub
from tinysorter_cad.export import export_glb, export_step_file, viewer_scene, write_viewer
from tinysorter_cad.feeder import V2_CHANNELS, c2_frame, channel_center, tube_frame
from tinysorter_cad.params import PRESETS, SorterConfig

# pytest already runs one process per core; kernel threads on top of that only compete
OSD_ThreadPool.DefaultPool_s().Init(1)

CFG = PRESETS["c1_c4"]
HELICAL = PRESETS["helical"]
STATIONARY = [n for n in SUBASSEMBLIES if n != "drum"]


def solids(sorter, *names):
    return [s for n in names for s in leaves(sub(sorter, n))]


def by_label(node, label):
    return next(s for s in leaves(node) if s.label == label)


@pytest.fixture(scope="session", params=list(PRESETS))
def variant(request):
    return request.param


# Interference ------------------------------------------------------------

@pytest.mark.parametrize("angle", [-7.5, 0, 7.5, 15, 22.5, 30, 45])
def test_drum_never_touches_the_fixed_machine(angle):
    """Every flap closed, then each one open. An open flap is the only part that moves, so it
    alone is checked again."""
    sorter = build_sorter(CFG, angle)
    drum = solids(sorter, "drum")
    assert analysis.interferences(drum, solids(sorter, *STATIONARY)) == []
    for level in (1, 2, 3):
        chute = sub(build_sorter(CFG, angle, level), "chute")
        flap = list(leaves(child(chute, f"flap_{level}"), chute.location))
        assert flap[0].bounding_box().size.X > 80, "the flap did not open"
        assert analysis.interferences(drum, flap) == []


def test_interference_check_detects_a_real_clash():
    """Positive control. At 22.5 deg the bin walls point at the hoods, 4.2 mm away."""
    sorter = build_sorter(CFG, 22.5)

    def hits(shift):
        chute = [s.moved(Location((-shift, 0, 0))) for s in solids(sorter, "chute")]
        return {b for _, b, _ in analysis.interferences(solids(sorter, "drum"), chute)}

    assert hits(3) == set()
    assert "hood" in hits(6)


def test_joint_really_turns_the_drum():
    def spot(angle):
        drum = sub(build_sorter(CFG, angle), "drum")
        return next(s for s in leaves(drum) if s.label == "bin_cleat").center()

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
    for i, s in enumerate(parts):
        assert analysis.interferences([s], parts[i + 1:]) == []
    for other in STATIONARY[STATIONARY.index(name) + 1:]:
        assert analysis.interferences(parts, _fixed_parts(sorter, cfg, other)) == [], other


@pytest.mark.parametrize("angle", [45, 60, 90])
def test_bin_panels_and_hub_fit_together(angle):
    parts = list(bin_solids(CFG, upper_spec(CFG, angle)))
    first, second = bin_centers(angle)[:2]
    here = [s.moved(Location((0, 0, 0), (0, 0, first))) for s in parts]
    neighbour = [s.moved(Location((0, 0, 0), (0, 0, second))) for s in parts]
    for i, s in enumerate(here):
        assert analysis.interferences([s], here[i + 1:]) == []
    assert analysis.interferences(here, [*neighbour, *leaves(hub(CFG))]) == []


@pytest.mark.parametrize("angle", [30, 45, 60, 90])
def test_bottom_bin_panels_fit_together(angle):
    parts = bin_solids(CFG, bottom_spec(CFG.with_(bottom_bin_angle=angle)))
    for i, s in enumerate(parts):
        assert analysis.interferences([s], parts[i + 1:]) == []


@pytest.mark.parametrize("angle", [45, 60])
def test_optional_tilted_floor_still_fits(angle):
    cfg = CFG.with_(bin_floor_tilt=5)
    parts = bin_solids(cfg, upper_spec(cfg, angle))
    for i, s in enumerate(parts):
        assert analysis.interferences([s], parts[i + 1:]) == []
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


@pytest.mark.parametrize("level", [1, 2, 3])
def test_open_flap_rests_on_the_outer_wall(level):
    chute = build_chute(CFG)
    set_flaps(CFG, chute, level)
    flaps = {c.label: next(leaves(c)) for c in chute.children if c.label.startswith("flap")}
    wall = by_label(chute, "chute_outer_wall")
    gaps = {name: f.distance_to(wall) for name, f in flaps.items()}
    assert 0 < gaps.pop(f"flap_{level}") < 0.5
    assert all(gap > 85 for gap in gaps.values())
    # bottom hinged: the open tip stays above the hinge, sloping towards the drum
    bb = flaps[f"flap_{level}"].bounding_box()
    x, z = hinge(CFG, level)
    assert bb.max.X > x + 80 and bb.min.Z > z - 2 and bb.max.Z > z + 70
    assert CFG.flap_slope >= 30


def test_reposing_is_repeatable():
    for flap in (1, 3, None):
        chute = sub(build_sorter(CFG, 10, flap), "chute")
        assert chute.bounding_box().min.Z == pytest.approx(CFG.chute_bottom_z, abs=0.01)
        assert chute.location.position.X == pytest.approx(CFG.chute_x)


def test_shingle_lip_hides_the_gap():
    sorter = build_sorter(CFG)
    panel = next(p for p in bin_panels(CFG, upper_spec(CFG, 45)) if p.name == "front_1")
    wall = panel.solid(CFG.ply).bounding_box()
    chute = sub(sorter, "chute")
    hood = next(leaves(child(chute, "hood_2"), chute.location))
    assert wall.max.Z == pytest.approx(CFG.bin_front_height, abs=0.05)  # no tab above the rim
    lip = hood.intersect(box(CFG.lip_tip_x - 1, 185, -1, 1, CFG.level_z(2),
                             CFG.level_z(2) + CFG.bin_front_height + 12))
    lip = lip[0].bounding_box()
    assert 10 <= wall.max.X - CFG.lip_tip_x <= 15
    assert lip.min.X == pytest.approx(CFG.lip_tip_x, abs=1.01)
    assert 5 <= lip.min.Z - CFG.level_z(2) - wall.max.Z <= 6
    # the chute mouth dips below the rim of the bottom bin
    rim = max(s.bounding_box().max.Z for s in solids(sorter, "drum") if s.label == "front_1"
              and s.center().Z < CFG.lowest_upper_z)
    assert 10 <= rim - sub(sorter, "chute").bounding_box().min.Z <= 15


@pytest.mark.parametrize("level", [1, 2, 3])
def test_hood_encloses_the_window(level):
    """From any point over the lip, straight up and both ways sideways end in the hood.
    The feeder plate closes the top of the first one."""
    sorter = build_sorter(CFG)
    chute, plate = sub(sorter, "chute"), by_label(sorter, "feeder_plate")
    hood = next(leaves(child(chute, f"hood_{level}"), chute.location))
    z0 = CFG.level_z(level)
    for x in (CFG.lip_tip_x - 7, CFG.lip_tip_x + 1, 165, 180):
        for y in (-43, 0, 43):
            start = Vector(x, y, z0 + 126)
            for way in (Vector(0, 0, 140), Vector(0, 100, 0), Vector(0, -100, 0)):
                ray = Edge.make_line(start, start + way)
                lid = plate if level == 1 and way.Z else hood
                assert min(ray.distance_to(s) for s in (hood, lid)) < 1e-6, (x, y, way)
    # and the plate over the closed flap leaves no open window above the lip
    flap = next(leaves(child(chute, f"flap_{level}"), chute.location)).bounding_box()
    top = min(flap.max.Z, CFG.feeder_plate_top - CFG.feeder_plate_thickness)
    assert hood.bounding_box().max.Z >= top - 0.01
    # The roof is one straight board that leaves the chute wall and ends over the lip
    roof, under = hood_roof(CFG)
    assert len(roof) == 3 and roof[-1][0] < CFG.lip_tip_x
    assert hood_throat(CFG) >= 48 + 2
    # the sill of each mouth reaches down to the closed flap below: no recess to catch a piece
    if level < 3:
        below = next(leaves(child(chute, f"flap_{level + 1}"), chute.location)).bounding_box()
        assert 0 < hood.bounding_box().min.Z - below.max.Z < 1.5


@pytest.mark.parametrize("angle", [0, 7.5, 11.25, 22.5])
def test_running_clearance(angle):
    sorter = build_sorter(CFG, angle, 2)
    drum, chute = solids(sorter, "drum"), solids(sorter, "chute")
    assert analysis.clearance(drum, chute, 6) >= 4
    # the lip region, where pieces cross: hood below the bins of the next level
    z = CFG.level_z(2)
    zone = box(100, 183, -60, 60, z, z + CFG.level_pitch - 1)
    lip = [p for s in chute if s.label == "hood" for p in (s.intersect(zone) or [])]
    own = [s for s in drum if z - 1 < s.bounding_box().min.Z < z + 20]
    assert lip and analysis.clearance(own, lip, 8) >= 5


def test_45_deg_mouth_clears_the_chute_by_20_mm_per_side():
    assert analysis.bin_mouth(CFG)["margin_vs_96mm_chute"] >= 20


# Passability: a solid ball is carried along the whole way of a piece ------------

def _machine(cfg, angle, flap, *names):
    return solids(build_sorter(cfg, angle, flap), *names)


@pytest.mark.parametrize("flight", [0.0, 1.5], ids=["rolls over the lip", "flies off the lip"])
@pytest.mark.parametrize("level", [1, 2, 3])
def test_sphere_passability_upper_levels(level, flight):
    """48 mm: down the chute, over the open flap, through the closed mouth, onto the bin floor."""
    machine = _machine(CFG, 0, level, "frame", "shaft_and_drive", "drum", "chute")
    path = analysis.ball_path_upper(CFG, level, 48, flight=flight)
    hits, gap = analysis.ball_passage(path, 48, machine)
    assert hits == [] and gap > 0.05
    assert max((b - a).length for a, b in zip(path, path[1:])) <= 4.001
    assert path[0].Z == CFG.feeder_plate_top
    seat = CFG.level_z(level) + CFG.bin_floor_z + CFG.ply + 24
    assert path[-1].Z == pytest.approx(seat, abs=0.2) and 99 < path[-1].X < 110


def test_sphere_passability_detects_a_blocked_mouth():
    """Positive control: a 56 mm ball is wider than the mouth."""
    machine = [s for s in _machine(CFG, 0, 2, "chute") if s.label == "hood"]
    hits, _ = analysis.ball_passage(analysis.ball_path_upper(CFG, 2, 56), 56, machine)
    assert hits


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


# Shaft and frame ---------------------------------------------------------

def test_2020_shaft_passes_through_the_6807_bearing():
    sorter = build_sorter(CFG)
    shaft = by_label(sorter, "shaft_2020")
    bearing = by_label(sorter, "ball_bearing")
    size = bearing.bounding_box().size
    assert (CFG.bearing_id, round(size.X, 3), round(size.Z, 3)) == (35, 47, 7)
    assert shaft.bounding_box().max.Z > bearing.bounding_box().max.Z
    assert by_label(sorter, "top_collar").distance_to(bearing) == pytest.approx(0.05, abs=0.01)
    assert analysis.collar_min_wall(CFG) >= 3.0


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
        flag = by_label(sorter, "index_flag").bounding_box()
        body = by_label(sorter, "optical_slot_sensor").bounding_box()
        return flag.max.Y > body.min.Y + 5 and abs(flag.center().X) < 5

    assert in_slot(0) and not in_slot(15) and not in_slot(180)


def test_ribs_support_the_deck_under_every_bottom_wall():
    drum = sub(build_sorter(CFG), "drum")
    ribs = list(leaves(child(drum, "bottom_ring", "ribs")))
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


# Configuration -----------------------------------------------------------

def test_bin_grid():
    assert CFG.bin_count == 36
    assert CFG.with_(upper_bin_angles=(45, 60, 90)).bin_count == 8 + 6 + 4 + 12
    for angle in (30, 45, 60, 90):
        walls = [c + angle / 2 for c in bin_centers(angle)]
        assert all((w - 22.5) % 15 == pytest.approx(0) for w in walls)
    assert 0 in bin_centers(45)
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
    sorter = build_sorter(small, open_flap=3)
    assert analysis.interferences(solids(sorter, "drum"), solids(sorter, *STATIONARY)) == []


def test_minimal_hub_without_big_spool():
    parts = list(leaves(hub(CFG)))
    assert all("spool" not in s.label for s in leaves(sub(build_sorter(CFG), "drum")))
    printed = [s for s in parts if s.mat.startswith("print")]
    assert [s.label for s in printed] == ["shaft_collar", "shaft_collar"]
    assert all(s.bounding_box().size.Z <= 12 for s in printed)
    assert analysis.hub_print_mass(CFG) < 0.025
    shaft = by_label(build_sorter(CFG), "shaft_2020").moved(Location((0, 0, -CFG.level_z(2))))
    for i, s in enumerate(parts):  # the screws grip the T-slots, nothing cuts into the shaft
        assert analysis.interferences([s], [*parts[i + 1:], shaft]) == []


def test_bottom_bins_have_no_floor_holes():
    spec = bottom_spec(CFG)
    floor = next(p for p in bin_panels(CFG, spec) if p.name == "floor").sketch
    assert len(floor.inner_wires()) == 0
    drum = list(leaves(sub(build_sorter(CFG), "drum")))
    assert all(s.label != "bin_peg" for s in drum)
    top = max(s.bounding_box().max.Z for s in drum if s.label == "bin_cleat")
    assert top < CFG.deck_top + CFG.bin_floor_z  # the cleats stay under the floor


def test_cleats_hold_bottom_bins_until_they_are_lifted():
    cleats = [s for s in leaves(sub(build_sorter(CFG), "drum")) if s.label == "bin_cleat"]
    first = bin_centers(CFG.bottom_bin_angle)[0]

    def hits(dx, dy, up, turn=0):
        where = Location((0, 0, CFG.deck_top), (0, 0, first + turn)) * Location((dx, dy, up))
        return analysis.interferences(
            [s.moved(where) for s in bin_solids(CFG, bottom_spec(CFG))], cleats)

    assert hits(0, 0, 0) == []
    for push in ((1.5, 0, 0), (-1.5, 0, 0), (0, 1.5, 0), (0, -1.5, 0), (0, 0, 0, 0.5)):
        assert hits(*push), push
    assert hits(0, 0, 4) == hits(60, 0, 4) == []


def test_gt2_belt_10mm_width():
    sorter = build_sorter(CFG)
    belt = by_label(sorter, "belt").bounding_box()
    assert belt.size.Z == pytest.approx(10)
    # the belt lies between the flanges of wheel and pulley
    wheel, pulley = by_label(sorter, "drive_wheel_188t"), by_label(sorter, "pulley")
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
    full, empty = (analysis.table_margins(CFG, spec, full=f) for f in (True, False))
    assert full["front"] >= 15 and empty["front"] >= 15
    assert full["back"] >= 15 and full["side"] >= 15
    # against a hand calculation of the front edge: outer face of the walls at the table
    edge = (CFG.drum_outer_radius * cos(radians(22.5))
            - CFG.bin_front_height * tan(radians(CFG.bin_front_slant)))
    assert full["front"] == pytest.approx(edge - analysis.full_bin(CFG, spec).cog.X, abs=1.5)
    # positive control: at the lean of 33 deg a full bin fails the limit
    steep = CFG.with_(bin_front_slant=33)
    assert analysis.table_margins(steep, upper_spec(steep, 45))["front"] < 15


def test_payload_stays_inside_the_bin():
    for spec in (upper_spec(CFG, 45), upper_spec(CFG, 90), bottom_spec(CFG)):
        heap = payload(CFG, spec)
        heap.label = "lego"
        assert analysis.interferences([heap], bin_solids(CFG, spec)) == []


def test_report(variant):
    r = analysis.report(variant)
    assert r["loading_mouth_height_mm"] == pytest.approx(
        {"c1_c4": 1288, "helical": 792}[variant], abs=5)
    assert max(r["bounding_box_mm"][:2]) <= 700  # the frame alone is 688 with its feet
    assert r["nema23_margin_loaded"]["180deg_2s"] >= 2
    assert r["belt_180deg_2s"]["margin"] >= 1.3
    assert r["drum_mass_loaded_kg"] < 22.7  # 200 mm Lazy Susan rating
    for case in ("tipping_empty", "tipping_worst_single_column"):
        assert r[case]["edge_margin_mm"] > 100
    assert r["all_new_printed_parts_fit_220mm"]
    if variant == "helical":
        assert r["friction_drive"]["slip_margin"] >= 2
        assert r["friction_drive"]["nema17_margin"] >= 1.5
        assert r["friction_drive_dusty_rubber"]["slip_margin"] >= 1.2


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
    assert sorted(touching) == ["friction_roller", "friction_roller", "thrust_roller"]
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

@pytest.mark.parametrize("spec, wide", [(upper_spec(CFG, 45), 300), (bottom_spec(CFG), 400)],
                         ids=["45deg_upper", "30deg_bottom"])
def test_bin_dxf(tmp_path, spec, wide):
    path = tmp_path / "bin.dxf"
    faces = export_bin_dxf(CFG, spec, path)
    doc = ezdxf.readfile(path)
    entities = list(doc.modelspace())
    assert len(entities) > 100 and {e.dxf.layer for e in entities} == {"CUT"}
    points = [p for e in entities if e.dxftype() == "LINE" for p in (e.dxf.start, e.dxf.end)]
    for axis, limit in enumerate((wide, 300)):
        values = [p[axis] for p in points]
        assert 200 < max(values) - min(values) <= limit
    assert {f.label for f in faces} == {p.name for p in bin_panels(CFG, spec)}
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
    assert "hood" in {s.label for s in leaves(back)}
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
        "shaft_rotor", "level_1", "level_2", "level_3", "bottom_ring"}
    assert below("side_left", below("bin_L1_1", below("level_1", drum))) is not None
    assert len(below("bottom_ring", drum)) == 14
    assert len(gltf["materials"]) >= 10


PAGE = files("tinysorter_cad").joinpath("viewer.html").read_text(encoding="utf-8")


def test_viewer_has_no_external_resources():
    assert not re.search(r"https?://|src=|@import|fetch\(|XMLHttp|import\(", PAGE)
    assert PAGE.count("/*SCENES*/null") == PAGE.count("/*MESHES*/null") == 1


def test_viewer_defaults_to_orthographic_and_catia():
    assert 'proj = q.get("proj") === "persp" ? "persp" : "ortho"' in PAGE
    assert 'nav = q.get("nav") === "standard" ? "standard" : "catia"' in PAGE
    for event in ("mousedown", "auxclick", "contextmenu"):
        handler = PAGE[PAGE.index(f'addEventListener("{event}"'):][:260]
        assert "preventDefault()" in handler, event


def test_viewer_has_catia_cursors_and_rotation_circle():
    """Presence only; the gestures themselves were driven in a browser, see the README."""
    for name in ("idle", "pan", "orbit", "roll", "zoom"):
        assert re.search(rf"^  {name}: \[\"M", PAGE, re.M) and f"var(--{name})" in PAGE
    assert "data:image/svg+xml," in PAGE and '<canvas id="overlay"' in PAGE
    assert "0.38 * Math.min(W, H)" in PAGE


TREE = {
    "frame": {"extrusion_posts", "base_frame", "top_plate", "gussets", "feet"},
    "shaft_and_drive": {"nema23_motor", "pulley_20t", "gt2_belt", "lazy_susan", "bearing_6807",
                        "homing_sensor_as5600", "index_sensor"},
    "drum": {"shaft_rotor", "level_1", "level_2", "level_3", "bottom_ring"},
    "chute": {"chute_body", "hood_1", "hood_2", "hood_3", "flap_1", "flap_2", "flap_3", "servos"},
}
FEEDERS = {"c1_c4": {"c1", "c2", "c3", "c4"},
           "helical": {"helical_cartridge", "roller_cradle", "discharge_guide", "c2", "c3", "c4"}}


def test_viewer_tree_is_the_assembly_tree(variant, tmp_path):
    meshes = []
    scene = viewer_scene(PRESETS[variant], meshes)
    tree = {n["n"]: n for n in scene["tree"]}
    assert list(tree) == [*SUBASSEMBLIES, "human_1600mm"]

    def names(node):
        return {c["n"] for c in node["c"]}

    for name, expected in (TREE | {"feeder": FEEDERS[variant]}).items():
        assert names(tree[name]) == expected
    drum = {n["n"]: n for n in tree["drum"]["c"]}
    assert names(drum["level_2"]) == {"hub", *(f"bin_L2_{i}" for i in range(1, 9))}
    assert names(drum["bottom_ring"]) == {"deck", "ribs", *(f"bin_B_{i}" for i in range(1, 13))}
    upper = {c["m"] for k in (1, 2, 3) for c in drum[f"level_{k}"]["c"] if c["n"] != "hub"}
    assert len(upper) == 1  # 24 equal bins share one mesh
    path = tmp_path / "viewer.html"
    write_viewer({variant: scene}, meshes, path)
    page = path.read_text(encoding="utf-8")
    assert "*/null" not in page and not re.search(r"https?://", page)


def test_viewer_draws_every_part_where_the_cad_has_it(variant):
    meshes = []
    tree = viewer_scene(PRESETS[variant], meshes)["tree"]
    sorter = build_sorter(PRESETS[variant])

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
