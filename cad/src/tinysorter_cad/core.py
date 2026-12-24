"""Materials and small solid helpers shared by every sub-assembly."""

from collections.abc import Iterator
from dataclasses import dataclass

from build123d import (
    Align, Axis, Box, Circle, Color, Compound, Cylinder, Face, Location, Plane, Polyline,
    Pos, Rectangle, RectangleRounded, Shape, Solid, extrude, make_face,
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
    "chip": Material((0.08, 0.08, 0.09), 1800),
    "magnet": Material((0.80, 0.20, 0.20), 7500),
    "belt": Material((0.10, 0.10, 0.10), 1200),
    "rubber": Material((0.13, 0.13, 0.14), 1100),
    "feeder": Material((0.66, 0.68, 0.66), 750),
    "feeder_rotor": Material((0.42, 0.45, 0.47), 750),
    "pvc": Material((0.80, 0.82, 0.86), 1400),
    "helix": Material((0.90, 0.58, 0.16), 750),
    "ball": Material((0.55, 0.20, 0.62), 1000),  # test balls, drawn on review sheets only
}


def part(shape: Shape, label: str, material: str) -> Shape:
    """Label and colour one solid. The material travels with copies of the shape."""
    solids = shape.solids()
    if len(solids) != 1:
        raise ValueError(f"{label}: expected one solid, got {len(solids)}")
    solid = solids[0]
    solid.label = label
    solid.color = Color(*MATERIALS[material].rgb)
    solid.mat = material
    return solid


def child(node: Compound, *path: str) -> Compound:
    """Follow labels down an assembly tree."""
    for label in path:
        node = next(c for c in node.children if c.label == label)
    return node


def group(label: str, children) -> Compound:
    return Compound(label=label, children=list(children))


def leaves(node: Shape, parent: Location | None = None) -> Iterator[Shape]:
    """Every solid of an assembly, placed in the frame of the assembly's parent."""
    parent = parent or Location()
    if node.children:
        here = parent * node.location
        for child in node.children:
            yield from leaves(child, here)
    else:
        yield node.moved(parent)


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


def shaft_bore(size: float, z0: float, z1: float) -> Solid:
    """Square hole with rounded corners for the 2020 shaft."""
    return Pos(0, 0, z0) * extrude(RectangleRounded(size, size, 1.5), amount=z1 - z0)


def extrusion(start, axis: str, length: float, label: str) -> Solid:
    """Straight-cut 2020 whose centre line starts at `start` and runs along +axis."""
    normal = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis]
    x_dir = (0, 1, 0) if axis == "x" else (1, 0, 0)
    plane = Plane(origin=start, x_dir=x_dir, z_dir=normal)
    return part(extrude(plane * PROFILE_2020, amount=length), label, "aluminium")


def square_hole(size: float, z0: float, z1: float) -> Solid:
    return Pos(0, 0, z0) * extrude(Rectangle(size, size), amount=z1 - z0)
