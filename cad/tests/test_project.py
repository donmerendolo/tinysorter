"""Project-specific checks for tinysorter's current Phase-1 schematic architecture: given rules from ADR 0003 and testable consequences of docs/design-couplings.md (no forced 1:1 coupling-to-test mapping)."""

import subprocess
import sys
import time
from itertools import product
from math import cos, hypot, radians, sin, tan

import pytest
from build123d import Axis, Cone, Edge, Location, Plane, Pos, extrude

from machine import LEVELS, NAMES, cfg_of, of, solid, solids
from tinysorter_cad import analysis as an
from tinysorter_cad import feeder, frame, layout, mini_helical as mini, zones
from tinysorter_cad.assembly import build_sorter
from tinysorter_cad.bins import payload
from tinysorter_cad.channels import LENS, channel_center, exit_arc, travel
from tinysorter_cad.core import MID, MIN, box, cyl, leaves, polygon, prism
from tinysorter_cad.params import C3_TO_C4, SorterConfig

BEAM = (119.2, 8.0, 7.4)  # of the contract, not taken from the model


@pytest.fixture(params=NAMES)
def cfg(request) -> SorterConfig:
    return cfg_of(request.param)


# Kinematics & rotating drum ------------------------------------------------------------

def test_zero_rotating_wires_and_continuous_360(cfg):
    """Nothing electric is part of the drum, and nothing stops it: a whole turn is free, and the flag passes its sensor once in it."""
    drum = solids(cfg, "drum", angle=0.0)
    assert {s.mat for s in drum} == {"extrusion", "print", "ply", "cardboard"}
    assert {s.kind.split("_")[0] for s in drum} == {"shaft", "bottom", "top", "shelf", "bin"}
    low, high = build_sorter(cfg).children[1].joints["drum_axis"].angular_range
    assert high - low >= 360
    still = [s for s in solids(cfg, "frame", "shaft_and_drive", "chute", "keepouts") if s.bounding_box().min.Z < cfg.under_plate]
    hits = an.StaticSet(still).check_rotation(drum, range(0, 360, 15))
    assert hits == [], f"first at {hits[0][0]} deg, " + an.format_clashes([s.moved(Location((0, 0, 0), (0, 0, hits[0][0]))) for s in drum], still)
    b = of(solids(cfg, "shaft_and_drive"), "index_sensor")[0].bounding_box()
    slot = box(b.min.X, b.max.X, b.min.Y, b.max.Y, b.max.Z - 1, b.max.Z)
    assert [hit[0] for hit in an.StaticSet([solid(slot)]).check_rotation(of(drum, "bottom_journal"), range(0, 360, 15))] == [60]


# V2 channels ---------------------------------------------------------------------------

@pytest.mark.parametrize("drop", [80.0, 100.0])
def test_untouched_v2_channels_c3_c4_and_travel(drop):
    """Sizes and distances of the V2 parts, and a ball of 40 mm that leaves the helix and lands in C3, at either height of C3: the drop is one number."""
    base = cfg_of("desktop_2lvl")
    cfg = base.with_(c3_drop=drop)
    c3, c4 = channel_center(cfg, "C3"), channel_center(cfg, "C4")
    assert c3.Z == drop and c4.Z == 0
    assert hypot(c3.X - c4.X, c3.Y - c4.Y) == pytest.approx(200.5) and C3_TO_C4 == 200.5
    parts = [s.moved(Location((0, 0, cfg.feeder_plate_top))) for s in leaves(feeder.build_feeder(cfg))]
    channels, others = of(parts, "C3_", "C4_"), [s for s in parts if not s.kind.startswith(("C3_", "C4_"))]
    for name, c in (("C3", c3), ("C4", c4)):
        b = of(channels, f"{name}_stator")[0].bounding_box()
        assert (b.size.Z, b.min.Z) == (pytest.approx(69), pytest.approx(cfg.feeder_plate_top + c.Z))
        assert max(abs(v.X - c.X) ** 2 + (v.Y - c.Y) ** 2 for v in of(channels, f"{name}_stator")[0].vertices()) == pytest.approx(120**2, rel=1e-6)
    assert an.ball_passage(an.ball_path_discharge(cfg, 40), 40, channels)[0] == []
    lip = mini.lip(cfg)
    assert 99 < hypot(lip.X - c3.X, lip.Y - c3.Y) < 117 - 5  # over the outer groove
    assert travel(cfg, "C3", (lip.X, lip.Y)) >= 170 and 200 <= travel(cfg, "C4") <= 250
    assert an.interferences([s for s in others if s.kind != "helical_barrel"], channels) == []


# Piece flow, sealing & 1x15 beam envelope ----------------------------------------------

def test_c4_exit_arc_100pct_in_shaft(cfg):
    """All of the 44 deg exit lies over the clear shaft, and the hole of the plate shows neither the end of a closed flap, nor the sill, nor its lip, nor a bin."""
    corners = frame.opening(cfg)
    arc = min(exit_arc(cfg).faces().filter_by(Plane.XY), key=lambda f: f.center().Z)
    assert arc.area == pytest.approx(radians(44) / 2 * (117.0**2 - 102.5**2), rel=1e-3)
    hole = Pos(0, 0, arc.center().Z) * polygon(corners)
    assert sum(f.area for f in arc.intersect(hole)) == pytest.approx(arc.area, rel=1e-6)
    a = radians(cfg.chute_angle)
    assert min(x * cos(a) + y * sin(a) for x, y in corners) >= cfg.hinge(1)[0] - cfg.flap_barrel + cfg.flap_panel + 1.0

    def shaft(low):
        """Under the hole, as far out as the outer wall, which under the lowest flap leans in by 15 deg."""
        block = Pos(0, 0, low) * extrude(polygon(corners), amount=cfg.feeder_plate_top - low)
        if low >= cfg.taper_top:
            return [solid(block)]
        leaning = prism([(300, low - 1), (cfg.chute_far - (cfg.taper_top - low + 1) * tan(radians(15)), low - 1), (cfg.chute_far, cfg.taper_top), (300, cfg.taper_top)], Plane.XZ, 200, both=True)
        return [solid(block - leaning.moved(Location((0, 0, 0), (0, 0, cfg.chute_angle))))]

    # clear from the plate to the barrel of the closed flap, and on past sill, lip and bins, where only the round barrel and the funnel stand in it
    assert an.interferences(shaft(cfg.hinge(1)[1] + cfg.flap_barrel + 1), solids(cfg, "drum", "chute", "frame")) == []
    assert an.interferences(shaft(cfg.lip(1)[1]), of(solids(cfg, "drum", "chute", "frame"), "bin", "shelf", "chute_body", "hood", "feeder_plate")) == []
    assert an.interferences(shaft(cfg.lip(1)[1] - 30), solids(cfg, "drum")) == []
    probe = of(solids(cfg, "flow_probes"), "probe_c4_exit_arc")
    assert an.interferences(probe, solids(cfg)) == []


def test_closed_flap_1_seals_level_1(cfg):
    """What falls down the shaft finds no way sideways into level 1, whose window the closed flap covers from its sill to the feeder plate."""
    back = Location((0, 0, 0), (0, 0, -cfg.chute_angle))
    parts = [s.moved(back) for s in solids(cfg, "chute", "frame")]
    (flap,), (body,), (plate,) = of(parts, "flap_panel_1"), of(parts, "chute_body"), of(parts, "feeder_plate")
    f, w = flap.bounding_box(), cfg.half_width(1)
    assert 0 < cfg.under_plate - f.max.Z <= 2.5
    x_shaft, x_bin = (cfg.hinge(1)[0] + cfg.flap_barrel + cfg.chute_far) / 2, cfg.lip(1)[0]
    # one flat face without a hole, from side to side and from below the root of the lip up: it stops every level line across it
    seal = max(flap.faces().filter_by(Axis.X), key=lambda face: face.area)
    b = seal.bounding_box()
    assert b.size.Y >= 2 * (w - cfg.flap_side_gap) - 1e-6 and b.min.Z < cfg.ramp_z(1, cfg.chute_near + cfg.chute_wall) - 2 and b.max.Z >= cfg.under_plate - 2.5
    assert seal.area == pytest.approx(b.size.Y * b.size.Z, rel=1e-6)
    low = cfg.lip(1)[1] + 0.5
    for y, k in product((1 - w, 0, w - 1), range(6)):  # and so do flap and sill together, down to the lip
        z = low + (f.max.Z - 0.5 - low) * k / 5
        probe = Edge.make_line((x_shaft, y, z), (x_bin, y, z))
        assert flap.intersect(probe) or body.intersect(probe), (y, z)
    # over its end only a slit is left, and the plate reaches over it
    assert an.filled(plate, [solid(box(f.min.X, f.min.X + cfg.flap_panel, 3 - w, w - 3, cfg.under_plate + 0.5, cfg.feeder_plate_top - 0.5))])
    assert an.interferences([body], [flap]) == []
    # the outer wall is closed: flat behind every flap, and leaning in from there to the last ramp
    x, low = cfg.chute_far, cfg.ramp_z(cfg.levels, cfg.chute_far)
    assert an.filled(body, [solid(box(x + 0.1, x + cfg.chute_wall - 0.1, -24, 24, cfg.taper_top, cfg.under_plate - 0.1))])
    in_, out = ((cfg.taper_top - low) * tan(radians(15)) - d for d in (0.1, 3.0))
    assert an.filled(body, [solid(prism([(x - in_, low), (x + 0.1, cfg.taper_top - 0.1), (x + 3.0, cfg.taper_top - 0.1), (x - out, low)], Plane.XZ, 24, both=True))])
    # open, the end of every flap lies over the root of its lip, and all of it over the leaning wall: no gap to fall into
    for level in range(1, cfg.levels):
        turned = [s.moved(back) for s in solids(cfg, "chute", flap=level)]
        end = of(turned, f"flap_panel_{level}")[0].bounding_box()
        assert end.min.X <= cfg.chute_near + cfg.chute_wall - 2.0 and x - 1.5 <= end.max.X < x
        assert max(v.Z for v in of(turned, f"flap_panel_{level}")[0].vertices() if v.X > x - 8) > cfg.taper_top


@pytest.mark.parametrize("name,level", LEVELS)
def test_ball_passage_all_levels(name, level):
    """64 mm for the levels with a flap and 40 mm for the lowest, which takes everything if the power fails."""
    cfg = cfg_of(name)
    last = level == cfg.levels
    size = 40.0 if last else 64.0
    assert zones.ball_size(cfg, level) == size
    path = zones.ball_path(cfg, level, size)
    hits, gap = an.ball_passage(path, size, solids(cfg, "drum", "chute", "frame", angle=cfg.index_deg(level), flap=None if last else level))
    assert hits == [] and gap >= 0
    assert path[-1].Z == pytest.approx(cfg.level_z(level) + 3 + size / 2, abs=0.2)  # on the floor of its bin


def test_beam_1x15_enters_flat_and_lies_flat_in_l1(cfg):
    assert an.beam_spare(cfg, BEAM) >= 15
    probes = solids(cfg, "flow_probes", angle=cfg.index_deg(1))
    (entry,), (inside,) = of(probes, "probe_beam_1x15_entry"), of(probes, "probe_beam_1x15_bin1")
    for beam in (entry, inside):
        assert beam.volume == pytest.approx(BEAM[0] * BEAM[1] * BEAM[2]) and beam.bounding_box().size.Z == pytest.approx(BEAM[2])  # no tilt
    static = an.StaticSet(solids(cfg, "drum", "chute", "frame", angle=cfg.index_deg(1)))
    assert static.interferences([entry.moved(Location((0, 0, -dz))) for dz in (0, 12, 60)]) == []  # in the plate, and on in the shaft
    assert static.interferences([inside]) == []
    assert static.interferences([inside.moved(Location((0, 0, -0.2)))])  # it lies on the floor


# Bin grading & capacities --------------------------------------------------------------

def test_bin_counts_and_volumes(cfg):
    want = {2: ((8, 16), 24, (0.4, 0.25)), 3: ((8, 12, 16), 36, (0.4, 0.25, 0.2))}[cfg.levels]
    assert (cfg.bin_counts, cfg.bin_count) == want[:2]
    drum = solids(cfg, "drum")
    for level, (n, litres) in enumerate(zip(cfg.bin_counts, want[2]), start=1):
        assert len([s for s in drum if s.label.startswith(f"bin_L{level}_")]) == n
        assert payload(cfg, level).volume / 1e6 >= litres
    for counts in ((8,), (8, 8), (16, 12, 8), (8, 10, 16)):
        with pytest.raises(ValueError):
            SorterConfig(bin_counts=counts)


# Envelopes & PSU safety ----------------------------------------------------------------

def test_desktop_footprint_and_fabrication_envelopes(cfg):
    zone, bars = solids(cfg, "keepouts"), [s for s in solids(cfg) if s.mat == "extrusion"]
    sorter = build_sorter(cfg, 0.0)  # after `solids`, which poses the machine again
    b, high = an.envelope(sorter), {2: 662, 3: 778}[cfg.levels]
    assert b.size.X <= 512 and b.size.Y <= 395 + 1e-6 and b.max.Z <= high and b.min.Z == pytest.approx(cfg.feet)
    inside = [s for s in zone if s.kind != "keepout_bin_pullout"]  # what is reserved does not widen the machine
    assert all(s.bounding_box().min.X >= cfg.frame_x[0] - 1e-6 and s.bounding_box().max.X <= cfg.frame_x[1] and s.bounding_box().max.Y <= cfg.frame_y for s in inside)
    assert len(bars) == 4 + 4 + 5 + 1
    for s in bars:
        long = max(s.bounding_box().size)
        assert long == pytest.approx(round(long), abs=1e-6) and s.volume == pytest.approx(400 * long)  # sawn, and nothing more
    for size in (*an.chute_halves(cfg, sorter), an._size(mini.barrel())):
        assert max(size) <= 220, size
    for size in an.plate_halves(cfg, sorter):
        assert max(size) <= 400 and sorted(size)[1] <= 300, size
    psu, = of(zone, "keepout_psu")
    assert [round(v, 3) for v in psu.bounding_box().size] == [35, 67, 167 + 2 * 15]
    assert an.psu_cuts(sorter) == 0


# Shifted post & core-mounted drive ------------------------------------------------------

def test_shifted_post_makes_way_for_the_chute(cfg):
    parts = solids(cfg)
    post, = (s for s in of(parts, "post") if s.bounding_box().max.X == pytest.approx(115.5))
    beam, = (s for s in of(parts, "top_beam") if s.bounding_box().max.X == pytest.approx(282.5) and s.bounding_box().min.Y > 0)
    b, t = post.bounding_box(), beam.bounding_box()
    assert (t.size.X, b.min.Y, b.max.Y, b.max.Z) == (pytest.approx(480), pytest.approx(177.5), pytest.approx(197.5), pytest.approx(t.min.Z)) and t.max.Z == pytest.approx(cfg.under_plate)
    body = of(parts, "chute_body", "hood_visor", "flap_panel")
    assert an.clearance_between([post], solids(cfg, "drum"))["distance_mm"] >= 10
    assert an.clearance_between([post], body)["distance_mm"] >= 30
    assert an.clearance_between([beam], body)["distance_mm"] >= 3
    servos = [s.moved(Location((0, 0, 0), (0, 0, -cfg.chute_angle))).bounding_box() for s in of(solids(cfg, "keepouts"), "keepout_servo")]
    assert servos and all(s.max.Y <= -cfg.chute_lower / 2 for s in servos)  # on the inner side of the chute


def test_drive_hangs_in_the_core_of_the_drum(cfg):
    """Motor, coupler and upper bearing hang one under the other under a whole plate, clear of all that turns, and of C4's own motor above."""
    parts, under = solids(cfg), cfg.under_plate
    (motor,), (coupler,), (mount,), (plate,), (above,) = (of(parts, k) for k in ("nema17_pg5", "drive_coupler", "upper_mount", "feeder_plate", "C4_nema17"))
    bearing = max(of(parts, "bearing_6204"), key=lambda s: s.bounding_box().max.Z)
    spans = [(s.bounding_box().min.Z - under, s.bounding_box().max.Z - under) for s in (motor, coupler, bearing)]
    assert spans == [pytest.approx(v, abs=1e-6) for v in ((-60, 0), (-84, -60), (-102, -88))]
    bins = of(parts, "bin_45")
    assert max(s.bounding_box().max.Z for s in bins) <= motor.bounding_box().min.Z - 1 + 1e-6
    top = max(of(parts, "shelf"), key=lambda s: s.bounding_box().max.Z)
    assert an.clearance_between([mount], bins[:2])["distance_mm"] >= 6 - 1e-6  # a round neck: every bin is as far
    assert bearing.bounding_box().min.Z == pytest.approx(mount.bounding_box().min.Z) and mount.bounding_box().min.Z - top.bounding_box().max.Z >= 50
    assert an.clearance_between([motor], of(parts, "gantry_beam"))["distance_mm"] == 7
    assert an.clearance_between([motor], [above])["distance_mm"] >= cfg.feeder_plate_thickness
    assert sum(len(f.inner_wires()) for f in plate.faces().filter_by(Plane.XY)) == 2  # the hole over the chute alone, on both sides
    # the seat holds the bearing all round, and nothing of the mount touches motor or coupler from the side
    assert an.interferences([solid(cyl(24, under - 101, under - 89) - cyl(23, under - 102, under - 88))], [mount])
    assert an.interferences([solid(cyl(14.5, under - 87, under - 60.5)), solid(box(-22.5, 22.5, -22.5, 22.5, under - 59.5, under - 1))], [mount]) == []


# Systemic budget & layout pre-checker --------------------------------------------------

def test_systemic_budget_motors_servos_torque_tipping(cfg):
    parts = solids(cfg)
    motors = [s.kind for s in parts if s.mat in ("motor", "gearmotor")]
    assert sorted(motors) == ["C3_nema17", "C4_nema17", "helical_nema17", "nema17_pg5"]
    assert len(of(solids(cfg, "keepouts"), "keepout_servo")) == cfg.levels - 1 <= 2
    drum, helix = an.drum_drive(cfg, an.loaded_inertia(cfg)), an.gear_drive(cfg)
    assert drum["margin"] >= 3 and helix["nema17_margin"] >= 2.5 and helix["least_roller_load_n"] > 0
    assert helix["litres_to_the_lip"] == pytest.approx(1.49, abs=0.01)
    # it tips over the line from the +X -Y post to the shifted one, which is much nearer than a rectangle would say
    props = an.mass_props(parts)
    tips, c = an.tipping(cfg, props, cfg.feeder_plate_top), props.cog
    slanted = (375 * (272.5 - c.X) - 167 * (c.Y + 187.5)) / hypot(375, 167)
    assert tips["edge_margin_mm"] == pytest.approx(slanted, abs=0.06) and 100 < slanted < 187.5 - abs(c.Y)
    outside = an.MassProps(1.0, (230.0, 150.0, 0.0))  # in the corner that has no foot, though inside the rectangle
    assert an.tipping(cfg, outside, 1.0)["edge_margin_mm"] < 0
    # both cameras see their rotor out to a radius of 85 mm, past ring, mast and barrel
    for name in ("C3", "C4"):
        assert len(of(parts, f"{name}_camera_ring")) == 1
        c = channel_center(cfg, name) + (0, 0, cfg.feeder_plate_top)
        sight = Pos(c.X, c.Y, c.Z + 70) * Cone(85, 7, LENS - 70.5, align=(MID, MID, MIN))
        assert an.interferences([solid(sight)], [s for s in parts if s.kind != f"{name}_camera"]) == [], name


def test_layout_checker_matches_cad(cfg):
    """The numbers that `check-layout` works out from the parameters are those of the solids."""
    name, back = next(n for n in NAMES if cfg_of(n) is cfg), Location((0, 0, 0), (0, 0, -cfg.chute_angle))
    found = layout.check(name)
    assert found["ok"]
    parts = {s.label: s for s in solids(cfg)}
    turned = {k: parts[k].moved(back) for k in ("feeder_plate", "flap_panel_1", "chute_body")}

    def near(a, b, by=0.02):
        assert list(a) == pytest.approx(list(b), abs=by)

    arc = exit_arc(cfg).moved(back).bounding_box()
    near((*found["c4_exit_arc_mm"]["x"], *found["c4_exit_arc_mm"]["y"]), (arc.min.X, arc.max.X, arc.min.Y, arc.max.Y))
    hole = max((w for f in turned["feeder_plate"].faces().filter_by(Plane.XY) for w in f.inner_wires()), key=lambda w: w.length).bounding_box()
    near((*found["c4_exit_arc_mm"]["opening_x"], *found["c4_exit_arc_mm"]["opening_y"]), (hole.min.X, hole.max.X, hole.min.Y, hole.max.Y))
    # a ball as wide as a drill rod, straight down between rotor, stator and plate: it just passes, and a little more does not
    ball, (x, y) = found["vertical_ball_under_c4_mm"]["diameter"], found["vertical_ball_under_c4_mm"]["at"]
    px, py = cfg.from_chute(x, y)
    around = [parts[k] for k in ("feeder_plate", "C4_stator", "C4_rotor")]
    rod = [solid(cyl(ball / 2 + more, cfg.under_plate, cfg.feeder_plate_top + 60, px, py)) for more in (-0.05, 0.25)]
    assert an.interferences(rod[:1], around) == [] and an.interferences(rod[1:], around)
    # the beam in the hole, by its free way along X and Y, and in the bin
    entry, = of(solids(cfg, "flow_probes"), "probe_beam_1x15_entry")
    b = entry.moved(back).bounding_box()
    near((found["beam_1x15_mm"]["entry_margin_x"],) * 2, (b.min.X - hole.min.X, hole.max.X - b.max.X))
    near((found["beam_1x15_mm"]["entry_margin_y"],) * 2, (b.min.Y - hole.min.Y, hole.max.Y - b.max.Y))
    near([found["beam_1x15_mm"]["bin_l1_spare"]], [an.beam_spare(cfg)])
    flap = turned["flap_panel_1"].bounding_box()
    near([found["closed_flap_1_gap_mm"]], [cfg.under_plate - flap.max.Z])
    x = max(e.bounding_box().max.X for e in turned["flap_panel_1"].edges())
    near([found["shaft_behind_flap_1_mm"]], [cfg.chute_far - max(x, flap.max.X)], 0.05)
    gaps, posts = found["corner_mm"], [s for s in parts.values() if s.kind == "post"]
    post = min(posts, key=lambda s: abs(s.bounding_box().center().X - cfg.corner_post_x))
    beam = max((s for s in parts.values() if s.kind == "top_beam"), key=lambda s: s.bounding_box().center().Y + s.bounding_box().max.X)
    shelf, body = next(s for s in parts.values() if s.kind == "shelf"), parts["chute_body"]
    near(gaps.values(), [an.clearance_between([a], [b])["distance_mm"] for a, b in ((post, shelf), (beam, body), (post, body))])
    assert found["vertical_ball_under_c4_mm"]["diameter"] >= 56
    helix, h = an._boxes([parts["helical_barrel"].moved(Location((0, 0, -cfg.feeder_plate_top)))])[0][0].bounding_box(), found["mini_helical_mm"]
    near((*h["x"], *h["y"], *h["z_over_plate"]), (helix.min.X, helix.max.X, helix.min.Y, helix.max.Y, helix.min.Z, helix.max.Z), 0.05)
    cuts = {}
    for s in parts.values():
        if s.mat == "extrusion":
            key = s.kind, round(max(s.bounding_box().size), 4)
            cuts[key] = cuts.get(key, 0) + 1
    assert {(c["part"], c["mm"]): c["count"] for c in found["cuts_2020"]} == cuts
    e = an.envelope(build_sorter(cfg, 0.0))
    near(found["envelope_mm"], (e.size.X, e.size.Y, e.max.Z), 0.05)
    assert found["feeder_plate_top_mm"] == pytest.approx(turned["feeder_plate"].bounding_box().max.Z)


def test_layout_checker_needs_no_kernel():
    """Half a second, and neither build123d nor the kernel is imported."""
    code = ("import sys; from tinysorter_cad.cli import main; main(['check-layout']); "
            "sys.exit(bool({'build123d', 'nanocct', 'numpy'} & set(sys.modules)))")
    start = time.perf_counter()
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, check=False)
    assert done.returncode == 0, done.stderr
    assert time.perf_counter() - start < 2  # 0.1 s on its own; loose, for a busy machine
