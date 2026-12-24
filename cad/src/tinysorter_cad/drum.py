"""Everything that rotates: shaft, drive wheel, deck, hubs and bins."""

from copy import copy
from math import cos, pi, radians

from build123d import (
    Axis, Compound, Location, Plane, Pos, RegularPolygon, RigidJoint, Rot, extrude,
)

from .bins import between_walls, bin_centers, bin_solids, bottom_spec, upper_spec
from .core import box, cyl, extrusion, group, part, prism, shaft_bore, square_hole, tube
from .params import GRID_ORIGIN_DEG, SLOT_DEG, SorterConfig


def shaft_z(cfg: SorterConfig) -> tuple[float, float]:
    """Bottom and top of the rotating 2020 shaft."""
    return cfg.wheel_z + 3, bearing_z(cfg) + cfg.bearing_width + 2


def bearing_z(cfg: SorterConfig) -> float:
    """Underside of the 6807 bearing, hung below the gantry beam."""
    return cfg.feeder_plate_top - cfg.feeder_plate_thickness - cfg.ext - 23


def magnet_top(cfg: SorterConfig) -> float:
    return shaft_z(cfg)[1] + 3


def top_collar(cfg: SorterConfig):
    """Turns the square shaft into a 35 mm journal; its flange carries the inner ring."""
    zb, z1 = bearing_z(cfg), shaft_z(cfg)[1]
    collar = cyl(cfg.bearing_id / 2 + 2, zb - 6, zb - 0.5)
    collar += cyl(cfg.bearing_id / 2 - 0.05, zb - 0.5, z1 - 1)
    return part(collar - shaft_bore(20.2, zb - 7, z1), "top_collar", "print")


def _rotor(cfg: SorterConfig) -> Compound:
    z0, z1 = shaft_z(cfg)
    zw, zd = cfg.wheel_z, cfg.deck_top
    pitch_r, zt = cfg.wheel_teeth / pi, cfg.wheel_top - 2

    wheel = cyl(95, zw, zw + 3) + cyl(pitch_r, zw + 3, zt) + cyl(pitch_r + 3, zt, zt + 2)
    coupler = cyl(45, zd, zd + 5) + cyl(22, zd + 5, zd + 45)
    # The spigot sits in the 4.2 mm core hole of the shaft, which centres the magnet
    holder = cyl(8, z1, z1 + 3) + cyl(2.05, z1 - 8, z1) - cyl(3.05, z1 + 0.5, z1 + 4)
    flag = box(90, cfg.index_flag_radius, -4, 4, zw + 0.75, zw + 2.25) - cyl(95, zw, zw + 3)
    return group("shaft_rotor", [
        extrusion((0, 0, z0), "z", z1 - z0, "shaft_2020"),
        top_collar(cfg),
        part(wheel - shaft_bore(20.3, z0, zt + 3), "drive_wheel_188t", "print"),
        part(tube(cfg.lazy_susan_diameter / 2, 60, cfg.turntable_z + 5.5, zw),
             "turntable_upper", "aluminium"),
        part(coupler - shaft_bore(20.3, zd - 1, zd + 46), "shaft_coupler", "print"),
        part(holder, "magnet_holder", "print"),
        part(cyl(3, z1 + 0.5, z1 + 3), "encoder_magnet", "magnet"),
        part(flag.rotate(Axis.Z, 90), "index_flag", "print_flap"),
    ])


def deck_sides(cfg: SorterConfig) -> int:
    """Corners of the deck polygon; every bin wall ends at one of them."""
    return 8 if cfg.bottom_bin_angle in (45, 90) else 12


def _cleats(cfg: SorterConfig) -> list:
    """Two plywood strips per bottom bin, glued to the deck. They fit inside the 4 mm recess
    under the raised bin floor, against all four walls: the bin cannot slide or turn until it
    is lifted, and its floor needs no holes."""
    spec, w = bottom_spec(cfg), cfg.cleat_width
    recess = between_walls(cfg, spec, cfg.cleat_play) & box(0, 400, -400, 400, 0, cfg.ply)
    x0 = spec.back_x + cfg.ply + cfg.cleat_play
    x1 = recess.bounding_box().max.X
    corner = x1 * cos(radians(spec.angle / 2)) - w
    inner = recess & box(0, x0 + w, -400, 400, 0, cfg.ply)
    outer = recess & box(corner, 400, -400, 400, 0, cfg.ply)
    return [inner, outer]


def _deck(cfg: SorterConfig) -> list[Compound]:
    """Ribbed plywood deck: every rib runs under a bin wall, from the shaft to the rim."""
    sides, z_rib, z_deck = deck_sides(cfg), cfg.wheel_top, cfg.wheel_top + cfg.deck_rib_height
    deck = Pos(0, 0, z_deck) * Rot(0, 0, GRID_ORIGIN_DEG) * extrude(
        RegularPolygon(cfg.bottom_ring_outer_radius, sides, major_radius=True, rotation=0),
        amount=cfg.bottom_deck_thickness)
    parts = [part(deck - square_hole(20.4, z_deck - 1, z_deck + 9), "bottom_deck", "board")]
    for cleat in _cleats(cfg):
        for angle in bin_centers(cfg.bottom_bin_angle):
            parts.append(part(cleat.moved(Location((0, 0, cfg.deck_top), (0, 0, angle))),
                              "bin_cleat", "ply"))
    w = cfg.deck_rib_width / 2
    rib = box(26, cfg.bottom_ring_outer_radius - 4, -w, w, z_rib, z_deck)
    ribs = [part(rib.rotate(Axis.Z, GRID_ORIGIN_DEG + 360 / sides * k), "deck_rib", "board")
            for k in range(sides)]
    return [group("deck", parts), group("ribs", ribs)]


def _collar(cfg: SorterConfig, top: float) -> list:
    """Printed ring round the 2020 shaft under a plywood ring, clamped by two T-slot screws.
    The plywood is screwed down onto it."""
    z0, r = top - cfg.collar_height, cfg.collar_radius
    zc = (z0 + top) / 2
    ring = cyl(r, z0, top) - shaft_bore(20.3, z0 - 1, top + 1)
    out = []
    for turn in (0, 180):
        across = Plane(origin=(0, 0, zc), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
        nut = prism([(-4.8, 8.0), (4.8, 8.0), (4.8, 6.9), (3.2, 5.3), (-3.2, 5.3), (-4.8, 6.9)],
                    Plane(origin=(0, 0, zc - 4), x_dir=(0, -1, 0), z_dir=(0, 0, 1)), 8)
        screw = across * (cyl(2.5, 7, r + 0.5) + cyl(4.2, r + 0.5, r + 3))
        out.append(part((nut + screw).rotate(Axis.Z, turn), "t_slot_screw", "steel"))
        ring -= (across * cyl(2.7, 9, r + 1)).rotate(Axis.Z, turn)
    return [part(ring, "shaft_collar", "print"), *out]


def hub(cfg: SorterConfig) -> Compound:
    """Hub of one level, z = 0 at the underside of its bins: three plywood rings on two small
    collars. The shaft itself is the structure between them."""
    t = cfg.ply
    ring_top = cfg.bin_side_height - cfg.hook_arm_height - cfg.hook_lift_play
    ring_low = ring_top - t
    ring = cyl(cfg.hook_ring_radius, ring_low, ring_top)
    ring -= square_hole(20.4, ring_low - 1, ring_top + 1)
    w0, w1 = cfg.bin_gap / 2 - 0.3, cfg.bin_gap / 2 + t + 0.3
    cutters = []
    for k in range(round(360 / SLOT_DEG)):
        # The left wall of one bin and the right wall of the next meet at every grid line.
        for (r1, r2), (y1, y2) in zip(cfg.hook_radii, ((-w1, -w0), (w0, w1))):
            slot = box(r1 - 0.3, r2 + 0.3, y1, y2, ring_low - 1, ring_top + 1)
            cutters.append(slot.rotate(Axis.Z, GRID_ORIGIN_DEG + k * SLOT_DEG))
    ring = ring.cut(*[c.solids()[0] for c in cutters])
    ledge = cyl(cfg.hub_ledge_radius, -t, 0) - square_hole(20.4, -t - 1, 1)
    step = cyl(cfg.hub_step_radius, 0, t) - square_hole(20.4, -1, t + 1)
    return group("hub", [
        part(ledge, "hub_ledge", "ply"),
        part(step, "hub_step", "ply"),
        part(ring, "hub_hook_ring", "ply"),
        *_collar(cfg, -t),
        *_collar(cfg, ring_low),
    ])


def _bin(solids, label, z, angle) -> Compound:
    placed = group(label, [copy(s) for s in solids])
    placed.location = Location((0, 0, z), (0, 0, angle))
    return placed


def build_drum(cfg: SorterConfig) -> Compound:
    levels = [_rotor(cfg)]
    hub_master = hub(cfg)
    for number, angle in enumerate(cfg.upper_bin_angles, start=1):
        z = cfg.level_z(number)
        solids = bin_solids(cfg, upper_spec(cfg, angle))
        level_hub = copy(hub_master)
        level_hub.location = Location((0, 0, z))
        bins = [_bin(solids, f"bin_L{number}_{i + 1}", z, a)
                for i, a in enumerate(bin_centers(angle))]
        levels.append(group(f"level_{number}", [level_hub, *bins]))
    solids = bin_solids(cfg, bottom_spec(cfg))
    levels.append(group("bottom_ring", [
        *_deck(cfg),
        *(_bin(solids, f"bin_B_{i + 1}", cfg.deck_top, a)
        for i, a in enumerate(bin_centers(cfg.bottom_bin_angle)))]))
    drum = group("drum", levels)
    RigidJoint("axis", drum, Location((0, 0, 0)))
    return drum

