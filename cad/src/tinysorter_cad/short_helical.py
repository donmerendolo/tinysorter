"""The lift-off stave helix: a cartridge on a cradle with a geared drive and a sub-plate of its own.

The barrel is 280 mm long: eight flat birch staves with straight baffles. A hoop at the rear and a ring at the mouth
hook under their ends, so that no stave can fall inwards. The rear hoop has a cap to take off; the front one is a spur
gear with a round rolling track beside it, driven by a NEMA 17. An idler roller and the shoulder of the pinion carry the
front, two more idlers the rear, and two bearings behind the cap take the thrust. Gravity alone holds the cartridge.
Nothing of it is printed.
Frame: the C2 axis at plate height, with x the way the tube points.
"""

from functools import lru_cache
from dataclasses import dataclass
from math import acos, atan, cos, degrees, pi, radians, sin, sqrt, tan

from build123d import Axis, Cone, Face, Location, Plane, Pos, Vector, extrude

from .channels import channel_center
from .core import MID, MIN, box, cyl, grub_screw, nut, part, screw_length, tube
from .panels import Board, Kit, disc, facing_y, outline
from .params import SorterConfig, polar

T, THIN = 6.0, 3.0
LENGTH = 280.0  # from the outside of the rear hoop to the mouth
LIP = 90.0  # inner radius of the mouth, by which the tube is placed
HOOP = 105.0  # radius of the rear hoop, of the rolling track and of the pitch circle of the gear
HOOP_Z = 185.0  # just above the centre of gravity, so that the driven side carries most of the weight

ROLLER, CONTACT = 25.0, 55.0  # radius, and angle from the lowest line of the hoops
LOW_YOKE, HIGH_YOKE = (9.0, 15.0), (HOOP_Z - 8.5, HOOP_Z - 2.5)  # both faces along the tube
STRINGER, EDGE = 45.0, (106.0, 146.0)  # half the distance between them, and where they meet the yokes
AWAY = HOOP + ROLLER + 0.02  # of the axes of the rollers and of the pinion from that of the tube
# The thrust rollers behind the cap: angle from its lowest line, distance of their arms from the axis, and radius at
# which they roll. Their axles point at the axis: there the rim runs along the circle and does not scrub across it.
THRUST, ARM, THRUST_R = 47.0, 107.0, 87.9

# Involute spur gear of standard proportions, 20 deg. The gear hoop stands 2.5 mm proud of the rolling track beside
# it. Track and pinion shoulder have the radii of the two pitch circles: they roll on each other without slip, carry
# the weight and set the distance of the axes. So the teeth carry nothing but the torque. All the backlash is taken
# from the hoop, whose teeth are cheap and thick, so the printed tooth keeps its full tip.
MODULE, PRESSURE = 2.5, radians(20)
TEETH, PINION = 84, 20  # pitch radii 105 and 25 mm, ratio 4.2
ADDENDUM, DEDENDUM, BACKLASH = MODULE, 1.25 * MODULE, 0.3
FLANK = 6  # straight cuts in each flank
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


def pinion_origin(cfg: SorterConfig) -> Vector:
    """A point on the pinion axis, in the frame of the kit."""
    a = radians(CONTACT)
    return tube_frame(cfg).from_local_coords(Vector(-AWAY * cos(a), -AWAY * sin(a), HIGH_YOKE[0]))


def _square(f: Plane, z: float) -> Plane:
    """Plane square to the tube, `z` along it."""
    return Plane(origin=f.from_local_coords(Vector(0, 0, z)), x_dir=f.x_dir, z_dir=f.z_dir)


# Gear ------------------------------------------------------------------------------

def _half_tooth(teeth: int, r: float, backlash: float) -> float:
    """Half the angle, in degrees, that a tooth takes up at a radius: an involute on either side."""
    pitch = MODULE * teeth / 2
    base = pitch * cos(PRESSURE)

    def involute(radius):
        a = acos(min(1.0, base / radius))
        return tan(a) - a

    return degrees((pi * MODULE / 2 - backlash) / 2 / pitch + involute(pitch) - involute(max(r, base)))


def gear(teeth: int, backlash: float, root_fillet: float) -> Face:
    """Outline of a spur gear with a tooth on the x axis; each flank is `FLANK` straight cuts, and radial below the base circle."""
    pitch = MODULE * teeth / 2
    root, tip = pitch - DEDENDUM, pitch + ADDENDUM
    low = max(root, pitch * cos(PRESSURE))
    radii = [low + (tip - low) * k / FLANK for k in range(FLANK + 1)]
    if low > root:
        radii.insert(0, root)
    points = []
    for k in range(teeth):
        middle = 360 / teeth * k
        for side, order in ((-1, radii), (1, radii[::-1])):
            points += [(*polar(r, middle + side * _half_tooth(teeth, r, backlash)),
                        root_fillet if r == root else 0) for r in order]
    return outline(points)


def contact_ratio() -> float:
    """Pairs of teeth in mesh, on average, at the distance that the rolling track sets."""
    r1, r2 = MODULE * PINION / 2, MODULE * TEETH / 2
    reach = [sqrt((r + ADDENDUM)**2 - (r * cos(PRESSURE))**2) for r in (r1, r2)]
    return (sum(reach) - (r1 + r2) * sin(PRESSURE)) / (pi * MODULE * cos(PRESSURE))


def pinion_tip() -> float:
    """Width of the tip of a printed tooth."""
    r = ROLLER + ADDENDUM
    return 2 * r * sin(radians(_half_tooth(PINION, r, 0)))


def pinion_turn(turn: float) -> float:
    """Angle of a pinion tooth, from the line between the axes, that meshes with a hoop turned by `turn`."""
    at = 180 + CONTACT
    return 180 - (turn - at) * TEETH / PINION - 180 / PINION


def _pinion(kit: Kit, axis: Plane, angle: float) -> None:
    """Printed standing on the end face of its teeth: over them a cone of 45 deg, which starts where the gear hoop ends,
    the shoulder that rolls on the track, hollow above the end of the shaft, and a hub whose nut drops into a slot that is
    open to the top. The hex key for the grub screw goes in through a hole in the shoulder."""
    start = HOOP_Z - HIGH_YOKE[0]  # of the gear hoop, from the motor face
    z0, z1, z2 = start + 0.1, start + T - 0.4, start + 3 * T - 0.1
    root, r = ROLLER - DEDENDUM, ROLLER - 0.02
    zg = 22.3  # the grub screw bears on the last of the 24 mm of shaft
    body = Pos(0, 0, z0) * extrude(gear(PINION, 0, 0.6), amount=z1 - z0)
    body += Pos(0, 0, z1) * Cone(root, r, r - root, align=(MID, MID, MIN)) + cyl(r, z1 + r - root, z2) - tube(r - 3, 12, z2 - T - 2, z2 + 1)
    body -= cyl(2.55, z0 - 1, zg + 5) + box(5.2, 7.8, -2.8, 2.8, zg - 3.4, zg + 5)
    body -= Plane(origin=(2, 0, zg), z_dir=(1, 0, 0)) * cyl(1.6, 0, 25)
    here = axis * Location((0, 0, 0), (0, 0, angle))
    held = nut((7.8, 0, zg), (-1, 0, 0), corner=(0, 0, 1))
    kit.add(part(here * body, "drive_pinion", "print"))
    kit.hardware.extend([part(here * grub_screw((2.5, 0, zg), (1, 0, 0), 8), "m3_grub_8", "steel", ("m3_grub_8",)),
                         part(here * held, "m3_nut", "steel", ("m3_nut",))])


# Cartridge -------------------------------------------------------------------------

SIDES, FACE_IN = 8, 84.0  # of the stave barrel, and the distance of its inner faces from the axis
SIN, COS = sin(pi / SIDES), cos(pi / SIDES)  # between a stave and the corner beside it
HALF = FACE_IN * SIN / COS - 0.05  # of the width of a stave
HOOP_PLAY = 0.28  # between a stave and the flat of the octagonal hole that holds it

# Bayonet of both lock rings: eight teeth that pass over the flats of the barrel and, half a stave further round,
# stand in notches of the staves at its corners. Bolted to the hoop it can neither turn nor slide.
TOOTH, PASS, GAP = 91.5, 94.0, 5.5  # radii of the teeth and of the gaps between them, and half a gap in degrees
NOTCH = sqrt((TOOTH - 0.1)**2 - (FACE_IN + THIN)**2)  # how far from the middle of a stave the notches start
LOCK_Z, REAR_LOCK_Z = (HOOP_Z + T - 0.15, HOOP_Z + 2 * T), (T, T + THIN + 0.15)  # both ends of them along the tube
RING_BOLTS = (96.2, 11.25)  # radius, and angle from the middle of a stave
BACK = 103.0  # radius of the removable cap and its lock ring: only the hoop between them runs on the idlers

# At both ends of the barrel, one edge of a stave is a finger that reaches past the corner, and the next stave is cut
# short to make room. The wood of the rear hoop, or of the ring at the mouth, goes round the end of the finger and lies
# under it, flush with the wall. The fingers are at opposite corners of a stave, and outwards it lies on the hoops:
# so it can neither fall nor tilt inwards, and nothing stands proud in the barrel.
FINGER, SHORT = 42.5, 24.0  # from the middle of a stave to the end of a finger and to the edge that makes room
HOOK_PLAY = 0.1  # under a finger
MOUTH, MOUTH_Z = 100.2, LENGTH - 14.9  # radius of the ring at the mouth, and its rear face: so far back, what drops off the lip misses it

# Straight baffles that meet in a butt joint at the corners. At the wall each starts 1.5 mm behind the end of the one
# before it. A flat board climbs less near the axis than at the wall: along the mitre the next one gains on the last,
# and at the crest it stands 4.6 mm ahead. Less the thickness of a board, that opens a slit of 1.5 mm at most, where the
# thinnest plate has 3.2, so nothing has to close it. A deeper baffle would open it further.
# The ends are 1.3 mm apart all along the mitre: a board goes in with its 3 mm tabs straight outwards, and on the way
# its end comes 1.2 mm closer to the one before it. As the boards lean, that takes a little less than half the corner angle.
FIN, FINS, STEP = 23.0, 13, 1.5  # depth of a baffle, their number (a turn takes eight), and the step down at the wall
MITRE = (0.36, SIN / COS - 0.037)  # room at the wall beside the thickness of a slanted board, and the slope of the ends
REACH = (17.0, 0.5)  # deeper than this one board lies wholly over the other, so there the ends reach further at the crest


@dataclass(frozen=True)
class Baffles:
    """Middle of the boards, along the tube: the first at its start, and how far each climbs at the wall."""
    first: float
    climb: float

    @property
    def gain(self) -> float:
        return self.climb - STEP

    @property
    def lean(self) -> float:
        return atan(self.climb / 2 / HALF)

    def middle(self, j: int) -> float:
        return self.first + self.climb / 2 + j * self.gain

    def step(self, depth: float) -> float:
        """Along the tube, from the end of one board down to the start of the next, at a depth below the wall."""
        return STEP - 2 * SIN / COS * tan(self.lean) * depth


def baffles() -> Baffles:
    first = THIN / 2
    return Baffles(first, (LENGTH - 1.5 - first + (FINS - 1) * STEP) / FINS)  # the last one pushes right to the mouth


def bayonet(radius: float) -> Face:
    gaps = [outline([polar(r, 270 + 360 / SIDES * k + a) for r, a in (
        (TOOTH - 5, -GAP), (PASS, -GAP), (PASS / cos(radians(GAP / 2)), -GAP / 2), (PASS, 0), (PASS / cos(radians(GAP / 2)), GAP / 2),
        (PASS, GAP), (TOOTH - 5, GAP))], 0, 0) for k in range(SIDES)]
    return disc(radius).cut(disc(TOOTH), *gaps).face()


def hooked(side: int) -> Face:
    """Hole that slides over the ends of the staves, with a hook under every finger; `side` is the edge that has them."""
    wall, out, gap = FACE_IN + HOOP_PLAY, FACE_IN + THIN + HOOP_PLAY, 0.15
    low = FACE_IN - HOOK_PLAY
    one = [(-SHORT - gap, wall, 0), (-SHORT - gap, out, 0.3), (FINGER + gap, out, 0.3), (FINGER + gap, low, 0.3), (wall / cos(pi / 4) - low, low, 0.5)]
    points = []
    for k in range(SIDES):
        c, s = cos(2 * pi / SIDES * k), sin(2 * pi / SIDES * k)
        points += [(y * c - x * s, side * (y * s + x * c), r) for x, y, r in one]
    return outline(points)


def _barrel(kit: Kit, f: Plane) -> None:
    """Eight flat birch staves whose inner corners touch, in the octagonal hole of the gear hoop and hooked into a ring at
    either end. A lock ring at each hoop keeps them from sliding: in front it is half of the rolling track as well, and
    at the rear it stays when the cap comes off. The staves are threaded through the rings one by one, then the rear hoop
    and the ring at the mouth go on from both ends."""
    reach = (FACE_IN + THIN + HOOP_PLAY) / COS
    bore = outline([polar(reach, 360 / SIDES * (k + 0.5)) for k in range(SIDES)], 1.0, 1.0)

    def bolt(k, z, way, *through):
        spot = f.from_local_coords(Vector(*polar(RING_BOLTS[0], 270 - 360 / SIDES * k + RING_BOLTS[1]), z))
        grip = sum(b.t for b in through)
        flush = way > 0  # those behind, under the cap and the thrust rollers. Nothing rolls over the face of the track
        kit.bolt(spot, f.z_dir * way, screw_length(grip, washers=1 if flush else 2), grip=grip, through=through, flush=flush)

    hoop = kit.board("cartridge_gear_hoop", T, _square(f, HOOP_Z), gear(TEETH, BACKLASH, 0.9).cut(bore))
    flange = kit.board("cartridge_flange", T, _square(f, HOOP_Z + T), bayonet(HOOP))
    track = kit.board("cartridge_track", T, _square(f, HOOP_Z + 2 * T), disc(HOOP).cut(bore))
    cap = kit.board("cartridge_back_cap", THIN, _square(f, -THIN), disc(BACK))
    rear = kit.board("cartridge_rear_hoop", T, _square(f, 0), disc(HOOP).cut(hooked(-1)))
    ring = kit.board("cartridge_rear_lock", THIN, _square(f, T), bayonet(BACK))
    for k in range(0, SIDES, 2):
        bolt(k, HOOP_Z + 3 * T, -1, track, flange, hoop)
        bolt(k, -THIN, 1, cap, rear, ring)
        bolt(k + 1, 0, 1, rear, ring)
    mouth = kit.board("cartridge_mouth_ring", T, _square(f, MOUTH_Z), disc(MOUTH).cut(hooked(1)))
    staves, ends = [], [(-FINGER, 0), (SHORT, 0), (SHORT, T + 0.1), (HALF, T + 0.1), (HALF, MOUTH_Z + 0.1), (FINGER, MOUTH_Z + 0.1),
                        (FINGER, LENGTH), (-SHORT, LENGTH), (-SHORT, MOUTH_Z - 0.1), (-HALF, MOUTH_Z - 0.1), (-HALF, T - 0.1), (-FINGER, T - 0.1)]
    for k in range(SIDES):  # a left-handed helix climbs as the angle falls
        out = Vector(*polar(1, 270 - 360 / SIDES * k), 0)
        side = Vector(0, 0, 1).cross(out)
        plane = Plane(f * Plane(origin=out * FACE_IN, x_dir=side, z_dir=out).location)
        stave = kit.board("cartridge_stave", THIN, plane, outline(ends, 0.3, 0.3))
        for x in (-1, 1):
            stave.cuts += [outline([(x * NOTCH, low), (x * (HALF + 5), low), (x * (HALF + 5), high), (x * NOTCH, high)], 0, 0)
                           for low, high in (LOCK_Z, REAR_LOCK_Z)]
        staves.append((stave, out, side))
        if k % 2:  # the last baffle is on an even one
            foot = [f.from_local_coords(out * (FACE_IN + THIN) + side * x + Vector(0, 0, MOUTH_Z + T / 2)) for x in (-SHORT, SHORT)]
            kit.join(stave, mouth, *foot, screws=(SHORT,), flush=True)
    _baffles(kit, f, staves)


def _baffles(kit: Kit, f: Plane, staves: list) -> None:
    """The baffles stand on the staves, with tabs in slanted slots, and go in one by one from the inside."""
    s = baffles()
    c, n = cos(s.lean), sin(s.lean)
    foot, room = HALF / c, THIN / 2 * n + MITRE[0]  # the last: from the middle of its end to the corner between two staves
    end = [((HALF - room - d * MITRE[1] + more) / c, d, r) for d, more, r in ((0, 0, 0), (REACH[0], 0, 0), (FIN, REACH[1], 0.5))]
    start = [(-x, y, r) for x, y, r in end[::-1]]
    square = -foot + THIN / 2 * n / c + 0.2
    on_the_cap = [(square, FIN, 1.0), (square, 0, 0)]
    for j in range(FINS):
        stave, out, side = staves[j % SIDES]
        along = side * -c + Vector(0, 0, n)
        up = along.cross(out * -1)
        middle = out * FACE_IN + Vector(0, 0, s.middle(j))
        plane = Plane(f * Plane(origin=middle - up * (THIN / 2), x_dir=along, z_dir=up).location)
        fin = kit.board("cartridge_baffle", THIN, plane, [*(start if j else on_the_cap), *end])

        def height(x):  # along the tube, of a place on the foot
            return s.middle(j) + x * n

        def tab(sign):  # its distance from the end of the foot, with 3 mm of wood between its slot and a notch
            return next(d for d in (12, 16, 20) if (foot - d + 6.2) * c + 1.7 * n < NOTCH - 3
                        or not LOCK_Z[0] - 7.5 < height(sign * (foot - d)) < LOCK_Z[1] + 7.5)

        head = next(x for x in (0, -12, 12, -6, 6) if not HOOP_Z - 4.5 < height(x) < HOOP_Z + 3 * T + 4)  # of the screw, over a washer
        tabs, screw, wide = (*([tab(-1)] if j else []), -tab(1)), foot + head, 12
        if j == FINS - 1:  # it ends at the mouth: one long tab, 10 mm away from the rim of the stave, and the screw behind the ring
            tabs, screw, wide = (foot - 7,), foot - 25, 21
        kit.join(stave, fin, fin.world(-foot, 0), fin.world(foot, 0), tabs=tabs, screws=(screw,), tab=wide)


def helix() -> tuple[float, float, float, float]:
    """Where the helix starts, as angle and height, its rise per turn, and the radius free of everything else: it goes
    through the ends of the baffles."""
    s = baffles()
    return 270 + 180 / SIDES, s.first + STEP, SIDES * s.gain, FACE_IN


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
SUBPLATE_BOLTS = tuple((x, y) for x in (-150.0, -20.0) for y in (-205.0, -75.0))
SPARE = 1.6  # radius of the spare holes for M3, in patterns 20 mm apart, for whatever is added later
SUBPLATE_SPARE = ((-130.0, -195.0), (-110.0, -195.0), (-130.0, -175.0), (-60.0, -75.0), (-40.0, -75.0))
SUBPLATE = ((-172, -220), (4, -220), (4, -62), (-80, -62), (-94, -48), (-172, -48))


def _subplate(kit: Kit) -> Board:
    """Loose plate under the cradle: four M5 bolts free the whole bulk feeder."""
    def here(x, y):
        return (kit.place.inverse() * Pos(x, y, 0)).position

    t = kit.cfg.deck_ply
    plate = kit.board("feeder_subplate", t, Plane.XY, [(p.X, p.Y, 6) for p in (here(*q) for q in SUBPLATE)])
    for x, y in SUBPLATE_BOLTS:
        p, grip = here(x, y), t + kit.plate.t
        kit.bolt((p.X, p.Y, t), (0, 0, -1), screw_length(grip, 5, 2), 5, grip=grip, through=(plate,))
        kit.plate_holes.append((p.X, p.Y, 2.6))
    plate.cuts += [disc(SPARE, p.X, p.Y) for p in (here(*q) for q in SUBPLATE_SPARE)]
    return plate


# Cradle ----------------------------------------------------------------------------

def _cradle(kit: Kit, f: Plane, turn: float, foot: Board) -> None:
    """Two yokes and two stringers on the sub-plate `foot`, three idlers, two thrust rollers and the pinion."""
    def below(z, d):  # x and z in the kit, d under the axis of the tube
        p = f.from_local_coords(Vector(-d, 0, z))
        return p.X, p.Z

    a = radians(CONTACT)
    rx, ry = -AWAY * cos(a), AWAY * sin(a)
    yokes = []
    for name, (z, _), deep in (("yoke_low", LOW_YOKE, 156), ("yoke_high", HIGH_YOKE, 152)):
        yokes.append(kit.board(name, T, _square(f, z), [
            (-deep, -92), (-deep, 92), (-102, 133), (-48, 133), (-48, -133), (-102, -133)]))
        yokes[-1].cuts.append(disc(103.5))
    low, high = yokes
    high.cuts += [disc(SPARE, -128, y) for y in (-70, -20, 0, 20, 70)]
    for yoke, z, way in ((low, LOW_YOKE[0], -1), (high, HIGH_YOKE[1], 1)):
        for s in (-1, 1):
            if yoke is high and s < 0:  # driven, on the side away from C3 and C4
                spot = f.from_local_coords(Vector(rx, s * ry, HIGH_YOKE[0] - 1))
                turned = f.from_local_coords(Vector(*polar(1, 180 + CONTACT), 0)) - f.origin
                _pinion(kit, kit.motor("roller_nema17", high, spot, turned), pinion_turn(turn))
                continue

            def at(offset):
                return f.from_local_coords(Vector(rx, s * ry, z + way * offset))

            # The front one reaches past the gear hoop to the middle of the track, and stays 2.5 mm off the teeth: lifted
            # straight up, the cartridge also moves forwards, and they must not catch on the tyre
            outward, front = f.z_dir * way, way > 0
            start = kit.axle(yoke, at(0), outward, *((1, 3) if front else ()))
            tyre = start - 0.1 if front else start
            core = kit.board("roller_core_ply", T, Plane(origin=at(tyre + (1 if front else 7)), x_dir=f.x_dir, z_dir=f.z_dir), disc(21))
            core.drill(at(0), 11)
            kit.add(part(Plane(origin=at(tyre), z_dir=outward) * tube(ROLLER, 21, 0, 8), "friction_tire", "rubber"))

    for s in (-1, 1):
        y, (d0, d1) = s * STRINGER, EDGE
        ends = [below(z, d) for z, d in ((LOW_YOKE[1], d0), (LOW_YOKE[1], d1), (HIGH_YOKE[0], d1), (HIGH_YOKE[0], d0))]
        heel, toe = below(LOW_YOKE[1], 158)[0], ends[2][0] - 6
        stringer = kit.board("stringer", T, facing_y(y + T / 2), [ends[0], ends[1], (heel, ends[1][1]), (heel, foot.t), (toe, foot.t), ends[2], ends[3]])
        stringer.cuts += [disc(SPARE, *below(z, 122)) for z in (50, 70, 120, 140)]
        for d in (122, 160):  # cables of the motor and the cameras
            stringer.zip_tie(*below(95, d))
        for yoke, (p, q) in ((low, ends[:2]), (high, ends[:1:-1])):
            kit.join(yoke, stringer, (p[0], y, p[1]), (q[0], y, q[1]), tabs=(9,), screws=(27,))
        kit.join(foot, stringer, (heel, y, foot.t), (toe, y, foot.t), tabs=(10, -10), screws=(25, -25), flush=True)

    # Two arms behind the low yoke, square to the line from the axis, each with a 608 whose rim touches the cap 88 mm
    # from the axis: no more than 8 % between the speeds of its two edges. Together they take the thrust on both sides of
    # the load. On the stringers the axles would be level, and the rollers would be dragged sideways here. Lifted straight up, the
    # cartridge moves away from them.
    for s in (-1, 1):
        t = radians(THRUST)
        out, down = Vector(-cos(t), s * sin(t), 0), Vector(-sin(t), -s * cos(t), 0)
        along = Vector(0, 0, 1)
        normal = down.cross(along)  # inwards or outwards, by the side
        plane = Plane(f * Plane(origin=out * (ARM if normal.dot(out) > 0 else ARM + T), x_dir=down, z_dir=normal).location)
        z, end = LOW_YOKE[0], -THIN - 11.02
        arm = kit.board("thrust_arm", T, plane, [(5, z), (41, z), (41, -8), (14, end - 11), (-10, end - 11), (-10, -5), (5, -5)])
        kit.axle(arm, f.from_local_coords(out * ARM + Vector(0, 0, end)), f.from_local_coords(out * -1) - f.origin, 2)
        kit.join(low, arm, arm.world(5, z), arm.world(41, z), tabs=(9,), screws=(27,))


@lru_cache(maxsize=16)
def short_helical(cfg: SorterConfig, turn: float = 0.0) -> Kit:
    """The whole feeder, with the cartridge turned by `turn` deg and the pinion with it."""
    kit, f = Kit(cfg, place(cfg)), tube_frame(cfg)
    kit.unit = "feeder_subplate"
    foot = _subplate(kit)
    kit.unit = "roller_cradle"
    _cradle(kit, f, turn, foot)
    kit.unit = "helical_cartridge"
    _barrel(kit, Plane(f.location * Location((0, 0, 0), (0, 0, turn))))
    return kit
