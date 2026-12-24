"""Feeder envelopes above the plate. These are space claims, not printable parts.

Channel positions were measured once from the public Sorter V2 assembly and are kept
here as plain numbers, so the package never needs the original CAD files. The helical variant
keeps V2's channels, drops and centre distances but swings the chain round the plate to make
room for the tube. Local frame: origin on the chute centre line at the top of the feeder plate.
"""

from math import cos, hypot, radians, sin

from build123d import (
    Axis, Box, Compound, Cone, Face, Helix, Location, Plane, Pos, Rectangle, RigidJoint, Rot,
    Shell, Solid, Spline, SweepFrame, Vector, Wire, extrude, sweep,
)

from .core import MID, MIN, PROFILE_2020, box, cyl, group, part, prism, tube
from .params import SorterConfig, polar

# Channel centre relative to the point where C4 drops its pieces, and base height, mm
V2_CHANNELS = {
    "C1": ((-155.7, -104.5), 240.0),
    "C2": ((-232.0, 80.9), 160.0),
    "C3": ((-73.2, 203.0), 80.0),
    "C4": ((85.3, 80.2), 0.0),
}
# Support legs at 100 mm radius, chosen clear of the lower channels, per variant
LEG_ANGLES = {
    "c1_c4": {"C1": (-18, 72, -108), "C2": (150, -32, -152), "C3": (60, 132, -108), "C4": ()},
    "helical": {"C2": (77, 197, -83), "C3": (39, 129, 219), "C4": ()},
}
MOTOR_SPOTS = {"C1": (55, -60), "C2": (55, -60), "C3": (55, 60), "C4": (150, 60)}  # r, angle


def _v2_step(a: str, b: str | None) -> float:
    """Centre distance between two chained V2 channels, or from a channel to its drop point."""
    (xa, ya), _ = V2_CHANNELS[a]
    (xb, yb), _ = V2_CHANNELS[b] if b else ((0, 0), 0)
    return hypot(xa - xb, ya - yb)


def channel_center(cfg: SorterConfig, name: str) -> Vector:
    (x, y), z = V2_CHANNELS[name]
    if cfg.feeder == "helical":
        p, after = Vector(0, 0, 0), None
        for step, bearing in zip(("C4", "C3", "C2"), cfg.helical_bearings):
            p += Vector(*polar(_v2_step(step, after), bearing), 0)
            if step == name:
                break
            after = step
    else:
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
    for a in LEG_ANGLES[cfg.feeder][name]:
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
    return group(name.lower(), parts)


def _bulk_cap(cfg: SorterConfig):
    c = channel_center(cfg, "C1")
    z0, z1 = c.Z + cfg.channel_height, cfg.c1_rim_above_plate
    place = Pos(c.X, c.Y, z0)
    shell = place * Cone(118, 123, z1 - z0, align=(MID, MID, MIN))
    shell -= place * Cone(115, 120, z1 - z0, align=(MID, MID, MIN))
    return part(shell, "C1_bulk_cap", "feeder")


# Helical cartridge ---------------------------------------------------------

def tube_frame(cfg: SorterConfig) -> Plane:
    """Tube axis as local Z from the closed end, local X pointing up, square to the axis."""
    c2, h, a = channel_center(cfg, "C2"), radians(cfg.tube_heading), radians(cfg.tube_tilt)
    ahead = Vector(cos(h), sin(h), 0)
    axis = ahead * cos(a) + Vector(0, 0, sin(a))
    up = ahead * -sin(a) + Vector(0, 0, cos(a))
    lower_lip = Vector(c2.X, c2.Y, cfg.tube_exit_above_plate) - ahead * cfg.tube_exit_radius
    low = lower_lip + up * (cfg.tube_od / 2) - axis * cfg.tube_length
    return Plane(origin=low, x_dir=up, z_dir=axis)


def _cartridge(cfg: SorterConfig) -> Compound:
    """Tube, helix and flat bottom cap: one unit that just rests on the cradle. Stood on its
    cap on a table it is a bucket; its open mouth is both the filling and the exit end."""
    f, r, length = tube_frame(cfg), cfg.tube_od / 2, cfg.tube_length
    ri, plug = r - cfg.tube_wall, 20.0
    path = Helix(cfg.helix_pitch, length - plug - 20, ri - cfg.helix_height / 2 - 0.02,
                 lefthand=cfg.helix_lefthand)
    section = Plane(origin=path @ 0, x_dir=(1, 0, 0), z_dir=path % 0) * Rectangle(
        cfg.helix_height, 6)
    helix = Pos(0, 0, plug + 10) * sweep(section, path=path, frame=SweepFrame.FRENET)
    cap = cyl(r, -cfg.cap_thickness, 0) + tube(ri - 0.1, ri - 4, -1, plug)
    return group("helical_cartridge", [
        part(f * tube(r, ri, 0, length), "tube", "pvc"),
        part(f * helix, "helix", "helix"),
        part(f * cap, "bottom_cap", "print_flap"),
    ])


def _cradle(cfg: SorterConfig) -> Compound:
    """Two rubber rollers under the tube, one of them driven, and an end-stop roller under the
    cap. Nothing reaches above the rollers, so the cartridge lifts straight off."""
    f = tube_frame(cfg)
    r, rr = cfg.tube_od / 2, cfg.roller_radius
    a, away = radians(cfg.roller_contact_deg), r + rr + 0.02
    xs, ys = -away * cos(a), away * sin(a)  # roller axis
    z0, z1 = cfg.roller_span
    yokes = ((z0 - 17, z0 - 5), (z1 + 5, z1 + 17))
    yoke_parts, rails, shafts, bearings, rollers, drive, stop = ([] for _ in range(7))

    # World height as a function of tube coordinates, to stand the parts on the plate
    o, tilt = f.origin.Z, radians(cfg.tube_tilt)

    def x_at(height, z):
        return (height - o - z * sin(tilt)) / cos(tilt)

    rail_x = -r - 17
    for k, (za, zb) in enumerate(yokes):
        foot = x_at(0, zb if k else za) if k else max(x_at(0, za), -130)
        half = [(0, -r - 5), (50, -93), (72, -80), (97, -80), (97, -128)]
        half += [(45, -150), (45, foot)] if k else [(97, foot)]
        outline = [*half, *((-y, x) for y, x in reversed(half[1:]))]
        yoke = prism([(x, y) for y, x in outline], Plane.XY.offset(za), zb - za)
        for s in (-1, 1):
            yoke -= cyl(11.05, za - 1, zb + 1, xs, s * ys)
        if k:  # trim the tilted foot flush with the plate
            yoke = (f * yoke) & Pos(0, 0, 150) * Box(4000, 4000, 300)
            yoke_parts.append(part(yoke, "yoke_high", "board"))
        else:
            yoke_parts.append(part(f * yoke, "yoke_low", "board"))
        for s in (-1, 1):
            race = tube(11, 4, za + 2.5, za + 9.5, xs, s * ys)
            bearings.append(part(f * race, "bearing_608", "steel"))
    for s in (-1, 1):
        rail = f * Plane(origin=(rail_x, s * 33, yokes[0][1]), x_dir=(1, 0, 0), z_dir=(0, 0, 1))
        rails.append(part(extrude(rail * PROFILE_2020, amount=yokes[1][0] - yokes[0][1]),
                          "cradle_rail", "aluminium"))
        shaft = cyl(4, yokes[0][0], yokes[1][1] + (12 if s > 0 else 2), xs, s * ys)
        shafts.append(part(f * shaft, "roller_shaft", "steel"))
        rollers.append(part(f * tube(rr - 4, 4, z0, z1, xs, s * ys), "roller_core", "print"))
        rollers.append(part(f * tube(rr, rr - 4, z0, z1, xs, s * ys), "friction_roller", "rubber"))

    # NEMA 17 on the axis of the roller away from C3, turned so that a flat faces the tube
    zm = yokes[1][1] + 16
    place = Pos(xs, ys) * Rot(0, 0, cfg.roller_contact_deg * -1)
    motor = place * box(-21.1, 21.1, -21.1, 21.1, zm, zm + 40)
    drive.append(part(f * motor, "roller_nema17", "motor"))
    drive.append(part(f * (place * tube(9.5, 4, yokes[1][1] + 3, zm - 1)), "roller_coupler",
                      "aluminium"))
    for sx, sy in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        post = place * cyl(3, yokes[1][1], zm, sx * 15.5, sy * 15.5)
        drive.append(part(f * post, "motor_standoff", "aluminium"))

    # End stop: a 608 bearing rolls on the flat cap, on a pedestal screwed to the plate
    xt, zt = -cfg.thrust_roller_offset, -cfg.cap_thickness - 11.02
    wheel = Plane(origin=(xt - 3.5, 0, zt), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    stop.append(part(f * wheel * tube(11, 4, 0, 7), "thrust_roller", "steel"))
    stop.append(part(f * Plane(origin=(xt - 9, 0, zt), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
                     * cyl(3.95, 0, 18), "thrust_axle", "steel"))
    back = zt - 13
    fork = box(xt - 10, xt + 10, -11, 11, back - 14, back)
    for x in (xt - 9, xt + 4.5):
        fork += box(x, x + 4.5, -7, 7, back - 1, zt + 7)
    # leg from the fork straight down through the plate, trimmed flush with it below
    dx, dz = -80 * cos(tilt), -80 * sin(tilt)
    fork += prism([(xt - 10, back), (xt + 10, back), (xt + 10, back - 14),
                   (xt + 10 + dx, back - 14 + dz), (xt - 10 + dx, back + dz)],
                  Plane.XZ, 11, both=True)
    axle = Plane(origin=(xt - 20, 0, zt), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * cyl(4, 0, 40)
    fork = f * (fork - axle) & Pos(0, 0, 150) * Box(4000, 4000, 300)
    stop.append(part(fork, "thrust_pedestal", "print"))
    return group("roller_cradle", [
        group("wood_yokes", yoke_parts), group("aluminum_rails", rails),
        group("roller_shafts", shafts), group("roller_bearings", bearings),
        group("rollers", rollers), group("nema17_drive", drive), group("thrust_stop", stop)])


def c2_frame(cfg: SorterConfig) -> Location:
    """Frame on the C2 axis at plate height: x runs the way the tube points, y to its left."""
    c2 = channel_center(cfg, "C2")
    return Location((c2.X, c2.Y, 0), (0, 0, cfg.tube_heading))


def _bend(a: Vector, b: Vector, c: Vector, outside: Vector, wall: float) -> list[Vector]:
    """Section of a sheet along a, b, c, thickened by `wall` to the given side in its own plane."""
    u, v = (b - a).normalized(), (c - b).normalized()
    normal = u.cross(v).normalized()
    if normal.cross(v).dot(outside) < 0:
        normal *= -1
    nu, nv = normal.cross(u), normal.cross(v)
    return [a, b, c, c + nv * wall, b + (nu + nv) * (wall / (1 + nu.dot(nv))), a + nu * wall]


def _skin(rings: list[list[Vector]]) -> Solid:
    """Solid sheet through sections of 2m points: m along one face, m back along the other. Its
    skin is made of flat triangles, because lofted, doubly curved patches are fragile in unions."""
    n = len(rings[0])
    caps = [t for i in range(n // 2 - 1) for t in ((i, i + 1, n - 1 - i), (i + 1, n - 2 - i, n - 1 - i))]
    triangles = [tuple(rings[0][i] for i in cap) for cap in caps]
    triangles += [tuple(rings[-1][i] for i in reversed(cap)) for cap in caps]
    for one, two in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            triangles += [(one[i], two[i], one[j]), (one[j], two[i], two[j])]
    if sum(p.dot(q.cross(r)) for p, q, r in triangles) < 0:
        triangles = [t[::-1] for t in triangles]
    return Solid(Shell([Face(Wire.make_polygon(t, close=True)) for t in triangles]))


# Flank of the guide on the exit side, in the frame of `c2_frame`: plan curves of its top edge and
# of its bottom edge past the saddle. The top edge keeps clear of the camera ring of C3.
FLANK_TOP = ((-95, -89), (-62, -73), (-38, -48), (-25, -20))
FLANK_LOW = ((-61, -63), (-49, -40), (-43, -14))


def _guide(cfg: SorterConfig) -> Compound:
    """Fixed discharge funnel, one print bolted to the high yoke of the cradle.

    A saddle wraps the lower part of the tube mouth without touching it, its flanks fall from
    there to the rim of C2, and the flank on the exit side curves on across the mouth, turning
    pieces towards the loading side. The part ahead of the mouth stays outside the footprint of
    the tube and the rest stays below its widest line, so the cartridge still lifts off."""
    f, c2 = tube_frame(cfg), c2_frame(cfg)
    to_c2 = c2.inverse() * f.location
    r, length, wall = cfg.tube_od / 2 + cfg.guide_gap, cfg.tube_length, cfg.guide_wall
    z_low = channel_center(cfg, "C2").Z + cfg.channel_height + 3
    r_in = cfg.channel_od / 2 - 8

    def on_tube(theta, z):  # theta from the lowest line of the tube, positive to its left
        return (to_c2 * Pos(-r * cos(theta), -r * sin(theta), z)).position

    collar = []
    for k in range(-10, 11):
        theta = radians(cfg.guide_arc) * k / 10
        a, b = on_tube(theta, length - 50), on_tube(theta, length + 1)
        reach, bearing = min(r_in, hypot(b.X, b.Y)), 0.75 * theta
        c = Vector(-reach * cos(bearing), reach * sin(bearing), z_low)
        collar.append(_bend(a, b, c, Vector(-1, sin(theta), -0.5), wall))

    # The flank rises from the edge where the saddle ends, then curves on across the mouth. It
    # straddles that edge, so that the two sheets share no face.
    _, b, c = collar[0][:3]
    slope = c - b
    tops = Spline(b + Vector(4, 0, 0), *(Vector(x, y, b.Z - 2 * i) for i, (x, y) in enumerate(FLANK_TOP)))
    lows = Spline(b + slope * 0.2, b + slope * 0.65, c, *(Vector(x, y, z_low) for x, y in FLANK_LOW))
    flank = []
    for k in range(13):
        along = tops % (k / 12)
        out = Vector(along.Y, -along.X, 0).normalized()
        top, low = tops @ (k / 12) - out * 1.2, lows @ (k / 12) - out * 1.2 - Vector(0, 0, 2.5)
        flank.append([top, low, low + out * wall, top + out * wall])

    yoke = cfg.roller_span[1] + 17
    arm = to_c2 * box(-r - 13, -r - 1.5, -12, 12, yoke, length - 33)
    sheets = _skin(collar), _skin(flank)
    # A 6 mm bead along the common edge carries the flank; the sheets alone barely overlap
    bead = Solid.make_cylinder(3, slope.length * 0.8, Plane(origin=b + slope * 0.1, z_dir=slope))
    for sheet in sheets:
        fused = sum(s.volume for s in sheet.intersect(bead))
        if fused < 200:
            raise RuntimeError(f"discharge guide: a sheet meets the bead in {fused:.0f} mm3 only")
    guide = sheets[0] + bead + sheets[1] + arm
    return group("discharge_guide", [part(c2 * guide, "discharge_guide", "print_flap")])


def build_feeder(cfg: SorterConfig) -> Compound:
    helical = cfg.feeder == "helical"
    names = ("C2", "C3", "C4") if helical else ("C1", "C2", "C3", "C4")
    channels = []
    for i, name in enumerate(names):
        drop = channel_center(cfg, names[i + 1]) if i + 1 < len(names) else Vector(0, 0, 0)
        channels.append(_channel(cfg, name, Vector(drop.X, drop.Y, 0), lamp=name != "C1"))
    if helical:
        channels = [_cartridge(cfg), _cradle(cfg), _guide(cfg), *channels]
    else:
        first = channels[0]
        channels[0] = group("c1", [*first.children, _bulk_cap(cfg)])
    feeder = group("feeder", channels)
    RigidJoint("mount", feeder, Location((0, 0, 0)))
    return feeder
