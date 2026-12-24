"""Everything that rotates: shaft, drive wheel, deck, compact hubs and bins."""

from copy import copy
from math import pi

from build123d import (
    Axis, Compound, Location, Pos, RectangleRounded, RegularPolygon, RigidJoint, Rot, extrude,
)

from .bins import bin_centers, bin_solids, bottom_spec, upper_spec
from .core import box, cyl, extrusion, group, part, square_hole, tube
from .params import GRID_ORIGIN_DEG, SLOT_DEG, SorterConfig


def shaft_z(cfg: SorterConfig) -> tuple[float, float]:
    """Bottom and top of the rotating 2020 shaft."""
    return cfg.wheel_z + 3, bearing_z(cfg) + cfg.bearing_width + 2


def bearing_z(cfg: SorterConfig) -> float:
    """Underside of the 6806 bearing, hung below the gantry beam."""
    return cfg.feeder_plate_top - cfg.feeder_plate_thickness - cfg.ext - 23


def _shaft_bore(size, z0, z1):
    return Pos(0, 0, z0) * extrude(RectangleRounded(size, size, 1.5), amount=z1 - z0)


def _rotor(cfg: SorterConfig) -> Compound:
    z0, z1 = shaft_z(cfg)
    zb, zw, zd = bearing_z(cfg), cfg.wheel_z, cfg.deck_top
    pitch_r = cfg.wheel_teeth / pi

    collar = cyl(17, zb - 6, zb - 0.5) + cyl(cfg.bearing_id / 2 - 0.05, zb - 0.5, z1 - 1)
    wheel = cyl(95, zw, zw + 3) + cyl(pitch_r, zw + 3, zw + 11) + cyl(pitch_r + 3, zw + 11, zw + 13)
    coupler = cyl(45, zd, zd + 5) + cyl(22, zd + 5, zd + 45)
    deck = Pos(0, 0, cfg.wheel_top) * Rot(0, 0, GRID_ORIGIN_DEG) * extrude(
        RegularPolygon(cfg.bottom_ring_outer_radius, 8, major_radius=True, rotation=0),
        amount=cfg.bottom_deck_thickness)

    parts = [
        extrusion((0, 0, z0), "z", z1 - z0, "shaft_2020"),
        part(collar - _shaft_bore(20.2, zb - 7, z1), "top_collar", "print"),
        part(wheel - _shaft_bore(20.3, z0, zw + 14), "drive_wheel_188t", "print"),
        part(tube(cfg.lazy_susan_diameter / 2, 60, cfg.turntable_z + 5.5, zw),
             "turntable_upper", "aluminium"),
        part(deck - square_hole(20.4, cfg.wheel_top - 1, zd + 1), "bottom_deck", "board"),
        part(coupler - _shaft_bore(20.3, zd - 1, zd + 46), "shaft_coupler", "print"),
    ]
    peg_x = bottom_spec(cfg).peg_x
    for angle in bin_centers(cfg.bottom_bin_angle):
        for y in (-35, 35):
            peg = cyl(3, zd, zd + cfg.bin_floor_z + cfg.ply, peg_x, y)
            parts.append(part(peg.rotate(Axis.Z, angle), "bin_peg", "ply"))
    return group("shaft_rotor", parts)


def hub(cfg: SorterConfig) -> Compound:
    """Compact hub of one level, z = 0 at the underside of its bins."""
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
    spool = cyl(36, t, t + 5) + cyl(19, t + 5, ring_low - 5) + cyl(36, ring_low - 5, ring_low)
    return group("hub", [
        part(ledge, "hub_ledge", "ply"),
        part(step, "hub_step", "ply"),
        part(spool - _shaft_bore(20.3, 0, ring_low + 1), "hub_spool", "print"),
        part(ring, "hub_hook_ring", "ply"),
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
        _bin(solids, f"bin_B_{i + 1}", cfg.deck_top, a)
        for i, a in enumerate(bin_centers(cfg.bottom_bin_angle))]))
    drum = group("drum", levels)
    RigidJoint("axis", drum, Location((0, 0, 0)))
    return drum

