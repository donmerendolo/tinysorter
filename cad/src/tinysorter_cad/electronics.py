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
from .core import bolted, box, child, countersink, csk_screw, cyl, group, locknut, module, part, prism, t_slot_bolt, tube, washer
from .panels import TAB, Board, Kit, facing_x, facing_y, oblong, outline, pack
from .params import SorterConfig

ELECTRONICS = (396.0, 296.0)  # width and height of the mounting plate
HOST, PSU, HUB = (88.0, 184.0), (114.5, 54.0), (328.0, 47.0)  # middle of every bay
BOARD, PICOS, SERVOS, BUCK = (294.5, 204.0), ((257.5, 204.0), (331.5, 204.0)), (249.2, 128.0), (331.4, 124.0)
VESA = 50.0  # half of the 100 mm square, M4
# Half the hole pattern of each board, all M3
M3_BOARDS = {"orange_pi_5": (47.0, 28.0), "raspberry_pi_5": (29.0, 24.5), "mainboard_5axis": (51.0, 38.0),
             "skr_pico": (24.5, 38.0), "pca9685": (28.0, 9.5)}
# Ways for cables into the controller box, by the wall: u of the lower and upper ones, and v of those on the left
BOX_WAYS = {"bottom": (222.0, 246.0, 270.0), "top": (235.0, 294.5, 354.0), "left": (134.0, 160.0, 186.0)}
COIL, COIL_R = (243.0, 42.5), 30.0  # middle and radius of the loops that take up the rest of the 1.2 m of 24 V lead
TIES = [(u, v) for (u0, v0), a, low, up in ((PSU, 40, 42, 39), (HUB, 35, 26, 26), (BUCK, 19, 22, 22)) for u in (u0 - a, u0 + a) for v in (v0 - low, v0 + up)]
TIES += [(186.0, v + d) for v in BOX_WAYS["left"] for d in (-5, 5)]  # wires on their way in
TIES += [(COIL[0], COIL[1] + s * COIL_R + d) for s in (-1, 1) for d in (-5, 5)]
TIES += [(u, 110.0 + d) for u in (110.0, 180.0) for d in (-10, 10)]  # lever connectors and adapter of the 24 V, which are not modelled
PORT, PORT_BORE, PORT_SCREWS = (180.0, 218.0), 12.0, (9.5, 12.0)  # Neutrik D-type cutout: middle, radius, and from there to its two M3 screws
# Master switch beside it: middle and size of the cutout for a rocker of the KCD1 type, under the hand from outside and clear of covers and beam behind and above
SWITCH, SWITCH_CUT = (176.0, 255.0), (19.2, 13.0)
STANDOFF, PCB = 8.0, 1.6  # height of a nylon standoff, and thickness of every board
CARRIERS = [-36.0 + 18 * i for i in range(5)]  # u of the driver sockets, from the middle of the mainboard

# Laser file -> the names of the boards on it
SHEETS = {"electronics_box_3mm": "controller_box_.*|servo_buck_.*", "opi_box_3mm": "opi_cover_.*", "laptop_shelf_6mm": "laptop_shelf|laptop_lip"}

LAPTOP = ((-424.0, -204.0), (-140.0, 175.0), 15.0)  # x, y and height of its base; the hinge is on the +X side
SHELF, SHELF_BOLTS = ((-438.0, -178.0), (-152.0, 188.0)), [(x, y) for x in (-290.0, -194.0) for y in (-134.0, 170.0)]  # x and y in the machine
SCREEN, SCREEN_THICK, SCREEN_TILT = 205.0, 6.0, 105.0  # C2 stands right behind the screen, which leans back to x = -145


def plate_holes() -> list[tuple[float, float, float]]:
    """u, v and radius of the holes for every board and for the panel port. Those for covers and cradle come from `on_the_plate`."""
    spots = [(HOST, (a, a), 2.25) for a in (37.5, VESA)] + [(HOST, M3_BOARDS[k], 1.6) for k in ("raspberry_pi_5", "orange_pi_5")]
    spots += [(BOARD, M3_BOARDS["mainboard_5axis"], 1.6), (SERVOS, M3_BOARDS["pca9685"], 1.6), *((p, M3_BOARDS["skr_pico"], 1.6) for p in PICOS)]
    out = [(u + sx * a, v + sy * b, r) for (u, v), (a, b), r in spots for sx, sy in product((-1, 1), (-1, 1))]
    out += [(*PORT, PORT_BORE), *((PORT[0] + s * PORT_SCREWS[0], PORT[1] + s * PORT_SCREWS[1], 1.6) for s in (-1, 1))]
    return out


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
    for x in (-33, -11, 11, 33):  # USB-A ports, down past the lower edge of the plate into free air
        case -= box(x - 6.75, x + 6.75, -22, -9, 5.5, 12.5)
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


def _power_switch(ply: float) -> list:
    """Snap-in rocker switch KCD1 with a bezel of 21 x 15 mm on the outer face of the plate, its two tabs towards the drum."""
    (a, b), out = (v / 2 - 0.1 for v in SWITCH_CUT), -ply - 2
    bezel = box(-10.5, 10.5, -7.5, 7.5, out, -ply) - box(-8.5, 8.5, -5.5, 5.5, out - 1, 0)
    rocker = prism([(-8.4, -ply), (8.4, -ply), (8.4, out - 0.5), (0, out - 1), (-8.4, out - 3.5)], Plane.XZ, 5.4, both=True)
    tabs = [("tab", "steel", box(x - 0.4, x + 0.4, -3.1, 3.1, 8, 16)) for x in (-3.5, 3.5)]
    return [("body", "chip", box(-a, a, -b, b, -ply, 8)), ("bezel", "chip", bezel), ("rocker", "plastic", rocker), *tabs]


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

FAN, FAN_BOLT = (294.5, 220.0), 16.0  # middle of the fan, over the drivers of either controller, and half its bolt square
VENT, WALL = 4.0, 3.0  # width of a vent, finger-safe, and thickness of the covers
LIP = 3.2  # of the lid past the walls: wood round every slot, and more than the 1.7 mm that a nut stands out of a wall
WAY = 17.0  # height of a way for cables: over a standoff, a board and the plug on it
BOX, OPI_COVER = ((199.0, 390.0), (84.0, 276.0)), ((HOST[0] - 66.2, HOST[0] + 66.2), (HOST[1] - 52.4, HOST[1] + 52.4))  # u and v of the lids
CRADLE, CRADLE_PLAY, CHEEK = 32.0, 0.5, (2.0, 36.0)  # how far it stands out under the power supply, play at either end, and v of the cheeks
SERVO_BUCK, SERVO_TIES = (306.5, 505.0), (-13.5, 13.5)  # x and z of the middle of the converter on the chute post, and its two lengthwise ties
SERVO_BOLTS = 60.0  # screws into the post, from the middle: clear of the lid


def _row(low: float, high: float, n: int) -> list[float]:
    return [low + (high - low) * k / (n - 1) for k in range(n)]


def _vents(board: Board, spots, a: float, b: float, along: str = "y") -> None:
    """Slots with round ends, `VENT` wide, from a to b along the second axis of the sketch, or the first."""
    r = VENT / 2
    for s in spots:
        ends = [(s, a + r), (s, b - r)] if along == "y" else [(a + r, s), (b - r, s)]
        board.cuts.append(oblong(*(Vector(*p) for p in ends), r))


def _cover(kit: Kit, base: Board, name: str, x, y, high: float, at, sides, ends: dict, corner, tab=(TAB, TAB)) -> dict[str, Board]:
    """Four walls on `base`, whose face is z = 0, and a lid; x and y are the outside of the lid. Nothing is glued: the walls stand
    with tabs in closed slots of base, lid and one another, `LIP` inside the edge. Socket-head screws on washers, at the places `at` along the
    left and right wall, hold these to the base from behind and the lid to them from the front. The other two walls are locked
    between them, with the lid off too. `sides` and `ends` are the places of the tabs at base and lid, `tab` their
    lengths, and `corner` the height and length of those between walls."""
    (x0, x1), (y0, y1), t, inner = x, y, WALL, high - WALL
    a0, a1, b0, b1 = x0 + LIP, x1 - LIP, y0 + LIP, y1 - LIP
    side, end = (outline([(p, 0), (q, 0), (q, inner), (p, inner)], 0.5) for p, q in ((y0, y1), (a0 + t, a1 - t)))
    walls = {"left": (facing_x(a0), side), "right": (facing_x(a1 - t), side), "bottom": (facing_y(b0 + t), end), "top": (facing_y(b1), end),
             "lid": (Plane.XY.offset(inner), outline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 1.5))}
    b = {k: kit.board(f"{name}_{k}", t, *v) for k, v in walls.items()}
    for other, z in ((base, 0), (b["lid"], inner)):
        for k, sx in (("left", a0 + t / 2), ("right", a1 - t / 2)):
            kit.join(other, b[k], (sx, y0, z), (sx, y1, z), tabs=[v - y0 for v in sides], screws=[v - y0 for v in at], tab=tab[0])
        for k, ey in (("bottom", b0 + t / 2), ("top", b1 - t / 2)):
            kit.join(other, b[k], (x0, ey, z), (x1, ey, z), tabs=[u - x0 for u in ends[k]], tab=tab[1])
    for k, ey in (("bottom", b0 + t / 2), ("top", b1 - t / 2)):
        for s, sx in (("left", a0 + t / 2), ("right", a1 - t / 2)):
            kit.join(b[s], b[k], (sx, ey, 0), (sx, ey, inner), tabs=corner[:1], tab=corner[1])
    return b


def _notch(board: Board, middle: float, wide: float, high: float) -> None:
    """Way for cables at the foot of a wall: open towards the plate, so that a wall goes on over them."""
    board.cut([(middle - wide / 2, -2), (middle + wide / 2, -2), (middle + wide / 2, high), (middle - wide / 2, high)])


def _plate_kit(cfg: SorterConfig) -> Kit:
    """For boards on the electronics plate, as (u, v, w). Their slots and screw holes gather in `kit.plate`, from which frame.py cuts them."""
    kit = Kit(cfg.with_(dry_fit=cfg.joint_fit), plate_face(cfg).location)
    kit.plate = Board("plate", cfg.deck_ply, Plane.XY.offset(-cfg.deck_ply), [(0, 0), (1, 0), (1, 1)])
    return kit


@lru_cache(maxsize=4)
def controller_box(cfg: SorterConfig) -> Kit:
    """Over mainboard, drivers, servo board and converter, with a 24 V fan under its lid. Air comes in through the lid and
    leaves at the top and at the bottom. Every row of terminals or pins has 22 mm or more to the walls."""
    kit = _plate_kit(cfg)
    b = _cover(kit, kit.plate, "controller_box", *BOX, 50, (98, 262), (113.5, 247), {"bottom": (305, 355), "top": (264.75, 324.25)}, (23.5, 14))
    u, v = FAN
    for du, half in ((-15, 8), (-7.5, 14.5), (0, 16), (7.5, 14.5), (15, 8)):
        _vents(b["lid"], [u + du], v - half, v + half)
    _vents(b["lid"], _row(232, 357, 13), 105, 150)
    for wall in (b["top"], b["bottom"]):
        _vents(wall, _row(232, 357, 13), 21, 41)
    for side in (b["left"], b["right"]):
        _vents(side, _row(125, 245, 9), 21, 37)
    for wall, spots in BOX_WAYS.items():  # 24 V, 5 V and USB from below, motors and sensors from above, the host from the left
        for middle in spots:
            _notch(b[wall], middle, 12, WAY)
    for sx, sy in product((-FAN_BOLT, FAN_BOLT), (-FAN_BOLT, FAN_BOLT)):
        kit.bolt((u + sx, v + sy, 50), (0, 0, -1), 20, grip=WALL + 10, through=[b["lid"]])
    for what, mat, s in _fan():
        kit.add(part(Pos(u, v, 50 - WALL - 10) * s, f"fan_4010_24v_{what}", mat))
    return kit


@lru_cache(maxsize=4)
def opi_cover(cfg: SorterConfig) -> Kit:
    """Over an Orange Pi 5, cooled by the draught through it. The openings for its plugs reach down to the plate."""
    kit, (u, v), low = _plate_kit(cfg), HOST, STANDOFF + PCB
    b = _cover(kit, kit.plate, "opi_cover", *OPI_COVER, 33, (v - 32, v + 32), (v - 44.6, v + 44.6),
               {"bottom": (u + 10, u + 32), "top": (u - 30, u + 30)}, (15, 10), (9, TAB))
    _vents(b["lid"], _row(u - 34, u + 36, 9), v - 27, v + 29)
    _vents(b["top"], _row(u - 48, u + 48, 13), 9, 25)
    _vents(b["left"], (13, 21), v - 24, v + 24, "x")
    _notch(b["right"], v, 52, low + 16.5)  # Ethernet and both USB stacks
    _notch(b["bottom"], u - 20, 37, low + 11)  # USB-C, 5 V, and HDMI, with room for the sleeves of both plugs
    _vents(b["bottom"], _row(u + 10, u + 46, 5), 9, 25)
    return kit


@lru_cache(maxsize=4)
def psu_cradle(cfg: SorterConfig) -> Kit:
    """Carries the 0.6 kg of the power supply: a ledge under it between two cheeks, which stop it at either end when the mains plug goes
    in or out. 6 mm birch without glue: the ledge is locked in closed slots of plate and cheeks, and a screw from behind the plate
    holds each cheek. Inlet, plug and lead pass over the cheeks; the zip ties only keep the supply against the plate."""
    kit, t, (u, v) = _plate_kit(cfg), cfg.deck_ply, PSU
    rest, (low, high), half = v - 33.5, CHEEK, 83.5 + CRADLE_PLAY
    ledge = kit.board("psu_cradle_ledge", t, facing_y(rest), [(u - half, 0, 0), (u + half, 0, 0), (u + half, CRADLE, 0), (u - half, CRADLE, 0)])
    kit.join(kit.plate, ledge, (u - half, rest - t / 2, 0), (u + half, rest - t / 2, 0), tabs=[half + d for d in (-60, 0, 60)])
    for name, at in (("left", u - half - t), ("right", u + half)):
        cheek = kit.board(f"psu_cradle_{name}", t, facing_x(at), [(low, 0, 1), (high, 0, 1), (high, CRADLE, 6), (low, CRADLE, 6)])
        kit.join(kit.plate, cheek, (at + t / 2, low, 0), (at + t / 2, high, 0), tabs=[28 - low], screws=[8.5 - low], tab=10)
        kit.join(cheek, ledge, (at + t / 2, rest - t / 2, 0), (at + t / 2, rest - t / 2, CRADLE), tabs=(20,))
    return kit


def on_the_plate(cfg: SorterConfig) -> list[Board]:
    """Everything that is cut in the electronics plate for covers and cradle, whichever electronics are chosen."""
    return [make(cfg).plate for make in (controller_box, opi_cover, psu_cradle)]


@lru_cache(maxsize=4)
def servo_mount(cfg: SorterConfig) -> Kit:
    """The converter of the servos on the +Y side of the chute post, under a cover of its own. In its frame x runs up the post, y towards
    +X and z towards +Y. Two zip ties hold it lengthwise: one passes beside the post and the other in its slot. The
    chute and its cuff come out past it."""
    x, z = SERVO_BUCK
    kit = Kit(cfg.with_(dry_fit=cfg.joint_fit), Plane(origin=(x, cfg.ext / 2 + WALL, z), x_dir=(0, 0, 1), z_dir=(0, 1, 0)).location)
    mount = kit.board("servo_buck_mount", WALL, Plane.XY.offset(-WALL), [(-66, -21.5), (66, -21.5), (66, 21.5), (-66, 21.5)])
    post = cfg.frame_half - x
    for s in (-1, 1):
        mount.drill((s * SERVO_BOLTS, post, 0), 2.75)
        for y in SERVO_TIES:
            mount.cuts.append(outline([(s * 33 + a, y + b) for a, b in ((-1.25, -2.5), (1.25, -2.5), (1.25, 2.5), (-1.25, 2.5))], 0, 0))
        kit.hardware.extend(t_slot_bolt((s * SERVO_BOLTS, post, -WALL - cfg.ext / 2), (0, 0, 1), (1, 0, 0), cfg.ext / 2 + WALL))
    b = _cover(kit, mount, "servo_buck_cover", (-54, 54), (-21.5, 21.5), 28, (-2,), (-13,), dict.fromkeys(("bottom", "top"), (-40.8, 40.8)), (17.5, 7), (10, 6.4))
    _vents(b["lid"], _row(-28, 28, 8), -11.5, 11.5)
    for wall in (b["bottom"], b["top"]):
        _vents(wall, _row(-24, 24, 7), 6, 19)
        wall.cut([(-36, -1), (36, -1), (36, 2.4), (-36, 2.4)])  # the board is wider than the space between them, and lies under both
    for wall in (b["left"], b["right"]):  # 24 V from above, 6 V to both servos below
        _notch(wall, 9.5, 11, 11)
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
    return module(label, [part(at * _pcb(38, 38, None, 204), f"{label}_pcb", "pcb"), part(at * cyl(7, 186, 204), f"{label}_lens", "chip")])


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

    def unit(name, spot, solids):
        return module(name, [part(face * Pos(*spot, 0) * s, f"{name}_{what}", mat) for what, mat, s in solids])

    def mounted(name, spot, solids):
        """A module beside its fasteners: four standoffs and screws, heads on the back of the plate."""
        (u, v), hardware = spot, []
        for sx, sy in product((-1, 1), (-1, 1)):
            x, y = u + sx * M3_BOARDS[name][0], v + sy * M3_BOARDS[name][1]
            hardware.append(part(face * tube(3, 1.6, 0, STANDOFF, x, y), "pcb_standoff", "nylon"))
            hardware += bolted(face.from_local_coords((x, y, -ply)), face.z_dir, 20, grip=ply + STANDOFF + PCB)
        return group(f"{name}_mount", [unit(name, spot, solids), group("fasteners", hardware)])

    nodes = [unit("power_supply", PSU, _power_supply()), unit("usb_hub", HUB, _usb_hub()), unit("buck_24v_5v", BUCK, _buck()),
             unit("power_switch", SWITCH, _power_switch(ply)), group("cameras", [_camera(cfg, name) for name in ("C2", "C3", "C4")])]
    if cfg.electronics == "opi_dual_pico":
        for i, spot in enumerate(PICOS, start=1):
            nodes.append(mounted("skr_pico", spot, _skr_pico()))
            child(nodes[-1], "skr_pico").label = f"skr_pico_{i}"
    else:
        nodes += [mounted("mainboard_5axis", BOARD, _mainboard()),
                  group("tmc2209_drivers", [unit("tmc2209", BOARD, _tmc2209(x)) for x in CARRIERS]),
                  mounted("pca9685", SERVOS, _pca9685())]
    if cfg.electronics == "laptop_5axis":
        nodes.append(_laptop(cfg))
        screws = [s for k in (-1, 1) for s in bolted(face.from_local_coords((PORT[0] + k * PORT_SCREWS[0], PORT[1] + k * PORT_SCREWS[1], -ply - 3)),
                                                     face.z_dir, 16, grip=ply + 3, flush=True)]
        nodes.append(group("usb_panel_port_mount", [unit("usb_panel_port", PORT, _usb_panel_port(ply)), group("fasteners", screws)]))
    elif cfg.electronics == "minipc_5axis":
        nodes.append(unit("mini_pc", HOST, _mini_pc(ply)))
    else:
        nodes.append(mounted("orange_pi_5", HOST, _orange_pi_5()))
    for name, kit in covers(cfg).items():
        solids, screws = kit.units()["structure"]
        bought = {"controller_box": "fan_4010_24v", "servo_buck": "buck_servo_6v"}.get(name)  # what sits in it
        inside = [s for s in solids if bought and s.kind.startswith(bought)]
        nodes.append(group(name, [*(s for s in solids if s not in inside), *([module(bought, inside)] if inside else []), group("fasteners", screws)]))
    out = group("electronics", nodes)
    RigidJoint("mount", out, Location((0, 0, 0)))
    return out
