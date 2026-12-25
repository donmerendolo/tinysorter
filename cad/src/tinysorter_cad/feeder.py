"""Everything that stands on the feeder plate: one of five bulk feeders and the V2 channels.

`c1_c4` is V2 as published, all of it space claims. The other four are new, laser-cut feeders that
drop into the same C2: see the module of each one. Local frame: origin on the chute centre line at
the top of the feeder plate.
"""

from collections import defaultdict
from functools import lru_cache

from build123d import Compound, Cone, Face, Location, Plane, Pos, RigidJoint

from .bins import grow
from .channels import build_channel, channel_center, channel_names, laser_stands, stand
from .cleated_belt import cleated_belt
from .core import MID, MIN, group, part
from .flatpack_helical import flatpack_helical, tube_frame
from .paddle_wheel import paddle_wheel
from .panels import Kit, pack
from .params import SorterConfig
from .step_feeder import step_feeder

KITS = {"step_feeder": step_feeder, "paddle_wheel": paddle_wheel, "flatpack_helical": flatpack_helical,
        "cleated_belt": cleated_belt}


def kits(cfg: SorterConfig) -> dict[str, Kit]:
    """The new feeder and the two stands, by the name of their node in the tree."""
    if not laser_stands(cfg):
        return {}
    return {cfg.feeder: KITS[cfg.feeder](cfg), "c2_stand": stand(cfg, "C2"), "c3_stand": stand(cfg, "C3")}


def plate_bolts(cfg: SorterConfig) -> list[tuple[float, float, float]]:
    """Machine x and y, and radius, of the holes for what stands on the feeder plate."""
    return [(x + cfg.chute_x, y, r) for kit in kits(cfg).values() for x, y, r in kit.holes()]


def tilted_frame(cfg: SorterConfig) -> Plane:
    """Along the tube of the cartridge, for measuring its parts; level for every other feeder."""
    if cfg.feeder != "flatpack_helical":
        return Plane.XY
    return Plane(flatpack_helical(cfg).place * tube_frame(cfg).location)


@lru_cache(maxsize=8)
def feeder_sheets(cfg: SorterConfig) -> dict[str, list[Face]]:
    """Laser sheets of the feeder and its stands, nested, by file name. The name ends in the
    thickness, after the material if that is not birch. The grate has a sheet of its own."""
    beds: dict[tuple[str, str], list[Face]] = defaultdict(list)
    for name, kit in kits(cfg).items():
        for label, t, material, sketch in kit.sketches():
            file = "feeder_stands" if name.endswith("_stand") else cfg.feeder
            file += "_grate" if label == "grate" else ""
            stock = f"{t:g}mm" if material == "ply" else f"{material}_{t:g}mm"
            face = grow(sketch, cfg.kerf / 2)
            face.label = label
            beds[file, stock].append(face)
    out = {}
    for (file, stock), faces in beds.items():
        sheets = pack(faces)
        for i, sheet in enumerate(sheets, start=1):
            out[f"{file}_{i}_{stock}" if len(sheets) > 1 else f"{file}_{stock}"] = sheet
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
