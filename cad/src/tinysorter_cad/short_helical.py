"""The three short lift-off helical cartridges, on one cradle with a geared drive and a sub-plate of its own.

Every barrel is 280 mm long and turns in the same frame: a hoop at the closed end, a geared birch hoop with a
thrust flange, three idler rollers and one pinion on the shaft of a NEMA 17. Gravity alone holds the cartridge.
The two stave barrels are eight flat birch staves with straight baffles: `short_stave_fixed` has a closed end that
the staves are tabbed into, `short_stave_removable` a second hoop with a cap to take off. `short_rolled_helical` is
a rolled clear sheet on three combs with split-ring flights. Nothing of any cartridge is printed.
Frame: the C2 axis at plate height, with x the way the tube points.
"""

from dataclasses import dataclass
from functools import lru_cache
from math import acos, atan, cos, degrees, pi, radians, sin, sqrt, tan

from build123d import (
    Axis, Cone, Face, Helix, Location, Plane, Pos, Rectangle, SweepFrame, Vector, extrude, sweep,
)

from .channels import channel_center
from .core import MID, MIN, box, cap_screw, cyl, grub_screw, nut, part, polygon, screw_length, tube
from .panels import Board, Kit, disc, facing_y, outline
from .params import SorterConfig, polar

T, THIN = 6.0, 3.0
LENGTH = 280.0  # from the outside of the closed end to the mouth
LIP = 90.0  # inner radius of the mouth, by which the tube is placed
HOOP, FLANGE, ENVELOPE = 105.0, 113.0, 94.3  # radii: both hoops, the thrust flange, everything else that turns
HOOP_Z = 185.0  # just above the centre of gravity, so that the driven side carries most of the weight
EAR_OUT = 101.0  # radius to which the lugs under the hoops reach

ROLLER, CONTACT = 25.0, 55.0  # radius, and angle from the lowest line of the hoops
LOW_YOKE, HIGH_YOKE = (9.0, 15.0), (HOOP_Z - 8.5, HOOP_Z - 2.5)  # both faces along the tube
STRINGER, EDGE = 45.0, (106.0, 146.0)  # half the distance between them, and where they meet the yokes

# Gear on the hoop. Its teeth lie wholly inside the pitch circle, which is the round rim of the hoop, and those of
# the pinion wholly outside theirs. So the idlers run on the tips of the hoop, and the plain shoulder of the
# pinion rolls on them without slip: it carries the weight and sets the distance of the axes, not the teeth.
MODULE, PRESSURE = 2.5, radians(14.5)
TEETH, PINION = 84, 20  # pitch radii 105 and 25 mm, ratio 4.2
ADDENDUM, DEDENDUM, BACKLASH = 3.2, 3.6, 0.3
PINION_UP = (cos(radians(28)), 0.0, sin(radians(28)))  # on the print bed: along the tube


def tube_frame(cfg: SorterConfig) -> Plane:
    """In the frame of the kit: tube axis as local z from the closed end, local x pointing up."""
    a = radians(cfg.tube_tilt)
    axis, up = Vector(cos(a), 0, sin(a)), Vector(-sin(a), 0, cos(a))
    lip = Vector(-cfg.tube_exit_radius, 0, cfg.tube_exit_above_plate)
    return Plane(origin=lip + up * LIP - axis * LENGTH, x_dir=up, z_dir=axis)


def place(cfg: SorterConfig) -> Location:
    c2 = channel_center(cfg, "C2")
    return Location((c2.X, c2.Y, 0), (0, 0, cfg.tube_heading))


def _square(f: Plane, z: float) -> Plane:
    """Plane square to the tube, `z` along it."""
    return Plane(origin=f.from_local_coords(Vector(0, 0, z)), x_dir=f.x_dir, z_dir=f.z_dir)


# Gear ------------------------------------------------------------------------------

def _half_tooth(teeth: int, r: float) -> float:
    """Half the angle, in degrees, that a tooth takes up at a radius: an involute on either side."""
    pitch = MODULE * teeth / 2
    base = pitch * cos(PRESSURE)

    def involute(radius):
        a = acos(min(1.0, base / radius))
        return tan(a) - a

    return degrees((pi * MODULE / 2 - BACKLASH / 2) / 2 / pitch + involute(pitch) - involute(max(r, base)))


def gear(teeth: int, root: float, tip: float, root_fillet: float, steps: int) -> Face:
    """Outline of a spur gear with a tooth on the x axis; each flank is `steps` straight cuts."""
    points, radii = [], [root + (tip - root) * k / steps for k in range(steps + 1)]
    for k in range(teeth):
        middle = 360 / teeth * k
        for side, order in ((-1, radii), (1, radii[::-1])):
            points += [(*polar(r, middle + side * _half_tooth(teeth, r)),
                        root_fillet if r == root else 0) for r in order]
    return outline(points)


def hoop_gear() -> Face:
    return gear(TEETH, HOOP - DEDENDUM, HOOP, 0.9, 2)


def pinion_turn(turn: float) -> float:
    """Angle of a pinion tooth, from the line between the axes, that meshes with a hoop turned by `turn`."""
    at = 180 + CONTACT
    return 180 - (turn - at) * TEETH / PINION - 180 / PINION


def _pinion(kit: Kit, axis: Plane, angle: float) -> None:
    """Printed standing on the end face of its teeth; every step above is smaller. Teeth, shoulder, and a hub in
    front of the thrust flange whose nut drops into a slot that is open to the top."""
    z0, z1, z2, z3 = T + 0.48, T + 5.48, T + 8.48, T + 16.4  # from the motor face
    root, r = ROLLER - 0.4, ROLLER - 0.02
    body = Pos(0, 0, z0) * extrude(gear(PINION, root, ROLLER + ADDENDUM, 0.3, 4), amount=z1 - z0)
    body += Pos(0, 0, z1) * Cone(root, r, r - root, align=(MID, MID, MIN)) + cyl(r, z1 + r - root, z2) + cyl(12, z2 - 1, z3)
    zg = z2 + 4
    body -= cyl(2.55, z0 - 1, z3 + 1) + box(5.2, 7.8, -2.8, 2.8, zg - 3.4, z3 + 1)
    body -= Plane(origin=(2, 0, zg), z_dir=(1, 0, 0)) * cyl(1.6, 0, 12)
    here = axis * Location((0, 0, 0), (0, 0, angle))
    held = nut((7.8, 0, zg), (-1, 0, 0), corner=(0, 0, 1))
    kit.add(part(here * body, "drive_pinion", "print"))
    kit.hardware.extend([part(here * grub_screw((2.5, 0, zg), (1, 0, 0), 8), "m3_grub_8", "steel", ("m3_grub_8",)),
                         part(here * held, "m3_nut", "steel", ("m3_nut",))])


# Cartridges ------------------------------------------------------------------------

def _hoops(kit: Kit, f: Plane, bore: Face) -> tuple[Board, Board, Board]:
    """Closed cap, geared hoop and thrust flange of the rolled barrel; `bore` is the hole for it."""
    end = kit.board("cartridge_end", T, _square(f, 0), disc(HOOP))
    hoop = kit.board("cartridge_gear_hoop", T, _square(f, HOOP_Z), hoop_gear().cut(bore))
    flange = kit.board("cartridge_flange", THIN, _square(f, HOOP_Z + T), disc(FLANGE).cut(bore))
    return end, hoop, flange


SIDES, FACE_IN = 8, 84.0  # of the stave barrel, and the distance of its inner faces from the axis
SIN, COS = sin(pi / SIDES), cos(pi / SIDES)  # between a stave and the corner beside it
HALF = FACE_IN * SIN / COS - 0.05  # of the width of a stave
SCREWED = (1, 3, 5, 7)  # staves with a screw through the closed end, counted in the order of the baffles

# Bayonet of the thrust flange: eight teeth that pass over the flats of the barrel and, half a stave further round,
# stand in notches of the staves at its corners. Bolted to the hoop it can neither turn nor slide.
TOOTH, PASS, GAP = 91.5, 94.0, 5.5  # radii of the teeth and of the gaps between them, and half a gap in degrees
NOTCH = sqrt((TOOTH - 0.1)**2 - (FACE_IN + THIN)**2)  # how far from the middle of a stave the notches start
LOCK_Z, REAR_LOCK_Z = (HOOP_Z + T - 0.15, HOOP_Z + T + THIN), (T, T + THIN + 0.15)  # both ends of them along the tube
RING_BOLTS = (96.2, 11.25)  # radius, and angle from the middle of a stave
BACK = 103.0  # radius of the removable cap and its lock ring: only the hoop between them runs on the idlers

# Straight baffles in the manner of shingles: each ends on top of the start of the next, on the side of the mouth,
# so that a piece on its way out only ever steps down. A flat board climbs less near the axis than at the wall, and so
# the step is smallest at the crest. It is set there, and is several times as high at the wall. A riser closes the
# wedge that this leaves under a lap, but for a slit at the crest of 2 mm: the thinnest plate has 3.2.
FIN, FINS = 24.0, 13  # depth of a baffle, and their number: a turn takes eight
LAP, LAP_STEP = 2.8, 3.4  # past the corner; and from face to face at the crest, square to the boards


@dataclass(frozen=True)
class Shingles:
    """Middle of the boards, along the tube: the first at its start, and how far each climbs at the wall, falls
    back at a corner and gets on in all."""
    first: float
    climb: float
    step: float

    @property
    def gain(self) -> float:
        return self.climb - self.step

    @property
    def lean(self) -> float:
        return atan(self.climb / 2 / HALF)

    def middle(self, j: int) -> float:
        return self.first + self.climb / 2 + j * self.gain


def stave_floor(cfg: SorterConfig) -> float:
    """Inside of the closed end."""
    return T if cfg.feeder == "short_stave_fixed" else 0.0


def shingles(cfg: SorterConfig) -> Shingles:
    first, laps, lean = stave_floor(cfg) + THIN / 2, FINS - 1, 0.4
    for _ in range(20):
        crest = LAP_STEP / cos(lean)
        slope = (LENGTH - 7 - first + laps * crest) / (2 * HALF * FINS - 2 * SIN * FIN / COS * laps)
        lean = atan(slope)
    return Shingles(first, 2 * HALF * slope, crest + 2 * SIN * FIN / COS * slope)


def bayonet(radius: float = FLANGE) -> Face:
    gaps = [outline([polar(r, 270 + 360 / SIDES * k + a) for r, a in (
        (TOOTH - 5, -GAP), (PASS, -GAP), (PASS / cos(radians(GAP / 2)), -GAP / 2), (PASS, 0), (PASS / cos(radians(GAP / 2)), GAP / 2),
        (PASS, GAP), (TOOTH - 5, GAP))], 0, 0) for k in range(SIDES)]
    return disc(radius).cut(disc(TOOTH), *gaps).face()


def _barrel(kit: Kit, f: Plane) -> None:
    """Eight flat birch staves whose inner corners touch, in the octagonal bore of the geared hoop. The flange locks
    them along the tube. At the closed end they are tabbed into a cap, or locked in a second hoop with a cap to take off."""
    fixed, floor = kit.cfg.feeder == "short_stave_fixed", stave_floor(kit.cfg)
    reach = (FACE_IN + THIN + 0.15) / COS
    bore = outline([polar(reach, 360 / SIDES * (k + 0.5)) for k in range(SIDES)], 1.0, 1.0)

    def bolt(k, z, way, length, *through, flush=False):
        spot = f.from_local_coords(Vector(*polar(RING_BOLTS[0], 270 - 360 / SIDES * k + RING_BOLTS[1]), z))
        kit.bolt(spot, f.z_dir * way, length, grip=sum(b.t for b in through), through=through, flush=flush)

    hoop = kit.board("cartridge_gear_hoop", T, _square(f, HOOP_Z), hoop_gear().cut(bore))
    flange = kit.board("cartridge_flange", THIN, _square(f, HOOP_Z + T), bayonet())
    for k in range(0, SIDES, 2):
        bolt(k, HOOP_Z + T + THIN, -1, 12, flange, hoop)
    locks = [LOCK_Z] if fixed else [LOCK_Z, REAR_LOCK_Z]
    if fixed:
        end = kit.board("cartridge_end", T, _square(f, 0), disc(HOOP))
    else:  # the lock ring stays on the hoop when the cap comes off
        cap = kit.board("cartridge_back_cap", THIN, _square(f, -THIN), disc(BACK))
        rear = kit.board("cartridge_rear_hoop", T, _square(f, 0), disc(HOOP).cut(bore))
        ring = kit.board("cartridge_rear_lock", THIN, _square(f, T), bayonet(BACK))
        for k in range(SIDES):
            if k % 2:
                bolt(k, 0, 1, 12, rear, ring, flush=True)
            else:
                bolt(k, -THIN, 1, 16, cap, rear, ring, flush=True)
    staves = []
    for k in range(SIDES):  # a left-handed helix climbs as the angle falls
        angle = 270 - 360 / SIDES * k
        out = Vector(*polar(1, angle), 0)
        side = Vector(0, 0, 1).cross(out)
        plane = Plane(f * Plane(origin=out * FACE_IN, x_dir=side, z_dir=out).location)
        stave = kit.board("cartridge_stave", THIN, plane, [(-HALF, floor, 0), (HALF, floor, 0), (HALF, LENGTH, 0.8), (-HALF, LENGTH, 0.8)])
        for x in (-1, 1):
            stave.cuts += [outline([(x * NOTCH, low), (x * (HALF + 5), low), (x * (HALF + 5), high), (x * NOTCH, high)], 0, 0) for low, high in locks]
        if fixed:
            kit.join(end, stave, stave.world(-HALF, T), stave.world(HALF, T), tabs=(15, -15), tab=12,
                     screws=(HALF,) if k in SCREWED else (), flush=True)
        staves.append((stave, out, side))
    _shingle(kit, f, staves)


def _shingle(kit: Kit, f: Plane, staves: list) -> None:
    """The baffles stand on the staves, with tabs in slanted slots, and go in one by one from the inside. Under each
    lap a loose riser stands in the corner: the two boards draw together towards the axis and cannot lose it."""
    s = shingles(kit.cfg)
    c, n = cos(s.lean), sin(s.lean)
    slope, foot, room = n / c, HALF / c, THIN / 2 * n + 0.15  # the last: from a slanted board to an upright wall
    nib = (LAP / COS + room) / (1 + SIN / COS)
    end = [((HALF - room) / c, 0, 0), ((HALF - room + nib) / c, nib, 0), ((HALF + LAP / COS - FIN * SIN / COS) / c, FIN, 1.0)]
    start = [(-x, y, r) for x, y, r in end[::-1]]
    on_the_end = [(-foot + THIN / 2 * slope + 0.2, FIN, 1.0), (-foot + THIN / 2 * slope + 0.2, 0, 0)]  # square, and flat on the floor
    for j in range(FINS):
        stave, out, side = staves[j % SIDES]
        along = side * -c + Vector(0, 0, n)
        up = along.cross(out * -1)
        middle = out * FACE_IN + Vector(0, 0, s.middle(j))
        plane = Plane(f * Plane(origin=middle - up * (THIN / 2), x_dir=along, z_dir=up).location)
        fin = kit.board("cartridge_baffle", THIN, plane, [*(start if j else on_the_end), *end])

        def height(x):  # along the tube, of a place on the foot
            return s.middle(j) + x * n

        def tab(sign):  # its distance from the end of the foot, with 3 mm of wood between its slot and a notch
            return next(d for d in (12, 16, 20) if (foot - d + 6.2) * c + 1.7 * n < NOTCH - 3
                        or not LOCK_Z[0] - 7.5 < height(sign * (foot - d)) < LOCK_Z[1] + 7.5)

        head = next(x for x in (-12, 0, 12) if not HOOP_Z - 3.2 < height(x) < LOCK_Z[1] + 3.2)
        kit.join(stave, fin, fin.world(-foot, 0), fin.world(foot, 0), tabs=(*([tab(-1)] if j else []), -tab(1)), screws=(foot + head,), tab=12)
        if j == FINS - 1:
            break
        corner = Vector(*polar(1, 270 - 360 / SIDES * (j + 0.5)), 0)
        across = Vector(0, 0, 1).cross(corner)
        plane = Plane(f * Plane(origin=corner * (FACE_IN / COS) - across * (THIN / 2), x_dir=corner * -1, z_dir=across).location)
        # from the upper face of the next board to the lower face of this one, 0.1 mm off either over the whole thickness
        edge = THIN / 2 / c + THIN / 2 * COS * slope + 0.1
        low, high = s.middle(j + 1) - slope * HALF + edge, s.middle(j) + slope * HALF - edge
        near, far = THIN / 2 * SIN / COS + 0.15, (high - low - 0.5) / (2 * slope * SIN)
        kit.board("baffle_riser", THIN, plane, [
            (near, low + slope * SIN * near, 0), (far, low + slope * SIN * far, 0), (far, high - slope * SIN * far, 0), (near, high - slope * SIN * near, 0)])


BORE, SKIN = 90.0, 1.0  # radius inside the clear sheet, and its thickness
COMBS, COMB_IN = (266.0, 26.0, 146.0), 78.0
FLIGHT_IN, FLIGHT_OUT, HALVED = 63.0, 89.6, 84.0
PITCH, FLIGHTS, FIRST = 87.0, 3, T + 0.6  # of one split ring, their number, and where the first starts: on the cap
LAPPED, SHINGLE = 5.0, 1.3  # deg by which one overlaps the next, and the step between them
SHEET_SCREWS = (45.0, 130.0, 215.0, 250.0)


def helix(cfg: SorterConfig) -> tuple[float, float, float, float]:
    """Where the helix starts, as angle and height, its rise per turn, and the radius free of everything else."""
    if cfg.feeder != "short_rolled_helical":  # through the ends of the baffles
        s = shingles(cfg)
        return 270 + 180 / SIDES, s.first + s.step, SIDES * s.gain, FACE_IN
    return COMBS[0], FIRST, PITCH + SHINGLE, COMB_IN


def flight_start(k: int) -> float:
    return FIRST + k * (PITCH + SHINGLE)


def flat_flight() -> tuple[Face, float, float]:
    """Development of one flight: a split ring whose two edges are as long as the two helices.
    Returns it with its radii."""
    turn = (360 + LAPPED) / 360
    inner, outer = (sqrt((2 * pi * r)**2 + PITCH**2) * turn for r in (FLIGHT_IN, FLIGHT_OUT))
    width = FLIGHT_OUT - FLIGHT_IN
    low = width * inner / (outer - inner)
    high, sweep_deg = low + width, degrees(inner / low)
    if sweep_deg > 359.5:
        raise ValueError("a flight does not develop into one ring")
    n, points = 60, []
    for r, order in ((low, range(n + 1)), (high, range(n, -1, -1))):
        points += [(*polar(r, sweep_deg * i / n), 0) for i in order]
    face = outline(points)
    for k in range(4):  # both ends lie in the comb where two flights overlap
        a = sweep_deg * (LAPPED / 2 + 120 * k) / (360 + LAPPED)
        reach = low + HALVED - FLIGHT_IN - 0.2
        u, v = Vector(*polar(1, a), 0), Vector(*polar(1, a + 90), 0) * 1.75
        corners = u * reach - v, u * (high + 2) - v, u * (high + 2) + v, u * reach + v
        face = max(face.cut(outline([(p.X, p.Y) for p in corners], 0, 0)).faces(), key=lambda f: f.area)
    return face, low, high


def _rolled(kit: Kit, f: Plane) -> None:
    """Three combs with a lug at either hoop, a rolled clear sheet round them and flat rings drawn out in them."""
    end, hoop, flange = _hoops(kit, f, disc(BORE + SKIN + 0.6))
    skin, edge = tube(BORE + SKIN, BORE, T, LENGTH), BORE - 0.05  # the combs are flat, the sheet is not
    lugs, cutters = ((T, T + 18), (HOOP_Z - 18, HOOP_Z)), []
    for i, angle in enumerate(COMBS):
        out = Vector(*polar(1, angle), 0)
        side = Vector(0, 0, 1).cross(out)
        base = f * Plane(origin=side * (-THIN / 2), x_dir=(0, 0, 1), z_dir=side).location
        (a0, a1), (b0, b1) = lugs
        comb = kit.board("cartridge_comb", THIN, Plane(base), [
            (T, COMB_IN), (LENGTH, COMB_IN), (LENGTH, edge), (b1, edge), (b1, EAR_OUT), (b0, EAR_OUT), (b0, edge),
            (a1, edge), (a1, EAR_OUT), (T, EAR_OUT)])
        kit.join(end, comb, comb.world(T, COMB_IN), comb.world(T, EAR_OUT), screws=(18.4,), flush=True)
        kit.join(hoop, comb, comb.world(b1, BORE), comb.world(b1, EAR_OUT), screws=(6.4,), stack=(flange,))
        turned = Location((0, 0, 0), (0, 0, angle))
        for low, high in lugs:
            skin -= turned * box(BORE - 2, BORE + 3, -1.8, 1.8, low - 1.3, high + 1.3)
        cutters.append(turned * box(HALVED - 0.2, BORE + 1, -1.75, 1.75, 0, LENGTH))
        for k in range(FLIGHTS + 1):  # a left-handed helix climbs as the angle falls
            z = flight_start(k) + PITCH * (((COMBS[0] - angle) % 360) + LAPPED / 2) / 360
            low, high = z - 1.2, z + 1.2
            if i == 0:  # the end of one flight and the start of the next
                low, high = low - (SHINGLE if k else 9), high - (SHINGLE if k == FLIGHTS else 0)
            elif k == FLIGHTS:
                continue
            comb.cut([(low, COMB_IN - 2, 0), (high, COMB_IN - 2, 0), (high, HALVED + 0.2, 0.3), (low, HALVED + 0.2, 0.3)])
        if i == 0:
            for z in SHEET_SCREWS:
                comb.cuts += [outline([(z + a, BORE - d) for a, d in (
                    (-1.6, -1), (-1.6, 3), (-2.85, 3), (-2.85, 5.6), (-1.6, 5.6), (-1.6, 7.6), (1.6, 7.6), (1.6, 5.6),
                    (2.85, 5.6), (2.85, 3), (1.6, 3), (1.6, -1))], 0, 0)]
                at = out * (BORE + SKIN) + Vector(0, 0, z)
                skin -= Plane(origin=at, z_dir=-out) * cyl(1.7, -1, 3)
                way = (f.from_local_coords(-out) - f.origin).normalized()
                kit.hardware.extend([cap_screw(f.from_local_coords(at), way, 8),
                                     nut(f.from_local_coords(out * (BORE - 3.1) + Vector(0, 0, z)), way,
                                         corner=comb.plane.z_dir)])
    kit.add(part(f * skin, "clear_sheet", "petg"))

    turns = (360 + LAPPED) / 360
    path = Helix(PITCH, PITCH * turns, (FLIGHT_IN + FLIGHT_OUT) / 2, lefthand=True)
    section = Plane(origin=path @ 0, x_dir=(1, 0, 0), z_dir=path % 0) * Rectangle(FLIGHT_OUT - FLIGHT_IN, 1)
    flight = sweep(section, path=path, frame=SweepFrame.FRENET)
    for k in range(FLIGHTS):
        here = Pos(0, 0, flight_start(k)) * Location((0, 0, 0), (0, 0, COMBS[0] + LAPPED / 2)) * flight
        for cutter in cutters:
            here -= cutter
        kit.add(part(f * max(here.solids(), key=lambda s: s.volume), "flight", "pp"))
        kit.flats.append(("flight", 1.0, "pp", flat_flight()[0]))


def table_sieve() -> Face:
    """Laid on the open mouth while the cartridge stands on a table: four openings of 80 x 80 mm at most."""
    r, bar = 82.0, 2.5
    face = disc(HOOP)
    for k in range(4):
        corner = [(bar, bar), *(polar(r, a) for a in (2.5, *range(10, 90, 10), 87.5))]
        face = face.cut(outline([(*p, 2.0 if i in (0, 1, len(corner) - 1) else 0) for i, p in enumerate(corner)])
                        .rotate(Axis.Z, 90 * k))
    return face.faces()[0]


# Sub-plate ------------------------------------------------------------------------

# From the centre of the chute opening, square to the machine. Any bulk feeder on a 6 mm plate of its own takes the
# same four holes, so the feeder plate is drilled only once.
SUBPLATE_BOLTS = tuple((x, y) for x in (-130.0, 50.0) for y in (-210.0, -80.0))
SUBPLATE = ((-140, -68), (62, -68), (62, -252), (-164, -252), (-164, -120), (-140, -96))


def _subplate(kit: Kit) -> Board:
    """Loose plate under the cradle: four M5 bolts free the whole bulk feeder."""
    def here(x, y):
        return (kit.place.inverse() * Pos(x, y, 0)).position

    t = kit.cfg.deck_ply
    plate = kit.board("feeder_subplate", t, Plane.XY, [(p.X, p.Y, 6) for p in (here(*q) for q in SUBPLATE)])
    for x, y in SUBPLATE_BOLTS:
        p, grip = here(x, y), t + kit.plate.t
        kit.bolt((p.X, p.Y, t), (0, 0, -1), screw_length(grip, 5), 5, grip=grip, through=(plate,))
        kit.plate_holes.append((p.X, p.Y, 2.6))
    return plate


# Cradle ----------------------------------------------------------------------------

def _cradle(kit: Kit, f: Plane, turn: float, foot: Board) -> Board:
    """Two yokes, two stringers on the sub-plate `foot`, three idler rollers and the pinion. Returns the upper yoke."""
    def below(z, d):  # x and z in the kit, d under the axis of the tube
        p = f.from_local_coords(Vector(-d, 0, z))
        return p.X, p.Z

    a, away = radians(CONTACT), HOOP + ROLLER + 0.02
    rx, ry = -away * cos(a), away * sin(a)
    yokes = []
    for name, (z, _), deep in (("yoke_low", LOW_YOKE, 156), ("yoke_high", HIGH_YOKE, 152)):
        yokes.append(kit.board(name, T, _square(f, z), [
            (-deep, -92), (-deep, 92), (-102, 133), (-48, 133), (-48, -133), (-102, -133)]))
        yokes[-1].cuts.append(disc(104.0))
    low, high = yokes
    for yoke, z, way in ((low, LOW_YOKE[0], -1), (high, HIGH_YOKE[1], 1)):
        for s in (-1, 1):
            if yoke is high and s < 0:  # driven, on the side away from C3 and C4
                spot = f.from_local_coords(Vector(rx, s * ry, HIGH_YOKE[0] - 1))
                turned = f.from_local_coords(Vector(*polar(1, 180 + CONTACT), 0)) - f.origin
                _pinion(kit, kit.motor("roller_nema17", high, spot, x_dir=turned, flush=True), pinion_turn(turn))
                continue

            def at(offset):
                return f.from_local_coords(Vector(rx, s * ry, z + way * offset))

            outward = f.z_dir * way
            kit.axle(yoke, at(0), outward)
            core = kit.board("roller_core_ply", T, Plane(origin=at(1.5 if way > 0 else 7.5), x_dir=f.x_dir, z_dir=f.z_dir), disc(21))
            core.drill(at(0), 11)
            # 8 mm wide; the upper one touches the flange with its face
            kit.add(part(Plane(origin=at(0.48), z_dir=outward) * tube(ROLLER, 21, 0, 8), "friction_tire", "rubber"))

    for s in (-1, 1):
        y, (d0, d1) = s * STRINGER, EDGE
        ends = [below(z, d) for z, d in ((LOW_YOKE[1], d0), (LOW_YOKE[1], d1), (HIGH_YOKE[0], d1), (HIGH_YOKE[0], d0))]
        heel, toe = below(LOW_YOKE[1], 158)[0], ends[2][0] - 6
        stringer = kit.board("stringer", T, facing_y(y + T / 2), [ends[0], ends[1], (heel, ends[1][1]), (heel, foot.t), (toe, foot.t), ends[2], ends[3]])
        for yoke, (p, q) in ((low, ends[:2]), (high, ends[:1:-1])):
            kit.join(yoke, stringer, (p[0], y, p[1]), (q[0], y, q[1]), tabs=(9,), screws=(27,))
        kit.join(foot, stringer, (heel, y, foot.t), (toe, y, foot.t), screws=(25, -25), flush=True)
    return high


# Discharge guide ------------------------------------------------------------------

GUIDE_AT, GUIDE_TURN = Vector(-90, -80, 0), radians(26.4)  # a point of its inner face in plan, and its bearing
GUIDE_WALL, GUIDE_FOOT = 3.0, 5.0
GUIDE_UP = (-sin(GUIDE_TURN), cos(GUIDE_TURN), 0.0)  # square to the wall: up on the print bed
GUIDE_BOLTS = ((111.0, -98.0), (130.0, -93.0))  # below the tube axis, and y


def _guide(kit: Kit, f: Plane, yoke: Board) -> None:
    """One upright wall across the mouth, on the side of the exit, that turns pieces towards the loading side.

    Nothing else is needed: the whole lower lip of the mouth lies over C2. The wall is printed flat on its
    outer face, and the foot that is bolted to the upper yoke rises from it, leaning by 23 deg."""
    along = Vector(cos(GUIDE_TURN), sin(GUIDE_TURN), 0)
    face = HIGH_YOKE[1]

    def spot(d, y, z=face):
        return f.from_local_coords(Vector(-d, -y, z))

    def on_wall(d, z=face):  # where the plane of the wall crosses a line under the tube, as (along, height)
        p = spot(d, 0, z)
        return (p.X - GUIDE_AT.X) / along.X, p.Z

    wall = outline([on_wall(104), on_wall(136), (-10, 205), (-6, 232.5), (50, 232.5), (84, 262), (84, 286), (0, 286),
                    on_wall(104, HOOP_Z + 19)])
    plane = Plane(origin=GUIDE_AT, x_dir=along, z_dir=(along.Y, -along.X, 0))
    body = extrude(plane * wall, amount=GUIDE_WALL)

    def meet(d):  # y of the wall at the face of the yoke, and well behind it
        return GUIDE_AT.Y + on_wall(d)[0] * along.Y - 12

    foot = _square(f, face)
    body += extrude(foot * outline([(-104, -meet(104)), (-104, 86), (-137, 80), (-137, -meet(137))]), amount=GUIDE_FOOT)
    body -= extrude(plane.offset(GUIDE_WALL) * Rectangle(500, 900), amount=60)
    # a rib in the corner, square to the edge where wall and foot meet
    (t0, z0), (t1, z1) = on_wall(119), on_wall(123)
    corner = GUIDE_AT + along * t0 + Vector(0, 0, z0)
    edge = (GUIDE_AT + along * t1 + Vector(0, 0, z1) - corner).normalized()
    normal = Vector(*GUIDE_UP)
    ahead = normal.cross(edge).normalized()
    ahead *= 1 if ahead.dot(f.z_dir) > 0 else -1
    lean = f.z_dir.cross(edge).normalized()
    lean *= 1 if lean.dot(normal) > 0 else -1
    rib = polygon([(0, 0), (30, 0), (lean.dot(ahead) * 20, lean.dot(normal) * 20)],
                  Plane(origin=corner, x_dir=ahead, z_dir=ahead.cross(normal)))
    body += extrude(rib, amount=1.5, both=True)
    for d, y in GUIDE_BOLTS:
        at = spot(d, y, face + GUIDE_FOOT)
        body -= Plane(origin=at, z_dir=-f.z_dir) * cyl(1.6, -1, GUIDE_FOOT + 1) + Plane(origin=at, z_dir=f.z_dir) * cyl(3.2, 0, 30)
        kit.bolt(at, -f.z_dir, 16, grip=GUIDE_FOOT + T, through=(yoke,))
    kit.add(part(body, "discharge_guide", "print_flap"))


@lru_cache(maxsize=16)
def short_helical(cfg: SorterConfig, turn: float = 0.0) -> Kit:
    """The whole feeder, with the cartridge turned by `turn` deg and the pinion with it."""
    kit, f = Kit(cfg, place(cfg)), tube_frame(cfg)
    kit.unit = "feeder_subplate"
    foot = _subplate(kit)
    kit.unit = "roller_cradle"
    yoke = _cradle(kit, f, turn, foot)
    kit.unit = "discharge_guide"
    _guide(kit, f, yoke)
    kit.unit = "helical_cartridge"
    barrel = _rolled if cfg.feeder == "short_rolled_helical" else _barrel
    barrel(kit, Plane(f.location * Location((0, 0, 0), (0, 0, turn))))
    return kit
