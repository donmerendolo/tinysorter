"""Project-specific checks for tinysorter's current Phase-1 schematic architecture: given rules from ADR 0003 and testable consequences of docs/design-couplings.md (no forced 1:1 coupling-to-test mapping)."""

import subprocess
import sys
import time
from functools import lru_cache
from itertools import product
from math import acos, cos, degrees, hypot, radians, tan

import pytest
from build123d import Cone, Edge, GeomType, Location, Plane, Pos, Vector, Wire

from machine import FLAPS, LEVELS, NAMES, cfg_of, of, solid, solids
from tinysorter_cad import analysis as an
from tinysorter_cad import chute, feeder, frame, layout, mini_helical as mini, zones
from tinysorter_cad.assembly import build_sorter
from tinysorter_cad.bins import bin_solid, payload
from tinysorter_cad.channels import LENS, channel_center, exit_arc, travel
from tinysorter_cad.core import MID, MIN, box, cyl, leaves, polygon, prism
from tinysorter_cad.params import C3_TO_C4, SorterConfig

BEAM, PANEL = (119.2, 8.0, 7.4), (87.8, 39.8, 7.4)  # of the contract, not taken from the model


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
    assert travel(cfg, "C3", (lip.X, lip.Y)) >= 170 and 205 <= travel(cfg, "C4") <= 250
    assert an.interferences([s for s in others if s.kind != "helical_barrel"], channels) == []


# Piece flow, sealing & 1x15 beam envelope ----------------------------------------------

def in_chute(cfg, *names, **pose) -> list:
    """Solids of the machine in the frame of the chute."""
    back = Location((0, 0, 0), (0, 0, -cfg.chute_angle))
    return [s.moved(back) for s in solids(cfg, *names, **pose)]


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
    assert arc.distance_to(Wire.make_polygon([(*p, z) for p in corners], close=True)) >= 5
    through = solid(prism(corners, Plane.XY.offset(cfg.under_plate), cfg.feeder_plate_thickness))
    probe, = of(solids(cfg, "flow_probes"), "probe_c4_exit_arc")
    assert probe.bounding_box().min.Z == pytest.approx(cfg.throat[1])
    for flap in (None, 1):
        around = [s for part_ in ("frame", "shaft_and_drive", "drum", "chute", "feeder") for s in solids(cfg, part_, flap=flap if part_ == "chute" else None)]
        assert an.interferences([through, probe], around) == []
    # and it falls on both sides of the hinge, which is what flap 1 parts
    x = [v.X for v in probe.moved(Location((0, 0, 0), (0, 0, -cfg.chute_angle))).vertices()]
    assert min(x) < cfg.hinge(1)[0] - 20 and max(x) >= cfg.hinge(1)[0] + 10


def _looks_out(cfg, body) -> list:
    """Every flat face of the chute that looks away from the drum and has nothing of the chute before it, from the top down, in the frame of the chute."""
    faces = [f for f in body.faces() if f.geom_type == GeomType.PLANE and f.normal_at().X > 0.02]
    return sorted((f for f in faces if f.bounding_box().min.X > cfg.chute_near + 40), key=lambda f: -f.center().Z)


def test_outer_wall_is_vertical_with_one_step(cfg):
    """From the plate to over the open flap 1 the outer wall is one vertical plane, then it steps out once, and from there to the lowest ramp it is one vertical plane again:
    no taper at its foot, and no notch, for it never comes back in. The inside does the same, 3 mm further in."""
    body, = of(in_chute(cfg, "chute"), "chute_body")
    upper, step, shaft = _looks_out(cfg, body)
    (_, _, x1, z1), x, t, top = cfg.throat, cfg.chute_far, cfg.chute_wall, cfg.under_plate
    for face, at in ((upper, x1 + t), (shaft, x + t)):
        b = face.bounding_box()
        assert tuple(face.normal_at()) == pytest.approx((1, 0, 0), abs=1e-9) and b.min.X == pytest.approx(at) and b.max.X == pytest.approx(at)
    u, s, low = upper.bounding_box(), step.bounding_box(), shaft.bounding_box()
    assert u.max.Z == pytest.approx(top) and u.min.Z == pytest.approx(s.max.Z) and s.min.Z == pytest.approx(low.max.Z) and low.min.Z == pytest.approx(cfg.foot[1][1])
    assert degrees(acos(step.normal_at().Z)) == pytest.approx(48.2, abs=0.1) and x - x1 <= 15 and low.size.Z >= {2: 60, 3: 180}[cfg.levels]
    # the flat of the shaft is as wide as the chute at every height
    rows = [(low.max.Z, cfg.half_width(1)), *((z, w) for z, w in cfg.widths if low.min.Z < z < low.max.Z)]
    (za, wa), (zb, wb) = rows[-1], next((z, w) for z, w in cfg.widths if z < low.min.Z)
    rows.append((low.min.Z, wb + (wa - wb) * (low.min.Z - zb) / (za - zb)))
    assert shaft.area == pytest.approx(sum((za - zb) * (wa + wb + 2 * t) for (za, wa), (zb, wb) in zip(rows, rows[1:])), rel=1e-6) and not shaft.inner_wires()
    # whole and as thick as said, all the way down
    walls = [[(x1 + 0.05, z1), (x1 + t - 0.05, z1), (x1 + t - 0.05, top), (x1 + 0.05, top)], [(x + 0.05, cfg.foot[0][1]), (x + t - 0.05, cfg.foot[0][1]), (x + t - 0.05, cfg.step_low - 4), (x + 0.05, cfg.step_low - 4)],
             [(x + 0.05, cfg.step_low + 0.2), (x1 + 0.05, z1 + 0.2), (x1 + 2.9, z1 + 0.2), (x + 2.9, cfg.step_low + 0.2)]]
    assert an.filled(body, [solid(prism(p, Plane.XZ, 24, both=True)) for p in walls])


def test_flap_1_seals_the_other_way(cfg):
    """At rest nothing gets from the throat into level 1, and open nothing into the shaft: the tip hides behind the end of the wall over it, a slit narrower than
    any LEGO is left, and no line of sight leads past the flap."""
    (x0, z0, x1, z1), (hx, hz), w, top = cfg.throat, cfg.hinge(1), cfg.half_width(1), cfg.under_plate
    body, = of(in_chute(cfg, "chute"), "chute_body")
    # where a piece would be behind the flap: over bin 1, or in the shaft
    behind = {None: [(x, cfg.lip(1)[1] + 6) for x in (140, 155, 164)], 1: [(x, hz - 25) for x in (hx + 2, 235, cfg.chute_far - 1)]}
    for pose, corner in ((None, (x0, z0)), (1, (x1, z1))):
        flap, = of(in_chute(cfg, "chute", flap=pose), "flap_panel_1")
        b = flap.bounding_box()
        assert b.size.Y >= 2 * w - 1.001
        edge = Edge.make_line((corner[0], 1 - w, corner[1]), (corner[0], w - 1, corner[1]))
        assert body.distance_to(edge) == pytest.approx(0, abs=1e-6) and 1.0 <= flap.distance_to(edge) <= 2.5
        assert b.min.X < x0 - 1 if pose is None else b.max.X > x1 + 1
        faces = [f for f in flap.faces() if f.geom_type == GeomType.PLANE and f.area > 5000 and f.normal_at().Z > 0.1]
        assert [degrees(acos(f.normal_at().Z)) for f in faces] == [pytest.approx(cfg.flap_1_rest if pose is None else cfg.flap_1_open)]
        assert cfg.flap_1_rest >= 48 and 38 <= cfg.flap_1_open <= 42
        sights = [((a, y, max(z0, z1)), (x, y / 2, z)) for a, y, (x, z) in product((x0 + 0.1, hx, x1 - 0.1), (1 - w, 0), behind[pose])]  # that far down the chute is narrower
        if pose:  # and straight down, from anywhere in the mouth beyond the hinge
            sights += [((a, y, top), (a, y, hz - 25)) for a, y in product((hx, hx + 20, hx + 40, x1 - 0.05), (1 - w, 0))]
        for sight in sights:
            line = Edge.make_line(*sight)
            assert flap.intersect(line) or body.intersect(line), (pose, sight)
        assert an.interferences([body], [flap]) == []


def test_closed_lower_flaps(cfg):
    """The window of every lower level is closed by its flap, and a 64 mm ball passes behind it, down along the outer wall."""
    body, = of(in_chute(cfg, "chute"), "chute_body")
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
    """All that leans is steep, and the mouth leaves no shelf: its inner wall comes down to the end of the resting flap 1, and the other three go straight on."""
    body, = of(in_chute(cfg, "chute"), "chute_body")
    (x0, z0, x1, z1), w, top, k = cfg.throat, cfg.half_width(1), cfg.under_plate, cfg.funnel
    slopes = {}  # of every flat face of the shaft and the mouth that looks up and is not the rim: the ramps of 38 deg look towards the drum
    for f in body.faces():
        n, at = f.normal_at(), f.center()
        if f.geom_type == GeomType.PLANE and 0.02 < n.Z < 0.999 and (at.X >= cfg.chute_near or at.Z > z0 + 3):
            slopes[at.Z, at.Y, at.X] = degrees(acos(n.Z))
            assert slopes[at.Z, at.Y, at.X] >= 48 or (slopes[at.Z, at.Y, at.X] == pytest.approx(38) and n.X < -0.6), at
    assert len([z for z, *_ in slopes if z > z0 + 5]) == 1
    rim = [(x0 - (top - z0) / k, 0), (x1, 0), (cfg.hinge(1)[0], w), (cfg.hinge(1)[0], -w)]
    assert all(body.distance_to(Vector(x, y, top)) == pytest.approx(0, abs=1e-6) for x, y in rim)
    # just over the throat the opening is no wider than the throat itself, and the three straight walls are whole up to the plate
    ring = [box(x0 - 3, x0 - 0.5, -w, w, z0, z0 + 0.4), box(x1 + 0.1, x1 + 2.9, -w, w, z1, top), *(box(x0, x1, *y, z0 - 5, top) for y in ((w + 0.1, w + 2.9), (-w - 2.9, -w - 0.1)))]
    assert an.filled(body, [solid(b) for b in ring])
    assert an.interferences([solid(box(x0 + 0.1, x1 - 0.1, 0.1 - w, w - 0.1, z0, top))], [body]) == []


def _cheek(body, x, za, zb, xa, xb) -> float:
    """y of the inner face of a cheek just over its lower edge."""
    z = max(zb, za + (zb - za) * (x - xa) / (xb - xa)) + 0.05
    return min(e.bounding_box().min.Y for e in body.intersect(Edge.make_line((x, 0, z), (x, 100, z))).edges())


def test_level_1_drops_into_bin_1_alone(cfg):
    """The way out over level 1 ends inside the walls of bin 1, whose width falls inwards: whatever leaves it, lands in that bin, also if the drum stops 1.5 deg off."""
    body, = of(in_chute(cfg, "chute"), "chute_body")
    (xa, za), (xb, zb), (end, _) = chute.cheek_low(cfg)
    spots = {x: _cheek(body, x, za, zb, xa, xb) for x in (xa + 0.1, 130, 135, 140, 145, 150, 158, end - 1)}  # the inner face of a cheek, on the solid
    for x, y in spots.items():  # it is a whole wall there, on both sides
        z = max(zb, za + (zb - za) * (x - xa) / (xb - xa)) + 0.5
        assert an.filled(body, [solid(box(x, x + 0.2, *sorted((s * (y + 0.4), s * (y + 2.4))), z, z + 0.5)) for s in (-1, 1)]), x
    slack = degrees(min((cfg.bin_inside(x) - y) * cos(radians(30)) / hypot(x, y) for x, y in spots.items()))
    assert slack >= 1.5 and layout.cheek_slack(cfg) == pytest.approx(slack, abs=0.06)
    # and a column as wide as that comes down to the floor without touching a wall of cardboard, with the drum off by that much either way
    z = cfg.level_z(1) + cfg.cardboard
    column = [(x, s * spots[x]) for s, xs in ((-1, (*spots,)), (1, (*spots,)[::-1])) for x in xs]
    for off, touches in ((-1.5, False), (0, False), (1.5, False), (3, True)):
        bins = of(in_chute(cfg, "drum", angle=cfg.index_deg(1) + off), "bin_60")
        assert bool(an.interferences([solid(prism(column, Plane.XY.offset(z + 0.1), 80))], bins)) == touches, off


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
        way = [flat(cfg, BEAM, *p, turn).moved(place) for p in path]
        assert static.interferences(way) == [], an.format_clashes(way, machine)
        assert (probe.center() - way[-1].center()).length < 0.2
        assert static.interferences([probe]) == [] and static.interferences([probe.moved(Location((0, 0, -0.2)))])  # it lies on the floor
        assert layout.beam_landing(cfg, turn) >= 3


def test_beam_1x15_fits_bin_1_at_every_angle():
    """No dead angle: where it has the most room it lies flat on the floor of the bin, clear of every wall. The floor is the same on both machines."""
    cfg = cfg_of("desktop_3lvl")
    tray = bin_solid(cfg, 1)
    for size, fits in ((BEAM, True), ((180.0, 8.0, 7.4), False)):
        placed = []
        for yaw in range(0, 91, 5) if fits else (0, 45):
            room, (x, y) = layout.bin_room(cfg, size, yaw)
            assert (room >= 5) == fits, yaw
            grown = (size[0] + 10, size[1] + 10, size[2]) if fits else size  # so it is clear by 5 mm on every side
            placed.append(flat(cfg, grown, x, y, cfg.cardboard + 0.05, yaw))
            if yaw in (0, 5, 60, 90) and fits:  # and the number itself; lifted, so that the nearest thing is a wall
                assert an.clearance_between([flat(cfg, size, x, y, cfg.cardboard + 17, yaw)], [tray])["distance_mm"] == pytest.approx(room, abs=0.02), yaw
        hits = an.interferences(placed, [tray])
        assert (hits == []) if fits else (len(hits) == len(placed)), (size, hits)


def test_flat_parts_fall_past_c4_at_many_angles():
    """A 1 x 15 beam need not leave C4 along the tangent, and a flat 5 x 11 frame passes as well: at both ends of the span that `check-layout` gives, and in the throat.
    From the throat up both machines are the same, but for their height."""
    cfg, other = map(cfg_of, NAMES)
    assert [v for p in cfg.mouth for v in p] == pytest.approx([v for p in other.mouth for v in p]) and cfg.throat[::2] == pytest.approx(other.throat[::2])
    assert [z - cfg.under_plate for z in cfg.throat[1::2]] == pytest.approx([z - other.under_plate for z in other.throat[1::2]])
    around = [*of(in_chute(cfg, "feeder"), "C4_stator", "C4_rotor"), *of(in_chute(cfg, "frame"), "feeder_plate")]
    body, z = of(in_chute(cfg, "chute"), "chute_body"), cfg.throat[1]
    middle = (cfg.throat[0] + cfg.throat[2]) / 2
    for size, least in ((BEAM, 85), (PANEL, 55)):
        low, high, room, spots = layout.flat_yaw(cfg, size)
        assert high - low >= least and low < 0 < high and room >= 4
        for yaw, (x, y) in zip((low, high), spots):
            parts = [flat(cfg, size, x, y, cfg.feeder_plate_top - 3 + dz, cfg.c4_exit + 90 + yaw) for dz in (0, 19)]  # in the hole, and beside the rotor
            assert an.interferences(parts, around) == [] and 1 - 0.02 <= an.clearance_between(parts, around)["distance_mm"] <= 2.5
        turn = layout.throat_yaw(cfg, size)
        assert turn >= 45
        for more, touches in ((0, False), (8, turn < 90)):  # the panel may lie there any way
            assert all(bool(an.interferences([flat(cfg, size, middle, 0, z, 90 + s * (turn + more))], body)) == touches for s in (-1, 1)), (size, more)


# Bin grading & capacities --------------------------------------------------------------

def test_bin_counts_and_volumes(cfg):
    want = {2: ((6, 16), 22, (0.55, 0.25)), 3: ((6, 12, 16), 34, (0.55, 0.25, 0.2))}[cfg.levels]
    assert (cfg.bin_counts, cfg.bin_count) == want[:2]
    drum = solids(cfg, "drum")
    for level, (n, litres) in enumerate(zip(cfg.bin_counts, want[2]), start=1):
        assert len([s for s in drum if s.label.startswith(f"bin_L{level}_")]) == n
        assert payload(cfg, level).volume / 1e6 >= litres
    for counts in ((6,), (6, 6), (16, 12, 6), (6, 10, 16), (8, 12, 16)):
        with pytest.raises(ValueError):
            SorterConfig(bin_counts=counts)


# Envelopes & PSU safety ----------------------------------------------------------------

def test_desktop_footprint_and_fabrication_envelopes(cfg):
    zone, bars = solids(cfg, "keepouts"), [s for s in solids(cfg) if s.mat == "extrusion"]
    sorter = build_sorter(cfg, 0.0)  # after `solids`, which poses the machine again
    b, high = an.envelope(sorter), {2: 653, 3: 770}[cfg.levels]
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


# Frame, plate & core-mounted drive ------------------------------------------------------

def test_four_corner_posts_whole_beams_and_plate_border(cfg):
    """A post in every corner, full beams between them along both long sides, and a rectangular plate that is whole round the mouth."""
    parts, x0, x1 = solids(cfg), *cfg.frame_x
    posts = [s.bounding_box() for s in of(parts, "post")]
    assert sorted((round(b.center().X, 6), round(b.center().Y, 6)) for b in posts) == [(-207.5, -187.5), (-207.5, 187.5), (272.5, -187.5), (272.5, 187.5)]
    assert {(b.min.Z, round(b.max.Z, 6)) for b in posts} == {(10, cfg.under_plate)} and cfg.under_plate <= {2: 350, 3: 467}[cfg.levels]
    for kind in ("base_beam", "top_beam"):
        assert sorted(round(s.volume / 400) for s in of(parts, kind)) == [355, 460, 460]
    plate, = of(parts, "feeder_plate")
    deck = max(plate.faces().filter_by(Plane.XY), key=lambda f: f.center().Z)
    hole, = deck.inner_wires()
    assert deck.without_holes().area == pytest.approx((x1 - x0) * 395) and deck.outer_wire().distance_to(hole) >= 15 - 1e-6 and len(hole.edges()) == 4
    assert (deck.without_holes().area - deck.area) / 100 >= 170
    body = of(parts, "chute_body", "flap_panel")
    assert an.clearance_between(body, [s for s in parts if s.mat == "extrusion"])["distance_mm"] >= 5 - 1e-6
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
    bins, top = of(parts, "bin_60"), max(of(parts, "shelf"), key=lambda s: s.bounding_box().max.Z)
    tall = max(s.bounding_box().max.Z for s in bins)
    # the motor reaches down between the bins, the wide head of the mount stays over them, also over one that is lifted out
    assert motor.bounding_box().min.Z < tall and an.clearance_between([mount, motor], bins[:2])["distance_mm"] >= 6 - 1e-6  # a round neck: every bin is as far
    assert an.interferences([solid(cyl(200, tall + 5, under) - cyl(42, 0, under + 1))], [mount]) and an.interferences([solid(cyl(200, tall - 5, tall + 5) - cyl(42, 0, under))], [mount]) == []
    assert bearing.bounding_box().min.Z == pytest.approx(mount.bounding_box().min.Z)
    assert min(s.bounding_box().min.Z for s in (*of(parts, "top_journal"), mount)) - top.bounding_box().max.Z >= 5 - 1e-6  # straight up, so any other way is longer
    corridor, = of(solids(cfg, "keepouts"), "keepout_bin_pullout")
    assert under - 20 - corridor.bounding_box().max.Z >= 5  # to the top beam over it
    assert an.clearance_between([motor], of(parts, "gantry_beam"))["distance_mm"] == 7
    assert an.clearance_between([motor, mount], [above])["distance_mm"] >= cfg.feeder_plate_thickness
    assert sum(len(f.inner_wires()) for f in plate.faces().filter_by(Plane.XY)) == 2  # the hole over the chute alone, on both sides
    # the seat holds the bearing all round, and nothing of the mount touches motor or coupler from the side
    assert an.interferences([solid(cyl(24, under - 101, under - 89) - cyl(23, under - 102, under - 88))], [mount])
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
    square = min(187.5 - abs(c.Y), 272.5 - c.X, c.X + 207.5)  # a foot in every corner
    assert tips["edge_margin_mm"] == pytest.approx(square, abs=0.06) and square >= 175
    assert an.tipping(cfg, an.MassProps(1.0, (270.0, 190.0, 0.0)), 1.0)["edge_margin_mm"] < 0 < an.tipping(cfg, an.MassProps(1.0, (270.0, 185.0, 0.0)), 1.0)["edge_margin_mm"]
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
    assert found["slack"].keys() >= {"c4_travel_min", "c4_travel_max", "c3_travel", "exit_arc_margin", "vertical_ball", "beam_entry", "mouth_slope", "barrel_to_c3_rim", "plate_border"}
    assert all(v >= 0 and v == round(v, 2) for v in found["slack"].values())
    for number, slack in ((found["vertical_ball_under_c4_mm"]["diameter"] - 72, "vertical_ball"), (found["travel_deg"]["C4"] - 205, "c4_travel_min"), (found["plate_mm"]["border"] - 15, "plate_border")):
        assert found["slack"][slack] == pytest.approx(number, abs=0.0101)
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
    throat = solid(box(cfg.throat[0], cfg.throat[2], -cfg.half_width(1), cfg.half_width(1), 0, 800)).faces().filter_by(Plane.XY, reverse=True)
    near([found["beam_1x15_mm"]["throat_margin"]], [min(v.distance_to(f) for v in entry.vertices() for f in throat)])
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
    upper, _, outside = _looks_out(cfg, turned["chute_body"])
    near([wall["largest_ball_behind_flaps"]], [lowest.distance_to(shaft)])
    near((wall["x_at_plate"], wall["x_inside"], wall["step_mm"]), (upper.center().X - 3, outside.center().X - 3, outside.center().X - upper.center().X))
    near([wall["to_frame_x"]], [cfg.frame_x[1] - parts["chute_body"].bounding_box().max.X])
    # both beams that lie in bin 1, lifted off its floor but still between its walls
    probes, bins = of(solids(cfg, "flow_probes"), "probe_beam_1x15_bin1"), of(solids(cfg, "drum", angle=cfg.index_deg(1)), "bin_60")
    near([found["beam_1x15_mm"][f"landing_{k}"] for k in ("along_exit_tangent", "across")],
         [an.clearance_between([p.moved(Location((0, 0, 12)))], bins)["distance_mm"] for p in probes])
    swing = Edge.make_line((hx, 0, cfg.under_plate), (hx, 1, cfg.under_plate))
    long = max(hypot(v.X - hx, v.Z - hz) for v in parted[None].vertices())
    near([found["flap_1_mm"]["swing_to_plate"]], [swing.distance_to(Vector(hx, 0, hz)) - long])
    beams, posts = of(parts.values(), "top_beam"), [s for s in of(parts.values(), "post") if s.bounding_box().min.X > 0]
    near(found["plate_mm"].values(), [deck.outer_wire().distance_to(edge), *(an.clearance_between(some, [parts["chute_body"]])["distance_mm"] for some in (beams, posts))])
    assert found["vertical_ball_under_c4_mm"]["diameter"] >= 72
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


def test_slack_is_negative_where_a_check_fails():
    """Every check is no more than the signs of its slacks: a worse layout shows both, whichever way it is worse."""
    base = cfg_of("desktop_3lvl")
    good = layout.check("desktop_3lvl")
    worse = {"c4_exit": (-60.0, {"travel": "c4_travel_max"}), "chute_angle": (40.0, {"travel": "c4_travel_min"}), "chute_depth": (71.0, {"shaft_lets_balls_pass": "shaft_ball"}),
             "tip_cover": (4.0, {"flap_1_seals": "flap_1_rest_slit"}), "feet": (10.5, {"whole_mm_cuts": "whole_mm_cuts"}),
             "chute_entry": (150.0, {"chute_in_frame": "chute_to_frame_x", "plate_holds_the_mouth": "plate_border"}), "cheek_spare": (3.0, {"bin_1_is_easy_to_hit": "cheek_angle"})}
    for field, (value, expected) in worse.items():
        found = layout.check("worse", base.with_(**{field: value}))
        assert found["slack"].keys() == good["slack"].keys() and not found["ok"]
        for check, slack in expected.items():
            assert not found["checks"][check] and found["slack"][slack] < 0 <= good["slack"][slack], (field, found["slack"])
        assert found["ok"] == all(found["checks"].values()) == all(v >= 0 for v in found["slack"].values())


def test_layout_checker_needs_no_kernel():
    """Half a second, and neither build123d nor the kernel is imported."""
    code = ("import sys; from tinysorter_cad.cli import main; main(['check-layout']); "
            "sys.exit(bool({'build123d', 'nanocct', 'numpy'} & set(sys.modules)))")
    start = time.perf_counter()
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, check=False)
    assert done.returncode == 0, done.stderr
    assert time.perf_counter() - start < 2  # 0.1 s on its own; loose, for a busy machine
