"""Project-specific checks for tinysorter's Phase-2 feeder and schematic machine: given rules from ADR 0003 and testable consequences of docs/design-couplings.md (no forced 1:1 coupling-to-test mapping)."""

import subprocess
import sys
import time
from functools import lru_cache
from itertools import product
from math import acos, asin, atan2, cos, degrees, hypot, radians, tan

import pytest
from build123d import Cone, Edge, GeomType, Location, Plane, Pos, Rot, Vector, Wire

from machine import FLAPS, LEVELS, NAMES, cfg_of, of, solid, solids
from tinysorter_cad import analysis as an
from tinysorter_cad import chute, feeder, frame, inspect, layout, mini_helical as mini, zones
from tinysorter_cad.assembly import build_sorter
from tinysorter_cad.bins import bin_solid, flat_litres, low_from, payload
from tinysorter_cad.channels import LENS, channel_center, exit_angle, exit_arc, travel
from tinysorter_cad.core import MID, MIN, box, cyl, leaves, polygon, prism, tube
from tinysorter_cad.params import C3_TO_C4, DRIVES, LEAN_IN, MOTOR_SPOTS, STAND_ANGLES, STOCK_MOTOR, SorterConfig, polar

BEAM, PANEL, FRAME_5X7 = (119.2, 8.0, 7.4), (87.8, 39.8, 7.4), (56.0, 40.0, 7.4)  # of the contract, not taken from the model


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
    sensor, mount = (of(still, k)[0] for k in ("index_sensor", "upper_mount"))
    b = sensor.bounding_box()
    assert b.min.Z >= cfg.level_z(1) + 5 and hypot(b.max.X, b.max.Y) <= frame.NECK
    assert sensor.distance_to(mount) == pytest.approx(0)
    assert an.clearance_between([sensor], of(drum, "bin_45"))["distance_mm"] >= 6
    slot = box(b.center().X - 2.5, b.center().X + 2.5, b.min.Y, b.max.Y, b.min.Z, b.min.Z + 1)
    assert not an.interferences([sensor], [solid(slot)])
    assert [hit[0] for hit in an.StaticSet([solid(slot)]).check_rotation(of(drum, "top_journal"), range(0, 360, 15))] == [60]


# V2 channels ---------------------------------------------------------------------------

@pytest.mark.parametrize("drop", [80.0, 100.0])
def test_untouched_v2_channels_c3_c4_and_travel(drop):
    """Sizes and distances of the V2 parts, and a ball of 40 mm that leaves the helix and lands in C3, at either height of C3: the drop is one number."""
    base = cfg_of("desktop_2lvl")
    cfg = base.with_(c3_drop=drop)
    c3, c4 = channel_center(cfg, "C3"), channel_center(cfg, "C4")
    assert cfg.c4_exit == -90 and cfg.chute_angle == 0 and abs(c4.X - (cfg.throat[0] + cfg.throat[2]) / 2) < 0.2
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
    assert 260 <= travel(cfg, "C3", (lip.X, lip.Y)) <= 295 and 240 <= travel(cfg, "C4") <= 270  # long, but no piece is dropped near an exit
    # masts, motor of C4 and all of the helix stand well inside the plate
    on_plate = of(parts, "C4_nema17", "C3_camera_mast", "C4_camera_mast", "helical_", "roller_", "yoke_", "stringer", "drive_pinion", "C3_stator", "C4_stator", "c3_")
    (x0, x1), (y0, y1) = cfg.frame_x, cfg.frame_y
    assert min(min(b[0] - x0, x1 - b[3], b[1] - y0, y1 - b[4]) for _, b in ((s, (*s.bounding_box().min, *s.bounding_box().max)) for s in on_plate)) >= 15
    # Motors face down, above the 30.352 mm high input hubs.
    under, beside = (of(parts, k)[0] for k in ("C3_nema17", "C4_nema17"))
    hole = prism(frame.opening(cfg), Plane.XY.offset(cfg.feeder_plate_top-6), 6)
    assert [round(v - cfg.feeder_plate_top, 6) for s in (under, beside) for v in (s.bounding_box().min.Z, s.bounding_box().max.Z)] == pytest.approx(
        [drop+34.752, drop+74.752, 34.752, 74.752])
    assert an.clearance_between([beside], [hole])["distance_mm"] >= 5
    assert an.clearance_between([beside], of(parts, "C3_nema17", "c3_"))["distance_mm"] >= 15
    # stock, part of it would stand over that hole, and that alone is in its way: it would be clear of C3, of all of the helix and of the edges of the plate
    way = cfg.chute_angle + cfg.c4_exit + STOCK_MOTOR[1]
    x, y = (c + d for c, d in zip((c4.X, c4.Y), polar(STOCK_MOTOR[0], way)))
    stock, turning = solid(Pos(x, y, cfg.feeder_plate_top) * Rot(0, 0, way) * box(-21, 21, -21, 21, 0, 40)), Location((0, 0, cfg.feeder_plate_top)) * mini.tilted_frame(cfg).location
    helix = [
        *of(parts, "helical_nema17", "roller_", "yoke_", "stringer"),
        solid(turning * cyl(mini.PINION_R, mini.YOKE[1] + 0.8, mini.RING_Z[1], -mini.AXES)),
        *(solid(turning * s) for s in mini.barrel_sweep()),
    ]  # all that the barrel can touch
    (_, _, over), = an.interferences([stock], [solid(prism(frame.opening(cfg), Plane.XY.offset(cfg.feeder_plate_top), 60))])
    assert over >= 100 * 40  # 1 cm2
    assert an.clearance_between([stock], [*helix, *of(parts, "C3_", "c3_")])["distance_mm"] >= 10 and min(x - x0, x1 - x, y - y0, y1 - y) - 30 >= 15
    for motor, name, radius, space in ((under, "C3", 2, 8), (beside, "C4", 2.0, 35)):
        assert an.clearance_between([motor], of(parts, name+"_stator"))["distance_mm"] >= radius
        assert an.clearance_between([motor], helix)["distance_mm"] >= space
    assert an.clearance_between([under], of(parts, "C4_stator"))["distance_mm"] >= 10
    # and nothing of the helix stands or hangs over the hole
    assert an.interferences(helix, [solid(prism(frame.opening(cfg), Plane.XY.offset(cfg.feeder_plate_top), 400))]) == []
    assert an.interferences([s for s in others if s.kind != "helical_barrel"], channels) == []
    assert not an.interferences(helix, of(parts, "c3_"))
    assert not an.interferences(of(parts, "C3_"), of(parts, "C4_"))
    _cameras_see_their_rotors(cfg, [*parts, *of(solids(cfg, "keepouts"), "keepout_electronics")])


def _cameras_see_their_rotors(cfg, parts):
    """Out to a radius of 85 mm, past ring, mast and barrel."""
    for name in ("C3", "C4"):
        assert len(of(parts, f"{name}_camera_ring")) == 1
        c = channel_center(cfg, name) + (0, 0, cfg.feeder_plate_top)
        sight = Pos(c.X, c.Y, c.Z + 70) * Cone(85, 7, LENS - 70.5, align=(MID, MID, MIN))
        assert an.interferences([solid(sight)], [s for s in parts if s.kind != f"{name}_camera"]) == [], name


def test_bench_fabrication_and_mesh():
    """Work in print and cut coordinates, including the inverted arm and pinion."""
    cfg = cfg_of("desktop_2lvl")
    parts = solids(cfg, "feeder")
    local = Location((0, 0, -cfg.feeder_plate_top))
    barrel = mini.tilted_frame(cfg).location.inverse() * local
    assert mini.contact_ratio() >= 1.65 and mini.AXES == mini.MODULE * (79 + 20) / 2 == 99

    def printed(shape, limit):
        bounds = shape.bounding_box()
        assert max(bounds.size.X, bounds.size.Y) <= limit
        unsupported = sum(f.area for f in shape.faces() if f.normal_at().Z < -cos(radians(45))-1e-8 and f.center().Z > bounds.min.Z+0.1)
        assert unsupported == 0, (shape.label, unsupported)
        if limit == 215:
            assert an.min_wall(shape)[0] >= 2

    def board(shape):
        thin, short, long = sorted(shape.bounding_box().size)
        assert thin == pytest.approx(6) and short <= 300 and long <= 400

    printed(barrel * of(parts, "helical_barrel")[0], 220)
    printed(Rot(180, 0, 0) * barrel * of(parts, "drive_pinion")[0], 220)
    for panel in of(parts, "yoke_"):
        board(barrel * panel)
    for panel in of(parts, "stringer"):
        board(mini.place(cfg).inverse() * local * panel)
    for kind in ("c3_web", "c3_rib"):
        for panel, angle in zip(of(parts, kind), STAND_ANGLES, strict=True):
            board(Rot(0, 0, -angle-exit_angle(cfg, "C3")) * panel)

    for name in ("C3", "C4"):
        back = Rot(0, 0, -exit_angle(cfg, name)) * Pos(*(-channel_center(cfg, name))) * local
        spider, arm = (back * of(parts, name+suffix)[0] for suffix in ("_bracket_spider", "_bracket_motor_arm"))
        printed(Rot(0, 0, 46) * spider, 215)
        printed(Rot(180, 0, 0) * Rot(0, 0, 46) * arm, 215)
        holes = [f.axis_of_rotation.position for f in spider.faces() if f.geom_type == GeomType.CYLINDER and abs(f.radius-1.7) < 1e-6]
        assert len(holes) == 6
        for a in (-30.05, -66.14, -166.10, 69.90):
            x, y = polar(111.7, a)
            assert sum(hypot(p.X-x, p.Y-y) < 1e-6 for p in holes) == 1
        idler, pin = (back * of(parts, name+suffix)[0] for suffix in ("_idler_gear", "_input_gear"))
        axis, shaft = (next(f.axis_of_rotation.position for f in gear.faces() if f.geom_type == GeomType.CYLINDER and abs(f.radius-r) < 1e-6)
                       for gear, r in ((idler, 11), (pin, 2.5)))
        assert hypot(axis.X, axis.Y) == pytest.approx(116.22)
        assert hypot(axis.X-shaft.X, axis.Y-shaft.Y) == pytest.approx(27.78)
        assert (shaft.X, shaft.Y) == pytest.approx(polar(*MOTOR_SPOTS[name][:2]))
        a, half = degrees(atan2(axis.Y, axis.X)), degrees(asin(20.28/116.22))
        assert -69+half < a < -29-half and a == pytest.approx(DRIVES[name][0])
        for angle in (-66.14, -30.05):
            x, y = polar(111.7, angle)
            assert hypot(axis.X-x, axis.Y-y) >= 20.28+3.8+2.0
        # Complete turning tip cylinders for all three stock gears, including a 0.1 mm clearance witness.
        stator = back * of(parts, name + "_stator")[0]
        swept = [
            solid(tube(99.1, 21.0, 7.9, 16.1)),
            solid(tube(20.38, 11.0, 7.9, 16.1, axis.X, axis.Y)),
            solid(Pos(shaft.X, shaft.Y, 0) * (tube(10.6, 2.5, 9.4, 17.6) + tube(7.1, 2.5, 17.0, 30.45))),
        ]
        assert not an.interferences(swept, [stator, spider, arm])


# Piece flow, sealing & 1x15 beam envelope ----------------------------------------------

def in_chute(cfg, *names, **pose) -> list:
    """Solids of the machine in the frame of the chute."""
    back = Location((0, 0, 0), (0, 0, -cfg.chute_angle))
    parts = solids(cfg, *names, **pose)
    return [s.moved(back) for s in parts] if cfg.chute_angle else parts


@lru_cache(maxsize=None)
def _flat_base(size: tuple[float, float, float]):
    long, wide, high = size
    return solid(box(-long / 2, long / 2, -wide / 2, wide / 2, 0, high))


def flat(cfg, size, x, y, z, turn=0.0):
    """A flat part in the frame of the chute, its length turned from X."""
    return _flat_base(size).moved(Location((x, y, z), (0, 0, turn)))


def test_c4_exit_arc_100pct_in_mouth(cfg):
    """All of the 44 deg exit lies over the hole, and what falls straight down from it is in the throat before it meets anything."""
    corners = frame.opening(cfg)
    arc = min(exit_arc(cfg).faces().filter_by(Plane.XY), key=lambda f: f.center().Z)
    assert arc.area == pytest.approx(radians(44) / 2 * (117.0**2 - 102.5**2), rel=1e-3)
    z = arc.center().Z
    hole = Pos(0, 0, z) * polygon(corners)
    assert sum(f.area for f in arc.intersect(hole)) == pytest.approx(arc.area, rel=1e-6)
    assert arc.distance_to(Wire.make_polygon([(*p, z) for p in corners], close=True)) >= 10
    through = solid(prism(corners, Plane.XY.offset(cfg.under_plate), cfg.feeder_plate_thickness))
    probe, = of(solids(cfg, "flow_probes"), "probe_c4_exit_arc")
    assert probe.bounding_box().min.Z == pytest.approx(cfg.throat[1])
    for flap in (None, 1):
        around = [s for part_ in ("frame", "shaft_and_drive", "drum", "chute", "feeder") for s in solids(cfg, part_, flap=flap if part_ == "chute" else None)]
        assert an.interferences([through, probe], around) == []
    # inward of the hinge flap 1 is under it while that is at rest, and beyond the hinge the shaft, where all of that goes as well. Once the flap is open, there is
    # that, the end of the ramp, or the floor of bin 1
    (x0, _, x1, _), back = cfg.throat, Location((0, 0, 0), (0, 0, -cfg.chute_angle))
    b, low = probe.moved(back).bounding_box(), cfg.level_z(1) + cfg.cardboard + 1
    assert x0 < b.min.X and b.max.X < x1
    f = of(in_chute(cfg, "chute"), "flap_panel_1")[0].bounding_box()  # a flat panel square to the chute, so from above it is as large as its box
    assert f.min.X < b.min.X and f.max.X == pytest.approx(cfg.hinge(1)[0] + 3) and b.max.X < cfg.chute_far and f.min.Y < b.min.Y and b.max.Y < f.max.Y
    others, (cx, cy), (hx, hz), a1 = [*in_chute(cfg, "chute", flap=1), *in_chute(cfg, "drum", angle=cfg.index_deg(1))], cfg.c4_at, cfg.hinge(1), radians(cfg.flap_1_open)
    rods = []
    for r, a in product((103, 116.5), (-21, -10, 0, 10, 21)):
        x, y = (p + q for p, q in zip((cx, cy), polar(r, cfg.c4_exit + a)))
        end = low if x < cfg.lip(1)[0] - 1 else max(cfg.ramp_z(1, x), hz + 3 / cos(a1) + (x - hx) * tan(a1)) + 2  # on the lip or the flap it slides into the bin
        rods.append(solid(box(x - 0.2, x + 0.2, y - 0.2, y + 0.2, end, cfg.under_plate)))
    assert len(rods) == 10 and an.interferences(rods, others) == []


@lru_cache(maxsize=None)
def assembled_shell(cfg):
    """Check the continuous flow surfaces on the union of the actual mating prints."""
    first, *rest = of(in_chute(cfg, "chute"), "chute_top", "chute_lower", "hood_visor", "sill_1", "sill_2", "apron_")
    return solid(first.fuse(*rest).clean())


def _looks_out(cfg, body) -> list:
    """Every flat face of the chute that looks away from the drum and has nothing of the chute before it, from the top down, in the frame of the chute."""
    faces = [f for f in body.faces() if f.geom_type == GeomType.PLANE and f.normal_at().X > 0.02]
    return sorted((f for f in faces if f.bounding_box().min.X > cfg.chute_near + 40), key=lambda f: -f.center().Z)


@pytest.mark.release
@pytest.mark.parametrize("name", NAMES)
def test_chute_prints(name):
    rotations = {("chute_top", "servo_rail"): (0, 0, 0), ("chute_lower", "sill_splice"): (0, 90, 0),
                 ("hood_visor",): (0, 180, 0), ("apron_",): (0, -90, 0),
                 ("split_splice", "visor_splice", "sill_1", "sill_2", "flap_panel", "stop_"): (90, 0, 0)}
    prints = [s for s in inspect.placed(name, frame="chute") if s.subassembly == "chute" and s.mat.startswith("print")]
    assert len(prints) == (20 if cfg_of(name).levels == 3 else 16)
    for s in prints:
        rotation, = [r for names, r in rotations.items() if s.kind.startswith(names)]
        row, = inspect.dfm([s], rotation)
        assert row["valid"] and row["solids"] == 1 and max(row["size_mm"]) <= 220, row
        assert row["overhang_mm2"] == 0 and row["min_wall_mm"] >= 1.1, row


def test_chute_interfaces(cfg):
    """Press each splice 0.1 mm into the shell to measure its bond land on both mating prints."""
    parts = {s.label: s for s in in_chute(cfg, "chute")}
    top, lower, hood = (parts[k] for k in ("chute_top", "chute_lower", "hood_visor"))
    assert top.bounding_box().min.Z == pytest.approx(chute.split_z(cfg)) and lower.bounding_box().max.Z == pytest.approx(chute.split_z(cfg))
    for k, shift in ((1, 0.1), (2, -0.1)):
        for label, mates in (("split_splice", (top, lower)), ("visor_splice", (top, hood))):
            strap = parts[f"{label}_{k}"].moved(Pos(0, shift, 0))
            assert all(an.common_volume(strap, mate) >= 25 for mate in mates)
    # Check the visor return at the old thin edge independently of the DFM sampling grid.
    z = chute.hood_low(cfg, cfg.throat[0] - cfg.tip_cover - chute.TIP_ROOM)
    assert an.filled(hood, [solid(box(151.8, 153.5, y - 0.2, y + 0.2, z + 0.01, z + 1.55)) for y in (-66.6, 66.6)])
    for level in range(1, cfg.levels):
        strap = parts[f"sill_splice_{level}"].moved(Pos(0.1, 0, 0))
        assert all(an.common_volume(strap, parts[f"{kind}_{level}"]) >= 33 for kind in ("apron", "sill"))
        shaft, panel = parts[f"pivot_{level}"], parts[f"flap_panel_{level}"]
        assert shaft.distance_to(panel) == pytest.approx(0.05)
        assert shaft.distance_to(top if level == 1 else lower) == pytest.approx(0.2)
        assert shaft.bounding_box().size.Y >= 2 * (cfg.half_width(level) + cfg.chute_wall)
    servo, = of(in_chute(cfg, "keepouts"), "keepout_servo_1")
    assert servo.distance_to(parts["pivot_1"]) == pytest.approx(0)
    for rail in of(parts.values(), "servo_rail"):
        assert rail.distance_to(servo) == pytest.approx(0) and rail.distance_to(top) == pytest.approx(0)
        assert sum(len(f.inner_wires()) for f in rail.faces().filter_by(Plane.XY)) == 8
    for level, stop, extra in ((None, "stop_rest", -1), (1, "stop_open", 1)):
        arm, = of(in_chute(cfg, "chute", flap=level), "stop_arm")
        block = parts[stop]
        assert arm.distance_to(block) == pytest.approx(0)
        hx, hz = cfg.hinge(1)
        overrun = arm.moved(Pos(hx, 0, hz) * Rot(0, extra, 0) * Pos(-hx, 0, -hz))
        assert an.common_volume(overrun, block) > 5


def test_outer_wall_is_one_flat_vertical_plane(cfg):
    """From the plate to the lowest ramp the outer wall is a single vertical plane, outside and inside: no step, no taper at its foot, no notch and no sliver."""
    body = assembled_shell(cfg)
    outside, = _looks_out(cfg, body)
    x, t, top = cfg.chute_far, cfg.chute_wall, cfg.under_plate
    assert cfg.throat[2] == x and tuple(outside.normal_at()) == pytest.approx((1, 0, 0), abs=1e-9)
    b = outside.bounding_box()
    assert (b.min.X, b.max.X, b.max.Z, b.min.Z) == pytest.approx((x + t, x + t, top, cfg.foot[1][1])) and not outside.inner_wires()
    # it is as wide as the chute at every height
    rows = [(top, cfg.half_width(1)), *((z, w) for z, w in cfg.widths if b.min.Z < z < top)]
    (za, wa), (zb, wb) = rows[-1], next((z, w) for z, w in cfg.widths if z < b.min.Z)
    rows.append((b.min.Z, wb + (wa - wb) * (b.min.Z - zb) / (za - zb)))
    flare = (top - cfg.throat[1]) ** 2 / (2 * cfg.funnel)  # triangle on -Y above the throat
    assert outside.area == pytest.approx(flare + sum((za - zb) * (wa + wb + 2 * t) for (za, wa), (zb, wb) in zip(rows, rows[1:])), rel=1e-6)
    # so is the inside, whole and 3 mm thick all the way down
    inside, = (f for f in body.faces() if f.geom_type == GeomType.PLANE and f.normal_at().X < -0.999 and f.center().X == pytest.approx(x))
    assert inside.bounding_box().max.Z == pytest.approx(top) and inside.bounding_box().min.Z == pytest.approx(cfg.foot[0][1])
    assert an.filled(body, [solid(box(x + 0.05, x + t - 0.05, -24, 24, cfg.foot[0][1], top))])
    # no face or edge is left over from the step
    assert min(f.area for f in body.faces()) > 1 and min(e.length for e in body.edges()) > 0.3 and an.is_valid(body)


def test_flap_1_seals_the_other_way(cfg):
    """At rest nothing gets from the throat into level 1, and open nothing into the shaft. A slit narrower than any LEGO is left: at rest the tip hides behind the
    end of the wall over it, and open it ends right before the flat outer wall. No other line of sight leads past the flap."""
    (x0, z0, x1, z1), (hx, hz), w, top = cfg.throat, cfg.hinge(1), cfg.half_width(1), cfg.under_plate
    body = assembled_shell(cfg)
    # where a piece would be behind the flap: over bin 1, or in the shaft
    behind = {None: [(x, cfg.lip(1)[1] + 6) for x in (150, 170, 185)], 1: [(x, hz - 25) for x in (hx + 2, hx + 35, cfg.chute_far - 5)]}
    for pose, corner in ((None, (x0, z0)), (1, (x1, z1))):
        flap, = of(in_chute(cfg, "chute", flap=pose), "flap_panel_1")
        b = flap.bounding_box()
        assert b.size.Y >= 2 * w - 1.001
        edge = Edge.make_line((corner[0], 1 - w, corner[1]), (corner[0], w - 1, corner[1]))
        assert body.distance_to(edge) == pytest.approx(0, abs=1e-6) and 1.0 <= flap.distance_to(edge) <= 2.5
        assert b.min.X < x0 - 1 if pose is None else b.max.X == pytest.approx(x1 - cfg.tip_gap)
        faces = [f for f in flap.faces() if f.geom_type == GeomType.PLANE and f.area > 5000 and f.normal_at().Z > 0.1]
        assert [degrees(acos(f.normal_at().Z)) for f in faces] == [pytest.approx(cfg.flap_1_rest if pose is None else cfg.flap_1_open)]
        assert cfg.flap_1_rest >= 48 and 38 <= cfg.flap_1_open <= 42
        sights = [((a, y, max(z0, z1)), (x, y / 2, z)) for a, y, (x, z) in product((x0 + 0.1, hx, x1 - 5), (1 - w, 0), behind[pose])]  # that far down the chute is narrower
        if pose:  # and straight down, from anywhere in the mouth beyond the hinge
            sights += [((a, y, top), (a, y, hz - 25)) for a, y in product((hx, hx + 20, hx + 40, x1 - cfg.tip_gap - 0.05), (1 - w, 0))]
        for sight, *hits in zip(sights, an.first_hits(flap, sights), an.first_hits(body, sights)):
            assert hits != [None, None], (pose, sight)
        assert an.interferences([body], [flap]) == []


def test_closed_lower_flaps(cfg):
    """The window of every lower level is closed by its flap, and a 64 mm ball passes behind it, down along the outer wall."""
    body = assembled_shell(cfg)
    if cfg.levels == 3:
        flap, = of(in_chute(cfg, "chute"), "flap_panel_2")
        f, w, inner = flap.bounding_box(), cfg.half_width(2), cfg.chute_near + cfg.chute_wall
        assert f.size.Y >= 2 * w - 1.001 and f.min.Z < cfg.ramp_z(2, inner) - 2
        assert an.filled(body, [solid(box(inner, inner + 1, 3 - w, w - 3, f.max.Z + 0.7, f.max.Z + 0.9))])  # the nose of the sill over its end
        end = of(in_chute(cfg, "chute", flap=2), "flap_panel_2")[0].bounding_box()
        assert end.min.X <= inner - 2.0 and cfg.chute_far - 1.5 <= end.max.X < cfg.chute_far
    # down the middle of what both barrels leave free, as far as the chute is wide enough for it: below that it narrows for the lowest level
    x = (cfg.hinge(cfg.levels - 1)[0] + cfg.flap_barrel + cfg.chute_far) / 2
    hits, gap = an.ball_passage(zones._resample([Vector(*cfg.from_chute(x, 0), cfg.hinge(level)[1] + 2) for level in (1, cfg.levels - 1)], 4.0), 64.0, solids(cfg, "chute"))
    assert hits == [] and gap >= 0


def test_mouth_is_steep_and_ends_in_the_throat(cfg):
    """The two flared walls reach the throat without a shelf. Under C4 the plate reaches over the straight +Y wall."""
    body = assembled_shell(cfg)
    (x0, z0, x1, _), w, top, k = cfg.throat, cfg.half_width(1), cfg.under_plate, cfg.funnel
    slopes = {}  # of every flat face of the shaft and the mouth that looks up and is not the rim: the ramps of 38 deg look towards the drum
    for f in body.faces():
        n, at = f.normal_at(), f.center()
        if f.geom_type == GeomType.PLANE and 0.02 < n.Z < 0.999 and (at.X >= cfg.chute_near or at.Z > z0 + 3):
            # Only the two buried roof facets of the transverse journal sit at 45 degrees.
            if cfg.levels == 3 and abs(at.Y) > cfg.half_width(2) and abs(at.Z - cfg.hinge(2)[1]) < 2:
                hx, hz = cfg.hinge(2)
                assert all(hypot(v.X - hx, v.Z - hz) <= 2.405 and abs(v.Y) >= cfg.half_width(2) - 1e-6 for v in f.vertices())
                assert degrees(acos(n.Z)) == pytest.approx(45)
                continue
            slopes[at.Z, at.Y, at.X] = degrees(acos(n.Z))
            assert slopes[at.Z, at.Y, at.X] >= 48 or (slopes[at.Z, at.Y, at.X] == pytest.approx(38) and n.X < -0.6), at
    assert len([z for z, *_ in slopes if z > z0 + 5]) == 2
    flare = (top - z0) / k
    rim = [(x0 - flare, 0), (x1, 0), (cfg.hinge(1)[0], w), (cfg.hinge(1)[0], -w - flare)]
    assert all(body.distance_to(Vector(x, y, top)) == pytest.approx(0, abs=1e-6) for x, y in rim)
    # Check the whole sloping wall through its height, the wall on +Y and the extra plate under the stator.
    side = prism([(-w - 2.9, z0), (-w - 0.1, z0), (-w - flare - 0.1, top), (-w - flare - 2.9, top)], Plane.YZ.offset(x0), x1 - x0)
    ring = [box(x0 - 3, x0 - 0.5, -w, w, z0, z0 + 0.4), box(x1 + 0.1, x1 + 2.9, -w, w, z0, top), box(x0, x1, w + 0.1, w + 2.9, z0 - 5, top),
            box(x0, x1, -w - 2.9, -w - 0.1, z0 - 5, z0), side]
    assert an.filled(body, [solid(b) for b in ring])
    plate, = of(in_chute(cfg, "frame"), "feeder_plate")
    assert an.filled(plate, [solid(box(x0, x1, w - 10, w, top, cfg.feeder_plate_top))])
    assert an.interferences([solid(box(x0 + 0.1, x1 - 0.1, 0.1 - w, w - 0.1, z0, top))], [body]) == []


def test_level_1_drops_into_bin_1_alone(cfg):
    """The way out over level 1 ends inside the walls of bin 1, whose width falls inwards: whatever leaves it, lands in that bin, also if the drum stops 1.5 deg off."""
    body = assembled_shell(cfg)
    (xa, za), (xb, zb), (end, _) = cfg.cheek_low
    xs = [xa + 0.1, *(xa + (end - xa) * k / 8 for k in range(1, 8)), end - 1]
    heights = [max(zb, za + (zb - za) * (x - xa) / (xb - xa)) for x in xs]
    rays = [((x, 0, z + 0.05), (x, 100, z + 0.05)) for x, z in zip(xs, heights)]
    spots = dict(zip(xs, an.first_hits(body, rays), strict=True))
    for (x, y), height in zip(spots.items(), heights):  # it is a whole wall there, on both sides
        z = height + 0.5
        assert an.filled(body, [solid(box(x, x + 0.2, *sorted((s * (y + 0.4), s * (y + 2.4))), z, z + 0.5)) for s in (-1, 1)]), x
    slack = degrees(min((cfg.bin_inside(x) - y) * cos(radians(22.5)) / hypot(x, y) for x, y in spots.items()))
    assert slack >= 1.5 and layout.cheek_slack(cfg) == pytest.approx(slack, abs=0.06)
    # and a column as wide as that comes down to the floor without touching a wall of cardboard, with the drum off by that much either way
    z = cfg.level_z(1) + cfg.cardboard
    column = [(x, s * spots[x]) for s, xs in ((-1, (*spots,)), (1, (*spots,)[::-1])) for x in xs]
    probe = solid(prism(column, Plane.XY.offset(z + 0.1), 80))
    for off, touches in ((-1.5, False), (0, False), (1.5, False), (3, True)):
        bins = of(in_chute(cfg, "drum", angle=cfg.index_deg(1) + off), "bin_45")
        assert bool(an.interferences([probe], bins)) == touches, off


@pytest.mark.parametrize("name,level", FLAPS)
def test_ball_64_drops_from_c4_to_its_bin(name, level):
    """The largest ball of the chute falls straight past the rotor, the open stator and the plate, slides down the mouth into the throat, and goes on over flap 1."""
    cfg = cfg_of(name)
    _, (x, y) = layout.vertical_ball(cfg)
    (x0, z0, _, _), (hx, hz), r, k = cfg.throat, cfg.hinge(1), 32.1, cfg.funnel
    lean = radians(cfg.flap_1_open if level == 1 else cfg.flap_1_rest)
    way, up = 1 if level == 1 else -1, r * hypot(1, k)

    def lowest(u):  # height of the centre while the ball lies on what is under it there: the inner wall of the mouth, or flap 1
        return max(z0 + (x0 - u) * k + up, hz + (u - hx) * way * tan(lean) + (r + 3) / cos(lean))

    rest = [(Location((0, 0, 0), (0, 0, -cfg.chute_angle)) * Location(tuple(p))).position for p in zones.ball_path(cfg, level, 64.0)]
    start = next(i for i, p in enumerate(rest) if p.Z <= lowest(p.X) + 0.1)
    u, v = rest[start].X, rest[start].Y
    slide = [Vector(x + (u - x) * i / 20, y + (v - y) * i / 20, lowest(x + (u - x) * i / 20)) for i in range(21)]
    path = [Vector(*cfg.from_chute(p.X, p.Y), p.Z) for p in (Vector(x, y, cfg.feeder_plate_top + 80), *slide, *rest[start:])]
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


def test_beam_1x15_gets_flat_into_bin_1_the_worst_ways(cfg):
    """A flat 1 x 15 beam that is never turned, neither from the way it leaves C4 nor from square across, goes all the way from beside the rotor through the mouth,
    over the open flap 1 and the lip to the floor of bin 1, and touches neither a cheek nor a wall of the bin."""
    assert an.beam_spare(cfg, BEAM) >= 15
    probes = solids(cfg, "flow_probes")
    entry, along, across = (next(s for s in probes if s.kind == f"probe_beam_1x15_{k}") for k in ("entry", "bin1", "bin1_across"))
    for beam in (entry, along, across):
        assert beam.volume == pytest.approx(BEAM[0] * BEAM[1] * BEAM[2]) and beam.bounding_box().size.Z == pytest.approx(BEAM[2])  # no tilt
    machine = [*solids(cfg, "drum", "chute", "frame", angle=cfg.index_deg(1), flap=1), *of(solids(cfg, "feeder"), "C4_stator", "C4_rotor")]
    static, place, floor_ = an.StaticSet(machine), Location((0, 0, 0), (0, 0, cfg.chute_angle)), cfg.level_z(1) + cfg.cardboard
    down = entry.bounding_box().min.Z - cfg.throat[1]
    assert static.interferences([entry.moved(Location((0, 0, dz))) for dz in (80, 40, 0, -down)]) == []  # straight down outside C4, and into the throat
    assert cfg.beam_turns == (cfg.c4_exit - 90, 90)
    for turn, probe in zip(cfg.beam_turns, (along, across)):
        path = zones.beam_drop(cfg, turn)
        assert path[0].Z > cfg.feeder_plate_top + 16 and path[-1].Z == pytest.approx(floor_, abs=0.2) and all(a.Z > b.Z for a, b in zip(path, path[1:]))
        if turn == 90:
            assert path[0].Y < -30 and path[-1].Y == 0
            assert any(p.Z == pytest.approx(cfg.throat[1]) and -15 < p.Y < 0 for p in path)
        way = [flat(cfg, BEAM, *p, turn).moved(place) for p in path]
        assert static.interferences(way) == [], an.format_clashes(way, machine)
        assert (probe.center() - way[-1].center()).length < 0.2
        assert static.interferences([probe]) == [] and static.interferences([probe.moved(Location((0, 0, -0.2)))])  # it lies on the floor
        assert layout.beam_landing(cfg, turn) >= (3 if turn == 90 else 10)


def test_beam_1x15_fits_bin_1_at_every_angle():
    """No dead angle: where it has the most room it lies flat on the floor of the bin, clear of every wall. The floor is the same on both machines."""
    cfg = cfg_of("desktop_3lvl")
    tray = bin_solid(cfg, 1)
    for size, fits in ((BEAM, True), ((180.0, 8.0, 7.4), False)):
        placed = []
        for yaw in range(0, 91, 5) if fits else (0, 45):
            room, (x, y) = layout.bin_room(cfg, size, yaw)
            assert (room >= 5) == fits, yaw
            grown = (size[0] + 7, size[1] + 7, size[2]) if fits else size  # its corners go out by 3.5 mm each way, 4.95 mm in all: so 5 mm on every side are free
            placed.append(flat(cfg, grown, x, y, cfg.cardboard + 0.05, yaw))
            if yaw in (0, 45, 65, 90) and fits:  # and the number itself; lifted, so that the nearest thing is a wall
                assert an.clearance_between([flat(cfg, size, x, y, cfg.cardboard + 25, yaw)], [tray])["distance_mm"] == pytest.approx(room, abs=0.02), yaw
        hits = an.interferences(placed, [tray])
        assert (hits == []) if fits else (len(hits) == len(placed)), (size, hits)
    # and a 5 x 7 frame does so in level 2, whose bins are of 30 deg
    size, spots = FRAME_5X7, [(yaw, *layout.bin_room(cfg, FRAME_5X7, yaw, 2)) for yaw in range(0, 91, 5)]
    assert min(room for _, room, _ in spots) >= 4
    assert an.interferences([flat(cfg, (size[0] + 5.6, size[1] + 5.6, size[2]), *at, cfg.cardboard + 0.05, yaw) for yaw, _, at in spots], [bin_solid(cfg, 2)]) == []
    # Between whole degrees reuse the nearer placement. No corner travels further than half a degree of arc at the half-diagonal.
    for size, level, required in ((BEAM, 1, 5), (FRAME_5X7, 2, 4)):
        travel = radians(0.5) * hypot(*size[:2]) / 2
        assert min(layout.bin_room(cfg, size, yaw, level)[0] for yaw in range(91)) - travel >= required


def test_flat_parts_fall_past_c4_at_many_angles():
    """A 1 x 15 beam need not leave C4 along the tangent, and a flat 5 x 11 frame passes as well: at both ends of the span that `check-layout` gives, and in the throat.
    From the throat up both machines are the same, but for their height."""
    cfg, other = map(cfg_of, NAMES)
    assert [v for p in cfg.mouth for v in p] == pytest.approx([v for p in other.mouth for v in p]) and cfg.throat[::2] == pytest.approx(other.throat[::2])
    assert [z - cfg.under_plate for z in cfg.throat[1::2]] == pytest.approx([z - other.under_plate for z in other.throat[1::2]])
    around = [*of(in_chute(cfg, "feeder"), "C4_stator", "C4_rotor"), *of(in_chute(cfg, "frame"), "feeder_plate")]
    body, z = [assembled_shell(cfg)], cfg.throat[1]
    middle = (cfg.throat[0] + cfg.throat[2]) / 2
    for size, least in ((BEAM, 140), (PANEL, 150)):
        low, high, room, spots = layout.flat_yaw(cfg, size)
        assert high - low >= least and low < 0 < high and room >= 10
        for yaw, (x, y) in zip((low, high), spots):
            parts = [flat(cfg, size, x, y, cfg.feeder_plate_top - 3 + dz, cfg.c4_exit + 90 + yaw) for dz in (0, 19)]  # in the hole, and beside the rotor
            says = layout.flat_clearance(layout._plan(cfg), size, yaw, (x, y))
            assert an.interferences(parts, around) == [] and says >= 1 - 1e-6
            if yaw == high:  # at -90 deg it lies as at 90
                clear = an.clearance_between(parts, around)["distance_mm"]
                assert says - 0.02 <= clear <= says + 0.6  # the floor of the stator is 1 mm less wide than its wall, and half a mm off the rotor
        assert (low, high) == (-90, 90)
        assert layout.throat_yaw(cfg, size) == 90  # they may lie there any way
        assert an.interferences([flat(cfg, size, middle, 0, z, yaw) for yaw in range(0, 180, 15)], body) == []


def test_flat_yaw_checks_its_own_spots(monkeypatch):
    """Every spot that `flat_yaw` gives clears by what was asked for, also where a part does not pass at every yaw; if it did not, there would be no answer at all.
    `test_flat_parts_fall_past_c4_at_many_angles` holds `flat_clearance` against the solids."""
    for name, size, room in ((n, *case) for n in NAMES for case in ((BEAM, 1.0), (PANEL, 1.0), (PANEL, 8.0), ((150.0, 8.0, 7.4), 1.0))):
        plan = layout._plan(cfg_of(name))
        low, high, start, spots = layout.flat_yaw(cfg_of(name), size, room)
        assert start >= room and all(layout.flat_clearance(plan, size, yaw, at) >= room - 1e-6 for yaw, at in zip((low, high), spots, strict=True))
    assert low > -90 or high < 90
    plan, (cx, cy) = layout._plan(cfg_of("desktop_2lvl")), cfg_of("desktop_2lvl").c4_at
    for x, y, yaw in ((cx, cy, 0), (cx + 118, cy, 0), (cx + 60, cy - 100, 30), (cx + 230, cy - 40, 0)):  # over the axis, across an end of the stator, over the rotor, over the edge
        assert layout.flat_clearance(plan, BEAM, yaw, (x, y)) <= 0
    monkeypatch.setattr(layout, "flat_clearance", lambda *_: 0.9)
    with pytest.raises(RuntimeError, match="clears C4 and the mouth by 0.9"):
        layout._flat_yaw.__wrapped__(plan, BEAM, 1.0)


# Bin grading & capacities --------------------------------------------------------------

def test_bin_counts_and_volumes(cfg):
    """A full bin is a heap under the place where pieces drop, no wedge against its back wall; it holds more than one filled level to its rim."""
    want = {2: ((8, 16), 24, (0.62, 0.35)), 3: ((8, 12, 16), 36, (0.55, 0.38, 0.28))}[cfg.levels]
    assert (cfg.bin_counts, cfg.bin_count) == want[:2]
    drum = solids(cfg, "drum")
    for level, (n, litres) in enumerate(zip(cfg.bin_counts, want[2]), start=1):
        assert 42 <= cfg.front_height(level) <= 46 if cfg.levels == 3 else 46 <= cfg.front_height(level) <= 52
        assert len([s for s in drum if s.label.startswith(f"bin_L{level}_")]) == n
        heap, x, rim, high = payload(cfg, level), low_from(cfg, level), cfg.front_height(level) - 4, cfg.wall_height(level) - 8
        assert heap.volume / 1e6 >= litres and an.is_valid(heap)
        # its height along the middle, from a ray that comes down: highest between back wall and rim, and down from there both ways at 25 deg
        middle, back = (x + cfg.bin_back_radius + 3) / 2, cfg.bin_back_radius + 4
        tops = [200 - an.first_hits(heap, [((u, 0, 200), (u, 0, 0))])[0] for u in (back, middle, x)]
        peak = rim + (x - middle) * tan(radians(25))
        assert tops == pytest.approx([peak - (middle - back) * tan(radians(25)), min(peak, high), rim], abs=0.05)
        assert heap.bounding_box().max.Z <= high + 1e-6 and rim + 3 < tops[1]
        level_fill = solid(prism(cfg.bin_floor(n, 3), Plane.XY, rim - 3))
        assert flat_litres(cfg, level) == pytest.approx(level_fill.volume / 1e6)
    for counts in ((8,), (8, 8), (16, 12, 8), (8, 10, 16), (6, 12, 16)):
        with pytest.raises(ValueError):
            SorterConfig(bin_counts=counts)


# Envelopes & PSU safety ----------------------------------------------------------------

def test_desktop_footprint_and_fabrication_envelopes(cfg):
    zone, bars = solids(cfg, "keepouts"), [s for s in solids(cfg) if s.mat == "extrusion"]
    sorter = build_sorter(cfg, 0.0)  # after `solids`, which poses the machine again
    b, high = an.envelope(sorter), {2: 680, 3: 820}[cfg.levels]
    assert b.size.X <= 606 and b.size.Y <= 512 and b.max.Z <= high and b.min.Z == pytest.approx(cfg.feet)
    assert cfg.feeder_plate_top + mini.lip(cfg).Z <= (695 if cfg.levels == 3 else 555)
    assert cfg.drum_outer_radius == 215 and cfg.chute_angle == 0
    assert cfg.under_plate == {3: 511, 2: 374}[cfg.levels]
    inside = [s for s in zone if s.kind != "keepout_bin_pullout"]  # what is reserved does not widen the machine
    assert all(s.bounding_box().min.X >= cfg.frame_x[0] - 1e-6 and s.bounding_box().max.X <= cfg.frame_x[1] and s.bounding_box().max.Y <= cfg.frame_y[1] + 1e-6 and s.bounding_box().min.Y >= cfg.frame_y[0] for s in inside)
    assert len(bars) == 4 + 4 + 5 + 1
    for s in bars:
        long = max(s.bounding_box().size)
        assert long == pytest.approx(round(long), abs=1e-6) and s.volume == pytest.approx(400 * long)  # sawn, and nothing more
    halves = an.chute_halves(cfg, sorter)
    assert max(halves[1]) <= 212
    for size in (*halves, an._size(mini.barrel())):
        assert max(size) <= 220, size
    for rows, bed in ((1, (600, 500)), (2, (400, 300))):  # the plate fits a common laser in two halves, and a small one in four quarters
        parts = an.plate_parts(cfg, sorter, rows)
        assert len(parts) == 2 * rows and all(max(size) <= bed[0] and sorted(size)[1] <= bed[1] for size in parts), parts
    assert cfg.drum_outer_radius <= 300  # a quarter of a shelf, cut between bins of all three levels, fits the small one too
    psu, = of(zone, "keepout_psu")
    assert [round(v, 3) for v in psu.bounding_box().size] == [35, 67, 167 + 2 * 15]
    bay, wires = (of(zone, k)[0].bounding_box() for k in ("keepout_electronics", "keepout_wiring"))
    assert psu.bounding_box().min.Z == pytest.approx(30) and psu.bounding_box().min.X == pytest.approx(cfg.frame_x[0])
    assert psu.distance_to(of(solids(cfg, "frame"), "post")[1]) >= 5
    assert bay.size.Z <= 60 and bay.size.X * bay.size.Y * bay.size.Z >= 1.42e6
    assert (wires.size.X, wires.size.Y, cfg.under_plate - wires.min.Z) == pytest.approx((24, 16, 20))
    assert an.psu_cuts(sorter) == 0


# Frame, plate & core-mounted drive ------------------------------------------------------

def test_four_corner_posts_whole_beams_and_plate_border(cfg):
    """A post in every corner, full beams between them along both long sides, and a rectangular plate that is whole round the mouth."""
    parts, (x0, x1), (y0, y1) = solids(cfg), cfg.frame_x, cfg.frame_y
    posts = [s.bounding_box() for s in of(parts, "post")]
    assert sorted((round(b.center().X, 6), round(b.center().Y, 6)) for b in posts) == [(-230, -230), (-230, 262), (356, -230), (356, 262)]
    assert all(s.mat == "extrusion" for s in of(parts, "post"))
    assert {(b.min.Z, round(b.max.Z, 6)) for b in posts} == {(10, cfg.under_plate)} and cfg.under_plate <= {2: 375, 3: 515}[cfg.levels]
    for kind in ("base_beam", "top_beam"):
        assert sorted(round(s.volume / 400) for s in of(parts, kind)) == [472, 566, 566]
    plate, = of(parts, "feeder_plate")
    deck = max(plate.faces().filter_by(Plane.XY), key=lambda f: f.center().Z)
    hole, = deck.inner_wires()
    assert deck.without_holes().area == pytest.approx(606 * 512) and deck.outer_wire().distance_to(hole) >= 20 and len(hole.edges()) == 4
    assert (deck.without_holes().area - deck.area) / 100 >= 200
    body = solids(cfg, "chute")
    assert an.clearance_between(body, [s for s in parts if s.mat == "extrusion"])["distance_mm"] >= 15
    # the drum clears every beam beside it
    assert min(-x0, x1, -y0, y1) - 20 - cfg.drum_outer_radius >= 5
    # both servos stand on the inner side of the chute, that of flap 1 right on its hinge
    servos = [s.moved(Location((0, 0, 0), (0, 0, -cfg.chute_angle))).bounding_box() for s in of(solids(cfg, "keepouts"), "keepout_servo")]
    assert len(servos) == cfg.levels - 1 and all(s.max.Y <= -cfg.chute_lower / 2 for s in servos)
    (hx, hz), first = cfg.hinge(1), max(servos, key=lambda b: b.max.Z)
    assert first.center().Z == pytest.approx(hz) and first.min.X <= hx - 10 and first.max.X >= hx + 31 and first.size.Z >= 20 and first.max.Y == pytest.approx(-cfg.half_width(1) - 3)


def test_drive_hangs_in_the_core_of_the_drum(cfg):
    """Motor, coupler and upper bearing hang one under the other under a whole plate, down into the hollow core, clear of all that turns."""
    parts, under = solids(cfg), cfg.under_plate
    (motor,), (coupler,), (mount,), (plate,), (above,) = (of(parts, k) for k in ("nema17_pg5", "drive_coupler", "upper_mount", "feeder_plate", "C4_nema17"))
    bearing = max(of(parts, "bearing_6204"), key=lambda s: s.bounding_box().max.Z)
    spans = [(s.bounding_box().min.Z - under, s.bounding_box().max.Z - under) for s in (motor, coupler, bearing)]
    assert spans == [pytest.approx(v, abs=1e-6) for v in ((-60, 0), (-84, -60), (-102, -88))]
    bins, top = of(parts, "bin_45"), max(of(parts, "shelf"), key=lambda s: s.bounding_box().max.Z)
    tall = max(s.bounding_box().max.Z for s in bins)
    # the neck of the mount reaches down between the bins, its wide head and the motor stay over them, also over one that is lifted out
    assert mount.bounding_box().min.Z < tall < motor.bounding_box().min.Z and an.clearance_between([mount, motor], bins[:2])["distance_mm"] >= 6 - 1e-6  # a round neck: every bin is as far
    assert an.interferences([solid(tube(200, 42, tall + 5, under))], [mount]) and an.interferences([solid(tube(200, 42, tall - 5, tall + 5))], [mount]) == []
    assert bearing.bounding_box().min.Z == pytest.approx(mount.bounding_box().min.Z)
    assert min(s.bounding_box().min.Z for s in (*of(parts, "top_journal"), mount)) - top.bounding_box().max.Z >= 5 - 1e-6  # straight up, so any other way is longer
    corridor, = of(solids(cfg, "keepouts"), "keepout_bin_pullout")
    assert under - 20 - corridor.bounding_box().max.Z >= 5  # to the top beam over it
    assert an.clearance_between([motor], of(parts, "gantry_beam"))["distance_mm"] == 7
    assert an.clearance_between([motor, mount], [above])["distance_mm"] >= cfg.feeder_plate_thickness
    assert sum(len(f.inner_wires()) for f in plate.faces().filter_by(Plane.XY)) == 2  # the hole over the chute alone, on both sides
    # the seat holds the bearing all round, and nothing of the mount touches motor or coupler from the side
    assert an.interferences([solid(tube(24, 23, under - 101, under - 89))], [mount])
    assert an.interferences([solid(cyl(14.5, under - 87, under - 60.5)), solid(box(-22.5, 22.5, -22.5, 22.5, under - 59.5, under - 1))], [mount]) == []
    # the shaft holds in the upper journal over 20 mm
    shaft = max(s.bounding_box().max.Z for s in of(parts, "shaft_2020"))
    assert shaft - of(parts, "top_journal")[0].bounding_box().min.Z == pytest.approx(20)


# Systemic budget & layout pre-checker --------------------------------------------------

def test_systemic_budget_motors_servos_torque_tipping(cfg):
    parts = solids(cfg)
    motors = [s.kind for s in parts if s.mat in ("motor", "gearmotor")]
    assert sorted(motors) == ["C3_nema17", "C4_nema17", "helical_nema17", "nema17_pg5"]
    assert len(of(solids(cfg, "keepouts"), "keepout_servo")) == cfg.levels - 1 <= 2
    drum, helix = an.drum_drive(cfg, an.loaded_inertia(cfg)), an.gear_drive(cfg)
    assert drum["margin"] >= 3 and helix["nema17_margin"] >= 2.5 and helix["least_roller_load_n"] > 0
    assert helix["litres_to_the_lip"] == pytest.approx(1.49, abs=0.01)
    props = an.mass_props(parts)
    tips, c = an.tipping(cfg, props, cfg.feeder_plate_top), props.cog
    assert cfg.reduction == 5.18 and tips["tipping_push_n"] >= 42
    square = min(262 - c.Y, c.Y + 230, 356 - c.X, c.X + 230)  # a foot in every corner
    assert tips["edge_margin_mm"] == pytest.approx(square, abs=0.06) and square >= 210
    assert an.tipping(cfg, an.MassProps(1.0, (351.0, 264.0, 0.0)), 1.0)["edge_margin_mm"] < 0 < an.tipping(cfg, an.MassProps(1.0, (351.0, 260.0, 0.0)), 1.0)["edge_margin_mm"]
    _cameras_see_their_rotors(cfg, [*parts, *of(solids(cfg, "keepouts"), "keepout_electronics")])


def test_layout_checker_matches_cad(cfg):
    """The numbers that `check-layout` works out from the parameters are those of the solids."""
    name, back = next(n for n in NAMES if cfg_of(n) is cfg), Location((0, 0, 0), (0, 0, -cfg.chute_angle))
    found = layout.check(name)
    assert found["ok"]
    assert found["slack"]["beam_yaw_span"] == found["slack"]["panel_yaw_span"] == 30
    assert found["slack"].keys() >= {"c4_travel_min", "c4_travel_max", "c3_travel_min", "c3_travel_max", "exit_arc_margin", "vertical_ball", "beam_entry", "mouth_slope", "barrel_to_c3_rim", "plate_border", "c4_mouth_blocked", "helix_to_plate_edge", "beam_to_cheek", "beam_landing_along"}
    assert all(v >= 0 and v == round(v, 2) for v in found["slack"].values())
    for number, slack in ((found["vertical_ball_under_c4_mm"]["diameter"] - 115, "vertical_ball"), (found["travel_deg"]["C4"] - 240, "c4_travel_min"), (found["plate_mm"]["border"] - 20, "plate_border")):
        assert found["slack"][slack] == pytest.approx(number, abs=0.0101)
    parts = {s.label: s for s in solids(cfg)}
    parts["chute_body"] = assembled_shell(cfg)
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
    motor = parts["C4_nema17"]
    bench = found["bench_targets"]
    near([bench["c4_motor_projection_margin_mm"], bench["c4_motor_vertical_gap_mm"]],
         [hole.min.X-motor.bounding_box().max.X, parts["C3_stator"].bounding_box().min.Z-motor.bounding_box().max.Z])
    other = cfg_of(next(n for n in NAMES if n != name))
    assert (cfg.mouth, cfg.c4_at, cfg.c4_exit, cfg.c3_bearing, cfg.helical_heading, cfg.c3_drop) == (
        other.mouth, other.c4_at, other.c4_exit, other.c3_bearing, other.helical_heading, other.c3_drop
    )
    if name == "desktop_3lvl":
        # a ball as wide as a drill rod, straight down between rotor, stator and plate: it just passes, and a little more does not
        ball, (x, y) = found["vertical_ball_under_c4_mm"]["diameter"], found["vertical_ball_under_c4_mm"]["at"]
        px, py = cfg.from_chute(x, y)
        around = [parts[k] for k in ("feeder_plate", "C4_stator", "C4_rotor")]
        rod = [solid(cyl(ball / 2 + more, cfg.under_plate, cfg.feeder_plate_top + 60, px, py)) for more in (-0.05, 0.25)]
        assert an.interferences(rod[:1], around) == [] and an.interferences(rod[1:], around)
        # what C4 stands on of the hole, as the common area of both outlines
        c4, wedge = channel_center(cfg, "C4"), exit_arc(cfg, "C4", 102.5, 130, 0, 1, 20.5)
        under_c4 = (solid(cyl(120, 0, 1, c4.X, c4.Y)) - wedge) & prism(frame.opening(cfg), Plane.XY, 1)
        near([found["c4_mouth_blocked_pct"]], [100 * sum(s.volume for s in under_c4.solids()) / (deck.without_holes().area - deck.area)], 0.06)
        # the beam in the hole, by its free way along X and Y, and in the bin
        entry, = of(solids(cfg, "flow_probes"), "probe_beam_1x15_entry")
        entry = entry.moved(back)
        for i, free in enumerate((found["beam_1x15_mm"]["entry_margin_x"], found["beam_1x15_mm"]["entry_margin_y"])):
            for more, touches in ((-0.05, False), (0.1, True)):  # one way or the other
                shifted = [entry.moved(Location(tuple(way * (free + more) * (k == i) for k in range(3)))) for way in (-1, 1)]
                assert bool(an.interferences(shifted, [turned["feeder_plate"]])) == touches, (i, more)
        throat = solid(box(cfg.throat[0], cfg.throat[2], -cfg.half_width(1), cfg.half_width(1), 0, 800)).faces().filter_by(Plane.XY, reverse=True)
        near([found["beam_1x15_mm"]["throat_margin"]], [min(v.distance_to(f) for v in entry.vertices() for f in throat)])
        across = flat(cfg, BEAM, *cfg.beam_across_entry, cfg.under_plate, 90)
        centred = flat(cfg, BEAM, cfg.beam_drop(90)[0], 0, cfg.throat[3], 90)
        gaps = [across.distance_to(parts[k].moved(back)) for k in ("feeder_plate", "C4_rotor", "C4_stator")]
        near([found["beam_1x15_mm"]["entry_margin_across"]], [min(*gaps, *(centred.distance_to(f) for f in throat))])
    near([found["beam_1x15_mm"]["bin_l1_spare"]], [an.beam_spare(cfg)])
    parted = {pose: of(in_chute(cfg, "chute", flap=pose), "flap_panel_1")[0] for pose in (None, 1)}
    (x0, z0, x1, z1), (hx, hz), w = cfg.throat, cfg.hinge(1), cfg.half_width(1)
    shaft = solid(box(cfg.chute_far, cfg.chute_far + 1, -w, w, 0, z1))
    for pose, tip, wall in ((None, (x0, z0), (x1, z1)), (1, (x1, z1), (x0, z0))):
        says = found["flap_1_mm"]["open" if pose else "rest"]
        corners = [Edge.make_line((x, 1 - w, z), (x, w - 1, z)) for x, z in (tip, wall)]
        assert all(turned["chute_body"].distance_to(e) == pytest.approx(0, abs=1e-6) for e in corners)
        slit, ball = (parted[pose].distance_to(e) for e in corners)
        near([says["slit"], says["largest_ball"]], [slit, ball if pose else min(ball, parted[pose].distance_to(shaft))])
    wall, lowest = found["outer_wall"], of(in_chute(cfg, "chute"), f"flap_panel_{cfg.levels - 1}")[0]
    outside, = _looks_out(cfg, turned["chute_body"])
    near([wall["largest_ball_behind_flaps"]], [lowest.distance_to(shaft)])
    near((wall["x_at_plate"], wall["x_inside"], wall["step_mm"]), (outside.center().X - 3, outside.center().X - 3, 0))
    near([wall["to_frame_x"]], [cfg.frame_x[1] - parts["chute_body"].bounding_box().max.X])
    # both beams that lie in bin 1, lifted off its floor but still between its walls
    probes, bins = of(solids(cfg, "flow_probes"), "probe_beam_1x15_bin1"), of(solids(cfg, "drum", angle=cfg.index_deg(1)), "bin_45")
    near([found["beam_1x15_mm"][f"landing_{k}"] for k in ("along_exit_tangent", "across")],
         [an.clearance_between([p.moved(Location((0, 0, 16)))], bins)["distance_mm"] for p in probes])
    # and both cheeks, by the flat inner faces of the body, from those beams on their whole way down past them
    (a, _), rows = cfg.cheek_face, [z for _, z in cfg.cheek_low]
    size = hypot(a, 1, LEAN_IN)
    cheeks = [f for f in turned["chute_body"].faces() if f.geom_type == GeomType.PLANE and all(abs(p - q) < 1e-6 for p, q in zip((f.normal_at().X, abs(f.normal_at().Y), f.normal_at().Z), (a / size, 1 / size, LEAN_IN / size)))]
    assert len(cheeks) == 2
    for key, turn in zip(("beam_to_cheek_mm", "beam_to_cheek_across_mm"), cfg.beam_turns):
        _, x, y, _ = cfg.beam_drop(turn)
        falls = Pos(x, y, 0) * Rot(0, 0, turn) * box(-BEAM[0] / 2, BEAM[0] / 2, -4, 4, min(rows) - 5, max(rows) + 5)
        near([found["beam_1x15_mm"][key]], [min(f.distance_to(falls) for f in cheeks)])
    swing = Edge.make_line((hx, 0, cfg.under_plate), (hx, 1, cfg.under_plate))
    long = max(hypot(v.X - hx, v.Z - hz) for v in parted[None].vertices())
    near([found["flap_1_mm"]["swing_to_plate"]], [swing.distance_to(Vector(hx, 0, hz)) - long])
    beams, posts = of(parts.values(), "top_beam"), [s for s in of(parts.values(), "post") if s.bounding_box().min.X > 0]
    motor, edge_ = parts["C4_nema17"], cfg.frame_x + cfg.frame_y
    near(list(found["plate_mm"].values())[3:5], [motor.distance_to(solid(prism(frame.opening(cfg), Plane.XY, cfg.feeder_plate_top))), min(edge_[1] - motor.bounding_box().max.X, motor.bounding_box().min.X - edge_[0], edge_[3] - motor.bounding_box().max.Y, motor.bounding_box().min.Y - edge_[2])])
    near(list(found["plate_mm"].values())[:3], [deck.outer_wire().distance_to(edge), *(an.clearance_between(some, [parts["chute_body"]])["distance_mm"] for some in (beams, posts))])
    for group, key in ((("C3_camera_mast", "C4_camera_mast"), "masts_to_edge"), (("C3_stator", "C4_stator"), "channels_to_edge")):
        boxes = [parts[k].bounding_box() for k in group]
        near([found["plate_mm"][key]], [min(min(b.min.X - edge_[0], edge_[1] - b.max.X, b.min.Y - edge_[2], edge_[3] - b.max.Y) for b in boxes)])
    swept = cyl(cfg.drum_outer_radius, 0, cfg.under_plate)
    lip_vertices = turned["chute_body"].vertices()
    assert set(found["corner_to_drum_in_plan_mm"]) == {"psu", "wiring"}
    for level in range(2, cfg.levels + 1):
        # Recover the inner side line from the CAD floor, independent of the nominal wedge angle.
        tray = bin_solid(cfg, level)
        floor = max((f for f in tray.faces().filter_by(Plane.XY) if abs(f.center().Z - cfg.cardboard) < 1e-6), key=lambda f: f.area)
        left, right = sorted((v.X, v.Y) for v in floor.vertices() if v.Y > 0)
        slope = (right[1] - left[1]) / (right[0] - left[0])
        intercept = left[1] - slope * left[0]
        assert tray.bounding_box().max.X >= right[0] + cfg.cardboard  # nominal wall is conservative
        y = cfg.half_width(level)
        assert 2 * y == (60 if level == cfg.levels else 84)
        lip_x, lip_z = cfg.lip(level)
        for side in (-y, y):
            assert any(hypot(v.X - lip_x, v.Y - side, v.Z - lip_z) < 1e-6 for v in lip_vertices)
        gaps = found["lower_bin_delivery"][f"L{level}"]
        for station, x in (("lip", cfg.lip(level)[0]), ("inward", right[0] + cfg.cardboard - 15)):
            angle = atan2(slope, 1) + asin(intercept / hypot(1, slope) / hypot(x, y)) - atan2(y, x)
            near([gaps[f"{station}_mm"], gaps[f"{station}_deg"]], [slope * x + intercept - y, degrees(angle)])
    for key, distance in found["corner_to_drum_in_plan_mm"].items():
        near([distance], [of(solids(cfg, "keepouts"), f"keepout_{key}")[0].distance_to(swept)])
    assert found["vertical_ball_under_c4_mm"]["diameter"] >= 110
    whole = [s.bounding_box() for k, s in parts.items() if k.startswith(("helical_", "roller_", "yoke_", "stringer", "drive_pinion"))]  # with its motor, and its stand on the plate
    assert len(whole) == 10
    bay = of(solids(cfg, "keepouts"), "keepout_electronics")[0]
    near([found["deck_clearance_mm"]["electronics_to_plate_edge"], found["deck_clearance_mm"]["electronics_to_helix"]],
         [bay.distance_to(deck.outer_wire()), min(b.min.X for b in whole) - bay.bounding_box().max.X])
    h, z = found["mini_helical_mm"], cfg.feeder_plate_top
    near((*h["x"], *h["y"], *h["z_over_plate"]), [f(getattr(getattr(b, end), axis) for b in whole) - (z if axis == "Z" else 0) for axis in "XYZ" for end, f in (("min", min), ("max", max))], 0.05)
    lip = mini.lip(cfg)
    near(found["travel_deg"].values(), (travel(cfg, "C3", (lip.X, lip.Y)), travel(cfg, "C4")))
    if name == "desktop_3lvl":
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


def test_slack_is_negative_where_a_check_fails():
    """Every check is no more than the signs of its slacks: a worse layout shows both, whichever way it is worse."""
    base = cfg_of("desktop_3lvl")
    good = layout.check("desktop_3lvl")
    worse = {"c4_exit": (-120.0, {"travel": "c4_travel_max", "beam_enters_flat": "beam_entry"}), "chute_angle": (35.0, {"travel": "c4_travel_min"}), "chute_depth": (72.0, {"shaft_lets_balls_pass": "shaft_ball"}),
             "tip_cover": (4.0, {"flap_1_seals": "flap_1_rest_slit"}), "feet": (10.5, {"whole_mm_cuts": "whole_mm_cuts"}),
             "frame_x": ((-150.0, 290.0), {"electronics_on_deck": "electronics_to_helix", "corner_clears_drum": "wiring_to_drum", "chute_in_frame": "chute_to_frame_x", "plate_holds_the_mouth": "plate_border", "channels_over_plate": "channels_to_plate_edge"}),
             "frame_y": ((-220.0, 190.0), {"helix_over_plate": "helix_to_plate_edge", "corner_clears_drum": "psu_to_drum"}),
             "chute_middle": (90, {"lower_bin_delivery": "L2_lip_mm"}),
             "chute_lower": (64, {"lower_bin_delivery": "L3_inward_deg"}),
             "c4_at": ((231.0, 120.0), {"c4_leaves_the_mouth_free": "c4_mouth_blocked", "beam_enters_flat": "beam_entry_across"}),
             "mouth_support": (55.0, {"beam_enters_flat": "beam_entry_across"}), "cheek_spare": (3.0, {"bin_1_is_easy_to_hit": "cheek_angle"})}
    for field, (value, expected) in worse.items():
        found = layout.check("worse", base.with_(**{field: value}))
        assert found["slack"].keys() == good["slack"].keys() and not found["ok"]
        for check, slack in expected.items():
            assert not found["checks"][check] and found["slack"][slack] < 0 <= good["slack"][slack], (field, found["slack"])
        assert found["ok"] == all(found["checks"].values()) == all(v >= 0 for v in found["slack"].values())


def test_layout_checker_needs_no_kernel():
    """Half a second, and neither build123d nor the kernel is imported (including --set overrides)."""
    code = (
        "import io, json, sys\n"
        "from contextlib import redirect_stdout\n"
        "from tinysorter_cad.cli import main\n"
        "buf = io.StringIO()\n"
        "with redirect_stdout(buf):\n"
        "    main(['check-layout'])\n"
        "base = json.loads(buf.getvalue())\n"
        "buf = io.StringIO()\n"
        "with redirect_stdout(buf):\n"
        "    main(['check-layout', '--set', 'c3_drop=100'])\n"
        "raised = json.loads(buf.getvalue())\n"
        "assert raised[0]['bench_targets']['c4_motor_vertical_gap_mm'] == 25.248\n"
        "assert round(raised[0]['envelope_mm'][2] - base[0]['envelope_mm'][2], 2) == 20.0\n"
        "try:\n"
        "    main(['check-layout', '--set', 'no_such_field=1'])\n"
        "    sys.exit(2)\n"
        "except SystemExit as e:\n"
        "    assert 'no_such_field' in str(e)\n"
        "sys.exit(bool({'build123d', 'nanocct', 'numpy'} & set(sys.modules)))\n"
    )
    start = time.perf_counter()
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, check=False, encoding="utf-8")
    assert done.returncode == 0, done.stderr
    assert time.perf_counter() - start < 2  # 0.1 s on its own; loose, for a busy machine

@pytest.mark.parametrize("name", NAMES)
def test_bin_nets(name):
    from tinysorter_cad.bins import bin_pattern

    cfg = cfg_of(name)
    for level, count in enumerate(cfg.bin_counts, 1):
        floor = [Vector(*p) for p in cfg.bin_floor(count)]
        face, folds = bin_pattern(cfg, level)
        assert face.is_valid and not face.inner_wires()
        assert face.bounding_box().size.X <= 400 and face.bounding_box().size.Y <= 300
        assert len(folds) == len(floor) + 4
        high, low = cfg.wall_height(level), cfg.front_height(level)
        for p, q in zip(floor, floor[1:] + floor[:1]):
            along = (q - p).normalized()
            out = Vector(along.Y, -along.X)
            side = abs(along.X) > 0.5
            def trim(v):
                return 0 if side else 0.2 + (cfg.cardboard if abs(v.Y) > 1e-6 else 0)
            start, end = p + along * trim(p), q - along * trim(q)
            assert any((e @ 0 - start).length < 1e-6 and (e @ 1 - end).length < 1e-6 for e in folds)
            # Fold the rim back through 90 degrees. Both ends and the changes of slope must match the solid.
            points = [start, end]
            if side:
                points.extend(p + along * ((x - p.X) / along.X) for x in (low_from(cfg, level), low_from(cfg, level) - high + low))
            for v in points:
                height = min(high, max(low, low + low_from(cfg, level) - v.X))
                assert face.outer_wire().distance_to(v + out * height) < 1e-5
                assert bin_solid(cfg, level).distance_to(v + Vector(0, 0, height)) < 1e-5


@pytest.mark.release
@pytest.mark.parametrize("name", NAMES)
def test_bench_files(name, tmp_path):
    import struct
    from collections import Counter

    import ezdxf
    from ezdxf import bbox

    from tinysorter_cad.bench import export_bench

    cfg = cfg_of(name)
    paths = export_bench(tmp_path, name)
    expected = {s.label for s in solids(cfg, "chute", "feeder") if s.mat.startswith("print")}
    assert {p.stem for p in paths if p.suffix == ".stl"} == expected
    assert len(expected) == (26 if cfg.levels == 3 else 22)
    assert len(paths) == len(expected) + 4 + cfg.levels
    for path in paths:
        if path.suffix == ".stl":
            data = path.read_bytes()
            assert len(data) == 84 + 50 * struct.unpack_from("<I", data, 80)[0] > 84
            edges = Counter()
            for row in struct.iter_unpack("<12fH", data[84:]):
                vertices = [row[i:i+3] for i in (3, 6, 9)]
                assert len(set(vertices)) == 3
                edges.update(zip(vertices, vertices[1:] + vertices[:1]))
            assert all(n == edges[b, a] == 1 for (a, b), n in edges.items()), path
            for axis in zip(*(a for a, _ in edges)):
                assert -1e-5 <= min(axis) <= 0.04 and max(axis) <= 220
        elif path.suffix == ".dxf":
            doc = ezdxf.readfile(path)
            model = doc.modelspace()
            assert doc.units == 4 and not doc.audit().has_errors
            limits = bbox.extents(model)
            assert limits.extmin.isclose((0, 0, 0), abs_tol=1e-5)
            assert limits.extmax.x <= 400 and limits.extmax.y <= 300 and abs(limits.extmax.z) < 1e-5
            layers = Counter(e.dxf.layer for e in model)
            assert layers["CUT"] and set(layers) <= {"CUT", "FOLD"}
            if path.stem.startswith("bin_"):
                assert layers["FOLD"] == (9 if "45deg" in path.stem else 8)
            else:
                assert not layers["FOLD"]
                assert len(model.query("CIRCLE")) == {"roller_cradle": 8, "calibration_6mm": 4, "c3_stand": 0}[path.stem]
