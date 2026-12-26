"""The four ways to run the machine: a host computer, its stepper controller, and what all of them share.

Everything but the cameras and a laptop is on the +X face of one birch plate, `electronics_plate_6mm.dxf`, whose holes
take any of the four. Boards are recognisable envelopes, one solid for each material. Places on the plate are (u, v) from
its lower corner at the post, seen from the drum, and w is the height over its face.
"""

from itertools import product
from math import cos, radians, sin

from build123d import (
    Axis,
    Compound,
    Location,
    Plane,
    Pos,
    RectangleRounded,
    RigidJoint,
    Solid,
    extrude,
)

from .channels import channel_center
from .core import bolted, box, cyl, group, part, tube
from .params import SorterConfig

ELECTRONICS = (396.0, 296.0)  # width and height of the mounting plate
HOST, PSU, HUB = (96.0, 185.0), (120.0, 55.0), (305.0, 55.0)  # middle of every bay
BOARD, PICOS, SERVOS, BUCK = (296.0, 216.0), ((259.0, 216.0), (333.0, 216.0)), (256.0, 132.0), (335.0, 132.0)
VESA = 50.0  # half of the 100 mm square, M4
# Half the hole pattern of each board, all M3
M3_BOARDS = {"orange_pi_5": (47.0, 28.0), "raspberry_pi_5": (29.0, 24.5), "mainboard_5axis": (51.0, 38.0),
             "skr_pico": (24.5, 38.0), "pca9685": (28.0, 9.5)}
TIES = [(x, y) for (u, v), a, b in ((PSU, 40, 39), (HUB, 35, 26), (BUCK, 19, 22)) for x in (u - a, u + a) for y in (v - b, v + b)]
TIES += [(x, y + d) for x in (205, 380) for y in (130, 190, 250) for d in (-5, 5)]  # wires
STANDOFF, PCB = 8.0, 1.6  # height of a nylon standoff, and thickness of every board
CARRIERS = [-36.0 + 18 * i for i in range(5)]  # u of the driver sockets, from the middle of the mainboard

# Row of the bill of materials -> how the names of its solids begin. The body of each unit, its `_pcb` or `_case`, is what is counted
ROWS = {"e_board": "mainboard_5axis", "e_tmc2209": "tmc2209", "e_pca9685": "pca9685", "e_skr_pico": "skr_pico", "e_opi5": "orange_pi_5",
        "e_minipc": "mini_pc", "e_psu": "power_supply", "e_buck": "buck_24v_5v", "e_usb": "usb_hub", "v2_camera": r"C\d_camera"}
BODY = "(pcb|case)"

LAPTOP = ((-424.0, -204.0), (-140.0, 175.0), 15.0)  # x, y and height of its base; the hinge is on the +X side
SCREEN, SCREEN_THICK, SCREEN_TILT = 205.0, 6.0, 105.0  # C2 stands right behind the screen, which leans back to x = -145


def plate_holes() -> list[tuple[float, float, float]]:
    """u, v and radius of the holes for every board."""
    spots = [(HOST, (a, a), 2.25) for a in (37.5, VESA)] + [(HOST, M3_BOARDS[k], 1.6) for k in ("raspberry_pi_5", "orange_pi_5")]
    spots += [(BOARD, M3_BOARDS["mainboard_5axis"], 1.6), (SERVOS, M3_BOARDS["pca9685"], 1.6), *((p, M3_BOARDS["skr_pico"], 1.6) for p in PICOS)]
    return [(u + sx * a, v + sy * b, r) for (u, v), (a, b), r in spots for sx, sy in product((-1, 1), (-1, 1))]


def plate_face(cfg: SorterConfig) -> Plane:
    """The +X face of the plate as (u, v), with w towards the drum."""
    edge = -cfg.frame_half + cfg.ext / 2
    return Plane(origin=(edge + cfg.deck_ply, -cfg.frame_half - cfg.ext / 2, cfg.under_plate - 1 - ELECTRONICS[1]), x_dir=(0, 1, 0), z_dir=(1, 0, 0))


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

def _power_supply() -> list:
    """Mean Well GST120A24: 167 x 67 x 35 mm, IEC C14 inlet at -u and the 24 V lead at +u."""
    case = box(-83.5, 83.5, -33.5, 33.5, 0, 35)
    case = case.fillet(3, case.edges().filter_by(Axis.Z)) - box(-84, -67.5, -14, 14, 7.5, 27.5)
    inlet = box(-83.5, -67.5, -14, 14, 7.5, 27.5) - box(-84, -70, -12, 12, 9.5, 25.5)
    for y, z in ((-7, 15), (7, 15), (0, 20)):
        inlet += box(-78, -69, y - 1, y + 1, z - 2, z + 2)
    lead = Plane(origin=(83.5, 0, 17.5), z_dir=(1, 0, 0))
    return [("case", "psu", case), ("inlet", "chip", inlet), ("grommet", "rubber", lead * (cyl(6, 0, 10) + cyl(3, 9, 22)))]


def _usb_hub() -> list:
    case = box(-47.5, 47.5, -21, 21, 0, 18)
    case = case.fillet(2, case.edges().filter_by(Axis.Z))
    for x in (-33, -11, 11, 33):  # USB-A ports, up towards the wire slot
        case -= box(x - 6.75, x + 6.75, 9, 22, 5.5, 12.5)
    return [("case", "plastic", case)]


def _buck() -> list:
    return [("pcb", "pcb", _pcb(62, 36, None, 0)), ("toroid", "copper", tube(12, 5, PCB, PCB + 12)),
            *(("terminals", "plastic", _terminals(*sorted((s * 21, s * 30)), -11, 11, PCB, 1)) for s in (-1, 1)),
            *(("capacitor", "chip", cyl(4, PCB, 18, x, y)) for x, y in ((-15, 12), (15, -12)))]


def _mainboard() -> list:
    top = STANDOFF + PCB
    out = [("pcb", "pcb", _pcb(110, 85, "mainboard_5axis")), ("mcu", "chip", box(-8, 8, -18, -2, top, top + 1.6)),
           ("terminals", "plastic", _terminals(-45, 45, -42, -32, top, 9))]
    out += [("header", "nylon", box(x - 6, x + 6, 35, 41, top, top + 7)) for x in CARRIERS]
    for x in CARRIERS:  # two rows of pins, on one base
        socket = box(x - 7.65, x + 7.65, 12, 32.4, top, top + 1)
        for s in (-1, 1):
            socket += box(*sorted((x + s * 5.1, x + s * 7.65)), 12, 32.4, top, top + 8.5)
        out.append(("socket", "chip", socket))
    return out


def _tmc2209(x: float) -> list:
    z = STANDOFF + PCB + 8.5
    return [("pcb", "pcb_blue", box(x - 7.65, x + 7.65, 12, 32.4, z, z + PCB)), ("heatsink", "aluminium", _fins(x, 22.2, z + PCB, 9, 12, 2))]


def _pca9685() -> list:
    top = STANDOFF + PCB
    return [("pcb", "pcb_blue", _pcb(62.5, 25.4, "pca9685")), ("ic", "chip", box(-4, 4, -2.5, 2.5, top, top + 1.2)),
            ("terminals", "plastic", _terminals(-5, 5, 4.5, 12, top, 2)),
            *(("header", "chip", box(x - 5, x + 5, -12, -4, top, top + 8.5)) for x in (-16.5, -5.5, 5.5, 16.5))]


def _skr_pico() -> list:
    top = STANDOFF + PCB
    return [("pcb", "pcb", _pcb(56, 85, "skr_pico")), ("mcu", "chip", box(-4, 4, -16, -8, top, top + 1)),
            *(("heatsink", "aluminium", _fins(x, 8, top, 9, 12, 2)) for x in (-19.5, -6.5, 6.5, 19.5)),
            *(("header", "nylon", box(x - 5, x + 5, 20, 26, top, top + 7)) for x in (-19.5, -6.5, 6.5, 19.5)),
            ("terminals", "plastic", _terminals(-20, 20, -42, -33, top, 6)), ("usb_c", "steel", box(-4.5, 4.5, 36, 43, top, top + 3.2))]


def _orange_pi_5() -> list:
    top = STANDOFF + PCB
    ports = ((30, 51, -24, -8, 13.5), (33, 51, -6, 8.5, 15.5), (33, 51, 10.5, 24, 15.5),  # Ethernet and two USB stacks
             (-20, -5, -31.5, -20, 6), (-36, -27, -31.5, -24, 3.3))  # HDMI and USB-C for 5 V
    return [("pcb", "pcb_blue", _pcb(100, 62, "orange_pi_5")), ("heatsink", "aluminium", _fins(-5, 3, top, 30, 10, 5)),
            *(("port", "steel", box(*p[:4], top, top + p[4])) for p in ports)]


def _mini_pc(ply: float) -> list:
    """N100 or NUC class, on the steel plate that comes with it, and so do its four M4 screws: they go in from behind the plywood."""
    plate, case = (Pos(0, 0, z) * extrude(RectangleRounded(115, 115, 10), amount=h) for z, h in ((0, 2), (2, 42)))
    screws = []
    for x, y in product((-VESA, VESA), (-VESA, VESA)):
        plate, case = plate - cyl(2.25, -1, 3, x, y), case - cyl(2.5, 1, 5, x, y)
        screws.append(("screw", "steel", cyl(2, -ply - 0.01, 4, x, y) + cyl(3.8, -ply - 2.5, -ply, x, y)))
    for x in (-20, 0, 20):
        case -= box(x - 6.75, x + 6.75, 48, 58, 16, 23)
    for x in range(-30, 31, 10):
        case -= box(x - 2, x + 2, -58, -54, 12, 34)
    return [("case", "laptop", case), ("vesa_plate", "steel", plate), *screws]


# The assembly ---------------------------------------------------------------------

def _camera(cfg: SorterConfig, name: str) -> Compound:
    """OV9732 module in the ring over a channel, lens down."""
    c, label = channel_center(cfg, name), f"{name}_camera"
    at = Pos(c.X + cfg.chute_x, c.Y, c.Z + cfg.feeder_plate_top)
    return group(label, [part(at * _pcb(38, 38, None, 204), f"{label}_pcb", "pcb"), part(at * cyl(7, 186, 204), f"{label}_lens", "chip")])


def _laptop(cfg: SorterConfig) -> Compound:
    """Reference silhouette of an open 14 inch laptop on the feeder plate, for its size only: neither bought nor weighed."""
    (x0, x1), (y0, y1), high = LAPTOP
    floor, middle = cfg.feeder_plate_top, (y0 + y1) / 2
    top, lean = floor + high, radians(SCREEN_TILT - 90)
    base = box(x0, x1, y0, y1, floor, top) - box(x1 - 120, x1 - 15, y0 + 15, y1 - 15, top - 1, top + 1)  # keyboard
    base -= box(x0 + 8, x0 + 78, middle - 55, middle + 55, top - 0.5, top + 1)  # touchpad
    face = Plane(origin=(x1, middle, top), x_dir=(0, -1, 0), z_dir=(-cos(lean), 0, sin(lean)))  # y runs up the screen
    wide = (y1 - y0) / 2
    screen = face * (box(-wide, wide, 0, SCREEN, -SCREEN_THICK, 0) - box(-wide + 7, wide - 7, 14, SCREEN - 7, -0.5, 1))
    return group("laptop_ref", [part(base, "laptop_ref_base", "laptop"), part(screen, "laptop_ref_screen", "laptop")])


def build_electronics(cfg: SorterConfig) -> Compound | None:
    """What `cfg.electronics` names, in the frame of the machine; nothing at all for "none". It is the same under both feeders."""
    if cfg.electronics == "none":
        return None
    face, ply = plate_face(cfg), cfg.deck_ply

    def unit(name, spot, solids, label=None):
        return group(label or name, [part(face * Pos(*spot, 0) * s, f"{name}_{what}", mat) for what, mat, s in solids])

    def mounted(name, spot, solids, label=None):
        """With its four standoffs and screws, heads on the back of the plate."""
        node, (u, v), hardware = unit(name, spot, solids, label), spot, []
        for sx, sy in product((-1, 1), (-1, 1)):
            x, y = u + sx * M3_BOARDS[name][0], v + sy * M3_BOARDS[name][1]
            hardware.append(part(face * tube(3, 1.6, 0, STANDOFF, x, y), "pcb_standoff", "nylon"))
            hardware += bolted(face.from_local_coords((x, y, -ply)), face.z_dir, 20, grip=ply + STANDOFF + PCB)
        return group(node.label, [*node.children, group("fasteners", hardware)])

    nodes = [unit("power_supply", PSU, _power_supply()), unit("usb_hub", HUB, _usb_hub()), unit("buck_24v_5v", BUCK, _buck()),
             group("cameras", [_camera(cfg, name) for name in ("C2", "C3", "C4")])]
    if cfg.electronics == "opi_dual_pico":
        nodes += [mounted("skr_pico", spot, _skr_pico(), f"skr_pico_{i}") for i, spot in enumerate(PICOS, start=1)]
    else:
        nodes += [mounted("mainboard_5axis", BOARD, _mainboard()),
                  group("tmc2209_drivers", [unit("tmc2209", BOARD, _tmc2209(x), f"tmc2209_{i}") for i, x in enumerate(CARRIERS, start=1)]),
                  mounted("pca9685", SERVOS, _pca9685())]
    if cfg.electronics == "laptop_5axis":
        nodes.append(_laptop(cfg))
    elif cfg.electronics == "minipc_5axis":
        nodes.append(unit("mini_pc", HOST, _mini_pc(ply)))
    else:
        nodes.append(mounted("orange_pi_5", HOST, _orange_pi_5()))
    out = group("electronics", nodes)
    RigidJoint("mount", out, Location((0, 0, 0)))
    return out
