"""Every dimension that drives the model, in millimetres and degrees.

World frame: the drum axis is +Z through the origin, the desk is z = 0 and the drop chute stands on the +X side, turned by `chute_angle`
about the drum axis. Everything of the chute is drawn in a frame of its own, in which it points along +X.
Levels count from the top: level 1 is the wide one right under C4, and the last one has no flap.

The hinge of `flap_1` stands just outside the drum. Over it the chute reaches in over the bins of level 1, whose fronts are low; under it nothing does.
The outer wall of the chute is one flat vertical plane from the feeder plate to the lowest ramp: no step. Flap 1 is just as long as fits before it when it
is open, but for a slit that no LEGO passes.

Phase 1: only what sets an envelope, a movement or the way of a piece is here. This module and `layout.py` never import the CAD kernel.

Heights are derived from the bottom up. Between two levels there has to be room for the largest ball that a level takes
to roll off its ramp under the shelf above, so every pitch follows from `ramp_deg`, the front rims and the ball.
The highest point of the machine is the upper rim of the mouth of the helix, about 10 mm over the lamp of C3.
"""

from dataclasses import dataclass, replace
from functools import cached_property
from math import ceil, cos, degrees, hypot, radians, sin, sqrt, tan

BIN_COUNTS = (8, 12, 16)  # 45, 30 and 22.5 deg
FACETS = {8: 2, 12: 1, 16: 1}  # flat pieces of the front wall of a bin
# Height of the walls and of the front rim, by number of levels, top first. The rim is low so that a piece only has to pass over
# that much; behind it LEGO heaps up at its angle of repose
HEIGHTS = {2: ((98.0, 48.0), (85.0, 48.0)), 3: ((92.0, 42.0), (78.0, 42.0), (78.0, 42.0))}

# Azimuth and elevation of the camera, in degrees, for the viewer and every render.
# 90 deg looks from +Y (electronics at right, chute at left), 0 deg from +X (chute side).
# Isometric (52, 22) shows the chute front-left, the electronics at right, C4 over the chute, and the mini helix rising behind.
VIEW_ANGLES = {"Isometric": (52, 22), "Front": (90, 0), "Back": (-90, 0), "Side": (0, 0), "Top": (90, 89.9)}

BEAM = (119.2, 8.0, 7.4)  # a 1 x 15 Technic beam
PANEL = (87.8, 39.8, 7.4)  # and a 5 x 11 frame
FRAME_5X7 = (56.0, 40.0, 7.4)  # and a 5 x 7 one, which fits level 2 any way

# The V2 channels, measured once from the public Sorter V2 assembly and STLs
C3_TO_C4 = 200.5  # between their axes
EXIT = 22.0  # half the angle over which wall and floor of the stator are open at the exit
RIM, STATOR = 102.5, 117.0  # radius of the finned rotor, and of the inside of the wall of the stator: pieces drop between them
LAMP = (178.0, 208.0)  # both ends of the camera ring, over the base of a channel
# Radius of the motors from the axes of their channels, bearing from the exit, and how far their sides are turned from it. Both brackets are redesigns for this
# machine; the stock one is 256 mm long, too big for the printer. It has the motor of every channel outside its stator, 141.4 mm from the axis and at -46.6 deg:
# for C4 that is partly over the mouth of the chute. So C4 keeps that radius, and with it the stock pinion, idler and output gear, but has its
# motor between the channels, under the rim of C3. That of C3 hangs between the columns, within 80 mm of the axis, from its underside down
STOCK_MOTOR = 141.4, -46.6
MOTOR_SPOTS = {"C3": (55.0, 180.0, 0.0), "C4": (STOCK_MOTOR[0], 240.0, 240.0)}
MASTS, MAST_RADIUS, MAST_POST_RADIUS = {"C3": 180.0, "C4": 120.0}, 127.0, 7.0  # bearing, offset from channel centre and radius of each camera mast

# Barrel of the mini helix: length, bore, outside, and the cylinder round the tips of its gear ring
HELIX_LENGTH, HELIX_INNER, HELIX_BODY, HELIX_RING = 215.0, 72.0, 74.0, 81.0
HELIX_RING_Z = (139.2, 147.0)  # where that ring is along the barrel, from the closed end

# Its drive and cradle, also along the barrel: tips of the pinion, 608 rollers, yoke in front with pinion and two rollers, plate behind with the third one
HELIX_PINION, HELIX_AXES = 22.0, HELIX_RING + 22.0  # and how far the axis of the pinion is under that of the barrel
HELIX_TRACK, HELIX_ROLLER, HELIX_CONTACT = 78.0, 11.0, 55.0  # radii of rolling track and roller, and angle of the latter from the lowest line of the barrel
HELIX_YOKE, HELIX_REAR = (123.0, 129.0), (-14.0, -8.0)
HELIX_LEGS = (((-15.0, 110.0), HELIX_REAR, 30.0), ((60.0, HELIX_AXES + 25.0), HELIX_YOKE, 48.0))  # how far under the axis, where along it, and half as wide as what
HELIX_BASE, HELIX_WING = (40.0, 12.0), (93.0, 12.0)  # half width and height of the base on the plate; lower end of the wing of the yoke, and what it has round the rollers

NEMA17, NEMA17_LONG = 42.0, 40.0  # envelope of the motors of helix and channels
LOW_FRONT = 6.0  # the walls of a bin are down to the height of its front rim this far inside the reach of a lip
HOOD_OUT = 40.0  # how far the visor and both cheeks reach in over bin 1, beyond the lip
LEAN_IN = 0.3  # how much either cheek of the way into bin 1 leans in, by its height: at the throat it is as wide as that, so that no ledge is left there
RAMP = 3.8  # vertical thickness of a ramp: 3 mm square to it
TONGUE = 7.4  # length of the sliding face of flap 2 beyond its hinge, over the root of the lip


@dataclass(frozen=True)
class SorterConfig:
    bin_counts: tuple[int, ...] = (8, 16)  # one entry per level, top first

    deck_ply: float = 6.0  # every shelf and the feeder plate
    cardboard: float = 3.0  # walls and floor of a bin

    # Drum
    drum_outer_radius: float = 215.0
    bin_back_radius: float = 42.0
    bin_rim: float = 3.5  # from the bins to the rim of the shelf, room for what will hold them
    bin_gap: float = 2.4  # between neighbouring bins
    journal_top: float = 34.0  # from the lower bearing to the lowest shelf

    # Chute, in its own frame
    chute_angle: float = 0.0  # square to the frame, on the +X side
    chute_drum_clearance: float = 6.0
    chute_wall: float = 3.0
    chute_lower: float = 50.0  # inside, over the 22.5 deg bins
    chute_middle: float = 70.0  # inside, over the 30 deg bins
    chute_entry: float = 150.0  # width in Y from the throat to the ramp of level 1
    chute_depth: float = 80.0  # the longer flap reaches further inward at rest, leaving room for radial beam entry with C4 closer to the axis
    funnel: float = 1.12  # fall by run of all that widens or narrows, 48.2 deg: steep enough for LEGO
    mouth_rise: float = 25.4  # least height above the throat, leaving room for the longer flap to swing
    mouth_support: float = 10.0  # plate reaching over the +Y side of the throat under the stator of C4
    ramp_deg: float = 38.0  # slope of every ramp and lip, and of an open flap 2
    cheek_spare: float = 6.2  # in Y, from either cheek over bin 1 to the inside of the wall of that bin, so that the drum may stop a little off
    rim_clearance: float = 4.0  # from the bins that pass below to a lip
    lip_edge: float = 2.0  # thickness of a lip at its tip
    ball_lower: float = 40.0  # largest ball for the lowest level, and for the others
    ball_upper: float = 64.0
    flap_barrel: float = 3.0  # radius round its two pivots
    flap_panel: float = 3.5
    flap_side_gap: float = 0.5
    flap_1_rest: float = 48.0  # slope of flap 1 while it leans in over level 1 and sends everything down the shaft
    flap_1_open: float = 40.0  # and while it leans out over the shaft and sends everything into level 1
    tip_ridge: float = 1.0  # the end of flap 1 rises by that much to its middle
    tip_gap: float = 1.2  # from the way of the tip to the end of the inner wall over it, and to the outer wall
    tip_cover: float = 1.5  # by how much the inner wall reaches over the tip that rests under it

    # Frame
    ext: float = 20.0
    feet: float = 10.0  # air left under the frame for feet, which are not modelled
    frame_x: tuple[float, float] = (-240.0, 325.0)  # both outer faces along X
    frame_y: tuple[float, float] = (-240.0, 265.0)  # C4 sets both positive edges, the drum sets the other two
    gantry: float = 38.0  # x of the centre lines of the pair that carries motor and upper bearing; the feeder plate can be cut in two over one of them
    feeder_plate_thickness: float = 6.0

    # Bearings 6204-ZZ
    bearing_id: float = 20.0
    bearing_od: float = 47.0
    bearing_width: float = 14.0
    bearing_floor: float = 3.5  # of the lower mount, between bearing and base beam
    bearing_static_n: float = 6550.0

    # NEMA 17 with a 5:1 planetary gearbox
    reduction: float = 5.18  # actual ratio of the nominal 5:1 PG5
    gear_efficiency: float = 0.9
    pg5_length: float = 60.0
    nema17_holding_nm: float = 0.4
    dynamic_torque_fraction: float = 0.5
    friction_nm: float = 0.04
    rotor_inertia_kg_m2: float = 6e-6

    # Loads
    lego_density_kg_l: float = 0.26
    repose_deg: float = 25.0
    repose_moving_deg: float = 40.0
    helical_litres: float = 1.5  # that still tumble freely

    # V2 envelopes
    channel_od: float = 240.0
    channel_height: float = 69.0
    c3_drop: float = 80.0  # underside of C3 over the feeder plate: 100 if long beams hang on the rim
    c4_at: tuple[float, float] = (189.5, 129.5)  # axis of C4 beside the mouth at +Y, in the frame of the chute
    c4_exit: float = -75.0  # clockwise, so a long piece leaves nose first towards the axis of the drum
    c3_bearing: float = 180.0  # from C4 to C3, in the machine

    # Mini helical, in the frame of C3 turned to `heading`: tilt, height of the lip over the plate, its radius from the axis of C3
    # and its offset beside that axis. Found by a search for the most room between C3, C4, their lamps, the mouth of the chute and the edges of the plate
    helical_heading: float = 109.0
    helical_tilt: float = 30.0
    helical_lip_z: float = 172.0  # at the 80 mm drop; it goes up with C3
    helical_lip_radius: float = 101.5
    helical_lip_side: float = 40.0

    def __post_init__(self):
        if len(self.bin_counts) not in HEIGHTS:
            raise ValueError(f"{len(self.bin_counts)} levels are not modelled")
        if any(n not in BIN_COUNTS for n in self.bin_counts):
            raise ValueError(f"bins per level {self.bin_counts} not in {BIN_COUNTS}")
        if self.bin_counts[0] != 8 or self.bin_counts[-1] != 16 or self.bin_counts[1:-1] not in ((), (12,)):
            raise ValueError("levels are 8, 12 and 16 bins from the top, the 12 being optional")

    def with_(self, **changes) -> "SorterConfig":
        return replace(self, **changes)

    # Bins --------------------------------------------------------------------

    @property
    def levels(self) -> int:
        return len(self.bin_counts)

    @property
    def bin_count(self) -> int:
        return sum(self.bin_counts)

    def bin_angle(self, level: int) -> float:
        return 360 / self.bin_counts[level - 1]

    def wall_height(self, level: int) -> float:
        return HEIGHTS[self.levels][level - 1][0]

    def front_height(self, level: int) -> float:
        return HEIGHTS[self.levels][level - 1][1]

    def index_deg(self, level: int) -> float:
        """Drum angle that puts bin 1 of a level square under the chute; at 0 deg a wall of every level points along +X."""
        return self.chute_angle - self.bin_angle(level) / 2

    # Heights, from the desk up -------------------------------------------------

    @property
    def base_top(self) -> float:
        return self.feet + self.ext

    @property
    def bottom_bearing_z(self) -> float:
        """The housing of the lower bearing stands on the middle base beam."""
        return self.base_top + self.bearing_floor

    def lip(self, level: int) -> tuple[float, float]:
        """x and z of the tip of the lip: it ends just inside the front wall of the bin, all across the ramp."""
        x = self.front_wall(level, self.half_width(level))
        return x - 0.8, self.level_z(level) + self.front_height(level) + self.rim_clearance + self.lip_edge

    def front_wall(self, level: int, y: float) -> float:
        """x of the inside of the front wall of a bin that is square to the chute, `y` beside its middle."""
        count = self.bin_counts[level - 1]
        n, a = FACETS[count], radians(180 / count)
        inner = self.bin_outer_radius * cos(a / n) - self.cardboard
        return min((inner - abs(y) * sin(turn)) / cos(turn) for turn in (a - a * (2 * k + 1) / n for k in range(n)))

    def half_width(self, level: int) -> float:
        """Half the inner width of the chute where it serves a level."""
        return (self.chute_entry if level == 1 else self.chute_lower if level == self.levels else self.chute_middle) / 2

    def level_z(self, level: int) -> float:
        """Top of the shelf on which the bins of a level stand."""
        if level == self.levels:
            return self.bottom_bearing_z + self.journal_top + self.deck_ply
        x, z = self.lip(level + 1)
        flap = level + 1 < self.levels
        ball = (self.ball_upper if flap else self.ball_lower) + 0.4
        slope = radians(self.ramp_deg)
        gap = (self.drum_outer_radius - x) * tan(slope) + ball / cos(slope) + (1.0 if flap else 0.0)
        return ceil(z + gap) + self.deck_ply

    def hinge(self, level: int) -> tuple[float, float]:
        """x and z of the pivot of a flap, at the root of its lip. A closed flap 2 stands on it, before the window of its level. Flap 1 has its pivot
        right over the inner wall, so that it covers that wall whichever way it leans; open, its face ends 1 mm over the lip."""
        r = self.flap_barrel
        if level == 1:
            x, a = self.chute_near + self.chute_wall, radians(self.flap_1_open)
        else:
            x, a = self.chute_near + self.chute_wall + 5.2, radians(self.ramp_deg)
        return x, self.ramp_z(level, x - r * sin(a)) + 1.0 - r * cos(a)

    @property
    def flap_1_length(self) -> float:
        """From its hinge to its tip; as thick as its barrel. Open, the lower corner of its end, which stands out most, is `tip_gap` before the outer wall."""
        a = radians(self.flap_1_open)
        return (self.chute_depth - self.tip_gap - self.flap_barrel * sin(a)) / cos(a) + self.tip_ridge

    def flap_length(self, level: int) -> float:
        """From the hinge to the end of the sliding face, which lies by the outer wall when flap 2 is open."""
        if level == 1:
            return self.flap_1_length
        a = radians(self.ramp_deg)
        return (self.chute_far - 1.2 - self.hinge(level)[0] + self.flap_barrel * sin(a)) / cos(a)

    def ramp_z(self, level: int, x: float) -> float:
        """Height of the line of a lip, drawn on over the whole ramp."""
        x0, z0 = self.lip(level)
        return z0 + (x - x0) * tan(radians(self.ramp_deg))

    @cached_property
    def throat(self) -> tuple[float, float, float, float]:
        """x and z of the lower end of the inner wall over flap 1, which covers the tip that rests under it and is just out of its reach, and of the point on
        the flat outer wall that the open flap comes nearest to."""
        (x, z), long, a = self.hinge(1), self.flap_1_length, radians(self.flap_1_open)
        near = long * cos(radians(self.flap_1_rest)) - self.tip_cover
        return x - near, z + sqrt((long + self.tip_gap) ** 2 - near**2), self.chute_far, z + (long - self.tip_ridge) * sin(a) - self.flap_barrel * cos(a)

    @property
    def widths(self) -> list[tuple[float, float]]:
        """Inner half width of the chute by height, from the throat down: every step is a funnel of 48 deg or more."""
        w, last = self.half_width, self.levels
        low = self.lip(1)[1] - self.lip_edge - 1.5  # just under the lip of level 1; from there on it narrows over the end of the next flap
        out = [(self.throat[1], w(1)), (low, w(1)), (low - self.funnel * (w(1) - w(2)), w(2))]
        if last == 3:
            z = self.hinge(2)[1]
            out += [(z - TONGUE - 1, w(2)), (z - TONGUE - 13, w(3))]
        return [*out, (0.0, w(last))]

    @property
    def foot(self) -> tuple[tuple[float, float], tuple[float, float]]:
        """Where the outer wall meets the lowest ramp, inside, and outside under it, in (x, z)."""
        inside, outside = self.chute_far, self.chute_far + self.chute_wall
        return (inside, self.ramp_z(self.levels, inside)), (outside, self.ramp_z(self.levels, outside) - RAMP)

    @property
    def under_plate(self) -> float:
        """The mouth stands on the throat."""
        return ceil(max(self.throat[1::2]) + self.mouth_rise)

    @property
    def feeder_plate_top(self) -> float:
        return self.under_plate + self.feeder_plate_thickness

    # Plan ----------------------------------------------------------------------

    @property
    def chute_near(self) -> float:
        """Outer face of the chute towards the drum, and the inner one: the same on every level."""
        return self.drum_outer_radius + self.chute_drum_clearance

    @property
    def chute_far(self) -> float:
        """Inner face of the outer wall, the same from the feeder plate to the lowest ramp."""
        return self.chute_near + self.chute_wall + self.chute_depth

    @property
    def mouth(self) -> list[tuple[float, float]]:
        """Plate opening in chute coordinates. The intake flares towards the drum and -Y. On +Y the plate supports C4 over the straight wall,
        so the way down widens there immediately below the plate, leaving no upward-facing ledge."""
        (x0, z0, x1, _), half = self.throat, self.half_width(1)
        flare = (self.under_plate - z0) / self.funnel
        near, low, high = x0 - flare, -half - flare, half - self.mouth_support
        return [(near, low), (x1, low), (x1, high), (near, high)]

    # Way into bin 1 ------------------------------------------------------------

    def bin_floor(self, count: int, inset: float = 0.0) -> list[tuple[float, float]]:
        """Corners of the floor of a bin in its own frame, counter-clockwise from the back at -Y; `inset` moves every edge inwards."""
        a, g, r, n = radians(180 / count), self.bin_gap / 2 + inset, self.bin_outer_radius, FACETS[count]
        out, apothem, turn = sqrt(r**2 - (self.bin_gap / 2) ** 2), r * cos(a / n) - inset, a - a / n  # `turn` is that of the front facet at +Y

        def side(x):  # y of the side at +Y
            return x * tan(a) - g / cos(a)

        x = (apothem + sin(turn) * g / cos(a)) / (cos(turn) + sin(turn) * tan(a))  # where that facet meets the side
        corner = (x, side(x)) if inset else (out * cos(a) + g * sin(a), out * sin(a) - g * cos(a))
        between = [polar(apothem / cos(a / n), degrees(a) * (1 - 2 * k / n)) for k in range(n // 2, 0, -1)]  # from the middle of the front on
        between = [(x, y if abs(y) > 1e-9 else 0.0) for x, y in between]
        x = self.bin_back_radius + inset
        half = [*between, corner, (x, side(x))]
        return [*((px, -py) for px, py in reversed(half) if py), *half]

    def bin_inside(self, x: float) -> float:
        """Half the inner width of a bin of level 1, `x` from the axis along its middle."""
        a = radians(180 / self.bin_counts[0])
        return x * tan(a) - (self.bin_gap / 2 + self.cardboard) / cos(a)

    @cached_property
    def cheek_low(self) -> tuple[tuple[float, float], ...]:
        """Lower edge of both cheeks over bin 1 in (x, z), from the end of the visor to the lip: clear of the bins that pass below, whose walls rise inwards
        from the height of the front rim."""
        x0, x2, rim = self.lip(1)[0] - HOOD_OUT, self.lip(1)[0], self.level_z(1) + self.front_height(1) + self.rim_clearance
        lean = cos(radians(self.bin_angle(1) / 2))  # rise of the walls of a bin towards the axis
        high, x1 = 0.0, x2  # of the edge at x0 over the rim, and where it comes down to that. How far the cheek leans in depends on both, so they are found in turn

        def over(x):  # the walls there, with that clearance square to them; between its ends the face is a little further in than `cheek_spare`
            y = self.bin_inside(x) - self.cheek_spare - LEAN_IN * high * ((x2 - x) / (x2 - x0) - (x1 - x) / (x1 - x0))
            return self.rim_clearance * (hypot(1, lean) - 1) + lean * (x2 - LOW_FRONT - hypot(x, y))

        for _ in range(12):
            x1 += over(x1) / lean
            high = max(over(x) / (x1 - x) for x in (x0 + (x1 - x0) * k / 20 for k in range(19))) * (x1 - x0)  # straight, and over all that bulges up between
        return (x0, rim + high), (x1, rim), (x2, rim)

    @property
    def cheek_face(self) -> tuple[float, float]:
        """The flat inner face of the cheek at +Y is y = a * x + LEAN_IN * z + b: this is a and b. At its lower edge it is `cheek_spare` inside the wall of bin 1
        at both ends, and a little more between them."""
        (x0, z0), _, (x1, z1) = self.cheek_low
        a = (self.bin_inside(x1) - self.bin_inside(x0)) / (x1 - x0) + LEAN_IN * (z0 - z1) / (x1 - x0)
        return a, self.bin_inside(x1) - self.cheek_spare - a * x1 - LEAN_IN * z1

    @property
    def beam_entry(self) -> tuple[float, float]:
        """Middle of a flat 1 x 15 beam that falls just outside C4, along the tangent at the middle of its exit, in the frame of the chute."""
        x, y = polar(self.channel_od / 2 + BEAM[1] / 2 + 0.5, self.c4_exit)
        return self.c4_at[0] + x, self.c4_at[1] + y

    @property
    def beam_turns(self) -> tuple[float, float]:
        """The two worst ways into bin 1 for a flat 1 x 15 beam, turned from the middle of the bin: along the tangent at the exit of C4, and square across."""
        return self.c4_exit - 90, 90.0

    def beam_drop(self, turn: float) -> tuple[float, float, float, float]:
        """Of a flat beam, in the frame of the chute, that is never turned on its way to bin 1: x of its middle where it falls beside C4, and where it has slid just
        over the lip and falls into the bin; its y all the way; and how far its corners reach out from its middle in X. The one that lies square across, as if it
        had tumbled, falls down the middle of the chute, just clear of the stator with its nearer end."""
        (long, wide, _), a, (cx, cy) = BEAM, radians(turn), self.c4_at
        out = (long * abs(cos(a)) + wide * abs(sin(a))) / 2
        aside = cx + sqrt((self.channel_od / 2 + 0.5) ** 2 - max(0.0, abs(cy) - long / 2) ** 2) + wide / 2
        x, y = self.beam_entry if turn == self.beam_turns[0] else (aside, 0.0)
        return x, self.lip(1)[0] - out - 1.0, y, out

    @property
    def bin_outer_radius(self) -> float:
        return self.drum_outer_radius - self.bin_rim

    def from_chute(self, x: float, y: float) -> tuple[float, float]:
        """A point of the plan of the chute, in the machine."""
        c, s = cos(radians(self.chute_angle)), sin(radians(self.chute_angle))
        return x * c - y * s, x * s + y * c

    def channel_at(self, name: str) -> tuple[float, float, float]:
        """Axis of a channel in the machine, and the height of its underside over the feeder plate."""
        x, y = self.from_chute(*self.c4_at)
        if name == "C4":
            return x, y, 0.0
        dx, dy = polar(C3_TO_C4, self.c3_bearing)
        return x + dx, y + dy, self.c3_drop

    @property
    def corner_keepouts(self) -> dict[str, tuple[float, ...]]:
        """Bounds in X, Y, Z of both rows in the -X,+Y corner. The upright PSU has 15 mm extra at either end for plugs.
        The electronics reserve includes the SKR Pico, converter, PCA9685, switch and USB-C. USB-A passes between the top beams."""
        x, y = self.frame_x[0], self.frame_y[1]
        top, plug = 295.0, 15.0
        px, py, pz = x + 5, y - 52, 145.0  # PSU left edge, rear edge and centre height
        ex, wx, wy = x + 25, x + 45, y - 43
        return {
            "psu": (px, px + 67, py - 35, py, pz - 167 / 2 - plug, pz + 167 / 2 + plug),
            "electronics": (ex, ex + 120, y - 45, y, 32.0, top),
            "wiring": (wx, wx + 44, wy, wy + 20, top, self.feeder_plate_top + 60),
        }

    # Straight cuts of 2020 ------------------------------------------------------

    @property
    def top_bearing_z(self) -> float:
        """Underside of the upper bearing: it sits in the hollow core of the drum, under the motor and its coupler."""
        return self.under_plate - 102.0

    @property
    def shaft_z(self) -> tuple[float, float]:
        """Both ends of the central shaft."""
        return self.bottom_bearing_z + self.bearing_width + 7.5, self.top_bearing_z - 8.0

    @property
    def bars(self) -> list[tuple[str, tuple[float, float, float], str, float]]:
        """Name, start of the centre line, axis and length of every bar of the frame. The +X side, where the chute stands, has no beam between its
        posts: the feeder plate and the long beams hold them. A single beam at x = 0 carries the drum."""
        (x0, x1), (y0, y1), e = self.frame_x, self.frame_y, self.ext
        low, high, start, side, rows = self.feet + e / 2, self.under_plate - e / 2, y0 + e, y1 - y0 - 2 * e, (y0 + e / 2, y1 - e / 2)
        out = [("post", (x, y, self.feet), "z", self.under_plate - self.feet) for x in (x0 + e / 2, x1 - e / 2) for y in rows]
        for name, z in (("base_beam", low), ("top_beam", high)):
            out += [(name, (x0 + e, y, z), "x", x1 - x0 - 2 * e) for y in rows] + [(name, (x0 + e / 2, start, z), "y", side)]
        return out + [("base_cross_beam", (0, start, low), "y", side), *(("gantry_beam", (s * self.gantry, start, high), "y", side) for s in (-1, 1))]

    # Mini helix -------------------------------------------------------------------

    @property
    def helix_axis(self) -> tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]:
        """Middle of the closed end of the barrel, the way it points, and up square to that. Frame: the axis of C3 at plate height, turned to `helical_heading`."""
        a, side = radians(self.helical_tilt), self.helical_lip_side
        axis, up = (cos(a), 0.0, sin(a)), (-sin(a), 0.0, cos(a))
        lip = -sqrt(self.helical_lip_radius**2 - side**2), side, self.helical_lip_z + self.c3_drop - SorterConfig.c3_drop
        return tuple(p + HELIX_INNER * u - HELIX_LENGTH * w for p, u, w in zip(lip, up, axis)), axis, up


# The first one is what the pages open with
PRESETS = {"desktop_3lvl": SorterConfig(bin_counts=(8, 12, 16)), "desktop_2lvl": SorterConfig(bin_counts=(8, 16))}


def polar(radius: float, angle_deg: float) -> tuple[float, float]:
    return radius * cos(radians(angle_deg)), radius * sin(radians(angle_deg))
