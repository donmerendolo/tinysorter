"""What holds for any machine of this kind: nothing overlaps, reserved space stays free, what moves moves freely, and the checkers see a real clash."""

import json
import re
import shutil
import struct
import subprocess
from importlib.metadata import version
from importlib.resources import files
from math import hypot

import pytest
from build123d import Location, Vector

from machine import FLAPS, LEVELS, NAMES, cfg_of, of, solid, solids
from tinysorter_cad import analysis as an
from tinysorter_cad import chute, export, mini_helical as mini
from tinysorter_cad.assembly import MACHINE_SUBASSEMBLIES, build_sorter, sub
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
    assert (an.interferences(drum, rest) + an.self_interferences(drum) if half == "drum" else an.self_interferences(rest)) == []
    assert all(an.is_valid(s) for s in (drum if half == "drum" else rest))


def test_keepouts_stay_free(cfg):
    """No solid of the machine stands in reserved space. The one crossing is declared: cables pass the feeder plate, where Phase 3 cuts a slot."""
    zones, machine = solids(cfg, "keepouts"), solids(cfg)
    assert {s.kind for s in zones} == {"keepout_psu", "keepout_electronics", "keepout_wiring", "keepout_bin_pullout", *(f"keepout_servo_{i}" for i in range(1, cfg.levels))}
    crossing = [("keepout_wiring", "feeder_plate", pytest.approx(20 * 44 * cfg.feeder_plate_thickness))]
    assert an.interferences(zones, machine) == crossing
    assert an.self_interferences(zones) == []
    assert all(an.interferences(zones, solids(cfg, "chute", flap=level)) == [] for level in range(1, cfg.levels))
    # 18 mm off the drum for what carries 24 V, and 10 mm for cables
    tall = cfg.feeder_plate_top + 300
    assert an.interferences(of(zones, "keepout_psu", "keepout_electronics"), [solid(cyl(cfg.drum_outer_radius + 18, 0, tall))]) == []
    assert an.interferences(of(zones, "keepout_wiring"), [solid(cyl(cfg.drum_outer_radius + 10, 0, tall))]) == []
    # the cables run on from the bay without a gap, and come out over the plate
    bay, wires = (of(zones, k)[0].bounding_box() for k in ("keepout_electronics", "keepout_wiring"))
    assert wires.min.Z == pytest.approx(bay.max.Z) and wires.max.Z > cfg.feeder_plate_top + 20
    assert wires.min.X < bay.max.X and wires.min.Y >= bay.min.Y and wires.max.Y <= bay.max.Y


# Movement --------------------------------------------------------------------------

def test_drum_rotates_cleanly(cfg):
    """All the parts that stand still, over the 45 deg after which the drum looks the same."""
    still = [s for s in solids(cfg, "frame", "chute", "shaft_and_drive", "keepouts") if s.bounding_box(optimal=False).min.Z < cfg.under_plate]
    faces = [(f, b) for s in of(still, "chute_body", "hood_visor") for f, b in an._boxes(s.faces())
             if hypot(max(b[0], 0), max(b[1], -b[4], 0)) < cfg.drum_outer_radius + 3.9]  # no part of the drum reaches beyond its radius
    drum = solids(cfg, "drum")
    assert max(v.X**2 + v.Y**2 for s in drum for v in s.vertices()) <= (cfg.drum_outer_radius + 1e-6) ** 2
    discs = [solid(cyl(cfg.drum_outer_radius, cfg.level_z(n) - cfg.deck_ply, cfg.level_z(n))) for n in range(1, cfg.levels + 1)]
    assert an.clearance_to_faces(discs, faces, 3.95) >= 3.9
    assert an.StaticSet(still).check_rotation(drum, [k * 2.8125 for k in range(16)]) == []
    x0, y0, y1 = min(b[0] for _, b in faces) - 3.9, min(b[1] for _, b in faces) - 3.9, max(b[4] for _, b in faces) + 3.9
    for angle in (0, 11.25, 22.5, 33.75):  # wall, quarter and centre phases for 8, 12 and 16 bins
        bins = [s.moved(Location((0, 0, 0), (0, 0, angle))) for s in of(drum, "bin_")]
        near = [s for s, b in an._boxes(bins) if b[3] >= x0 and b[4] >= y0 and b[1] <= y1]
        assert near and an.clearance_to_faces(near, faces, 3.95) >= 3.9, angle


@pytest.mark.parametrize("name,level", FLAPS)
def test_flap_swings_free(name, level):
    cfg = cfg_of(name)
    still = [s for s in solids(cfg, "drum", "frame", "chute", "keepouts") if s.kind != f"flap_panel_{level}"]
    static, node, mount = an.StaticSet(still), sub(build_sorter(cfg, 0.0), "chute"), Location((0, 0, 0), (0, 0, cfg.chute_angle))
    assert chute.open_angle(cfg) == 52
    for turn in (0, 13, 26, 39, 52):
        chute.set_flaps(cfg, node, level, turn)  # leaves the chute at its own origin
        moving = of(leaves(node, mount), f"flap_panel_{level}")
        assert static.interferences(moving) == [], turn
    chute.set_flaps(cfg, node, None)


def test_helix_turns_free(cfg):
    """The barrel fills its own sweep, which clears everything but the rollers and the pinion that it lies on, and the channels by 5 mm."""
    where = Location((0, 0, cfg.feeder_plate_top)) * mini.tilted_frame(cfg).location
    around = [s for s in solids(cfg, "feeder", "frame", "shaft_and_drive", "keepouts") if s.kind != "helical_barrel"]
    rollers, touching = of(around, "roller_608"), ("drive_pinion", "roller_608")

    def sweep(play=0.0):
        return [solid(where * s) for s in mini.barrel_sweep(play)]

    assert an.interferences(sweep(), around) == []
    assert an.interferences(sweep(0.4), [s for s in around if s.kind not in touching]) == []
    assert len(rollers) == 3 and all(an.interferences(sweep(0.1), [r]) for r in rollers)  # it lies on all of them
    assert an.interferences(sweep(5.0), of(around, "C3", "C4", "c3_column")) == []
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
    static = an.StaticSet([s for s in parts if s.label != label and s is not corridor])
    for out, up in [(0, 0), (0, 2.5), *((out, 5) for out in range(0, 170, 12))]:
        assert static.interferences([mine.moved(Location((0, -out, up)))]) == [], (out, up)
    b, c = mine.moved(Location((0, 0, 5))).bounding_box(), corridor.bounding_box()
    assert c.min.X <= b.min.X and b.max.X <= c.max.X and c.min.Z <= b.min.Z and b.max.Z <= c.max.Z + 1e-6
    assert c.size.Y >= b.size.Y and c.min.Y <= -cfg.frame_y - b.size.Y  # a bin is out of the frame before the corridor ends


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


def test_min_wall_finds_the_thin_side():
    tray = solid(box(0, 40, 0, 40, 0, 20) - box(3, 39.2, 3, 37, 2, 21))
    assert an.min_wall(tray)[0] == pytest.approx(0.8, abs=1e-6)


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
        for kind, off, angle in (("helical_barrel", 0.0, turn), ("drive_pinion", -mini.AXES, -turn * 79 / 20)):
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
