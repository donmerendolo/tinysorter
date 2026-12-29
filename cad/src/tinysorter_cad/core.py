"""Materials and small solid helpers shared by every sub-assembly."""

from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass

from build123d import Align, Box, Color, Compound, Cylinder, Face, Location, Plane, Polyline, Pos, Shape, Solid, extrude, make_face

MIN = Align.MIN
MID = Align.CENTER


@dataclass(frozen=True)
class Material:
    rgb: tuple[float, float, float]
    density: float  # effective kg/m3 of the modelled envelope, not of the raw stock
    alpha: float = 1.0  # below 1 it is drawn translucent, after everything that is solid


# Envelopes are solid. Printed parts: 750 is about 60 % of PLA, for walls plus infill. Motors and bearings use catalogue mass
# divided by the modelled volume, and a 2020 bar that is drawn without its slots weighs 0.47 kg/m.
MATERIALS = {
    "extrusion": Material((0.74, 0.76, 0.79), 1175),
    "aluminium": Material((0.74, 0.76, 0.79), 2700),
    "steel": Material((0.52, 0.55, 0.60), 7850),
    "ply": Material((0.87, 0.71, 0.48), 680),
    "board": Material((0.68, 0.55, 0.39), 680),
    "print": Material((0.12, 0.56, 0.60), 750),
    "print_flap": Material((0.93, 0.36, 0.17), 750),
    "print_wall": Material((0.55, 0.75, 0.90), 1240),  # walls of 3.5 mm or less, which print solid
    "cardboard": Material((0.80, 0.64, 0.42), 150),  # corrugated, 450 g/m2 at 3 mm
    "motor": Material((0.17, 0.18, 0.21), 5600),
    "gearmotor": Material((0.17, 0.18, 0.21), 4400),  # a third of it is an aluminium gearbox
    "sensor": Material((0.08, 0.08, 0.09), 1800),
    "feeder": Material((0.66, 0.68, 0.66), 750),
    "feeder_rotor": Material((0.42, 0.45, 0.47), 750),
    # Space that is claimed, and what a piece needs on its way: no mass, and never part of the machine
    "keepout_psu": Material((0.85, 0.15, 0.20), 0, 0.42),
    "keepout_elec": Material((0.10, 0.62, 0.32), 0, 0.36),
    "keepout_wire": Material((0.95, 0.62, 0.05), 0, 0.45),
    "keepout_servo": Material((0.15, 0.32, 0.85), 0, 0.42),
    "keepout_access": Material((0.35, 0.62, 0.90), 0, 0.22),
    "flow_arc": Material((0.90, 0.10, 0.55), 0, 0.40),
    "flow_beam": Material((0.98, 0.80, 0.05), 0, 0.50),
    "flow_ball": Material((0.55, 0.20, 0.62), 0, 0.50),
}


def paint(solid: Solid, material: str) -> None:
    solid.mat = material
    solid.color = Color(*MATERIALS[material].rgb, MATERIALS[material].alpha)


def part(shape: Shape, label: str, material: str) -> Solid:
    """Label and colour one solid. Its material and kind travel with copies of the shape."""
    solids = shape.solids()
    if len(solids) != 1:
        raise ValueError(f"{label}: expected one solid, got {len(solids)}")
    solid = solids[0]
    solid.label = solid.kind = label  # the kind stays when `group` numbers the label
    paint(solid, material)
    return solid


def child(node: Compound, *path: str) -> Shape:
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


def leaves(node: Shape, parent: Location | None = None) -> Iterator[Shape]:
    """Every solid of an assembly, placed in the frame of the assembly's parent."""
    parent = parent or Location()
    if node.children:
        here = parent * node.location
        for c in node.children:
            yield from leaves(c, here)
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


def bar(start, axis: str, length: float, label: str) -> Solid:
    """Envelope of a straight cut of 2020 whose centre line starts at `start` and runs along +axis."""
    size = [length if a == axis else 20.0 for a in "xyz"]
    low = [p - (0 if a == axis else 10.0) for p, a in zip(start, "xyz")]
    return part(Pos(*low) * Box(*size, align=(MIN, MIN, MIN)), label, "extrusion")
