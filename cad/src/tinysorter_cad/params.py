"""Every dimension that drives the model, in millimetres and degrees.

World frame: the drum axis is +Z through the origin, the desk is z = 0 and the drop chute stands on the +X side, turned by `chute_angle`
about the drum axis. Everything of the chute is drawn in a frame of its own, in which it points along +X.
Levels count from the top: level 1 is the wide one right under C4, and the last one has no flap.

Phase 1: only what sets an envelope, a movement or the way of a piece is here. This module and `layout.py` never import the CAD kernel.

Heights are derived from the bottom up. Between two levels there has to be room for the largest ball that a level takes
to roll off its ramp under the shelf above, so every pitch follows from `ramp_deg`, the front rims and the ball.
The highest point of the machine is the upper rim of the mouth of the helix, about 4 mm over the lamp of C3.
"""

from dataclasses import dataclass, replace
from math import ceil, cos, radians, sin, sqrt, tan

BIN_COUNTS = (8, 12, 16)  # 45, 30 and 22.5 deg
FACETS = {8: 2, 12: 1, 16: 1}  # flat pieces of the front wall of a bin
# Height of the walls and of the front rim, by number of levels, top first. The rim is low so that a piece only has to pass over
# that much; behind it LEGO heaps up at its angle of repose
HEIGHTS = {2: ((98.0, 39.0), (85.0, 53.0)), 3: ((92.0, 33.0), (78.0, 34.0), (78.0, 35.0))}

# Azimuth and elevation of the camera, in degrees, for the viewer and every render.
# 90 deg looks from +Y (chute on left, electronics bay right), 0 deg from +X (chute side),
# and Isometric (52, 22) shows the chute front-left, bins & electronics bay front-right, and mini-helical rising behind.
VIEW_ANGLES = {"Isometric": (52, 22), "Front": (90, 0), "Back": (-90, 0), "Side": (0, 0), "Top": (90, 89.9)}

BEAM = (119.2, 8.0, 7.4)  # a 1 x 15 Technic beam

# The V2 channels, measured once from the public Sorter V2 assembly and STLs
C3_TO_C4 = 200.5  # between their axes
EXIT = 22.0  # half the angle over which wall and floor of the stator are open at the exit
RIM, STATOR = 102.5, 117.0  # radius of the finned rotor, and of the inside of the wall of the stator: pieces drop between them
LAMP = (178.0, 208.0)  # both ends of the camera ring, over the base of a channel

# Barrel of the mini helix: length, bore, outside, and the cylinder round the tips of its gear ring
HELIX_LENGTH, HELIX_INNER, HELIX_BODY, HELIX_RING = 215.0, 72.0, 74.0, 81.0
HELIX_RING_Z = (139.2, 147.0)  # where that ring is along the barrel, from the closed end


@dataclass(frozen=True)
class SorterConfig:
    bin_counts: tuple[int, ...] = (8, 16)  # one entry per level, top first

    deck_ply: float = 6.0  # every shelf and the feeder plate
    cardboard: float = 3.0  # walls and floor of a bin

    # Drum
    drum_outer_radius: float = 190.0
    bin_back_radius: float = 42.0
    bin_rim: float = 3.5  # from the bins to the rim of the shelf, room for what will hold them
    bin_gap: float = 2.4  # between neighbouring bins
    journal_top: float = 34.0  # from the lower bearing to the lowest shelf

    # Chute, in its own frame
    chute_angle: float = 24.0  # about the drum axis, into the corner that the shifted post leaves free
    chute_drum_clearance: float = 6.0
    chute_wall: float = 3.0
    chute_lower: float = 50.0  # inside, over the 22.5 deg bins
    chute_middle: float = 70.0  # inside, over the 30 deg bins
    chute_entry: float = 124.0  # width in Y under C4 and of the ramp of level 1: a 1 x 15 beam drops in flat
    chute_depth: float = 74.0  # inside, in X, down to the open end of the lowest flap
    chute_taper: float = 15.0  # slope of the outer wall under that, off the vertical: a 40 mm ball still passes
    opening_inset: float = 7.0  # from the wall of the sills to the hole in the feeder plate, which covers the closed flap of level 1
    ramp_deg: float = 38.0  # slope of every ramp, lip and open flap
    rim_clearance: float = 4.0  # from the bins that pass below to a lip
    lip_edge: float = 2.0  # thickness of a lip at its tip
    ball_lower: float = 40.0  # largest ball for the lowest level, and for the others
    ball_upper: float = 64.0
    flap_barrel: float = 3.0  # radius round its two pivots
    flap_panel: float = 3.5
    flap_side_gap: float = 0.5

    # Frame
    ext: float = 20.0
    feet: float = 10.0  # air left under the frame for feet, which are not modelled
    frame_half: float = 187.5  # centre line of the posts along Y
    frame_x: tuple[float, float] = (-217.5, 282.5)  # both outer faces along X
    corner_post_x: float = 105.5  # centre line of the +Y post on the side of the chute, moved in along the rail to make way for it
    gantry: float = 38.0  # x of the centre lines of the pair that carries motor and upper bearing; the feeder plate can be cut in two over one of them
    feeder_plate_thickness: float = 6.0

    # Bearings 6204-ZZ
    bearing_id: float = 20.0
    bearing_od: float = 47.0
    bearing_width: float = 14.0
    bearing_floor: float = 3.5  # of the lower mount, between bearing and base beam
    bearing_static_n: float = 6550.0

    # NEMA 17 with a 5:1 planetary gearbox
    reduction: float = 5.0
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
    c4_at: tuple[float, float] = (124.0, 25.0)  # axis of C4 in the frame of the chute
    c4_exit: float = -14.0  # and the bearing of the middle of its exit there: all of the 44 deg drop into the shaft
    c3_bearing: float = 214.0  # from C4 to C3, in the machine: both channels stay over the plate

    # Mini helical, in the frame of C3 turned to `heading`: tilt, height of the lip over the plate, its radius from the axis of C3
    # and its offset beside that axis. Found by a search for the most room between C3, C4, their lamps and the edges of the plate
    helical_heading: float = 180.0
    helical_tilt: float = 30.0
    helical_lip_z: float = 170.0  # at the 80 mm drop; it goes up with C3
    helical_lip_radius: float = 110.0
    helical_lip_side: float = 72.0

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
        n = self.bin_counts[level - 1]
        facet = radians(180 / n / FACETS[n])
        inner = self.bin_outer_radius * cos(facet) - self.cardboard
        half = self.half_width(level)
        x = (inner - half * sin(facet)) / cos(facet) if FACETS[n] == 2 else inner
        return x - 0.8, self.level_z(level) + self.front_height(level) + self.rim_clearance + self.lip_edge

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
        """x and z of the pivot of a flap, at the root of its lip: the closed flap stands on it, before the window of its level."""
        a, r = radians(self.ramp_deg), self.flap_barrel
        x = self.chute_near + self.chute_wall + 5.2
        return x, self.ramp_z(level, x - r * sin(a)) + 1.0 - r * cos(a)

    def flap_length(self, level: int) -> float:
        """From the hinge to the end of the sliding face, which lies by the outer wall when the flap is open."""
        a = radians(self.ramp_deg)
        return (self.chute_far - 1.2 - self.hinge(level)[0] + self.flap_barrel * sin(a)) / cos(a)

    def ramp_z(self, level: int, x: float) -> float:
        """Height of the line of a lip, drawn on over the whole ramp."""
        x0, z0 = self.lip(level)
        return z0 + (x - x0) * tan(radians(self.ramp_deg))

    @property
    def under_plate(self) -> float:
        """The largest ball rolls down the ramp of level 1 under the edge of the feeder plate, and the closed flap ends 2 mm or a little more under it."""
        edge = self.ramp_z(1, self.opening_near) + 1.0 + (self.ball_upper + 0.6) / cos(radians(self.ramp_deg))
        return ceil(max(edge, self.hinge(1)[1] + self.flap_length(1) + 2.0))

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
        """Inner face of the outer wall, flat behind every flap."""
        return self.chute_near + self.chute_wall + self.chute_depth

    @property
    def taper_top(self) -> float:
        """Height under which the outer wall leans in: just under the end of the lowest flap when that is open."""
        level = self.levels - 1
        return self.hinge(level)[1] + (self.flap_length(level) - self.flap_panel) * sin(radians(self.ramp_deg)) - 2.0

    @property
    def opening_near(self) -> float:
        """Edge of the hole in the feeder plate towards the drum: behind the closed flap of level 1, so that nothing falls on its end."""
        return self.chute_near + self.chute_wall + self.opening_inset

    @property
    def opening_half(self) -> float:
        """Half the width of that hole."""
        return self.chute_entry / 2 - 2

    @property
    def bin_outer_radius(self) -> float:
        return self.drum_outer_radius - self.bin_rim

    def from_chute(self, x: float, y: float) -> tuple[float, float]:
        """A point of the plan of the chute, in the machine."""
        c, s = cos(radians(self.chute_angle)), sin(radians(self.chute_angle))
        return x * c - y * s, x * s + y * c

    @property
    def frame_y(self) -> float:
        return self.frame_half + self.ext / 2

    def channel_at(self, name: str) -> tuple[float, float, float]:
        """Axis of a channel in the machine, and the height of its underside over the feeder plate."""
        x, y = self.from_chute(*self.c4_at)
        if name == "C4":
            return x, y, 0.0
        dx, dy = polar(C3_TO_C4, self.c3_bearing)
        return x + dx, y + dy, self.c3_drop

    # Straight cuts of 2020 ------------------------------------------------------

    @property
    def top_bearing_z(self) -> float:
        """Underside of the upper bearing: it sits in the hollow core of the drum, under the motor and its coupler."""
        return self.under_plate - 102.0

    @property
    def shaft_z(self) -> tuple[float, float]:
        """Both ends of the central shaft."""
        return self.bottom_bearing_z + self.bearing_width + 7.5, self.top_bearing_z - 16.0

    @property
    def bars(self) -> list[tuple[str, tuple[float, float, float], str, float]]:
        """Name, start of the centre line, axis and length of every bar of the frame. The +X side, where the chute stands, has no beam between its
        posts: the feeder plate and the long beams hold them. The +Y post on that side stands further in, under a top beam that goes on over the chute
        to the edge of the plate, and the base beam ends at it. A single beam at x = 0 carries the drum."""
        (x0, x1), half, e = self.frame_x, self.frame_half, self.ext
        low, high, side = self.feet + e / 2, self.under_plate - e / 2, 2 * half - e
        tall, corner = self.under_plate - self.feet, self.corner_post_x
        out = [("post", (x, y, self.feet), "z", tall) for x, y in ((x0 + e / 2, -half), (x0 + e / 2, half), (x1 - e / 2, -half))]
        out.append(("post", (corner, half, self.feet), "z", tall - e))
        for name, z, end in (("base_beam", low, corner - e / 2), ("top_beam", high, x1)):
            out += [(name, (x0 + e, -half, z), "x", x1 - x0 - 2 * e), (name, (x0 + e, half, z), "x", end - x0 - e), (name, (x0 + e / 2, -side / 2, z), "y", side)]
        return out + [("base_cross_beam", (0, -side / 2, low), "y", side), *(("gantry_beam", (s * self.gantry, -side / 2, high), "y", side) for s in (-1, 1))]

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
