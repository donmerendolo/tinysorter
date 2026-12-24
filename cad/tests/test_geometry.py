"""Checks on the real solids: interference, clearances, retention, physics and exports."""

import json
import re
import struct
from importlib.resources import files
from itertools import combinations

import ezdxf
import pytest
from build123d import Axis, Box, Location, Pos, import_step

from tinysorter_cad import analysis
from tinysorter_cad.assembly import SUBASSEMBLIES, build_sorter, sub
from tinysorter_cad.bins import (
    bin_centers, bin_panels, bin_solids, bottom_spec, export_bin_dxf, flat_sheet, payload,
    upper_spec,
)
from tinysorter_cad.chute import build_chute, hinge, set_flaps
from tinysorter_cad.core import box, cyl, leaves
from tinysorter_cad.drum import hub
from tinysorter_cad.export import export_glb, export_step_file
from tinysorter_cad.feeder import tube_frame
from tinysorter_cad.params import PRESETS, SorterConfig

CFG = PRESETS["c1_c4"]
STATIONARY = [n for n in SUBASSEMBLIES if n != "drum"]


def solids(sorter, *names):
    return [s for n in names for s in leaves(sub(sorter, n))]


def by_label(node, label):
    return next(s for s in leaves(node) if s.label == label)


@pytest.fixture(scope="session", params=list(PRESETS))
def variant(request):
    return request.param


# Interference ------------------------------------------------------------

@pytest.mark.parametrize("flap", [None, 1, 2, 3])
@pytest.mark.parametrize("angle", [0, 7.5, 15, 22.5, 45])
def test_drum_never_touches_the_fixed_machine(angle, flap):
    sorter = build_sorter(CFG, angle, flap)
    assert analysis.interferences(solids(sorter, "drum"), solids(sorter, *STATIONARY)) == []


def test_interference_check_detects_a_real_clash():
    """Positive control. At 22.5 deg the bin walls point at the chute, 6 mm away."""
    sorter = build_sorter(CFG, 22.5)

    def hits(shift):
        chute = [s.moved(Location((-shift, 0, 0))) for s in solids(sorter, "chute")]
        return {b for _, b, _ in analysis.interferences(solids(sorter, "drum"), chute)}

    assert hits(5) == set()
    assert "chute_inner_wall" in hits(7)


def test_joint_really_turns_the_drum():
    def spot(angle):
        drum = sub(build_sorter(CFG, angle), "drum")
        return next(s for s in leaves(drum) if s.label == "bin_peg").center()

    start = spot(0)
    assert (start.rotate(Axis.Z, 22.5) - spot(22.5)).length < 1e-6
    assert (start - spot(22.5)).length > 90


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
    assert local.min.Z > 0 and local.max.Z < cfg.tube_length
    rod = cyl(bore - 0.01, 0, cfg.tube_length).moved(frame)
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


@pytest.mark.parametrize("angle", [45, 60, 90])
def test_bottom_bin_panels_fit_together(angle):
    parts = bin_solids(CFG, bottom_spec(CFG.with_(bottom_bin_angle=angle)))
    for i, s in enumerate(parts):
        assert analysis.interferences([s], parts[i + 1:]) == []


# Bin retention -----------------------------------------------------------

def _shifted_bin(out, up):
    turn = Location((0, 0, 0), (0, 0, bin_centers(45)[0])) * Location((out, 0, up))
    return [s.moved(turn) for s in bin_solids(CFG, upper_spec(CFG, 45))]


def test_hooks_hold_until_the_bin_is_lifted():
    fixed = list(leaves(hub(CFG)))
    for up in (0, 5):
        hits = analysis.interferences(_shifted_bin(4, up), fixed)
        assert any("hook_ring" in b for _, b, _ in hits), f"free to slide out at lift {up}"
    for out in (0, 4, 30, 90):
        assert analysis.interferences(_shifted_bin(out, 8), fixed) == []
    assert 6 <= CFG.hook_drop <= 8


def test_there_is_headroom_to_lift_a_bin():
    above = [s.moved(Location((0, 0, CFG.level_pitch))) for s in leaves(hub(CFG))]
    above += [s.moved(Location((0, 0, CFG.level_pitch))) for s in _shifted_bin(0, 0)]
    assert analysis.clearance(_shifted_bin(0, 8), above) > 5


def test_bin_weight_rests_on_the_ledge_not_on_the_hook():
    parts, ring = _shifted_bin(0, 0), by_label(hub(CFG), "hub_hook_ring")
    ledge = by_label(hub(CFG), "hub_ledge")
    assert analysis.clearance(parts, [ledge]) < 1e-6
    sides = [s for s in parts if s.label.startswith("side")]
    assert all(s.moved(Location((0, 0, -0.4))).distance_to(ring) > 0 for s in sides)


# Chute -------------------------------------------------------------------

def test_chute_is_a_straight_90_mm_column_down_to_the_bottom_bin():
    """No narrowing with every flap closed, and nothing but the bin floor below."""
    sorter = build_sorter(CFG)
    h, x = CFG.chute_inner / 2 - 0.05, CFG.chute_x
    floor = CFG.deck_top + CFG.bin_floor_z + CFG.ply + 0.05
    column = box(x - h, x + h, -h, h, floor, CFG.feeder_plate_top)
    column.label = "stream"
    everything = solids(sorter, "frame", "shaft_and_drive", "drum", "chute")
    assert analysis.interferences([column], everything) == []
    below = column.moved(Location((0, 0, -1)))
    below.label = "stream"
    assert {b for _, b, _ in analysis.interferences([below], everything)} == {"floor", "bin_peg"}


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
    front = by_label(sub(sorter, "drum"), "front_1")
    panel = next(p for p in bin_panels(CFG, upper_spec(CFG, 45)) if p.name == "front_1")
    assert front.volume == pytest.approx(panel.solid(CFG.ply).volume)
    wall_face = panel.solid(CFG.ply).bounding_box().max.X
    tip = by_label(sub(sorter, "chute"), "window_lip_2").bounding_box().min.X
    assert 10 <= wall_face - tip <= 15
    # the chute mouth dips below the rim of the bottom bin
    rim = max(s.bounding_box().max.Z for s in solids(sorter, "drum") if s.label == "front_1"
              and s.center().Z < CFG.lowest_upper_z)
    assert 10 <= rim - sub(sorter, "chute").bounding_box().min.Z <= 15


def test_running_clearance():
    for angle in (0, 11.25, 22.5):
        sorter = build_sorter(CFG, angle, 2)
        assert analysis.clearance(solids(sorter, "drum"), solids(sorter, "chute"), 6) >= 2.5


def test_45_deg_mouth_clears_the_chute_by_20_mm_per_side():
    assert analysis.bin_mouth(CFG)["margin_vs_96mm_chute"] >= 20


# Shaft and frame ---------------------------------------------------------

def test_2020_shaft_passes_through_the_6806_bearing():
    sorter = build_sorter(CFG)
    shaft = by_label(sorter, "shaft_2020")
    bearing = by_label(sorter, "bearing_6806")
    corner = max((p.X**2 + p.Y**2) ** 0.5 for p in shaft.vertices())
    assert CFG.ext * 2**0.5 == pytest.approx(28.28, abs=0.01)
    assert 2 * corner <= CFG.ext * 2**0.5 < CFG.bearing_id
    assert shaft.bounding_box().max.Z > bearing.bounding_box().max.Z
    assert by_label(sorter, "top_collar").distance_to(bearing) == pytest.approx(0.05, abs=0.01)


def test_base_covers_the_drum():
    sorter = build_sorter(CFG)
    drum, frame = sub(sorter, "drum").bounding_box(), sub(sorter, "frame").bounding_box()
    assert 2 * CFG.frame_half >= 2 * CFG.bottom_ring_outer_radius
    assert frame.min.X < drum.min.X and frame.max.Y > drum.max.Y


# Configuration -----------------------------------------------------------

def test_bin_grid():
    assert CFG.bin_count == 32
    assert CFG.with_(upper_bin_angles=(45, 60, 90)).bin_count == 8 + 6 + 4 + 8
    for angle in (45, 60, 90):
        walls = [c + angle / 2 for c in bin_centers(angle)]
        assert all((w - 22.5) % 15 == pytest.approx(0) for w in walls)
    assert 0 in bin_centers(45)
    with pytest.raises(ValueError):
        SorterConfig(upper_bin_angles=(30, 45, 45))


def test_smaller_bottom_ring_still_builds_without_direct_drop():
    small = CFG.with_(bottom_ring_outer_radius=240)
    assert CFG.direct_drop and not small.direct_drop
    sorter = build_sorter(small, open_flap=3)
    assert analysis.interferences(solids(sorter, "drum"), solids(sorter, *STATIONARY)) == []


# Physics -----------------------------------------------------------------

def test_mass_properties_against_a_hand_calculation():
    props = analysis.solid_props(Pos(100, 0, 0) * Box(30, 40, 50), 1000)
    assert props.mass == pytest.approx(0.06)
    assert props.inertia_z == pytest.approx(0.06 * ((0.03**2 + 0.04**2) / 12 + 0.1**2))


def test_payload_stays_inside_the_bin():
    for spec in (upper_spec(CFG, 45), upper_spec(CFG, 90), bottom_spec(CFG)):
        heap = payload(CFG, spec)
        heap.label = "lego"
        assert analysis.interferences([heap], bin_solids(CFG, spec)) == []


def test_report(variant):
    r = analysis.report(variant)
    assert r["loading_mouth_height_mm"] == pytest.approx(
        {"c1_c4": 1170, "helical": 740}[variant], abs=20)
    assert r["nema23_margin_loaded"]["180deg_2s"] >= 2
    assert r["drum_mass_loaded_kg"] < 22.7  # 200 mm Lazy Susan rating
    for case in ("tipping_empty", "tipping_worst_single_column"):
        assert r[case]["edge_margin_mm"] > 100
    assert r["all_new_printed_parts_fit_220mm"]


# Manufacturing and exports -----------------------------------------------

def test_bin_dxf(tmp_path):
    path = tmp_path / "bin.dxf"
    faces = export_bin_dxf(CFG, path)
    doc = ezdxf.readfile(path)
    entities = list(doc.modelspace())
    assert len(entities) > 100 and {e.dxf.layer for e in entities} == {"CUT"}
    points = [p for e in entities if e.dxftype() == "LINE" for p in (e.dxf.start, e.dxf.end)]
    for axis in range(2):
        values = [p[axis] for p in points]
        assert 200 < max(values) - min(values) <= 300
    assert {f.label for f in faces} == {p.name for p in bin_panels(CFG, upper_spec(CFG, 45))}
    for a, b in combinations(faces, 2):
        assert a.distance_to(b) > 2


def test_kerf_grows_outlines_and_shrinks_slots():
    spec = upper_spec(CFG, 45)
    nominal = {f.label: f for f in flat_sheet(CFG, spec, kerf=0)}
    for face in flat_sheet(CFG, spec, kerf=0.2):
        plain = nominal[face.label]
        assert face.bounding_box().size.X == pytest.approx(plain.bounding_box().size.X + 0.2, abs=0.01)
        length = sum(w.length for w in plain.wires())
        assert face.area - plain.area == pytest.approx(0.1 * length, rel=0.02)


def test_step_export_is_ap242_and_reads_back(tmp_path):
    path = tmp_path / "chute.step"
    chute = sub(build_sorter(CFG), "chute")
    export_step_file(chute, path)
    assert "AP242_MANAGED_MODEL_BASED_3D_ENGINEERING" in path.read_text()[:2000]
    back = import_step(path)
    assert "window_lip_1" in {s.label for s in leaves(back)}
    assert back.volume == pytest.approx(sum(s.volume for s in leaves(chute)), rel=1e-6)
    assert (back.bounding_box().center() - chute.bounding_box().center()).length < 0.01


def test_glb_keeps_names_and_colours(tmp_path):
    path = tmp_path / "sorter.glb"
    export_glb(build_sorter(CFG), path)
    raw = path.read_bytes()
    gltf = json.loads(raw[20:20 + struct.unpack("<I", raw[12:16])[0]])
    names = {n.get("name") for n in gltf["nodes"]}
    assert {*SUBASSEMBLIES, "bin_L1_1", "window_lip_1"} <= names
    assert len(gltf["materials"]) >= 10


def test_viewer_has_no_external_resources():
    page = files("tinysorter_cad").joinpath("viewer.html").read_text(encoding="utf-8")
    assert not re.search(r"https?://|src=|@import|fetch\(", page)
    assert page.count("/*SCENES*/null") == 1
