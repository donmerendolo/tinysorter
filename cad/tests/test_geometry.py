"""Checks on the real solids: interference, clearances, retention, physics and exports."""

import base64
import json
import re
import struct
import subprocess
import sys
from collections import Counter
from copy import deepcopy
from functools import lru_cache
from importlib.metadata import version
from importlib.resources import files
from itertools import combinations
from math import atan2, cos, degrees, hypot, pi, radians, sin, tan

import ezdxf
import pytest
from build123d import Axis, Box, Compound, Edge, GeomType, Location, Plane, Pos, Vector, Vertex, extrude, import_step
from nanocct.OSD import OSD_ThreadPool

from conftest import once
from tinysorter_cad import analysis, bom, chute as chute_, electronics as electronics_, export, frame as frame_, short_helical as short, thumbs
from tinysorter_cad.assembly import SUBASSEMBLIES, build_sorter, sub
from tinysorter_cad.bins import (
    bin_centers, bin_panels, bin_solids, bottom_spec, flat_sheet, forward_payload, nest, payload,
    upper_spec, write_dxf,
)
from tinysorter_cad.channels import build_channel, channel_center, exit_angle
from tinysorter_cad.chute import (
    hinge, hood_roof, hood_throat, hood_visor, joint_z, open_flap_face, set_flaps, sill_low,
)
from tinysorter_cad.core import MATERIALS, MODULES, PROFILE_2020, STOCK_CODE, Piece, bolted, box, child, cyl, is_module, is_reference, leaves, module, part, pieces, tube
from tinysorter_cad.drum import assembly_gauges, build_drum, deck_sketch, hub, hub_ring_sketches
from tinysorter_cad.export import (
    all_laser_sheets, export_glb, export_step_file, laser_sheets, viewer_electronics, viewer_scene, write_viewer,
)
from tinysorter_cad.feeder import KEYS_AT, calibration_coupon, drill_template, feeder_sheets, kits, plate_bolts
from tinysorter_cad.frame import PLATE, SHIM, beside, bracket_z, build_drive, tensioner_axis
from tinysorter_cad.params import ELECTRONICS_CONFIGS, FEEDERS as FEEDER_NAMES, PRESETS, SorterConfig

# pytest already runs one process per core; kernel threads on top of that only compete
OSD_ThreadPool.DefaultPool_s().Init(1)

CFG = PRESETS["c1_c4"]
STAVE = PRESETS["stave_helical"]  # the lift-off cartridge
STATIONARY = [n for n in SUBASSEMBLIES if n != "drum"]


TALL = CFG.with_(upper_bin_angles=(45, 45, 45))  # the 3+1 machine
LEVELS = (1, 2)


def more(*cases):
    """Cases that add little to the ones before them: only in the full matrix."""
    return [pytest.param(c, marks=pytest.mark.release) for c in cases]


REPO_URL = "https://github.com/donmerendolo/tinysorter"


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


def neighbours():
    """`near(a, b, limit)` for many small parts on a few boards full of holes: only faces whose boxes are close enough
    are measured, and those of a board are listed once. Like `analysis.clearance`, it measures surfaces."""
    faces = {}

    def of(solid):
        if id(solid) not in faces:
            faces[id(solid)] = analysis._boxes(solid.faces()), solid  # the solid too, so that its id stays its own
        return faces[id(solid)][0]

    def near(a, b, limit):
        box_a, box_b = (analysis._boxes([s])[0][1] for s in (a, b))
        if analysis._apart(box_a, box_b, limit):
            return False
        own, others = ([f for f in of(s) if not analysis._apart(f[1], box, limit)] for s, box in ((a, box_b), (b, box_a)))
        return any(not analysis._apart(p, q, limit) and f.distance_to(g) <= limit for f, p in own for g, q in others)

    return near


@lru_cache(maxsize=None)
def _drive_at(shift: float = 0.0) -> Compound:
    return build_drive(CFG.with_(motor_shift=shift))


@lru_cache(maxsize=1)
def _own_chute():
    return deepcopy(sub(build_sorter(CFG), "chute")).locate(Location())


def posed_chute(level=None, angle=None):
    """One chute per process at its own origin, posed anew for every test."""
    chute = _own_chute()
    set_flaps(CFG, chute, level, angle)
    return chute


@pytest.fixture(scope="session", params=[STAVE.feeder, *more(*(n for n in PRESETS if n != STAVE.feeder))])
def variant(request):
    """Below the feeders all machines are the same, so the core checks only the one with the cartridge."""
    return request.param


# Interference ------------------------------------------------------------

@pytest.mark.drum
@pytest.mark.slow
@pytest.mark.parametrize("angle", [-22.5, -15, 0, *more(-30, -7.5, 7.5, 22.5)])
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


@pytest.mark.drum
def test_interference_check_detects_a_real_clash():
    """Positive control. At 0 deg the bin walls point at the hoods, 4.2 mm away."""
    sorter = build_sorter(CFG, 0)

    def hits(shift):
        chute = [s.moved(Location((-shift, 0, 0))) for s in solids(sorter, "chute")]
        return {b[:4] for _, b, _ in analysis.interferences(solids(sorter, "drum"), chute)}

    assert hits(3) == set()
    assert "hood" in hits(6)


@pytest.mark.drum
def test_joint_really_turns_the_drum():
    def spot(angle):
        drum = sub(build_sorter(CFG, angle), "drum")
        return next(s for s in leaves(drum) if s.label == "locator_outer_1").center()

    start = spot(0)
    assert (start.rotate(Axis.Z, 22.5) - spot(22.5)).length < 1e-6
    assert (start - spot(22.5)).length > 50


@pytest.mark.frame
@pytest.mark.slow
@pytest.mark.parametrize("name", STATIONARY)
def test_fixed_parts_do_not_overlap(variant, name):
    cfg = PRESETS[variant]
    sorter = build_sorter(cfg, open_flap=2)
    parts = solids(sorter, name)
    assert analysis.self_interferences(parts) == []
    for other in STATIONARY[STATIONARY.index(name) + 1:]:
        assert analysis.interferences(parts, solids(sorter, other)) == [], other


@pytest.mark.drum
@pytest.mark.parametrize("angle", [45, *more(60, 90)])
def test_bin_panels_and_hub_fit_together(angle):
    parts = list(bin_solids(CFG, upper_spec(CFG, angle)))
    first, second = bin_centers(angle)[:2]
    here = [s.moved(Location((0, 0, 0), (0, 0, first))) for s in parts]
    neighbour = [s.moved(Location((0, 0, 0), (0, 0, second))) for s in parts]
    assert analysis.self_interferences(here) == []
    assert analysis.interferences(here, [*neighbour, *leaves(hub(CFG))]) == []


@pytest.mark.drum
@pytest.mark.parametrize("angle", [30, 45, 60, 90])
def test_bottom_bin_panels_fit_together(angle):
    parts = bin_solids(CFG, bottom_spec(CFG.with_(bottom_bin_angle=angle)))
    assert analysis.self_interferences(parts) == []


@pytest.mark.drum
@pytest.mark.release
@pytest.mark.parametrize("angle", [45, 60])
def test_optional_tilted_floor_still_fits(angle):
    cfg = CFG.with_(bin_floor_tilt=5)
    parts = bin_solids(cfg, upper_spec(cfg, angle))
    assert analysis.self_interferences(parts) == []
    floor = next(s for s in parts if s.label == "floor").bounding_box()
    assert floor.min.Z > CFG.bin_floor_z - 0.6 and floor.size.Z > 7


@pytest.mark.drum
@pytest.mark.release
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


@pytest.mark.drum
def test_hooks_hold_until_the_bin_is_lifted():
    fixed = list(leaves(hub(CFG)))
    for up in (0, 8):
        hits = analysis.interferences(_shifted_bin(4, up), fixed)
        assert any("hook_ring" in b for _, b, _ in hits), f"free to slide out at lift {up}"
    for out in (0, 4, 30, 90):
        assert analysis.interferences(_shifted_bin(out, 11), fixed) == []
    assert 9 <= CFG.hook_drop <= 11


@pytest.mark.drum
def test_a_lifted_bin_cannot_ride_up_on_the_step():
    """The step stands so high on its printed spacer that the back wall still bears on it when the bin is lifted to go in."""
    parts = {s.kind: s for s in leaves(hub(CFG))}
    step, spacer = parts["hub_step"], parts["hub_spacer"]
    low, high = step.bounding_box().min.Z, step.bounding_box().max.Z
    assert high >= 16 and high - (CFG.hook_drop + CFG.hook_lift_play) >= 6
    assert (spacer.bounding_box().min.Z, spacer.bounding_box().max.Z) == pytest.approx((0, low))
    assert analysis.unsupported(spacer, analysis.PRINT_ORIENTATION["hub_spacer"]) == []
    for up in (0, 10.5):
        assert analysis.interferences(_shifted_bin(0, up), [step, spacer]) == []
        assert analysis.interferences(_shifted_bin(-1, up), [step]), up
    screws = [s for s in leaves(hub(CFG)) if s.kind == "m3_cap_30"]
    assert len(screws) == 2 and analysis.self_interferences(list(leaves(hub(CFG)))) == []


@pytest.mark.drum
def test_the_deck_is_round():
    deck = deck_sketch(CFG)
    rim = deck.outer_wire().edges()
    assert len(rim) == 1 and rim[0].geom_type == GeomType.CIRCLE and rim[0].radius == 299
    sheet = nest(CFG, [("bottom_deck", deck)], 610)[0].bounding_box().size
    assert max(sheet.X, sheet.Y) == pytest.approx(598 + CFG.kerf, abs=0.01)
    assert sum(s.distance_to(Vertex(0, 0, 0)) > 290 for s in deck.inner_wires()) == 0


@pytest.mark.drum
@pytest.mark.release
def test_there_is_headroom_to_lift_a_bin():
    above = [s.moved(Location((0, 0, CFG.level_pitch))) for s in leaves(hub(CFG))]
    above += [s.moved(Location((0, 0, CFG.level_pitch))) for s in _shifted_bin(0, 0)]
    assert analysis.clearance(_shifted_bin(0, 11), above) > 15
    # and it comes straight out from under the level above
    for out in (30, 60, 110):
        assert analysis.clearance(_shifted_bin(out, 11), above) > 10


@pytest.mark.drum
@pytest.mark.release
def test_bin_weight_rests_on_the_ledge_not_on_the_hook():
    parts, ring = _shifted_bin(0, 0), by_label(hub(CFG), "hub_hook_ring")
    ledge = by_label(hub(CFG), "hub_ledge")
    assert analysis.clearance(parts, [ledge]) < 1e-6
    sides = [s for s in parts if s.label.startswith("side")]
    assert all(s.moved(Location((0, 0, -0.4))).distance_to(ring) > 0 for s in sides)


# Chute -------------------------------------------------------------------

@pytest.mark.chute
def test_chute_is_a_straight_90_mm_column_down_to_the_bottom_bin():
    """No narrowing with every flap closed, and nothing but the bin floor below."""
    sorter = build_sorter(CFG, CFG.bottom_index_deg)
    column = analysis.drop_stream(CFG)
    everything = solids(sorter, "frame", "shaft_and_drive", "drum", "chute")
    assert analysis.interferences([column], everything) == []
    below = column.moved(Location((0, 0, -1)))
    below.label = "stream"
    assert {b for _, b, _ in analysis.interferences([below], everything)} == {"floor"}


@pytest.mark.chute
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


@pytest.mark.chute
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


@pytest.mark.chute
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


@pytest.mark.chute
@pytest.mark.parametrize("level", LEVELS)
def test_hood_encloses_the_window(level):
    """From any point over the lip, straight up and both ways sideways end in the hood.
    The feeder plate closes the top of the first one."""
    sorter = build_sorter(CFG)
    chute, plate = sub(sorter, "chute"), by_label(sorter, "feeder_plate")
    hood = [s for s in leaves(child(chute, f"hood_{level}"), chute.location)
            if s.label.startswith("hood")]
    assert len(hood) == 6 and {s.mat for s in hood} == {"ply"}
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


@pytest.mark.chute
@pytest.mark.slow
@pytest.mark.parametrize("angle", [0, *more(7.5, 11.25, 22.5)])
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


# Passability: a solid ball is carried along the whole way of a piece ------------

def _machine(cfg, angle, flap, *names):
    return solids(build_sorter(cfg, angle, flap), *names)


def ball_gap(path, diameter, solids_, search=5.0) -> float:
    """Smallest gap in mm between a ball at every point of its path and the solids, up to `search`. Negative if it
    touches one. `analysis.ball_passage` measures the same on whole solids, and names what is hit."""
    inside = [s.label for s in solids_ if any(k.is_inside(path[0]) for k in s.solids())]
    assert not inside, f"the path starts inside {inside}"
    reach, best = diameter / 2 + search, search
    way = [f(k) for f in (min, max) for k in zip(*map(tuple, path))]  # the box round the path
    faces = [f for s, b in analysis._boxes(solids_) if not analysis._apart(b, way, reach)
             for f in analysis._boxes(s.faces()) if not analysis._apart(f[1], way, reach)]
    for p in path:
        spot = Vertex(p)
        for face, b in faces:
            if hypot(*(max(b[i] - c, c - b[i + 3], 0) for i, c in enumerate(p))) < min(reach, diameter / 2 + best):
                best = min(best, spot.distance_to(face) - diameter / 2)
    return best


@pytest.mark.chute
@pytest.mark.slow
@pytest.mark.parametrize("flight", [0.0, *more(1.5)], ids=["rolls over the lip", "flies off the lip"])
@pytest.mark.parametrize("level", LEVELS)
def test_sphere_passability_upper_levels(level, flight):
    """48 mm: down the chute, over the open flap, through the closed mouth, onto the bin floor."""
    machine = _machine(CFG, CFG.upper_index_deg, level, "frame", "shaft_and_drive", "drum", "chute")
    path = analysis.ball_path_upper(CFG, level, 48, flight=flight)
    assert ball_gap(path, 48, machine) > 0.05
    assert max((b - a).length for a, b in zip(path, path[1:])) <= 4.001
    assert path[0].Z == CFG.feeder_plate_top
    seat = CFG.level_z(level) + CFG.bin_floor_z + CFG.ply + 24
    assert path[-1].Z == pytest.approx(seat, abs=0.2) and 99 < path[-1].X < 110


@pytest.mark.chute
@pytest.mark.release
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
    # the quick way finds the same: both of these, and the same gap where the ball does pass
    assert ball_gap(path, 48, [brick]) < 0 and ball_gap(path, 48, shut) < 0
    walls = _machine(CFG, CFG.upper_index_deg, 2, "chute")
    hits, gap = analysis.ball_passage(path, 48, walls)
    assert hits == [] and ball_gap(path, 48, walls) == pytest.approx(gap, abs=1e-3)


@pytest.mark.chute
def test_sphere_passability_bottom_level():
    """80 mm: straight down the 90 x 90 chute to the floor of a 30 deg bottom bin."""
    machine = _machine(CFG, CFG.bottom_index_deg, None, "frame", "shaft_and_drive", "drum", "chute")
    path = analysis.ball_path_bottom(CFG, 80)
    assert ball_gap(path, 80, machine) > 0.05
    assert path[-1].Z == pytest.approx(CFG.deck_top + 7 + 40, abs=0.2)


@pytest.mark.feeder
@pytest.mark.slow
def test_sphere_passability_into_c2():
    """80 mm: through the whole helix, over the lip, under the camera ring and down to the far side of C2."""
    cfg = STAVE
    feeder = sub(build_sorter(cfg), "feeder")
    machine = [s for c in feeder.children if c.label not in ("c4", "c3_stand") for s in leaves(c, feeder.location)]
    machine += leaves(child(sub(build_sorter(cfg), "electronics"), "cameras"))
    assert {"C2_stator", "C2_camera_ring", "C3_camera_ring", "C2_camera_pcb", "C2_camera_lens"} <= {s.label for s in machine}
    path = analysis.ball_path_discharge(cfg, 80, 8)
    assert ball_gap(path, 80, machine) > 0.03
    # landing: inside the rim, with most of a turn ahead of it before the exit to C3
    c2 = channel_center(cfg, "C2") + Vector(cfg.chute_x, 0, 0)
    end = path[-1] - Vector(c2.X, c2.Y, 0)
    assert hypot(end.X, end.Y) + 40 < cfg.channel_od / 2 - 3
    assert end.Z - 40 == pytest.approx(cfg.feeder_plate_top + c2.Z + 18, abs=0.2)
    # positive control: 30 mm further back over the rim the stator is in the way
    out = Vector(end.X, end.Y, 0).normalized() * 30
    stator = [s for s in machine if s.label == "C2_stator"]
    assert ball_gap([p + out for p in path[-12:]], 80, stator) < 0


# Chute: joints, fastening, flaps and linkage ----------------------------------------

def by_label_in(solids_, label):
    return next(s for s in solids_ if s.label == label)


@pytest.mark.chute
@pytest.mark.release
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
        pairs += [(c, hood[p]) for c in cheeks for p in ("hood_roof", "hood_visor", "hood_lip", "hood_sill")]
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


@pytest.mark.chute
@pytest.mark.release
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


@pytest.mark.chute
@pytest.mark.release
def test_chute_removes_without_loosening_the_frame():
    """Bins off, mounting screws out, joint left alone: down below the top beams, sideways past the post, in and out. The
    converter of the servos stays on the post, under its cover."""
    sorter = build_sorter(CFG)
    loose = ("m3", "m5", "t_slot")
    chute = [s for s in solids(sorter, "chute") if not s.label.startswith(loose)]
    fixed = solids(sorter, "frame", "shaft_and_drive", "electronics")
    assert any(s.kind == "servo_buck_cover_lid" for s in fixed) and any(s.kind == "buck_servo_6v_pcb" for s in fixed)
    fixed += [s for s in solids(sorter, "drum") if s.label.startswith(("hub", "shaft", "deck", "bottom"))]
    path = [(0, 0, -10), (0, 0, -20), (0, 0, -32), (0, 20, -32), (0, 45, -32), (-25, 60, -32)]
    path += [(-25, y, -32) for y in range(100, 520, 60)]
    for step in path:
        assert analysis.interferences([s.moved(Location(step)) for s in chute], fixed) == [], step


@pytest.mark.chute
@pytest.mark.release
def test_cuff_removes_without_loosening_the_frame():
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
    fixed = [s for s in chute if s not in cuff] + solids(sorter, "frame", "shaft_and_drive", "electronics")
    fixed += [s for s in solids(sorter, "drum")
              if s.bounding_box().min.Z > below - 1 or s.label.startswith(("shaft", "deck", "bottom", "locator"))]
    path = [(0, 0, -3), (0, 0, -8), (0, 0, -15), (0, 0, -30), *((0, y, -30) for y in range(20, 520, 40))]
    for step in path:
        assert analysis.interferences([s.moved(Location(step)) for s in cuff], fixed) == [], step


@pytest.mark.chute
@pytest.mark.release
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


@pytest.mark.chute
@pytest.mark.release
@pytest.mark.parametrize("level", LEVELS[::-1])
def test_a_mouth_slides_off_towards_the_drum(level):
    """Four nuts off and the flap open, it comes away past the bushings, the collar and the crank. From
    the bottom up, because each roof covers the joint with the sill above."""
    chute = posed_chute(level)
    hood = [s for s in leaves(child(chute, f"hood_{level}")) if s.label.startswith("hood")]
    off = [f"hood_{k}" for k in range(level, CFG.upper_levels + 1)]
    rest = [s for c in chute.children if c.label not in off for s in leaves(c)]
    for out in (1, 3, 6, 10, 15, 25, 40, 60):
        assert analysis.interferences([s.moved(Location((-out, 0, 0))) for s in hood], rest) == [], out


@pytest.mark.chute
@pytest.mark.parametrize("angle", [24, None, *more(0, 12, 36)], ids=str)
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


@pytest.mark.chute
def test_pivots_are_3_mm_in_7_mm_seats():
    chute = posed_chute()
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


@pytest.mark.chute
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

def _angles_of_walls(parts):
    """Direction, modulo 180 deg, of the large upright faces of flat radial parts."""
    out = []
    for s in parts:
        normal = s.faces().sort_by(lambda f: f.area)[-1].normal_at()
        assert abs(normal.Z) < 1e-9
        out.append((degrees(atan2(normal.Y, normal.X)) + 90) % 180)
    return out


@pytest.mark.drum
@pytest.mark.release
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


@pytest.mark.drum
def test_square_bores_are_aligned_with_the_shaft():
    """Four equal flats at 0, 90, 180 and 270 deg in the frame of the drum, on every part."""
    parts = {s.label: s for s in solids(build_sorter(CFG, 0), "drum")}
    names = ["hub_ledge", "hub_step", "hub_spacer", "hub_hook_ring", "shaft_collar_1", "shaft_collar_2", "bottom_deck",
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
        assert reach == pytest.approx([10.2] * len(reach)), name  # 20.4 mm wide, one bore for all


@pytest.mark.drum
def test_hook_ring_bridges_are_strong_enough():
    assert analysis.hook_ring_ligament(CFG) >= 6.5


@pytest.mark.frame
@pytest.mark.release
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


@pytest.mark.frame
def test_index_flag_interrupts_the_optical_sensor_once_per_turn():
    def in_slot(angle):
        sorter = build_sorter(CFG, angle)
        wheel, sensor = by_label(sorter, "drive_wheel_188t"), by_label(sorter, "index_sensor")
        beam = Vector(0, CFG.index_flag_radius - 3, CFG.wheel_z + 1)  # of light, up through the slot
        assert not sensor.is_inside(beam)
        assert all(sensor.is_inside(beam + Vector(0, 0, k)) for k in (-3, 3))
        return wheel.is_inside(beam)

    assert in_slot(0) and not in_slot(15) and not in_slot(180)


@pytest.mark.drum
def test_drum_stands_on_a_thrust_bearing_and_nothing_is_drilled():
    """One path for the weight: wheel, inner ring of the 6807, collar, upper race of the 51107, base board. The heights over the board are those of v0.16."""
    sorter = build_sorter(CFG, 0)
    drive, drum, board = solids(sorter, "shaft_and_drive"), solids(sorter, "drum"), by_label(sorter, "base_board")
    assert not [s.label for s in leaves(sorter) if re.search("susan|turntable|^m2_", s.label)]
    assert (CFG.base_top, CFG.board_top, CFG.wheel_z, CFG.wheel_top, CFG.belt_z, CFG.deck_top, CFG.lowest_upper_z, CFG.feeder_plate_top) == (
        88, 94, 104, 123, (109.5, 119.5), 141, 264, 727)
    (thrust,), (low, high) = ([s for s in drive if s.kind == k] for k in ("bearing_51107", "bearing_6807"))
    housing = by_label_in(drive, "bottom_bearing_housing")
    wheel, collar, shaft = (by_label_in(drum, n) for n in ("drive_wheel_188t", "bottom_collar", "shaft_2020"))
    low, high = sorted((low, high), key=lambda s: s.center().Z)
    for s in (thrust, low, high, collar, housing):
        c = s.bounding_box().center()
        assert hypot(c.X, c.Y) < 1e-6, s.kind
    t, r = thrust.bounding_box(), low.bounding_box()
    assert (t.min.Z, t.max.Z, t.size.X) == pytest.approx((94, 106, 52)) and (r.min.Z, r.max.Z, r.size.X) == pytest.approx((107.2, 114.2, 47))
    assert r.max.Z > CFG.belt_z[0] and shaft.bounding_box().min.Z - CFG.board_top >= 2
    # the chain touches, and what turns is off what stands
    for a, b in ((wheel, low), (low, collar), (collar, thrust), (thrust, board)):
        assert a.distance_to(b) < 1e-4, (a.kind, b.kind)
    assert not _touches_outside(collar, low, 19.5) and housing.distance_to(collar) > 1.5
    assert wheel.distance_to(housing) >= 1.39 and min(wheel.distance_to(s) for s in solids(sorter, "shaft_and_drive") if s.kind == "m5_button_16") >= 1.15
    # solid over the ridge of the hollow, in the direction with the flats and in the one without; and nothing of the drum but the wheel near the housing
    for turn in (0, 45, 90):
        x, y = 23.2 * cos(radians(turn)), 23.2 * sin(radians(turn))
        ends = sorted(v.Z for v in (Edge.make_line((x, y, 104), (x, y, 140)) & wheel).vertices())
        assert ends[-1] - ends[0] >= 4.2, turn
    still = [thrust, low, housing, board, *(s for s in drive if s.kind.startswith("m5"))]
    for angle in range(0, 360, 15):
        turned = [s.moved(Location((0, 0, 0), (0, 0, angle))) for s in (wheel, collar, shaft)]
        assert analysis.interferences(turned, still) == [], angle
    for s in (wheel, collar, housing, by_label_in(drive, "as5600_holder")):
        assert analysis.unsupported(s, analysis.PRINT_ORIENTATION[s.kind], 0.8) == [], s.kind


def _touches_outside(a, b, radius):
    """Whether two parts touch further from the axis than `radius`."""
    ring = tube(60, radius, 90, 130)
    return any(p.distance_to(b) < 1e-4 for p in (a & ring or []))


@pytest.mark.drum
def test_bottom_housing_finds_its_own_centre():
    """Its screws come from below through large holes, so it can move 2 mm any way, and each wide washer still covers its hole."""
    drive, board = solids(build_sorter(CFG, 0), "shaft_and_drive"), by_label(build_sorter(CFG, 0), "base_board")
    screws = [s for s in drive if s.kind == "m5_button_16"]
    housing, washers = by_label_in(drive, "bottom_bearing_housing"), [s for s in drive if s.kind == "m5_penny"]
    nuts = [s for s in drive if s.kind == "m5_nut" and s.distance_to(housing) < 1e-6]
    assert len(screws) == len(washers) == len(nuts) == 4
    for turn in range(0, 360, 45):
        way = Location((2 * cos(radians(turn)), 2 * sin(radians(turn)), 0))
        assert analysis.interferences([s.moved(way) for s in (housing, *screws, *washers, *nuts)], [board]) == [], turn
    stuck = analysis.interferences([s.moved(Location((2.4, 0, 0))) for s in screws], [board])
    assert len(stuck) == 4  # positive control
    assert min(s.bounding_box().size.X for s in washers) / 2 - 2 > frame_.FOOT_PLAY
    beams = [s for s in leaves(sub(build_sorter(CFG, 0), "frame")) if s.kind == "base_cross_beam"]
    assert analysis.clearance([*screws, *washers], beams, 30) > 15  # room for the key


@pytest.mark.frame
def test_sensor_board_is_bolted_with_m3():
    """Two M3 through holder and board. The walls beside them are 2.5 mm or more, and their heads stay off the magnet cap."""
    sorter = build_sorter(CFG, 0)
    drive, cap = solids(sorter, "shaft_and_drive"), by_label(sorter, "magnet_cap")
    screws = [s for s in drive if s.kind == "m3_csk_10" and hypot(s.center().X, s.center().Y) < 13]
    assert len(screws) == 2 and min(s.distance_to(cap) for s in screws) >= 0.7
    holder, pcb = by_label_in(drive, "as5600_holder"), by_label_in(drive, "as5600_pcb")
    assert analysis.interferences(screws, [holder, pcb, *solids(sorter, "frame", "drum")]) == []
    top = holder.bounding_box().max.Z
    x, y = frame_.BOARD_SCREWS[0]
    far = hypot(x, y)
    assert far - 3.05 - frame_.CHIP_POCKET >= 2.5  # from the countersink to the pocket of the chip
    for turn in range(0, 360, 15):  # solid all round the hole and the head, up to the ceiling
        at = Vector(x + 5.5 * cos(radians(turn)), y + 5.5 * sin(radians(turn)), top - 1.5)
        assert holder.is_inside(at) or hypot(at.X, at.Y) < frame_.CHIP_POCKET + 1.5, turn


@pytest.mark.export
def test_calibration_coupons_have_the_fits_of_the_machine():
    """Two small tools to cut first. The joint is made like every other, and the teeth are those of the hoop."""
    sheets = laser_sheets(CFG)
    for name in ("calibration_3mm", "calibration_6mm"):
        size = Compound(children=list(sheets[name])).bounding_box().size
        assert max(size.X, size.Y) <= 100 and all(a.distance_to(b) > 2 for a, b in combinations(sheets[name], 2))
    for t in (3.0, 6.0):
        coupon = calibration_coupon(CFG, t)
        boxes = [w.bounding_box().size for w in coupon["calibration_strip"].inner_wires()]
        slots = sorted(b.Y for b in boxes if b.X > 10)
        assert slots == pytest.approx([t + 2 * f for f in ((CFG.dry_fit, CFG.joint_fit) if t == 3 else (CFG.dry_fit,))])
        assert sorted(b.X for b in boxes if b.X < 10) == pytest.approx([3.2, 5.5])
        assert ("calibration_gear_sector" in coupon) == (t == 6)
    hoop = short.gear(short.TEETH, short.BACKLASH, 0.9)
    sector = coupon["calibration_gear_sector"].rotate(Axis.Z, -90 - 180 / short.TEETH)
    assert (sector & hoop).face().area == pytest.approx(sector.area, rel=1e-6)
    tips = [e for e in sector.edges() if all(hypot(v.X, v.Y) == pytest.approx(short.HOOP + short.ADDENDUM) for v in e.vertices())]
    assert len(tips) == 6


@pytest.mark.bom
def test_bearings_coupons_and_notes_in_the_bill_of_materials(variant):
    rows = {r["id"]: r for r in _bom(variant)["rows"]}
    assert rows["bearing_6807"]["qty"] == 2 and rows["bearing_51107"]["qty"] == 1 and not hasattr(bom, "SECOND_HALF")
    assert not [k for k in rows if re.search("susan|turntable|^m2_", k)]
    assert all("brass or nylon" in rows[k]["note"] for k in ("m3_grub_8", "m3_nut", "m3_csk_10", "magnet_cap"))
    for k in ("calibration_3mm", "calibration_6mm"):
        r = rows[k]
        assert r["qty"] == 1 and r["fits_400x300"] and r["total_eur"] == 0.5 and "a tool" in r["note"]


@pytest.mark.bom
def test_index_links_the_calibration_coupons(tmp_path):
    page = _bom(STAVE.feeder), {"ghost": None, "rows": {}}  # one machine will do: the coupons are the same for all
    bom.write_bom(dict.fromkeys(bom.CONFIGS, page), tmp_path)
    page = (tmp_path / "index.html").read_text(encoding="utf-8")
    for name in ("calibration_3mm", "calibration_6mm"):
        assert page.count(f'href="{name}.dxf"') == 1


@pytest.mark.drum
@pytest.mark.release
def test_ribs_support_the_deck_under_every_bottom_wall():
    drum = sub(build_sorter(CFG), "drum")
    ribs = list(leaves(child(drum, "bottom_ring", "deck_ribs")))
    deck = by_label(drum, "bottom_deck")
    wheel = by_label(drum, "drive_wheel_188t")
    assert len(ribs) == 360 // CFG.bottom_bin_angle
    for rib in ribs:
        assert rib.distance_to(deck) < 1e-6 and rib.distance_to(wheel) < 1e-6
    assert analysis.deck_stiffness_gain(CFG) > 3


@pytest.mark.frame
@pytest.mark.release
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
    still = [s for s in drive if s not in moving and not s.label.startswith("m3")]
    still += solids(sorter, "drum", "frame")
    moving += [s for s in drive if s.kind.startswith("m3") and hypot(s.center().X, s.center().Y) < 13 and s.center().Z > CFG.under_plate - 60]
    assert len(moving) == 3 + 2 * 3  # with the screws, washers and nuts of the board
    beam = [by_label(sorter, "gantry_beam"), *(s for s in drive if s.kind == "bearing_shim")]
    for step in [(0, 0, 5), (0, 0, 7.5), *((x, 0, 7.5) for x in (2, 5, 10, 15, 20, 40, 70, 110))]:
        out = [s.moved(Location(step)) for s in moving]
        assert analysis.interferences(out, still) == [], step
        assert analysis.clearance(out, beam, 5) >= 0.5, step  # the M3 x 10 of the board pass between the two shims


@pytest.mark.frame
@pytest.mark.release
def test_printed_walls_are_thick_enough():
    parts = {s.label: s for s in solids(build_sorter(CFG), "shaft_and_drive", "drum")}
    for name, least in (("bearing_housing", 5.0), ("motor_bracket", 4.0), ("tensioner_slide", 4.5), ("top_collar", 3.5),
                        ("magnet_cap", 2.2), ("bottom_bearing_housing", 3.5), ("shaft_coupler", 3.5), ("shaft_collar_1", 3.0)):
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


@pytest.mark.frame
@pytest.mark.slow
def test_printed_parts_need_no_supports(variant):
    """Nothing starts over the bed that faces down by more than 45 deg, flat or curved, in the
    orientation that the bill of materials gives for the part."""
    parts = _printed(PRESETS[variant])
    assert set(parts) <= set(analysis.PRINT_ORIENTATION) == set(bom.ON_THE_BED)
    assert len(parts) == (18 if variant == "c1_c4" else 19) and ("drive_pinion" in parts) == (variant != "c1_c4")
    for kind, solid in parts.items():
        assert len(solid.solids()) == 1, kind
        assert analysis.unsupported(solid, analysis.PRINT_ORIENTATION[kind]) == [], kind
        if kind != "drive_pinion":  # the plain rule once more, face by face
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


MOTOR_UNIT = ("drum_nema17", "motor_shim", "motor_bolts", "pulley_20t", "belt_tensioner")


@pytest.mark.frame
@pytest.mark.release
@pytest.mark.parametrize("shift", [-9, 0, 9])
def test_motor_slides_along_the_belt(shift):
    """The whole stroke of the slots, 9 mm each way, at both ends and in the middle."""
    assert CFG.belt_slot_travel == 9
    unit = _drive_at(shift)
    drive = list(leaves(unit))
    fixed_screw = ("m5_cap_50", "m5_washer_1")
    motor = [s for n in MOTOR_UNIT for s in leaves(child(unit, n)) if s.label not in fixed_screw]
    assert len(motor) == 1 + 1 + 8 + 1 + 3  # the last three are the yoke of the tensioner, its washer and its nut
    around = [s for c in unit.children if c.label not in MOTOR_UNIT for s in leaves(c)]
    around += [by_label(unit, n) for n in fixed_screw] + solids(build_sorter(CFG), "frame", "drum")
    assert {"motor_bracket", "base_board", "post_1", "m5_cap_50"} <= {s.label for s in around}
    assert analysis.interferences(motor, around) == analysis.self_interferences(motor) == []
    body, shim, bracket, slide = (by_label_in(drive, n) for n in ("drum_nema17", "motor_shim", "motor_bracket", "tensioner_slide"))
    assert body.distance_to(shim) < 1e-6 and shim.distance_to(bracket) < 1e-6  # flat on the shim, and that on the plate
    axis = by_label_in(drive, "pulley_20t").center()
    assert hypot(axis.X, axis.Y) == pytest.approx(CFG.motor_offset * 2**0.5 + shift, abs=0.01)
    assert axis.X == pytest.approx(axis.Y)
    # each screw goes 3 to 4.5 mm deep into the face of the motor, and its head lies on a wide washer on print
    bolts = [s for s in leaves(child(unit, "motor_bolts")) if "cap" in s.label]
    pads = [s for s in leaves(child(unit, "motor_bolts")) if "penny" in s.label]
    assert Counter(s.kind for s in bolts) == {"m3_cap_12": 2, "m3_cap_20": 2} and len(pads) == 4
    face = body.bounding_box().min.Z + 24  # the end of the shaft is lowest
    for s in bolts:
        assert 3 <= s.bounding_box().max.Z - face <= 4.5
    assert sorted(min(p.distance_to(bracket), 1) < 1e-6 for p in pads) == [False, False, True, True]
    assert sum(p.distance_to(slide) < 1e-6 for p in pads) == 2 and slide.distance_to(bracket) < 1e-6
    for p in pads:  # it bridges the slot, 3.4 mm wide, by 2.7 mm on both sides
        assert p.bounding_box().size.X == pytest.approx(9)
    # the shaft reaches through the hub of the pulley and under 9 of the 10 mm of the belt
    assert body.bounding_box().min.Z <= by_label_in(drive, "gt2_belt").bounding_box().min.Z + 1 + 1e-6


@pytest.mark.frame
@pytest.mark.release
def test_motor_slots_end_where_they_should():
    """Positive control: 2 mm past the stroke the screws run into the bracket."""
    still = [by_label(build_sorter(CFG), "motor_bracket")]
    for way in (-1, 1):
        drive = _drive_at(11 * way)
        screws = [s for s in leaves(child(drive, "motor_bolts")) if "cap" in s.label]
        assert len(analysis.interferences(screws, still)) == 4


@pytest.mark.frame
@pytest.mark.release
def test_motor_bracket_is_reinforced():
    drive = _drive_at(0.0)
    bracket = by_label(drive, "motor_bracket")
    low, face = bracket_z(CFG)
    assert face - low == PLATE + SHIM == 8
    u = CFG.motor_offset * 2**0.5
    x, y = frame_._plan(u + 6, 21)  # beside the slots: 5 mm of flat plate, and nothing cut into it
    met = [v.Z for v in (Edge.make_line((x, y, face + 5), (x, y, low - 1)) & bracket).vertices()]
    assert max(met) == pytest.approx(low + PLATE) and min(met) == pytest.approx(low)
    # two screws in each base beam, at least 35 mm apart
    screws = [s.center() for s in leaves(child(drive, "bracket_screws")) if s.kind == "t_slot_screw"]
    for beam in ([s.Y for s in screws if s.X < -319], [s.X for s in screws if s.Y < -319]):
        assert len(beam) == 2 and abs(beam[0] - beam[1]) >= 35
    assert len(screws) == 4
    # ribs: right under the plate they reach 45 mm out from the legs, at the foot only the legs are left
    edge = frame_.PLATE_EDGE + frame_.RIB / 2
    for there in (lambda d, z: (-310 + d, -edge, z), lambda d, z: (-edge, -310 + d, z)):
        assert bracket.is_inside(there(45, low - 1)) and bracket.is_inside(there(1, CFG.base_top + 2))
        assert not bracket.is_inside(there(45, CFG.base_top + 2))
    assert bracket.volume * 0.75e-3 < 152  # g, belt guard included; the bracket of the NEMA 23 had 171


@pytest.mark.frame
@pytest.mark.release
@pytest.mark.parametrize("shift", [-9, 0, 9])
def test_drive_corner_clears_the_drum_at_every_angle(shift):
    """The whole volume that the bottom ring sweeps, not a few poses of it."""
    drum = solids(build_sorter(CFG), "drum")
    wide = [s for s in drum if max(hypot(v.X, v.Y) for v in s.vertices()) > 180.1]
    boxes = [s.bounding_box() for s in wide]
    r = CFG.bottom_ring_outer_radius
    assert max(hypot(v.X, v.Y) for s in wide for v in s.vertices()) <= r + 1e-6
    swept = cyl(r, min(b.min.Z for b in boxes), max(b.max.Z for b in boxes))
    unit = _drive_at(shift)
    corner = [s for n in (*MOTOR_UNIT, "motor_bracket", "bracket_screws") for s in leaves(child(unit, n))]
    gaps = {s.label: s.distance_to(swept) for s in corner}
    assert {"drum_nema17", "motor_bracket", "tensioner_slide", "m5_cap_50"} <= set(gaps)
    assert gaps.pop("motor_bracket") >= 4.5  # its nose over the belt
    assert min(gaps.values()) >= 8 and gaps["m5_cap_50"] > 80


@pytest.mark.frame
@pytest.mark.release
@pytest.mark.parametrize("shift", [-9, 0, 9])
def test_tensioner_pulls_along_the_belt_with_free_access(shift):
    drive = _drive_at(shift)
    parts = list(leaves(drive))
    unit = child(drive, "belt_tensioner")
    screw, nut_, slide, pad = (by_label(unit, n) for n in ("m5_cap_50", "m5_nut", "tensioner_slide", "m5_washer_1"))
    bracket, axis = by_label_in(parts, "motor_bracket"), tensioner_axis(CFG)
    assert tuple(axis.z_dir) == pytest.approx((-(0.5**0.5), -(0.5**0.5), 0))  # square to the drum axis
    assert pad.distance_to(bracket) < 1e-6 and screw.distance_to(pad) < 1e-6 
    # the nut is on the screw over its whole height, bears over its washer on the outer wall and cannot turn
    inner = by_label(unit, "m5_washer_2")
    assert nut_.distance_to(inner) < 1e-6 and inner.distance_to(slide) < 1e-6
    along = [axis.to_local_coords(v.center()).Z for v in nut_.vertices()]
    assert min(along) >= -49 and max(along) <= -5
    assert analysis.common_volume(inner.moved(Location(axis.z_dir * 0.5)), slide) > 1
    turned = nut_.rotate(Axis(nut_.center(), axis.z_dir), 15)
    assert analysis.common_volume(turned, slide) > 0.1
    # a straight 4 mm key, 6 mm wide with its play, and 150 mm of it
    key = axis * cyl(3, 6.01, 156)
    key.label = "key"
    rest = parts + solids(build_sorter(CFG), "frame", "drum")
    assert analysis.interferences([key], rest) == []
    # positive control: on the belt axis itself the corner post is in the way
    blocked = beside(434, 584, -3, 3, axis.origin.Z - 3, axis.origin.Z + 3)
    blocked.label = "key"
    assert "post_1" in {b for _, b, _ in analysis.interferences([blocked], rest)}


@pytest.mark.frame
@pytest.mark.release
@pytest.mark.parametrize("shift", [-9, 0, 9])
def test_bracket_and_motor_screws_can_be_reached(shift):
    """Keys on the four base screws from above, and on the four motor screws from below, past the belt."""
    drive = _drive_at(shift)
    parts = list(leaves(drive))
    around = parts + solids(build_sorter(CFG), "frame")
    tools = [cyl(2, s.bounding_box().max.Z + 0.01, CFG.base_top + 150, s.center().X, s.center().Y)
             for s in leaves(child(drive, "bracket_screws")) if s.kind == "t_slot_screw"]
    for s in leaves(child(drive, "motor_bolts")):
        if "cap" in s.label:
            low = s.bounding_box().min.Z
            tools.append(cyl(1.5, low - 20, low - 0.01, s.center().X, s.center().Y))  # the short arm of a 2.5 mm key
    assert len(tools) == 8
    for t in tools:
        t.label = "tool"
    assert analysis.interferences(tools, around) == []


@pytest.mark.frame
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


@pytest.mark.drum
@pytest.mark.release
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


@pytest.mark.drum
@pytest.mark.release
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
    assert all(not s.label.endswith(("gauge", "level_spacer")) for s in leaves(build_sorter(CFG)))


# Long screws, guard, casters and electronics -------------------------------------

@pytest.mark.frame
def test_long_screws_press_all_layers_of_bracket_and_housing():
    """M5 x 50 from the far side of the print to the T-nut: four in the motor bracket, two in the bearing housing."""
    drive = solids(build_sorter(CFG), "shaft_and_drive")
    long = [s for s in drive if s.stock[:1] == ("m5_cap_50",) and s.kind == "t_slot_screw"]
    assert len(long) == 6
    low, high = CFG.feet + CFG.ext / 2, CFG.under_plate - CFG.ext / 2  # centre lines of the two profiles
    for name, count, tip in (("motor_bracket", 4, lambda b: b.min.Z - low), ("bearing_housing", 2, lambda b: high - b.max.Z)):
        body = by_label_in(drive, name)
        mine, print_ = [s for s in long if s.distance_to(body) < 0.3], body.bounding_box()
        assert len(mine) == count, name
        for s in mine:
            b = s.bounding_box()
            assert b.min.Z < print_.min.Z and b.max.Z > print_.max.Z  # through the whole height of the print
            assert 4.3 <= tip(b) <= 5.3  # through the whole T-nut, and clear of the floor of the slot
            assert sum(w.distance_to(s) < 0.2 and w.distance_to(body) < 1e-6 for w in drive if w.kind == "m5_washer") == 1
    shims, housing = [s for s in drive if s.kind == "bearing_shim"], by_label_in(drive, "bearing_housing")
    beam = by_label(build_sorter(CFG), "gantry_beam")
    assert len(shims) == 2
    for shim in shims:
        assert shim.mat == "ply" and shim.bounding_box().size.Z == pytest.approx(3)
        assert shim.distance_to(housing) < 1e-6 and shim.distance_to(beam) < 1e-6
    # a hex key fits under the heads: nothing of the drum is there, whatever its angle
    heads = [s for s in long if s.center().Z > low + 200]
    bins = [s for s in solids(build_sorter(CFG), "drum") if s.kind in ("front", "back", "side", "floor")]
    assert min(s.bounding_box().min.Z for s in heads) - max(s.bounding_box().max.Z for s in bins) >= 45
    # the fillet of the bracket runs from the foot to the print bed without a step
    cove = [f.bounding_box() for f in by_label_in(drive, "motor_bracket").faces().filter_by(GeomType.CYLINDER)
            if f.radius == pytest.approx(frame_.ROOT) and f.bounding_box().min.Z < CFG.base_top + 0.1
            and hypot(f.center().X + 309, f.center().Y + 213) < 2]
    assert len(cove) == 1 and cove[0].max.Z >= bracket_z(CFG)[0] + PLATE - 0.7


@pytest.mark.frame
def test_tensioner_yoke_is_thick_and_has_washers():
    drive = sub(build_sorter(CFG), "shaft_and_drive")
    unit = list(leaves(child(drive, "belt_tensioner")))
    yoke, nut_, screw = (by_label_in(unit, n) for n in ("tensioner_slide", "m5_nut", "m5_cap_50"))
    wall, spot = analysis.min_wall(yoke)
    assert wall >= 4.5, spot
    outer, inner = (by_label_in(unit, f"m5_washer_{k}") for k in (1, 2))
    assert outer.distance_to(screw) < 1e-6 and outer.distance_to(by_label(drive, "motor_bracket")) < 1e-6
    assert inner.distance_to(nut_) < 1e-6 and inner.distance_to(yoke) < 1e-6


@pytest.mark.frame
def test_belt_guard_covers_the_belt_and_clears_the_drum():
    """The guard is a nose and two skirts of the motor bracket itself: no part and no screw of its own."""
    sorter = build_sorter(CFG)
    drive = sub(sorter, "shaft_and_drive")
    bracket = by_label(drive, "motor_bracket")
    assert not any("guard" in n for n in (c.label for c in drive.children)) and "belt_guard" not in analysis.PRINT_ORIENTATION
    assert analysis.unsupported(bracket, analysis.PRINT_ORIENTATION["motor_bracket"], above=0.1) == []
    for step in (4, 2):  # the finer one meets the roots of legs, ribs and skirts as well
        wall, spot = analysis.min_wall(bracket, step)
        assert wall >= 4.0, spot
    assert max(bracket.bounding_box().size) <= 220
    ring = [s for s in solids(sorter, "drum") if s.kind in ("bottom_deck", "deck_rib")]
    swept = cyl(CFG.bottom_ring_outer_radius, CFG.wheel_top, CFG.lowest_upper_z)
    assert bracket.distance_to(swept) == pytest.approx(5.5, abs=0.01) and min(bracket.distance_to(s) for s in ring) >= 4.5
    (low, top), plate = CFG.belt_z, bracket_z(CFG)[0]
    # one flat underside from the arc to the plate, and the skirts reach under the belt
    for u, v in ((307, 0), (320, 20), (334, -20)):
        x, y = frame_._plan(u, v)
        assert bracket.is_inside(Vector(x, y, plate + 0.1)) and not bracket.is_inside(Vector(x, y, plate - 0.1))
    # and bend into the ribs: one wall as deep as that from the nose to the legs, flush with the edge of the plate
    along = [frame_._plan(u, 26) for u in (307, 312, 318)] + [(-x, -217) for x in (270, 280, 290, 305)]
    for x, y in [*along, *(p[::-1] for p in along)]:
        assert all(bracket.is_inside(Vector(x, y, z)) for z in (low - 9.9, low, top, plate + 1)), (x, y)
    bends = [f for f in bracket.faces().filter_by(GeomType.CYLINDER) if f.radius == pytest.approx(frame_.BEND) and f.bounding_box().size.Z > 25]
    assert len(bends) == 2 and all(f.bounding_box().max.Z > plate + PLATE - 0.7 for f in bends)
    tips = [f for f in bracket.faces().filter_by(GeomType.CYLINDER) if any(f.radius == pytest.approx(r) for r in (frame_.TIP, frame_.TIP_IN)) and f.bounding_box().size.Z > 20]
    assert len(tips) == 4  # both free edges of either skirt are round
    for shift in (-9, 0, 9):
        cfg = CFG.with_(motor_shift=shift)
        belt = frame_._belt(cfg, low, top).solids()[0]
        assert bracket.distance_to(belt) >= 5.0
        assert analysis.common_volume(bracket, frame_._tensioner(cfg)[0]) < 1e-3
        # seen from above, no belt is open between the ring and the bracket
        for u in range(306, 345, 3):
            for v in range(-16, 17, 4):
                x, y = frame_._plan(u, v)
                if hypot(x, y) > 306 and belt.is_inside(Vector(x, y, (low + top) / 2)):
                    line = Edge.make_line((x, y, top + 0.1), (x, y, top + 20))
                    assert line.distance_to(bracket) < 1e-6, (shift, u, v)


@pytest.mark.frame
def test_corner_brackets_stand_on_both_sides_of_every_inner_beam():
    sorter = build_sorter(CFG)
    frame = child(sub(sorter, "frame"), "aluminum_frame")
    brackets = list(leaves(child(frame, "corner_brackets")))
    assert len(brackets) == 32
    held = {s.label: [b.center() - s.center() for b in brackets if _close(b, s, 1e-6)]
            for s in leaves(frame) if s.kind in ("base_cross_beam", "gantry_beam", "chute_post")}
    assert len(held) == 4
    for name, spots in held.items():
        across = "X" if name == "gantry_beam" else "Y"
        along = "Y" if name == "gantry_beam" else "Z" if name == "chute_post" else "X"
        assert {(getattr(p, across) > 0, getattr(p, along) > 0) for p in spots} == {(a, b) for a in (0, 1) for b in (0, 1)}
        assert len(spots) == 4, name


@pytest.mark.frame
def test_casters_stand_on_bolted_corner_plates_and_nothing_is_glued_or_tapped():
    frame = sub(build_sorter(CFG), "frame")
    unit = list(leaves(child(frame, "casters")))
    count = Counter(s.kind for s in unit)
    assert count == {"caster_plate": 8, "caster_frame": 4, "caster_wheel": 4, "t_slot_screw": 16, "m5_washer": 16, "m5_cap_25": 16, "m5_locknut": 16}
    boxes = {k: [s.bounding_box() for s in unit if s.kind == k] for k in count}
    for b in boxes["caster_wheel"]:
        assert b.min.Z == pytest.approx(0) and b.size.Z == pytest.approx(40)
    assert {round(b.max.Z, 3) for b in boxes["caster_frame"]} == {56} and CFG.feet == 68 and CFG.feeder_plate_top == 727
    # eight equal plates from one outline, whose nine holes are all 5.5 mm: none has a wide one, and none a wrong way round
    sketch, sheet = frame_.caster_plate_sketch(), laser_sheets(CFG)["caster_plates_6mm"]
    assert [round(e.radius, 6) for w in sketch.inner_wires() for e in w.edges()] == [2.75] * 9
    own = [f for f in sheet if f.label == "caster_plate"]
    assert len(own) == 8 and len({round(f.area, 3) for f in own}) == 1
    assert {f.label for f in sheet if f not in own} == {f"psu_cradle_{k}" for k in ("ledge", "left", "right")}  # they share the bed
    assert sketch.mirror(Plane((0, 0, 0), z_dir=(1, -1, 0))).intersect(sketch)[0].area == pytest.approx(sketch.area)  # alike about its diagonal
    plates = {z: [s for s in unit if s.kind == "caster_plate" and s.bounding_box().min.Z == pytest.approx(z)] for z in (56, 62)}
    assert all(len(v) == 4 and all(tuple(s.bounding_box().size) == pytest.approx((70, 70, 6)) for s in v) for v in plates.values())
    assert all(s.volume == pytest.approx(6 * sketch.area) for s in plates[62])  # only the lower one is countersunk, by hand
    # each frame screw goes through both, its head flush under the lower one; the tip is 2 mm into the T-nut and clear of the slot
    axis = CFG.feet + CFG.ext / 2
    for s in (s for s in unit if s.kind == "t_slot_screw"):
        b = s.bounding_box()
        x, y, (code, nut_) = b.center().X, b.center().Y, s.stock
        end, nut_low, nut_top, floor = 56 + int(code.split("_")[-1]), axis - 8.0, axis - 5.3, axis - 4.3
        assert (code, nut_) == ("m5_csk_16", "m5_tnut") and b.min.Z == pytest.approx(56) and b.max.Z == pytest.approx(nut_top)
        assert end - nut_low >= 2.0 and floor - end >= 1.5
        for z, some in plates.items():
            (plate,), shank = [p for p in some if p.distance_to(s) < 0.3], cyl(2.5, z + 0.1, z + 5.9, x, y)
            assert analysis.common_volume(s, shank) == pytest.approx(shank.volume, rel=1e-3) and analysis.common_volume(plate, shank) < 1e-6
    # nothing but the caster is under the plates, so a key reaches every head
    keys = [cyl(5, 20, 55.9, s.bounding_box().center().X, s.bounding_box().center().Y) for s in unit if s.kind == "t_slot_screw"]
    assert min(k.distance_to(s) for k in keys for s in unit if s.kind == "caster_frame") >= 2
    profiles = [s for s in leaves(frame) if any(c.startswith("2020_") for c in s.stock)]
    held = [s for s in unit if s.kind in ("m5_locknut", "m5_cap_25")]
    assert analysis.clearance(held, profiles, 30) >= 3
    assert analysis.self_interferences(unit) == [] and analysis.interferences(unit, profiles) == []
    # no profile has a tapped end: every one is a plain bar of its section
    for s in profiles:
        assert s.volume == pytest.approx(PROFILE_2020.area * float(s.stock[0][5:]), rel=1e-6), s.label


@pytest.mark.frame
def test_electronics_plate_wire_slot_and_clips(variant):
    sorter = build_sorter(PRESETS[variant])
    frame = solids(sorter, "frame")
    plate, board = by_label_in(frame, "electronics_plate"), by_label_in(frame, "feeder_plate")
    sketch = frame_.electronics_plate_sketch()
    size = nest(CFG, [("electronics_plate", sketch)], 398)[0].bounding_box().size
    assert size.X <= 400 and size.Y <= 300
    b = plate.bounding_box()
    assert -b.max.X - CFG.drum_outer_radius >= 100
    assert b.min.Z > by_label(sorter, "drum_nema17").bounding_box().max.Z + 100
    wires = sketch.wires()
    # wood between any two cuts, but for the D-type cutout: its standard has 1.7 mm between bore and screws, under the flange
    port = [w for w in wires if (w.bounding_box().center() - Vector(*electronics_.PORT)).length < 16]
    assert len(port) == 3 and min(p.distance_to(q) for p, q in combinations(wires, 2) if not (p in port and q in port)) >= 5
    # the slot takes a USB-A plug, 16 x 8 mm in a wider shell, and misses beams and feeders
    x, y, wide, long = frame_.WIRE_SLOT
    plug = Pos(x, y, 0) * Box(wide - 7, long - 23, 2000)
    plug.label = "plug"
    assert (wide, long) == (22, 65) and analysis.common_volume(plug, board) < 1e-3
    beams = [s for s in frame if any(c.startswith("2020_") for c in s.stock)]
    assert min(plug.distance_to(s) for s in beams) >= 15
    assert min(s.bounding_box().min.X for s in solids(sorter, "feeder")) - (x + wide / 2) >= 100
    clips = [s for s in frame if s.kind == "cable_clip_2020"]
    assert len(clips) == 6 and analysis.interferences(clips, [s for s in frame if s not in clips]) == []
    assert analysis.unsupported(clips[-1], analysis.PRINT_ORIENTATION["cable_clip_2020"]) == []
    pulled = clips[-1].moved(Location((0.5, 0, 0)))  # its barbs hold it in the slot
    assert analysis.interferences([pulled], beams)


# Parts that need no screw of their own, and what holds them instead
HELD_OTHERWISE = {
    "glued": ("deck_rib", "locator", "hood_roof", "hood_visor", "hood_lip", "hood_sill", "laptop_lip"),
    "locked in closed slots of boards that are screwed down": tuple(f"{c}_{w}" for c in ("controller_box", "opi_cover", "servo_buck_cover") for w in ("bottom", "top")) + ("psu_cradle_ledge",),
    "press fit or clamped between other parts": (
        "bearing_6807", "bearing_51107", "bottom_collar", "flanged_bushing", "bearing_608", "encoder_magnet", "servo_standoff",
        "chute_lower_inner_wall", "roller_core_ply", "friction_tire", "caster_wheel", "flap_panel", "pivot_pin", "fan_4010_24v_rotor", "usb_panel_port_shell"),
    "with its own set screws or solder": (
        "pulley_20t", "as5600_chip", "crank_arm", "rod_collar", "servo_horn", "pivot_shaft"),
    "snapped into its cutout": ("power_switch",),
    "hooked, slotted in or laid on without tools": (
        "front", "back", "floor", "side", "gt2_belt", "stand_key", "cable_clip_2020"),
    "zip-tied to the electronics plate, or to its mount": ("power_supply", "usb_hub", "buck_24v_5v", "buck_servo_6v"),
    "plugged into board header": ("tmc2209",),
    "soldered to its board": tuple(f"{b}_{p}" for b in ("mainboard_5axis", "pca9685") for p in ("mcu", "ic", "terminals", "header", "socket")),
    "a silhouette that stands on its shelf": ("laptop_ref",),
}


REAL = [k for k in ELECTRONICS_CONFIGS if k != "none"]


@pytest.mark.frame
@pytest.mark.slow
@pytest.mark.parametrize("name", REAL)
def test_every_choice_of_electronics_fits(name):
    """No overlap with anything under either feeder, and room for the drum to turn and for bins to come out."""
    for feeder in PRESETS:
        sorter = build_sorter(PRESETS[feeder].with_(electronics=name))
        parts = solids(sorter, "electronics")
        for other in SUBASSEMBLIES[:-1] if feeder == "c1_c4" else ("feeder",):  # the rest is the same machine
            assert analysis.interferences(parts, solids(sorter, other)) == [], (feeder, other)
    assert analysis.self_interferences(parts) == []
    units = {c.label: list(leaves(c)) for c in sub(sorter, "electronics").children}
    on_plate = [s.bounding_box() for k, v in units.items() if k not in ("cameras", "laptop_ref", "laptop_stand", "servo_buck") for s in v]
    nearest = min(hypot(*(max(getattr(b.min, k), -getattr(b.max, k), 0) for k in "XY")) for b in on_plate)
    assert nearest - CFG.drum_outer_radius >= 70
    assert min(b.min.Z for b in on_plate) - (CFG.deck_top + CFG.bottom_wall_height) >= 150
    kinds = Counter(s.kind for s in parts)
    boards = {"laptop_5axis": 2, "opi_5axis": 3, "minipc_5axis": 2, "opi_dual_pico": 3}[name]
    assert kinds["pcb_standoff"] == 4 * boards and kinds["m3_cap_20"] == 4 * boards + 4  # and the fan
    opi, laptop = "opi" in name, name == "laptop_5axis"
    assert set(units) >= {"controller_box", "servo_buck"} and ("opi_cover" in units, "laptop_stand" in units) == (opi, laptop)
    # four of 16 mm from behind and four of 12 mm in the lid for either cover, four of 12 mm for that of the servo converter, all on washers.
    # Only the panel port has countersinks, from its maker
    assert (kinds["m3_cap_16"], kinds["m3_cap_12"], kinds["t_slot_screw"]) == (4 + 4 * opi, 4 + 4 * opi + 4, 2)
    assert {k: n for k, n in kinds.items() if k.startswith("m3_csk")} == ({"m3_csk_16": 2} if laptop else {})
    joints = kinds["m3_cap_16"] + kinds["m3_cap_12"]
    assert kinds["m3_nut"] == kinds["m3_cap_20"] + joints + 2 * laptop and kinds["m3_washer"] == 2 * kinds["m3_cap_20"] + joints + 2 * laptop
    assert kinds["m5_csk_25"] == kinds["m5_locknut"] == 4 * laptop and kinds["m5_washer"] == 2 + 4 * laptop  # the M4 screws come with the mini-PC
    assert kinds["buck_servo_6v_pcb"] == kinds["fan_4010_24v_case"] == kinds["fan_4010_24v_rotor"] == 1
    assert (kinds["skr_pico_pcb"], kinds["tmc2209_pcb"], kinds["pca9685_pcb"]) == ((2, 0, 0) if name == "opi_dual_pico" else (0, 5, 1))
    assert kinds["power_supply_case"] == kinds["usb_hub_case"] == kinds["buck_24v_5v_pcb"] == kinds["power_switch_body"] == 1 and kinds["usb_panel_port_case"] == laptop


@pytest.mark.frame
@pytest.mark.slow
def test_panel_usb_port_is_a_standard_d_type_cutout():
    """Neutrik D: a bore of 24 mm and two M3 holes 19 x 24 mm apart. It is there for every choice, the coupler only with a laptop."""
    u, v = electronics_.PORT
    holes = {(round(x - u, 3), round(y - v, 3), r) for x, y, r in electronics_.plate_holes() if hypot(x - u, y - v) < 16}
    assert (u, v) == (180, 218) and holes == {(0, 0, 12), (-9.5, -12, 1.6), (9.5, 12, 1.6)}
    face = electronics_.plate_face(CFG)
    assert tuple(face.from_local_coords((u, v, -CFG.deck_ply))) == pytest.approx((-310, -150, 639))
    wires = frame_.electronics_plate_sketch().wires()
    port = [w for w in wires if (w.bounding_box().center() - Vector(u, v)).length < 16]
    assert len(port) == 3
    assert min(p.distance_to(q) for p in port for q in wires if q not in port) >= 9.4
    node = child(electronics_.build_electronics(CFG), "usb_panel_port_mount")
    own = list(leaves(node))
    assert Counter(s.kind for s in own) == {"usb_panel_port_case": 1, "usb_panel_port_barrel": 1, "usb_panel_port_shell": 1,
                                            "m3_csk_16": 2, "m3_washer": 2, "m3_nut": 2}
    flange, barrel = (by_label_in(own, f"usb_panel_port_{k}").bounding_box() for k in ("case", "barrel"))
    assert tuple(flange.min) == pytest.approx((-313, -163, 623.5)) and tuple(flange.max) == pytest.approx((-310, -137, 654.5))
    assert barrel.max.X == pytest.approx(-282) and -barrel.max.X - CFG.drum_outer_radius >= 90
    assert min(s.bounding_box().min.X for s in own) == pytest.approx(-313)  # the screws are flush
    assert analysis.interferences(own, solids(build_sorter(CFG), "frame")) == []
    for name in REAL:  # room for a coupler in all of them, though only the laptop has one
        units = {c.label: list(leaves(c)) for c in electronics_.build_electronics(CFG.with_(electronics=name)).children}
        assert ("usb_panel_port_mount" in units) == (name == "laptop_5axis")
        near = [s for k, some in units.items() if k not in ("usb_panel_port_mount", "cameras", "servo_buck", "laptop_ref") for s in some]
        assert analysis.clearance(own, near, 20) >= 5, name


@pytest.mark.frame
def test_no_electronics_is_an_empty_choice():
    assert next(iter(ELECTRONICS_CONFIGS)) == "none" and SorterConfig().electronics == "laptop_5axis" and list(PRESETS) == list(FEEDER_NAMES)
    bare = build_sorter(CFG.with_(electronics="none"))
    assert [c.label for c in bare.children] == list(SUBASSEMBLIES[:-1])
    with pytest.raises(ValueError, match="unknown electronics"):
        CFG.with_(electronics="toaster")


@pytest.mark.frame
def test_laptop_stands_safely_and_is_not_weighed():
    sorter = build_sorter(STAVE)
    parts, weighed = solids(sorter, "electronics"), analysis.mass_props(sub(sorter, "electronics")).mass
    laptop = [s for s in parts if is_reference(s)]
    boxes, weight = [s.bounding_box() for s in laptop], sum((analysis.solid_props(s, 900) for s in laptop), analysis.MassProps())
    assert weight.cog.X - (-CFG.frame_half - CFG.ext / 2) >= 40  # over the plate, whose edge is at -330
    assert min(b.min.Z for b in boxes) == pytest.approx(CFG.feeder_plate_top + 6)  # on its shelf
    x, y, wide, long = frame_.WIRE_SLOT
    assert not any(b.min.X < x + wide / 2 and b.max.X > x - wide / 2 and b.min.Y < y + long / 2 + 20 for b in boxes)
    for name in PRESETS:
        assert analysis.clearance(laptop, solids(build_sorter(PRESETS[name]), "feeder"), 20) >= 4, name
    rest = [s for s in parts if s not in laptop]
    assert weighed == pytest.approx(sum(s.volume * MATERIALS[s.mat].density for s in rest) * 1e-9)
    supply = [s for s in rest if s.kind.startswith("power_supply")]
    assert sum(s.volume * MATERIALS[s.mat].density for s in supply) * 1e-9 == pytest.approx(0.6, abs=0.03)


COVERS = {"controller_box": 5, "opi_cover": 5, "servo_buck_cover": 5}


@pytest.mark.frame
def test_laptop_shelf_carries_the_whole_base():
    """Bolted flush through the plate, with a lip in front, and only there with a laptop."""
    sorter = build_sorter(CFG)
    node = sub(sorter, "electronics")
    stand = list(leaves(child(node, "laptop_stand")))
    shelf, lip = by_label_in(stand, "laptop_shelf"), by_label_in(stand, "laptop_lip")
    base = by_label(node, "laptop_ref_base")
    s, b, front = (x.bounding_box() for x in (shelf, base, lip))
    assert tuple(s.min) == pytest.approx((-438, -152, 727)) and tuple(s.max) == pytest.approx((-178, 188, 733))
    # all of the footprint lies on wood
    foot = box(b.min.X, b.max.X, b.min.Y, b.max.Y, s.max.Z - 0.5, s.max.Z)
    sunk = [x for x in stand if x.kind == "m5_csk_25"]
    assert b.min.Z == pytest.approx(s.max.Z) and b.size.X == pytest.approx(220)
    assert foot.volume - analysis.common_volume(foot, shelf) == pytest.approx(sum(analysis.common_volume(foot, x) for x in sunk), abs=20)
    assert max(x.bounding_box().max.Z for x in sunk) <= s.max.Z + 1e-6
    # the lip stops it, and cannot be pushed off: its tabs are in closed slots
    assert front.max.Z == pytest.approx(s.max.Z + 6) and s.min.X < front.min.X and front.max.X < b.min.X
    pushed = base.moved(Location((-10, 0, 0)))
    assert analysis.common_volume(pushed, lip) > 100 and analysis.common_volume(lip.moved(Location((-1, 0, 0))), shelf) > 100
    near = [x for x in solids(sorter, "frame", "drum", "feeder") if not STOCK_CODE.fullmatch(x.kind)]
    near += [x for x in solids(build_sorter(STAVE), "feeder")]
    assert {"feeder_plate", "electronics_plate", "top_beam", "C1_stator", "C2_stator", "cartridge_stave"} <= {x.kind for x in near}
    assert analysis.interferences([*stand, base], near) == []
    held = [x for x in stand if x.kind in ("m5_locknut", "m5_washer")]
    assert analysis.clearance(held, [x for x in near if x.kind in ("top_beam", "electronics_plate")], 20) >= 5
    for name in REAL:
        names = [c.label for c in electronics_.build_electronics(CFG.with_(electronics=name)).children]
        assert ("laptop_stand" in names, "laptop_ref" in names) == ((name == "laptop_5axis",) * 2)


@pytest.mark.frame
def test_covers_are_finger_safe():
    """Every vent is at most 4 mm wide, and nothing in a board is thinner than 3 mm."""
    vents = 0
    for name in REAL:
        cfg = CFG.with_(electronics=name)
        for unit, kit in electronics_.covers(cfg).items():
            for b in kit.boards:
                cuts = b.sketch.wires()
                assert len(cuts) < 2 or min(p.distance_to(q) for p, q in combinations(cuts, 2)) >= 3, b.name
                for w in b.sketch.inner_wires() if re.match("|".join(COVERS), b.name) else ():
                    ends = [e.radius for e in w.edges() if e.geom_type == GeomType.CIRCLE]
                    if not ends:  # the slot of a tab, which fills it
                        assert min(tuple(w.bounding_box().size)[:2]) == pytest.approx(electronics_.WALL + 2 * CFG.joint_fit), b.name
                        continue
                    assert 2 * max(ends) <= 4, b.name
                    vents += len(ends) == 2 and len(w.edges()) == 4
    assert vents > 200


@pytest.mark.frame
def test_covers_open_from_the_front_without_glue():
    """Every wall of the three covers stands in closed slots of base and lid. Socket heads on washers hold the lids from the front, and
    the walls from behind; they stand 3.5 mm proud there, but no nut and no end of a screw comes out of a cover anywhere."""
    node = electronics_.build_electronics(CFG.with_(electronics="opi_5axis"))
    units = {c.label: list(leaves(c)) for c in node.children}
    walls = Counter(re.sub(r"_[a-z]+$", "", s.kind) for v in units.values() for s in v if re.match("|".join(COVERS), s.kind))
    assert walls == COVERS
    plate, mount = by_label(build_sorter(CFG), "electronics_plate"), by_label_in(units["servo_buck"], "servo_buck_mount")
    # in a frame whose z points out of the front: +X of the machine on the plate, +Y on the chute post
    out_of_plate, out_of_post = electronics_.plate_face(CFG).location.inverse(), Location((0, 0, 0), (90, 0, 0))
    for unit, name, lids, base, local in (("controller_box", "controller_box", 4, plate, out_of_plate), ("opi_cover", "opi_cover", 4, plate, out_of_plate),
                                          ("servo_buck", "servo_buck_cover", 2, mount, out_of_post)):
        parts, base = [s.moved(local) for s in units[unit]], base.moved(local)
        wood = {s.kind.removeprefix(f"{name}_"): s for s in parts if s.kind.startswith(name)}
        held = [s for s in parts if s.kind.startswith("m3") and s.kind != "m3_washer"]
        out = Compound(children=[deepcopy(s) for s in wood.values()]).bounding_box()
        low, top = base.bounding_box().min.Z, out.max.Z
        front = [s for s in held if s.kind == "m3_cap_12" and s.bounding_box().max.Z == pytest.approx(top + 3.5)]
        behind = [s for s in held if s.kind.startswith("m3_cap") and s.bounding_box().min.Z == pytest.approx(low - 3.5)]
        rings = [s for s in parts if s.kind == "m3_washer" and s.bounding_box().min.Z == pytest.approx(top)]
        assert not [s for s in held if "csk" in s.kind]
        assert len(front) == lids and len(behind) == {"servo_buck": 2}.get(unit, 4), unit
        for s in held:
            b = s.bounding_box()
            assert out.min.X + 0.5 <= b.min.X and b.max.X <= out.max.X - 0.5 and out.min.Y + 0.5 <= b.min.Y and b.max.Y <= out.max.Y - 0.5, (unit, s.kind)
            head = 0 if s.kind == "m3_nut" else 3.5
            assert low - head - 1e-6 <= b.min.Z and b.max.Z <= top + head + 1e-6, (unit, s.kind)
        for k in ("left", "right", "bottom", "top"):
            for other in (base, wood["lid"]):  # keyed both ways: a push along or across the wall is wood on wood
                for step in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)):
                    assert analysis.common_volume(wood[k].moved(Location(step)), other) > 5, (unit, k, step)
            assert analysis.interferences([wood[k]], [base]) == []
        for k in ("bottom", "top"):  # with the lid off these have no screw, and the tabs in their neighbours hold them down
            assert min(analysis.common_volume(wood[k].moved(Location((0, 0, 1))), wood[side]) for side in ("left", "right")) > 5, (unit, k)
        # out with the screws of the lid, and it comes straight off, with its fan
        u, v = electronics_.FAN
        lid = [wood["lid"], *(s for s in parts if unit == "controller_box" and s is not wood["lid"] and abs(s.center().X - u) < 21 and abs(s.center().Y - v) < 21)]
        assert len(lid) == {"controller_box": 1 + 2 + 4 * 4}.get(unit, 1)  # fan, and its screws, washers and nuts
        stay = [base, *(s for s in parts if s not in lid and s not in front and s not in rings), *(s.moved(local) for k, v in units.items() if k not in (unit, "cameras") for s in v)]
        for step in (0.5, 2, 6, 20, 45):
            assert analysis.interferences([s.moved(Location((0, 0, step))) for s in lid], stay) == [], (unit, step)
    # the fan blows on the drivers from close by, and its own nuts clear them
    case = by_label_in(units["controller_box"], "fan_4010_24v_case")
    fins = [s for s in leaves(node) if s.kind == "tmc2209_heatsink"]
    assert 2 <= analysis.clearance(units["controller_box"], fins, 20) and 3 <= case.distance_to(fins[2]) <= 10
    x, y = analysis._boxes([case])[0][1][1::3]
    assert sum(s.center().Y > x - 5 and s.center().Y < y + 5 for s in fins) >= 3


@pytest.mark.frame
@pytest.mark.parametrize("name", ["opi_5axis", "opi_dual_pico"])
def test_controller_box_leaves_room_for_wires(name):
    """22 mm from every row of terminals or pins to the walls, 20 mm to those of the next board, and ways in as high as the plugs."""
    units = {c.label: c for c in electronics_.build_electronics(CFG.with_(electronics=name)).children}
    walls = [s for s in leaves(units["controller_box"]) if re.fullmatch("controller_box_(left|right|top|bottom)", s.kind)]
    ends = {k: [s for s in leaves(c) if re.search("_(terminals|header|usb_c)$", s.kind)] for k, c in units.items() if k != "servo_buck"}
    ends = {k: v for k, v in ends.items() if v}
    assert {k: len(v) for k, v in ends.items()} == {"buck_24v_5v": 2} | (
        {"skr_pico_mount_1": 6, "skr_pico_mount_2": 6} if name == "opi_dual_pico" else {"mainboard_5axis_mount": 6, "pca9685_mount": 5})
    assert min(s.distance_to(w) for v in ends.values() for s in v for w in walls) >= 22
    assert min(s.distance_to(o) for a, b in combinations(ends.values(), 2) for s in a for o in b) >= 20
    box_ = {b.name.removeprefix("controller_box_"): b.sketch for b in electronics_.controller_box(CFG).boards}
    assert {k: len(v) for k, v in electronics_.BOX_WAYS.items()} == {"bottom": 3, "top": 3, "left": 3}
    for wall, spots in electronics_.BOX_WAYS.items():
        for at in spots:  # open from the plate up to 17 mm, and 12 mm wide
            assert Edge.make_line((at, -1, 0), (at, 16, 0)).distance_to(box_[wall]) > 0 and Vertex(at, 18, 0).distance_to(box_[wall]) == 0
            assert min(Vertex(at + s * 5.9, 8, 0).distance_to(box_[wall]) for s in (-1, 1)) > 0
    near = [s.bounding_box() for s in leaves(units["controller_box"])]
    assert min(hypot(*(max(getattr(b.min, k), -getattr(b.max, k), 0) for k in "XY")) for b in near) - CFG.drum_outer_radius >= 50


@pytest.mark.frame
def test_power_supply_stands_on_birch_with_room_for_its_leads():
    """A ledge under it and a cheek at either end, keyed and screwed to the plate; free ways for the mains plug, the 24 V lead and USB plugs."""
    sorter = build_sorter(CFG)
    electronics, frame = solids(sorter, "electronics"), solids(sorter, "frame")
    supply = [s for s in electronics if s.kind.startswith("power_supply")]
    case, grommet, hub_ = (by_label_in(electronics, k) for k in ("power_supply_case", "power_supply_grommet", "usb_hub_case"))
    cradle = {s.kind.removeprefix("psu_cradle_"): s for s in frame if s.kind.startswith("psu_cradle")}
    plate, c = by_label_in(frame, "electronics_plate"), case.bounding_box()
    assert set(cradle) == {"ledge", "left", "right"} and analysis.interferences(supply, [*cradle.values(), plate]) == []
    assert cradle["ledge"].bounding_box().max.Z == pytest.approx(c.min.Z) and cradle["ledge"].distance_to(case) < 1e-6
    assert analysis.common_volume(case.moved(Location((0, 0, -1))), cradle["ledge"]) > 0.85 * 167 * 32 * 0.97
    for step in (-1, 1):  # half a millimetre of play, then wood
        cheek = cradle["left" if step < 0 else "right"]
        assert case.distance_to(cheek) == pytest.approx(0.5, abs=1e-3) and analysis.common_volume(case.moved(Location((0, step, 0))), cheek) > 50
    for board in cradle.values():
        for step in ((0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            assert analysis.common_volume(board.moved(Location(step)), plate) > 20
    assert analysis.common_volume(cradle["ledge"].moved(Location((1, 0, 0))), cradle["left"]) > 20  # no screw of its own
    behind = [s for s in frame if s.kind == "m3_cap_16" and s.bounding_box().min.X == pytest.approx(plate.bounding_box().min.X - 3.5)]
    assert len(behind) == 2 and all(min(s.distance_to(cradle[k]) for k in ("left", "right")) < 0.3 for s in behind)

    fixed = [s for s in (*electronics, *frame) if s not in supply]
    g = grommet.bounding_box()
    y, z, x = g.max.Y, g.center().Z, g.center().X
    straight = Plane((x, y, z), z_dir=(0, 1, 0)) * cyl(6, 0.01, 55)
    assert analysis.interferences([part(straight, "lead", "rubber")], [*fixed, *supply]) == []
    assert min(s.bounding_box().min.Y for s in electronics if s.kind.startswith("usb_hub")) - y >= 55
    # four USB plugs with their sleeves, 35 mm straight down from the hub and on past the plate
    h = hub_.bounding_box()
    plugs = [part(box(h.min.X + 3.5, h.min.X + 14.5, h.center().Y + d - 8, h.center().Y + d + 8, h.min.Z - 60, h.min.Z - 0.1), "plug", "rubber") for d in (-33, -11, 11, 33)]
    assert analysis.interferences(plugs, [*fixed, *supply]) == []
    # a right-angle mains plug: 26 mm past the end of the supply, with its lead straight down, all inside the frame
    plug = [part(box(x - 10.5, x + 10.5, c.min.Y - 26, c.min.Y - 0.1, z - 14, z + 14), "plug", "rubber"), part(cyl(4, 300, z - 14, x, c.min.Y - 17), "lead", "rubber")]
    assert analysis.interferences(plug, [*fixed, case]) == [] and plug[0].bounding_box().min.Y >= -CFG.frame_half - CFG.ext / 2


@pytest.mark.frame
def test_cable_clip_keeps_its_wires():
    """No straight way out of the clip, whichever way a wire is pulled, but a clear one round the bend for one of 2.6 mm."""
    sketch, axis = frame_.cable_clip_sketch(), frame_.CLIP_AXIS
    for x, y in ((0, 0), (-3, 0), (0, 3), (2.5, 1)):
        for turn in range(0, 360, 5):
            way = Edge.make_line((x, axis + y, 0), (x + 40 * cos(radians(turn)), axis + y + 40 * sin(radians(turn)), 0))
            assert way.distance_to(sketch) < 1e-6, (x, y, turn)
    assert 2.8 <= frame_.CLIP_GAP <= 3.0 and frame_.CLIP_LIP - frame_.CLIP_TIP >= 60
    middle = frame_.CLIP_BORE + frame_.CLIP_WALL + frame_.CLIP_GAP / 2
    bend = [(middle * cos(radians(q)), axis + middle * sin(radians(q)), 0) for q in range(int(frame_.CLIP_TIP) - 20, int(frame_.CLIP_LIP) + 20, 5)]
    assert min(Vertex(*p).distance_to(sketch) for p in bend) >= 1.3
    clips = [s for s in solids(build_sorter(CFG), "frame") if s.kind == "cable_clip_2020"]
    for s in clips:  # one outline all the way up, so nothing hangs over the bed
        up = next(f for f in s.faces().filter_by(GeomType.PLANE) if f.area == pytest.approx(sketch.area, rel=1e-6)).normal_at()
        assert analysis.unsupported(s, up) == [] and s.volume == pytest.approx(10 * sketch.area, rel=1e-6)


@pytest.mark.frame
def test_saddles_hold_the_leads_under_and_on_the_plate():
    """Clear of drum, beams, chute opening and feeders; the leads they carry are as short as their notes say."""
    sorter = build_sorter(STAVE)
    frame, under, top = solids(sorter, "frame"), STAVE.under_plate, STAVE.feeder_plate_top
    unit = list(leaves(child(sub(sorter, "frame"), "cable_saddles")))
    assert Counter(s.kind for s in unit) == {"cable_tie_saddle": 8, "m3_csk_16": 4, "m3_cap_16": 4, "m3_nut": 8, "m3_washer": 12}
    saddles, held = ([s for s in unit if (s.kind == "cable_tie_saddle") == is_saddle] for is_saddle in (True, False))
    low, deck = [s for s in saddles if s.bounding_box().max.Z <= under + 1e-6], [s for s in saddles if s.bounding_box().min.Z >= top - 1e-6]
    assert len(low) == len(deck) == 4 and all(tuple(s.bounding_box().size) == pytest.approx((15, 10, 7)) for s in low)
    assert all(s.bounding_box().size.Z == pytest.approx(7) and s.volume == pytest.approx(low[0].volume) for s in deck)  # one product
    assert min(s.bounding_box().min.Z for s in held) >= 706 and max(s.bounding_box().max.Z for s in held) <= top + 7 + 1e-6
    assert analysis.self_interferences(unit) == []
    beams = [s for s in frame if any(c.startswith("2020_") for c in s.stock)]
    below = [s for s in unit if s.bounding_box().max.Z <= top + 1e-6]
    feet = [s for s in solids(sorter, "feeder", "chute") if s.bounding_box().min.Z < under - 0.1 and s.bounding_box().max.Z > 700]
    assert analysis.clearance(unit, solids(sorter, "drum"), 60) >= 25 and analysis.clearance(below, beams, 60) >= 16  # room for a key beside the heads under the plate
    assert feet and analysis.clearance(below, feet, 60) >= 10
    long = {k: sum((Vector(*b) - Vector(*a)).length for a, b in zip(way, way[1:])) for k, (way, _) in frame_.wire_routes(STAVE).items()}
    assert long["encoder"] + 100 == pytest.approx(480, abs=10) and long["servos"] + 100 <= 1350  # with a little to spare: see the notes of `e_wire`


@pytest.mark.frame
def test_deck_saddles_lead_to_the_wire_slot_clear_of_every_feeder():
    """Four on top of the plate, one after the other from C4 to the slot: beside both feeders, a V2 C1 on the bolts of the cartridge, the laptop
    and its shelf, and off the way of the cartridge as it is lifted."""
    spots, (x, y, _, long) = frame_.DECK_SADDLES, frame_.WIRE_SLOT
    away = [hypot(a - x, b - y) for a, b, _ in spots]
    assert len(spots) == 4 and away == sorted(away, reverse=True) and long / 2 < away[-1] < 140
    for here, there in zip(spots, [*(p[:2] for p in spots[1:]), (x, y)]):  # each arch lies along the way: a zip tie crosses the wires
        assert abs((degrees(atan2(here[1] - there[1], here[0] - there[0])) - here[2])) <= 20
    r = analysis.c1_on_the_bolts(STAVE)
    (cx, cy), base = r["centre_x_y_mm"], CFG.feeder_plate_top
    legs = [cyl(9, base, base + 240, cx + 100 * cos(radians(q)), cy + 100 * sin(radians(q))) for q in r["v2_legs_at_deg"]]
    spare = [part(s, "C1_fallback", "feeder") for s in (cyl(120, base + 240, base + 505, cx, cy), *legs)]
    for name in PRESETS:
        sorter = build_sorter(PRESETS[name])
        unit = [s for s in leaves(child(sub(sorter, "frame"), "cable_saddles")) if s.bounding_box().max.Z > base + 1]
        assert Counter(s.kind for s in unit) == {"cable_tie_saddle": 4, "m3_cap_16": 4, "m3_nut": 4, "m3_washer": 4}
        frame = [s for c in sub(sorter, "frame").children if c.label != "cable_saddles" for s in leaves(c)]
        around = [*solids(sorter, "feeder"), *(s for s in solids(sorter, "electronics") if s.kind.startswith("laptop")), *spare]
        assert {"C2_stator", "C3_stator", "C4_stator", "laptop_shelf", "laptop_ref_base"} <= {s.kind for s in around}
        assert analysis.interferences(unit, [*around, *solids(sorter, "drum", "shaft_and_drive", "chute")]) == []
        assert analysis.clearance(unit, around, 20) >= 10, name
        assert analysis.interferences(unit, frame) == []
        ways = [(Vector(*a[:2], base + 12), Vector(*b[:2], base + 12)) for a, b in zip(spots, [*spots[1:], (x, y)])]
        bundle = [part(Plane(a, z_dir=b - a) * cyl(4, 0, (b - a).length), "bundle", "rubber") for a, b in ways]  # nothing stands in between
        assert analysis.interferences(bundle, around) == [], name
        lifted = [s for s in solids(sorter, "feeder") if s.kind.startswith("cartridge")]
        assert bool(lifted) == (name == STAVE.feeder)
        for up in (5, 40):  # straight up, so what is below never meets it
            assert analysis.interferences(unit, [s.moved(Location((0, 0, up))) for s in lifted]) == []
        assert not lifted or min(s.bounding_box().min.Z for s in lifted) > base + 7


@pytest.mark.frame
def test_servo_converter_stays_beside_the_chute_post():
    parts = list(leaves(child(sub(build_sorter(CFG), "electronics"), "servo_buck")))
    wood = [s.bounding_box() for s in parts if s.mat == "ply" or s.kind.startswith("buck")]
    assert max(b.max.X for b in wood) <= 328 + 1e-6 and min(b.min.X for b in wood) >= CFG.chute_x + CFG.chute_outer / 2 + 3 - 1e-6
    board = by_label_in(parts, "buck_servo_6v_pcb").bounding_box()
    assert board.min.Z >= 470 and board.max.Z <= 540
    assert analysis.clearance(parts, solids(build_sorter(CFG), "chute"), 20) >= 3 - 1e-6


@pytest.mark.frame
@pytest.mark.release
def test_every_part_is_fastened(variant):
    """A bolt or a nut touches every part, or runs through it with the play of its hole, unless the
    part is listed above. The V2 channels are envelopes and are left out."""
    sorter = build_sorter(PRESETS[variant])
    free = tuple(n for names in HELD_OTHERWISE.values() for n in names)
    parts = [s for s in leaves(sorter) if not re.match(r"C\d_", s.kind)]
    screws = [s for s in parts if STOCK_CODE.fullmatch(s.kind) or s.kind == "t_slot_screw"]
    boxes, close = [(s, s.bounding_box()) for s in screws], neighbours()
    assert len(screws) > 200

    def fastened(part):
        b = part.bounding_box()
        return any(all(getattr(b.min, k) - 0.4 <= getattr(c.max, k) and getattr(c.min, k) - 0.4 <= getattr(b.max, k)
                       for k in "XYZ") and close(part, s, 0.3) for s, c in boxes)

    loose = [s.label for s in parts if s not in screws and not s.kind.startswith(free) and not fastened(s)]
    assert loose == []


@pytest.mark.frame
@pytest.mark.release
def test_corner_brackets_and_boards_are_screwed_to_the_profiles():
    frame = sub(build_sorter(CFG), "frame")
    brackets = list(leaves(child(frame, "aluminum_frame", "corner_brackets")))
    screws = list(leaves(child(frame, "aluminum_frame", "corner_screws")))
    profiles = [s for s in leaves(frame) if any(c.startswith("2020_") for c in s.stock)]
    assert (len(brackets), len(screws), len(profiles)) == (32, 64, 16)
    for b in brackets:
        assert sum(_close(p, b, 1e-6) for p in profiles) == 2  # flat on both legs
        assert sum(_close(s, b, 0.3) for s in screws) == 2
    # each profile of the frame is held by brackets at both ends; the corner posts by four
    held = Counter(p.label for p in profiles for b in brackets if _close(p, b, 1e-6))
    assert len(held) == 16 and min(held.values()) >= 2
    boards = {n: by_label(frame, n) for n in ("base_board", "feeder_plate")}
    panel = [s for s in leaves(child(frame, "plywood_panels", "panel_screws")) if s.kind == "t_slot_screw"]
    assert [sum(_close(s, b, 0.3) for s in panel) for b in boards.values()] == [4, 8]


@pytest.mark.chute
@pytest.mark.parametrize("level", LEVELS)
def test_flap_turns_on_two_stub_pivots_pushed_in_from_outside(level):
    """A D-shaft of 40 mm on the side of the servo and a dowel pin of 20 mm with a collar on the other, both as sold."""
    chute = posed_chute(level)
    flap = child(chute, f"flap_{level}")
    panel, shaft, pin, crank, collar = (by_label(flap, k) for k in ("flap_panel", "pivot_shaft", "pivot_pin", "crank_arm_lever", "rod_collar_ring"))
    assert not [s.label for s in leaves(flap) if re.match(r"m3_(csk|nut|washer)", s.kind)]  # no jaws: nothing to screw inside
    for solid, length, flats in ((shaft, 40, 1), (pin, 20, 0)):
        assert solid.bounding_box().size.Y == pytest.approx(length)
        assert Counter(f.geom_type for f in solid.faces()) == {GeomType.CYLINDER: 1, GeomType.PLANE: 2 + flats}
        assert solid.volume == pytest.approx(solid.faces().sort_by(Axis.Y)[0].area * length)  # one section from end to end
    s, p, f = (k.bounding_box() for k in (shaft, pin, panel))
    assert f.max.Y - s.min.Y == pytest.approx(20) and p.max.Y - f.min.Y == pytest.approx(10.3)
    inner = CFG.chute_inner / 2
    assert s.max.Y >= crank.bounding_box().max.Y - 1 and p.min.Y <= collar.bounding_box().min.Y  # through crank and collar
    assert analysis.common_volume(panel, shaft) < 1e-3 and analysis.common_volume(panel, pin) < 1e-3
    axis = Axis((hinge(CFG, level)[0], 0, hinge(CFG, level)[1]), (0, 1, 0))
    assert all(analysis.common_volume(panel, shaft.rotate(axis, turn)) > 0.1 for turn in (-15, 15)), "the shaft slips in the flap"
    # one grub screw bites square on the flat, the other on the pin
    grubs = [g for g in leaves(flap) if g.kind in ("crank_arm_screw", "rod_collar_screw")]
    flat = max(shaft.faces().filter_by(GeomType.PLANE), key=lambda k: k.area)
    assert len(grubs) == 2 and grubs[0].distance_to(flat) < 1e-6
    assert abs(grubs[0].faces().filter_by(GeomType.PLANE)[0].normal_at().dot(flat.normal_at())) == pytest.approx(1)
    assert 0 < grubs[1].distance_to(pin) < 0.1
    # the collar stops the pin at the bushing before it bottoms in its socket
    bush = min((b for b in leaves(child(chute, "bushings")) if abs(b.center().Z - axis.position.Z) < 1), key=lambda b: b.center().Y)
    assert 0 < collar.distance_to(bush) < chute_.SOCKET_END

    # the way in, straight along Y from the edge of the flap to beyond servo and collar: only bores, no obstacle
    here, sorter = chute.location.inverse(), build_sorter(CFG)
    around = [k.moved(here * sub(sorter, "chute").location.inverse()) for k in solids(sorter, "frame", "shaft_and_drive")]
    around += [k for k in leaves(chute) if k.kind not in ("pivot_shaft", "pivot_pin", "crank_arm_screw", "rod_collar_screw")]
    for side in (1, -1):
        way = Plane(origin=(axis.position.X, side * (inner - 0.4), axis.position.Z), z_dir=(0, side, 0)) * cyl(1.49, 0, 70)
        way.label = "way in"
        assert analysis.interferences([way], around) == []


@pytest.mark.chute
def test_c4_and_the_plate_clear_the_top_flap():
    """The closed tip stops under the plate by less than the thinnest LEGO plate, and far below C4."""
    sorter = build_sorter(CFG)
    chute, plate = sub(sorter, "chute"), by_label(sorter, "feeder_plate").bounding_box()
    tip = by_label(child(chute, "flap_1"), "flap_panel").moved(chute.location).bounding_box().max.Z
    c4 = min(s.bounding_box().min.Z for s in solids(sorter, "feeder") if s.kind.startswith("C4_"))
    assert CFG.under_plate == plate.min.Z and 1.5 <= plate.min.Z - tip <= 3.1
    assert c4 - tip >= 10
    for name in ("side_left", "side_right", "outer_wall"):  # the walls end flush under the plate and fit the bed
        b = by_label(chute, f"chute_upper_{name}").moved(chute.location).bounding_box()
        assert b.max.Z == pytest.approx(plate.min.Z, abs=1e-6) and b.size.Z <= 400
    # the opening is the bore of the chute and half a millimetre: no ledge
    assert CFG.chute_opening == CFG.chute_inner + 1


@pytest.mark.chute
@pytest.mark.parametrize("level", LEVELS)
def test_visor_shelters_the_bin_and_clears_every_bin(level):
    """Both mouths have it. It stands over the walls of the bins and under the level above, whatever the bins."""
    sorter = build_sorter(CFG)
    chute, base = sub(sorter, "chute"), CFG.level_z(level)
    mouth = [s.moved(chute.location) for s in leaves(child(chute, f"hood_{level}")) if s.label.startswith("hood")]
    visor = by_label_in(mouth, "hood_visor")
    b, (outer, under) = visor.bounding_box(), hood_visor(CFG)
    assert b.min.Z - base - CFG.bin_side_height >= 5 and base + CFG.level_pitch - CFG.ply - b.max.Z >= 20
    assert b.min.X < 95 and under[1] == pytest.approx((95, 140.2)) and 25 <= degrees(atan2(under[0][1] - under[1][1], under[0][0] - under[1][0])) <= 40
    assert min(s.bounding_box().min.X for s in mouth) >= 93
    assert min(s.bounding_box().min.Z for s in mouth if s.label.startswith("hood_cheek")) > base  # cheeks end over the lip, not in a bin
    # no slot for a pin between roof and visor
    assert 0 < visor.distance_to(by_label_in(mouth, "hood_roof")) < 1 and Vertex(*under[0], 0).distance_to(Vertex(*hood_roof(CFG)[1][1], 0)) < 3.2
    assert hood_throat(CFG) >= 55
    for angle in (45, 60, 90):  # every kind of upper bin and the ledge above, over one step of the drum
        for turn in range(0, angle, 15):
            place = Location((0, 0, base), (0, 0, turn))
            bins = [s.moved(place * Location((0, 0, 0), (0, 0, angle * k))) for s in bin_solids(CFG, upper_spec(CFG, angle)) for k in (-1, 0, 1)]
            above = [s.moved(Location((0, 0, CFG.level_pitch)) * place) for s in leaves(hub(CFG))]
            assert analysis.interferences(mouth, bins + above) == [], (angle, turn)


@pytest.mark.chute
def test_servo_wires_are_tied_outside_the_bore():
    """Slots of 5 x 2.5 mm in pairs, with wood round each, on ears behind the outer wall; and two ears on every bracket."""
    face = next(p.sketch for p in chute_.chute_panels(CFG) if p.name == "chute_upper_side_left")
    slots = [w for w in face.inner_wires() if sorted(tuple(w.bounding_box().size)[:2]) == pytest.approx([2.5, 5])]
    assert len(slots) == 6
    assert min(min(_ligament(face, w), w.distance_to(face.outer_wire())) for w in slots) >= 4
    assert min(w.bounding_box().min.X for w in slots) > CFG.chute_x + CFG.chute_outer / 2
    for k in (1, 2):
        bracket = by_label(posed_chute(), f"chute_bracket_{k}")
        holes = [f for f in bracket.faces().filter_by(GeomType.CYLINDER) if f.radius == pytest.approx(2.1)]
        assert len(holes) == 2 and analysis.unsupported(bracket, analysis.PRINT_ORIENTATION["chute_bracket"]) == []


@pytest.mark.frame
def test_fasteners_have_no_helical_threads(variant):
    """House rule: smooth cylinders, cones and hexagonal prisms only."""
    found = [s for s in leaves(build_sorter(PRESETS[variant]))
             if any(not code.startswith("2020_") for code in s.stock)]
    assert len(found) > 200
    smooth = {GeomType.PLANE, GeomType.CYLINDER, GeomType.CONE}
    for s in found:
        assert {f.geom_type for f in s.faces()} <= smooth and len(s.faces()) <= 30, s.label


@pytest.mark.frame
def test_no_heat_set_inserts(variant):
    """Every thread is a nut, a T-nut, a tapped metal part or plastic: nothing is melted in."""
    names = [s.label for s in leaves(build_sorter(PRESETS[variant]))]
    assert not [n for n in names if re.search("insert|heat_set|spring_pin", n)]
    housing = [n for n in names if n.startswith("m3_nut")]
    assert len(housing) >= 55
    source = "".join(p.read_text(encoding="utf-8") for p in files("tinysorter_cad").iterdir()
                     if p.name.endswith(".py"))
    assert "heat_set" not in source


# Thin walls, fits and washers --------------------------------------------------

@pytest.mark.drum
def test_belt_runs_in_the_open():
    """At least 2.5 mm over the foot of the wheel and 1.5 mm under the ribs, in the middle of the pulley."""
    sorter = build_sorter(CFG)
    belt, wheel, pulley = (by_label(sorter, n) for n in ("gt2_belt", "drive_wheel_188t", "pulley_20t"))
    b, low = belt.bounding_box(), wheel.bounding_box().min.Z
    ribs = min(s.bounding_box().min.Z for s in solids(sorter, "drum") if s.label.startswith("deck_rib"))
    pitch = CFG.wheel_teeth / pi

    def spans(r, turn=20):  # where a line parallel to the axis runs in the wheel
        x, y = r * cos(radians(turn)), r * sin(radians(turn))
        return sorted(v.Z for v in (Edge.make_line((x, y, low - 5), (x, y, ribs + 5)) & wheel).vertices())

    foot, top, rim_low, rim_top = (*spans(pitch + 1.5)[:2], *spans(pitch + 1.6)[-2:])
    assert foot == pytest.approx(low, abs=0.7) and b.min.Z - top >= 2.5 and ribs - b.max.Z >= 1.5
    assert rim_top - rim_low >= 1.5 and rim_low > b.max.Z  # the rim of the upper flange, which was 0.55 mm
    grooves = max((f for f in pulley.faces().filter_by(GeomType.CYLINDER) if f.radius == pytest.approx(CFG.pulley_teeth / pi)),
                  key=lambda f: f.area).bounding_box()
    assert (grooves.min.Z + grooves.max.Z) / 2 == pytest.approx((b.min.Z + b.max.Z) / 2, abs=0.01) and grooves.size.Z > 10


def _ligament(face, wire) -> float:
    """From one hole of a sketch to everything else that is cut."""
    others = [w for w in face.wires() if (w.bounding_box().center() - wire.bounding_box().center()).length > 1e-6 or abs(w.length - wire.length) > 1e-6]
    return min(wire.distance_to(w) for w in others)


@pytest.mark.chute
def test_thin_bridges_are_gone():
    side = next(p.sketch for p in bin_panels(CFG, bottom_spec(CFG)) if p.name.startswith("side"))
    assert min(_ligament(side, w) for w in side.inner_wires()) >= 3.0  # was 1.81
    panels = {p.name: p.sketch for p in chute_.chute_panels(CFG)}
    for name in ("chute_upper_side_left", "chute_upper_side_right"):
        face = panels[name]
        seats = [w for w in face.inner_wires() if w.length == pytest.approx(pi * 7.1, abs=0.01)]
        assert len(seats) == CFG.upper_levels and min(_ligament(face, w) for w in seats) >= 3.5  # was 2.60
    # the pivots of the flap: print all round either socket
    flap = by_label(child(posed_chute(), "flap_2"), "flap_panel")
    x, z = hinge(CFG, 2)
    for y in (-40, 30, 40):
        rays = [Edge.make_line((x, y, z), (x + 9 * cos(radians(q)), y, z + 9 * sin(radians(q)))) & flap for q in range(0, 360, 30)]
        assert min(r.length for r in rays) >= 1.4, y
    post = by_label(posed_chute(), "servo_standoff_1")
    assert analysis.min_wall(post, 2)[0] >= 2.5


def _axis_span(solid, axis) -> tuple[float, float]:
    along = [v.center().dot(axis) for v in solid.vertices()]
    return min(along), max(along)


def _hex_axis(nut_):
    """The way through a nut: square to the two faces with the bore in them."""
    return next(f for f in nut_.faces().filter_by(GeomType.PLANE) if f.inner_wires()).normal_at()


def _hardware(variant):
    """The parts whose screws are checked, and a search for what lies within `limit` of one of them."""
    parts = [s for s in leaves(build_sorter(PRESETS[variant])) if not re.match(r"C\d_", s.kind)]
    boxed, close, turned = [(s, s.bounding_box(optimal=False)) for s in parts], neighbours(), {}

    def upright(solid, others):
        """The same solids turned so that the axis of a tilted fastener is z: only then do boxes rule out most faces."""
        axis = max(solid.faces().filter_by(GeomType.PLANE), key=lambda f: f.area).normal_at()
        if max(abs(c) for c in axis) > 1 - 1e-6:
            return solid, others
        key = tuple(round(c, 4) for c in axis)
        place, moved = turned.setdefault(key, (Plane((0, 0, 0), z_dir=axis).location.inverse(), {}))
        for s in (solid, *others):
            if id(s) not in moved:
                moved[id(s)] = s.moved(place)
        return moved[id(solid)], [moved[id(s)] for s in others]

    def near(solid, among, limit):
        b = solid.bounding_box(optimal=False)
        found = [s for s, c in boxed if s is not solid and among(s) and all(
            getattr(b.min, k) - limit <= getattr(c.max, k) and getattr(c.min, k) - limit <= getattr(b.max, k) for k in "XYZ")]
        own, others = upright(solid, found)
        return [s for s, o in zip(found, others) if close(own, o, limit)]

    return parts, near


def is_screw(s):
    return bool(re.fullmatch(r"m[358]_(cap|csk|button|grub)_\d+", s.kind))


def is_soft(s):
    return s.mat in ("ply", "ply_front", "chute", "board", "print", "print_flap")


@pytest.mark.frame
@pytest.mark.slow
def test_every_nut_is_full_of_thread(variant):
    """Each nut is on its screw over its whole height."""
    parts, near = _hardware(variant)
    nuts = [s for s in parts if re.fullmatch(r"m[358]_(nut|locknut)", s.kind)]
    assert len(nuts) > 45
    for n in nuts:
        axis, on = _hex_axis(n), near(n, is_screw, 0.05)
        low, high = _axis_span(n, axis)
        assert any(a - 1e-3 <= low and high <= b + 1e-3 for a, b in (_axis_span(s, axis) for s in on)), (n.label, n.center())


@pytest.mark.frame
@pytest.mark.release
def test_every_washer_is_used(variant):
    """Each washer lies between a head, a nut or the shim of an axle and wood or print, and no head or free nut of a
    through bolt bears on wood or print without one."""
    parts, near = _hardware(variant)
    washers = [s for s in parts if re.fullmatch(r"m[358]_(washer|penny)", s.kind)]
    assert len(washers) >= 45
    for w in washers:
        touching = near(w, lambda s: True, 1e-3)
        soft = [s for s in touching if is_soft(s)]
        shim = any(s.kind == "axle_shim" for s in touching)
        bears = soft or shim or any(s.kind in ("servo", "index_sensor", "aluminium", "cable_tie_saddle", "fan_4010_24v_case") or s.mat.startswith("pcb") or s.kind.startswith(("servo_", "index", "corner")) for s in touching)
        if not soft and any(s.kind == w.kind and any(map(is_soft, near(s, is_soft, 1e-3))) for s in touching):  # the upper one of two under one head
            bears = True
        if any(s.kind == w.kind and any(k.kind == "t_slot_screw" for k in near(s, lambda k: True, 1e-3)) for s in touching):  # and the lower
            touching.append(next(s for s in parts if s.kind == "t_slot_screw"))
        pressed = any(is_screw(s) or "nut" in s.kind or s.kind == "t_slot_screw" for s in touching) or (soft and shim)  # board, washer, shim, bearing
        assert bears and pressed, (w.label, w.center())
    # the other way round: a socket head never sits on wood or print, and neither does a nut that is not held in a pocket
    for s in parts:
        if re.fullmatch(r"m[358]_cap_\d+", s.kind):
            assert not [p.label for p in near(s, is_soft, 1e-4)], (s.label, s.center())
        elif re.fullmatch(r"m[358]_nut", s.kind):
            for p in near(s, is_soft, 1e-4):  # it may only touch what stops it turning
                turned = s.rotate(Axis(s.center(), _hex_axis(s)), 30)
                assert analysis.common_volume(turned, p) > 0.05, (s.label, p.label, s.center())


def _fastener_rows(variant):
    return {r["id"]: r["qty"] for r in _bom(variant)["rows"] if r["category"] == bom.FASTENERS}


@pytest.mark.bom
def test_few_kinds_of_fasteners(variant):
    """Every row of the category counts, brackets, standoffs and saddles too."""
    rows = _fastener_rows(variant)
    assert len(rows) <= 32 and not [k for k in rows if k.startswith("m2_")]
    assert [k for k in rows if k.startswith("m8_cap")] == (["m8_cap_40"] if variant == STAVE.feeder else [])
    assert [k for k in rows if "grub" in k] == ["m3_grub_8"]
    gone = {"m5_csk_10", "m5_csk_14", "m5_cap_16", "m5_cap_20", "m3_csk_8", "m3_csk_25", "m3_csk_30", "m3_grub_3", "m3_grub_12", "m3_cap_8", "m8_cap_30", "m8_cap_35"}
    assert not gone & set(rows)


@pytest.mark.frame
def test_countersinks_only_where_something_slides_or_rests():
    """None in the boards of covers and cradle, nor in the plate behind them. Every T-slot screw ends clear of the floor of its slot, with
    3 mm or more of its thread in the T-nut, so a stock length that is too long or too short cannot come in with a later change."""
    for name in REAL:
        cfg = STAVE.with_(electronics=name)
        for kit in (*electronics_.covers(cfg).values(), electronics_.psu_cradle(cfg)):
            names = {b.name for b in kit.boards}
            if "laptop_shelf" not in names:  # the laptop rests on that one
                assert not any(b.sinks for b in (*kit.boards, *([kit.plate] if hasattr(kit, "plate") else []))), names
                assert not [s.kind for some in kit.screws.values() for s in some if "csk" in s.kind]
    frame = sub(build_sorter(STAVE), "frame")
    screws = list(leaves(child(frame, "plywood_panels", "panel_screws")))
    assert Counter(s.stock[0] for s in screws) == {"m5_button_12": 4, "m5_button_16": 8, "m5_washer": 20}
    beams = {"base": STAVE.feet + STAVE.ext / 2, "top": STAVE.under_plate - STAVE.ext / 2}
    for s in screws:
        if s.kind == "t_slot_screw":
            axis = beams["top" if s.center().Z > 300 else "base"]
            tip = s.bounding_box().max.Z - (2.75 + int(s.stock[0].split("_")[-1])) - axis
            assert 4.3 + 0.5 <= tip <= 8.0 - 2.5, s.stock


@pytest.mark.frame
def test_master_switch_beside_the_panel_port():
    """A KCD1 in its cutout of 19.2 x 13 mm: 6.25 mm of wood or more to every other cut, and air behind it with every choice."""
    wires = frame_.electronics_plate_sketch().wires()
    own = min(wires, key=lambda w: (w.bounding_box().center() - Vector(*electronics_.SWITCH)).length)
    assert tuple(own.bounding_box().size)[:2] == pytest.approx((19.2, 13)) and min(own.distance_to(w) for w in wires if w is not own) >= 6.25
    assert hypot(*(a - b for a, b in zip(electronics_.SWITCH, electronics_.PORT))) < 45
    for name in REAL:
        cfg = CFG.with_(electronics=name)
        parts = list(leaves(electronics_.build_electronics(cfg)))
        switch = [s for s in parts if s.kind.startswith("power_switch")]
        rest = [s for s in parts if s not in switch]
        assert len(switch) == 5 and analysis.interferences(switch, [*rest, *solids(build_sorter(CFG), "frame")]) == []
        assert analysis.clearance(switch, rest, 20) >= 10, name
    lead = next(s for s in switch if s.kind.endswith("rocker")).bounding_box()
    assert lead.min.X < -CFG.frame_half + CFG.ext / 2 - 3  # proud of the outer face, under the hand


@pytest.mark.bom
def test_notes_keep_a_beginner_out_of_trouble():
    rows = {r["id"]: r for r in _bom(STAVE.feeder)["rows"]}
    assert rows["e_wago_24v"]["qty"] >= 4 and rows["e_switch_fuse"]["qty"] == 1 and "2 A" in rows["e_switch_fuse"]["name"]
    assert (rows["e_switch_fuse"]["total_eur"], rows["e_usb"]["total_eur"], rows["e_wire"]["total_eur"]) == (4, 11, 14)
    for key, words in {"v2_leds": "PWM|HE0|Never", "e_wago_24v": "8 free ports|Never the LED", "e_usb": "MJPEG|YUYV|5 V input", "e_usb_panel": "USB-B|180°",
                       "e_wire": "ferrules|JST-XH|Dupont|30–50 cm|middle wires|18 AWG USB-C|3.3 V|10 kΩ", "e_board": "custom firmware|before"}.items():
        assert all(w in rows[key]["note"] for w in words.split("|")), key
    assert "PCA9685" in bom.UNITS["e_skr_pico"][2] and "RP2040" in bom.UNITS["e_skr_pico"][2]


@pytest.mark.frame
def test_a_screw_that_is_too_short_stops_the_build():
    with pytest.raises(ValueError, match="too short"):
        bolted((0, 0, 0), (0, 0, 1), 12, grip=9)
    assert len(bolted((0, 0, 0), (0, 0, 1), 16, grip=9)) == 4


# Bill of materials -------------------------------------------------------

@once
def _bom(name):
    return bom.variant_bom(bom.CONFIGS[name])


@lru_cache(maxsize=None)
def _visuals(name):
    rows, sorter = _bom(name)["rows"], build_sorter(PRESETS[name])  # in this order: a new pose takes the parts of the old
    return thumbs.visuals(PRESETS[name], sorter, rows, bom.row_ids(PRESETS[name], sorter))


@pytest.mark.bom
@pytest.mark.slow
def test_bom_matches_cad_parts_and_fasteners(variant):
    """Counted again here on the solids, in another way than `bom.py` does it."""
    parts = list(leaves(build_sorter(PRESETS[variant])))
    rows = {r["id"]: r for r in _bom(variant)["rows"]}
    assert len(rows) == len(_bom(variant)["rows"]), "two rows share an id"

    def quantities(category):
        return {k: r["qty"] for k, r in rows.items() if r["category"] == category}

    # fasteners by label; a T-slot screw brings its T-nut
    names = Counter(re.sub(r"(m\d_(?:nut|locknut|washer|penny|[a-z]+_\d+)|t_slot_screw|corner_bracket)(_\d+)?$", r"\1", s.label)
                    for s in parts)
    slot = names["t_slot_screw"]
    listed = quantities(bom.FASTENERS)
    assert listed.pop("corner_bracket") == names["corner_bracket"] == 32
    assert listed.pop("m5_tnut") == slot
    assert listed.pop("pcb_standoff") == sum(s.kind == "pcb_standoff" for s in parts) == 8
    in_slots = Counter(s.stock[0] for s in parts if s.kind == "t_slot_screw")
    assert sum(in_slots.values()) == slot
    plain = Counter({k: n for k, n in names.items() if re.match(r"m\d_", k)})
    assert listed == dict(plain + in_slots) | {"cable_tie_saddle": 8}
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

    # electronics by their boards and cases, and three cameras; the laptop is nobody's row
    units = {"e_board": 1, "e_tmc2209": sum(s.kind.endswith("nema17") for s in parts), "e_pca9685": 1, "e_psu": 1, "e_buck": 1, "e_buck_servo": 1, "e_fan": 1, "e_usb": 1, "e_usb_panel": 1, "e_switch_fuse": 1}
    assert listed["cable_tie_saddle"] == sum(s.kind == "cable_tie_saddle" for s in parts) == 8
    assert quantities(bom.ELECTRONICS) == units | {"e_mains": 1, "e_din4_adapter": 1, "e_wago_24v": 4, "e_wire": 1, "e_guard": 1} and rows["v2_camera"]["qty"] == 3
    assert units["e_tmc2209"] == 5 and "laptop_ref" not in json.dumps(_bom(variant))

    # sheets cut times parts on a sheet gives every plywood part, with whole sheets only
    sheets, cut = laser_sheets(PRESETS[variant]), quantities(bom.LASER)
    assert set(cut) == set(sheets)
    loose = {"table_sieve", *drill_template(STAVE), *assembly_gauges(CFG), *COUPONS}
    tools = Counter(f.label for faces in sheets.values() for f in faces if f.label in loose)
    assert tools == {k: 1 + (k in ("drill_template_key_x", "calibration_strip", "calibration_tab")) for k in tools} and len(tools) == (11 if variant == "c1_c4" else 12)
    supply = sum(cut[n] * len(f) for n, f in sheets.items()) - tools.total()
    wood = [s for s in parts if s.mat in ("ply", "ply_front", "chute", "board")]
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
    assert sum(m["feeder_beds"].values()) == len(feeder_sheets(PRESETS[variant])) == len(sheets) - 17
    assert m["feeder_print_g"] == pytest.approx(0 if variant == "c1_c4" else 18, abs=1)
    assert m["machine_print_g"] == 777 and m["feeder_print_h"] == pytest.approx(m["feeder_print_g"] / 14, abs=0.1)
    assert m["v2_print_g"] == (3300 if variant == "c1_c4" else 1550)
    assert m["over_235mm"] == ({"V2 stator": 4, "V2 layout guide": 3, "V2 bulk cap": 1} if variant == "c1_c4"
                               else {"V2 stator": 3})


@pytest.mark.bom
def test_bom_totals_and_unknown_parts(monkeypatch):
    v = _bom(STAVE.feeder)
    assert v["totals"]["eur"] == pytest.approx(sum(r["qty"] * r["unit_eur"] for r in v["rows"]), abs=0.5)
    assert v["totals"]["eur"] == pytest.approx(sum(v["totals"]["eur_by_category"].values()), abs=0.01)
    # positive control: a part that nobody has classified stops the build
    monkeypatch.delitem(bom.BOUGHT, "gt2_belt")
    with pytest.raises(ValueError, match="gt2_belt"):
        bom.variant_bom(STAVE)


@pytest.mark.bom
def test_order_quantities_are_commercial_packs(variant):
    """Used stays the exact count; Order is a fifth more or better, in packs that shops sell."""
    assert [bom.order_quantity(n) for n in (1, 4, 5, 8, 9, 16, 17, 20, 21, 41, 42, 83, 84, 126)] == [
        5, 5, 10, 10, 20, 20, 25, 25, 50, 50, 100, 100, 150, 200]
    v = _bom(variant)
    small = [r for r in v["rows"] if r["category"] == bom.FASTENERS or r["id"] in ("flanged_bushing", "bearing_608", "axle_shim")]
    assert {"pcb_standoff", "cable_tie_saddle", "m3_washer", "m5_washer", "m3_penny", "m5_tnut", "corner_bracket", "flanged_bushing"} <= {r["id"] for r in small}
    for row in v["rows"]:
        if row in small:
            assert row["order"] >= 1.2 * row["qty"] and (row["order"] in (5, 10, 20, 25, 50, 100) or row["order"] % 50 == 0), row["id"]
        else:
            assert row["order"] == row["qty"], row["id"]
        assert row["order_eur"] == pytest.approx(row["order"] * row["unit_eur"], abs=0.01)
    t = v["totals"]
    assert t["small_hardware"] == {"used": sum(r["qty"] for r in small), "order": sum(r["order"] for r in small)}
    assert t["order_eur"] == pytest.approx(sum(r["order_eur"] for r in v["rows"]), abs=0.02) and t["order_eur"] > t["eur"]
    page = files("tinysorter_cad").joinpath("bom.html").read_text(encoding="utf-8")
    assert '<th class="num">Used</th><th class="num">Order</th>' in page and '"Used", "Order", "Unit"' in page  # table and CSV
    assert 'id="order"' in page and 'id="hardware"' in page


@pytest.mark.bom
@pytest.mark.release
def test_comparison_prices_only_what_the_feeders_do_not_share():
    boms = {name: _bom(name) for name in PRESETS}
    one, other = (next(c for c in bom.comparison(boms) if c["id"] == n) for n in ("c1_c4", STAVE.feeder))
    assert one["feeder_eur"] - other["feeder_eur"] == pytest.approx(one["total_eur"] - other["total_eur"], abs=0.02)
    assert 20 < one["feeder_eur"] < 60 and 20 < other["feeder_eur"] < 60
    rows = {r["id"]: r for r in _bom(STAVE.feeder)["rows"]}
    own = sum(rows[k]["total_eur"] for k in ("roller_nema17", "feeder_subplate_6mm", "feeder_stands_6mm"))
    assert own < other["feeder_eur"] and all("chlorine" not in r["note"] for r in rows.values())  # nothing but birch
    assert rows["table_sieve_3mm"]["qty"] == rows["drill_template_3mm"]["qty"] == 1 and "a tool" in rows["drill_template_3mm"]["note"]
    assert set(bom.VERDICTS) == set(bom.TITLES) == set(FEEDER_NAMES) == set(PRESETS)
    assert all(len(v) == 4 and all(v) for v in bom.VERDICTS.values())


@pytest.mark.bom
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
    assert k["adult_prototype_eur"] < k["further_eur"] < k["pack_eur"] < k["per_piece_eur"] - 60
    for kept in ("e_guard", "e_psu", "e_pca9685", "v2_c2", "v2_c3", "v2_c4"):
        assert kept in rows and kept not in replaced
    adult = [c for c in k["further"] if c["adult_only"]]
    assert len(adult) == 1 and any("NEVER" in c["note"] and "classroom" in c["note"] for c in adult)
    # safety: nobody saves on the certified external supply, by a pack, by a cut or by a cheaper row
    psu_cuts = [c for c in k["further"] if re.search(r"power supply|psu|24 V", c["name"], re.I)]
    assert len(psu_cuts) == 0 and rows["e_psu"]["name"] == "Certified 24 V 120 W external power supply" and rows["e_psu"]["qty"] == 1
    # the five NEMA 17 of the machine come in one pack, and no other motor is left to buy or to cut
    motors = next(line for line in k["lines"] if "NEMA 17" in line["name"])
    assert motors["eur"] == 20 and motors["used"] and sum(rows[i]["qty"] for i in motors["rows"]) == 5
    assert set(motors["rows"]) == {"v2_nema17", "roller_nema17", "drum_nema17"}
    assert "NEMA 23" not in json.dumps(v)


@pytest.mark.bom
def test_consumables_name_all_that_is_tied_or_glued(variant):
    v = _bom(variant)
    rows = {r["id"]: r for r in v["rows"] if r["category"] == bom.CONSUMABLES}
    assert {k: r["unit_eur"] for k, r in rows.items()} == {
        "c_tape": 1.5, "c_glue": 3.0, "c_ties": 2.0, "c_threadlocker": 3.0, "c_cyanoacrylate": 2.0}
    assert not re.search("converter|controller", rows["c_glue"]["note"]) and "None for the covers" in rows["c_glue"]["note"]
    bought = {r["id"]: r for r in v["rows"]}
    assert "90° right-angle IEC C13" in bought["e_mains"]["name"] and "DIN 4-pin" in bought["e_din4_adapter"]["name"] and "221-415" in bought["e_wago_24v"]["name"]
    assert (bought["e_din4_adapter"]["total_eur"], bought["e_wago_24v"]["qty"], bought["e_wago_24v"]["total_eur"]) == (3, 4, 4)
    assert rows["c_ties"]["name"] == "Nylon zip ties 2.5 × 100 mm (pack of 100)" and "243" in rows["c_threadlocker"]["name"]
    assert "magnet_cap" in rows["c_cyanoacrylate"]["note"] and "corner plates" not in rows["c_glue"]["note"]
    tapped = next(c for c in v["packs"]["further"] if "tapped" in c["name"])
    assert tapped["name"].startswith("Optional advanced") and "M5 tap" in tapped["note"]


@pytest.mark.bom
def test_pictures_of_caster_and_locknut():
    """The caster is shown whole, once, and an M5 locknut larger than one of M3."""
    casters = [p for p in pieces(sub(build_sorter(STAVE), "frame")) if p.kind == "caster"]
    row = next(r for r in _bom(STAVE.feeder)["rows"] if r["id"] == "caster")
    picture, _ = thumbs.part_picture(STAVE, row, casters, [])
    (frame, wheel), qty = casters[0].solids, row["qty"]
    assert len(casters) == qty == 4 and [s.kind for s in (frame, wheel)] == ["caster_frame", "caster_wheel"]
    assert picture == thumbs.picture([frame, wheel], thumbs.View(thumbs.PART_TILT)) and frame.distance_to(wheel) < 1
    assert picture != thumbs.picture([frame], thumbs.View(thumbs.PART_TILT))
    three, five = (thumbs._fastener(f"m{d}_locknut").bounding_box().size for d in (3, 5))
    assert five.X == pytest.approx(three.X * 8 / 5.5) and five.Z == 5


@pytest.mark.bom
@pytest.mark.release
def test_every_row_has_both_pictures(variant):
    """A part and its place for each row, and as many solids marked as the row counts."""
    rows, machine = _bom(variant)["rows"], _visuals(variant)
    sheets, seen = laser_sheets(PRESETS[variant]), machine["rows"]
    assert set(seen) == {r["id"] for r in rows}
    for r in rows:
        v = seen[r["id"]]
        assert v["part"].count("<path") and "<path" in v["where"], r["id"]
        assert not re.search(r"nan|inf|https?:|xmlns", v["part"] + v["where"]), r["id"]
        if r["category"] == bom.CONSUMABLES or r["id"] in ("e_mains", "e_din4_adapter", "e_wago_24v", "e_wire", "e_guard", "v2_bearings"):
            assert v["count"] == 0 and v["remarks"] == ["not in 3D CAD", "approx. zone (not modeled)"], r["id"]
        elif r["category"] == bom.LASER:
            assert "#b3261e" in v["part"] and not v["remarks"][0], r["id"]  # its cutting layout
            tools = {"table_sieve_3mm": 1, "drill_template_3mm": 5, "hub_assembly_gauge_3mm": 4, "calibration_3mm": 2, "calibration_6mm": 3}.get(r["id"], 0)
            assert v["count"] == r["qty"] * len(sheets[r["id"]]) - tools and bool(v["remarks"][1]) == bool(tools), r["id"]
        elif not re.fullmatch(r"v2_c\d", r["id"]):  # one leaf a piece, whatever is inside a module
            assert v["count"] == r["qty"] and v["remarks"] == ["", ""], r["id"]
        else:
            assert v["count"] > 1, r["id"]
    electronic = [r["id"] for r in rows if r["id"].startswith("e_") and seen[r["id"]]["count"]] + ["v2_camera", "pcb_standoff"]
    assert len(electronic) == 12 and not set(electronic) & set(thumbs.ICONS) and all(not any(seen[k]["remarks"]) for k in electronic)
    # what is a few pixels large has a dot for every piece, and a lone one has rings
    assert seen["encoder_magnet"]["where"].count("ring") == 2 and "dot" in seen["encoder_magnet"]["where"]
    assert "dot" in seen["m3_nut"]["where"] and "dot" not in seen["feeder_plate"]["where"]


@pytest.mark.bom
@pytest.mark.release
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


@pytest.mark.bom
def test_near_parts_are_painted_over_far_ones():
    view = thumbs.View(30)
    plate, block = box(0, 100, 0, 100, 0, 2), box(20, 40, 20, 40, 10, 60)
    items, over = thumbs.paint_order(thumbs.facets([part(block, "block", "ply"), part(plate, "plate", "steel")], view, lambda m, _: m))
    assert ("steel", "ply") in {(items[a].colour, items[b].colour) for a, b in over} and all(a < b for a, b in over)
    hidden = thumbs.facets([part(box(0, 9, 0, 9, 0, 9), "in", "steel"), part(box(-9, 99, -9, 99, -9, 99), "out", "ply")], view, lambda m, _: m)
    assert {f.colour for f in thumbs.paint_order(hidden)[0]} == {"ply"}


@pytest.mark.export
@pytest.mark.release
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


@pytest.mark.bom
def test_bom_files_have_no_external_resources(tmp_path, monkeypatch):
    """The files as they are written, with one machine in place of all and without pictures: the release tests below
    have both."""
    monkeypatch.setattr(bom, "media", lambda machines: {"pictures": [], "rows": {n: {} for n in machines}, "ghosts": {}})
    for path in bom.write_bom({name: (_bom(STAVE.feeder), None) for name in bom.CONFIGS}, tmp_path):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"src=|@import|fetch\(|XMLHttp|import\(|url\(", text), path.name
        urls = set(re.findall(r"https?://[^\s\"'<>]+", text))
        assert urls == (set() if path.name == "bom.json" else {REPO_URL}), path.name
        assert path.name == "bom.json" or f'<a href="{REPO_URL}">GitHub</a>' in text, path.name


@pytest.mark.bom
@pytest.mark.release
def test_bom_pages_have_no_external_resources(tmp_path, monkeypatch):
    """The three files without their pictures, which take minutes to draw: see the release test below."""
    monkeypatch.setattr(bom, "media", lambda machines: {"pictures": [], "rows": {n: {} for n in machines}, "ghosts": {}})
    pages = {name: (_bom(name), None) for name in PRESETS} | {"3+1": (_bom("c1_c4"), None)}
    written = bom.write_bom(pages, tmp_path)
    assert [p.name for p in written] == ["bom.json", "bom.html", "index.html"]
    listed, page, landing = (p.read_text(encoding="utf-8") for p in written)
    for path, text in zip(written, (listed, page, landing), strict=True):
        assert not re.search(r"src=|@import|fetch\(|XMLHttp|import\(|url\(", text), path.name
        assert "*/null" not in text and "<!--" not in text.replace("<!DOCTYPE", "")
        urls = set(re.findall(r"https?://[^\s\"'<>]+", text))
        assert urls == (set() if path.name == "bom.json" else {REPO_URL}), path.name
    assert all(f'<a href="{REPO_URL}">GitHub</a>' in text for text in (page, landing))
    data = json.loads(listed)
    assert set(data["variants"]) == {c["id"] for c in data["comparison"]} == set(PRESETS) and data["version"] == version("tinysorter-cad")
    assert all(v["packs"]["lines"] for v in data["variants"].values()) and "MEDIA" not in data
    for wanted in ('id="search"', 'id="category"', 'id="csv"', 'id="variants"', "localStorage", "max-width: 640px", 'id="matrix"',
                   "Smart EU pack / kit buying [E]", '<dialog id="zoom"', "viewer.html?variant=${name}&focus=${encodeURIComponent(r.id)}"):
        assert wanted in page, wanted
    assert page.index('id="compare"') < page.index('id="list"'), "the comparison comes first"
    links = set(re.findall(r'href="([^"]+)"', landing))
    assert links == {"viewer.html", "bom.html", "bom.html#compare", "bom.json", REPO_URL,
                     *(f"{n}.dxf" for n in all_laser_sheets())}


@pytest.mark.bom
@pytest.mark.release
def test_bom_page_with_every_picture_is_small_enough_for_a_phone(tmp_path):
    """Every backdrop is there once and equal pictures are shared."""
    pages = {n: (_bom(n), _visuals(n)) for n in PRESETS} | {"3+1": (_bom("c1_c4"), None)}
    listed, page, _ = (p.read_text(encoding="utf-8") for p in bom.write_bom(pages, tmp_path))
    assert len(page.encode()) <= 2.5e6 and "<path" not in listed
    assert set(re.findall(r"https?://[^\s\"'<>]+", page)) == {REPO_URL} and "url(" not in page and "http" not in listed
    media = json.loads(re.search(r"^const MEDIA = (.*);  //", page, re.M)[1])
    assert set(media["ghosts"]) == set(media["rows"]) == set(PRESETS)
    for ghost in media["ghosts"].values():
        assert len(ghost["paths"]) > 200 and page.count(json.dumps(ghost["paths"], separators=(",", ":"))) == 1
    assert len(set(media["pictures"])) == len(media["pictures"]) < sum(map(len, media["rows"].values())) * 2
    assert {i for rows in media["rows"].values() for r in rows.values() for i in r[:2]} == set(range(len(media["pictures"])))


# Configuration -----------------------------------------------------------

@pytest.mark.drum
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


@pytest.mark.drum
@pytest.mark.release
def test_smaller_bottom_ring_still_builds_without_direct_drop():
    small = CFG.with_(bottom_ring_outer_radius=240)
    assert CFG.direct_drop and not small.direct_drop
    sorter = build_sorter(small, open_flap=2)
    assert analysis.interferences(solids(sorter, "drum"), solids(sorter, *STATIONARY)) == []


@pytest.mark.drum
@pytest.mark.release
def test_minimal_hub_without_big_spool():
    parts = list(leaves(hub(CFG)))
    assert all("spool" not in s.label for s in leaves(sub(build_sorter(CFG), "drum")))
    printed = [s for s in parts if s.mat.startswith("print")]
    assert [s.label for s in printed] == ["hub_spacer", "shaft_collar_1", "shaft_collar_2"]
    assert all(s.bounding_box().size.Z <= 14 for s in printed)
    assert analysis.hub_print_mass(CFG) < 0.036
    shaft = by_label(build_sorter(CFG, 0), "shaft_2020").moved(Location((0, 0, -CFG.level_z(2))))
    for i, s in enumerate(parts):  # the screws grip the T-slots, nothing cuts into the shaft
        assert analysis.interferences([s], [*parts[i + 1:], shaft]) == []


def _bottom_ring(cfg=CFG):
    ring = child(sub(build_sorter(cfg), "drum") if cfg == CFG else build_drum(cfg), "bottom_ring")
    fixed = [s for c in ring.children if not c.label.startswith("bin") for s in leaves(c)]
    return fixed, [s for c in ring.children if c.label.startswith("bin") for s in leaves(c)]


@pytest.mark.drum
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


@pytest.mark.drum
@pytest.mark.release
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


@pytest.mark.drum
@pytest.mark.release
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


# Physics -----------------------------------------------------------------

@pytest.mark.drum
def test_mass_properties_against_a_hand_calculation():
    props = analysis.solid_props(Pos(100, 0, 0) * Box(30, 40, 50), 1000)
    assert props.mass == pytest.approx(0.06)
    assert props.inertia_z == pytest.approx(0.06 * ((0.03**2 + 0.04**2) / 12 + 0.1**2))


@pytest.mark.drum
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


@pytest.mark.drum
@pytest.mark.release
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


@pytest.mark.drum
@pytest.mark.release
def test_payload_stays_inside_the_bin():
    for spec in (upper_spec(CFG, 45), upper_spec(CFG, 90), bottom_spec(CFG)):
        heaps = [payload(CFG, spec), *(forward_payload(CFG, spec, f) for f in (0.25, 1.0))]
        for heap in heaps:
            heap.label = "lego"
            assert analysis.interferences([heap], bin_solids(CFG, spec)) == []


@pytest.mark.export
@pytest.mark.release
def test_report(variant):
    r = analysis.report(variant)
    assert r["loading_mouth_height_mm"] == pytest.approx(
        1232 if variant == "c1_c4" else 833, abs=1)
    assert r["hopper_litres"] >= 2.2 and list(r["channel_travel_deg"]) == ["C2", "C3", "C4"]
    assert r["bins"] == 28 and r["feeder_plate_height_mm"] == 727
    assert max(r["bounding_box_no_electronics_mm"][:2]) <= 700  # the frame alone is 688 with its feet
    # the electronics add nothing to that but the shelf of a laptop, 108 mm over the edge of the feeder plate
    assert [a - b for a, b in zip(r["bounding_box_mm"], r["bounding_box_no_electronics_mm"])] == pytest.approx([108, 0, 0], abs=0.2)
    assert r["nema17_margin_loaded"]["180deg_3s"] >= 2 and r["nema17_margin_loaded_3plus1"]["180deg_3s"] >= 2
    pull = r["belt_180deg_3s"]
    assert pull["margin"] >= 3 and pull["tension_at_motor_limit_n"] == pytest.approx(31.4, abs=0.1) and pull["rated_n"] == 43.7
    assert r["belt_fit"]["motor_shift_for_stock_belt_mm"]["960-2GT-10"] == 1.63
    assert min(r["min_wall_mm"][n] for n in ("motor_bracket", "tensioner_slide")) >= 4.0
    assert r["drum_mass_loaded_kg"] < 22.7  # 1 % of what the 51107 is rated for, 20 kN
    for case in ("tipping_empty", "tipping_worst_single_column"):
        assert r[case]["edge_margin_mm"] > 100
    assert r["all_new_printed_parts_fit_220mm"]
    if variant != "c1_c4":
        drive = r["feeder_drive"]
        assert drive["nema17_margin"] >= 2.5 and drive["teeth_hold_down_margin"] >= 4 and "dust" in drive["slip_margin"]
        assert drive["contact_ratio"] >= 1.45 and drive["pinion_tip_mm"] >= 1.7 and drive["gear_ratio"] == 4.2 and r["hopper_litres"] <= 0.8 * r["litres_to_the_lip"]  # turns without spilling
        assert len(r["feeder_plate_holes_x_y_d_mm"]) == len(plate_bolts(PRESETS[variant])) >= 10

@pytest.mark.chute
@pytest.mark.release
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


@pytest.mark.chute
@pytest.mark.release
@pytest.mark.parametrize("level", [1, 2, 3])
def test_sphere_passes_every_mouth_of_three_levels(level):
    machine = _machine(TALL, TALL.upper_index_deg, level, "drum", "chute")
    hits, gap = analysis.ball_passage(analysis.ball_path_upper(TALL, level, 48), 48, machine)
    assert hits == [] and gap > 0.05


@pytest.mark.export
@pytest.mark.release
def test_report_of_three_levels():
    r = analysis.report("c1_c4", TALL)
    assert (r["bins"], r["feeder_plate_height_mm"]) == (36, 921)
    assert r["loading_mouth_height_mm"] == pytest.approx(1426, abs=2)
    assert r["drum_mass_loaded_kg"] < 22.7 and r["nema17_margin_loaded"]["180deg_3s"] >= 2
    assert r["belt_180deg_3s"]["margin"] >= 3 and r["bottom_stream_to_divider"]["measured_mm"] == 1.95
    assert r["tipping_worst_single_column"]["edge_margin_mm"] > 100


# Plywood feeders ----------------------------------------------------------

def _feeder(name):
    """The feeder itself, and everything else that stands on or carries the plate."""
    sorter = build_sorter(STAVE)
    feeder = sub(sorter, "feeder")
    own = {c.label: list(leaves(c, feeder.location * child(feeder, name).location)) for c in child(feeder, name).children}
    rest = [s for c in feeder.children if c.label != name for s in leaves(c, feeder.location)]
    return own, rest + solids(sorter, "frame")


@pytest.mark.feeder
@pytest.mark.release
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
    assert exit_angle(cfg, name) == exit_angle(CFG, name)


@pytest.mark.feeder
@pytest.mark.release
@pytest.mark.parametrize("turn", [17.5, 40.1, 70.3])
def test_cartridge_turns_free(turn):
    """The cartridge in another position than the one shown, and the pinion with it. Any other angle of the
    teeth is covered by `test_teeth_mesh_at_every_angle`."""
    cfg = STAVE
    units = short.short_helical(cfg, turn).units()
    cartridge = [s for some in units["helical_cartridge"] for s in some]
    around = [s for n in ("roller_cradle", "feeder_subplate") for some in units[n] for s in some]
    around += [s for c in ("C2", "C3", "C4") for s in leaves(build_channel(cfg, c))]
    around += [s for n in ("c2_stand", "c3_stand") for s in kits(cfg)[n].parts()]
    shown = kits(cfg)[STAVE.feeder].units()["helical_cartridge"][0]
    moved = max((a.center() - b.center()).length for a, b in zip(shown, units["helical_cartridge"][0], strict=True))
    assert moved > 10, "nothing moved"  # what is round stays where it is
    assert analysis.interferences(cartridge, around) == []


@pytest.mark.feeder
@pytest.mark.release
def test_feeder_boards_and_sheets_share_their_outlines(tmp_path):
    """Every board of the solid model is on a sheet, grown by half the kerf. Everything fits 400 x 300."""
    cfg = STAVE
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
    assert not any("acrylic" in n or "pp_1mm" in n for n in sheets)


@pytest.mark.feeder
def test_boards_keep_wood_between_their_cuts():
    """At least 3 mm between any two holes and slots of a board, and between them and its edge."""
    done = set()
    for kit in kits(STAVE).values():
        for label, _, _, sketch in (*kit.sketches(), *((n, 3, "ply", f) for n, f in drill_template(STAVE).items())):
            if (key := (label, round(sketch.area, 1))) in done or not sketch.inner_wires():
                continue
            done.add(key)
            rim, holes = sketch.outer_wire(), sketch.inner_wires()
            pairs = [(rim, h) for h in holes] if label == "cartridge_gear_hoop" else combinations([rim, *holes], 2)
            assert min(a.distance_to(b) for a, b in pairs) >= 3, label


@pytest.mark.feeder
@pytest.mark.release
def test_plate_screws_miss_the_beams():
    """Every hole that a feeder needs in the plate is there, and its head stays off the 2020 frame."""
    sorter = build_sorter(STAVE)
    heads = [s for s in solids(sorter, "feeder") if s.kind.startswith(("m3_cap", "m3_washer", "m5_washer", "m5_nut"))
             and s.bounding_box().min.Z < STAVE.under_plate - 0.4]
    assert Counter(s.kind[:6] for s in heads) == {"m3_cap": 6, "m3_was": 6, "m5_was": 4, "m5_nut": 4} and len(plate_bolts(STAVE)) == 10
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


@pytest.mark.feeder
@pytest.mark.release
def test_cartridge_rests_on_smooth_circles_only():
    """Three idlers and the shoulder of the pinion on two plain rims, and two more bearings behind the cap."""
    cfg = STAVE
    tube, others = _cartridge(cfg)
    near = [s for s in others if s.center().Z > cfg.feeder_plate_top]
    boards = {s.kind: s for s in tube if s.kind in ("cartridge_flange", "cartridge_track", "cartridge_rear_hoop", "cartridge_back_cap", "cartridge_gear_hoop")}
    teeth = boards.pop("cartridge_gear_hoop")
    # the pinion and the yokes take long to measure, and the pushes below find the pinion
    touching = [(k, s.kind) for k, b in boards.items() for s in near
                if s.kind != "drive_pinion" and "yoke" not in s.kind and _close(b, s, 0.05)]
    assert sorted(touching) == [*[("cartridge_back_cap", "bearing_608")] * 2, ("cartridge_flange", "friction_tire"),
                                *[("cartridge_rear_hoop", "friction_tire")] * 2, ("cartridge_track", "friction_tire")]

    def hits(solid, *move):
        by = _tube_at(cfg, *move)[0] - _tube_at(cfg, 0, 0, 0)[0]
        return [b for _, b, _ in analysis.interferences([solid.moved(Location(by))], near)]

    # 0.1 mm lower, the track runs into its idler and the shoulder, and the teeth still touch nothing: they carry no weight
    for half in ("cartridge_flange", "cartridge_track"):
        found = hits(boards[half], -0.1, 0, 0)
        assert len(found) == 2 and "drive_pinion" in found and any("tire" in h for h in found)
    assert hits(teeth, 0, 0, 0) == hits(teeth, -0.1, 0, 0) == []
    # and 0.1 mm further down the slope the cap runs into both thrust rollers, and nothing else into anything
    assert [h[:11] for h in hits(boards["cartridge_back_cap"], 0, 0, -0.1)] == ["bearing_608"] * 2
    assert hits(boards["cartridge_flange"], 0, 0, -0.1) == hits(boards["cartridge_rear_hoop"], 0, 0, -0.1) == []


@lru_cache(maxsize=1)
def _in_the_tube():
    """Every part of the feeder in the frame of its tube, by name."""
    kit, out = kits(STAVE)[STAVE.feeder], {}
    back = (kit.place * short.tube_frame(STAVE).location).inverse()
    for s in kit.parts():
        out.setdefault(s.kind, []).append(s.moved(back))
    return out


@pytest.mark.feeder
def test_no_stave_can_move_inwards():
    """Half a millimetre inwards, every stave runs into birch at both ends of the barrel, and nothing stands proud of the wall."""
    parts = _in_the_tube()
    rings = parts["cartridge_rear_hoop"][0], parts["cartridge_mouth_ring"][0]
    for k, stave in enumerate(parts["cartridge_stave"]):
        a = radians(270 - 45 * k)
        moved = stave.moved(Location((-0.5 * cos(a), -0.5 * sin(a), 0)))
        for ring in rings:
            assert analysis.common_volume(stave, ring) < 1e-3 and analysis.common_volume(moved, ring) > 10, (k, ring.label)
    inside = extrude(short.outline([(short.FACE_IN / short.COS * cos(radians(45 * k + 22.5)), short.FACE_IN / short.COS * sin(radians(45 * k + 22.5)))
                                    for k in range(8)], 0, 0), amount=short.LENGTH)
    assert all(analysis.common_volume(ring, inside) < 1e-3 for ring in rings)


@pytest.mark.feeder
def test_last_baffle_reaches_the_mouth():
    """And its slots stay 10 mm away from the rim of the stave."""
    top = _in_the_tube()["cartridge_baffle"][-1].bounding_box().max.Z
    assert short.LENGTH - 0.5 <= top <= short.LENGTH
    stave = [b for b in kits(STAVE)[STAVE.feeder].boards if b.name == "cartridge_stave"][(short.FINS - 1) % short.SIDES]
    tabs = [w.bounding_box() for w in stave.sketch.inner_wires() if len(w.edges()) == 4]
    assert len(tabs) == 3 and max(b.max.Y for b in tabs) <= short.LENGTH - 10


@pytest.mark.feeder
def test_two_thrust_rollers_roll_behind_the_cap():
    """On either side of the lowest line, on axles that point at the axis: a level one would be dragged across the cap."""
    parts = _in_the_tube()
    assert "thrust_post" not in parts and len(parts["thrust_arm"]) == 2
    rollers = [s for s in parts["bearing_608"] if s.center().Z < -10]
    assert len(rollers) == 2 and rollers[0].center().Y == pytest.approx(-rollers[1].center().Y, abs=0.01)
    for s in rollers:
        c, axle = s.center(), next(f for f in s.faces().filter_by(GeomType.CYLINDER) if f.radius == pytest.approx(11)).axis_of_rotation
        r = hypot(c.X, c.Y)
        assert 82 <= r <= 88 and (r + 3.5) / (r - 3.5) <= 1.15
        assert 45 <= degrees(atan2(abs(c.Y), -c.X)) <= 50
        assert abs(axle.direction.X * c.X + axle.direction.Y * c.Y) == pytest.approx(r, abs=0.01)  # no scrub
        assert s.distance_to(parts["cartridge_back_cap"][0]) < 0.05


@pytest.mark.feeder
def test_tyres_run_wholly_on_the_track_and_clear_of_the_yokes():
    parts = _in_the_tube()

    def along(solid):
        zs = [v.Z for v in solid.vertices()]
        return min(zs), max(zs)

    low, high = along(parts["cartridge_flange"][0])[0], along(parts["cartridge_track"][0])[1]
    assert high - low == pytest.approx(12)
    *rear, front = sorted((along(s) for s in parts["friction_tire"]), key=lambda z: z[0])
    assert min(front[1], high) - max(front[0], low) >= 7.5 and front[0] - low >= 1.5 and high - front[1] >= 1.5
    assert front[0] - along(parts["cartridge_gear_hoop"][0])[1] >= 2
    assert front[0] - along(parts["yoke_high"][0])[1] >= 2.5
    hoop = along(parts["cartridge_rear_hoop"][0])
    for z in rear:
        assert along(parts["yoke_low"][0])[0] - z[1] >= 2.5 and min(z[1], hoop[1]) - max(z[0], hoop[0]) >= 5.9
    # a flat washer under the head and every nut that clamps, on all five axles
    washers = parts["m8_washer"]
    screws = [s for k, some in parts.items() if k.startswith("m8_cap") for s in some]
    assert len(screws) == 5 and len(washers) == 15
    for s in screws:
        assert sum(s.distance_to(w) < 0.15 for w in washers) == 3


@pytest.mark.feeder
def test_stringers_are_keyed_into_the_sub_plate():
    """Two tabs each, flush with the underside, in closed slots; and room for cable ties."""
    kit = kits(STAVE)[STAVE.feeder]
    plate = next(b for b in kit.boards if b.name == "feeder_subplate")
    slots = [w for w in plate.sketch.inner_wires() if len(w.edges()) == 4]
    stringers = [b for b in kit.boards if b.name == "stringer"]
    assert len(slots) == 4 and len(stringers) == 2
    for b in stringers:
        solid = b.solid()
        assert solid.bounding_box().min.Z == pytest.approx(0, abs=1e-6)
        assert analysis.common_volume(solid.moved(Location((0, 0.3, 0))), plate.solid()) > 5
    stands = [b for n in ("c2_stand", "c3_stand") for b in kits(STAVE)[n].boards if b.name != "stand_key"]
    for b in (*stringers, *stands):
        wires = [b.sketch.outer_wire(), *b.sketch.inner_wires()]
        ties = [w for w in wires[1:] if w.length == pytest.approx(5 + 2.5 * pi, abs=1e-3)]
        assert len(ties) >= 2 and len(ties) % 2 == 0, b.name
        assert min(t.distance_to(w) for t in ties for w in wires if w is not t) >= 4, b.name


@pytest.mark.feeder
def test_channels_stand_in_the_same_places_under_both_feeders():
    """C2, C3 and C4 do not move when the bulk feeder is changed; all lies over the plate and leaves the side at -X free."""
    for n in ("C2", "C3", "C4"):
        assert channel_center(STAVE, n) == channel_center(CFG, n) and exit_angle(STAVE, n) == exit_angle(CFG, n)
    assert plate_bolts(STAVE) == plate_bolts(CFG)
    assert all(a.area == pytest.approx(b.area) for a, b in zip(drill_template(STAVE).values(), drill_template(CFG).values(), strict=True))
    for cfg in (STAVE, CFG):
        assert all(215 <= t <= 285 for t in analysis.channel_travel(cfg).values())
        plate = by_label(build_sorter(cfg), "feeder_plate").bounding_box()
        assert (plate.min.X, plate.max.X, plate.min.Y, plate.max.Y) == pytest.approx((-330, 352, -330, 330))
        for s in solids(build_sorter(cfg), "feeder"):
            b = s.bounding_box()
            assert max(-160, plate.min.X) <= b.min.X and b.max.X <= plate.max.X and plate.min.Y <= b.min.Y and b.max.Y <= plate.max.Y, s.label


@lru_cache(maxsize=1)
def _teeth():
    """1 mm of the hoop round its pinion, which sits below on the left. Cut out once, and wide enough to be turned by
    a whole tooth: those that mesh stay in it."""
    x, y = -0.85 * 130 * cos(radians(short.CONTACT)), -0.85 * 130 * sin(radians(short.CONTACT))
    hoop = short.gear(short.TEETH, short.BACKLASH, 0.9)
    return extrude(hoop, amount=1).intersect(extrude(short.disc(42, x, y), amount=1))


@lru_cache(maxsize=1)
def _pinion():
    return extrude(short.gear(short.PINION, 0, 0.6), amount=1).solids()[0]


def _mesh(turn, lift=0.0, roll=0.0) -> float:
    """Overlap in mm3 of 1 mm of hoop and pinion, with the hoop turned and lifted and the pinion rolled on."""
    at, away = radians(short.CONTACT), short.AWAY
    spin = 180 + short.CONTACT + short.pinion_turn(turn) + roll
    pinion = Pos(-away * cos(at) - lift, -away * sin(at)) * _pinion().rotate(Axis.Z, spin)
    return sum(analysis.common_volume(h, pinion) for h in (t.rotate(Axis.Z, turn) for t in _teeth()))


@pytest.mark.feeder
@pytest.mark.slow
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


@pytest.mark.feeder
def test_gear_is_a_proper_20_degree_involute():
    """The contact ratio is found by walking along the line of action, in another way than the module does it."""
    assert degrees(short.PRESSURE) == pytest.approx(20) and short.FLANK >= 6
    assert short.ADDENDUM == short.MODULE and short.DEDENDUM == 1.25 * short.MODULE
    r1, r2, step = short.ROLLER, short.HOOP, 0.001
    way = cos(short.PRESSURE), sin(short.PRESSURE)  # from the pitch point, with the centres on the y axis

    def in_mesh(s):
        x, y = s * way[0], s * way[1]
        return hypot(x, y + r1) <= r1 + short.ADDENDUM and hypot(x, y - r2) <= r2 + short.ADDENDUM

    path = step * sum(in_mesh(k * step) for k in range(-20000, 20000))
    ratio = path / (pi * short.MODULE * cos(short.PRESSURE))
    assert ratio == pytest.approx(short.contact_ratio(), abs=0.005) and ratio >= 1.45
    for teeth, backlash, fillet, least in ((short.PINION, 0, 0.6, 1.7), (short.TEETH, short.BACKLASH, 0.9, 1.6)):
        face, tip = short.gear(teeth, backlash, fillet), short.MODULE * teeth / 2 + short.ADDENDUM
        assert len(face.edges()) >= teeth * (2 * 6 + 2)  # six cuts in each flank, the tip and the root
        tips = [e.length for e in face.edges() if all(abs(hypot(v.X, v.Y) - tip) < 1e-6 for v in e.vertices())]
        assert len(tips) == teeth and min(tips) >= least
    assert short.pinion_tip() >= 1.7


@pytest.mark.feeder
@pytest.mark.release
def test_pinion_leaves_the_teeth_as_the_cartridge_is_lifted():
    """With the motor off the pinion rolls along until the teeth are apart, after about 9 mm."""
    for lift in (1, 2.5, 4, 6.5):
        rolls = [degrees(lift * sin(radians(short.CONTACT)) / short.ROLLER) * s + d for s in (-1, 1) for d in (0, -1, 1, -2, 2)]
        assert any(_mesh(0, lift, roll) < 0.01 for roll in rolls), lift
    assert _mesh(0, 9.5, 9) == _mesh(0, 9.5, 0) == 0
    # nor do the teeth catch on the shoulder beside them, or on the tyre of the front idler, on the way straight up
    kit = kits(STAVE)[STAVE.feeder]
    parts, back = {s.kind: s for s in kit.parts()}, (kit.place * short.tube_frame(STAVE).location).inverse()
    pinion, hoop = parts["drive_pinion"].moved(back), parts["cartridge_gear_hoop"].moved(back)
    shoulder = pinion.intersect(box(-300, 300, -300, 300, short.HOOP_Z + short.T - 0.3, 300))
    tyre = max((s.moved(back) for s in kit.parts() if s.kind == "friction_tire"), key=lambda s: s.center().Z)
    shoulder, up = [*shoulder, tyre], radians(STAVE.tube_tilt)
    for lift in (0.5, 1, 2, 3, 4, 5, 7, 10):
        moved = hoop.moved(Location((lift * cos(up), 0, lift * sin(up))))
        assert sum(analysis.common_volume(moved, s) for s in shoulder) < 1e-3, lift


@pytest.mark.feeder
def test_gear_centre_distance_and_track_on_the_solids():
    kit = kits(STAVE)[STAVE.feeder]
    parts = {s.kind: s for s in kit.parts()}
    back = (kit.place * short.tube_frame(STAVE).location).inverse()
    pinion, hoop, track = (parts[k].moved(back) for k in ("drive_pinion", "cartridge_gear_hoop", "cartridge_flange"))
    bore = next(f for f in pinion.faces().filter_by(GeomType.CYLINDER) if f.radius == pytest.approx(2.55))
    centre = bore.axis_of_rotation.position
    assert hypot(centre.X, centre.Y) == pytest.approx(short.HOOP + short.ROLLER, abs=0.05)
    assert max(hypot(v.X, v.Y) for v in hoop.vertices()) == pytest.approx(short.HOOP + short.ADDENDUM, abs=0.01)
    # the track beside the teeth is a true circle on the pitch radius, and so is the shoulder of the pinion that rolls on it
    rim = max((f for f in track.faces().filter_by(GeomType.CYLINDER)), key=lambda f: f.radius)
    assert rim.radius == pytest.approx(short.MODULE * short.TEETH / 2) and rim.area == pytest.approx(2 * pi * short.HOOP * short.T, rel=1e-3)
    shoulder = max((f for f in pinion.faces().filter_by(GeomType.CYLINDER)), key=lambda f: f.radius)
    assert shoulder.radius == pytest.approx(short.ROLLER, abs=0.03)
    a, b = shoulder.bounding_box(), track.bounding_box()
    assert min(a.max.Z, b.max.Z + short.T) - max(a.min.Z, b.min.Z) >= 9  # and on the second ring beside it
    a, b = pinion.bounding_box(), hoop.bounding_box()
    assert 0 < a.min.Z - b.min.Z < 0.2 and a.max.Z > track.bounding_box().max.Z  # teeth over the whole hoop but a hair


@pytest.mark.feeder
@pytest.mark.release
def test_cartridge_packs_flat():
    """Nothing in the cartridge is printed, bent or glued: it is all flat birch and screws."""
    kit = kits(STAVE)[STAVE.feeder]
    boards, screws = kit.units()["helical_cartridge"]
    assert Counter(s.kind for s in boards) == {
        "cartridge_gear_hoop": 1, "cartridge_flange": 1, "cartridge_track": 1, "cartridge_mouth_ring": 1, "cartridge_rear_hoop": 1, "cartridge_rear_lock": 1,
        "cartridge_back_cap": 1, "cartridge_stave": 8, "cartridge_baffle": 13}
    assert {s.mat for s in boards} == {"ply"} and all(s.stock for s in screws)
    assert [s.kind for s in kit.parts() if s.mat.startswith("print")] == ["drive_pinion"]
    assert 12 < next(s for s in kit.parts() if s.kind == "drive_pinion").volume * 0.75e-3 < 20  # g
    retired = "discharge_guide|baffle_riser|stave_lug|clear_sheet|acrylic|flight|cartridge_end|cartridge_comb"
    names = {s.label for name in PRESETS for s in leaves(build_sorter(PRESETS[name]))} | set(analysis.PRINT_ORIENTATION)
    assert not [n for n in names if re.search(retired, n)] and list(PRESETS) == ["c1_c4", "stave_helical"]


@pytest.mark.feeder
@pytest.mark.release
def test_no_pocket_behind_the_first_baffle():
    """The helix starts on the closed end, so that no piece can hide behind it, and leaves no gap at the wall."""
    parts, _ = _upright(STAVE)
    end, fins, staves = parts["cartridge_back_cap"][0], parts["cartridge_baffle"], parts["cartridge_stave"]
    assert len([f for f in end.faces().filter_by(GeomType.PLANE) if f.area > 1000]) == 2  # flat inside and outside
    first, floor = fins[0], end.bounding_box().max.Z
    assert first.distance_to(end) < 0.6 and floor == pytest.approx(0, abs=1e-6)
    for r in (70, 80):  # behind its start there is less room than the thinnest plate, 3.2 mm
        low, _ = _span(first, short.HALF - 1.5, -r)
        assert low - floor < 3.2, r
    # tabs run through the staves, and the edge lies on them over the whole length
    assert all(min(f.distance_to(s) for s in staves) < 1e-3 for f in fins)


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


@pytest.mark.feeder
def test_baffles_meet_in_stepped_butt_joints():
    """Thirteen straight boards and nothing between them. At the wall each starts 1.5 mm lower than the one before it
    ends. No slit along any of the twelve mitres is wider than 1.5 mm, less than half of the thinnest plate, 3.2 mm."""
    kit = kits(STAVE)[STAVE.feeder]
    fins, frame = [b for b in kit.boards if b.name == "cartridge_baffle"], short.tube_frame(STAVE)
    s = short.baffles()
    assert len(fins) == short.FINS == 13 and 17 <= degrees(s.lean) <= 18.5
    foot = short.HALF / cos(s.lean)
    solids_ = [b.solid() for b in fins]
    for j, (a, b) in enumerate(zip(fins, fins[1:])):
        end, start = (frame.to_local_coords(board.world(way * foot, 0, short.THIN / 2)) for board, way in ((a, 1), (b, -1)))
        assert end.Z - start.Z == pytest.approx(1.5, abs=1e-6) and hypot(end.X - start.X, end.Y - start.Y) < 0.2, j
        slits = []
        for depth in (0.5, 5, 10, 15, 20, short.FIN - 0.6):
            x = max(v.X for v in (Edge.make_line((-99, depth), (99, depth)) & a.sketch).vertices())
            slits.append(Edge.make_line(a.world(x, depth, 0), a.world(x, depth, short.THIN)).distance_to(solids_[j + 1]))
        assert 0.8 <= min(slits) and max(slits) <= 1.5 and analysis.common_volume(solids_[j], solids_[j + 1]) < 1e-3, (j, slits)
    # what the flat boards cost: at the crest the next one stands higher than the last, less than 5 mm
    assert -5 < s.step(short.FIN) < 0 < s.step(5)
    tops = [solid.moved(frame.location.inverse()).bounding_box().max.Z for solid in solids_]
    assert max(tops) < short.LENGTH


@pytest.mark.feeder
@pytest.mark.release
def test_staves_are_locked_along_the_tube():
    """The staves are threaded through the rings one by one. Then the flange slides on between the corners, turns by 22.5 deg
    into the notches of the staves and holds them both ways, and so does the rear lock. The rear hoop and the ring at the
    mouth go on over the ends. The baffles follow from the inside, so the order of assembly works."""
    parts, _ = _upright(STAVE)
    staves, half = parts["cartridge_stave"], 180 / short.SIDES

    def overlap(solid, z=0.0, turn=0.0):
        moved = solid.moved(Location((0, 0, z), (0, 0, turn)))
        return sum(analysis.common_volume(moved, s) for s in staves)

    for ring, way in ((parts["cartridge_flange"][0], 1), (parts["cartridge_rear_lock"][0], 1)):
        assert all(overlap(ring, way * z, half) < 1e-3 for z in (0, 1, 5, 20, 60)), "it does not slide on"
        assert all(overlap(ring, 0, a) < 1e-3 for a in (0, 5, 11, 17, half)), "it does not turn"
        assert overlap(ring, 0.5) > 5 and overlap(ring, -0.5) > 5, "it does not lock"
    for ring, way in ((parts["cartridge_rear_hoop"][0], -1), (parts["cartridge_mouth_ring"][0], 1)):
        assert all(overlap(ring, way * z) < 1e-3 for z in (0, 1, 3, 9, 15)), "it does not go on over the ends"
    out = [Vector(cos(radians(270 - 45 * j)), sin(radians(270 - 45 * j)), 0) for j in range(short.FINS)]
    # the last stave: 11 mm further in, its wide end passes the gear hoop and the track between the seven others
    rings = [parts[k][0] for k in ("cartridge_gear_hoop", "cartridge_track")]
    rings += [parts["cartridge_flange"][0].moved(Location((0, 0, 0), (0, 0, half)))]
    for pull, z in (*((11, z) for z in (190, 187, 182, 176, 100, 30, 0)), (5, 0), (2, 0), (1, 0)):
        moved = staves[0].moved(Location(out[0] * -pull + Vector(0, 0, z)))
        assert sum(analysis.common_volume(moved, s) for s in (*rings, *staves[1:])) < 1e-3, (pull, z)
    fins = parts["cartridge_baffle"]
    for j, fin in enumerate(fins):  # one after the other from the closed end, straight out of its slots, then towards the mouth
        for pull, z in ((1, 0), (2, 0), (3.2, 0), (3.2, 2), (3.2, 5), (6, 5)):
            moved = fin.moved(Location(out[j] * -pull + Vector(0, 0, z)))
            assert sum(analysis.common_volume(moved, s) for s in (*staves, *fins[:j])) < 1e-3, (j, pull)


@pytest.mark.feeder
@pytest.mark.release
def test_the_cap_comes_off_and_the_barrel_stays_whole():
    """Four long screws go through cap, hoop and lock ring; four short ones between them keep hoop and ring together."""
    parts, screws = _upright(STAVE)
    cap = parts.pop("cartridge_back_cap")[0]
    assert (cap.bounding_box().min.Z, cap.bounding_box().max.Z) == pytest.approx((-short.THIN, 0), abs=1e-6)
    rear = [s for s in screws if s.bounding_box().min.Z < 1 and hypot(s.center().X, s.center().Y) > 90]
    kinds = Counter(s.kind for s in rear if "csk" in s.kind)
    assert kinds == {"m3_csk_12": 4, "m3_csk_16": 4}
    own = [s for s in rear if s.kind == "m3_csk_16"]
    assert all(s.distance_to(cap) < 0.3 and s.bounding_box().min.Z >= -short.THIN - 0.01 for s in own)
    ring = parts["cartridge_rear_lock"][0]
    assert all(s.distance_to(ring) < 0.3 for s in rear if "csk" in s.kind)
    loose = [s for s in screws if s in own or s.kind in ("m3_nut", "m3_washer") and any(s.distance_to(o) < 0.3 for o in own)]
    assert Counter(s.kind for s in loose) == {"m3_csk_16": 4, "m3_nut": 4, "m3_washer": 4}
    barrel = [s for some in parts.values() for s in some] + [s for s in screws if s not in loose]
    for back in (0.5, 3, 10, 30):
        away = [s.moved(Location((0, 0, -back))) for s in (cap, *own)]
        assert analysis.interferences(away, barrel) == [], back
    low = {k: min(s.bounding_box().min.Z for s in v) for k, v in parts.items()}
    assert (low["cartridge_stave"], low["cartridge_rear_hoop"]) == pytest.approx((0, 0), abs=1e-6)


@pytest.mark.feeder
@pytest.mark.release
def test_table_sieve_passes_nothing_over_80_mm():
    """It lies loose on the mouth of the cartridge while that stands on a table."""
    face = short.table_sieve()
    size = face.bounding_box().size
    assert size.X == pytest.approx(210, abs=0.01) == size.Y and len(face.faces()) == 1
    openings = [w.bounding_box().size for w in face.inner_wires()]
    assert len(openings) == 4 and all(75 <= max(o.X, o.Y) <= 80 for o in openings)
    tube = [s for some in _upright(STAVE)[0].values() for s in some]
    sieve = Pos(0, 0, short.LENGTH) * extrude(face, amount=short.THIN)
    sieve.label = "sieve"
    assert analysis.interferences([sieve], tube) == [] and min(sieve.distance_to(s) for s in tube) < 1e-3
    assert max(s.bounding_box().max.Z for s in tube) == pytest.approx(short.LENGTH)
    assert "table_sieve_3mm" in feeder_sheets(STAVE) and "sieve" not in {s.kind for s in tube}


@pytest.mark.feeder
def test_what_drops_from_the_lower_edge_of_the_mouth_lands_in_c2():
    """Without a guide: straight down from the wall, up to 40 deg to either side of the lowest line, is inside the rim."""
    for deg in range(-40, 41, 5):
        p = _tube_at(STAVE, -84 * cos(radians(deg)), -84 * sin(radians(deg)), short.LENGTH)[1]
        assert hypot(p.X, p.Y) < STAVE.channel_od / 2 - 3, deg


@pytest.mark.feeder
@pytest.mark.release
def test_cameras_of_c3_and_c4_see_their_whole_channel():
    """Nothing of the feeder stands in the cone from a camera to the rotor below it."""
    cfg = STAVE
    own = [s for n in (STAVE.feeder, "c2_stand", "c3_stand") for s in kits(cfg)[n].parts()]
    for channel in ("C3", "C4"):
        c = channel_center(cfg, channel)
        for k in range(24):
            for r in (45, 98):
                x, y = r * cos(radians(15 * k)), r * sin(radians(15 * k))
                ray = Edge.make_line((c.X, c.Y, c.Z + 190), (c.X + x, c.Y + y, c.Z + 19))
                box_ = ray.bounding_box()
                assert not [s.kind for s in own if _close(ray, s, 0.01)], (channel, k, r, box_)


@pytest.mark.feeder
@pytest.mark.slow
@pytest.mark.parametrize("way", ["straight up", *more("square to the tube")])
def test_cartridge_lifts_off_without_touching_anything(way):
    """One hand, no fastener, no belt. How the pinion lets go of the teeth is tested on its own."""
    cfg = STAVE
    tube, others = _cartridge(cfg)
    up = Vector(0, 0, 1) if way == "straight up" else (_tube_at(cfg, 1, 0, 0)[0] - _tube_at(cfg, 0, 0, 0)[0]).normalized()
    others = [s for s in others if s.bounding_box().max.Z > cfg.feeder_plate_top - 1]
    tube = [s for s in tube if s.kind != "cartridge_baffle"]  # inside the barrel
    for step in (2, 10, 25, 50, 100, 150, 200, 260):
        lifted = [s.moved(Location(up * step)) for s in tube]
        for s, original in zip(lifted, tube):
            s.label = original.label
        assert analysis.interferences(lifted, others if step > 8 else [s for s in others if s.kind != "drive_pinion"]) == [], step
    assert analysis.clearance(lifted, others, 30) > 20


@pytest.mark.feeder
@pytest.mark.release
def test_cartridge_stands_on_its_flat_closed_end():
    cfg = STAVE
    end = next(b for b in kits(cfg)[STAVE.feeder].boards if b.name == "cartridge_back_cap")
    assert not [w for w in end.sketch.inner_wires() if w.length > 40]  # joints only; boxes of curves grow once a part is meshed
    back = (kits(cfg)[STAVE.feeder].place * short.tube_frame(cfg).location).inverse()
    tube = [s.moved(back) for some in kits(cfg)[STAVE.feeder].units()["helical_cartridge"] for s in some]
    assert min(s.bounding_box().min.Z for s in tube) == pytest.approx(-short.THIN, abs=0.01)  # its screws are flush
    # and does not fall over: its centre of gravity lies near the middle of a foot of 210 mm
    props = sum((analysis.solid_props(s, MATERIALS[s.mat].density) for s in tube), analysis.MassProps())
    assert hypot(props.cog.X, props.cog.Y) < 5 and props.cog.Z < short.HOOP_Z < 200
    assert max(hypot(v.X, v.Y) for s in tube for v in s.vertices()) <= short.HOOP + short.ADDENDUM + 0.01


# Feeder plate: sub-plate, room for C1 and drill template ---------------------

@pytest.mark.feeder
@pytest.mark.release
def test_sub_plate_frees_the_whole_feeder():
    """Four M5 bolts on a rectangle hold it, clear of the beams, of the chute and of the stand of C2."""
    cfg = STAVE
    kit, sorter = kits(cfg)[STAVE.feeder], build_sorter(cfg)
    units, bolts = kit.units(), sorted((round(x, 3), round(y, 3)) for x, y, r in kit.holes() if r == 2.6)
    assert len(bolts) == len(kit.holes()) == 4 and bolts == sorted(short.SUBPLATE_BOLTS)
    assert len({x for x, _ in bolts}) == len({y for _, y in bolts}) == 2
    foot, screws = units["feeder_subplate"]
    assert Counter(s.kind for s in screws if s.kind.startswith("m5")) == {"m5_cap_25": 4, "m5_nut": 4, "m5_washer": 8}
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
    # bolts out, it comes straight up with cradle and motor on it
    up = [s for some in units.values() for pair in some for s in pair if not s.kind.startswith("m5")]
    rest = solids(sorter, "frame", "chute")
    back = Location((-cfg.chute_x, 0, -cfg.feeder_plate_top))
    rest = [s.moved(back) for s in rest] + [s for c in ("C2", "C3", "C4") for s in leaves(build_channel(cfg, c))]
    rest += [s for n in ("c2_stand", "c3_stand") for s in kits(cfg)[n].parts()]
    slow = ("cartridge_gear_hoop", "cartridge_baffle")
    for lift in (0.2, 5, 40):
        assert analysis.interferences([s.moved(Location((0, 0, lift))) for s in up if s.kind not in slow], rest) == [], lift


@pytest.mark.feeder
@pytest.mark.release
def test_v2_c1_fits_on_the_same_four_bolts():
    """On a sub-plate of its own, 200.5 mm from C2 and as far before its exit as in V2."""
    r = analysis.c1_on_the_bolts(STAVE)
    gaps = r["gaps_mm"]
    assert r["centre_distance_mm"] == 200.5 and r["centre_x_y_mm"] == [94.1, -147.6]
    assert gaps["body_to_C2"] == pytest.approx(2.5, abs=0.1) and gaps["body_to_beams_in_plan"] == pytest.approx(42.4, abs=0.1)
    assert min(gaps[k] for k in ("body_to_C3", "body_to_C4", "legs_to_C3", "legs_to_C4")) >= 40
    assert gaps["legs_to_chute_opening"] == pytest.approx(25.8, abs=0.1)
    assert r["leg_circle_free_of_c2_deg"] >= 270 and r["v2_legs_to_c2_mm"] >= 40
    # its centre lies among the bolts, so one flat board reaches from them to every leg
    (x0, y0), (x1, y1) = min(short.SUBPLATE_BOLTS), max(short.SUBPLATE_BOLTS)
    x, y = r["centre_x_y_mm"]
    assert x0 < x - STAVE.chute_x < x1 and y0 < y < y1


def _round_holes(face):
    """Centre and radius of every round hole of a flat face."""
    arcs = [e for w in face.inner_wires() for e in w.edges() if len(w.edges()) <= 2 and e.geom_type == GeomType.CIRCLE]
    return [(e.arc_center, e.radius) for e in arcs]


@pytest.mark.feeder
@pytest.mark.release
def test_drill_template_matches_the_feeder_plate():
    """Laid on the real plate by the chute opening alone, each of its ten holes is over one of the plate."""
    cfg = STAVE
    plate = by_label(build_sorter(cfg), "feeder_plate")
    top = max(plate.faces().filter_by(GeomType.PLANE), key=lambda f: (round(f.center().Z, 3), f.area))
    corners = next([v.center() for v in w.vertices()] for w in top.inner_wires() if w.length == pytest.approx(4 * 91, abs=1e-3))
    xs, ys = sorted(v.X for v in corners), sorted(v.Y for v in corners)
    assert len(corners) == 4 and (xs[-1] - xs[0], ys[-1] - ys[0]) == pytest.approx((91, 91), abs=1e-3)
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
    "chute_upper_3mm": (2, 400, 300), "chute_lower_3mm": (7, 400, 300),
    "hood_3mm": (6, 400, 300), "hood_top_3mm": (6, 400, 300),
    "bottom_deck_locators_3mm": (6, 400, 300), "bottom_deck_6mm": (1, 600, 600),
    "deck_ribs_6mm": (12, 400, 300),
    "hub_rings_3mm": (3, 398, 298), "hub_assembly_gauge_3mm": (7, 398, 298), "caster_plates_6mm": (11, 398, 298),
    "electronics_plate_6mm": (1, 398, 298), "electronics_box_3mm": (11, 400, 300), "laptop_shelf_6mm": (2, 400, 300), "drill_template_3mm": (5, 400, 300),
    "calibration_3mm": (2, 100, 100), "calibration_6mm": (3, 100, 100)}
COUPONS = ("calibration_strip", "calibration_tab", "calibration_gear_sector")


@pytest.mark.export
def test_only_the_deck_needs_more_than_a_400_mm_bed():
    big = []
    for name, faces in laser_sheets(CFG).items():
        size = Compound(children=faces).bounding_box().size
        if max(size.X, size.Y) > 400 or min(size.X, size.Y) > 300:
            big.append(name)
    assert big == ["bottom_deck_6mm"] and len(laser_sheets(CFG)) == 18
    # and so for every file that is exported, whatever feeder and electronics it is for
    sheets = all_laser_sheets()
    large = [n for n, faces in sheets.items() if (lambda b: max(b.X, b.Y) > 400 or min(b.X, b.Y) > 300)(Compound(children=list(faces)).bounding_box().size)]
    assert large == ["bottom_deck_6mm"] and len(sheets) == 30


@pytest.mark.export
def test_every_board_of_the_electronics_has_a_dxf(tmp_path):
    """Each on the sheet that the bill of materials names for it, once, and drawn from the sketch of the solid."""
    for name in REAL:
        cfg = CFG.with_(electronics=name)
        sheets = electronics_.electronics_sheets(cfg)
        assert set(sheets) == {"electronics_box_3mm"} | ({"laptop_shelf_6mm"} if "laptop" in name else {"opi_box_3mm"} if "opi" in name else set())
        cut = {f.label: (file, f.area) for file, faces in sheets.items() for f in faces}
        wood = [s for s in leaves(electronics_.build_electronics(cfg)) if s.mat == "ply"]
        assert len(cut) == len(wood) == sum(map(len, sheets.values())) and {s.kind for s in wood} == set(cut)
        plain = {label: (t, face) for kit in electronics_.covers(cfg).values() for label, t, _, face in kit.sketches()}
        for s in wood:
            t, face = plain[s.kind]
            file, area = cut[s.kind]
            assert bom.own_row(Piece(s.kind, [s])) == (file,) and file.endswith(f"_{t:g}mm")
            assert area == pytest.approx(face.area + cfg.kerf / 2 * sum(w.length for w in face.wires()), rel=2e-3)
            assert 0.94 * face.area * t < s.volume <= face.area * t * (1 + 1e-6), s.kind  # less only by countersinks
        for file, faces in sheets.items():
            assert all(a.distance_to(b) > 2 for a, b in combinations(faces, 2))
            write_dxf(faces, tmp_path / f"{file}.dxf")
            assert len(list(ezdxf.readfile(tmp_path / f"{file}.dxf").modelspace())) == sum(len(w.edges()) for f in faces for w in f.wires())


@pytest.mark.export
@pytest.mark.release
def test_every_plywood_part_has_a_dxf():
    """Compared by area: each flat wooden part of drum and chute is on a sheet. The square base
    board, the feeder plate and the yokes of the cradle are sawn, not laser-cut."""
    drawn = [f.area for faces in laser_sheets(CFG.with_(kerf=1e-9)).values() for f in faces]
    cut = [s for s in solids(build_sorter(CFG), "drum", "chute") if s.mat in ("ply", "ply_front", "board")]
    assert len(cut) == 197
    lost = {s.label for s in cut
            if not any(abs(s.volume / t - a) < 0.001 * a for t in (3, 6) for a in drawn)}
    assert lost == set()


@pytest.mark.export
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
            assert (50 if "calibration" in name else 100) < max(values) - min(values) <= limit, name
        for a, b in combinations(faces, 2):
            assert a.distance_to(b) > 2


@pytest.mark.export
def test_kerf_grows_outlines_and_shrinks_slots():
    spec = upper_spec(CFG, 45)
    nominal = {f.label: f for f in flat_sheet(CFG, spec, kerf=0)}
    for face in flat_sheet(CFG, spec, kerf=0.2):
        plain = nominal[face.label]
        # 0.1 a side; the sharp corner at the slanted front reaches a little further
        assert 0.199 < face.bounding_box().size.X - plain.bounding_box().size.X < 0.31
        length = sum(w.length for w in plain.wires())
        assert face.area - plain.area == pytest.approx(0.1 * length, rel=0.02)


@pytest.mark.export
@pytest.mark.release
def test_step_export_is_ap242_and_reads_back(tmp_path):
    path = tmp_path / "chute.step"
    chute = sub(build_sorter(CFG), "chute")
    export_step_file(chute, path)
    assert "AP242_MANAGED_MODEL_BASED_3D_ENGINEERING" in path.read_text()[:2000]
    back = import_step(path)
    assert [c.label for c in child(back, "chute").children] == [c.label for c in chute.children]
    assert {"hood_roof", "hood_lip", "hood_sill", "hood_cheek_left", "hood_visor", "pivot_shaft", "pivot_pin", "pushrod",
            "crank_arm_lever", "servo_2"} <= {s.label for s in leaves(back)}
    assert len(list(leaves(back))) == len(list(leaves(chute)))
    assert back.volume == pytest.approx(sum(s.volume for s in leaves(chute)), rel=1e-6)
    assert (back.bounding_box().center() - chute.bounding_box().center()).length < 0.01


@pytest.mark.export
@pytest.mark.release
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


@lru_cache(maxsize=None)
def _scene(name):
    """The viewer's scene of one machine. In place of each mesh, which takes long to make, is what it is made of."""
    def pack(parts):
        return {"v": repr([(s.kind, s.mat, round(s.volume, 3)) for s in parts]), "ranges": [[0, 0, m] for m in {s.mat for s in parts}]}

    meshes = []
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(export, "_pack", pack)
        return viewer_scene(PRESETS[name], meshes), meshes


PAGE = files("tinysorter_cad").joinpath("viewer.html").read_text(encoding="utf-8")


@pytest.mark.export
def test_viewer_page_contract(tmp_path):
    """What the page must have. The gestures and the search themselves were driven in a browser, see the README."""
    write_viewer({}, [], tmp_path / "viewer.html")
    page = (tmp_path / "viewer.html").read_text(encoding="utf-8")
    assert version("tinysorter-cad") == "0.17.0" and page.count('<span id="version">v0.17.0</span>') == 1
    # one file: a link to the repository and nothing else from outside
    assert not re.search(r"src=|@import|fetch\(|XMLHttp|import\(", PAGE)
    assert re.findall(r"https?://[^\s\"'<>]+", PAGE) == [REPO_URL] and f'<a href="{REPO_URL}">GitHub</a>' in PAGE
    assert {PAGE.count(f"/*{name}*/null") for name in ("SCENES", "ELECTRONICS", "TREES", "MESHES")} == {1}
    # a phone: the canvas never stretches the view, and the panel can be hidden
    narrow = PAGE[PAGE.index("@media (max-width: 640px)"):PAGE.index("</style>")]
    assert "#toggle { display: block; }" in narrow and "body.collapsed #panel { display: none; }" in narrow
    assert re.search(r"#view \{[^}]*min-height: 0;[^}]*overflow: hidden;", PAGE)
    assert re.search(r"canvas\s*\{\s*position:\s*absolute;\s*inset:\s*0;", PAGE)
    assert "new ResizeObserver(draw).observe(view)" in PAGE and 'off ? "Controls" : "Hide"' in PAGE
    # the selected part can be centred, by its button or by a double tap
    assert re.search(r'<button type="button" id="center"[^>]*hidden>Center</button>', PAGE) and '$("center").hidden = !picked' in PAGE
    tap = PAGE[PAGE.index('addEventListener("touchend"'):][:900]
    assert "tap.time < 400" in tap and "preventDefault()" in tap and "recenter(...at)" in tap
    for wanted in ('id="treeSearch"', 'id="treeCount"', 'id="focusBar"', 'id="focusClear"', "(g.b || []).includes(wanted)",
                   'proj = q.get("proj") === "persp" ? "persp" : "ortho"', 'nav = q.get("nav") === "standard" ? "standard" : "catia"'):
        assert wanted in PAGE, wanted


@pytest.mark.export
@pytest.mark.slow
def test_viewer_helical_slider_matches_turned_cad():
    """The viewer's Helical angle slider turns the barrel and meshed pinion just as short_helical() does."""
    for token in ('id="helixWrap"', 'id="helix"', "rotAbout", "helixSpin", "node.helix"):
        assert token in PAGE, token
    scene = _scene(STAVE.feeder)[0]
    helix = scene["helix"]
    assert helix["cart"][-1] == pytest.approx(1.0)
    assert helix["pinion"][-1] == pytest.approx(-short.TEETH / short.PINION)
    tagged = {}

    def walk_helix(node, path="", tag=None):
        path = f"{path}/{node['n']}" if path else node["n"]
        tag = node.get("helix", tag)
        if "c" not in node:
            if tag:
                tagged[path] = tag
        for child in node.get("c", ()):
            walk_helix(child, path, tag)

    for top in scene["tree"]:
        walk_helix(top)
    pinion_tags = {k.split("/")[-1] for k, v in tagged.items() if v == "pinion"}
    assert len(pinion_tags) == 3 and {"drive_pinion", "m3_grub_8"} <= pinion_tags
    nut_name = next(k for k in pinion_tags if k.startswith("m3_nut"))
    assert any(k.endswith("/helical_cartridge/cartridge_stave_1") and v == "cart" for k, v in tagged.items())

    def rodrigues(spec, deg):
        ox, oy, oz, ux, uy, uz, ratio = spec
        o, u, a = Vector(ox, oy, oz), Vector(ux, uy, uz).normalized(), radians(deg * ratio)
        c, n = cos(a), sin(a)

        def turn(p):
            v = p - o
            return o + v * c + u.cross(v) * n + u * (u.dot(v) * (1 - c))

        return turn

    from tinysorter_cad.feeder import _tree
    turn = 37.5
    fe0 = sub(build_sorter(STAVE, 0.0), "feeder")
    stave0 = next(c for c in fe0.children if c.label == "stave_helical")
    cart0 = next(c for c in stave0.children if c.label == "helical_cartridge")
    cradle0 = next(c for c in stave0.children if c.label == "roller_cradle")
    fast0 = next(c for c in cradle0.children if c.label == "fasteners")
    offset = Location((STAVE.chute_x, 0, STAVE.feeder_plate_top))
    stave1 = _tree("stave_helical", short.short_helical(STAVE, turn=turn))
    cart1 = {c.label: c for c in next(c for c in stave1.children if c.label == "helical_cartridge").children}
    cradle1_node = next(c for c in stave1.children if c.label == "roller_cradle")
    cradle1 = {c.label: c for c in cradle1_node.children}
    fast1 = {c.label: c for c in cradle1["fasteners"].children}

    for label in ("cartridge_stave_1", "cartridge_baffle_1"):
        p0 = (fe0.location * stave0.location * cart0.location * Pos(next(c for c in cart0.children if c.label == label).center())).position
        p1 = (offset * Pos(cart1[label].center())).position
        assert (rodrigues(helix["cart"], turn)(p0) - p1).length < 0.1, label
    p0 = (fe0.location * stave0.location * cradle0.location * Pos(next(c for c in cradle0.children if c.label == "drive_pinion").center())).position
    p1 = (offset * Pos(cradle1["drive_pinion"].center())).position
    assert (rodrigues(helix["pinion"], turn)(p0) - p1).length < 0.1, "drive_pinion"
    for label in ("m3_grub_8", nut_name):
        p0 = (fe0.location * stave0.location * cradle0.location * fast0.location * Pos(next(c for c in fast0.children if c.label == label).center())).position
        p1 = (offset * Pos(fast1[label].center())).position
        assert (rodrigues(helix["pinion"], turn)(p0) - p1).length < 0.1, label


def _module_kinds(cfg) -> set[str]:
    return {p.kind for p in pieces(build_sorter(cfg)) if p.kind in MODULES}


@pytest.mark.bom
def test_a_product_is_one_piece_with_one_row():
    """Every module is modelled somewhere, has a row with a price, and leaves its screws outside."""
    seen = set()
    for name in REAL:
        cfg = CFG.with_(electronics=name)
        found = [p for p in pieces(build_sorter(cfg)) if p.kind in MODULES]
        seen |= {p.kind for p in found}
        assert all(bom.own_row(p) == (MODULES[p.kind],) and not any(s.stock for s in p.solids) for p in found)
    assert seen == set(MODULES) and set(MODULES.values()) == set(bom.UNITS) | {"caster", "as5600_module", "v2_camera", "crank_arm", "rod_collar", "servo_horn"}
    with pytest.raises(ValueError, match="not a commercial module"):
        module("new_gadget", [])


@pytest.mark.export
def test_viewer_focuses_every_part_of_a_bom_row(variant):
    """`?focus=<row>` finds the same number of parts as the bill of materials marks in its picture."""
    scene = _scene(variant)[0]
    machine = [*scene["tree"][:-1], *_electronics()[0][CFG.electronics]["tree"]]
    names = {n for node in machine for path, _ in _tree_leaves(node) for n in path.split("/")}
    assert {k for k, _ in scene["tools"].values()} <= names  # the parts that loose tools are used on
    assert set(scene["tools"]) == {"drill_template_3mm", "calibration_3mm", "calibration_6mm"} | ({"table_sieve_3mm"} if variant != "c1_c4" else set())
    assert variant == "c1_c4" or {"cartridge_rear_hoop", "cartridge_rear_lock", "cartridge_back_cap"} <= names
    found = Counter(i for node in machine for _, leaf in _tree_leaves(node) for i in leaf.get("b", ()))
    qty = {r["id"]: r["qty"] for r in _bom(variant)["rows"]}
    assert set(found) <= set(qty)
    one_leaf = [k for k in found if not re.search(r"mm$|v2_c\d$", k)]
    assert {MODULES[k] for k in _module_kinds(PRESETS[variant])} <= set(one_leaf)
    assert len(one_leaf) > 50 and {k: found[k] for k in one_leaf} == {k: qty[k] for k in one_leaf}
    assert found["bin_45deg_3mm"] == 16 * 5 and found["bearing_6807"] == 2 and found["bearing_51107"] == 1 and found["v2_leds"] == 3
    assert {k for k in qty if k.startswith("e_")} - set(found) == {"e_mains", "e_din4_adapter", "e_wago_24v", "e_wire", "e_guard"} and found["v2_camera"] == 3
    assert found["caster"] == 4 and found["e_tmc2209"] == 5 and found["e_usb_panel"] == found["e_psu"] == found["e_fan"] == found["as5600_module"] == 1


@lru_cache(maxsize=1)
def _electronics():
    """The viewer's trees of every choice of electronics, without their meshes like `_scene`."""
    meshes = []
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(export, "_pack", lambda parts: {"v": repr([(s.kind, tuple(round(c, 2) for c in s.center())) for s in parts]), "ranges": [[0, 0, m] for m in {s.mat for s in parts}]})
        return viewer_electronics(meshes), meshes


@pytest.mark.export
def test_viewer_offers_every_choice_of_electronics(tmp_path):
    trees, meshes = _electronics()
    assert {k: v["name"] for k, v in trees.items()} == ELECTRONICS_CONFIGS and trees["none"]["tree"] == []
    rows = {}
    for name in REAL:
        (node,), cad = trees[name]["tree"], electronics_.build_electronics(CFG.with_(electronics=name))
        found = dict(_tree_leaves(node))
        assert node["n"] == "electronics" and len(found) == len(list(pieces(cad)))  # every name is its own
        many = {re.sub(r"(skr_pico|tmc2209)_\d$", r"\1", path.split("/")[-1]) for path, leaf in found.items() if len(meshes[leaf["m"]]["ranges"]) > 1}
        assert many <= set(MODULES) and {"power_supply", "buck_24v_5v", "C2_camera"} <= many
        assert all(("b" in leaf) != ("laptop_ref" in path) for path, leaf in found.items())
        rows[name] = {i for leaf in found.values() for i in leaf.get("b", ())}
    common = {"e_psu", "e_switch_fuse", "e_usb", "e_buck", "e_buck_servo", "e_fan", "v2_camera", "pcb_standoff", "electronics_box_3mm",
              "m3_cap_12", "m3_cap_16", "m3_cap_20", "m3_nut", "m3_washer", "m5_button_8", "m5_tnut", "m5_washer"}
    axes = common | {"e_board", "e_tmc2209", "e_pca9685"}
    assert rows == {"laptop_5axis": axes | {"e_usb_panel", "laptop_shelf_6mm", "m3_csk_16", "m5_csk_25", "m5_locknut"}, "opi_5axis": axes | {"e_opi5", "opi_box_3mm"},
                    "minipc_5axis": axes | {"e_minipc"}, "opi_dual_pico": common | {"e_opi5", "e_skr_pico", "opi_box_3mm"}}
    # what they share is stored once
    assert len(meshes) < sum(len(dict(_tree_leaves(t))) for v in trees.values() for t in v["tree"]) / 2
    write_viewer({}, meshes, tmp_path / "viewer.html", trees)
    assert "*/null" not in (tmp_path / "viewer.html").read_text(encoding="utf-8")
    # the page: its own row of buttons and its own parameter; a link to a part that is not there brings up electronics that have it
    assert PAGE.index('id="variants"') < PAGE.index('id="electronics"') < PAGE.index('id="views"')
    for wanted in ('q.get("electronics")', 'const COUNTED = "laptop_5axis"', "[COUNTED, ...Object.keys(ELECTRONICS)].find(", "if (wanted) openLink();", "applyFocus(false)"):
        assert wanted in PAGE, wanted


@pytest.mark.bom
def test_electronics_comparison_prices_every_choice():
    """By hand: a mounted board has four standoffs, screws and nuts, and eight washers. A cover of the Orange Pi is one bed of 3 mm and
    eight screws, the shelf of the laptop one of 6 mm and four of M5; its panel port has two of M3."""
    table = {c["id"]: c for c in bom.electronics_configs()}
    eur, mount = {k: v[1] for k, v in bom.UNITS.items()}, 4 * (0.08 + 0.05 + 0.02 + 2 * 0.01)
    shelf, cover = 2.0 + 4 * (0.10 + 0.08 + 0.02) + eur["e_usb_panel"] + 2 * (0.05 + 0.02 + 0.01), 1.2 + 8 * (0.05 + 0.02 + 0.01)
    assert {k: c["delta_eur"] for k, c in table.items()} == pytest.approx({
        "laptop_5axis": 0, "opi_5axis": eur["e_opi5"] + mount + cover - shelf, "minipc_5axis": eur["e_minipc"] - shelf,
        "opi_dual_pico": cover - shelf + eur["e_opi5"] + 2 * eur["e_skr_pico"] + mount - eur["e_board"] - 5 * eur["e_tmc2209"] - eur["e_pca9685"]}, abs=0.03)
    assert all(c[k] for c in table.values() for k in ("name", "host", "controller", "drivers", "note")) and "http" not in json.dumps(table)
    assert {k: c["sheets"] for k, c in table.items()} == {"laptop_5axis": ["laptop_shelf_6mm"], "opi_5axis": ["opi_box_3mm"], "minipc_5axis": [], "opi_dual_pico": ["opi_box_3mm"]}
    page = files("tinysorter_cad").joinpath("bom.html").read_text(encoding="utf-8")
    assert "Electronics configurations [E]" in page and "viewer.html?variant=${variant}&electronics=${c.id}" in page


@pytest.mark.bom
@pytest.mark.release
@pytest.mark.parametrize("name", REAL[1:])
def test_electronics_comparison_agrees_with_the_whole_list(monkeypatch, name):
    """The price differences are counted on the electronics alone; here on whole machines."""
    own = laser_sheets(STAVE)  # those of the machine and the feeder are the same for all of them
    sheets = {k: f for k, f in own.items() if k not in electronics_.SHEETS} | electronics_.electronics_sheets(STAVE.with_(electronics=name))
    monkeypatch.setattr(bom, "laser_sheets", lambda cfg: sheets)
    v, table = bom.variant_bom(STAVE.with_(electronics=name)), {c["id"]: c for c in bom.electronics_configs()}
    assert v["totals"]["eur"] - _bom(STAVE.feeder)["totals"]["eur"] == pytest.approx(table[name]["delta_eur"], abs=0.03)
    rows = {r["id"]: r["qty"] for r in v["rows"]}
    assert rows["e_psu"] == rows["electronics_box_3mm"] == rows["e_buck_servo"] == rows["e_fan"] == 1
    assert "e_usb_panel" not in rows and "laptop_shelf_6mm" not in rows and "m5_csk_25" not in rows and rows.get("opi_box_3mm", 0) == ("opi" in name)
    if name == "opi_5axis":  # the one sheet that no parts list has: its picture, its place and its marked parts
        cfg = STAVE.with_(electronics=name)
        sorter = build_sorter(cfg)
        monkeypatch.setattr(thumbs, "laser_sheets", lambda cfg: sheets)
        row = next(r for r in v["rows"] if r["id"] == "opi_box_3mm")
        ids = bom.row_ids(cfg, sorter)
        assert sum("opi_box_3mm" in i for i in ids) == 5 and "#b3261e" in thumbs.part_picture(cfg, row, [], [])[0]


@pytest.mark.export
def test_viewer_tree_is_the_assembly_tree(variant, tmp_path):
    scene, meshes = _scene(variant)
    assert [n["n"] for n in scene["tree"]] == [*SUBASSEMBLIES[:-1], "human_1600mm"]  # the page adds the electronics
    assert ("helix" in scene) == (variant != "c1_c4")
    assert "c" not in scene["tree"][-1]  # one leaf: the page hides it by its path

    def at(path):
        node = {"c": scene["tree"]}
        for name in path.split("/"):
            node = next(c for c in node["c"] if c["n"] == name)
        return node

    # 16 equal bins share the meshes of their five panels
    panels = {p["m"] for k in LEVELS for b in at(f"drum/level_{k}")["c"] if b["n"] != "hub"
              for p in b["c"]}
    assert len(panels) == 5
    path = tmp_path / "viewer.html"
    write_viewer({variant: scene}, meshes, path)
    page = path.read_text(encoding="utf-8")
    assert "*/null" not in page and set(re.findall(r"https?://[^\s\"'<>]+", page)) == {REPO_URL} and scene["name"] == FEEDER_NAMES[variant]
    # a machine that shares its sub-assemblies with another one adds next to nothing
    alone = path.stat().st_size
    write_viewer({variant: scene, "twin": scene}, meshes, path)
    assert 0 < path.stat().st_size - alone < 800  # its name, angles and the remarks on the loose tools


def _tree_leaves(node, path=""):
    path = f"{path}/{node['n']}"
    if "c" not in node:
        yield path, node
    for c in node.get("c", ()):
        yield from _tree_leaves(c, path)


@pytest.mark.export
def test_no_mixed_material_leaf_nodes(variant):
    """Every leaf of the viewer is one part of one material, or one product of `MODULES`, and the viewer, the CAD tree and so
    the GLB and STEP files have the same parts under names of their own."""
    (scene, meshes), cfg = _scene(variant), PRESETS[variant]
    (electric, more), sorter = _electronics(), build_sorter(cfg)
    found = [(path, leaf, meshes) for node in scene["tree"][:-1] for path, leaf in _tree_leaves(node)]
    found += [(path, leaf, more) for node in electric[cfg.electronics]["tree"] for path, leaf in _tree_leaves(node)]
    paths = [path for path, *_ in found]
    assert len(set(paths)) == len(paths), "two parts share a name, so they would toggle together"

    def parts(node, path=""):
        path = f"{path}/{node.label}"
        if not node.children or is_module(node):
            return {path: node}
        return {k: v for c in node.children for k, v in parts(c, path).items()}

    cad = {k: v for n in SUBASSEMBLIES for k, v in parts(sub(sorter, n)).items()}
    assert set(cad) == set(paths)
    for path, leaf, own in found:
        node = cad[path]
        if is_module(node):  # bought: nothing in it is made here, and its fasteners are leaves of their own beside it
            assert not any(s.stock or s.mat.startswith(("print", "ply", "board")) for s in leaves(node)), path
        else:
            assert not node.children and len(own[leaf["m"]]["ranges"]) == 1, path
    assert {n.kind for n in cad.values() if is_module(n)} == _module_kinds(cfg) >= {"caster", "as5600_module", "power_supply", "tmc2209", "C4_camera"}
    fabricated = [p for p, n in cad.items() if not is_module(n)]
    assert sum("caster_plate" in p for p in fabricated) == 8 and any("bearing_51107" in p for p in fabricated)


@pytest.mark.export
def test_viewer_mesh_cache_never_merges_different_parts():
    """The v0.2 bug: parts of equal size but another shape or colour were drawn as one mesh."""
    from tinysorter_cad.export import _pack
    twins = [part(box(0, 10, 0, 10, 0, 10), "a", "steel"), part(box(0, 10, 0, 10, 0, 10), "b", "ply"),
             part(box(0, 10, 0, 10, 0, 10) - cyl(2, -1, 11, 3, 5), "c", "steel"),
             part(box(0, 10, 0, 10, 0, 10) - cyl(2, -1, 11, 7, 5), "d", "steel")]
    packed = [json.dumps(_pack([s])) for s in twins]
    assert len(set(packed)) == 4


@pytest.mark.export
@pytest.mark.release
def test_viewer_moves_the_whole_linkage():
    """The page turns flap and horn about their own axes and shifts the pushrod; the same motion as
    in the CAD pose with the flap open."""
    scene = _scene(STAVE.feeder)[0]
    chute = next(n for n in scene["tree"] if n["n"] == "chute")
    linkage = {c["n"]: c for n in chute["c"] if n["n"] == "linkage_2" for c in n["c"]}
    flap = next(n for n in chute["c"] if n["n"] == "flap_2")
    assert flap["pivot"] != linkage["horn"]["pivot"] and linkage["horn"]["flap"] == flap["flap"] == 2

    def rod(open_flap):
        chute_ = sub(build_sorter(STAVE, open_flap=open_flap), "chute")
        return next(s for s in leaves(child(chute_, "linkage_2")) if s.label == "pushrod").center()

    moved = rod(2) - rod(None)
    assert [moved.X, moved.Z] == pytest.approx(linkage["pushrod"]["shift"], abs=1e-6)
    assert "parent.flap" in PAGE and "g.shift" in PAGE


@pytest.mark.export
@pytest.mark.release
def test_viewer_draws_every_part_where_the_cad_has_it(variant):
    meshes = []
    tree = viewer_scene(PRESETS[variant], meshes)["tree"]
    # 16 equal bins share the meshes of their five panels, and a mesh is of one colour
    drum = next(n for n in tree if n["n"] == "drum")
    leaves_ = [(path, leaf) for path, leaf in _tree_leaves(drum) if re.search(r"/bin_L\d_", path)]
    assert len(leaves_) == 16 * 5 and len({leaf["m"] for _, leaf in leaves_}) == 5
    for path, leaf in (found for node in tree[:-1] for found in _tree_leaves(node)):
        assert len(meshes[leaf["m"]]["ranges"]) == 1 or re.fullmatch(r"caster_\d|as5600_module|crank_arm|rod_collar|servo_horn", path.split("/")[-1]), path
    casters = [leaf["m"] for node in tree[:-1] for path, leaf in _tree_leaves(node) if re.search(r"/caster_\d$", path)]
    assert len(casters) == 4 and len(set(casters)) == 1  # one mesh, placed four times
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

    more = viewer_electronics(meshes)[CFG.electronics]["tree"]
    for name, node in zip(SUBASSEMBLIES, [*tree[:-1], *more], strict=True):
        check(node, sub(sorter, name), Location())


@pytest.mark.export
def test_build_all_exports_every_sheet_linked_by_index():
    """`build_all()` must include both shared machine sheets and preset feeder sheets (not skip machine DXFs)."""
    sheets = all_laser_sheets()
    expected = {n for cfg in PRESETS.values() for n in laser_sheets(cfg)} | {"opi_box_3mm"}
    assert set(sheets) == expected and len(sheets) == 30
    assert {"caster_plates_6mm", "electronics_plate_6mm", "bottom_deck_6mm",
            "chute_upper_3mm", "drill_template_3mm", "stave_helical_1_6mm"} <= set(sheets)


