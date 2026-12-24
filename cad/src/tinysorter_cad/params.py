"""Every dimension that drives the model, in millimetres and degrees.

World frame: the drum axis is +Z through the origin, the floor is z = 0 and the
drop chute stands on the +X side.
"""

from dataclasses import dataclass, replace
from math import asin, atan2, ceil, cos, degrees, hypot, radians, sin, tan

SLOT_DEG = 15.0  # 24-slot modular grid
GRID_ORIGIN_DEG = 22.5  # a grid line; puts the centre of one 45 deg bin on the chute axis
UPPER_BIN_ANGLES = (45, 60, 90)  # at radius 180 a 30 deg mouth is narrower than the chute
BOTTOM_BIN_ANGLES = (30, 45, 60, 90)  # at radius 300 it is wide enough
MOTOR_POSITIONS = ("bottom",)  # low centre of gravity, and the top shaft end stays free


@dataclass(frozen=True)
class SorterConfig:
    feeder: str = "c1_c4"  # "c1_c4" or "helical"

    # Sheet and fits
    ply: float = 3.0
    joint_fit: float = 0.15  # clearance per side in tab-and-slot joints
    kerf: float = 0.15  # laser kerf width, compensated in the DXF only

    # Levels and bins
    upper_bin_angles: tuple[int, ...] = (45, 45, 45)  # one entry per upper level, top first
    bottom_bin_angle: int = 30
    level_pitch: float = 165.0
    lowest_upper_z: float = 206.0  # underside of the bins on the lowest upper level
    drum_outer_radius: float = 180.0
    bin_gap: float = 1.0  # between neighbouring bins
    slot_ligament: float = 4.5  # wood left outside a through slot in a bin wall
    bin_side_height: float = 134.0
    bin_back_height: float = 128.0
    bin_front_height: float = 96.0
    # More lean shortens the flat base: past about 24 deg a full bin loses its 15 mm of
    # tipping margin on a table, or drops below 0.5 L
    bin_front_slant: float = 22.0
    bin_floor_z: float = 4.0  # floor is carried by tabs this far above the wall edge
    bin_floor_tilt: float = 0.0  # degrees, the floor falls towards the front
    side_step_radius: float = 149.5  # side walls are at front height beyond this radius
    side_shoulder_radius: float = 112.0
    # Optional damping pad: on the back wall of upper bins, which pieces hit sideways, and on
    # the floor of bottom bins, which pieces hit from above. 0 leaves it out.
    eva_thickness: float = 0.0

    # Compact hub
    hub_ledge_radius: float = 100.0
    hub_step_radius: float = 71.7
    bin_back_apothem: float = 72.0
    hook_ring_radius: float = 71.5
    hook_drop: float = 10.0  # vertical retention
    hook_arm_height: float = 10.0
    hook_lift_play: float = 0.5
    # Left and right hook; staggered so that every bridge of wood in the ring is >= 6.5 mm
    hook_radii: tuple[tuple[float, float], tuple[float, float]] = ((57.5, 64.4), (43.2, 50.1))
    # Clamp collars on the 2020 shaft, one under the ledge and one under the hook ring
    collar_radius: float = 20.0
    collar_height: float = 10.0

    # Bottom ring
    bottom_ring_outer_radius: float = 300.0
    bottom_ring_back_apothem: float = 150.0
    bottom_wall_height: float = 118.0
    bottom_divider_height: float = 101.0
    bottom_deck_thickness: float = 6.0
    deck_rib_height: float = 12.0
    deck_rib_width: float = 6.0
    cleat_width: float = 10.0  # strips on the deck that fit under the raised bin floors
    cleat_play: float = 0.5

    # Chute
    chute_inner: float = 90.0
    chute_wall: float = 3.0
    chute_drum_clearance: float = 6.0
    chute_bottom_overlap: float = 12.0
    chute_ring_clearance: float = 3.0  # least gap between chute corners and bottom front wall
    lip_overlap: float = 10.5
    lip_clearance: float = 5.2  # vertical gap between the lip and the bin rim
    lip_slope: float = 30.0
    lip_thickness: float = 1.8
    flap_length: float = 121.5
    hood_wall: float = 1.5
    hood_clearance: float = 5.0  # to the bins of the level above
    hood_mouth: float = 54.0  # from the lip tip to the end of the roof; passes a 48 mm sphere
    hood_reach_radius: float = 130.0  # the cheeks shelter the bin mouth down to here

    # Frame, shaft and drive
    ext: float = 20.0
    feet: float = 10.0
    frame_half: float = 320.0  # centre line of the posts
    feeder_plate_thickness: float = 9.0
    bearing_id: float = 35.0  # 6807
    bearing_od: float = 47.0
    bearing_width: float = 7.0
    lazy_susan_diameter: float = 200.0
    wheel_teeth: int = 188
    pulley_teeth: int = 20
    belt_width: float = 10.0
    belt_rating_n_per_mm: float = 111 / 25.4  # working tension of 2 mm GT2, 25 lb per inch
    motor_position: str = "bottom"
    motor_offset: float = 262.0

    # Homing: AS5600 over a magnet on the shaft end, slotted optical sensor as a reference
    magnet_gap: float = 1.5  # magnet face to chip; the datasheet asks for 0.5 to 3
    index_flag_radius: float = 109.0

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

    # Helical layout. Bearings, seen from above: chute to C4, C4 to C3, C3 to C2. Distances
    # stay those of V2. Chosen by a search over the bearings for the smallest envelope that
    # keeps V2's handedness, a free camera view and the longest travel round each channel.
    helical_bearings: tuple[float, float, float] = (95.0, 159.0, 197.0)
    tube_heading: float = 137.0  # plan direction in which the tube climbs towards C2

    # Lift-off cartridge: tube, internal helix and closed bottom cap
    tube_od: float = 200.0
    tube_length: float = 500.0
    tube_wall: float = 4.0
    tube_tilt: float = 28.0
    tube_exit_above_plate: float = 246.0
    tube_exit_radius: float = 105.0  # lower lip of the mouth, from the C2 axis
    cap_thickness: float = 5.0
    helix_pitch: float = 55.0
    helix_height: float = 9.0
    # Left-handed: the tube then turns so that the load rides up the side away from C2's exit
    helix_lefthand: bool = True

    # Fixed discharge guide between the mouth of the tube and the rim of C2
    guide_gap: float = 3.2  # to the rotating tube
    guide_wall: float = 2.4
    guide_arc: float = 62.0  # it wraps the tube this far each side of its lowest line

    # Friction-drive cradle
    roller_radius: float = 25.0  # leaves a NEMA 17 on the roller axis clear of the tube
    roller_contact_deg: float = 40.0  # from the lowest line of the tube
    roller_span: tuple[float, float] = (62.0, 360.0)
    thrust_roller_offset: float = 70.0  # from the tube axis
    cartridge_load_kg: float = 1.5
    rubber_mu: float = 0.7
    nema17_holding_nm: float = 0.4

    def __post_init__(self):
        if self.feeder not in ("c1_c4", "helical"):
            raise ValueError(f"unknown feeder {self.feeder!r}")
        for angle in self.upper_bin_angles:
            if angle not in UPPER_BIN_ANGLES:
                raise ValueError(f"upper bin angle {angle} not in {UPPER_BIN_ANGLES}")
        if self.bottom_bin_angle not in BOTTOM_BIN_ANGLES:
            raise ValueError(f"bottom bin angle {self.bottom_bin_angle} not in {BOTTOM_BIN_ANGLES}")
        if self.motor_position not in MOTOR_POSITIONS:
            raise ValueError(f"motor position {self.motor_position!r} is not modelled")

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
        return self.wheel_top + self.deck_rib_height + self.bottom_deck_thickness

    @property
    def bottom_index_deg(self) -> float:
        """Drum angle that puts a bottom bin square under the chute. Upper 45 deg bins are
        served at multiples of 45 deg; 30 deg bins sit half a slot off that on the grid."""
        angle = self.bottom_bin_angle
        centre = (GRID_ORIGIN_DEG + angle / 2) % angle
        return angle - centre if centre > angle / 2 else -centre

    # base stack: feet, extrusion, 6 mm board, 10 mm turntable, wheel (belt + 7 mm)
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
        return self.wheel_z + self.belt_width + 7.0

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
    def window_sill_above_bin(self) -> float:
        """Top of the lip where it leaves the chute."""
        drop = (self.chute_x - self.chute_outer / 2 - self.lip_tip_x) * tan(radians(self.lip_slope))
        return self.bin_front_height + self.lip_clearance + self.lip_thickness + drop + 0.3

    @property
    def feeder_plate_top(self) -> float:
        """The closed top flap ends flush with the feeder plate."""
        hinge = self.level_z(1) + self.window_sill_above_bin + self.chute_wall / 2
        return ceil(hinge + self.flap_length)

    @property
    def reduction(self) -> float:
        return self.wheel_teeth / self.pulley_teeth

    def with_(self, **changes) -> "SorterConfig":
        return replace(self, **changes)


PRESETS = {"c1_c4": SorterConfig(), "helical": SorterConfig(feeder="helical")}


def polar(radius: float, angle_deg: float) -> tuple[float, float]:
    return radius * cos(radians(angle_deg)), radius * sin(radians(angle_deg))
