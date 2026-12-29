"""Stationary 2020 frame, the feeder plate, and the drive on the axis of the drum.

The motor hangs under the feeder plate between both gantry beams, over the hollow core of the drum, and turns it through a coupler, so it carries no
load but torque. The lower bearing is fixed and carries all the weight; in the upper one the journal may slide. How any of it is joined is left to Phase 3.
"""

from build123d import Axis, Compound, Location, Plane, RevoluteJoint, RigidJoint, Solid

from .core import bar, box, cyl, group, part, prism, tube
from .drum import FLAG_LOW, FLAG_R, coupling_z
from .params import SorterConfig

# Upper mount: radius of its neck in the core of the drum, half its size along X and Y under the gantry beams, how far under the plate that head starts,
# clear of a lifted bin, half the pocket of the motor, the floor under the motor, and the radius of the hole in it for the coupler
NECK, HEAD, HEAD_LOW, POCKET, FLOOR, COUPLER_HOLE = 36.0, (48.0, 36.0), 54.0, 23.0, 6.0, 15.0
LOWER_MOUNT = (-28.0, 50.0, 28.0)  # ends of the lower mount along X and half its width


def opening(cfg: SorterConfig) -> list[tuple[float, float]]:
    """Corners of the hole under the exit of C4, in the machine: the shaft of the chute behind the closed flaps, so that nothing falls on a flap, a sill or a bin."""
    a, b, h = cfg.opening_near, cfg.chute_far, cfg.opening_half
    return [cfg.from_chute(*p) for p in ((a, -h), (b, -h), (b, h), (a, h))]


def feeder_plate(cfg: SorterConfig) -> Solid:
    low, high = cfg.under_plate, cfg.feeder_plate_top
    slab = box(*cfg.frame_x, -cfg.frame_y, cfg.frame_y, low, high)
    return part(slab - prism(opening(cfg), Plane.XY.offset(low - 1), high - low + 2), "feeder_plate", "board")


def build_frame(cfg: SorterConfig) -> Compound:
    bars = [bar(start, axis, length, name) for name, start, axis, length in cfg.bars]
    frame = group("frame", [group("aluminum_frame", bars), feeder_plate(cfg)])
    RigidJoint("drive", frame, Location((0, 0, 0)))
    RigidJoint("chute", frame, Location((0, 0, 0), (0, 0, cfg.chute_angle)))
    RigidJoint("feeder", frame, Location((0, 0, cfg.feeder_plate_top)))
    return frame


# Drive -------------------------------------------------------------------------------

def bearing_6204(cfg: SorterConfig, z: float) -> Solid:
    return part(tube(cfg.bearing_od / 2, cfg.bearing_id / 2, z, z + cfg.bearing_width), "bearing_6204", "steel")


def index_sensor(cfg: SorterConfig) -> Solid:
    """Slotted optical switch on the lower mount. The flag under the lowest shelf passes through its 5 mm slot once a turn."""
    r, low = FLAG_R, cfg.level_z(cfg.levels) - cfg.deck_ply - FLAG_LOW
    body = box(r - 8, r + 8, -3.2, 3.2, cfg.bottom_bearing_z, low + 6) - box(r - 2.5, r + 2.5, -4, 4, low - 2, low + 7)
    return part(body, "index_sensor", "sensor")


def upper_mount(cfg: SorterConfig) -> Solid:
    """Turret under both gantry beams: a head round the motor, and a neck down the core of the drum that ends in the seat of the upper bearing."""
    under, seat = cfg.under_plate, cfg.top_bearing_z
    x, y = HEAD
    body = cyl(NECK, seat, under - HEAD_LOW) + box(-x, x, -y, y, under - HEAD_LOW, under - cfg.ext)
    body -= cyl(cfg.bearing_od / 2, seat - 1, under - cfg.pg5_length - FLOOR) + cyl(COUPLER_HOLE, seat, under)
    return part(body - box(-POCKET, POCKET, -POCKET, POCKET, under - cfg.pg5_length, under), "upper_mount", "print")


def build_drive(cfg: SorterConfig) -> Compound:
    """Stationary half of the drive; its revolute joint carries the drum."""
    under = cfg.under_plate
    face = under - cfg.pg5_length
    x0, x1, half = LOWER_MOUNT
    drive = group("shaft_and_drive", [
        part(box(-21, 21, -21, 21, face, under), "nema17_pg5", "gearmotor"),
        part(cyl(12.5, coupling_z(cfg), face), "drive_coupler", "aluminium"),
        bearing_6204(cfg, cfg.bottom_bearing_z), bearing_6204(cfg, cfg.top_bearing_z),
        part(box(x0, x1, -half, half, cfg.base_top, cfg.bottom_bearing_z), "lower_mount", "print"),
        upper_mount(cfg),
        index_sensor(cfg)])
    RigidJoint("mount", drive, Location((0, 0, 0)))
    RevoluteJoint("drum_axis", drive, axis=Axis.Z, angular_range=(-360, 360))
    return drive
