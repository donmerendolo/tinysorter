"""Folded cardboard bins, and what every laser-cut sheet needs: kerf, nesting and DXF.

A bin is one flat piece of corrugated board: a floor with one wall folded up from each of its edges, and tabs at the ends of the
side walls that are glued behind the front and the back. Bin frame: the drum axis is Z, the bin points along +X and stands on z = 0.
Solid and DXF come from the same `floor` and `profile`, so they cannot disagree.
"""

from functools import lru_cache
from math import cos, radians, sin, sqrt, tan

from build123d import Axis, Edge, ExportDXF, Face, Kind, Plane, Pos, Solid, Unit, Vector, offset

from .core import box, part, polygon, prism
from .params import FACETS, SorterConfig

BIN_LABEL = {8: "bin_45deg", 12: "bin_30deg", 16: "bin_22p5deg"}
RIB = (52.0, 82.0)  # radii between which a locating rib lies on the shelf
RIB_TAB = (55.0, 79.0)  # and between which it goes through the shelf
RIB_PLAY = 0.25  # each side of a rib in the floor of its bin
LOW_FRONT = 6.0  # the walls are down to the height of the front rim this far inside the reach of a lip
TAB, TAB_LOW = 14.0, 8.0  # glue tabs: how far they reach, and the height at which their slanted lower edge ends


def bin_centers(cfg: SorterConfig, level: int) -> list[float]:
    """Drum angles of the middles of the bins; a wall of every level points along +X."""
    angle = cfg.bin_angle(level)
    return [angle * (i + 0.5) for i in range(cfg.bin_counts[level - 1])]


def _floor(cfg: SorterConfig, count: int, inset: float = 0.0) -> list[tuple[float, float]]:
    """Corners of a floor, counter-clockwise from the back at -Y; `inset` moves every edge inwards."""
    a, g, r = radians(180 / count), cfg.bin_gap / 2 + inset, cfg.drum_outer_radius
    out = sqrt(r**2 - (cfg.bin_gap / 2) ** 2)

    def side(x):  # y of the side at +Y
        return x * tan(a) - g / cos(a)

    n = FACETS[count]
    apothem = r * cos(a / n) - inset  # of the front facets
    if n == 1:
        front = [(apothem, side(apothem))]
    else:  # where the facet at +Y meets the side
        c, s = cos(a / n), sin(a / n)
        x = (apothem + s * g / cos(a)) / (c + s * tan(a))
        front = [(x, side(x)), (apothem / c, 0.0)]
    if not inset:
        front[0] = (out * cos(a) + g * sin(a), out * sin(a) - g * cos(a))
    x = cfg.bin_back_radius + inset
    half = [*front[1:][::-1], front[0], (x, side(x))]  # from the middle of the front to the back at +Y
    mirrored = [(px, -py) for px, py in reversed(half) if py]
    return [*mirrored, *half]


def low_from(cfg: SorterConfig, level: int) -> float:
    """x in the frame of the bin beyond which its walls are no higher than the front rim: there lips and cheeks pass."""
    return (cfg.lip(level)[0] - LOW_FRONT) * cos(radians(cfg.bin_angle(level) / 2))


@lru_cache(maxsize=None)
def bin_solid(cfg: SorterConfig, level: int) -> Solid:
    """A folded bin as one solid, without its glue tabs."""
    count, t = cfg.bin_counts[level - 1], cfg.cardboard
    high, low, x = cfg.wall_height(level), cfg.front_height(level), low_from(cfg, level)
    body = prism(_floor(cfg, count), Plane.XY, high) - prism(_floor(cfg, count, t), Plane.XY.offset(t), high)
    body -= prism([(x - high + low, high), (x, low), (250, low), (250, high + 1), (x - high + low, high + 1)], Plane.XZ, 200, both=True)
    body -= box(cfg.bin_back_radius - 1, RIB[1] + RIB_PLAY, -t / 2 - RIB_PLAY, t / 2 + RIB_PLAY, -1, t + 0.2)
    return part(body, f"{BIN_LABEL[count]}_cardboard", "cardboard")


@lru_cache(maxsize=None)
def bin_pattern(cfg: SorterConfig, level: int) -> tuple[Face, list[Edge]]:
    """The flat piece of a bin and its fold lines, to be scored or cut halfway through."""
    count, t = cfg.bin_counts[level - 1], cfg.cardboard
    high, low, x_low = cfg.wall_height(level), cfg.front_height(level), low_from(cfg, level)
    corners = [Vector(*p) for p in _floor(cfg, count)]
    face, folds = polygon(corners), []
    for p, q in zip(corners, corners[1:] + corners[:1]):
        along, length = (q - p).normalized(), (q - p).length
        out = Vector(along.Y, -along.X)

        def flat(points):
            return polygon([(v.X, v.Y) for v in (p + along * s + out * h for s, h in points)])

        folds.append(Edge.make_line(p, q))
        if abs(along.X) > 0.5:  # a side wall; s runs outwards on one of them and inwards on the other
            c = abs(along.X)
            down, up = (x_low - cfg.bin_back_radius) / c, (x_low - high + low - cfg.bin_back_radius) / c

            def s(v):  # from the back corner
                return v if along.X > 0 else length - v

            face += flat([(s(0), 0), (s(length), 0), (s(length), low), (s(down), low), (s(up), high), (s(0), high)])
            for end, way, top in ((0, -1, high - t), (length, 1, low - t)):
                face += flat([(s(end), 1), (s(end + way * TAB), TAB_LOW), (s(end + way * TAB), top - 4), (s(end), top)])
                folds.append(Edge.make_line(*(p + along * s(end) + out * h for h in (1, top))))
        else:  # back and front stand between the side walls; two facets of a front meet at a mitre
            back = p.X < cfg.bin_back_radius + 1 and q.X < cfg.bin_back_radius + 1
            ends = [0.2 if abs(v.Y) < 1e-6 else t + 0.2 for v in (p, q)]
            face += flat([(ends[0], 0), (length - ends[1], 0), (length - ends[1], high if back else low), (ends[0], high if back else low)])
    half = t / 2 + RIB_PLAY
    face -= polygon([(cfg.bin_back_radius - t - 0.2, -half), (RIB[1] + RIB_PLAY, -half), (RIB[1] + RIB_PLAY, half), (cfg.bin_back_radius - t - 0.2, half)])
    out = face.clean().face()
    out.label = f"{BIN_LABEL[count]}_cardboard"
    return out, folds


@lru_cache(maxsize=None)
def payload(cfg: SorterConfig, level: int) -> Solid:
    """LEGO in a full bin: 4 mm under the front rim, rising inwards at the angle of repose up to 8 mm under the walls."""
    t, high, low = cfg.cardboard, cfg.wall_height(level) - 8, cfg.front_height(level) - 4
    x = low_from(cfg, level)  # no higher than the rim where the side walls are low
    top = x - (high - low) / tan(radians(cfg.repose_deg))
    profile = [(300, t + 0.1), (300, low), (x, low)] + ([(top, high), (0, high)] if top > 0 else [(0, low + x * tan(radians(cfg.repose_deg)))]) + [(0, t + 0.1)]
    heap = prism(_floor(cfg, cfg.bin_counts[level - 1], t + 0.1), Plane.XY, 200) & prism(profile, Plane.XZ, 300, both=True)
    return heap.solids()[0]


def mouth(cfg: SorterConfig, level: int) -> float:
    """Inner width of a bin at its front corners, on the outer radius."""
    a = radians(180 / cfg.bin_counts[level - 1])
    return 2 * (cfg.drum_outer_radius * sin(a) - cfg.bin_gap / 2 - cfg.cardboard)


# Laser sheets ----------------------------------------------------------------------

def grow(face: Face, amount: float) -> Face:
    """Outline moved outwards, and holes inwards, by half a kerf."""
    try:
        return offset(face, amount=amount, kind=Kind.INTERSECTION).face()
    except RuntimeError:  # the kernel rejects some near-flat corners; arcs always work
        return offset(face, amount=amount, kind=Kind.ARC).face()


def pattern_sheet(cfg: SorterConfig, level: int) -> tuple[Face, list[Edge]]:
    """The pattern of one bin on its own bed of 400 x 300 mm, its longer side along the bed."""
    face, folds = bin_pattern(cfg, level)
    label, face = face.label, grow(face, cfg.kerf / 2)
    size = face.bounding_box().size
    if size.Y > size.X:
        face, folds = face.rotate(Axis.Z, 90), [e.rotate(Axis.Z, 90) for e in folds]
    low = face.bounding_box().min
    move = Pos(-low.X, -low.Y)
    face, folds = move * face, [move * e for e in folds]
    face.label = label
    return face, folds


def write_dxf(faces: list[Face], path, folds=()) -> None:
    dxf = ExportDXF(unit=Unit.MM)
    dxf.add_layer("CUT", color="red")
    for face in faces:
        dxf.add_shape(face, layer="CUT")
    if folds:
        dxf.add_layer("FOLD", color="blue")
        for edge in folds:
            dxf.add_shape(edge, layer="FOLD")
    dxf.write(str(path))


