"""Phase-1 electronics: one open birch plate on the -X side of the frame.

It carries the SKR Pico with its four axes, the 24 to 6 V converter of the servos, the master switch and, with two servos, a
PCA9685. The certified 24 V supply is only strapped on, whole and unopened. All of it stands in the two corners beside the drum.
Places on the plate are (u, v): along +Y from its -Y edge and up from its lower edge; w is the height over its inner face.
"""

from functools import lru_cache
from itertools import product

from build123d import Axis, Circle, Compound, Face, Location, Plane, Pos, Rectangle, RigidJoint, Solid, extrude

from .channels import channel_center
from .core import TIE, bolted, box, cyl, group, module, part, polygon, prism, rounded, t_slot_bolt, tube
from .params import SorterConfig

PLATE = (395.0, 270.0)  # width and height; it starts at the lower edge of the base beam, and is the same for both machines
PSU, PICO, BUCK, SERVOS = (54.5, 135.0), (345.0, 101.0), (355.0, 185.0), (318.0, 185.0)  # middle of every bay
M3_BOARDS = {"skr_pico": (24.5, 38.0), "pca9685": (9.5, 28.0)}  # half the hole pattern of each board
SWITCH, SWITCH_CUT = (108.0, 38.0), (19.2, 13.0)  # rocker of the KCD1 type
STANDOFF, PCB = 8.0, 1.6
TIES = [(PSU[0] + s * 38.0, PSU[1] + d) for s in (-1, 1) for d in (-50, 50)]  # round the supply
TIES += [(BUCK[0] + s * 21.0, BUCK[1]) for s in (-1, 1)]  # round the converter
TIES += [(u, 60.0 + d) for u in (150.0, 205.0, 260.0) for d in (-5, 5)]  # wires along the lower edge
SCREWS = [(u, v) for u in (10.0, PLATE[0] - 10.0) for v in (55.0, 225.0)] + [(u, 10.0) for u in (120.0, 275.0)]  # into both posts and the beam


def plate_face(cfg: SorterConfig) -> Plane:
    """The inner face of the plate as (u, v), with w towards the drum."""
    return Plane(origin=(cfg.frame_x[0], -PLATE[0] / 2, cfg.feet), x_dir=(0, 1, 0), z_dir=(1, 0, 0))


def plate_sketch(cfg: SorterConfig | None = None) -> Face:
    """The same plate for one servo or two: the holes for the PCA9685 are always there."""
    return _plate_sketch()


@lru_cache(maxsize=1)
def _plate_sketch() -> Face:
    wide, high = PLATE
    edge = [(0, 0), (wide, 0), (wide, high), (0, high)]
    cuts = [Pos(*p) * Circle(2.75) for p in SCREWS] + [Pos(*p) * Rectangle(*TIE[::-1]) for p in TIES]
    cuts += [Pos(u + sx * M3_BOARDS[k][0], v + sy * M3_BOARDS[k][1]) * Circle(1.6)
             for k, (u, v) in (("skr_pico", PICO), ("pca9685", SERVOS)) for sx, sy in product((-1, 1), (-1, 1))]
    return (rounded(polygon(edge), 4, *edge) - [*cuts, Pos(*SWITCH) * Rectangle(*SWITCH_CUT)]).face()


def _fins(x: float, y: float, z: float, wide: float, high: float, n: int) -> Solid:
    """Square heatsink with n slots along y."""
    a, pitch = wide / 2, wide / (2 * n + 1)
    body = box(x - a, x + a, y - a, y + a, z, z + high)
    for i in range(n):
        x0 = x - a + (2 * i + 1) * pitch
        body -= box(x0, x0 + pitch, y - a - 1, y + a + 1, z + high / 4, z + high + 1)
    return body


def _pcb(wide: float, high: float, name: str | None, z: float = STANDOFF) -> Solid:
    board = box(-wide / 2, wide / 2, -high / 2, high / 2, z, z + PCB)
    for sx, sy in product((-1, 1), (-1, 1)) if name else ():
        a, b = M3_BOARDS[name]
        board -= cyl(1.6, z - 1, z + PCB + 1, sx * a, sy * b)
    return board


def _terminals(x0: float, x1: float, y0: float, y1: float, z: float, n: int, high: float = 10.0) -> Solid:
    """A row of n screw terminals."""
    block, pitch = box(x0, x1, y0, y1, z, z + high), (x1 - x0) / n
    for i in range(n):
        block -= cyl(min(pitch, y1 - y0) * 0.3, z + high - 2, z + high + 1, x0 + (i + 0.5) * pitch, (y0 + y1) / 2)
    return block


# Each unit as (name of the solid, material, solid), from the middle of its bay ------------------------------

@lru_cache(maxsize=1)
def _power_supply() -> list:
    """Mean Well GST120A24, upright: 67 x 167 x 35 mm, the IEC C14 inlet at the top and the 24 V lead at the bottom."""
    case = box(-33.5, 33.5, -83.5, 83.5, 0, 35)
    case = case.fillet(3, case.edges().filter_by(Axis.Z)) - box(-14, 14, 67.5, 84, 7.5, 27.5)
    inlet = box(-14, 14, 67.5, 83.5, 7.5, 27.5) - box(-12, 12, 70, 84, 9.5, 25.5)
    for x, z in ((-7, 15), (7, 15), (0, 20)):
        inlet += box(x - 1, x + 1, 69, 78, z - 2, z + 2)
    lead = Plane(origin=(0, -83.5, 17.5), z_dir=(0, -1, 0))
    return [("case", "psu", case), ("inlet", "chip", inlet), ("grommet", "rubber", lead * (cyl(6, 0, 10) + cyl(3, 9, 22)))]


@lru_cache(maxsize=None)
def _power_switch(ply: float) -> list:
    """Snap-in rocker with a bezel of 21 x 15 mm on the outer face of the plate, its two tabs towards the drum."""
    (a, b), out = (v / 2 - 0.1 for v in SWITCH_CUT), -ply - 2
    bezel = box(-10.5, 10.5, -7.5, 7.5, out, -ply) - box(-8.5, 8.5, -5.5, 5.5, out - 1, 0)
    rocker = prism([(-8.4, -ply), (8.4, -ply), (8.4, out - 0.5), (0, out - 1), (-8.4, out - 2)], Plane.XZ, 5.4, both=True)
    tabs = [("tab", "steel", box(x - 0.4, x + 0.4, -3.1, 3.1, 8, 16)) for x in (-3.5, 3.5)]
    return [("body", "chip", box(-a, a, -b, b, -ply, 8)), ("bezel", "chip", bezel), ("rocker", "plastic", rocker), *tabs]


@lru_cache(maxsize=1)
def _buck() -> list:
    return [("pcb", "pcb", _pcb(36, 62, None, 0)), ("toroid", "copper", tube(12, 5, PCB, PCB + 12)),
            *(("terminals", "plastic", _terminals(-11, 11, *sorted((s * 21, s * 30)), PCB, 2)) for s in (-1, 1)),
            *(("capacitor", "chip", cyl(4, PCB, 18, x, y)) for x, y in ((6.2, -15), (-6.2, 15)))]


@lru_cache(maxsize=1)
def _pca9685() -> list:
    top = STANDOFF + PCB
    return [("pcb", "pcb_blue", _pcb(25.4, 62.5, "pca9685")), ("ic", "chip", box(-2.5, 2.5, -4, 4, top, top + 1.2)),
            ("terminals", "plastic", _terminals(-12, -4.5, -5, 5, top, 1)),
            *(("header", "chip", box(4, 12, y - 5, y + 5, top, top + 8.5)) for y in (-16.5, -5.5, 5.5, 16.5))]


@lru_cache(maxsize=1)
def _skr_pico() -> list:
    top = STANDOFF + PCB
    return [("pcb", "pcb", _pcb(56, 85, "skr_pico")), ("mcu", "chip", box(-4, 4, -16, -8, top, top + 1)),
            *(("heatsink", "aluminium", _fins(x, 8, top, 9, 12, 2)) for x in (-19.5, -6.5, 6.5, 19.5)),
            *(("header", "nylon", box(x - 5, x + 5, 20, 26, top, top + 7)) for x in (-19.5, -6.5, 6.5, 19.5)),
            ("terminals", "plastic", _terminals(-20, 20, -42, -33, top, 6)), ("usb_c", "steel", box(-4.5, 4.5, 36, 43, top, top + 3.2))]


# The assembly ---------------------------------------------------------------------

def _camera(cfg: SorterConfig, name: str) -> Compound:
    """OV9732 module in the ring over a channel, lens down."""
    c, label = channel_center(cfg, name), f"{name}_camera"
    at = Pos(c.X + cfg.chute_x, c.Y, c.Z + cfg.feeder_plate_top)
    return module(label, [part(at * _pcb(38, 38, None, 204), f"{label}_pcb", "pcb"), part(at * cyl(7, 186, 204), f"{label}_lens", "chip")])


def build_electronics(cfg: SorterConfig) -> Compound:
    face, ply = plate_face(cfg), cfg.deck_ply

    def unit(name, spot, solids):
        return module(name, [part(face * Pos(*spot, 0) * s, f"{name}_{what}", mat) for what, mat, s in solids])

    def mounted(name, spot, solids):
        """A board on four standoffs; its screws come from the outside of the plate."""
        hardware = []
        for sx, sy in product((-1, 1), (-1, 1)):
            x, y = spot[0] + sx * M3_BOARDS[name][0], spot[1] + sy * M3_BOARDS[name][1]
            hardware.append(part(face * tube(3, 1.6, 0, STANDOFF, x, y), "pcb_standoff", "nylon"))
            hardware += bolted(face.from_local_coords((x, y, -ply)), face.z_dir, 20, grip=ply + STANDOFF + PCB)
        return group(f"{name}_mount", [unit(name, spot, solids), group("fasteners", hardware)])

    screws = []
    for u, v in SCREWS:
        at = face.from_local_coords((u, v, cfg.ext / 2))
        screws += t_slot_bolt(at, (-1, 0, 0), (0, 1, 0) if v < cfg.ext else (0, 0, 1), cfg.ext / 2 + ply)
    nodes = [part(extrude(face * plate_sketch(cfg), amount=-ply), "electronics_plate", "ply"), group("plate_screws", screws),
             unit("power_supply", PSU, _power_supply()), unit("power_switch", SWITCH, _power_switch(ply)),
             mounted("skr_pico", PICO, _skr_pico()), unit("buck_servo_6v", BUCK, _buck()),
             *([mounted("pca9685", SERVOS, _pca9685())] if cfg.levels > 2 else []),
             group("cameras", [_camera(cfg, name) for name in ("C3", "C4")])]
    out = group("electronics", nodes)
    RigidJoint("mount", out, Location((0, 0, 0)))
    return out

