"""Feeder envelopes above the plate. These are space claims, not printable parts.

Channel positions were measured once from the public Sorter V2 assembly and are kept
here as plain numbers, so the package never needs the original CAD files. Local frame:
origin on the chute centre line at the top of the feeder plate.
"""

from math import cos, radians, sin, tan

from build123d import (
    Axis, Circle, Compound, Cone, Helix, Location, Plane, Pos, Rectangle, RigidJoint, Rot, SweepFrame, Vector,
    extrude, make_hull, sweep,
)

from .core import MID, MIN, PROFILE_2020, box, cyl, extrusion, group, part, polygon, prism, tube
from .params import SorterConfig, polar

# Channel centre relative to the point where C4 drops its pieces, and base height, mm
V2_CHANNELS = {
    "C1": ((-155.7, -104.5), 240.0),
    "C2": ((-232.0, 80.9), 160.0),
    "C3": ((-73.2, 203.0), 80.0),
    "C4": ((85.3, 80.2), 0.0),
}
LEG_ANGLES = {"C1": (-18, 72, -108), "C2": (150, -32, -152), "C3": (60, 132, -108), "C4": ()}
MOTOR_SPOTS = {"C1": (55, -60), "C2": (55, -60), "C3": (55, 60), "C4": (150, 60)}  # r, angle


def channel_center(cfg: SorterConfig, name: str) -> Vector:
    (x, y), z = V2_CHANNELS[name]
    p = Vector(x, y, 0).rotate(Axis.Z, cfg.feeder_rotation)
    return Vector(p.X, p.Y, z)


def _channel(cfg: SorterConfig, name: str, drop: Vector, lamp: bool) -> Compound:
    c = channel_center(cfg, name)
    r, h, z = cfg.channel_od / 2, cfg.channel_height, c.Z
    stator = tube(r, r - 3, z, z + h, c.X, c.Y) + cyl(r - 1, z, z + 3, c.X, c.Y)
    angle = (drop - Vector(c.X, c.Y, 0)).get_signed_angle(Vector(1, 0, 0), Vector(0, 0, -1))
    if name == "C4":
        opening = box(-44, 44, -44, 44, -1, h + 1)
    else:
        opening = Pos(c.X, c.Y, 0) * Rot(0, 0, angle) * box(99.5, r + 2, -36, 36, z - 1, z + h + 1)
    stator = (stator - opening).solids().sort_by(lambda s: s.volume)[-1]
    rotor = cyl(99, z + 10, z + 18, c.X, c.Y) + Pos(c.X, c.Y, z + 18) * Cone(
        40, 12, 22, align=(MID, MID, MIN))
    parts = [part(stator, f"{name}_stator", "feeder"),
             part(rotor, f"{name}_rotor", "feeder_rotor")]
    for a in LEG_ANGLES[name]:
        x, y = polar(100, a)
        parts.append(part(cyl(9, 0, z, c.X + x, c.Y + y), f"{name}_leg", "feeder"))
    mr, ma = MOTOR_SPOTS[name]
    x, y = polar(mr, ma)
    top = z if z else 40.0
    parts.append(part(box(c.X + x - 21, c.X + x + 21, c.Y + y - 21, c.Y + y + 21, top - 40, top),
                      f"{name}_nema17", "motor"))
    if lamp:
        parts.append(part(tube(75, 55, z + 178, z + 208, c.X, c.Y), f"{name}_camera_ring",
                          "feeder"))
        x, y = polar(r + 7, angle + 180)
        mast = cyl(7, 0, z + 200, c.X + x, c.Y + y)
        arm = Pos(c.X, c.Y, 0) * Rot(0, 0, angle + 180) * box(75, r + 7, -5, 5, z + 185, z + 200)
        parts.append(part(mast + arm, f"{name}_camera_mast", "feeder"))
    return group(name, parts)


def _bulk_cap(cfg: SorterConfig):
    c = channel_center(cfg, "C1")
    z0, z1 = c.Z + cfg.channel_height, cfg.c1_rim_above_plate
    place = Pos(c.X, c.Y, z0)
    shell = place * Cone(118, 123, z1 - z0, align=(MID, MID, MIN))
    shell -= place * Cone(115, 120, z1 - z0, align=(MID, MID, MIN))
    return part(shell, "C1_bulk_cap", "feeder")


def tube_frame(cfg: SorterConfig) -> Plane:
    """Tube axis as local Z from the loading end, local X pointing up."""
    c2 = channel_center(cfg, "C2")
    a = radians(cfg.tube_tilt)
    axis, up = Vector(cos(a), 0, sin(a)), Vector(-sin(a), 0, cos(a))
    exit_bottom = Vector(c2.X - 105, c2.Y, cfg.tube_exit_above_plate)
    low = exit_bottom + up * (cfg.tube_od / 2) - axis * cfg.tube_length
    return Plane(origin=low, x_dir=up, z_dir=axis)


def _helical_loader(cfg: SorterConfig) -> Compound:
    f = tube_frame(cfg)
    r, length, yc = cfg.tube_od / 2, cfg.tube_length, f.origin.Y
    ri = r - cfg.tube_wall
    path = Helix(cfg.helix_pitch, length - 20, ri - cfg.helix_height / 2 - 0.02)
    start = path @ 0
    section = Plane(origin=start, x_dir=(1, 0, 0), z_dir=path % 0) * Rectangle(
        cfg.helix_height, 6)
    helix = Pos(0, 0, 10) * sweep(section, path=path, frame=SweepFrame.FRENET)

    parts = [part(f * tube(r, ri, 0, length), "tube", "pvc"), part(f * helix, "helix", "helix")]

    # Cradle: two tilted rails with four rollers, hinged low and propped high
    y_roll, x_roll = (r + 15) * sin(radians(40)), -(r + 15) * cos(radians(40))
    x_rail = x_roll - 28
    y_arm = y_roll + cfg.ext
    for s in (-1, 1):
        rail_plane = f * Plane(origin=(x_rail, s * y_roll, 40), x_dir=(1, 0, 0), z_dir=(0, 0, 1))
        parts.append(part(extrude(rail_plane * PROFILE_2020, amount=length - 90), "cradle_rail",
                          "aluminium"))
        for z in (90, length - 90):
            y = s * y_roll
            parts.append(part(f * cyl(15, z - 14, z + 14, x_roll, y), "roller", "rubber"))
            bracket = box(x_rail + 10, x_rail + 12, y - 10, y + 10, z - 20, z + 20)
            for z0 in (z - 20, z + 15):
                bracket += box(x_rail + 10, x_roll + 6, y - 8, y + 8, z0, z0 + 5)
            parts.append(part(f * bracket, "roller_bracket", "print"))

    face_x = f.from_local_coords(Vector(-r, 0, 0)).X  # lowest point of the loading end
    low_z = f.from_local_coords(Vector(-r, 0, 0)).Z
    z_floor = low_z + 11
    run = (cfg.hopper_rim_above_plate - z_floor) / tan(radians(30))
    rim_x = face_x - 9 - run
    pivot = f.from_local_coords(Vector(x_rail, 0, 60))
    prop = f.from_local_coords(Vector(x_rail, 0, length - 90))
    for s in (-1, 1):
        y = yc + s * y_arm
        parts.append(extrusion((rim_x - 3, y, 10), "x", -110 - cfg.chute_x - rim_x + 3,
                               "cradle_arm"))
        parts.append(part(box(pivot.X - 15, pivot.X + 15, y - 10, y + 10, 20, pivot.Z + 8),
                          "cradle_hinge", "print"))
        parts.append(extrusion((prop.X, y, 20), "z", prop.Z - 10, "cradle_prop"))

    # Belt around the tube and its motor, on a plate between the rails
    x_motor = x_rail - 40
    loop = make_hull([*Circle(r + 1.6).edges(), *(Pos(x_motor, 0) * Circle(9.6)).edges()])
    loop -= make_hull([*Circle(r + 0.1).edges(), *(Pos(x_motor, 0) * Circle(8.1)).edges()])
    parts.append(part(f * Pos(0, 0, 240) * extrude(loop, amount=6), "tube_belt", "belt"))
    parts.append(part(f * cyl(8, 238, 250, x_motor, 0), "tube_pulley", "aluminium"))
    parts.append(part(f * box(x_motor - 21, x_motor + 21, -21, 21, 255, 295), "tube_nema17",
                      "motor"))
    width = y_roll - cfg.ext / 2
    mount = box(x_motor - 24, x_rail + 8, -width, width, 250, 255) - cyl(11, 249, 256, x_motor, 0)
    parts.append(part(f * mount, "tube_motor_plate", "ply"))

    # Hopper: 30 deg floor narrowing towards the tube, clear of its rotating end
    wide, narrow, top, x_end = 80.0, 50.0, cfg.hopper_rim_above_plate, face_x - 9
    place = Pos(0, yc, 0)
    plan = [(rim_x, -wide), (x_end, -narrow), (x_end, narrow), (rim_x, wide)]
    slab = prism([(rim_x, top), (x_end, z_floor), (x_end, z_floor - 3), (rim_x, top - 3)],
                 Plane.XZ, 200, both=True)
    envelope = f * cyl(r + 2, -2, length)
    parts.append(part(place * (prism(plan, Plane.XY, 200) & slab), "hopper_floor",
                      "ply"))
    for s in (-1, 1):
        wall = prism([(rim_x, s * wide), (x_end, s * narrow), (x_end, s * (narrow + 3)),
                      (rim_x, s * (wide + 3))], Plane.XY.offset(20), top + 35)
        pieces = (place * wall - envelope).solids().sort_by(lambda v: v.volume)
        parts.append(part(pieces[-1], "hopper_side", "ply"))
    front = box(rim_x - 3, rim_x, yc - y_arm - 10, yc + y_arm + 10, 20, top)
    parts.append(part(front, "hopper_front", "ply"))
    return group("helical_loader", parts)


def build_feeder(cfg: SorterConfig) -> Compound:
    names = ("C1", "C2", "C3", "C4") if cfg.feeder == "c1_c4" else ("C2", "C3", "C4")
    children = []
    for i, name in enumerate(names):
        drop = channel_center(cfg, names[i + 1]) if i + 1 < len(names) else Vector(0, 0, 0)
        children.append(_channel(cfg, name, Vector(drop.X, drop.Y, 0), lamp=name != "C1"))
    if cfg.feeder == "c1_c4":
        children.append(group("bulk_cap", [_bulk_cap(cfg)]))
    else:
        children.append(_helical_loader(cfg))
    feeder = group("feeder", children)
    RigidJoint("mount", feeder, Location((0, 0, 0)))
    return feeder
