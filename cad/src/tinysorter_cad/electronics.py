"""The four ways to run the machine: a host computer, its stepper controller, and what all of them share.

Everything but the cameras, a laptop and the converter of the servos is on the +X face of one birch plate, `electronics_plate_6mm.dxf`,
whose holes take any of the four. Boards are recognisable envelopes, one solid for each material. Places on the plate are (u, v) from
its lower corner at the post, seen from the drum, and w is the height over its face. Covers and the shelf of the laptop are laser-cut
boards of `panels.Kit`, so each solid and its DXF come from one sketch.
"""

import re
from functools import lru_cache
from itertools import product
from math import cos, radians, sin

from build123d import (
    Axis,
    Compound,
    Face,
    Location,
    Plane,
    Pos,
    RectangleRounded,
    RigidJoint,
    Solid,
    Vector,
    extrude,
)

from .bins import grow
from .channels import channel_center
from .core import bolted, box, countersink, csk_screw, cyl, group, locknut, part, t_slot_bolt, tube, washer
from .panels import Board, Kit, facing_x, facing_y, oblong, outline, pack
from .params import SorterConfig

ELECTRONICS = (396.0, 296.0)  # width and height of the mounting plate
HOST, PSU, HUB = (96.0, 185.0), (120.0, 55.0), (305.0, 55.0)  # middle of every bay
BOARD, PICOS, SERVOS, BUCK = (296.0, 216.0), ((259.0, 216.0), (333.0, 216.0)), (256.0, 132.0), (332.0, 132.0)
VESA = 50.0  # half of the 100 mm square, M4
# Half the hole pattern of each board, all M3
M3_BOARDS = {"orange_pi_5": (47.0, 28.0), "raspberry_pi_5": (29.0, 24.5), "mainboard_5axis": (51.0, 38.0),
             "skr_pico": (24.5, 38.0), "pca9685": (28.0, 9.5)}
TIES = [(x, y) for (u, v), a, b in ((PSU, 40, 39), (HUB, 35, 26), (BUCK, 19, 22)) for x in (u - a, u + a) for y in (v - b, v + b)]
TIES += [(x, y + d) for x in (205, 380) for y in (130, 190, 250) for d in (-5, 5)]  # wires
# M3 screws of both covers, from the back of the plate: the first and last u and v of each four
BOX_SCREWS, COVER_SCREWS = ((218.0, 368.0), (108.0, 270.0)), ((34.0, 158.0), (145.0, 225.0))
PORT, PORT_BORE, PORT_SCREWS = (180.0, 218.0), 12.0, (9.5, 12.0)  # Neutrik D-type cutout: middle, radius, and from there to its two M3 screws
STANDOFF, PCB = 8.0, 1.6  # height of a nylon standoff, and thickness of every board
CARRIERS = [-36.0 + 18 * i for i in range(5)]  # u of the driver sockets, from the middle of the mainboard

# Row of the bill of materials -> how the names of its solids begin. The body of each unit, its `_pcb` or `_case`, is what is counted
ROWS = {"e_board": "mainboard_5axis", "e_tmc2209": "tmc2209", "e_pca9685": "pca9685", "e_skr_pico": "skr_pico", "e_opi5": "orange_pi_5",
        "e_minipc": "mini_pc", "e_psu": "power_supply", "e_buck": "buck_24v_5v",
        "e_buck_servo": "buck_servo_6v", "e_fan": "fan_4010_24v", "e_usb": "usb_hub", "e_usb_panel": "usb_panel_port",
        "v2_camera": r"C\d_camera"}
BODY = "(pcb|case)"
# Laser file -> the names of the boards on it
SHEETS = {"electronics_box_3mm": "controller_box_.*|servo_buck_.*", "opi_box_3mm": "opi_cover_.*", "laptop_shelf_6mm": "laptop_shelf|laptop_lip"}

LAPTOP = ((-424.0, -204.0), (-140.0, 175.0), 15.0)  # x, y and height of its base; the hinge is on the +X side
SHELF, SHELF_BOLTS = ((-438.0, -178.0), (-152.0, 188.0)), [(x, y) for x in (-290.0, -194.0) for y in (-134.0, 170.0)]  # x and y in the machine
SCREEN, SCREEN_THICK, SCREEN_TILT = 205.0, 6.0, 105.0  # C2 stands right behind the screen, which leans back to x = -145


def plate_holes() -> list[tuple[float, float, float]]:
    """u, v and radius of the holes for every board and for the panel port."""
    spots = [(HOST, (a, a), 2.25) for a in (37.5, VESA)] + [(HOST, M3_BOARDS[k], 1.6) for k in ("raspberry_pi_5", "orange_pi_5")]
    spots += [(BOARD, M3_BOARDS["mainboard_5axis"], 1.6), (SERVOS, M3_BOARDS["pca9685"], 1.6), *((p, M3_BOARDS["skr_pico"], 1.6) for p in PICOS)]
    out = [(u + sx * a, v + sy * b, r) for (u, v), (a, b), r in spots for sx, sy in product((-1, 1), (-1, 1))]
    out += [(*PORT, PORT_BORE), *((PORT[0] + s * PORT_SCREWS[0], PORT[1] + s * PORT_SCREWS[1], 1.6) for s in (-1, 1))]
    return out + [(u, v, 1.6) for us, vs in (BOX_SCREWS, COVER_SCREWS) for u, v in product(us, vs)]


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


def _usb_panel_port(ply: float) -> list:
    """USB-C coupler in a D-type housing: flange on the outer face of the plate, plug side of the hub at +w. Its two screws are countersunk."""
    front, back = -ply - 3, 22.0  # outer face of the flange, and end of the barrel

    def oval(wide, high, z0, z1):
        return Pos(0, 0, z0) * extrude(RectangleRounded(wide, high, high / 2 - 0.01), amount=z1 - z0)

    flange = Pos(0, 0, front) * extrude(RectangleRounded(26, 31, 2), amount=3) - cyl(9, front - 1, front + 1) - oval(10.4, 4.8, front, -ply + 1)
    for s in (-1, 1):
        flange -= countersink((s * PORT_SCREWS[0], s * PORT_SCREWS[1], front), (0, 0, 1))
    barrel = cyl(PORT_BORE - 0.2, -ply, back)
    barrel -= oval(10.4, 4.8, -ply - 1, 0) + oval(9, 3.4, back - 7, back + 1)
    barrel += oval(6.6, 0.8, front + 1.5, 0.5) + oval(6.6, 0.8, back - 7.5, back - 1)  # tongues
    return [("case", "psu", flange), ("barrel", "chip", barrel), ("shell", "steel", oval(10.4, 4.8, front + 1, 0) - oval(9, 3.4, front, 1))]


def _buck() -> list:
    return [("pcb", "pcb", _pcb(62, 36, None, 0)), ("toroid", "copper", tube(12, 5, PCB, PCB + 12)),
            *(("terminals", "plastic", _terminals(*sorted((s * 21, s * 30)), -11, 11, PCB, 1)) for s in (-1, 1)),
            *(("capacitor", "chip", cyl(4, PCB, 18, x, y)) for x, y in ((-15, 6.2), (15, -6.2)))]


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


def _fan() -> list:
    """Axial fan 4010, from the face where the air leaves up to the one where it enters."""
    case = extrude(RectangleRounded(40, 40, 3), amount=10) - cyl(18.75, -1, 11)
    for k in range(4):  # the spider that carries the motor
        case += box(7, 20, -1, 1, 0, 1.5).rotate(Axis.Z, 45 + 90 * k)
    case += cyl(8, 0, 1.5)
    for x, y in product((-FAN_BOLT, FAN_BOLT), (-FAN_BOLT, FAN_BOLT)):
        case -= cyl(1.6, -1, 11, x, y)
    rotor = cyl(8.5, 2, 9.5)
    for k in range(7):
        rotor += (Pos(12.5, 0, 5.75) * extrude(Plane.YZ * RectangleRounded(8, 1.2, 0.5), amount=5, both=True).rotate(Axis.X, 35)).rotate(Axis.Z, 360 / 7 * k)
    return [("case", "plastic", case), ("rotor", "chip", rotor)]


# Covers ---------------------------------------------------------------------------

FAN, FAN_BOLT = (296.0, 232.0), 16.0  # middle of the fan, over the drivers of either controller, and half its bolt square
VENT, WALL, FOOT = 4.0, 3.0, 5.85  # width of a vent, finger-safe; thickness of the covers; and from a screw of a cover to the end of its foot
SERVO_BUCK, SERVO_TIES = (306.5, 505.0), (-13.5, 13.5)  # x and z of the middle of the converter on the chute post, and its two lengthwise ties
SERVO_BOLTS, SERVO_SCREW = 45.0, -5.5  # screws into the post, from the middle; and across, where the cover is screwed on from behind


def _row(low: float, high: float, n: int) -> list[float]:
    return [low + (high - low) * k / (n - 1) for k in range(n)]


def _vents(board: Board, spots, a: float, b: float, along: str = "y") -> None:
    """Slots with round ends, `VENT` wide, from a to b along the second axis of the sketch, or the first."""
    r = VENT / 2
    for s in spots:
        ends = [(s, a + r), (s, b - r)] if along == "y" else [(a + r, s), (b - r, s)]
        board.cuts.append(oblong(*(Vector(*p) for p in ends), r))


def _cover(kit: Kit, base: Board, name: str, x, y, high: float, at, foot: float = 0.0) -> dict[str, Board]:
    """Four walls and a lid, glued with tabs that lie open at the edges, and screwed on as one from behind `base`, whose face
    is z = 0. x and y are the outside of the box. The nuts sit in both walls that run along y, at the places `at`. If those
    are near its corners, these walls have a `foot` past either end."""
    (x0, x1), (y0, y1), t = x, y, WALL
    inner, low = high - t, 14.0 if foot else 0.0  # top of the walls and of the feet
    side = [(y0, low), (y0 - foot, low), (y0 - foot, 0), (y1 + foot, 0), (y1 + foot, low), (y1, low)] if foot else [(y0, 0), (y1, 0)]
    side, end = outline([*side, (y1, inner), (y0, inner)], 0.5), outline([(x0 + t, 0), (x1 - t, 0), (x1 - t, inner), (x0 + t, inner)], 0)
    walls = {"left": (facing_x(x0), side), "right": (facing_x(x1 - t), side), "bottom": (facing_y(y0 + t), end), "top": (facing_y(y1), end),
             "lid": (Plane.XY.offset(inner), outline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.5))}
    b = {k: kit.board(f"{name}_{k}", t, *v) for k, v in walls.items()}
    across = (b["bottom"], y0 + t / 2), (b["top"], y1 - t / 2)
    for wall, sx in ((b["left"], x0 + t / 2), (b["right"], x1 - t / 2)):
        for other, ey in across:
            kit.join(wall, other, (sx, ey, 0), (sx, ey, inner), tabs=((low + inner) / 2,), tab=min(14.0, inner - low - 6))
        kit.join(b["lid"], wall, (sx, y0, inner), (sx, y1, inner), tabs=[(y1 - y0) * k for k in (0.25, 0.75)])
        kit.join(base, wall, (sx, -999, 0), (sx, 999, 0), screws=[999 + v for v in at])
    for wall, ey in across:
        kit.join(b["lid"], wall, (x0, ey, inner), (x1, ey, inner), tabs=[(x1 - x0) * k for k in (0.25, 0.75)])
        for k in (x0, x1) if foot else ():  # room for the corners of the nuts
            wall.cut([(k - 6, -1), (k + 6, -1), (k + 6, 10), (k - 6, 10)])
    return b


def _notch(board: Board, middle: float, wide: float, high: float) -> None:
    """Way for cables at the foot of a wall: open towards the plate, so that a cover comes off over them."""
    board.cut([(middle - wide / 2, -2), (middle + wide / 2, -2), (middle + wide / 2, high), (middle - wide / 2, high)])


def _plate_cover(cfg: SorterConfig, name: str, screws, high: float) -> tuple[Kit, dict[str, Board]]:
    """A cover on the electronics plate, with a screw through the plate into each foot of its side walls."""
    (u0, u1), (v0, v1) = screws
    kit = Kit(cfg.with_(dry_fit=cfg.joint_fit), plate_face(cfg).location)
    plate = Board("plate", cfg.deck_ply, Plane.XY.offset(-cfg.deck_ply), [(0, 0), (1, 0), (1, 1)])  # drawn in frame.py, with these holes
    return kit, _cover(kit, plate, name, (u0 - WALL / 2, u1 + WALL / 2), (v0 - 4, v1 + 4), high, (v0, v1), FOOT - 4)


@lru_cache(maxsize=4)
def controller_box(cfg: SorterConfig) -> Kit:
    """Over mainboard, drivers, servo board and converter, with a 24 V fan under its lid. Air comes in through the lid and
    leaves at the top and at the bottom."""
    kit, b = _plate_cover(cfg, "controller_box", BOX_SCREWS, 50)
    u, v = FAN
    for du, half in ((-15, 8), (-7.5, 14.5), (0, 16), (7.5, 14.5), (15, 8)):
        _vents(b["lid"], [u + du], v - half, v + half)
    _vents(b["lid"], _row(232, 354, 13), 120, 150)
    for wall in (b["top"], b["bottom"]):
        _vents(wall, _row(232, 354, 13), 15, 40)
    for middle in (238, 293, 348):  # lead of the supply and USB from below, motors and sensors from above
        _notch(b["bottom"], middle, 12, 9)
        _notch(b["top"], middle, 12, 9)
    for side in (b["left"], b["right"]):  # beside the ties of the wires
        _vents(side, _row(125, 253, 9), 22, 38)
        for middle in (130, 190, 250):
            _notch(side, middle, 12, 9)
    for sx, sy in product((-FAN_BOLT, FAN_BOLT), (-FAN_BOLT, FAN_BOLT)):
        kit.bolt((u + sx, v + sy, 50), (0, 0, -1), 16, grip=WALL + 10, through=[b["lid"]], flush=True)
    for what, mat, s in _fan():
        kit.add(part(Pos(u, v, 50 - WALL - 10) * s, f"fan_4010_24v_{what}", mat))
    return kit


@lru_cache(maxsize=4)
def opi_cover(cfg: SorterConfig) -> Kit:
    """Over an Orange Pi 5, cooled by the draught through it. The openings for its plugs reach down to the plate."""
    kit, b = _plate_cover(cfg, "opi_cover", COVER_SCREWS, 33)
    (u, v), low = HOST, STANDOFF + PCB
    _vents(b["lid"], _row(u - 34, u + 36, 9), v - 27, v + 29)
    _vents(b["top"], _row(u - 48, u + 48, 13), 9, 25)
    _vents(b["left"], (13, 21), v - 24, v + 24, "x")
    _notch(b["right"], v + 0.5, 54, low + 16.5)  # Ethernet and both USB stacks
    _notch(b["bottom"], u - 31.5, 11, low + 9)  # USB-C, 5 V
    _notch(b["bottom"], u - 12.5, 20, low + 11)  # HDMI
    _vents(b["bottom"], _row(u + 10, u + 46, 5), 9, 25)
    return kit


@lru_cache(maxsize=4)
def servo_mount(cfg: SorterConfig) -> Kit:
    """The converter of the servos on the +Y side of the chute post, under a cover of its own. In its frame x runs up the post, y towards
    +X and z towards +Y. Two zip ties hold it lengthwise: one passes beside the post and the other in its slot. The
    chute and its cuff come out past it."""
    x, z = SERVO_BUCK
    kit = Kit(cfg.with_(dry_fit=cfg.joint_fit), Plane(origin=(x, cfg.ext / 2 + WALL, z), x_dir=(0, 0, 1), z_dir=(0, 1, 0)).location)
    mount = kit.board("servo_buck_mount", WALL, Plane.XY.offset(-WALL), [(-52.5, -21.5), (52.5, -21.5), (52.5, 21.5), (-52.5, 21.5)])
    post = cfg.frame_half - x
    for s in (-1, 1):
        mount.drill((s * SERVO_BOLTS, post, 0), 2.75)
        for y in SERVO_TIES:
            mount.cuts.append(outline([(s * 33 + a, y + b) for a, b in ((-1.25, -2.5), (1.25, -2.5), (1.25, 2.5), (-1.25, 2.5))], 0, 0))
        kit.hardware.extend(t_slot_bolt((s * SERVO_BOLTS, post, -WALL - cfg.ext / 2), (0, 0, 1), (1, 0, 0), cfg.ext / 2 + WALL))
    b = _cover(kit, mount, "servo_buck_cover", (-39, 39), (-21.5, 21.5), 23, (SERVO_SCREW,))
    _vents(b["lid"], _row(-28, 28, 8), -14, 14)
    for wall in (b["bottom"], b["top"]):
        _vents(wall, _row(-24, 24, 7), 5, 15)
    for wall in (b["left"], b["right"]):  # 24 V from above, 6 V to both servos below
        _notch(wall, 9, 12, 8)
    for what, mat, s in _buck():
        kit.add(part(s, f"buck_servo_6v_{what}", mat))
    return kit


@lru_cache(maxsize=4)
def laptop_shelf(cfg: SorterConfig) -> Kit:
    """Carries the whole base of a laptop past the edge of the feeder plate. Its lip is glued into closed slots, 4 mm behind the front edge."""
    kit, ((x0, x1), (y0, y1)) = Kit(cfg.with_(dry_fit=cfg.joint_fit)), SHELF
    t, low, inset = cfg.deck_ply, cfg.feeder_plate_top, 4.0
    top, grip = low + t, t + cfg.feeder_plate_thickness
    shelf = kit.board("laptop_shelf", t, Plane.XY.offset(low), outline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 6))
    lip = kit.board("laptop_lip", t, facing_x(x0 + inset), outline([(y0 + 2, top), (y1 - 2, top), (y1 - 2, top + t, 3), (y0 + 2, top + t, 3)], 0))
    front, long = x0 + inset + t / 2, y1 - y0
    kit.join(shelf, lip, (front, y0, top), (front, y1, top), tabs=[long * k / 8 for k in (1, 3, 5, 7)], tab=30)
    for x, y in SHELF_BOLTS:
        shelf.drill((x, y, top), 2.75)
        shelf.sinks.append(countersink((x, y, top), (0, 0, -1), 5, t + 1))
        kit.hardware.extend([csk_screw((x, y, top), (0, 0, -1), 25, 5), washer((x, y, top - grip), (0, 0, -1), 5), locknut((x, y, top - grip - 1), (0, 0, -1), 5)])
    return kit


def covers(cfg: SorterConfig) -> dict[str, Kit]:
    """The laser-cut units that go with a choice of electronics, by the name of their node."""
    if cfg.electronics == "none":
        return {}
    out = {"controller_box": controller_box(cfg), "servo_buck": servo_mount(cfg)}
    if "opi" in cfg.electronics:
        out["opi_cover"] = opi_cover(cfg)
    if cfg.electronics == "laptop_5axis":
        out["laptop_stand"] = laptop_shelf(cfg)
    return out


def sheet_of(kind: str) -> str | None:
    """The laser file of a board, by its name."""
    return next((file for file, names in SHEETS.items() if re.fullmatch(names, kind)), None)


@lru_cache(maxsize=16)
def electronics_sheets(cfg: SorterConfig) -> dict[str, list[Face]]:
    """Laser sheets of those units, nested, outlines grown by half the kerf."""
    beds: dict[str, list[Face]] = {}
    for kit in covers(cfg).values():
        for label, _, _, sketch in kit.sketches():
            face = grow(sketch, cfg.kerf / 2)
            face.label = label
            beds.setdefault(sheet_of(label), []).append(face)
    out = {}
    for file, faces in beds.items():
        out[file], = pack(faces)
    return out


# The assembly ---------------------------------------------------------------------

def _camera(cfg: SorterConfig, name: str) -> Compound:
    """OV9732 module in the ring over a channel, lens down."""
    c, label = channel_center(cfg, name), f"{name}_camera"
    at = Pos(c.X + cfg.chute_x, c.Y, c.Z + cfg.feeder_plate_top)
    return group(label, [part(at * _pcb(38, 38, None, 204), f"{label}_pcb", "pcb"), part(at * cyl(7, 186, 204), f"{label}_lens", "chip")])


def _laptop(cfg: SorterConfig) -> Compound:
    """Reference silhouette of an open 14 inch laptop on its shelf, for its size only: neither bought nor weighed."""
    (x0, x1), (y0, y1), high = LAPTOP
    floor, middle = cfg.feeder_plate_top + cfg.deck_ply, (y0 + y1) / 2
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
        port = unit("usb_panel_port", PORT, _usb_panel_port(ply))
        screws = [s for k in (-1, 1) for s in bolted(face.from_local_coords((PORT[0] + k * PORT_SCREWS[0], PORT[1] + k * PORT_SCREWS[1], -ply - 3)),
                                                     face.z_dir, 16, grip=ply + 3, flush=True)]
        nodes.append(group("usb_panel_port", [*port.children, group("fasteners", screws)]))
    elif cfg.electronics == "minipc_5axis":
        nodes.append(unit("mini_pc", HOST, _mini_pc(ply)))
    else:
        nodes.append(mounted("orange_pi_5", HOST, _orange_pi_5()))
    for name, kit in covers(cfg).items():
        solids, screws = kit.units()["structure"]
        nodes.append(group(name, [*solids, group("fasteners", screws)]))
    out = group("electronics", nodes)
    RigidJoint("mount", out, Location((0, 0, 0)))
    return out
