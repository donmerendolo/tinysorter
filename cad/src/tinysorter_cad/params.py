"""Every dimension that drives the model, in millimetres and degrees.

World frame: the drum axis is +Z through the origin, the desk is z = 0 and the drop chute stands on the +X side.
Levels count from the top: level 1 is the wide one right under C4, and the last one has no flap.

Heights are derived from the bottom up. Between two levels there has to be room for the largest ball that a level takes
to roll off its ramp under the shelf above, so every pitch follows from `ramp_deg`, the front rims and the ball.
The highest point of the machine is the upper rim of the mouth of the helix, about 4 mm over the lamp of C3.
"""

from dataclasses import dataclass, replace
from math import ceil, cos, radians, sin, tan

BIN_COUNTS = (8, 12, 16)  # 45, 30 and 22.5 deg
FACETS = {8: 2, 12: 1, 16: 1}  # flat pieces of the front wall of a bin
# Height of the walls and of the front rim, by number of levels, top first. The rim is low so that a piece only has to pass over
# that much; behind it LEGO heaps up at its angle of repose
HEIGHTS = {2: ((98.0, 39.0), (85.0, 53.0)), 3: ((92.0, 33.0), (78.0, 34.0), (78.0, 35.0))}

# Azimuth and elevation of the camera, in degrees, for the viewer, BOM thumbnails and every render.
# 90 deg looks from +Y (open bin bay, chute on left, electronics tucked right), 0 deg from +X (chute side),
# and Isometric (52, 22) shows the chute & servos front-left, bins & electronics front-right, and mini-helical rising behind.
VIEW_ANGLES = {"Isometric": (52, 22), "Front": (90, 0), "Back": (-90, 0), "Side": (0, 0), "Top": (90, 89.9)}


@dataclass(frozen=True)
class SorterConfig:
    bin_counts: tuple[int, ...] = (8, 16)  # one entry per level, top first

    # Sheet and fits
    ply: float = 3.0
    deck_ply: float = 6.0
    cardboard: float = 3.0  # thickest corrugated board that fits; thinner flute only adds play
    joint_fit: float = 0.15  # clearance per side in tab-and-slot joints
    dry_fit: float = 0.08  # and in those of the stand and the cradle
    kerf: float = 0.15  # laser kerf width, compensated in the DXF only

    # Drum
    drum_outer_radius: float = 190.0
    bin_back_radius: float = 42.0
    bin_gap: float = 0.1  # between neighbouring bins of the thickest board
    hub_radius: float = 40.0  # of the flange that a shelf hangs from, inside the ring of bins
    journal_top: float = 31.5  # from the lower bearing to the lowest shelf: 0.6 mm over the washers of the clamp

    # Chute
    chute_drum_clearance: float = 6.0
    chute_wall: float = 3.0
    chute_lower: float = 50.0  # inside, over the 22.5 deg bins
    chute_middle: float = 70.0  # inside, over the 30 deg bins
    chute_entry: float = 110.0  # width in Y under C4 and of the ramp of level 1
    ramp_deg: float = 38.0  # slope of every ramp, lip and open flap
    rim_clearance: float = 4.0  # from the bins that pass below to a lip
    lip_edge: float = 2.0  # thickness of a lip at its tip
    ball_lower: float = 40.0  # largest ball for the lowest level, and for the others
    ball_upper: float = 64.0
    flap_barrel: float = 3.0  # radius round its two pivots
    flap_panel: float = 3.5
    flap_side_gap: float = 0.5
    rod_diameter: float = 3.0
    bushing_diameter: float = 7.0
    crank_radius: float = 16.0
    servo_offset: float = 36.0  # from hinge to servo axis; also the length of the pushrod

    # Frame
    ext: float = 20.0
    feet: float = 10.0
    frame_half: float = 187.5  # centre line of the posts, but for those at +X
    feeder_plate_thickness: float = 6.0

    # Bearings 6204-ZZ
    bearing_id: float = 20.0
    bearing_od: float = 47.0
    bearing_width: float = 14.0
    bearing_floor: float = 3.5  # of the lower housing, between bearing and base beam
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
    outlet: float = 44.0  # half the side of the square outlet of C4
    c3_drop: float = 80.0  # underside of C3 over the feeder plate: 100 if long beams hang on the rim
    c4_bearing: float = 138.6  # from the drop point to C4, and from C4 to C3: both channels stay over the plate
    c3_bearing: float = 180.0

    # Mini helical, in the frame of C3 turned to `heading`: tilt, height of the lip over the plate, its radius from the axis of C3
    # and its offset beside that axis. Found by a search for the most room between C3, C4, their lamps and the edges of the plate
    helical_heading: float = 148.0
    helical_tilt: float = 26.5
    helical_lip_z: float = 166.0  # at the 80 mm drop; it goes up with C3
    helical_lip_radius: float = 106.0
    helical_lip_side: float = 50.0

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
        """Drum angle that puts bin 1 of a level square under the chute; at 0 deg a wall of every level points there."""
        return -self.bin_angle(level) / 2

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
        inner = self.drum_outer_radius * cos(facet) - self.cardboard
        half = self.half_width(level)
        x = (inner - half * sin(facet)) / cos(facet) if FACETS[n] == 2 else inner
        return x - 0.8, self.level_z(level) + self.front_height(level) + self.rim_clearance + self.lip_edge

    def half_width(self, level: int) -> float:
        """Half the inner width of the chute where it serves a level."""
        return (self.chute_entry if level == 1 else self.chute_lower if level == self.levels else self.chute_middle) / 2

    def level_z(self, level: int) -> float:
        """Top of the shelf on which the bins of a level stand."""
        if level == self.levels:
            return self.bottom_bearing_z + self.journal_top + self.ply
        x, z = self.lip(level + 1)
        flap = level + 1 < self.levels
        ball = (self.ball_upper if flap else self.ball_lower) + 0.4
        slope = radians(self.ramp_deg)
        gap = (self.drum_outer_radius - x) * tan(slope) + ball / cos(slope) + (1.0 if flap else 0.0)
        return ceil(z + gap) + self.ply

    def hinge(self, level: int) -> tuple[float, float]:
        """x and z of the pivot of a flap. That of level 1 is at the top of its ramp by the outer wall, and the closed flap hangs from
        it; any other is at the root of the lip, and the closed flap stands on it."""
        a, r = radians(self.ramp_deg), self.flap_barrel
        x = self.chute_far - 2.0 if level == 1 else self.chute_near + self.chute_wall + 5.2
        return x, self.ramp_z(level, x - r * sin(a)) + 1.0 - r * cos(a)

    def ramp_z(self, level: int, x: float) -> float:
        """Height of the line of a lip, drawn on over the whole ramp."""
        x0, z0 = self.lip(level)
        return z0 + (x - x0) * tan(radians(self.ramp_deg))

    @property
    def under_plate(self) -> float:
        """The largest ball rolls down the ramp of level 1 under the edge of the outlet of C4, which lies on the plate."""
        edge = self.ramp_z(1, self.chute_x - self.outlet) + 1.0 + (self.ball_upper + 0.6) / cos(radians(self.ramp_deg))
        return ceil(max(edge - self.feeder_plate_thickness, self.hinge(1)[1] + 5.2))  # and the hub of the crank turns under it

    @property
    def feeder_plate_top(self) -> float:
        return self.under_plate + self.feeder_plate_thickness

    # Plan ----------------------------------------------------------------------

    @property
    def chute_near(self) -> float:
        """Outer face of the chute towards the drum, and the inner one: the same on every level."""
        return self.drum_outer_radius + self.chute_drum_clearance

    @property
    def chute_depth(self) -> float:
        """Inside, along X, down to the last flap."""
        return self.chute_middle if self.levels == 3 else self.chute_lower

    @property
    def chute_far(self) -> float:
        """Inner face of the outer wall."""
        return self.chute_near + self.chute_wall + self.chute_depth

    @property
    def chute_x(self) -> float:
        """Where C4 drops its pieces: over the middle of the narrow chute, on both machines."""
        return self.chute_near + self.chute_wall + self.chute_lower / 2

    @property
    def frame_x(self) -> tuple[float, float]:
        """Both outer faces of the frame along X."""
        return -self.frame_half - self.ext / 2, 257.5 if self.levels == 2 else self.chute_far + self.chute_wall + 0.5

    @property
    def frame_y(self) -> float:
        return self.frame_half + self.ext / 2


PRESETS = {"desktop_2lvl": SorterConfig(bin_counts=(8, 16)), "desktop_3lvl": SorterConfig(bin_counts=(8, 12, 16))}


def polar(radius: float, angle_deg: float) -> tuple[float, float]:
    return radius * cos(radians(angle_deg)), radius * sin(radians(angle_deg))
