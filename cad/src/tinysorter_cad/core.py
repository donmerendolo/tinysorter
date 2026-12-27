"""Materials and small solid helpers shared by every sub-assembly."""

import re
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from functools import lru_cache
from math import hypot
from typing import NamedTuple

from build123d import (
    Align, Axis, Box, Circle, Color, Compound, Cone, Cylinder, Face, GeomType, Location, Plane, Polyline,
    Pos, RectangleRounded, RegularPolygon, Shape, Solid, Vector, extrude, make_face,
)

MIN = Align.MIN
MID = Align.CENTER


@dataclass(frozen=True)
class Material:
    rgb: tuple[float, float, float]
    density: float  # effective kg/m3 of the modelled envelope, not of the raw stock


# Printed parts are modelled solid; 750 is about 60 % of PLA, for walls plus infill.
# Motors, servos and bearings use catalogue mass divided by the modelled volume.
MATERIALS = {
    "aluminium": Material((0.74, 0.76, 0.79), 2700),
    "steel": Material((0.52, 0.55, 0.60), 7850),
    "ply": Material((0.87, 0.71, 0.48), 680),
    "ply_front": Material((0.95, 0.80, 0.56), 680),
    "board": Material((0.68, 0.55, 0.39), 680),
    "eva": Material((0.29, 0.31, 0.36), 60),
    "print": Material((0.12, 0.56, 0.60), 750),
    "print_flap": Material((0.93, 0.36, 0.17), 750),
    "chute": Material((0.55, 0.75, 0.90), 680),
    "motor": Material((0.17, 0.18, 0.21), 5600),
    "servo": Material((0.20, 0.33, 0.62), 1600),
    "pcb": Material((0.10, 0.45, 0.25), 1900),
    "pcb_blue": Material((0.12, 0.30, 0.58), 1900),
    "psu": Material((0.24, 0.26, 0.30), 1560),
    "plastic": Material((0.33, 0.38, 0.45), 1190),
    "nylon": Material((0.93, 0.93, 0.88), 1150),
    "copper": Material((0.76, 0.46, 0.20), 7000),  # a wound toroid
    "laptop": Material((0.55, 0.58, 0.63), 900),  # case of a computer, with what is inside
    "chip": Material((0.08, 0.08, 0.09), 1800),
    "magnet": Material((0.80, 0.20, 0.20), 7500),
    "belt": Material((0.10, 0.10, 0.10), 1200),
    "rubber": Material((0.13, 0.13, 0.14), 1100),
    "feeder": Material((0.66, 0.68, 0.66), 750),
    "feeder_rotor": Material((0.42, 0.45, 0.47), 750),
    "ball": Material((0.55, 0.20, 0.62), 1000),  # test balls, drawn on review sheets only
}


def part(shape: Shape, label: str, material: str, stock: tuple[str, ...] = ()) -> Shape:
    """Label and colour one solid. Its material and kind travel with copies of the shape, and
    so does `stock`: the codes of what has to be bought or cut for it, which `bom.py` counts.
    See `STOCK_CODE`."""
    solids = shape.solids()
    if len(solids) != 1:
        raise ValueError(f"{label}: expected one solid, got {len(solids)}")
    solid = solids[0]
    solid.label = label
    solid.color = Color(*MATERIALS[material].rgb)
    solid.mat = material
    solid.kind = label  # stays when `group` numbers the label
    solid.stock = stock
    return solid


# <size>_<kind>[_<length in mm>], as in m3_csk_12, m5_tnut or 2020_620. A fastener is also labelled
# with its code, so that the viewer and the STEP file say which one goes where. A penny washer is a wide one.
STOCK_CODE = re.compile(r"(2020)_(\d+(?:\.\d+)?)|(m[358])_(csk|cap|button|grub|nut|locknut|tnut|washer|penny)(?:_(\d+))?")


def child(node: Compound, *path: str) -> Compound:
    """Follow labels down an assembly tree."""
    for label in path:
        node = next(c for c in node.children if c.label == label)
    return node


def group(label: str, children) -> Compound:
    """Assembly node. Repeated names are numbered, so that every part can be told apart."""
    children = list(children)
    total, seen = Counter(c.label for c in children), Counter()
    for c in children:
        if total[name := c.label] > 1:
            seen[name] += 1
            c.label = f"{name}_{seen[name]}"
    return Compound(label=label, children=children)


# Products that are bought whole and that nobody takes apart, and the row of each in the bill of materials. One of them is one
# leaf of the viewer and one piece to count, to draw and to focus on, however many solids and colours it is made of. The
# screws that mount it are not part of it; the set screw or the centre screw in its bag is.
MODULES = {
    "caster": "caster", "as5600_module": "as5600_module", "power_supply": "e_psu", "usb_hub": "e_usb", "usb_panel_port": "e_usb_panel",
    "fan_4010_24v": "e_fan", "buck_24v_5v": "e_buck", "buck_servo_6v": "e_buck_servo", "mainboard_5axis": "e_board", "tmc2209": "e_tmc2209",
    "crank_arm": "crank_arm", "rod_collar": "rod_collar", "servo_horn": "servo_horn", "power_switch": "e_switch_fuse",
    "pca9685": "e_pca9685", "skr_pico": "e_skr_pico", "orange_pi_5": "e_opi5", "mini_pc": "e_minipc",
    "C2_camera": "v2_camera", "C3_camera": "v2_camera", "C4_camera": "v2_camera"}


def module(kind: str, solids) -> Compound:
    """One product of `MODULES`. Like that of a solid, its kind stays when `group` numbers the label."""
    if kind not in MODULES:
        raise ValueError(f"not a commercial module: {kind}")
    node = group(kind, solids)
    node.kind = kind
    return node


def is_module(node: Shape) -> bool:
    return bool(node.children) and getattr(node, "kind", None) in MODULES


def is_reference(solid: Shape) -> bool:
    """Drawn for its size only, like the figure of 1.60 m: not bought, not weighed and not part of the machine's envelope."""
    return solid.kind.startswith("laptop_ref")


def leaves(node: Shape, parent: Location | None = None) -> Iterator[Shape]:
    """Every solid of an assembly, placed in the frame of the assembly's parent."""
    parent = parent or Location()
    if node.children:
        here = parent * node.location
        for child in node.children:
            yield from leaves(child, here)
    else:
        yield node.moved(parent)


class Piece(NamedTuple):
    """What is made or bought as one: a single solid, or a whole product of `MODULES`."""
    kind: str
    solids: list[Shape]


def pieces(node: Shape, parent: Location | None = None) -> Iterator[Piece]:
    """The solids of `leaves`, in the same order, with those of a module together."""
    if node.children and not is_module(node):
        here = (parent or Location()) * node.location
        for c in node.children:
            yield from pieces(c, here)
    else:
        yield Piece(node.kind, list(leaves(node, parent)))


def own_pieces(node: Compound) -> Iterator[Piece]:
    """Pieces in their own frame, in the order of `pieces`: the parts of the drum are square to the axes at any angle."""
    for c in node.children:
        if c.children and not is_module(c):
            yield from own_pieces(c)
        else:
            yield Piece(c.kind, list(c.children) or [c])


def polygon(points, plane: Plane = Plane.XY) -> Face:
    return plane * make_face(Polyline(*points, close=True)).face()


def prism(points, plane: Plane, amount: float, both: bool = False) -> Solid:
    """Extrude a closed polygon drawn in a plane along that plane's normal."""
    return extrude(polygon(points, plane), amount=amount, both=both)


def box(x0, x1, y0, y1, z0, z1) -> Solid:
    return Pos(x0, y0, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=(MIN, MIN, MIN))


def cyl(radius, z0, z1, x=0.0, y=0.0) -> Solid:
    return Pos(x, y, z0) * Cylinder(radius, z1 - z0, align=(MID, MID, MIN))


def tube(r_out, r_in, z0, z1, x=0.0, y=0.0) -> Solid:
    return cyl(r_out, z0, z1, x, y) - cyl(r_in, z0 - 1, z1 + 1, x, y)


def _profile_2020() -> Face:
    """Simplified 2020 T-slot section, about 0.47 kg/m in aluminium."""
    section = RectangleRounded(20, 20, 1.5) - Circle(2.1)
    half_slot = [(-3.1, 10.1), (-3.1, 8.2), (-5.5, 8.2), (-5.5, 6.9), (-2.9, 4.3),
                 (2.9, 4.3), (5.5, 6.9), (5.5, 8.2), (3.1, 8.2), (3.1, 10.1)]
    slot = polygon(half_slot)
    for k in range(4):
        section -= slot.rotate(Axis.Z, 90 * k)
    return section.face()


PROFILE_2020 = _profile_2020()


TIE = (5.0, 2.5)  # laser-cut slot for a zip tie
SHAFT_BORE = 20.4  # side of every square hole for the 2020 shaft, printed or cut


def shaft_bore(z0: float, z1: float) -> Solid:
    """Square hole with rounded corners for the 2020 shaft."""
    return Pos(0, 0, z0) * extrude(RectangleRounded(SHAFT_BORE, SHAFT_BORE, 1.5), amount=z1 - z0)


def rounded(face: Face, radius: float, *corners) -> Face:
    """Fillet the corners of a sketch that lie at the given points, convex or concave alike."""
    chosen = []
    for x, y in corners:
        v = min(face.vertices(), key=lambda v: (v.X - x) ** 2 + (v.Y - y) ** 2)
        if (v.X - x) ** 2 + (v.Y - y) ** 2 > 1e-6:
            raise ValueError(f"no corner at {x:.2f}, {y:.2f}")
        chosen.append(v)
    return face.fillet_2d(radius, chosen)


def upright(solid: Solid, *corners) -> list:
    """Vertical edges of a solid that pass through the given points (x, y)."""
    out = []
    for x, y in corners:
        found = [e for e in solid.edges().filter_by(Axis.Z)
                 if hypot(e.center().X - x, e.center().Y - y) < 1e-3]
        if not found:
            raise ValueError(f"no upright edge at {x:.2f}, {y:.2f}")
        out += found
    return out


def ease(solid: Solid, face: Face, size: float = 0.6) -> Solid:
    """45 deg chamfer round the outline of the face that lies on the print bed: it takes up the
    elephant's foot and, unlike a fillet, starts without an overhang."""
    return solid.chamfer(size, None, face.outer_wire().edges())


def bed(solid: Solid, axis: Axis = Axis.Z) -> Face:
    """The face that is lowest along an axis."""
    return max(solid.faces().filter_by(GeomType.PLANE).group_by(axis)[0], key=lambda f: f.area)


def extrusion(start, axis: str, length: float, label: str, bores=()) -> Solid:
    """Straight-cut 2020 whose centre line starts at `start` and runs along +axis. `bores` are the
    ends, 0 or 1, whose centre hole is tapped M5: 16 mm deep, smooth in the model."""
    normal = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis]
    x_dir = (0, 1, 0) if axis == "x" else (1, 0, 0)
    return profile_2020(Plane(origin=start, x_dir=x_dir, z_dir=normal), length, label, bores)


def profile_2020(plane: Plane, length: float, label: str, bores=()) -> Solid:
    solid = extrude(plane * PROFILE_2020, amount=length)
    for end in bores:
        solid -= plane * cyl(2.5, *((length - 16, length + 1) if end else (-1, 16)))
    return part(solid, label, "aluminium", (f"2020_{length:g}",))


# Fasteners. Never model helical threads: smooth nominal cylinders and hex prisms only, and no
# heat-set inserts: every screw ends in a nut, a T-nut or tapped metal.
# Each size is built once, along +Z from the origin, and only placed after that.

# Lengths in the drawer: few on purpose, so that every bag is used in many places. All M8 axles take the longest one that any of them needs
LENGTHS = {3: (8, 10, 12, 16, 20, 30, 35), 5: (8, 12, 16, 25, 50), 8: (40,)}
NUT_HEIGHT = {3: 2.4, 5: 4.0, 8: 6.5}
LOCKNUT_HEIGHT = {3: 4.0, 5: 5.0}  # with its nylon ring
WASHER = {"washer": {3: (3.5, 0.5), 5: (5.0, 1.0), 8: (8.0, 1.6)}, "penny": {3: (4.5, 0.8), 5: (7.5, 1.2)}}  # radius and thickness: DIN 125 and DIN 9021


def screw_length(grip: float, d: int = 3, washers: int = 0) -> int:
    """Shortest stock screw that reaches through `grip`, that many washers and a whole nut."""
    return next(n for n in LENGTHS[d] if n >= grip + (washers and washers * WASHER["washer"][d][1]) + NUT_HEIGHT[d] + 0.1)


def _toward(solid, at, toward) -> Solid:
    return Plane(origin=at, z_dir=toward) * solid


@lru_cache(maxsize=None)
def _countersunk(length: float, d: int, slack: float = 0.0, below: float = 0.0) -> Solid:
    head = Pos(0, 0, -below) * Cone(d + slack / 2, d / 2 + slack, d / 2, align=(MID, MID, MIN))
    return (head + cyl(d / 2 + slack, d / 2 - 0.5, length)).solids()[0]


@lru_cache(maxsize=None)
def _socket_head(length: float, d: int) -> Solid:
    return (cyl(d / 2, -0.01, length) + cyl(0.9 * d, -d, 0)).solids()[0]


@lru_cache(maxsize=None)
def _hexagon(d: int, height: float) -> Solid:
    face = RegularPolygon({3: 5.5, 5: 8.0, 8: 13.0}[d] / 2, 6, major_radius=False) - Circle(d / 2)
    return extrude(face, amount=height).solids()[0]


@lru_cache(maxsize=None)
def _flat_ring(radius: float, d: int, height: float) -> Solid:
    return tube(radius, d / 2 + 0.1, 0, height).solids()[0]


def t_nut() -> Solid:
    """T-nut for the 2020 slot, 8 mm long, at its height above the centre line of the profile."""
    return prism([(-4.8, 8.0), (4.8, 8.0), (4.8, 6.9), (3.2, 5.3), (-3.2, 5.3), (-4.8, 6.9)], Plane.XZ, 4, both=True)


@lru_cache(maxsize=None)
def _t_nut_and_screw(seat: float, length: int, head: str) -> Solid:
    screw = t_nut() + cyl(2.5, seat - length, seat - 0.01)
    if head == "csk":
        return (screw + Pos(0, 0, seat - 2.5) * Cone(2.5, 5, 2.5, align=(MID, MID, MIN))).solids()[0]
    radius, high = (4.5, 5) if head == "cap" else (4.75, 2.75)
    return (screw + cyl(radius, seat, seat + high) + cyl(2.5, seat - 1, seat + 1)).solids()[0]


def countersink(at, toward, d: int = 3, depth: float = 4.0) -> Solid:
    """Cutter for a flush head and its shank, by default through 3 mm sheet."""
    return _toward(_countersunk(depth, d, 0.1, 0.01), at, toward)


def csk_screw(at, toward, length: int, d: int = 3) -> Solid:
    """Countersunk screw whose flat head is flush with the surface at `at`."""
    code = f"m{d}_csk_{length}"
    return part(_toward(_countersunk(length, d), at, toward), code, "steel", (code,))


def cap_screw(at, toward, length: int, d: int = 3) -> Solid:
    """Socket-head screw: head standing on the surface at `at`, shank along `toward`."""
    code = f"m{d}_cap_{length}"
    return part(_toward(_socket_head(length, d), at, toward), code, "steel", (code,))


def button_screw(at, toward, length: int, d: int = 5) -> Solid:
    """Button-head screw: head standing on the surface at `at`, shank along `toward`."""
    code = f"m{d}_button_{length}"
    return part(_toward(cyl(d / 2, -0.01, length) + cyl(0.95 * d, -0.55 * d, 0), at, toward), code, "steel", (code,))


def washer(at, toward, d: int = 3, kind: str = "washer") -> Solid:
    """Flat washer that lies on the surface at `at`, on the side of `toward`."""
    radius, height = WASHER[kind][d]
    return part(_toward(_flat_ring(radius, d, height), at, toward), f"m{d}_{kind}", "steel", (f"m{d}_{kind}",))


def bolted(at, toward, length: int, d: int = 3, grip: float | None = None, flush: bool = False) -> list:
    """Screw whose head bears on wood or print at `at`, over a washer unless it is countersunk. With `grip`
    it goes through that much and ends in a washer and a free nut."""
    at, toward, high = Vector(*at), Vector(*toward).normalized(), WASHER["washer"][d][1]
    out = [csk_screw(at, toward, length, d)] if flush else [
        cap_screw(at - toward * high, toward, length, d), washer(at, -toward, d)]
    if grip is not None:
        if (0 if flush else high) + grip + high + NUT_HEIGHT[d] > length + 1e-6:
            raise ValueError(f"an M{d} x {length} screw is too short for a grip of {grip:g} mm")
        out += [washer(at + toward * grip, toward, d), nut(at + toward * (grip + high), toward, d)]
    return out


def t_slot_bolt(centre, toward, along, seat: float, head: str = "button", washers: int = 1) -> list:
    """`t_slot_screw` with a button or cap head on a washer, which lies on wood or print `seat` mm from the centre line. A second
    washer takes up a millimetre where a stock length would touch the floor of the slot."""
    high = WASHER["washer"][5][1]
    return [t_slot_screw(centre, toward, along, seat + washers * high, head),
            *(washer(Vector(*centre) + Vector(*toward) * (seat + k * high), toward, 5) for k in range(washers))]


def grub_screw(at, toward, length: int, d: int = 3) -> Solid:
    """Headless screw from `at`, its tip, along `toward`."""
    code = f"m{d}_grub_{length}"
    return part(_toward(cyl(d / 2, 0, length), at, toward), code, "steel", (code,))


def nut(at, toward, d: int = 3, corner=None) -> Solid:
    """Hexagon nut seated on the surface at `at`, with one of its corners towards `corner`."""
    code, plane = f"m{d}_nut", Plane(origin=at, x_dir=corner, z_dir=toward)
    return part(plane * _hexagon(d, NUT_HEIGHT[d]), code, "steel", (code,))


def locknut(at, toward, d: int = 3) -> Solid:
    """Nut with a nylon ring, for joints that turn or shake and must not come loose."""
    code = f"m{d}_locknut"
    return part(_toward(_hexagon(d, LOCKNUT_HEIGHT[d]), at, toward), code, "steel", (code,))


def screw_bore(at, toward, d: int = 5, deep: float = 40.0) -> Solid:
    """Cutter for a countersunk screw that is sunk into a print: a round shaft down to its head at `at`
    and a 45 deg seat below that. Unlike a flat counterbore it has no ceiling when it is printed head down."""
    return _toward(cyl(d, -deep, 0.01) + _countersunk(deep, d, 0.1, 0.01) - cyl(d + 1, 0, 0.11) + cyl(d, 0, 0.11), at, toward)


def nut_pocket(at, toward, depth: float, d: int = 3) -> Solid:
    """Cutter for a captured nut, turned like the nut that `nut` puts at the same place."""
    flats = {3: 5.6, 5: 8.3}[d]
    return _toward(extrude(RegularPolygon(flats / 2, 6, major_radius=False), amount=depth), at, toward)


def t_slot_screw(centre, toward, along, seat: float, head: str = "button") -> Solid:
    """M5 screw and T-nut in the slot of a 2020 extrusion whose centre line passes `centre` and
    runs `along`. The head sits `seat` mm from that centre line, or is flush there if it is `csk`.
    The screw is the longest one that stays clear of the bottom of the slot, 4.3 mm deep inside."""
    toward, along = Vector(*toward), Vector(*along)
    length = max(n for n in LENGTHS[5] if seat - n >= 4.4)
    plane = Plane(origin=centre, x_dir=along.cross(toward), z_dir=toward)
    return part(plane * _t_nut_and_screw(seat, length, head), "t_slot_screw", "steel",
                (f"m5_{head}_{length}", "m5_tnut"))
