"""Every dimension that drives the model, in millimetres and degrees.

World frame: the drum axis is +Z through the origin, the floor is z = 0 and the
drop chute stands on the +X side.
"""

from dataclasses import dataclass, replace
from math import asin, atan2, cos, degrees, hypot, radians, sin

SLOT_DEG = 15.0  # 24-slot modular grid
GRID_ORIGIN_DEG = 22.5  # a grid line; puts the centre of one 45 deg bin on the chute axis
ALLOWED_BIN_ANGLES = (45, 60, 90)


@dataclass(frozen=True)
class SorterConfig:
    feeder: str = "c1_c4"  # "c1_c4" or "helical"

    # Sheet and fits
    ply: float = 3.0
    joint_fit: float = 0.15  # clearance per side in tab-and-slot joints
    kerf: float = 0.15  # laser kerf width, compensated in the DXF only

    # Levels and bins
    upper_bin_angles: tuple[int, ...] = (45, 45, 45)  # one entry per upper level, top first
    bottom_bin_angle: int = 45
    level_pitch: float = 140.0
    lowest_upper_z: float = 190.0  # underside of the bins on the lowest upper level
    drum_outer_radius: float = 180.0
    bin_gap: float = 1.0  # between neighbouring bins
    slot_ligament: float = 4.5  # wood left outside a through slot
    bin_side_height: float = 118.0
    bin_back_height: float = 112.0
    bin_front_height: float = 50.0
    bin_front_slant: float = 12.0
    bin_floor_z: float = 4.0  # floor is carried by tabs this far above the wall edge
    side_step_radius: float = 145.0  # side walls are at front height beyond this radius
    side_shoulder_radius: float = 108.0
    eva_thickness: float = 4.0

    # Compact hub
    hub_ledge_radius: float = 100.0
    hub_step_radius: float = 71.7
    bin_back_apothem: float = 72.0
    hook_ring_radius: float = 71.5
    hook_drop: float = 7.0  # vertical retention
    hook_arm_height: float = 10.0
    hook_lift_play: float = 0.5
    hook_radii: tuple[tuple[float, float], tuple[float, float]] = ((58.0, 65.0), (45.0, 52.0))

    # Bottom ring
    bottom_ring_outer_radius: float = 300.0
    bottom_ring_back_apothem: float = 150.0
    bottom_wall_height: float = 118.0
    bottom_divider_height: float = 101.0
    bottom_deck_thickness: float = 6.0

    # Chute
    chute_inner: float = 90.0
    chute_wall: float = 3.0
    chute_drum_clearance: float = 6.0
    chute_bottom_overlap: float = 12.0
    chute_ring_clearance: float = 3.0  # least gap between chute corners and bottom front wall
    lip_overlap: float = 12.0
    lip_slope: float = 30.0
    lip_thickness: float = 2.0
    window_sill_above_bin: float = 76.5
    flap_length: float = 121.5

    # Frame, shaft and drive
    ext: float = 20.0
    feet: float = 10.0
    frame_half: float = 320.0  # centre line of the posts
    feeder_plate_top: float = 670.0
    feeder_plate_thickness: float = 9.0
    bearing_id: float = 30.0  # 6806
    bearing_od: float = 42.0
    bearing_width: float = 7.0
    lazy_susan_diameter: float = 200.0
    wheel_teeth: int = 188
    pulley_teeth: int = 20
    motor_offset: float = 262.0

    # Loads
    lego_density_kg_l: float = 0.26
    repose_deg: float = 25.0
    nema23_holding_nm: float = 1.2
    dynamic_torque_fraction: float = 0.5
    friction_nm: float = 0.2

    # V2 feeder envelope (channel positions measured from the public V2 assembly)
    feeder_rotation: float = 50.0
    channel_od: float = 240.0
    channel_height: float = 69.0
    channel_drop: float = 80.0
    c1_rim_above_plate: float = 505.0

    # Internal-helix tube
    tube_od: float = 200.0
    tube_length: float = 500.0
    tube_wall: float = 4.0
    tube_tilt: float = 28.0
    helix_pitch: float = 55.0
    helix_height: float = 9.0
    tube_exit_above_plate: float = 240.0
    hopper_rim_above_plate: float = 74.0

    def __post_init__(self):
        if self.feeder not in ("c1_c4", "helical"):
            raise ValueError(f"unknown feeder {self.feeder!r}")
        for angle in (*self.upper_bin_angles, self.bottom_bin_angle):
            if angle not in ALLOWED_BIN_ANGLES:
                raise ValueError(f"bin angle {angle} not in {ALLOWED_BIN_ANGLES}")

    # Derived geometry -----------------------------------------------------

    @property
    def upper_levels(self) -> int:
        return len(self.upper_bin_angles)

    @property
    def bin_count(self) -> int:
        return sum(360 // a for a in (*self.upper_bin_angles, self.bottom_bin_angle))

    def level_z(self, level: int) -> float:
        """Underside of the bins on an upper level; level 1 is the top one."""
        return self.lowest_upper_z + (self.upper_levels - level) * self.level_pitch

    @property
    def chute_x(self) -> float:
        return self.drum_outer_radius + self.chute_drum_clearance + self.chute_outer / 2

    @property
    def chute_outer(self) -> float:
        return self.chute_inner + 2 * self.chute_wall

    @property
    def direct_drop(self) -> bool:
        """True when the bottom ring reaches past the outer corners of the chute.

        Smaller rings still build, for comparison, but the chute then stops above the rim
        and would need a ramp.
        """
        inside = (self.bottom_ring_outer_radius - self.slot_ligament) * cos(radians(7.5)) - self.ply
        corner = hypot(self.chute_x + self.chute_outer / 2, self.chute_outer / 2)
        return corner + self.chute_ring_clearance <= inside

    @property
    def deck_top(self) -> float:
        return self.wheel_top + self.bottom_deck_thickness

    # base stack: feet, extrusion, 6 mm board, 10 mm turntable, 13 mm wheel
    @property
    def base_top(self) -> float:
        return self.feet + self.ext

    @property
    def turntable_z(self) -> float:
        return self.base_top + 6.0

    @property
    def wheel_z(self) -> float:
        return self.turntable_z + 10.0

    @property
    def wheel_top(self) -> float:
        return self.wheel_z + 13.0

    @property
    def chute_bottom_z(self) -> float:
        rim = self.deck_top + self.bottom_wall_height
        return rim - self.chute_bottom_overlap if self.direct_drop else rim + 4

    @property
    def flap_open_angle(self) -> float:
        """Rotation from closed at which the tip rests on the outer chute wall."""
        half = self.chute_wall / 2
        reach = self.chute_inner + half - 0.3
        return degrees(asin(reach / hypot(self.flap_length, half)) - atan2(half, self.flap_length))

    @property
    def flap_slope(self) -> float:
        return 90.0 - self.flap_open_angle

    @property
    def lip_tip_x(self) -> float:
        """Radius of the lip tip: it overlaps the 45 deg front wall by lip_overlap."""
        return (self.drum_outer_radius - self.slot_ligament) * cos(radians(22.5)) - self.lip_overlap

    @property
    def reduction(self) -> float:
        return self.wheel_teeth / self.pulley_teeth

    def with_(self, **changes) -> "SorterConfig":
        return replace(self, **changes)


PRESETS = {"c1_c4": SorterConfig(), "helical": SorterConfig(feeder="helical")}


def polar(radius: float, angle_deg: float) -> tuple[float, float]:
    return radius * cos(radians(angle_deg)), radius * sin(radians(angle_deg))
