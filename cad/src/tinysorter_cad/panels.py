"""Flat laser-cut boards that slot and bolt together: the toolkit of the plywood feeders.

A board is one 2D sketch. The solid and the DXF both come from it, so a slot cannot be in one and
not in the other. Boards meet at right angles with tabs, and are pulled together by M3 screws whose
nuts sit in T-shaped slots, so nothing is glued and every board can be cut again on its own.
"""

from math import ceil, pi, sqrt
from random import Random

from build123d import Axis, Circle, Edge, Face, Location, Plane, Pos, Solid, Vector, Wire, extrude, make_hull

from .core import box, cap_screw, countersink, csk_screw, cyl, nut, part, polygon, tube
from .params import SorterConfig

CORNER, ROOT = 2.5, 1.0  # radii of outer corners and of inside corners
TAB = 14.0
NUT_AT = 6.0  # depth of the captured nut below the edge of its board
SCREW = {1: 10, 3: 12, 6: 16, 9: 20}  # M3 length by the thickness it goes through
BED = (399.0, 299.0)


def outline(points, corner: float = CORNER, root: float = ROOT) -> Face:
    """Polygon with round corners. The radius shrinks where an edge is too short for it, and a point
    given as (x, y, r) has its own."""
    flat = [Vector(p[0], p[1]) for p in points]
    if sum(a.X * b.Y - b.X * a.Y for a, b in zip(flat, flat[1:] + flat[:1])) < 0:
        points, flat = points[::-1], flat[::-1]
    edges, ends, n = [], [], len(flat)
    for i, p in enumerate(flat):
        a, b = flat[i - 1] - p, flat[(i + 1) % n] - p
        u, v = a.normalized(), b.normalized()
        convex = u.X * v.Y - u.Y * v.X < 0
        radius = points[i][2] if len(points[i]) > 2 else corner if convex else root
        middle = u + v
        if radius <= 0 or middle.length < 1e-6:
            ends.append((p, p))
            continue
        half = middle.normalized().dot(u)  # cosine of half the angle
        reach = min(radius * half / sqrt(1 - half**2), 0.45 * min(a.length, b.length))
        radius = reach * sqrt(1 - half**2) / half
        centre = p + middle.normalized() * (reach / half)
        start, end = p + u * reach, p + v * reach
        edges.append(Edge.make_three_point_arc(start, centre - middle.normalized() * radius, end))
        ends.append((start, end))
    for (_, a), (b, _) in zip(ends, ends[1:] + ends[:1]):
        if (b - a).length > 1e-6:
            edges.append(Edge.make_line(a, b))
    return Face(Wire(edges))


def disc(radius: float, x: float = 0.0, y: float = 0.0) -> Face:
    return (Pos(x, y) * Circle(radius)).face()


def oblong(a: Vector, b: Vector, radius: float) -> Face:
    """Slot with round ends about two points of a sketch."""
    along = (b - a).normalized()
    side = Vector(-along.Y, along.X) * radius
    return Face(Wire([Edge.make_line(a - side, b - side),
                      Edge.make_three_point_arc(b - side, b + along * radius, b + side),
                      Edge.make_line(b + side, a + side),
                      Edge.make_three_point_arc(a + side, a - along * radius, a - side)]))


# Planes for boards in a frame with z up: (first axis, second axis) of the sketch are given in brackets
def facing_x(x: float) -> Plane:
    """[y, z], from x upwards."""
    return Plane(origin=(x, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))


def facing_y(y: float) -> Plane:
    """[x, z], thickness from y downwards."""
    return Plane(origin=(0, y, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))


def upright(a: Vector, b: Vector, t: float) -> Plane:
    """[distance from a, z], for an upright board whose middle runs from a to b."""
    along = (b - a).normalized()
    normal = along.cross(Vector(0, 0, 1))
    return Plane(origin=a - normal * (t / 2), x_dir=along, z_dir=normal)


def ramp(start, end, t: float) -> Plane:
    """[x, distance along the slope], for a board whose upper face passes through two points (y, z)."""
    along = Vector(0, end[0] - start[0], end[1] - start[1]).normalized()
    up = Vector(1, 0, 0).cross(along)
    return Plane(origin=Vector(0, *start) - up * t, x_dir=(1, 0, 0), z_dir=up)


class Board:
    def __init__(self, name: str, t: float, plane: Plane, shape, material: str = "ply"):
        self.name, self.t, self.plane, self.material = name, t, plane, material
        self.base = shape if isinstance(shape, Face) else outline(shape)
        self.unit = ""
        self.adds, self.cuts, self.sinks, self._face = [], [], [], None

    def local(self, point) -> Vector:
        return self.plane.to_local_coords(Vector(*point))

    def world(self, x: float, y: float, z: float = 0.0) -> Vector:
        return self.plane.from_local_coords(Vector(x, y, z))

    def drill(self, point, radius: float) -> None:
        p = self.local(point)
        self.cuts.append(disc(radius, p.X, p.Y))

    def cut(self, points) -> None:
        self.cuts.append(points if isinstance(points, Face) else outline(points, ROOT, ROOT))

    def slot(self, a, b, radius: float) -> None:
        """Round-ended slot between two points of the kit."""
        a, b = self.local(a), self.local(b)
        self.cuts.append(oblong(Vector(a.X, a.Y), Vector(b.X, b.Y), radius))

    @property
    def sketch(self) -> Face:
        if self._face is None:
            face = self.base
            if self.adds:
                face = face.fuse(*self.adds).clean()
            if self.cuts:
                face = face.cut(*self.cuts)
            faces = face.faces()
            if len(faces) != 1:
                raise ValueError(f"{self.name}: the cuts leave {len(faces)} pieces")
            self._face = faces[0]
        return self._face

    def solid(self) -> Solid:
        body = extrude(self.plane * self.sketch, amount=self.t)
        for sink in self.sinks:
            body -= sink
        return part(body, self.name, self.material)


class Kit:
    """Boards and hardware of one unit in a frame of its own; `place` puts it on the feeder plate,
    whose top is z = 0."""

    def __init__(self, cfg: SorterConfig, place: Location | None = None):
        self.cfg, self.place = cfg, place or Location()
        self.unit = "structure"  # node of the assembly tree that gets whatever is added next
        self.boards: list[Board] = []
        self.screws: dict[str, list] = {}  # and nuts, by unit
        self.others: list = []  # everything else, as (unit, solid)
        self.flats: list[tuple[str, float, str, Face]] = []  # cut flat, but modelled in another shape
        t = cfg.feeder_plate_thickness
        self.plate = Board("plate", t, Plane.XY.offset(-t), [(0, 0), (1, 0), (1, 1)])
        self.plate_holes: list[tuple[float, float, float]] = []

    def board(self, name: str, t: float, plane: Plane, shape, material: str = "ply") -> Board:
        self.boards.append(Board(name, t, plane, shape, material))
        self.boards[-1].unit = self.unit
        return self.boards[-1]

    @property
    def hardware(self) -> list:
        return self.screws.setdefault(self.unit, [])

    def join(self, through: Board, edge: Board, p, q, tabs=(), screws=(), flush: bool = False,
             tab: float = TAB, stack=()) -> None:
        """The edge p-q of one board butts against another. `tabs` and `screws` are their places
        along it, in mm from p, or from q if negative. `stack` are boards behind the first one that
        the screws go through as well."""
        fit, near = self.cfg.joint_fit, edge.t / 2
        if abs(through.plane.z_dir.dot(edge.plane.z_dir)) > 1e-6:
            raise ValueError(f"{through.name} and {edge.name} are not square to each other")
        middle = edge.world(edge.base.center().X, edge.base.center().Y, near)
        side = through.local(p).Z - through.t / 2  # which face it butts on; if p lies inside, by its middle
        above = (side if abs(side) > 0.1 else through.local(middle).Z - through.t / 2) > 0
        into = through.plane.z_dir * (-1 if above else 1)

        def seated(point) -> Vector:  # in the middle of the edge board and on the face of the other
            at = edge.local(point)
            at = through.local(edge.world(at.X, at.Y, near))
            return through.world(at.X, at.Y, through.t if above else 0)

        start, end = seated(p), seated(q)
        along, length = (end - start).normalized(), (end - start).length

        def rect(board, at, half, low, high, across):  # a rectangle in the sketch of a board
            pts = [at + along * half * s + across * d for s, d in ((-1, low), (1, low), (1, high), (-1, high))]
            return polygon([(v.X, v.Y) for v in map(board.local, pts)])

        def spots(places):
            return [start + along * (s if s >= 0 else length + s) for s in places]

        for at in spots(tabs):
            edge.adds.append(rect(edge, at, tab / 2, -1, through.t, into))
            through.cuts.append(rect(through, at, tab / 2 + fit, -near - fit, near + fit, edge.plane.z_dir))
        grip = through.t + sum(b.t for b in stack)
        reach = SCREW[round(grip)] - grip
        for at in spots(screws):
            edge.cuts.append(rect(edge, at, 1.6, -0.5, reach + 0.6, -into))
            edge.cuts.append(rect(edge, at, 2.85, NUT_AT, NUT_AT + 2.6, -into))
            through.drill(at, 1.6)
            for board in stack:
                board.drill(at, 1.6)
            outer = at + into * grip
            if flush:
                through.sinks.append(countersink(outer, -into, depth=through.t + 1))
            screw = csk_screw if flush else cap_screw
            self.hardware.append(screw(outer, -into, SCREW[round(grip)]))
            self.hardware.append(nut(at - into * NUT_AT, -into, corner=edge.plane.z_dir))
            if through is self.plate:
                self.plate_holes.append((at.X, at.Y, 1.7))

    def lap(self, upper: Board, lower: Board, x: float, y: float, z: float, top: float) -> None:
        """Cross-lap of two upright boards on the line x, y: `upper` is slotted from below up to z,
        `lower` from its top, at `top`, down to z."""
        for board, other, a, b in ((upper, lower, -999, z), (lower, upper, z, top + 1)):
            half = other.t / 2 + self.cfg.joint_fit
            at = board.local((x, y, 0))
            a, b = a + at.Y, b + at.Y
            board.cuts.append(polygon([(at.X - half, a), (at.X + half, a), (at.X + half, b), (at.X - half, b)]))

    def bolt(self, at, toward, length: int, d: int = 3, grip: float | None = None, through=(),
             flush: bool = False) -> None:
        """Screw with its head at `at`; with `grip` it ends in a nut that far on."""
        at, toward = Vector(*at), Vector(*toward).normalized()
        for board in through:
            board.drill(at, d / 2 + 0.1)
        if flush:
            through[0].sinks.append(countersink(at, toward, d, through[0].t + 1))
        self.hardware.append((csk_screw if flush else cap_screw)(at, toward, length, d))
        if grip is not None:
            self.hardware.append(nut(at + toward * grip, toward, d))

    def add(self, *parts) -> None:
        self.others += [(self.unit, p) for p in parts]

    def motor(self, name: str, board: Board, at, shaft: float = 24.0, travel=(0, 0, 0), x_dir=None,
              flush: bool = False) -> Plane:
        """NEMA 17 flat on a board, on the side of `at`, its shaft through the board. The holes are
        slots if the motor has to move by `travel` to either side. Returns its axis, from the face."""
        outward = 1 if board.local(at).Z > board.t / 2 else -1
        axis = board.plane.z_dir * -outward
        x_dir = x_dir or board.plane.x_dir
        at = board.world(board.local(at).X, board.local(at).Y, board.t if outward > 0 else 0)
        plane, move = Plane(origin=at, x_dir=x_dir, z_dir=axis), Vector(*travel)
        body = box(-21.1, 21.1, -21.1, 21.1, -40, 0) + cyl(11, -1, 2) + cyl(2.5, 0, shaft)
        for spot, radius in ((Vector(0, 0), 11.3), *((Vector(sx * 15.5, sy * 15.5), 1.6)
                                                       for sx in (-1, 1) for sy in (-1, 1))):
            centre = plane.from_local_coords(spot)
            if move.length:
                board.slot(centre - move, centre + move, radius)
            else:
                board.drill(centre, radius)
            if radius < 2:
                body -= cyl(1.5, -4.6, 1, spot.X, spot.Y)
                length = {3: 6, 6: 10}[round(board.t)]
                if flush:
                    board.sinks.append(countersink(centre + axis * board.t, -axis, depth=board.t + 1))
                self.hardware.append((csk_screw if flush else cap_screw)(centre + axis * board.t, -axis, length))
        self.add(part(plane * body, name, "motor"))
        return plane

    def axle(self, board: Board, at, outward) -> None:
        """M8 bolt square through a board, which carries a 608 beside it: `at` is on that face."""
        at, outward = Vector(*at), Vector(*outward).normalized()
        self.bolt(at + outward * 8, -outward, 25, 8, grip=8 + board.t, through=(board,))
        self.add(part(Plane(origin=at, z_dir=outward) * tube(6, 4.1, 0, 1), "axle_shim", "steel"))
        self.bearing(at + outward, outward)

    def bearing(self, at, axis, name: str = "bearing_608", board: Board | None = None) -> None:
        """608, 8 x 22 x 7 mm, from `at` along `axis`, pressed into a board."""
        self.add(part(Plane(origin=at, z_dir=axis) * tube(11, 4, 0, 7), name, "steel"))
        if board:
            board.drill(at, 11.0)

    def units(self) -> dict[str, tuple[list, list]]:
        """Parts and fasteners of every node of the tree, on the feeder plate."""
        out: dict[str, tuple[list, list]] = {}
        for unit, solid in [*((b.unit, b.solid()) for b in self.boards), *self.others]:
            out.setdefault(unit, ([], []))[0].append(solid.moved(self.place))
        for unit, screws in self.screws.items():
            if screws:
                out.setdefault(unit, ([], []))[1].extend(s.moved(self.place) for s in screws)
        return out

    def parts(self) -> list:
        return [s for pair in self.units().values() for some in pair for s in some]

    def sketches(self) -> list[tuple[str, float, str, Face]]:
        """Name, thickness, material and outline of everything that is cut flat."""
        return [(b.name, b.t, b.material, b.sketch) for b in self.boards] + self.flats

    def holes(self) -> list[tuple[float, float, float]]:
        out = []
        for x, y, r in self.plate_holes:
            p = (self.place * Pos(x, y, 0)).position
            out.append((p.X, p.Y, r))
        return out


BELT_CENTRES = 99.2  # of the closed belt 280-2GT-6 on 20 and 60 teeth


def belt_drive(kit: Kit, at, toward) -> None:
    """3:1 belt: 60 teeth on an 8 mm shaft at `at`, 20 on the shaft of a NEMA 17 that lies `toward`."""
    big, small = 60 / pi, 20 / pi
    axis = Plane(origin=at, x_dir=toward, z_dir=(1, 0, 0))
    pulley = tube(big, 4, 0, 8) + tube(10, 4, 7, 15)
    little = Pos(BELT_CENTRES, 0, 0) * (tube(small, 2.5, 0, 8) + tube(7, 2.5, 7, 14))

    def loop(grow):
        return make_hull([*Circle(big + grow).edges(), *(Pos(BELT_CENTRES, 0) * Circle(small + grow)).edges()])

    band = Pos(0, 0, 1) * extrude(loop(1.4) - loop(0.05), amount=6)
    kit.add(part(axis * pulley, "pulley_60t", "aluminium"), part(axis * little, "pulley_20t_5mm", "aluminium"),
            part(axis * band, "belt_280_2gt", "belt"))


# Sheets ---------------------------------------------------------------------------

def _nest(sizes: list[tuple[float, float]], order: list[int], gap: float, bed) -> list[tuple]:
    """Bed, x, y and whether it is turned, for each rectangle, laid down in the given order: each in
    the free rectangle that it fills best, on the first bed that takes it."""
    whole = (0, 0, bed[0] + gap, bed[1] + gap)
    beds: list[list[tuple]] = []  # free rectangles (x, y, w, h)
    out: list = [None] * len(sizes)
    for item in order:
        w, h = sizes[item]
        best = None
        for i, free in enumerate([*beds, [whole]]):
            for x, y, fw, fh in free:
                for a, b, turned in ((w + gap, h + gap, False), (h + gap, w + gap, True)):
                    if a <= fw + 1e-6 and b <= fh + 1e-6:
                        score = (min(fw - a, fh - b), max(fw - a, fh - b))
                        if best is None or score < best[0]:
                            best = score, i, x, y, a, b, turned
            if best:
                break
        _, i, x, y, a, b, turned = best
        if i == len(beds):
            beds.append([whole])
        out[item] = i, x, y, turned
        rest = []
        for fx, fy, fw, fh in beds[i]:
            if x >= fx + fw or x + a <= fx or y >= fy + fh or y + b <= fy:
                rest.append((fx, fy, fw, fh))
                continue
            rest += [r for r in ((fx, fy, x - fx, fh), (x + a, fy, fx + fw - x - a, fh),
                                 (fx, fy, fw, y - fy), (fx, y + b, fw, fy + fh - y - b)) if r[2] > 9 and r[3] > 9]
        beds[i] = [r for k, r in enumerate(rest) if not any(
            o[0] <= r[0] and o[1] <= r[1] and o[0] + o[2] >= r[0] + r[2] and o[1] + o[3] >= r[1] + r[3]
            and (o != r or j < k) for j, o in enumerate(rest) if j != k)]
    return out


def pack(faces: list[Face], gap: float = 5.0, bed=BED) -> list[list[Face]]:
    """Outlines on few beds. Only their bounding boxes count; the largest go first, and then a fixed
    series of shuffled orders is tried, which keeps the files the same from run to run."""
    # ponytail: rectangles only; a real nesting program would save a few more beds
    sizes = [(b.size.X, b.size.Y) for b in (f.bounding_box() for f in faces)]
    for face, (w, h) in zip(faces, sizes):
        if max(w, h) > bed[0] or min(w, h) > bed[1]:
            raise ValueError(f"{face.label}: {w:.0f} x {h:.0f} mm does not fit a bed")
    order = sorted(range(len(faces)), key=lambda i: (-max(sizes[i]), -min(sizes[i])))
    least = ceil(sum(w * h for w, h in sizes) / (bed[0] * bed[1]))
    shuffle, tries = Random(1), [_nest(sizes, order, gap, bed)]
    while max(t[0] for t in min(tries, key=lambda t: max(p[0] for p in t))) + 1 > least and len(tries) < 400:
        key = {i: -max(sizes[i]) * min(sizes[i]) ** 0.5 * shuffle.uniform(0.4, 1) for i in order}
        tries.append(_nest(sizes, sorted(order, key=key.get), gap, bed))
    best = min(tries, key=lambda t: max(p[0] for p in t))
    beds: list[list[Face]] = [[] for _ in range(max(p[0] for p in best) + 1)]
    for i in order:
        n, x, y, turned = best[i]
        spot = faces[i].rotate(Axis.Z, 90) if turned else faces[i]
        low = spot.bounding_box().min
        spot = Pos(x - low.X, y - low.Y) * spot
        spot.label = faces[i].label
        beds[n].append(spot)
    return beds
