"""What holds for any machine of this kind: nothing overlaps, reserved space stays free, what moves moves freely, and the checkers see a real clash."""

import json
import re
import shutil
import struct
import subprocess
import sys
import time
from importlib.metadata import version
from importlib.resources import files
from math import hypot

import pytest
from build123d import Compound, Location, Vector

from machine import FLAPS, LEVELS, NAMES, cfg_of, of, solid, solids
from tinysorter_cad import analysis as an
from tinysorter_cad import chute, cli, diff, export, inspect, mini_helical as mini
from tinysorter_cad.assembly import MACHINE_SUBASSEMBLIES, SUBASSEMBLIES, build_sorter, sub
from tinysorter_cad.bins import bin_centers
from tinysorter_cad.core import MATERIALS, box, cyl, leaves
from tinysorter_cad.params import PRESETS, VIEW_ANGLES, SorterConfig


@pytest.fixture(params=NAMES)
def cfg(request) -> SorterConfig:
    return cfg_of(request.param)


# Fit ------------------------------------------------------------------------------

@pytest.mark.parametrize("half", ["drum", "rest"])
def test_no_two_parts_overlap(cfg, half):
    drum, rest = solids(cfg, "drum"), solids(cfg, *(n for n in MACHINE_SUBASSEMBLIES if n != "drum"))
    if half == "drum":
        assert an.interferences(drum, rest) == [], an.format_clashes(drum, rest)
    own = drum if half == "drum" else rest
    assert an.self_interferences(own) == [], an.format_clashes(own, self_mode=True)
    assert all(an.is_valid(s) for s in (drum if half == "drum" else rest))


def test_keepouts_stay_free(cfg):
    """No solid of the machine stands in reserved space. The one crossing is declared: cables pass the feeder plate, where Phase 3 cuts a slot."""
    zones, machine = solids(cfg, "keepouts"), solids(cfg)
    assert {s.kind for s in zones} == {"keepout_psu", "keepout_electronics", "keepout_wiring", "keepout_bin_pullout", *(f"keepout_servo_{i}" for i in range(1, cfg.levels))}
    crossing = [("keepout_wiring", "feeder_plate", pytest.approx(24 * 16 * cfg.feeder_plate_thickness))]
    assert an.interferences(zones, machine) == crossing, an.format_clashes(zones, machine)
    assert an.self_interferences(zones) == [], an.format_clashes(zones, self_mode=True)
    for level in range(1, cfg.levels):
        posed = solids(cfg, "chute", flap=level)
        assert an.interferences(zones, posed) == [], an.format_clashes(zones, posed)
    # 18 mm off the drum for what carries 24 V, and 10 mm for cables
    tall = cfg.under_plate
    assert an.interferences(of(zones, "keepout_psu", "keepout_electronics"), [solid(cyl(cfg.drum_outer_radius + 18, 0, tall))]) == []
    assert an.interferences(of(zones, "keepout_wiring"), [solid(cyl(cfg.drum_outer_radius + 10, 0, tall))]) == []
    # The grommet ends flush against the underside of the electronics.
    bay, wires = (of(zones, k)[0].bounding_box() for k in ("keepout_electronics", "keepout_wiring"))
    assert bay.min.Z == pytest.approx(cfg.feeder_plate_top) and wires.max.Z == pytest.approx(bay.min.Z)
    assert cfg.frame_x[0] <= bay.min.X < bay.max.X <= 0 and cfg.frame_y[0] <= bay.min.Y < bay.max.Y <= 0
    assert bay.min.Z - max(s.bounding_box().max.Z for s in solids(cfg, "drum")) >= 80
    electronics, = of(zones, "keepout_electronics")
    plate, = of(machine, "feeder_plate")
    assert electronics.distance_to(plate) == pytest.approx(0)
    # All feeder solids are covered by the machine check above. Bound both viewing cones
    # by their lowest plane and the rotating barrel by its complete swept envelope.
    assert bay.max.Z < cfg.feeder_plate_top + min(cfg.channel_at(k)[2] for k in ("C3", "C4")) + 70
    where = Location((0, 0, cfg.feeder_plate_top)) * mini.tilted_frame(cfg).location
    for s in [*of(machine, "yoke_", "stringer"), *(solid(where * b) for b in mini.barrel_sweep())]:
        assert s.bounding_box().min.X - bay.max.X >= 40
    assert bay.min.X <= wires.min.X and wires.max.X <= bay.max.X and bay.min.Y <= wires.min.Y and wires.max.Y <= bay.max.Y


# Movement --------------------------------------------------------------------------

def test_drum_rotates_cleanly(cfg):
    """All the parts that stand still, over the 45 deg after which level 1 looks the same: one and a half of the 30 deg of level 2, and twice the 22.5 deg of level 3."""
    still = [s for s in solids(cfg, "frame", "chute", "shaft_and_drive", "keepouts") if s.bounding_box(optimal=False).min.Z < cfg.under_plate]
    faces = [(f, b) for s in solids(cfg, "chute") for f, b in an._boxes(s.faces())
             if hypot(max(b[0], 0), max(b[1], -b[4], 0)) < cfg.drum_outer_radius + 3.9]  # no part of the drum reaches beyond its radius
    drum = solids(cfg, "drum")
    assert max(v.X**2 + v.Y**2 for s in drum for v in s.vertices()) <= (cfg.drum_outer_radius + 1e-6) ** 2
    discs = [solid(cyl(cfg.drum_outer_radius, cfg.level_z(n) - cfg.deck_ply, cfg.level_z(n))) for n in range(1, cfg.levels + 1)]
    assert an.clearance_to_faces(discs, faces, 3.95) >= 3.9
    hits = an.StaticSet(still).check_rotation(drum, [k * 2.8125 for k in range(16)])
    assert hits == [], f"first at {hits[0][0]} deg, " + an.format_clashes([s.moved(Location((0, 0, 0), (0, 0, hits[0][0]))) for s in drum], still)
    x0, y0, y1 = min(b[0] for _, b in faces) - 3.9, min(b[1] for _, b in faces) - 3.9, max(b[4] for _, b in faces) + 3.9
    # from the middle of the chute: a wall, a quarter, both centres, and for 8 bins 19 deg, where a wall passes the bend in the lower edge of a cheek
    for angle in (0, 15, 19, 22.5, 33.75):
        bins = [s.moved(Location((0, 0, 0), (0, 0, cfg.chute_angle + angle))) for s in of(drum, "bin_")]
        near = [s for s, b in an._boxes(bins) if b[3] >= x0 and b[4] >= y0 and b[1] <= y1]
        assert near and an.clearance_to_faces(near, faces, 3.95) >= 3.9, angle


@pytest.mark.parametrize("name,level", FLAPS)
def test_flap_swings_free(name, level):
    cfg = cfg_of(name)
    kinds = (f"flap_panel_{level}", f"pivot_{level}") + (("stop_arm",) if level == 1 else ())
    still = [s for s in solids(cfg, "drum", "frame", "chute", "keepouts") if s.kind not in kinds]
    static, node, mount = an.StaticSet(still), sub(build_sorter(cfg, 0.0), "chute"), Location((0, 0, 0), (0, 0, cfg.chute_angle))
    full = chute.open_angle(cfg, level)
    assert full == {1: 92, 2: 52}[level]
    for turn in (full * k / 6 for k in range(7)):
        chute.set_flaps(cfg, node, level, turn)  # leaves the chute at its own origin
        moving = of(leaves(node, mount), *kinds)
        assert static.interferences(moving) == [], f"{turn} deg, " + an.format_clashes(moving, still)
    chute.set_flaps(cfg, node, None)


def test_helix_turns_free(cfg):
    """The barrel fills its own sweep, which clears everything but the rollers and the pinion that it lies on, and the channels by 5 mm."""
    where = Location((0, 0, cfg.feeder_plate_top)) * mini.tilted_frame(cfg).location
    around = [s for s in solids(cfg, "feeder", "frame", "shaft_and_drive", "keepouts") if s.kind != "helical_barrel"]
    rollers, touching = of(around, "roller_608"), ("drive_pinion", "roller_608")

    def sweep(play=0.0):
        return [solid(where * s) for s in mini.barrel_sweep(play)]

    # The tip cylinders overlap by design. Check the indexed tooth solids against
    # one another and the continuous sweep against everything except that mesh.
    fixed = [s for s in around if s.kind != "drive_pinion"]
    assert an.interferences(sweep(), fixed) == [], an.format_clashes(sweep(), fixed)
    assert an.interferences(of(solids(cfg, "feeder"), "helical_barrel"), of(around, "drive_pinion")) == []
    assert an.interferences(sweep(0.4), [s for s in around if s.kind not in touching]) == []
    assert len(rollers) == 3 and all(an.interferences(sweep(0.1), [r]) for r in rollers)  # it lies on all of them
    assert an.interferences(sweep(5.0), of(around, "C3", "C4", "c3_")) == []
    barrel, = of(solids(cfg, "feeder"), "helical_barrel")
    outside = max(s.volume for s in sweep())
    assert barrel.volume < 0.4 * outside  # hollow


@pytest.mark.parametrize("name,level", LEVELS)
def test_bin_slides_out(name, level):
    """Lifted by 5 mm and straight out through the open -Y bay, past its neighbours and the posts, inside the corridor that is kept free for it."""
    cfg = cfg_of(name)
    middle = min(bin_centers(cfg, level), key=lambda a: abs(a - 270))
    label = f"bin_L{level}_{bin_centers(cfg, level).index(middle) + 1}"
    parts = solids(cfg, *MACHINE_SUBASSEMBLIES, "keepouts", angle=270 - middle)
    mine, = (s for s in parts if s.label == label)
    corridor, = of(parts, "keepout_bin_pullout")
    still = [s for s in parts if s.label != label and s is not corridor]
    static = an.StaticSet(still)
    for out, up in [(0, 0), (0, 2.5), *((out, 5) for out in range(0, 200, 12))]:
        moving = [mine.moved(Location((0, -out, up)))]
        assert static.interferences(moving) == [], f"{out, up} mm, " + an.format_clashes(moving, still)
    b, c = mine.moved(Location((0, 0, 5))).bounding_box(), corridor.bounding_box()
    assert c.min.X <= b.min.X and b.max.X <= c.max.X and c.min.Z <= b.min.Z and b.max.Z <= c.max.Z + 1e-6
    assert c.size.Y >= b.size.Y and c.min.Y <= cfg.frame_y[0] - b.size.Y  # a bin is out of the frame before the corridor ends


# Guardrails for the fast checkers ------------------------------------------------------

def test_self_check_catches_real_clash():
    """Up to v0.18 the check of a list against itself compared nothing."""
    a, b, c = (solid(box(x, x + 10, 0, 10, 0, 10)) for x in (0, 9.85, 30))
    assert an.self_interferences([a, c]) == []
    assert len(an.self_interferences([a, b, c])) == 1
    assert an.filled(a, [solid(box(1, 9, 1, 9, 1, 9))]) and not an.filled(a, [solid(box(1, 10.1, 1, 9, 1, 9))])


def test_ball_passage_catches_real_clash():
    """A 0.1 mm clear pass is clean; a 0.2 mm overlap into a wall is caught with exact OCCT volume."""
    wall = solid(box(20, 24, -10, 10, -10, 10))
    clear_hits, _ = an.ball_passage([Vector(-0.1, 0, -5), Vector(-0.1, 0, 5)], 40.0, [wall])
    clash_hits, _ = an.ball_passage([Vector(0.2, 0, -5), Vector(0.2, 0, 5)], 40.0, [wall])
    assert clear_hits == []
    assert clash_hits and clash_hits[0][2] > 0.1


def test_interference_engine_catches_real_clash():
    """Flush 0.000 mm contact is clean; a deliberate 0.15 mm overlap is caught with exact OCCT volume."""
    a, flush, clash = (solid(box(x, x + 10, 0, 10, 0, 10)) for x in (0, 10, 9.85))
    assert an.interferences([a], [flush]) == []
    hits = an.interferences([a], [clash])
    assert len(hits) == 1 and hits[0][2] == pytest.approx(15.0, abs=1e-4)


def test_rotation_interference_engine_catches_real_clash():
    """A post that only one phase of a sweep reaches is found at that angle alone, and one 0.1 mm further out never is."""
    arm = solid(box(0, 50, -5, 5, 0, 10))
    hit, miss = (solid(box(-5, 5, y, y + 10, 0, 10)) for y in (49.9, 50.4))
    assert [h[0] for h in an.StaticSet([hit]).check_rotation([arm], range(0, 360, 30))] == [90]
    assert an.StaticSet([miss]).check_rotation([arm], range(0, 360, 30)) == []


def test_clash_details_and_clearance_between():
    a, flush, clash, away, inner = (solid(box(*b)) for b in ((0, 10, 0, 10, 0, 10), (10, 20, 0, 10, 0, 10), (9.85, 20, 2, 12, -5, 5), (13, 20, 14, 20, 0, 10), (4, 6, 4, 6, 4, 6)))
    for s, name in ((a, "a"), (flush, "flush"), (clash, "clash"), (away, "away"), (inner, "inner")):
        s.label = name
    expected = {"a": "a", "b": "clash", "volume_mm3": 6.0, "center": [9.93, 6.0, 2.5], "min": [9.85, 2.0, 0.0], "max": [10.0, 10.0, 5.0], "size": [0.15, 8.0, 5.0]}
    found, = an.clash_details([a], [clash])
    assert found == {**expected, "center": pytest.approx(expected["center"], abs=0.011)}  # 9.925 may round either way
    assert an.clash_details([a], [flush]) == an.clash_details([a, flush, away], self_mode=True) == []
    assert [(c["a"], c["b"]) for c in an.clash_details([a, away, clash], [flush], self_mode=True)] == [("a", "clash")]
    text = an.format_clashes([a], [clash])
    assert "a <-> clash  vol 6.0" in text and "size [0.15, 8.0, 5.0]" in text

    tree = Compound(label="tree", children=[a, flush])
    gap = an.clearance_between([a, flush], [away])
    assert gap == {"distance_mm": 4.0, "a": "flush", "b": "away", "point_a": gap["point_a"], "point_b": gap["point_b"]}
    assert gap["point_a"][1] == 10 and gap["point_b"][1] == 14 and gap["point_a"][::2] == gap["point_b"][::2]
    corner = an.clearance_between([a], [away])
    assert corner["distance_mm"] == 5.0 and corner["point_a"][:2] == [10, 10] and corner["point_b"][:2] == [13, 14]
    assert all(an.clearance_between([a], [s])["distance_mm"] == 0 for s in (flush, clash, inner))  # `inner` lies inside, away from every face
    # Axis-aligned boxes overlap. The oriented prefilter must retain the faces just inside the search distance.
    tilt = Location((0, 0, 0), (0, 0, 37))
    parallel = box(13.9, 24, 0, 10, 0, 10).moved(tilt)
    assert an.clearance_to_faces([a.moved(tilt)], an._boxes(parallel.faces()), 3.95) == pytest.approx(3.9)
    assert a.parent is tree and flush.parent is tree
    for empty in (([], [a]), ([a], [])):
        with pytest.raises(ValueError):
            an.clearance_between(*empty)


def test_min_wall_finds_the_thin_side():
    tray = solid(box(0, 40, 0, 40, 0, 20) - box(3, 39.2, 3, 37, 2, 21))
    # and a line that ends before a wall does not hit it
    assert an.first_hits(tray, [((10, 10, 10), (100, 10, 10)), ((10, 10, 10), (39, 10, 10)), ((10, 10, 30), (10, 10, 0))]) == [pytest.approx(29.2), None, pytest.approx(28)]
    assert an.min_wall(tray)[0] == pytest.approx(0.8, abs=1e-6)


# Tools of the command line -----------------------------------------------------------------

def said(capsys, *argv):
    cli.main([str(a) for a in argv])
    return json.loads(capsys.readouterr().out)


def test_inspect_cli_bbox_clearance_clashes(capsys):
    cfg = cfg_of("desktop_3lvl")
    listed = said(capsys, "inspect", "--list")
    assert len(listed) == len(solids(cfg, *SUBASSEMBLIES)) and set(listed[0]) == {"subassembly", "label", "kind", "mat"}
    plate, = said(capsys, "inspect", "--bbox", "FEEDER_plate")
    assert plate["max"][2] == cfg.feeder_plate_top and plate["size"] == [606, 512, cfg.feeder_plate_thickness] and plate["subassembly"] == "frame"
    assert [b["label"] for b in said(capsys, "inspect", "--bbox", "bin_L1_[1]", "keepout_p*")] == ["bin_L1_1", "keepout_psu"]
    body, = said(capsys, "inspect", "--bbox", "chute_top", "--frame", "chute")
    assert body["min"][1] == pytest.approx(cfg.mouth[0][1] - cfg.chute_wall, abs=0.01)
    assert body["max"][1] == cfg.half_width(1) + cfg.chute_wall
    gap = said(capsys, "inspect", "--clearance", "keepout_psu", "drum", "--frame", "chute")
    assert gap["a"] == "keepout_psu" and gap["distance_mm"] >= 18
    assert gap["distance_mm"] == pytest.approx(hypot(*(p - q for p, q in zip(gap["point_a"], gap["point_b"]))), abs=0.03)
    pairs = said(capsys, "inspect", "--clearance", "keepout_psu", "drum", "--clearance", "post_4", "shelf", "--frame", "chute")
    assert isinstance(pairs, list) and len(pairs) == 2 and pairs[0] == gap and pairs[1]["a"] == "post_4"  # one pair alone stays a dict
    found = said(capsys, "inspect", "--clashes")
    assert found["unexpected"] == 0
    assert [({c["a"], c["b"]}, c["declared"]) for c in found["clashes"]] == [({"keepout_wiring", "feeder_plate"}, True)]
    for wrong in (["--bbox", "drum", "no_such_part"], ["--list", "--flap", "3"]):
        with pytest.raises(SystemExit) as stop:
            cli.main(["inspect", *wrong])
        assert "no solid matches 'no_such_part'" in str(stop.value) or "no flap 3" in str(stop.value)
    for rot in ("180,0,46", "-180,0,46"):
        info, = said(capsys, "inspect", "--dfm", "C4_bracket_motor_arm", "--rot", rot)
        assert max(info["size_mm"][:2]) <= 215 and info["solids"] == 1 and info["faces"] > 0
        assert info["valid"] is True and info["overhang_mm2"] == 0.0
        assert info["min_wall_mm"] >= 2.0 and len(info["min_wall_at"]) == 3


def test_patterns_match_every_group():
    """A solid is found by the name of any node over it, not by that of the sub-assembly alone."""
    placed = inspect.placed("desktop_3lvl")
    assert len(placed) == len(solids(cfg_of("desktop_3lvl"), *SUBASSEMBLIES)) and all(s.groups[0] == s.subassembly for s in placed)
    by_label = {s.label: s for s in placed}
    assert by_label["bin_L1_1"].groups == ("drum", "level_1", "bins") and by_label["keepout_servo_1"].groups == ("keepouts", "keepout_servos")

    def labels(*patterns):
        return {s.label for s in inspect.match_solids(placed, patterns)}

    assert labels("keepout_servos") == {"keepout_servo_1", "keepout_servo_2"}
    assert len(labels("bins")) == 36 and {s.kind for s in inspect.match_solids(placed, ["LEVEL_1"])} == {"shelf", by_label["bin_L1_1"].kind}
    assert "helical_barrel" in labels("mini_helical") and labels("roller_cradle") == {"yoke_front", "yoke_rear", "stringer_1", "stringer_2"} <= labels("mini_[h]elical")
    assert {"C3_stator", "c3_web_1"} <= labels("c3") and "C4_rotor" in labels("c4") and not labels("c4") & labels("c3")


def test_diff_matches_cuts_by_part_and_length():
    """A new cut in the middle of the list is one line, and does not shift all that follow."""
    rows = [{"part": "post", "mm": 464.0, "count": 3}, {"part": "top_beam", "mm": 480.0, "count": 1}, {"part": "top_beam", "mm": 355.0, "count": 1}]
    new = [{**rows[0], "count": 4}, {"part": "top_beam", "mm": 293.0, "count": 1}, rows[2]]
    assert diff.changes({"cuts": rows}, {"cuts": new}) == [
        {"kind": "changed", "path": "cuts.post 464.count", "before": 3, "after": 4, "delta": 1},
        {"kind": "removed", "path": "cuts.top_beam 480", "before": rows[1]},
        {"kind": "added", "path": "cuts.top_beam 293", "after": new[1]}]
    assert diff.changes(rows, rows[::-1]) == [] and diff.changes([], rows[:1])[0]["path"] == "post 464"
    twice = [rows[0], rows[0]]  # no name of its own: by position, so that no row is lost
    assert [c["path"] for c in diff.changes(twice, [rows[0], new[0]])] == ["[1].count"]


def test_diff_cli_and_no_kernel(tmp_path, capsys):
    old = [{"variant": "x", "ok": True, "mm": [1.0, 2.0], "gone": 1}, {"variant": "y", "n": 1}]
    new = [{"variant": "y", "n": 1 + 1e-9}, {"variant": "x", "ok": False, "mm": [1.5, 2.0, 3.0], "new": None}]
    paths = [tmp_path / name for name in ("old.json", "new.json", "now.json")]
    paths[0].write_text(json.dumps(old), encoding="utf-8")
    paths[1].write_text(json.dumps(new), encoding="utf-16")  # as PowerShell 5 redirects it
    assert said(capsys, "diff", *paths[:2], "--json") == {"changes": [
        {"kind": "changed", "path": "x.ok", "before": True, "after": False},
        {"kind": "changed", "path": "x.mm[0]", "before": 1.0, "after": 1.5, "delta": 0.5},
        {"kind": "added", "path": "x.mm[2]", "after": 3.0},
        {"kind": "removed", "path": "x.gone", "before": 1},
        {"kind": "added", "path": "x.new", "after": None}]}
    assert diff.changes(True, 1) and not diff.changes(1, 1.0) and diff.changes(1, 1.2, tol=0.5) == []
    cli.main(["diff", *map(str, paths[:2])])
    assert "x.mm[0]" in (text := capsys.readouterr().out) and "+0.5" in text
    with pytest.raises(SystemExit):
        cli.main(["diff", str(paths[0])])

    cli.main(["check-layout"])
    paths[2].write_text(capsys.readouterr().out, encoding="utf-8")
    code = (f"import sys; from tinysorter_cad.cli import main; main(['diff', '--against', {str(paths[2])!r}]); "
            "sys.exit(bool({'build123d', 'nanocct', 'numpy'} & set(sys.modules)))")
    start = time.perf_counter()
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, check=False, encoding="utf-8")
    assert (done.returncode, done.stdout.strip()) == (0, "No differences."), done.stderr
    assert time.perf_counter() - start < 2


def test_snap_cli_parsers_accept_pwsh_spaces():
    assert cli.view("-90 0") == ("view -90,0", (-90.0, 0.0))
    assert cli.section("100 300 0 200 0 480") == (100.0, 300.0, 0.0, 200.0, 0.0, 480.0)


@pytest.mark.release
def test_snap_writes_lightweight_png(tmp_path):
    from PIL import Image  # of the dev group, as VTK is
    path = tmp_path / "new" / "flap.png"
    cli.main(["snap", "flap_panel_1", "servo_1", "--context", "chute_body", "--view", "-30,20", "--section", "-500,500,-500,500,0,470", "--out", str(path)])
    image = Image.open(path)
    assert image.format == "PNG" and image.width == 800 and 640 <= image.height <= 700 and 5e3 < path.stat().st_size < 1e5
    drawing, strip = (image.convert("RGB").crop(b) for b in ((0, 0, 800, 600), (0, 601, 800, image.height)))
    assert all(len(part_.getcolors(1 << 20)) > 10 for part_ in (drawing, strip))
    with pytest.raises(SystemExit, match="no solid matches"):
        cli.main(["snap", "no_such_part", "--out", str(tmp_path)])


# Files --------------------------------------------------------------------------------

NODE = shutil.which("node")


def page_poses(items: list[tuple[str, dict, list[dict]]], folder) -> dict[str, list[list]]:
    """Path and matrix of every part across several scenes/poses, evaluated in one Node call using viewer.html's own `model()`."""
    page = files("tinysorter_cad").joinpath("viewer.html").read_text(encoding="utf-8")
    tree, moves = (page[page.index(a):page.index(b)] for a, b in (("for (const scene of", "// State -"), ("function multiply(", "function camera(")))
    script = folder / "poses.js"
    script.write_text(f"""const SCENES = {json.dumps({name: scene for name, scene, _ in items})}, MESHES = [], rad = d => d * Math.PI / 180;
{tree}
let variant, machine, spin, flap, helixSpin;
{moves}
const REQ = {json.dumps({name: poses for name, _, poses in items})}, out = {{}};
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


@pytest.mark.release
@pytest.mark.skipif(not NODE, reason="runs the script of the page in Node.js")
def test_viewer_moves_like_the_machine(tmp_path):
    turn = 40.0
    results = page_poses([(name, export.viewer_scene(cfg, lambda solid_: 0), [*({"spin": 37.0, "flap": f} for f in range(cfg.levels)), {"helix": turn}])
                          for name, cfg in PRESETS.items()], tmp_path)
    for name, cfg in PRESETS.items():
        *posed, helix = results[name]
        for flap, shown in enumerate(posed):
            real = list(leaves(build_sorter(cfg, 37.0, flap or None)))
            assert len(real) == len(shown)
            for (path, matrix), s in zip(shown, real):
                assert furthest(matrix, s.location) < 0.1, (name, flap, path)

        frame, still = Location((0, 0, cfg.feeder_plate_top)) * mini.tilted_frame(cfg).location, list(leaves(build_sorter(cfg, 0.0)))
        moved = {}
        for (path, matrix), s in zip(helix, still, strict=True):
            if furthest(matrix, s.location) > 0.1:
                moved[s.kind] = matrix, s.location
        assert set(moved) == {"helical_barrel", "drive_pinion"}, name
        for kind, off, angle in (("helical_barrel", 0.0, turn), ("drive_pinion", -99.0, -turn * 79 / 20)):
            at = frame * Location((off, 0, 0))
            matrix, before = moved[kind]
            assert furthest(matrix, at * Location((0, 0, 0), (0, 0, angle)) * at.inverse() * before) < 0.1, (name, kind)


@pytest.mark.release
def test_files(tmp_path):
    """All that `build` writes: one GLB for each machine, and two pages whose links resolve and that need nothing from outside."""
    paths = export.build_all(tmp_path)
    assert {p.relative_to(tmp_path).as_posix() for p in paths} == {"viewer.html", "index.html", *(f"{n}/tinysorter_{n}.glb" for n in NAMES)}
    assert all(p.stat().st_size > 1000 for p in paths)
    linked = set()
    for page in ("index.html", "viewer.html"):
        html = (tmp_path / page).read_text(encoding="utf-8")
        assert version("tinysorter-cad") in html and "Phase 1 schematic" in html and "<!--" not in html and "*/null" not in html
        assert set(re.findall(r"https?://[^\"'\s<]+", html)) == {"https://github.com/donmerendolo/tinysorter"}
        assert not re.search(r"\bsrc\s*=|@import|\bfetch\(|<link|bom\.|\.dxf", html)
        links = {link for link in re.findall(r'href="([^"]+)"', html) if not link.startswith("https:")}
        assert all((tmp_path / link).is_file() for link in links), links
        linked |= links
    assert linked == {p.relative_to(tmp_path).as_posix() for p in paths}
    data = {k: json.loads(v) for k, v in re.findall(r"^const (SCENES|MESHES|VIEWS) = (.+?);(?:  //.*)?$", html, re.M)}
    assert data["VIEWS"] == {k: list(v) for k, v in VIEW_ANGLES.items()}
    assert list(data["SCENES"]) == list(PRESETS) and [s["flaps"] for s in data["SCENES"].values()] == [2, 1]

    # all of the overlays are translucent, and nothing of the machine is
    for scene in data["SCENES"].values():
        for top in scene["tree"]:
            nodes, alphas = [top], []
            while nodes:
                node = nodes.pop()
                nodes += node.get("c", ())
                alphas += [r[3] for r in data["MESHES"][node["m"]]["ranges"]] if "m" in node else []
            zone = top["n"] in ("keepouts", "flow_probes")
            assert alphas and all((0.2 <= a <= 0.5) if zone else a == 1 for a in alphas), top["n"]
    for name in NAMES:
        raw = (tmp_path / name / f"tinysorter_{name}.glb").read_bytes()
        looks = json.loads(raw[20:20 + struct.unpack("<I", raw[12:16])[0]])["materials"]
        assert {m.get("alphaMode", "OPAQUE") for m in looks} == {"OPAQUE", "BLEND"}
    assert all(m.density > 0 for k, m in MATERIALS.items() if m.alpha == 1) and not any(m.density for m in MATERIALS.values() if m.alpha < 1)
    if NODE:
        script = tmp_path / "viewer.js"
        script.write_text(re.search(r"<script>(.*)</script>", html, re.S)[1], encoding="utf-8")
        subprocess.run([NODE, "--check", script], check=True)
