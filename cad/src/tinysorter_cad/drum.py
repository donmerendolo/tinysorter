"""Everything that rotates: shaft, drive wheel, deck, hubs and bins."""

from copy import copy
from math import cos, pi, radians, sin, tan

from build123d import (
    Axis, Circle, Compound, Face, Location, Plane, Pos, Rectangle, RegularPolygon, RigidJoint, Rot,
    extrude,
)

from .bins import (
    NECK_REACH, bin_centers, bin_solids, bottom_spec, locator_front, locator_necks,
    upper_spec,
)
from .core import (
    box, cyl, extrusion, group, part, polygon, shaft_bore, t_slot_screw, tube,
)
from .params import GRID_ORIGIN_DEG, SLOT_DEG, SorterConfig


def shaft_z(cfg: SorterConfig) -> tuple[float, float]:
    """Bottom and top of the rotating 2020 shaft. 8 mm above the bearing carry the magnet cap."""
    return cfg.wheel_z + 3, bearing_z(cfg) + cfg.bearing_width + 8


def bearing_z(cfg: SorterConfig) -> float:
    """Underside of the 6807 bearing, hung below the gantry beam. The 42 mm leave room to lift
    the sensor holder over the magnet cap and slide it out sideways."""
    return cfg.under_plate - cfg.ext - 42


def magnet_top(cfg: SorterConfig) -> float:
    return shaft_z(cfg)[1] + 8


def top_collar(cfg: SorterConfig):
    """Turns the square shaft into a 35 mm journal; its flange carries the inner ring."""
    zb = bearing_z(cfg)
    collar = cyl(cfg.bearing_id / 2 + 2, zb - 6, zb - 0.5)
    collar += cyl(cfg.bearing_id / 2 - 0.05, zb - 0.5, zb + cfg.bearing_width)
    return part(collar - shaft_bore(20.2, zb - 7, zb + 20), "top_collar", "print")


CAP_ROOF = 4.2  # over the end of the shaft, under the boss that holds the magnet


def _magnet_cap(cfg: SorterConfig) -> list:
    """Cup over the shaft end, whose square socket centres an 8 x 2.5 mm diametric magnet. It
    seats on the end of the shaft, so the height of the magnet needs no measuring either. No wall
    under 4 mm: it stands above the bearing, so it may be wider than the bore."""
    zb, z1, top = bearing_z(cfg), shaft_z(cfg)[1], magnet_top(cfg)
    r = cfg.magnet_diameter / 2
    low = zb + cfg.bearing_width + 0.5
    cap = cyl(18, low, z1 + CAP_ROOF) + cyl(r + 4.3, z1 + CAP_ROOF, top)
    cap -= shaft_bore(20.2, low - 1, z1) + cyl(r + 0.05, top - cfg.magnet_height, top + 1)
    grub = Plane(origin=(0, 0, low + 5.8), z_dir=(1, 0, 0))
    cap -= grub * cyl(1.6, 5, 20)
    return [part(cap, "magnet_cap", "print"),
            part(cyl(r, top - cfg.magnet_height, top), "encoder_magnet", "magnet"),
            part(grub * cyl(1.5, 4.5, 16.5), "m3_grub_screw", "steel")]


def _rotor(cfg: SorterConfig) -> Compound:
    z0, z1 = shaft_z(cfg)
    zw, zd = cfg.wheel_z, cfg.deck_top
    pitch_r, zt = cfg.wheel_teeth / pi, cfg.wheel_top - 2

    wheel = cyl(95, zw, zw + 3) + cyl(pitch_r, zw + 3, zt) + cyl(pitch_r + 3, zt, zt + 2)
    coupler = cyl(45, zd, zd + 5) + cyl(22, zd + 5, zd + 45)
    flag = box(90, cfg.index_flag_radius, -4, 4, zw + 0.75, zw + 2.25) - cyl(95, zw, zw + 3)
    return group("shaft_rotor", [
        extrusion((0, 0, z0), "z", z1 - z0, "shaft_2020"),
        top_collar(cfg),
        *_magnet_cap(cfg),
        part(wheel - shaft_bore(20.3, z0, zt + 3), "drive_wheel_188t", "print"),
        part(flag.rotate(Axis.Z, 90), "index_flag", "print_flap"),
        part(tube(cfg.lazy_susan_diameter / 2, 60, cfg.turntable_z + 5.5, zw),
             "turntable_upper", "aluminium"),
        part(coupler - shaft_bore(20.3, zd - 1, zd + 46), "shaft_coupler", "print"),
    ])


# Deck of the bottom ring ---------------------------------------------------------

def deck_sides(cfg: SorterConfig) -> int:
    """Corners of the deck polygon; every bin wall ends at one of them."""
    return 8 if cfg.bottom_bin_angle in (45, 90) else 12


def _turned(points, angle: float) -> Face:
    c, s = cos(radians(angle)), sin(radians(angle))
    return polygon([(x * c - y * s, x * s + y * c) for x, y in points])


def _key_slot(cfg: SorterConfig, neck: tuple[float, float], angle: float) -> Face:
    """Slot for one rib tab, in a locating ring or in the deck."""
    s = sum(neck) / 2
    a, b = cfg.locator_tab / 2 + cfg.joint_fit, cfg.deck_rib_width / 2 + cfg.joint_fit
    return _turned([(s - a, -b), (s + a, -b), (s + a, b), (s - a, b)], angle)


def locator_rings(cfg: SorterConfig) -> dict[str, Face]:
    """One segment of the inner and one of the outer locating ring, in plan, from the grid line at
    0 deg. Each is one 3 mm plywood part for `locator_bins` bins: a wide pad under every raised
    bin floor, against all four walls, and necks that run on under the notched side walls. A rib
    tab fills a slot in every neck, and at a joint the ends of two segments share one tab."""
    angle, h = cfg.bottom_bin_angle, radians(cfg.bottom_bin_angle / 2)
    wall = cfg.bin_gap / 2 + cfg.ply + cfg.locator_play  # from a grid line to the edge of a pad

    def trapezoid(x):
        return x * tan(h) - wall / cos(h)

    x0 = cfg.bottom_ring_back_apothem + cfg.ply + cfg.locator_play
    x1 = x0 + cfg.locator_width
    y0, y1 = trapezoid(x0), trapezoid(x1)
    inner = [(x0, -y0), (x1, -y1), (x1, y1), (x0, y0)]

    apothem, delta = locator_front(cfg)
    s = (apothem - wall * sin(delta)) / cos(delta)
    x1, y1 = s * cos(h) + wall * sin(h), s * sin(h) - wall * cos(h)
    x0 = x1 - cfg.locator_width
    bends = [2 * delta * j - h for j in range(1, round(h / delta))]
    outer = [(x0, -trapezoid(x0)), (x1, -y1),
             *((apothem / cos(delta) * cos(a), apothem / cos(delta) * sin(a)) for a in bends),
             (x1, y1), (x0, trapezoid(x0))]

    out, n = {}, cfg.locator_bins
    for name, pad, neck in zip(("inner", "outer"), (inner, outer), locator_necks(cfg)):
        ring = _turned(pad, angle / 2)
        for k in range(1, n):
            ring += _turned(pad, angle * (k + 0.5))
        for k in range(n + 1):  # half a neck at either end
            t0, t1 = 0.1 if k == 0 else -NECK_REACH, -0.1 if k == n else NECK_REACH
            ring += _turned([(neck[0], t0), (neck[1], t0), (neck[1], t1), (neck[0], t1)], angle * k)
        for k in range(n + 1):
            ring -= _key_slot(cfg, neck, angle * k)
        out[f"locator_{name}"] = ring.face()
    return out


def deck_sketch(cfg: SorterConfig) -> Face:
    """The 6 mm deck in plan, with a slot for every rib tab."""
    deck = Rot(0, 0, GRID_ORIGIN_DEG) * RegularPolygon(
        cfg.bottom_ring_outer_radius, deck_sides(cfg), major_radius=True, rotation=0)
    deck -= polygon([(-10.2, -10.2), (10.2, -10.2), (10.2, 10.2), (-10.2, 10.2)])
    for neck in locator_necks(cfg):
        for k in range(360 // cfg.bottom_bin_angle):
            deck -= _key_slot(cfg, neck, GRID_ORIGIN_DEG + k * cfg.bottom_bin_angle)
    return deck.face()


def rib_sketch(cfg: SorterConfig, keyed: bool = True) -> Face:
    """A 6 mm deck rib as (radius, height). Its two tabs go through the deck and the locating
    rings and end flush with them."""
    low, high = cfg.deck_rib_height, cfg.deck_rib_height + cfg.bottom_deck_thickness + cfg.ply
    top = []
    for neck in locator_necks(cfg) if keyed else ():
        a, b = sum(neck) / 2 - cfg.locator_tab / 2, sum(neck) / 2 + cfg.locator_tab / 2
        top += [(a, low), (a, high), (b, high), (b, low)]
    end = cfg.bottom_ring_outer_radius - 4
    return polygon([(26, 0), (26, low), *top, (end, low), (end, 0)])


def _deck(cfg: SorterConfig) -> list:
    """Ribbed plywood deck: every rib runs under a bin wall, from the shaft to the rim."""
    sides, z_deck = deck_sides(cfg), cfg.wheel_top + cfg.deck_rib_height
    deck = Pos(0, 0, z_deck) * extrude(deck_sketch(cfg), amount=cfg.bottom_deck_thickness)
    ribs, rings = [], []
    for k in range(sides):
        turn = 360 / sides * k
        sketch = rib_sketch(cfg, keyed=turn % cfg.bottom_bin_angle == 0)
        rib = extrude(Plane.XZ * sketch, amount=cfg.deck_rib_width / 2, both=True)
        place = Pos(0, 0, cfg.wheel_top) * Rot(0, 0, GRID_ORIGIN_DEG + turn)
        ribs.append(part(place * rib, "deck_rib", "board"))
    step = cfg.bottom_bin_angle * cfg.locator_bins
    for name, sketch in locator_rings(cfg).items():
        for k in range(360 // step):
            place = Pos(0, 0, cfg.deck_top) * Rot(0, 0, GRID_ORIGIN_DEG + k * step)
            rings.append(part(place * extrude(sketch, amount=cfg.ply), name, "ply"))
    return [part(deck, "bottom_deck", "board"), group("deck_ribs", ribs),
            group("deck_locators", rings)]


# Hubs ----------------------------------------------------------------------------

def _collar(cfg: SorterConfig, top: float) -> list:
    """Printed ring round the 2020 shaft under a plywood ring, clamped by two T-slot screws.
    The plywood is screwed down onto it."""
    z0, r = top - cfg.collar_height, cfg.collar_radius
    zc = (z0 + top) / 2
    ring = cyl(r, z0, top) - shaft_bore(20.3, z0 - 1, top + 1)
    screws = []
    for way in (1, -1):
        screws.append(t_slot_screw((0, 0, zc), (way, 0, 0), (0, 0, 1), r + 0.5))
        ring -= Plane(origin=(0, 0, zc), z_dir=(way, 0, 0)) * cyl(2.7, 9, r + 1)
    return [part(ring, "shaft_collar", "print"), *screws]


def hook_ring_z(cfg: SorterConfig) -> tuple[float, float]:
    top = cfg.bin_side_height - cfg.hook_arm_height - cfg.hook_lift_play
    return top - cfg.ply, top


def assembly_gauges(cfg: SorterConfig) -> dict[str, Face]:
    """Laser-cut tools for setting the plywood rings on the shaft, as (radius, height) with the
    underside of the bins at 0. They are not part of the machine.

    The comb slips over the rims of one ledge, the hook ring above it and the ledge of the next
    level. The spacer stands on the deck and carries the lowest ledge."""
    t, fit, pitch = cfg.ply, cfg.joint_fit, cfg.level_pitch
    low, high = hook_ring_z(cfg)
    deep, back = cfg.hub_ledge_radius + 0.5, cfg.hub_ledge_radius + 18
    edge, tooth, bottom = cfg.hub_step_radius + 5, cfg.hook_ring_radius - 14, cfg.hook_ring_radius + 0.5

    def slot(z0, z1, mouth, end):
        return [(mouth, z0 - fit), (end, z0 - fit), (end, z1 + fit), (mouth, z1 + fit)]

    comb = [(back, -18), (edge, -18), *slot(-t, 0, edge, deep),
            (edge, low - 14), (tooth, low - 14), *slot(low, high, tooth, bottom),
            (tooth, high + 14), (edge, high + 14), *slot(pitch - t, pitch, edge, deep),
            (edge, pitch + 15), (back, pitch + 15)]
    height = cfg.lowest_upper_z - t - cfg.deck_top
    return {"level_gauge": polygon(comb),
            "first_level_spacer": polygon([(50, 0), (90, 0), (90, height), (50, height)])}


def hub_ring_sketches(cfg: SorterConfig) -> dict[str, Face]:
    """The three plywood rings of one level in plan, with a square bore aligned to the grid."""
    bore = Rot(0, 0, GRID_ORIGIN_DEG) * Rectangle(20.4, 20.4)
    rings = {name: (Circle(radius) - bore).face() for name, radius in (
        ("hub_ledge", cfg.hub_ledge_radius), ("hub_step", cfg.hub_step_radius),
        ("hub_hook_ring", cfg.hook_ring_radius))}
    w0, w1 = cfg.bin_gap / 2 - 0.3, cfg.bin_gap / 2 + cfg.ply + 0.3
    slots = []
    for k in range(round(360 / SLOT_DEG)):
        # The left wall of one bin and the right wall of the next meet at every grid line.
        for (r1, r2), (y1, y2) in zip(cfg.hook_radii, ((-w1, -w0), (w0, w1))):
            slots.append(_turned([(r1 - 0.3, y1), (r2 + 0.3, y1), (r2 + 0.3, y2), (r1 - 0.3, y2)],
                                 GRID_ORIGIN_DEG + k * SLOT_DEG))
    rings["hub_hook_ring"] = rings["hub_hook_ring"].cut(*slots).face()
    return rings


def hub(cfg: SorterConfig) -> Compound:
    """Hub of one level, z = 0 at the underside of its bins: three plywood rings on two small
    collars. The shaft itself is the structure between them."""
    low = {"hub_ledge": -cfg.ply, "hub_step": 0.0, "hub_hook_ring": hook_ring_z(cfg)[0]}
    return group("hub", [
        *(part(Pos(0, 0, low[name]) * extrude(sketch, amount=cfg.ply), name, "ply")
          for name, sketch in hub_ring_sketches(cfg).items()),
        *_collar(cfg, low["hub_ledge"]),
        *_collar(cfg, low["hub_hook_ring"]),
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

