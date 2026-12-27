"""Everything that rotates: shaft, drive wheel, deck, hubs and bins."""

from copy import copy
from math import cos, pi, radians, sin, tan

from build123d import (
    Align, Axis, Circle, Compound, Cone, Face, GeomType, Location, Plane, Pos, Rectangle,
    RigidJoint, Rot, extrude, revolve,
)

from .bins import (
    NECK_REACH, bin_centers, bin_solids, bottom_spec, locator_front, locator_necks,
    upper_spec,
)
from .core import (
    SHAFT_BORE, bed, bolted, box, cyl, ease, extrusion, group, grub_screw, nut,
    nut_pocket, part, polygon, rounded, screw_length, shaft_bore, t_slot_bolt, tube,
)
from .params import CROSS_BEAM, GRID_ORIGIN_DEG, SLOT_DEG, SorterConfig, polar


def shaft_z(cfg: SorterConfig) -> tuple[float, float]:
    """Bottom and top of the rotating 2020 shaft. It ends 5 mm over the base board, inside the thrust bearing; 8 mm above
    the top bearing carry the magnet cap."""
    return cfg.board_top + 5, bearing_z(cfg) + cfg.bearing_width + 8


def bearing_z(cfg: SorterConfig) -> float:
    """Underside of the 6807 bearing, hung below the gantry beam. The 42 mm leave room to lift
    the sensor holder over the magnet cap and slide it out sideways."""
    return cfg.under_plate - cfg.ext - 42


def magnet_top(cfg: SorterConfig) -> float:
    return shaft_z(cfg)[1] + 8


HUB, CLAMP = 22.0, 20.0  # radius of the printed hubs that are clamped to the shaft, and of the two flats on them


def _clamp(z: float) -> tuple[list, list]:
    """Two M5 screws that pull T-nuts in opposite slots of the shaft, each on a washer, and the cutters for them."""
    ways = [(1, 0, 0), (-1, 0, 0)]
    return ([s for way in ways for s in t_slot_bolt((0, 0, z), way, (0, 0, 1), CLAMP)],
            [Plane(origin=(0, 0, z), z_dir=way) * cyl(2.7, 9, CLAMP + 5) for way in ways])


def _flats(z0: float, z1: float) -> list:
    """Cutters for the flats under the washers. They run the whole height of a hub, so nothing in them overhangs."""
    return [box(*sorted((s * CLAMP, s * 30)), -30, 30, z0, z1) for s in (-1, 1)]


def _root(solid, radius: float, z: float) -> list:
    """The circular edge of a given radius at a given height."""
    return [e for e in solid.edges().filter_by(GeomType.CIRCLE)
            if abs(e.radius - radius) < 1e-3 and abs(e.center().Z - z) < 1e-3]


def _collar_clamp_z(cfg: SorterConfig) -> float:
    return bearing_z(cfg) - 10.4


BEARING_FIT = 0.125  # play on the radius of the printed seats of the 6807, inside and out


def top_collar(cfg: SorterConfig):
    """Turns the square shaft into a 35 mm journal and carries the inner ring of the bearing. Its
    lower end is clamped to the shaft, so it cannot slide down."""
    zb, r = bearing_z(cfg), cfg.bearing_id / 2
    collar = cyl(HUB, zb - 17, zb - 5) - _flats(zb - 18, zb - 4) + cyl(r + 2, zb - 5, zb - 0.5)
    collar += cyl(r - BEARING_FIT, zb - 0.5, zb + cfg.bearing_width)
    collar = collar.fillet(0.45, _root(collar, r - BEARING_FIT, zb - 0.5))  # ends below the bearing
    collar = ease(collar.solids()[0], bed(collar)) - shaft_bore(zb - 18, zb + 20)
    for hole in _clamp(_collar_clamp_z(cfg))[1]:
        collar -= hole
    return part(collar, "top_collar", "print")


CAP_BOSS = 9.4  # radius of the flat top of the magnet cap, from which it widens at 45 deg
MAGNET_PROUD, MAGNET_FIT = 1.0, 0.1  # how far the magnet stands out of its cap, and its play on the radius


def _magnet_cap(cfg: SorterConfig) -> list:
    """Cup over the shaft end, whose square socket centres an 8 x 2.5 mm diametric magnet. It
    seats on the end of the shaft, so the height of the magnet needs no measuring either. It is printed
    upside down, standing on its top: outside and magnet seat are cones of 45 deg. The nut of
    its grub screw is dropped in from below, before the cap goes on: the shaft then keeps it in, and
    tightening the screw pulls it outwards against 5.5 mm of plastic. The cap stands above the bearing,
    so it may be wider than the bore. The magnet stands 1 mm proud, into the chip pocket of the sensor holder."""
    zb, z1, face = bearing_z(cfg), shaft_z(cfg)[1], magnet_top(cfg)
    r, top = cfg.magnet_diameter / 2, face - MAGNET_PROUD
    bore = r + MAGNET_FIT
    low, seat = zb + cfg.bearing_width + 0.5, 12.5
    zg = low + 4.2
    flare, seat_z = 18 - CAP_BOSS, face - cfg.magnet_height
    cap = cyl(18, low, top - flare) + Pos(0, 0, top - flare) * Cone(18, CAP_BOSS, flare, align=(Align.CENTER, Align.CENTER, Align.MIN))
    cap = cap.solids()[0]
    # the edge of the magnet rests on a cone, and a hole goes on to the shaft: nothing to bridge
    cap -= shaft_bore(low - 1, z1) + cyl(bore, seat_z, top + 1) + cyl(r - 1, z1 - 1, top)
    cap -= Pos(0, 0, seat_z - 1 - MAGNET_FIT) * Cone(r - 1, bore, 1 + MAGNET_FIT, align=(Align.CENTER, Align.CENTER, Align.MIN))
    cap -= Plane(origin=(0, 0, zg), z_dir=(1, 0, 0)) * cyl(1.6, 5, 20)
    # the nut stands on a corner side, with a flat under the roof of its slot that stops it turning
    cap -= box(9, seat, -3.3, 3.3, low - 1, zg + 2.8)
    held = nut((seat, 0, zg), (-1, 0, 0)).rotate(Axis((0, 0, zg), (1, 0, 0)), 90)
    return [part(cap, "magnet_cap", "print"),
            part(cyl(r, seat_z, face), "encoder_magnet", "magnet"),
            grub_screw((4.5, 0, zg), (1, 0, 0), 8), part(held, "m3_nut", "steel", ("m3_nut",))]


COLLAR_HIGH, COLLAR_R = 1.2, 19.4  # of the ring between the two bottom bearings: it touches only the inner ring of the 6807
RACE_CHAMFER = 0.3  # at the bore of a 6807, on which the 45 deg shoulder of the wheel sits
POCKET, POCKET_ROOF = 34.0, 38.8  # radius of the hollow of the wheel, and that of its outer 45 deg roof if it came down to the bed: 2 mm outside the housing
PAD = (25.4, 0.9)  # radius and height of the step round the hub, inside the ribs: it thickens the roof under it
WHEEL_HUB = 11.5  # height of the clamped hub on top of the drive wheel, between the ribs
WHEEL_RIM, RIM_REACH = 1.7, 1.7  # of the upper flange: height of its edge, and how far it covers the belt
FLAG = 2.0  # thickness of the index flag, which lies on the print bed with the wheel


def thrust_z(cfg: SorterConfig) -> float:
    """Top of the thrust bearing: its turning race, which carries the drum."""
    return cfg.board_top + cfg.thrust_height


def bottom_bearing_z(cfg: SorterConfig) -> float:
    """Underside of the lower 6807, on the ring that keeps its outer race off the turning washer."""
    return thrust_z(cfg) + COLLAR_HIGH


def _bottom_collar(cfg: SorterConfig):
    """Ring round the journal of the wheel, between the thrust bearing and the inner ring of the 6807. The weight of the drum goes
    from the wheel through that inner ring and this one into the turning washer, and past everything that stands still."""
    return part(tube(COLLAR_R, cfg.bearing_id / 2 + 0.05, thrust_z(cfg), bottom_bearing_z(cfg)), "bottom_collar", "print")


def _wheel_hollow(cfg: SorterConfig):
    """Cutter for the room round the bottom bearings: a ring whose roof is a 45 deg gable. Its inner slope is the shoulder that sits
    on the inner ring of the 6807, and what it leaves in the middle is the journal, which stands on the print bed."""
    r, zw = cfg.bearing_id / 2 - BEARING_FIT, cfg.wheel_z
    shoulder = bottom_bearing_z(cfg) + cfg.bearing_width - cfg.bearing_id / 2 - RACE_CHAMFER  # height of its slope at the axis
    outer = zw + POCKET_ROOF
    ridge = (outer - shoulder) / 2
    outline = polygon([(r, zw - 1), (POCKET, zw - 1), (POCKET, outer - POCKET), (ridge, outer - ridge), (r, shoulder + r)], Plane.XZ)
    return revolve(outline, Axis.Z)


def coupler_bolts(cfg: SorterConfig) -> list:
    """x and y of the bolts between coupler and deck, each midway between two ribs."""
    return [polar(36, GRID_ORIGIN_DEG + 180 / deck_sides(cfg) + 90 * k) for k in range(4)]


def _drive_wheel(cfg: SorterConfig):
    """Belt wheel, index flag, clamped hub and the journal of the bottom bearings in one print, flange down. The upper flange is a
    45 deg cone and the hollow round the bearings has a gable, so nothing needs support. Print it in an opaque colour, for the optical sensor."""
    zw, zt, pitch_r = cfg.wheel_z, cfg.wheel_top, cfg.wheel_teeth / pi
    tip, corner = cfg.index_flag_radius, (95**2 - 4**2) ** 0.5
    foot = (Circle(95) + polygon([(-4, 90), (4, 90), (4, tip), (-4, tip)])).face()
    foot = rounded(rounded(foot, 2.5, (-4, corner), (4, corner)), 2, (-4, tip), (4, tip))
    base = extrude(foot, amount=FLAG).solids()[0]
    base = ease(base, bed(base))
    wheel = Pos(0, 0, zw) * base + cyl(95, zw + 1, zw + 3) + cyl(pitch_r, zw + 3, zt)
    wheel += Pos(0, 0, zt - WHEEL_RIM - RIM_REACH) * Cone(pitch_r, pitch_r + RIM_REACH, RIM_REACH, align=(Align.CENTER, Align.CENTER, Align.MIN))
    step = zt + PAD[1]
    wheel += cyl(pitch_r + RIM_REACH, zt - WHEEL_RIM, zt) + cyl(PAD[0], zt - 1, step) + cyl(HUB, zt, zt + WHEEL_HUB)
    wheel = wheel.fillet(2.5, _root(wheel, HUB, step)) - _wheel_hollow(cfg)
    journal = cfg.bearing_id / 2 - BEARING_FIT
    wheel = wheel.chamfer(0.6, None, _root(wheel, journal, zw)) - shaft_bore(zw - 1, zt + 20)
    wheel -= _flats(step, zt + 20)
    for hole in _clamp(zt + 6)[1]:
        wheel -= hole
    return part(wheel, "drive_wheel_188t", "print")


COUPLER, COUPLER_FLANGE = 25.0, 7.0  # radius, and thickness of its flange: with it M5 x 25 screws end 1 mm over the drive wheel, which turns with them


def _coupler(cfg: SorterConfig):
    """Bolted to the deck and clamped to the shaft: it turns the bottom ring and holds it down."""
    zd = cfg.deck_top
    top = zd + COUPLER_FLANGE
    body = cyl(45, zd, top) + cyl(COUPLER, top, zd + 45)
    body = body.fillet(3, _root(body, COUPLER, top))
    body = ease(body.solids()[0], bed(body)) - shaft_bore(zd - 1, zd + 46)
    for way, hole in zip((1, -1), _clamp(zd + 30)[1]):
        body -= hole + box(*sorted((way * CLAMP, way * 30)), -30, 30, zd + 24.5, zd + 46)  # and a flat
    for x, y in coupler_bolts(cfg):
        body -= cyl(2.7, zd - 1, top + 1, x, y)
    return part(body, "shaft_coupler", "print")


def _rotor(cfg: SorterConfig) -> Compound:
    z0, z1 = shaft_z(cfg)
    zd, down, bolts = cfg.deck_top, (0, 0, -1), []
    for x, y in coupler_bolts(cfg):
        grip = COUPLER_FLANGE + cfg.bottom_deck_thickness
        bolts += bolted((x, y, zd + COUPLER_FLANGE), down, screw_length(grip, 5, 2), 5, grip)
    clamps = [s for z in (cfg.wheel_top + 6, zd + 30, _collar_clamp_z(cfg)) for s in _clamp(z)[0]]
    return group("shaft_rotor", [
        extrusion((0, 0, z0), "z", z1 - z0, "shaft_2020"),
        top_collar(cfg),
        *_magnet_cap(cfg),
        _drive_wheel(cfg),
        _bottom_collar(cfg),
        _coupler(cfg),
        group("rotor_screws", [*clamps, *bolts]),
    ])


# Deck of the bottom ring ---------------------------------------------------------

def deck_sides(cfg: SorterConfig) -> int:
    """Ribs under the deck, one under every bin wall."""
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
    """The 6 mm deck in plan: a round board, 598.3 mm across with its kerf, from a blank of 600 mm. It has a slot for every
    rib tab and the bolt holes of the coupler."""
    deck = Circle(cfg.bottom_ring_outer_radius - 1) - polygon([(-10.2, -10.2), (10.2, -10.2), (10.2, 10.2), (-10.2, 10.2)])
    for neck in locator_necks(cfg):
        for k in range(360 // cfg.bottom_bin_angle):
            deck -= _key_slot(cfg, neck, GRID_ORIGIN_DEG + k * cfg.bottom_bin_angle)
    for x, y in coupler_bolts(cfg):
        deck -= Pos(x, y) * Circle(2.7)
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

COLLAR_NUT = 6.0  # from the top of a collar down to its captured nuts
COLLAR_BOLTS = [(0.0, 16.1), (0.0, -16.1)]  # square to the clamp screws; 3 mm of print on either side of the nut


def _collar(cfg: SorterConfig, top: float, ply: float, length: int) -> list:
    """Printed ring round the 2020 shaft under plywood `ply` mm thick, clamped by two T-slot screws.
    Two M3 screws through the plywood end in nuts that are captured in pockets from below. Printed
    upside down, with those pockets open to the top."""
    z0, r = top - cfg.collar_height, cfg.collar_radius
    zc = (z0 + top) / 2
    ring = cyl(r, z0, top)
    ring = ease(ring, bed(ring, Axis((0, 0, 0), (0, 0, -1)))) - shaft_bore(z0 - 1, top + 1)
    clamps, holes = _clamp(zc)
    ring -= [*holes, *_flats(z0 - 1, top + 1)]
    bolts = []
    for x, y in COLLAR_BOLTS:
        ring -= cyl(1.6, z0, top + 1, x, y) + nut_pocket((x, y, top - COLLAR_NUT), (0, 0, -1), 6)
        bolts += [*bolted((x, y, top + ply), (0, 0, -1), length), nut((x, y, top - COLLAR_NUT), (0, 0, -1))]
    return [part(ring, "shaft_collar", "print"), *clamps, *bolts]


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

    outer = [(back, -18), (edge, -18), (tooth, low - 14), (tooth, high + 14), (edge, pitch + 15), (back, pitch + 15)]
    comb = [(back, -18), (edge, -18), *slot(-t, 0, edge, deep),
            (edge, low - 14), (tooth, low - 14), *slot(low, high, tooth, bottom),
            (tooth, high + 14), (edge, high + 14), *slot(pitch - t, pitch, edge, deep),
            (edge, pitch + 15), (back, pitch + 15)]
    height = cfg.lowest_upper_z - t - cfg.deck_top
    spacer = [(50, 0), (90, 0), (90, height), (50, height)]
    # Two bars that set the 2020 profiles without a rule, pushed between the faces of two of them: a side beam at the
    # floor and a cross beam, and a side beam at the top and the gantry beam
    inner, half = cfg.frame_half - cfg.ext / 2, cfg.ext / 2
    return {"level_gauge": rounded(polygon(comb), 2.5, *outer),
            "first_level_spacer": rounded(polygon(spacer), 2.5, *spacer),
            "cross_beam_gauge": Rectangle(25, inner - CROSS_BEAM - half).face(),
            "gantry_beam_gauge": Rectangle(25, inner - half).face()}


def hub_ring_sketches(cfg: SorterConfig) -> dict[str, Face]:
    """The three plywood rings of one level in plan, with a square bore aligned to the grid and two
    holes for the screws into the collar below."""
    bore = Rot(0, 0, GRID_ORIGIN_DEG) * Rectangle(SHAFT_BORE, SHAFT_BORE)
    for x, y in COLLAR_BOLTS:
        bore += Pos(x, y) * Circle(1.6)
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


def _spacer(cfg: SorterConfig):
    """Printed ring between ledge and step, held by the two screws of the collar below."""
    ring = cyl(cfg.collar_radius, 0, cfg.hub_step_z)
    ring = ease(ring, bed(ring)) - shaft_bore(-1, cfg.hub_step_z + 1)
    for x, y in COLLAR_BOLTS:
        ring -= cyl(1.7, -1, cfg.hub_step_z + 1, x, y)
    return part(ring, "hub_spacer", "print")


def hub(cfg: SorterConfig) -> Compound:
    """Hub of one level, z = 0 at the underside of its bins: three plywood rings on two small
    collars. The shaft itself is the structure between them. The step stands on a spacer, higher than a bin is ever
    lifted on its way in, so that the back wall cannot end up on top of it."""
    low = {"hub_ledge": -cfg.ply, "hub_step": cfg.hub_step_z, "hub_hook_ring": hook_ring_z(cfg)[0]}
    return group("hub", [
        *(part(Pos(0, 0, low[name]) * extrude(sketch, amount=cfg.ply), name, "ply")
          for name, sketch in hub_ring_sketches(cfg).items()),
        _spacer(cfg),
        *_collar(cfg, low["hub_ledge"], 2 * cfg.ply + cfg.hub_step_z, 30),
        *_collar(cfg, low["hub_hook_ring"], cfg.ply, 12),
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

