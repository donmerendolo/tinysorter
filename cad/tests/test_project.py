"""Project-specific checks for tinysorter's current Phase-1 schematic architecture: given rules from ADR 0003 and testable consequences of docs/design-couplings.md (no forced 1:1 coupling-to-test mapping)."""

import subprocess
import sys
import time
from itertools import product
from math import acos, cos, degrees, hypot, radians, sin, tan

import pytest
from build123d import Axis, Cone, Edge, GeomType, Location, Plane, Pos, Vector, Wire

from machine import FLAPS, LEVELS, NAMES, cfg_of, of, solid, solids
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
    z = arc.center().Z
    hole = Pos(0, 0, z) * polygon(corners)
    assert sum(f.area for f in arc.intersect(hole)) == pytest.approx(arc.area, rel=1e-6)
    assert arc.distance_to(Wire.make_polygon([(*p, z) for p in corners], close=True)) >= 5
    a = radians(cfg.chute_angle)
    assert min(x * cos(a) + y * sin(a) for x, y in corners) >= cfg.hinge(1)[0] - cfg.flap_barrel + cfg.flap_panel + 1.0

    def shaft(low):
        """Under the hole and inside the upright walls, as far out as the outer one, which under the lowest flap leans in by 15 deg."""
        block = box(cfg.opening_near, cfg.chute_far, -62.9, 62.9, low, cfg.feeder_plate_top).moved(Location((0, 0, 0), (0, 0, cfg.chute_angle)))
        if low >= cfg.taper_top:
            return [solid(block)]
        foot = cfg.chute_far - (cfg.taper_top - low + 1) * tan(radians(15))
        leaning = prism([(300, low - 1), (foot, low - 1), (cfg.chute_far, cfg.taper_top), (300, cfg.taper_top)], Plane.XZ, 200, both=True)
        return [solid(block - leaning.moved(Location((0, 0, 0), (0, 0, cfg.chute_angle))))]

    through = solid(prism(corners, Plane.XY.offset(cfg.under_plate), cfg.feeder_plate_thickness))
    assert an.interferences([through], solids(cfg)) == []  # nothing stands under the hole at the plate either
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
    assert an.filled(body, [solid(box(x + 0.1, x + cfg.chute_wall - 0.1, -24, 24, cfg.taper_top, cfg.mouth_low - 1))])
    in_, out = ((cfg.taper_top - low) * tan(radians(15)) - d for d in (0.1, 3.0))
    assert an.filled(body, [solid(prism([(x - in_, low), (x + 0.1, cfg.taper_top - 0.1), (x + 3.0, cfg.taper_top - 0.1), (x - out, low)], Plane.XZ, 24, both=True))])
    # open, the end of every flap lies over the root of its lip, and all of it over the leaning wall: no gap to fall into
    for level in range(1, cfg.levels):
        turned = [s.moved(back) for s in solids(cfg, "chute", flap=level)]
        end = of(turned, f"flap_panel_{level}")[0].bounding_box()
        assert end.min.X <= cfg.chute_near + cfg.chute_wall - 2.0 and x - 1.5 <= end.max.X < x
        assert max(v.Z for v in of(turned, f"flap_panel_{level}")[0].vertices() if v.X > x - 8) > cfg.taper_top


def test_wide_mouth_is_steep_and_lets_nothing_past_flap_1(cfg):
    """Over the open flap of level 1 the chute widens to the hole in the plate. All that leans is steep, and what lands there finds no way but the shaft."""
    back, w, low, top = Location((0, 0, 0), (0, 0, -cfg.chute_angle)), cfg.half_width(1), cfg.mouth_low, cfg.under_plate
    body, = of([s.moved(back) for s in solids(cfg, "chute")], "chute_body")
    slopes = {}  # of every flat face in the shaft that looks up and is not the rim: the ramps of 38 deg look towards the drum
    for f in body.faces():
        n, at = f.normal_at(), f.center()
        if f.geom_type == GeomType.PLANE and 0.02 < n.Z < 0.999 and at.X >= cfg.chute_near:
            slopes[at.Z, at.Y] = degrees(acos(n.Z))
            assert slopes[at.Z, at.Y] >= 48 or (slopes[at.Z, at.Y] == pytest.approx(38) and n.X < -0.6), at
    mouth = sorted(slope for (z, _), slope in slopes.items() if z > low)
    assert mouth == [pytest.approx(v, abs=0.01) for v in (layout.funnel_slopes(cfg)[0], *[layout.funnel_slopes(cfg)[1]] * 2)] and mouth[0] >= 50
    # it ends over the flap when that is open, whose end reaches from wall to wall; from there down all three walls stand upright without a gap
    flap, = of([s.moved(back) for s in solids(cfg, "chute", flap=1)], "flap_panel_1")
    f = flap.bounding_box()
    assert 0 < low - f.max.Z <= 1.5 and f.size.Y >= 2 * w - 1.001 and cfg.chute_far - f.max.X <= 1.5
    near, far, hinge = cfg.opening_near, cfg.chute_far, cfg.hinge(1)[1]
    flat = max(hinge - 5, cfg.taper_top)  # on two levels the outer wall leans in right under the end of this flap
    sides = (w + 0.1, w + 2.9), (-w - 2.9, -w - 0.1)
    walls = [box(near, x, *y, z, low - 1) for y in sides for x, z in ((far, flat), (far - 20, hinge - 5))] + [box(far + 0.1, far + 2.9, -w, w, flat, low - 1)]
    # both sides stand upright beside the closed flap as well, and the pockets beyond it have a wall of their own towards the drum
    walls += [box(cfg.chute_near + 0.1, near - 0.1, *y, hinge - 5, top - 0.1) for y in sides]
    walls += [box(near - 2.9, near - 0.1, *y, top - 8, top - 0.1) for y in ((w + 1, w + 8), (-w - 8, -w - 1))]
    assert an.filled(body, [solid(b) for b in walls])


@pytest.mark.parametrize("name,level", FLAPS)
def test_ball_64_drops_from_c4_to_its_bin(name, level):
    """The largest ball of the chute falls straight past the rotor, the open stator and the plate, slides down the mouth, and goes on over the open flap."""
    cfg = cfg_of(name)
    _, (x, y) = layout.vertical_ball(cfg)
    middle, steep, back = (cfg.hinge(1)[0] + cfg.flap_barrel + cfg.chute_far) / 2, tan(radians(layout.funnel_slopes(cfg)[0])), Location((0, 0, 0), (0, 0, -cfg.chute_angle))

    def slide(u):  # height of the centre while the ball lies on the leaning outer wall
        return cfg.mouth_low + 11 + (u - middle) * steep

    rest = [(back * Location(tuple(p))).position for p in zones.ball_path(cfg, level, 64.0)]
    if level == 1:  # it meets the open flap before it is in the middle
        rest = [p for p in rest if p.X < middle - 1e-6]
        first, second = rest[:2]
        fall = (first.Z - second.Z) / (first.X - second.X)
        u = middle + (first.Z + (middle - first.X) * fall - slide(middle)) / (steep - fall)
        rest = [Vector(u, 0, slide(u)), *rest]
    else:
        rest = [Vector(middle, 0, slide(middle)), *(p for p in rest if p.Z < slide(middle))]
    path = [Vector(*cfg.from_chute(p.X, p.Y), p.Z) for p in (Vector(x, y, cfg.feeder_plate_top + 80), Vector(x, y, slide(x)), *rest)]
    around = [*of(solids(cfg, "feeder"), "C4_stator", "C4_rotor"), *solids(cfg, "drum", "chute", "frame", angle=cfg.index_deg(level), flap=level)]
    hits, gap = an.ball_passage(zones._resample(path, 4.0), 64.0, around)
    assert hits == [] and gap >= 0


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
    static = an.StaticSet([*solids(cfg, "drum", "chute", "frame", angle=cfg.index_deg(1)), *of(solids(cfg, "feeder"), "C4_stator", "C4_rotor")])
    x, y = cfg.beam_entry
    over = Vector(*cfg.from_chute(cfg.opening_near + 33.5 - x, -y))  # to the middle of the shaft
    assert static.interferences([entry.moved(Location((0, 0, dz))) for dz in (80, 40, 10, 0)]) == []  # straight down outside C4 and through the plate,
    assert static.interferences([entry.moved(Location((over.X, over.Y, -dz))) for dz in (35, 60)]) == []  # and on in the shaft, where the mouth leads it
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
    """Both +Y beams end at the post, which is as tall as the others: no bar is over the corner of the chute, and no plate beyond its mouth."""
    parts = solids(cfg)
    post, = (s for s in of(parts, "post") if s.bounding_box().max.X == pytest.approx(115.5))
    b = post.bounding_box()
    assert (b.min.Y, b.max.Y) == (pytest.approx(177.5), pytest.approx(197.5)) and {round(s.bounding_box().max.Z, 6) for s in of(parts, "post")} == {cfg.under_plate}
    ends = [(s.bounding_box().size.X, s.bounding_box().max.X) for s in of(parts, "base_beam", "top_beam") if s.bounding_box().min.Y > 0]
    assert ends == [(pytest.approx(293), pytest.approx(b.min.X))] * 2
    corner = solid(box(b.max.X + 0.1, 400, -150, 300, 0, cfg.under_plate - 0.1))
    assert an.interferences([corner], [s for s in parts if s.mat == "extrusion"]) == []
    plate, = of(parts, "feeder_plate")
    assert an.interferences([solid(box(265, 283, 180, 198, 0, 800))], [plate]) == []
    body = of(parts, "chute_body", "hood_visor", "flap_panel")
    assert an.clearance_between([post], solids(cfg, "drum"))["distance_mm"] >= 10
    assert an.clearance_between([post], body)["distance_mm"] >= 30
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
    deck = max(turned["feeder_plate"].faces().filter_by(Plane.XY), key=lambda f: f.center().Z)
    edge, = deck.inner_wires()
    hole = edge.bounding_box()
    near((*found["c4_exit_arc_mm"]["opening_x"], *found["c4_exit_arc_mm"]["opening_y"]), (hole.min.X, hole.max.X, hole.min.Y, hole.max.Y))
    near([found["c4_exit_arc_mm"]["least_margin"]], [exit_arc(cfg).moved(back * Location((0, 0, deck.center().Z))).distance_to(edge)])
    near([found["mouth"]["area_cm2"]], [(deck.without_holes().area - deck.area) / 100], 0.06)
    # a ball as wide as a drill rod, straight down between rotor, stator and plate: it just passes, and a little more does not
    ball, (x, y) = found["vertical_ball_under_c4_mm"]["diameter"], found["vertical_ball_under_c4_mm"]["at"]
    px, py = cfg.from_chute(x, y)
    around = [parts[k] for k in ("feeder_plate", "C4_stator", "C4_rotor")]
    rod = [solid(cyl(ball / 2 + more, cfg.under_plate, cfg.feeder_plate_top + 60, px, py)) for more in (-0.05, 0.25)]
    assert an.interferences(rod[:1], around) == [] and an.interferences(rod[1:], around)
    # the beam in the hole, by its free way along X and Y, and in the bin
    entry, = of(solids(cfg, "flow_probes"), "probe_beam_1x15_entry")
    entry = entry.moved(back)
    for i, free in enumerate((found["beam_1x15_mm"]["entry_margin_x"], found["beam_1x15_mm"]["entry_margin_y"])):
        for more, touches in ((-0.05, False), (0.1, True)):  # one way or the other
            shifted = [entry.moved(Location(tuple(way * (free + more) * (k == i) for k in range(3)))) for way in (-1, 1)]
            assert bool(an.interferences(shifted, [turned["feeder_plate"]])) == touches, (i, more)
    near([found["beam_1x15_mm"]["shaft_margin_y"]], [an.clearance_between([entry.moved(Location((239.5 - cfg.beam_entry[0], -cfg.beam_entry[1], -60)))], [turned["chute_body"]])["distance_mm"]])
    near([found["beam_1x15_mm"]["bin_l1_spare"]], [an.beam_spare(cfg)])
    flap = turned["flap_panel_1"].bounding_box()
    near([found["closed_flap_1_gap_mm"]], [cfg.under_plate - flap.max.Z])
    x = max(e.bounding_box().max.X for e in turned["flap_panel_1"].edges())
    near([found["shaft_behind_flap_1_mm"]], [cfg.chute_far - max(x, flap.max.X)], 0.05)
    gaps, posts = found["corner_mm"], [s for s in parts.values() if s.kind == "post"]
    post = min(posts, key=lambda s: abs(s.bounding_box().center().X - cfg.corner_post_x))
    shelf, body = next(s for s in parts.values() if s.kind == "shelf"), parts["chute_body"]
    near(gaps.values(), [*(an.clearance_between([post], [s])["distance_mm"] for s in (shelf, body)), deck.outer_wire().distance_to(edge)])
    assert found["vertical_ball_under_c4_mm"]["diameter"] >= 64
    helix, h = an._boxes([parts["helical_barrel"].moved(Location((0, 0, -cfg.feeder_plate_top)))])[0][0].bounding_box(), found["mini_helical_mm"]
    near((*h["x"], *h["y"], *h["z_over_plate"]), (helix.min.X, helix.max.X, helix.min.Y, helix.max.Y, helix.min.Z, helix.max.Z), 0.05)
    lip = mini.lip(cfg)
    near(found["travel_deg"].values(), (travel(cfg, "C3", (lip.X, lip.Y)), travel(cfg, "C4")))
    turning = [solid(Location((0, 0, cfg.feeder_plate_top)) * mini.tilted_frame(cfg).location * s) for s in mini.barrel_sweep()]
    near([found["barrel_to_c3_rim_mm"]], [an.clearance_between(turning, [parts["C3_stator"]])["distance_mm"]])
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
