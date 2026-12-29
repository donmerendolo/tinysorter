"""What is no part of the machine: space that is claimed for what Phase 1 leaves out, and probes that show the way of a piece.

Both stand in the frame of the machine and never move. Every probe is drawn for the pose that serves it: its bin square to the chute and its flap open.
"""

from math import ceil, cos, pi, radians, sin, tan

from build123d import Compound, Location, Pos, Rot, Solid, Vector

from .channels import exit_arc
from .core import box, group, part
from .params import BEAM, SorterConfig

PSU_SIZE, PSU_PLUG = (35.0, 67.0, 167.0), 15.0  # certified external 24 V 120 W supply, upright, and the room for its plugs above and below
# All of them stand side by side along the inside of the frame at +Y, outside the drum, and are placed from the outer faces of the frame at -X and +Y
PSU_AT = (63.5, 145.0)  # its middle from -X, beside the post, and z
BAY = (45.0, 110.0, 230.0, 32.0, 295.0)  # of SKR Pico, 24 to 6 V converter, PCA9685, master switch and USB-C: depth from +Y, both ends from -X, and z
WIRES = (145.0, 35.0, 44.0, 20.0)  # cable corridor over it, clear of the top beam and beside C3: its middle from -X and from +Y, length and width. A USB-A plug passes
WIRES_UP = 60.0  # it ends this far over the feeder plate
SERVO = (11.0, 10.0, 57.0)  # of an MG995 and its linkage: behind the hinge, beyond the axis of the servo, and out from the -Y side of the chute, into the machine
SERVO_AXIS = (31.2, 18.0)  # from the hinge of flap 2
SERVO_1 = (18.0, 38.0, 10.5)  # flap 1 turns by 92 deg, too far for that linkage, so the MG995 sits on its hinge: from there to the ears at both ends, and half its width
PULL_OUT, LIFT = 175.0, 5.0  # how far the corridor of the bins goes on in front of the frame, and how much a bin is lifted
PLAY = 0.1  # a ball is carried this far off every surface it rolls on


def build_keepouts(cfg: SorterConfig) -> Compound:
    x0, y1 = cfg.frame_x[0], cfg.frame_y[1]
    (deep, wide, high), (x, z) = PSU_SIZE, PSU_AT
    psu = box(x0 + x - wide / 2, x0 + x + wide / 2, y1 - deep, y1, z - high / 2 - PSU_PLUG, z + high / 2 + PSU_PLUG)
    out, near, far, z0, z1 = BAY
    u, v, along, across = WIRES
    u, v = x0 + u, y1 - v
    servos = []
    for level in range(1, cfg.levels):
        (hx, hz), side = cfg.hinge(level), cfg.half_width(level) + cfg.chute_wall
        back, front, low, high = (-SERVO_1[0], SERVO_1[1], -SERVO_1[2], SERVO_1[2]) if level == 1 else (-SERVO[0], SERVO_AXIS[0] + SERVO[1], -7, SERVO_AXIS[1] + 38)
        servo = box(hx + back, hx + front, -side - SERVO[2], -side, hz + low, hz + high)
        servos.append(part(Rot(0, 0, cfg.chute_angle) * servo, f"keepout_servo_{level}", "keepout_servo"))
    half = cfg.bin_outer_radius * sin(radians(180 / cfg.bin_counts[0])) + 4
    pull = box(-half, half, cfg.frame_y[0] - PULL_OUT, -cfg.drum_outer_radius - 1, cfg.level_z(cfg.levels), cfg.level_z(1) + cfg.wall_height(1) + LIFT)
    return group("keepouts", [
        part(psu, "keepout_psu", "keepout_psu"), part(box(x0 + near, x0 + far, y1 - out, y1, z0, z1), "keepout_electronics", "keepout_elec"),
        part(box(u - along / 2, u + along / 2, v - across / 2, v + across / 2, z1, cfg.feeder_plate_top + WIRES_UP), "keepout_wiring", "keepout_wire"),
        group("keepout_servos", servos), part(pull, "keepout_bin_pullout", "keepout_access")])


# Probes ----------------------------------------------------------------------------

def _resample(points, step: float) -> list[Vector]:
    """Points along a polyline, no more than `step` apart."""
    out = [points[0]]
    for a, b in zip(points, points[1:]):
        n = max(1, ceil((b - a).length / step))
        out += [a + (b - a) * (i / n) for i in range(1, n + 1)]
    return out


def ball_size(cfg: SorterConfig, level: int) -> float:
    return cfg.ball_lower if level == cfg.levels else cfg.ball_upper


def ball_path(cfg: SorterConfig, level: int, diameter: float, step: float = 4.0) -> list[Vector]:
    """Centre of a ball, in the machine, that falls down the middle of the throat on flap 1. Into level 1 it rolls inwards down the open flap and on over the
    lip. Else it rolls outwards down the resting one and off its hinge into the middle of the shaft, straight down that, and
    then down a ramp, open flap 2 and lip in one line. It tips over the lip and drops to the floor of its bin."""
    r, a, last = diameter / 2 + PLAY, radians(cfg.ramp_deg), level == cfg.levels
    x_tip, z_tip = cfg.lip(level)
    rise = 0.0 if last or level == 1 else 1.0  # of the sliding face of flap 2 over the line of the lip
    tip, normal = Vector(x_tip, 0, z_tip + rise), Vector(-sin(a), 0, cos(a))
    edge = tip + normal * r

    def on_ramp(x):
        return edge.Z + (x - edge.X) * tan(a)

    (hx, hz), (x0, _, x1, _) = cfg.hinge(1), cfg.throat
    lean = radians(cfg.flap_1_open if level == 1 else cfg.flap_1_rest)
    way, away = -1 if level == 1 else 1, r + cfg.flap_barrel  # the way it rolls, and how far its centre is from the middle of the flap

    def on_flap_1(x):
        return hz + away / cos(lean) - way * (x - hx) * tan(lean)

    top = (x0 + x1) / 2
    path = [Vector(top, 0, cfg.feeder_plate_top + r), Vector(top, 0, on_flap_1(top))]
    if level == 1:
        kink = (on_flap_1(0) - on_ramp(0)) / (tan(a) - tan(lean))  # where it meets the lip
        path += [Vector(kink, 0, on_ramp(kink)), edge]
    else:
        x_drop = (cfg.hinge(cfg.levels - 1)[0] + cfg.flap_barrel + cfg.chute_far) / 2  # the middle of what the barrels leave free
        path += [Vector(x_drop, 0, on_flap_1(x_drop)), Vector(x_drop, 0, on_ramp(x_drop)), edge]
    path += [tip + Vector(-r * sin(b), 0, r * cos(b)) for b in (a + (pi / 2 - a) * k / 12 for k in range(1, 13))]
    path.append(Vector(path[-1].X, 0, cfg.level_z(level) + cfg.cardboard + r))
    return _resample([Vector(*cfg.from_chute(p.X, p.Y), p.Z) for p in path], step)


def beam_at(cfg: SorterConfig, x: float, z: float, turn: float = 0.0, y: float = 0.0) -> Solid:
    """A 1 x 15 beam that lies flat with its middle at x and y in the frame of the chute, turned there about the vertical."""
    long, wide, high = BEAM
    return Rot(0, 0, cfg.chute_angle) * Pos(x, y, z) * Rot(0, 0, turn) * box(-long / 2, long / 2, -wide / 2, wide / 2, 0, high)


def beam_drop(cfg: SorterConfig, turn: float, step: float = 8.0) -> list[Vector]:
    """Middle of the underside of a flat 1 x 15 beam, in the frame of the chute, on its way from beside the rotor of C4 to the floor of bin 1. It is never turned:
    straight down on the open flap 1, inwards down that and the ramp with its outermost corner, over the lip, and straight down into the bin. `turn` is one of
    `cfg.beam_turns`."""
    a, r, (hx, hz), (x, over, y, out) = radians(cfg.flap_1_open), cfg.flap_barrel, cfg.hinge(1), cfg.beam_drop(turn)

    def lies(at):  # height of what is under that corner: the face of the flap, or the ramp
        return max(hz + r / cos(a) + (at + out - hx) * tan(a), cfg.ramp_z(1, at + out)) + PLAY

    slide = [Vector(at, y, lies(at)) for at in (x, hx - out - r * sin(a), over) if at <= x]  # it may come down on the ramp already
    return _resample([Vector(x, y, cfg.feeder_plate_top + 20), *slide, Vector(over, y, cfg.level_z(1) + cfg.cardboard + PLAY)], step)


def build_probes(cfg: SorterConfig) -> Compound:
    x, y = cfg.beam_entry
    entry = beam_at(cfg, x, cfg.feeder_plate_top - BEAM[2], cfg.c4_exit - 90, y)
    inside = []  # where a beam comes to lie that is not turned on its way down
    for turn, name in zip(cfg.beam_turns, ("probe_beam_1x15_bin1", "probe_beam_1x15_bin1_across")):
        spot = beam_drop(cfg, turn)[-1]
        inside.append(part(beam_at(cfg, spot.X, cfg.level_z(1) + cfg.cardboard, turn, spot.Y), name, "flow_beam"))
    top = cfg.feeder_plate_top
    nodes = [part(Pos(0, 0, top) * exit_arc(cfg, z0=max(cfg.throat[1::2]) - top, z1=cfg.channel_height), "probe_c4_exit_arc", "flow_arc"),
             part(entry, "probe_beam_1x15_entry", "flow_beam"), *inside]
    for level in range(1, cfg.levels + 1):
        size, name = ball_size(cfg, level), "probe_ball_last" if level == cfg.levels else f"probe_ball_L{level}"
        path = ball_path(cfg, level, size)
        spots = [path[round(k * (len(path) - 1))] for k in (0.3, 0.65, 1.0)]  # in the shaft, on the ramp, in the bin
        nodes.append(group(name, [part(Solid.make_sphere(size / 2).moved(Location(p)), "ball", "flow_ball") for p in spots]))
    return group("flow_probes", nodes)
