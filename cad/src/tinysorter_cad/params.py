"""Every dimension that drives the model, in millimetres and degrees.

World frame: the drum axis is +Z through the origin, the floor is z = 0 and the
drop chute stands on the +X side.
"""

from dataclasses import dataclass, replace
from math import asin, atan2, ceil, cos, degrees, hypot, radians, sin, tan

SLOT_DEG = 15.0  # 24-slot modular grid
GRID_ORIGIN_DEG = 0.0  # a grid line, in the frame of the drum: square to a face of the 2020 shaft
UPPER_BIN_ANGLES = (45, 60, 90)  # at radius 180 a 30 deg mouth is narrower than the chute
BOTTOM_BIN_ANGLES = (30, 45, 60, 90)  # at radius 300 it is wide enough
FEEDERS = {"c1_c4": "V2 C1–C4", "stave_helical": "Stave helix (removable cap)"}
ELECTRONICS_CONFIGS = {"none": "None", "laptop_5axis": "Laptop + 5-axis", "opi_5axis": "Orange Pi 5 + 5-axis",
                       "minipc_5axis": "Mini-PC + 5-axis", "opi_dual_pico": "OPi 5 + 2× SKR Pico"}  # what is on `electronics_plate`
CROSS_BEAM = 70.0  # y of the two beams under the base board
MOTOR_POSITIONS = ("bottom",)  # low centre of gravity, and the top shaft end stays free


@dataclass(frozen=True)
class SorterConfig:
    feeder: str = "c1_c4"  # one of FEEDERS
    electronics: str = "laptop_5axis"  # one of ELECTRONICS_CONFIGS

    # Sheet and fits
    ply: float = 3.0
    joint_fit: float = 0.15  # clearance per side in tab-and-slot joints that are glued
    dry_fit: float = 0.08  # and in those that are only screwed: stands, sub-plate, cartridge, drill template
    kerf: float = 0.15  # laser kerf width, compensated in the DXF only

    # Levels and bins
    upper_bin_angles: tuple[int, ...] = (45, 45)  # one entry per upper level, top first; 3 also fit
    bottom_bin_angle: int = 30
    level_pitch: float = 194.0
    lowest_upper_z: float = 264.0  # underside of the bins on the lowest upper level
    drum_outer_radius: float = 180.0
    bin_gap: float = 1.0  # between neighbouring bins
    slot_ligament: float = 4.5  # wood left outside a through slot in a bin wall
    bin_side_height: float = 134.0
    bin_back_height: float = 128.0
    bin_front_height: float = 96.0
    # More lean shortens the flat base and the volume. Less lean pushes the front of the bin
    # above into the mouth below it: 2 deg less costs about 13 mm of level pitch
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
    hub_step_z: float = 14.0  # underside of the step: the back wall still bears on it when a bin is lifted by 10.5 mm
    bin_back_apothem: float = 72.0
    hook_ring_radius: float = 71.5
    hook_drop: float = 10.0  # vertical retention
    hook_arm_height: float = 10.0
    hook_lift_play: float = 0.5
    # Left and right hook; staggered so that every bridge of wood in the ring is >= 6.5 mm
    hook_radii: tuple[tuple[float, float], tuple[float, float]] = ((57.5, 64.4), (43.2, 50.1))
    # Clamp collars on the 2020 shaft, one under the ledge and one under the hook ring
    collar_radius: float = 22.0
    collar_height: float = 11.5

    # Bottom ring
    bottom_ring_outer_radius: float = 300.0
    bottom_ring_back_apothem: float = 150.0
    bottom_wall_height: float = 118.0
    bottom_divider_height: float = 101.0
    bottom_deck_thickness: float = 6.0
    deck_rib_height: float = 12.0
    deck_rib_width: float = 6.0
    # Locating rings on the deck. Their wide parts fit under the raised bin floors, their
    # necks pass under notches in the side walls, and tabs of the ribs key them to the deck
    locator_width: float = 16.0
    locator_play: float = 0.5
    locator_neck: float = 12.0
    locator_tab: float = 5.0  # length of a rib tab along the radius
    locator_bins: int = 2  # bins per ring segment

    # Chute
    chute_inner: float = 90.0
    chute_wall: float = 3.0
    chute_drum_clearance: float = 6.0
    chute_bottom_overlap: float = 12.0
    # Butt joint between the upper chute and its lower cuff, below the lowest sill. High enough
    # for the upper walls of two levels to fit a 400 mm bed
    chute_joint_drop: float = 9.0
    chute_ring_clearance: float = 3.0  # least gap between chute corners and bottom front wall
    lip_overlap: float = 10.5
    flap_tip_gap: float = 2.0  # at least, from the closed top flap to the feeder plate; thinner than any LEGO plate
    lip_clearance: float = 5.2  # vertical gap between the lip and the bin rim
    lip_slope: float = 40.0  # close to the 41.6 deg of the open flap, so nothing stalls on it
    flap_length: float = 124.0  # above the hinge
    flap_nose: float = 4.0  # below the hinge; laps over the lip when the flap is open
    flap_side_gap: float = 0.5  # per side; thinner than the thinnest LEGO panel
    flap_barrel: float = 3.0  # radius round its two pivots
    rod_diameter: float = 3.0
    bushing_diameter: float = 7.0  # flanged 3 x 7 bushing, or a 683ZZ bearing
    crank_radius: float = 16.0  # servo horn and crank arm alike: a parallelogram linkage
    servo_offset: float = 45.0  # from the hinge to the servo axis; also the pushrod length
    hood_clearance: float = 5.0  # to the bins of the level above
    hood_mouth: float = 66.5  # from the lip tip to the end of the roof
    hood_reach_radius: float = 95.0  # cheeks and visor shelter the bin mouth down to here
    visor_lift: float = 6.2  # from the tops of the bins to the lower end of the visor

    # Frame, shaft and drive
    ext: float = 20.0
    feet: float = 68.0  # 56 mm casters and the two 6 mm corner plates over them; 22 with 10 mm rubber feet instead
    frame_half: float = 320.0  # centre line of the posts
    feeder_plate_thickness: float = 9.0
    bearing_id: float = 35.0  # 6807, one at either end of the shaft
    bearing_od: float = 47.0
    bearing_width: float = 7.0
    thrust_od: float = 52.0  # 51107, with the same bore as the 6807: it carries the drum
    thrust_height: float = 12.0
    wheel_teeth: int = 188
    pulley_teeth: int = 20
    belt_width: float = 10.0
    belt_rating_n_per_mm: float = 111 / 25.4  # working tension of 2 mm GT2, 25 lb per inch
    motor_position: str = "bottom"
    motor_offset: float = 262.0
    belt_lift: float = 5.5  # from the underside of the drive wheel, whose foot is 3 mm thick, to the belt
    belt_slot_travel: float = 9.0  # each way, along the line from the drum to the motor
    motor_shift: float = 0.0  # where the motor sits in its slots, positive away from the drum

    # Homing: AS5600 over a magnet on the shaft end, slotted optical sensor as a reference
    magnet_diameter: float = 8.0  # diametrically magnetised; wide, for radial tolerance
    magnet_height: float = 2.5
    magnet_gap: float = 1.5  # magnet face to chip; the datasheet asks for 0.5 to 3
    index_flag_radius: float = 109.0

    # Loads
    lego_density_kg_l: float = 0.26
    repose_deg: float = 25.0
    nema17_holding_nm: float = 0.4  # of all five steppers, the drum's included
    dynamic_torque_fraction: float = 0.5
    friction_nm: float = 0.2

    # V2 feeder envelope (channel positions measured from the public V2 assembly)
    channel_od: float = 240.0
    channel_height: float = 69.0
    channel_drop: float = 80.0
    c1_rim_above_plate: float = 505.0

    # Both feeders have C4, C3 and C2 in the same places. Bearings, seen from above: chute to C4, C4 to C3, C3
    # to C2. Distances stay those of V2. Chosen by a search over the bearings and the heading of the tube: every part
    # over the plate, 215 to 285 deg of travel round each channel, and the side at -X left free.
    chain_bearings: tuple[float, float, float] = (93.0, 154.0, 250.0)
    c1_bearing: float = 305.0  # from C2 to C1

    # Mouth of the lift-off cartridge
    tube_heading: float = 138.0  # plan direction in which the tube climbs towards C2
    tube_tilt: float = 28.0
    tube_exit_above_plate: float = 251.0
    tube_exit_radius: float = 90.0  # lower lip of the mouth, from the C2 axis: over C2, and 80 mm pass under its camera

    # Loads of the cartridge
    repose_moving_deg: float = 40.0  # LEGO in a turning drum rides up to here
    cartridge_litres: float = 2.2  # that still tumble freely; brim-full it holds more

    def __post_init__(self):
        if self.feeder not in FEEDERS:
            raise ValueError(f"unknown feeder {self.feeder!r}")
        if self.electronics not in ELECTRONICS_CONFIGS:
            raise ValueError(f"unknown electronics {self.electronics!r}")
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
    def chute_opening(self) -> float:
        """Side of the square hole in the feeder plate: flush with the inside of the chute, whose walls end under the plate."""
        return self.chute_inner + 1.0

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
    def deck_ply(self) -> float:
        """The 6 mm birch of the deck, also used for the stands and the sub-plate of the feeder."""
        return self.bottom_deck_thickness

    @property
    def deck_top(self) -> float:
        return self.wheel_top + self.deck_rib_height + self.bottom_deck_thickness

    # Drum angles that put a bin square under the chute. At 0 deg a wall points at the chute, on
    # every level, and so does a face of the shaft: bin number 1 is served by turning back by
    # half its angle, and each bin after it by turning back a whole angle more.

    @property
    def upper_index_deg(self) -> float:
        """For the bins of the top level: -22.5 with 45 deg bins."""
        return -GRID_ORIGIN_DEG - self.upper_bin_angles[0] / 2

    @property
    def bottom_index_deg(self) -> float:
        """For the bins of the bottom ring: -15 with 30 deg bins."""
        return -GRID_ORIGIN_DEG - self.bottom_bin_angle / 2

    # base stack: casters and corner plates, extrusion, 6 mm board, 10 mm for the foot of the bottom bearings, wheel (belt + 9 mm)
    @property
    def base_top(self) -> float:
        return self.feet + self.ext

    @property
    def board_top(self) -> float:
        """Top of the base board, on which the thrust bearing lies."""
        return self.base_top + 6.0

    @property
    def wheel_z(self) -> float:
        return self.board_top + 10.0

    @property
    def wheel_top(self) -> float:
        return self.wheel_z + self.belt_width + 9.0

    @property
    def belt_z(self) -> tuple[float, float]:
        """Both edges of the belt."""
        return self.wheel_z + self.belt_lift, self.wheel_z + self.belt_lift + self.belt_width

    @property
    def chute_bottom_z(self) -> float:
        rim = self.deck_top + self.bottom_wall_height
        return rim - self.chute_bottom_overlap if self.direct_drop else rim + 4

    @property
    def flap_open_angle(self) -> float:
        """Rotation from closed at which the tip rests on the outer chute wall."""
        r = self.flap_barrel
        reach = self.chute_inner + r - 0.3
        return degrees(asin(reach / hypot(self.flap_length, r)) - atan2(r, self.flap_length))

    @property
    def flap_slope(self) -> float:
        """Slope of the sliding face of an open flap, which is a thin wedge."""
        return 90.0 - self.flap_open_angle - degrees(atan2(self.flap_barrel, self.flap_length))

    @property
    def hinge_radius(self) -> float:
        """A closed flap ends flush with the inside of the chute."""
        return self.chute_x - self.chute_inner / 2 - self.flap_barrel

    @property
    def lip_tip_x(self) -> float:
        """Radius of the lip tip: it overlaps the 45 deg front wall by lip_overlap."""
        return (self.drum_outer_radius - self.slot_ligament) * cos(radians(22.5)) - self.lip_overlap

    @property
    def lip_tip_z(self) -> float:
        """Top of the lip at its tip, above the bins. The lip is a square-cut 3 mm board."""
        return self.bin_front_height + self.lip_clearance + self.ply * cos(radians(self.lip_slope))

    @property
    def lip_root(self) -> tuple[float, float]:
        """Radius and height above the bins of the top edge of the lip. The nose of the flap just
        clears it as it swings past, and comes to rest above and beyond it: a shingle."""
        x = self.hinge_radius - self.flap_barrel - 0.3
        return x, self.lip_tip_z + (x - self.lip_tip_x) * tan(radians(self.lip_slope))

    @property
    def hinge_above_bin(self) -> float:
        return self.lip_root[1] + self.flap_nose + 0.2

    @property
    def feeder_plate_top(self) -> float:
        """The closed top flap ends just below the feeder plate, so C4 lies a whole plate and that gap over it."""
        return ceil(self.level_z(1) + self.hinge_above_bin + self.flap_length) + self.flap_tip_gap + self.feeder_plate_thickness

    @property
    def under_plate(self) -> float:
        return self.feeder_plate_top - self.feeder_plate_thickness

    @property
    def reduction(self) -> float:
        return self.wheel_teeth / self.pulley_teeth

    def with_(self, **changes) -> "SorterConfig":
        return replace(self, **changes)


PRESETS = {name: SorterConfig(feeder=name) for name in FEEDERS}


def polar(radius: float, angle_deg: float) -> tuple[float, float]:
    return radius * cos(radians(angle_deg)), radius * sin(radians(angle_deg))
