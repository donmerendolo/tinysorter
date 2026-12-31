"""Questions about the placed solids, answered as plain data: what is there, where it is, how far apart, and what clashes."""

from fnmatch import fnmatchcase
from math import cos, isfinite, radians

from build123d import Location, Rot

from .analysis import _short, clash_details, clearance_between, is_valid, min_wall
from .assembly import MACHINE_SUBASSEMBLIES, SUBASSEMBLIES, build_sorter, sub
from .core import leaves
from .params import PRESETS

DECLARED = {frozenset(("keepout_wiring", "feeder_plate"))}  # low-voltage grommet through the plate


def placed(preset: str, angle: float = 0.0, flap: int | None = None, frame: str = "world") -> list:
    """Every solid of the posed machine and of its overlays, each with its `subassembly` and the names of all the `groups` it is in, from there down."""
    cfg = PRESETS[preset]
    if flap is not None and not 1 <= flap < cfg.levels:
        raise ValueError(f"{preset} has no flap {flap}, only 1 to {cfg.levels - 1}")
    sorter, turn = build_sorter(cfg, angle, flap), Location((0, 0, 0), (0, 0, -cfg.chute_angle)) if frame == "chute" else Location()
    out = []
    for name in SUBASSEMBLIES:
        node = sub(sorter, name)
        for s, groups in zip(leaves(node, turn), _groups(node), strict=True):
            s.subassembly, s.groups = name, groups
            out.append(s)
    return out


def _groups(node, above: tuple[str, ...] = ()):
    """For every leaf, in the order of `leaves`, the labels of the nodes over it."""
    if node.children:
        for c in node.children:
            yield from _groups(c, (*above, node.label))
    else:
        yield above


def match_solids(solids, patterns) -> list:
    """Those whose label, kind or group, at any depth, fits a glob as a whole or contains the pattern, in any case. Each pattern has to find something."""
    solids, hits = list(solids), set()
    for pattern in patterns:
        p = pattern.lower()
        found = {i for i, s in enumerate(solids) if any(p in name.lower() or fnmatchcase(name.lower(), p) for name in (s.label, s.kind, *s.groups))}
        if not found or not p:
            raise ValueError(f"no solid matches {pattern!r}; `tinysorter-cad inspect --list` shows them all")
        hits |= found
    return [s for i, s in enumerate(solids) if i in hits]


def listing(solids) -> list[dict]:
    return [{"subassembly": s.subassembly, "label": s.label, "kind": s.kind, "mat": s.mat} for s in solids]


def boxes(solids) -> list[dict]:
    out = []
    for s in solids:
        b = s.bounding_box()
        out.append({"label": s.label, "kind": s.kind, "subassembly": s.subassembly, "mat": s.mat,
                    "min": _short(b.min), "max": _short(b.max), "size": _short(b.size), "center": _short(b.center())})
    return out


def clashes(solids) -> dict:
    """The machine against itself and against its keep-outs."""
    machine, zones = ([s for s in solids if s.subassembly in names] for names in (MACHINE_SUBASSEMBLIES, ("keepouts",)))
    found = [{**c, "declared": frozenset((c["a"], c["b"])) in DECLARED} for c in clash_details(machine, self_mode=True) + clash_details(machine, zones)]
    return {"unexpected": sum(not c["declared"] for c in found), "clashes": found}


def dfm(solids, rot: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> list[dict]:
    turn = Rot(*rot) if any(rot) else None
    out = []
    for s in solids:
        oriented = turn * s if turn is not None else s
        b = oriented.bounding_box()
        overhang = sum(
            f.area for f in oriented.faces()
            if f.normal_at().Z < -cos(radians(45)) - 1e-8 and f.center().Z > b.min.Z + 0.1
        )
        wall, at = min_wall(oriented)
        out.append({
            "label": s.label,
            "kind": s.kind,
            "subassembly": s.subassembly,
            "mat": s.mat,
            "size_mm": _short(b.size),
            "solids": len(oriented.solids()),
            "faces": len(oriented.faces()),
            "valid": bool(is_valid(oriented)),
            "overhang_mm2": round(overhang, 2),
            "min_wall_mm": round(wall, 3) if isfinite(wall) else None,
            "min_wall_at": list(at) if isfinite(wall) else None,
        })
    return out


def answer(args):
    """What the command line asked for."""
    solids = placed(args.preset, args.angle, args.flap, args.frame)
    if args.list:
        return listing(solids)
    if args.bbox:
        return boxes(match_solids(solids, args.bbox))
    if args.clearance:
        found = [clearance_between(*(match_solids(solids, [p]) for p in pair)) for pair in args.clearance]
        return found if len(found) > 1 else found[0]
    if args.dfm:
        return dfm(match_solids(solids, args.dfm), args.rot)
    return clashes(solids)
