"""Bench fabrication in millimetres. Keep each physical print separate, including identical copies."""

from pathlib import Path
from struct import Struct, pack

from build123d import Axis, ExportDXF, Plane, Pos, Rot, Unit, export_stl

from . import channels, mini_helical
from .bins import bin_pattern
from .chute import build_chute, set_flaps
from .core import box, cyl, leaves
from .feeder import build_feeder
from .params import PRESETS


def print_pose(cfg, kind):
    if kind in ("drive_pinion", "helical_barrel"):
        back = mini_helical.tilted_frame(cfg).location.inverse()
        return Rot(180, 0, 0) * back if kind == "drive_pinion" else back
    if kind.startswith(("C3_bracket_", "C4_bracket_")):
        turn = Rot(0, 0, 46 - channels.exit_angle(cfg, kind[:2]))
        return Rot(180, 0, 0) * turn if kind.endswith("_motor_arm") else turn
    rotations = {
        ("chute_top", "servo_rail"): (0, 0, 0),
        ("chute_lower", "sill_splice"): (0, 90, 0),
        ("hood_visor",): (0, 180, 0),
        ("apron_",): (0, -90, 0),
        ("split_splice", "visor_splice", "sill_1", "sill_2", "flap_panel", "stop_"): (90, 0, 0),
    }
    angles, = [angles for names, angles in rotations.items() if kind.startswith(names)]
    return Rot(*angles)


def _panel(cfg, part):
    """Turn actual broad faces into cutting profiles, preserving all inner wires."""
    if part.kind.startswith("yoke_"):
        pose = mini_helical.tilted_frame(cfg).location.inverse()
    elif part.kind == "stringer":
        pose = Rot(90, 0, 0) * mini_helical.place(cfg).inverse()
    else:
        angle = channels.STAND_ANGLES[int(part.label.split("_")[-1]) - 1] + channels.exit_angle(cfg, "C3")
        pose = Rot(90, 0, 0) * Rot(0, 0, -angle + (90 if part.kind == "c3_rib" else 0))
    board = pose * part
    face = board.faces().filter_by(Plane.XY).sort_by(Axis.Z)[-1]
    if abs(board.bounding_box().size.Z - 6) > 1e-5 or abs(face.area * 6 - board.volume) > 1e-4:
        raise ValueError(f"{part.label} is not a through-cut 6 mm panel")
    return face


def _at(shape, x=0, y=0):
    low = shape.bounding_box().min
    return Pos(x - low.X, y - low.Y, -low.Z)


def _sheets(cfg, boards):
    stand = []
    for i in range(1, 4):
        for kind, dx in (("web", 0), ("rib", 25)):
            face = _panel(cfg, boards.pop(f"c3_{kind}_{i}"))
            stand.append(_at(face, 60 * (i - 1) + dx) * face)
    yield "c3_stand", stand
    cradle = []
    for key, x, y in (("yoke_rear", 0, 0), ("yoke_front", 150, 0), ("stringer_1", 0, 105), ("stringer_2", 245, 0)):
        face = _panel(cfg, boards.pop(key))
        cradle.append(_at(face, x, y) * face)
    if boards:
        raise ValueError(f"Unplaced boards: {list(boards)}")
    yield "roller_cradle", cradle
    # Nominal cross-lap and the two bearing and fastener hole sizes on the front yoke.
    coupon = box(0, 50, 0, 30, 0, 6) - box(22, 28, 15, 31, -1, 7) - cyl(4, -1, 7, 10, 15) - cyl(1.7, -1, 7, 40, 15)
    face = coupon.faces().sort_by(Axis.Z)[-1]
    yield "calibration_6mm", [_at(face, x) * face for x in (0, 55)]


def _dxf(path, faces, folds=()):
    dxf = ExportDXF(unit=Unit.MM)
    dxf.add_layer("CUT", color="red")
    for i, face in enumerate(faces):
        bounds = face.bounding_box()
        if bounds.max.X > 400 or bounds.max.Y > 300 or any(face.distance_to(other) < 3 for other in faces[:i]):
            raise ValueError(f"Sheet overflow or insufficient spacing on {path}")
        dxf.add_shape(face, layer="CUT")
    if folds:
        dxf.add_layer("FOLD", color="blue")
        for edge in folds:
            dxf.add_shape(edge, layer="FOLD")
    dxf.write(str(path))


def _print(shape, path):
    if max(shape.bounding_box().size) > 220 or not export_stl(_at(shape) * shape, str(path), tolerance=0.03, angular_tolerance=0.1):
        raise ValueError(f"Oversize or failed print: {path}")
    # OCCT emits round-off at the bed planes and a collapsed triangle at the barrel's conical apex.
    data = path.read_bytes()
    triangle = Struct("<12fH")
    facets = bytearray()
    for record in triangle.iter_unpack(data[84:]):
        xyz = tuple(0.0 if abs(x) < 1e-7 else x for x in record[3:12])
        if len({xyz[:3], xyz[3:6], xyz[6:]}) == 3:
            facets.extend(triangle.pack(*record[:3], *xyz, record[-1]))
    path.write_bytes(data[:80] + pack("<I", len(facets) // triangle.size) + facets)


def export_bench(out: Path, preset: str) -> list[Path]:
    cfg = PRESETS[preset]
    folder = out / "bench" / preset
    folder.mkdir(parents=True, exist_ok=True)
    written, boards, stock = [], {}, []
    chute = build_chute(cfg)
    set_flaps(cfg, chute, None)
    for part in (*leaves(build_feeder(cfg)), *leaves(chute)):
        if part.mat == "board":
            boards[part.label] = part
        elif part.mat.startswith("print"):
            shape = print_pose(cfg, part.kind) * part
            path = folder / f"{part.label}.stl"
            if path in written:
                raise ValueError(f"Duplicate print: {path}")
            _print(shape, path)
            written.append(path)
        elif part.mat in {"steel", "motor", "feeder", "feeder_rotor", "sensor"}:
            stock.append(part.label)
        else:
            raise ValueError(f"Unclassified bench part: {part.label}")
    manifest = [f"{preset} (mm) | nominal cuts, apply kerf in CAM | score FOLD only", "", "One each:"]
    for name, faces in _sheets(cfg, boards):
        path = folder / f"{name}.dxf"
        _dxf(path, faces)
        written.append(path)
    manifest.extend(path.name for path in written)
    manifest.append("\n3 mm cardboard:")
    for level, count in enumerate(cfg.bin_counts, 1):
        face, folds = bin_pattern(cfg, level)
        move = _at(face)
        path = folder / f"{face.label}.dxf"
        _dxf(path, [move * face], [move * edge for edge in folds])
        written.append(path)
        manifest.append(f"{count} x {path.name}")
    manifest.extend(["", "Excluded stock and reference envelopes (see CAD README):", *stock])
    path = folder / "manifest.txt"
    path.write_text("\n".join(manifest) + "\n", encoding="utf-8")
    return [*written, path]
