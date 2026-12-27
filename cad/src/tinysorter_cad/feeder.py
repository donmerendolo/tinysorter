"""Everything that stands on the feeder plate: one of two bulk feeders and the V2 channels.

`c1_c4` is V2 as published, all of it space claims. `stave_helical` is a short, laser-cut helical feeder
that drops into the same C2: see `short_helical.py`. Also the template that drills the feeder plate for them.
Local frame: origin on the chute centre line at the top of the feeder plate.
"""

from collections import defaultdict
from functools import lru_cache

from build123d import Axis, Compound, Cone, Face, Location, Plane, Pos, RigidJoint, Vector

from .bins import grow
from .channels import build_channel, channel_center, channel_names, laser_stands, stand
from .core import MID, MIN, group, part
from .panels import TAB, Kit, disc, facing_y, oblong, outline, pack
from .params import SorterConfig, polar
from .short_helical import BACKLASH, SUBPLATE_BOLTS, TEETH, gear, short_helical, table_sieve, tube_frame


def kits(cfg: SorterConfig) -> dict[str, Kit]:
    """The new feeder and the two stands, by the name of their node in the tree."""
    if not laser_stands(cfg):
        return {}
    return {cfg.feeder: short_helical(cfg), "c2_stand": stand(cfg, "C2"), "c3_stand": stand(cfg, "C3")}


def plate_bolts(cfg: SorterConfig) -> list[tuple[float, float, float]]:
    """Machine x and y, and radius, of the holes for what stands on the feeder plate: a sub-plate with a bulk feeder, and
    the stands of C2 and C3. The same for both feeders, so one plate takes either."""
    holes = [(x, y, 2.6) for x, y in SUBPLATE_BOLTS] + [h for name in ("C2", "C3") for h in stand(cfg, name).holes()]
    return [(x + cfg.chute_x, y, r) for x, y, r in holes]


def tilted_frame(cfg: SorterConfig) -> Plane:
    """Along the tube of the cartridge, for measuring its parts; level for C1–C4."""
    if not laser_stands(cfg):
        return Plane.XY
    return Plane(short_helical(cfg).place * tube_frame(cfg).location)


# Drill template: a tool ---------------------------------------------------------------

ARM, PILOT = 12.0, 1.6  # half the width of an arm, and the radius of the pilot holes
SEAM, TONGUES = -120.0, (-2.0, 28.0)  # x at which the two halves meet, and y of the two dovetails there
KEY_FIT, KEYS_AT = SorterConfig.dry_fit, 39.0  # play of the keys, on either side, in the opening of the chute and in the template; and y of
# the two parallel ones. One key each way would centre the template but let it turn


def _dovetail(y: float, play: float = 0.0) -> Face:
    return outline([(SEAM - 1, y - 6 - play), (SEAM - 1, y + 6 + play), (SEAM + 10 + play, y + 9 + play), (SEAM + 10 + play, y - 9 - play)], 0, 0)


@lru_cache(maxsize=8)
def drill_template(cfg: SorterConfig) -> dict[str, Face]:
    """Both halves in plan as they lie on the feeder plate, origin on the chute centre line, and two kinds of
    key, [along the key, height over the plate]. Two x keys and the y key across them fill the opening of the chute:
    they centre the template there and keep it square. The pilot holes are those of `plate_bolts`, so the feeder plate and its template cannot differ."""
    holes = [Vector(x - cfg.chute_x, y) for x, y, _ in plate_bolts(cfg)]
    sub, c2, c3 = holes[:4], holes[4:7], holes[7:]
    half = cfg.chute_opening / 2 - KEY_FIT  # of a key

    def arms(*lines):
        return [oblong(Vector(*a), Vector(*b), ARM) for a, b in lines]

    corners = [sub[0], sub[1], sub[3], sub[2]]  # round the rectangle
    slot, reach = cfg.ply / 2 + KEY_FIT, half + KEY_FIT
    low, high = TONGUES[0] - 15, TONGUES[1] + 15
    right = outline([(-57, -57), (57, -57), (57, 57), (-57, 57)]).fuse(
        *arms(*zip(corners, corners[1:] + corners[:1]), (sub[3], (-20, -45)), (sub[3], (45, -45))),
        outline([(SEAM, low), (SEAM, high), (-50, high), (-50, low)], 0, 0)).clean()
    right = right.cut(*(outline([(-reach, y - slot), (reach, y - slot), (reach, y + slot), (-reach, y + slot)], 0, 0) for y in (-KEYS_AT, KEYS_AT)),
                      outline([(-slot, -reach), (slot, -reach), (slot, reach), (-slot, reach)], 0, 0),
                      *(_dovetail(y, KEY_FIT) for y in TONGUES), *(disc(PILOT, p.X, p.Y) for p in sub))
    near, far, end = c2
    left = outline([(SEAM, low), (SEAM, high), (-190, high), (-190, low)], 0, 0).fuse(
        *arms((near, end), (end, far), (near, c3[0]), (far, c3[0]), (c3[0], c3[1]), (c3[1], c3[2]), (c3[2], c3[0])),
        *(_dovetail(y) for y in TONGUES)).clean()
    left = left.cut(*(disc(PILOT, p.X, p.Y) for p in (*c2, *c3)))
    top, base, mid = 14.0, -8.0, 3.0
    key = outline([(-half, base), (half, base), (half, cfg.ply), (half + 6, cfg.ply), (half + 6, top), (-half - 6, top),
                   (-half - 6, cfg.ply), (-half, cfg.ply)], 0, 0)

    def halved(a, b, *at):
        return key.cut(*(outline([(x - slot, a), (x + slot, a), (x + slot, b), (x - slot, b)], 0, 0) for x in at)).face()

    return {"drill_template_left": left.face(), "drill_template_right": right.face(),
            "drill_template_key_x": halved(base - 1, mid, 0),
            "drill_template_key_y": halved(mid, top + 1, -KEYS_AT, KEYS_AT)}


def _template_sheet(cfg: SorterConfig) -> list[Face]:
    """Nested by hand: the bounding boxes of the two halves would not fit one bed, but their arms do."""
    t, out = drill_template(cfg), []
    for name, x, y, turn in (("left", 179, 3, 0), ("right", 0, 0, 0), ("key_x", 0, 272, 0), ("key_x", 0, 159, 90), ("key_y", 222, 121, 90)):
        name = f"drill_template_{name}"
        face = grow(t[name], cfg.kerf / 2).rotate(Axis.Z, turn)
        low = face.bounding_box().min
        face = Pos(x - low.X, y - low.Y) * face
        face.label = name
        out.append(face)
    return out


def calibration_coupon(cfg: SorterConfig, t: float) -> dict[str, Face]:
    """Tools to cut before anything else, from the same sheet and with the same settings: a strip and a tab that plugs into it. The joint is made
    by `Kit.join`, like those of the machine: a slot with `dry_fit`, a hole of 3.2 mm and a captured M3 nut; beside it is a hole for an M5.
    In 3 mm the strip has a slot with `joint_fit` too. In 6 mm there are six teeth of the hoop, to roll on the printed pinion."""
    kit = Kit(cfg)
    strip = kit.board("calibration_strip", t, Plane.XY, [(0, 0), (92, 0), (92, 24), (0, 24)])
    tab = kit.board("calibration_tab", t, facing_y(12 + t / 2), [(2, t), (48, t), (48, t + 24), (2, t + 24)])
    kit.join(strip, tab, (2, 12, t), (48, 12, t), tabs=(12,), screws=(33,))
    strip.drill((82, 12, 0), 2.75)
    if t == cfg.ply:
        a, b = TAB / 2 + cfg.joint_fit, t / 2 + cfg.joint_fit
        strip.cut([(62 - a, 12 - b, 0), (62 + a, 12 - b, 0), (62 + a, 12 + b, 0), (62 - a, 12 + b, 0)])
        return {b.name: b.sketch for b in kit.boards}
    pitch, teeth = 360 / TEETH, 6
    wedge = outline([(*polar(r, s * pitch * teeth / 2), 0) for r, s in ((88, -1), (115, -1), (115, 1), (88, 1))])
    sector = gear(TEETH, BACKLASH, 0.9).rotate(Axis.Z, pitch / 2) & wedge  # cut in the middle of two gaps
    return {b.name: b.sketch for b in kit.boards} | {"calibration_gear_sector": sector.face().rotate(Axis.Z, 90)}


# Laser files of the parts that stay on the feeder plate, by the name of a unit or a board
SHARED_FILES = {"c2_stand": "feeder_stands", "c3_stand": "feeder_stands", "feeder_subplate": "feeder_subplate"}


@lru_cache(maxsize=8)
def feeder_sheets(cfg: SorterConfig) -> dict[str, list[Face]]:
    """Laser sheets of the feeder and its stands, nested, by file name. The name ends in the
    thickness, after the material if that is not birch. The sieve and the drill template are tools with sheets of their own."""
    beds: dict[tuple[str, str], list[Face]] = defaultdict(list)
    for name, kit in kits(cfg).items():
        for label, t, material, sketch in kit.sketches():
            file = SHARED_FILES.get(name) or SHARED_FILES.get(label, cfg.feeder)
            stock = f"{t:g}mm" if material == "ply" else f"{material}_{t:g}mm"
            face = grow(sketch, cfg.kerf / 2)
            if label == "feeder_subplate":  # square to the machine, not to the tube
                face = face.rotate(Axis.Z, cfg.tube_heading)
            face.label = label
            beds[file, stock].append(face)
    out = {}
    for (file, stock), faces in beds.items():
        sheets = pack(faces)
        for i, sheet in enumerate(sheets, start=1):
            out[f"{file}_{i}_{stock}" if len(sheets) > 1 else f"{file}_{stock}"] = sheet
    if laser_stands(cfg):
        sieve = grow(table_sieve(), cfg.kerf / 2)
        sieve.label = "table_sieve"
        out["table_sieve_3mm"] = [sieve]
    out["drill_template_3mm"] = _template_sheet(cfg)
    return out


def _bulk_cap(cfg: SorterConfig):
    c = channel_center(cfg, "C1")
    z0, z1 = c.Z + cfg.channel_height, cfg.c1_rim_above_plate
    place = Pos(c.X, c.Y, z0)
    shell = place * Cone(118, 123, z1 - z0, align=(MID, MID, MIN))
    shell -= place * Cone(115, 120, z1 - z0, align=(MID, MID, MIN))
    return part(shell, "C1_bulk_cap", "feeder")


def _tree(name: str, kit: Kit) -> Compound:
    units = []
    for unit, (solids, screws) in kit.units().items():
        units.append(group(unit, [*solids, group("fasteners", screws)] if screws else solids))
    return units[0] if len(units) == 1 else group(name, units)


def build_feeder(cfg: SorterConfig) -> Compound:
    nodes = []
    for name, kit in kits(cfg).items():
        node = _tree(name, kit)
        node.label = name
        nodes.append(node)
    for name in channel_names(cfg):
        channel = build_channel(cfg, name)
        if name == "C1":
            channel = group("c1", [*channel.children, _bulk_cap(cfg)])
        nodes.append(channel)
    feeder = group("feeder", nodes)
    RigidJoint("mount", feeder, Location((0, 0, 0)))
    return feeder
