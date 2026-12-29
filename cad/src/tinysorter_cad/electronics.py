"""Phase-1 electronics: one open birch plate on the -X side of the frame.

It carries the SKR Pico with its four axes, the 24 to 6 V converter of the servos, the master switch behind its guard, a USB-C feedthrough and, with two servos,
a PCA9685. The certified 24 V supply stands whole and unopened in a birch cradle: two end boards, a rail and a bar in front, no ties. All of it
keeps 18 mm from the drum.
Places on the plate are (u, v): along +Y from its -Y edge and up from its lower edge; w is the height over its inner face.
"""

from functools import lru_cache
from itertools import product

from build123d import Axis, Circle, Compound, Face, Location, Plane, Pos, Rectangle, RigidJoint, Solid, extrude

from .channels import channel_center
from .core import TIE, bolted, box, cyl, group, module, part, polygon, prism, rounded, t_slot_bolt, tube
from .panels import AUX, Kit, facing_x, facing_y
from .params import SorterConfig

PLATE = (395.0, 290.0)  # width and height; it starts at the lower edge of the base beam, and is the same for both machines
PSU, PICO, BUCK, SERVOS = (56.0, 135.0), (345.0, 92.0), (350.0, 205.0), (312.0, 205.0)  # middle of every bay
PSU_SIZE = (67.0, 167.0, 35.0)
M3_BOARDS = {"skr_pico": (24.5, 38.0), "pca9685": (9.5, 28.0)}  # half the hole pattern of each board
SWITCH, SWITCH_CUT = (300.0, 38.0), (19.2, 13.0)  # rocker of the KCD1 type
GUARD_BOLT, CLIP_BOLT = 17.0, 37.0  # +-u of the screws of the guard of the switch, and +-v of those of the clip of the converter
USB, USB_HOLE, USB_BOLT = (345.0, 268.0), 12.0, (9.5, 12.0)  # feedthrough of the Neutrik D type: radius of its hole, and its two screws on a diagonal
STANDOFF, PCB = 8.0, 1.6
TIES = [(u, 60.0 + d) for u in (150.0, 205.0, 260.0) for d in (-5, 5)]  # wires along the lower edge, and nothing heavier
SPARE_HOLES = [(u, v) for u in (125.0, 165.0, 205.0, 245.0) for v in (100.0, 150.0, 200.0, 250.0)]  # free M3 holes
SCREWS = [(u, v) for u in (10.0, PLATE[0] - 10.0) for v in (55.0, 225.0)] + [(u, 10.0) for u in (120.0, 275.0)]  # into both posts and the beam


def plate_face(cfg: SorterConfig) -> Plane:
    """The inner face of the plate as (u, v), with w towards the drum."""
    return Plane(origin=(cfg.frame_x[0], -PLATE[0] / 2, cfg.feet), x_dir=(0, 1, 0), z_dir=(1, 0, 0))


def psu_cradle(cfg: SorterConfig) -> Kit:
    return _psu_cradle(cfg.frame_x, cfg.feet, cfg.deck_ply, cfg.dry_fit)


@lru_cache(maxsize=None)
def _psu_cradle(frame_x: tuple, feet: float, t: float, fit: float) -> Kit:
    """Two boards at the ends of the supply, with openings for its inlet and its lead, a rail beside it, opposite to the post, and a bar in front of it. The bar comes off
    with four screws. Frame: (u, v, w)."""
    cfg = SorterConfig(frame_x=frame_x, feet=feet, deck_ply=t, dry_fit=fit)
    kit, (u, v), (wide, high, deep) = Kit(cfg, plate_face(cfg).location), PSU, PSU_SIZE
    a, b, front = u - wide / 2 - 0.5, u + wide / 2 + 0.5, deep + 0.2
    bar = kit.board("psu_cradle_bar", t, Plane.XY.offset(front), [(u - 28, v - high / 2 - t - 2.5), (u + 27, v - high / 2 - t - 2.5), (u + 27, v + high / 2 + t + 2.5), (u - 28, v + high / 2 + t + 2.5)])
    for name, y in (("psu_cradle_top", v + high / 2 + 0.25 + t), ("psu_cradle_bottom", v - high / 2 - 0.25)):
        end = kit.board(name, t, facing_y(y), [(a, 0, 0), (b, 0, 0), (b, front, 0), (a, front, 0)])
        if name.endswith("top"):
            end.cut([(u - 16, 5), (u + 16, 5), (u + 16, 30), (u - 16, 30)])  # an IEC C13 plug passes
        else:
            end.cut([(u - 7.5, 10), (u + 7.5, 10), (u + 7.5, 50, 0), (u - 7.5, 50, 0)])
        kit.join(kit.plate, end, (a, y - t / 2, 0), (b, y - t / 2, 0), tabs=(wide / 2 + 0.5,), screws=(8.5, -8.5))
        kit.join(bar, end, (a, y - t / 2, front), (b, y - t / 2, front), tabs=(wide / 2 + 0.5,) if name.endswith("top") else (), screws=(13, 55))
    rail = kit.board("psu_cradle_rail", t, facing_x(b - 0.25), [(v - 50, 0, 0), (v + 50, 0, 0), (v + 50, 15), (v - 50, 15)])
    kit.join(kit.plate, rail, (b - 0.25 + t / 2, v - 50, 0), (b - 0.25 + t / 2, v + 50, 0), tabs=(12, -12), screws=(32, -32))
    return kit


def plate_sketch(cfg: SorterConfig) -> Face:
    """The same plate for one servo or two: the holes for the PCA9685 are always there."""
    return _plate_sketch(psu_cradle(cfg))


@lru_cache(maxsize=None)
def _plate_sketch(cradle: Kit) -> Face:
    wide, high = PLATE
    edge = [(0, 0), (wide, 0), (wide, high), (0, high)]
    m3 = [(u + sx * M3_BOARDS[k][0], v + sy * M3_BOARDS[k][1]) for k, (u, v) in (("skr_pico", PICO), ("pca9685", SERVOS)) for sx, sy in product((-1, 1), (-1, 1))]
    m3 += [*SPARE_HOLES, *_guard_bolts(), *_clip_bolts(), *_usb_bolts()]
    cuts = [Pos(*p) * Circle(2.75) for p in SCREWS] + [Pos(*p) * Rectangle(*TIE[::-1]) for p in TIES] + [Pos(*p) * Circle(AUX) for p in m3]
    cuts += [Pos(*SWITCH) * Rectangle(*SWITCH_CUT), Pos(*USB) * Circle(USB_HOLE), *cradle.plate.cuts]
    return (rounded(polygon(edge), 4, *edge) - cuts).face()


def _guard_bolts() -> list[tuple[float, float]]:
    return [(SWITCH[0] + s * GUARD_BOLT, SWITCH[1]) for s in (-1, 1)]


def _clip_bolts() -> list[tuple[float, float]]:
    return [(BUCK[0], BUCK[1] + s * CLIP_BOLT) for s in (-1, 1)]


def _usb_bolts() -> list[tuple[float, float]]:
    return [(USB[0] + s * USB_BOLT[0], USB[1] - s * USB_BOLT[1]) for s in (-1, 1)]


@lru_cache(maxsize=1)
def switch_guard() -> Solid:
    """Cap over the live 24 V blades of the switch, with a gable at 45 deg, so that it prints as it stands on the plate, and a notch for the wires below."""
    def house(half, high, long, low=0.0):
        return prism([(-half, low), (half, low), (half, high), (0, high + half), (-half, high)], Plane.YZ, long, both=True)

    body = house(9.75, 17.5, 12.75) + box(-22, 22, -5, 5, 0, 3) - house(7.75, 16.7, 10.75, -1)
    body -= prism([(-4, -1), (4, -1), (4, 4), (0, 8), (-4, 4)], Plane.XZ, 15)
    return part(body - [cyl(1.6, -1, 4, s * GUARD_BOLT) for s in (-1, 1)], "switch_guard", "print")


@lru_cache(maxsize=1)
def buck_clip() -> Solid:
    """Saddle that holds the converter down by both long edges of its board. Printed upside down."""
    body = box(-21.5, 21.5, -33.5, 33.5, 0, 5) + box(-6, 6, -CLIP_BOLT - 5, CLIP_BOLT + 5, 0, 5)
    body -= box(-18.2, 18.2, -31.2, 31.2, -1, PCB) + box(-15.5, 15.5, -31.2, 31.2, 0, 6)
    return part(body - [cyl(1.6, -1, 6, 0, s * CLIP_BOLT) for s in (-1, 1)], "buck_clip", "print")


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


@lru_cache(maxsize=None)
def _usb_panel(ply: float) -> list:
    """USB-C feedthrough in a D-type flange, on the outer face of the plate."""
    flange = box(-13, 13, -15.5, 15.5, -ply - 2, -ply)
    flange -= [cyl(1.6, -ply - 3, 0, s * USB_BOLT[0], -s * USB_BOLT[1]) for s in (-1, 1)]
    return [("flange", "chip", flange - box(-4.6, 4.6, -1.7, 1.7, -ply - 3, 0)), ("body", "chip", cyl(11.8, -ply, 20)), ("port", "steel", box(-4.5, 4.5, -1.6, 1.6, 20, 21))]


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
    at = Pos(c.X, c.Y, c.Z + cfg.feeder_plate_top)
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
    def held(solid, spots, length, grip):
        """A print on the plate, with its screws from outside."""
        x, y = spots[0][0] + spots[1][0], spots[0][1] + spots[1][1]
        return [part(face * Pos(x / 2, y / 2, 0) * solid, solid.kind, "print"),
                *(s for p in spots for s in bolted(face.from_local_coords((*p, -ply)), face.z_dir, length, grip=ply + grip))]

    (boards, joints), = psu_cradle(cfg).units().values()
    guard, *guard_screws = held(switch_guard(), _guard_bolts(), 16, 3)
    clip, *clip_screws = held(buck_clip(), _clip_bolts(), 16, 5)
    usb_screws = [s for p in _usb_bolts() for s in bolted(face.from_local_coords((*p, -ply - 2)), face.z_dir, 12, grip=ply + 2)]
    nodes = [part(extrude(face * plate_sketch(cfg), amount=-ply), "electronics_plate", "ply"), group("plate_screws", screws),
             unit("power_supply", PSU, _power_supply()), group("psu_cradle", [*boards, group("fasteners", joints)]),
             unit("power_switch", SWITCH, _power_switch(ply)), guard, mounted("skr_pico", PICO, _skr_pico()), unit("buck_servo_6v", BUCK, _buck()), clip,
             unit("usb_c_panel", USB, _usb_panel(ply)), group("holder_screws", [*guard_screws, *clip_screws, *usb_screws]),
             *([mounted("pca9685", SERVOS, _pca9685())] if cfg.levels > 2 else []),
             group("cameras", [_camera(cfg, name) for name in ("C3", "C4")])]
    out = group("electronics", nodes)
    RigidJoint("mount", out, Location((0, 0, 0)))
    return out

