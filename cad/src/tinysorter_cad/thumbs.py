"""Two small vector pictures for every row of the bill of materials: the part, and where it goes.

Plain Python on the triangles of the solids, so the pages need no renderer. Everything is seen from the
same corner as the viewer. Triangles that face away are dropped, the rest are merged into facets, and the
facets are painted from far to near. Coordinates are whole numbers and paths are relative, to keep
`bom.html` small.
"""

import re
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from heapq import heapify, heappop, heappush
from math import cos, dist, hypot, radians, sin, sqrt

from build123d import Compound, Face, Plane, Pos, Vector

from .analysis import PRINT_ORIENTATION
from .core import MATERIALS, STOCK_CODE, box, cap_screw, csk_screw, cyl, grub_screw, leaves, locknut, nut, own_leaves, part, profile_2020, t_nut, washer
from .export import ANGULAR, TOLERANCE, laser_sheets
from .feeder import kits, tilted_frame
from .params import SorterConfig

AZIMUTH, MACHINE_TILT, PART_TILT = -52, 22, 30  # degrees; the first two are the isometric view of the viewer
SIZE = 480  # units across the picture of a part; the machine is drawn at one unit per mm
CREASE = cos(radians(28))  # tessellation turns 20 deg at most, so a sharper bend is a real edge
TINY, SMALL = 45, 110  # mm across: an instance gets a dot, a cluster gets rings
NOT_MODELLED, ZONE = "not in 3D CAD", "approx. zone (not modeled)"
# Loose tools are not in the machine: the part that each is used on, and a remark
LOOSE = {"table_sieve_3mm": ("cartridge_gear_hoop", "loose tool, used on the cartridge"),
         "drill_template_3mm": ("feeder_plate", "loose tool, laid on the feeder plate")}

Point = tuple[float, float, float]


def _dot(a, b) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b) -> Point:
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def _unit(a) -> Point:
    n = sqrt(_dot(a, a)) or 1.0
    return a[0] / n, a[1] / n, a[2] / n


class View:
    """Orthographic camera on a turntable whose axis is `up`: screen x, screen y downwards, nearness."""

    def __init__(self, tilt: float, up=(0, 0, 1), azimuth: float = AZIMUTH):
        self.up = up = _unit(tuple(up))
        ahead = (1, 0, 0) if abs(up[0]) < 0.9 else (0, 1, 0)
        e1 = _unit(tuple(a - _dot(ahead, up) * u for a, u in zip(ahead, up)))
        e2 = _cross(up, e1)
        y, t = radians(azimuth), radians(tilt)
        self.back = tuple(cos(t) * (cos(y) * a + sin(y) * b) + sin(t) * c for a, b, c in zip(e1, e2, up))
        self.right = tuple(-sin(y) * a + cos(y) * b for a, b in zip(e1, e2))
        self.top = _cross(self.back, self.right)
        self.key = _unit(tuple(b + 0.35 * p - 0.25 * q + 0.8 * r for b, p, q, r in zip(self.back, e1, e2, up)))

    def __call__(self, p) -> Point:
        return _dot(p, self.right), -_dot(p, self.top), _dot(p, self.back)

    def light(self, normal) -> float:
        """The light of the viewer, in 14 steps so that neighbours on a round face can be merged."""
        k = 0.46 + 0.22 * max(_dot(normal, self.up), 0) + 0.5 * max(_dot(normal, self.key), 0)
        return round(k * 14) / 14


@dataclass
class Facet:
    """Neighbouring triangles of one colour, drawn as one outline."""
    colour: str
    corners: list[list[Point]] = field(default_factory=list)  # screen triangles
    edges: list[tuple] = field(default_factory=list)  # sharp or outer edges, in 3D and on the screen
    sharp: bool = True  # no edge that is only a change of shade
    depth: float = 0.0


def facets(solids: Iterable, view: View, colour) -> list[Facet]:
    """What faces the eye. `colour(material, light)` gives the fill."""
    out = []
    for solid in solids:
        raw, triangles = solid.tessellate(TOLERANCE, ANGULAR)
        index, points, weld = {}, [], []
        for p in raw:
            q = (round(p.X, 3), round(p.Y, 3), round(p.Z, 3))
            if q not in index:
                index[q] = len(points)
                points.append(q)
            weld.append(index[q])
        front = {}
        beside = defaultdict(list)
        for t in triangles:
            a, b, c = t = tuple(weld[i] for i in t)
            u, v, w = points[a], points[b], points[c]
            n = _cross((v[0] - u[0], v[1] - u[1], v[2] - u[2]), (w[0] - u[0], w[1] - u[1], w[2] - u[2]))
            if len({a, b, c}) < 3 or _dot(n, n) < 1e-12:
                continue
            n = _unit(n)
            if _dot(n, view.back) > 1e-3:
                front[t] = n, colour(solid.mat, view.light(n))
                for i, j in ((a, b), (b, c), (c, a)):
                    beside[min(i, j), max(i, j)].append(t)
        screen = [view(p) for p in points]
        done = set()
        for seed in front:
            if seed in done:
                continue
            facet, todo = Facet(front[seed][1]), [seed]
            done.add(seed)
            loose = {}
            while todo:
                t = todo.pop()
                n, shade = front[t]
                facet.corners.append([screen[i] for i in t])
                for i, j in zip(t, (t[1], t[2], t[0])):
                    others = [o for o in beside[min(i, j), max(i, j)] if o != t]
                    smooth = [o for o in others if _dot(front[o][0], n) > CREASE]
                    same = [o for o in smooth if front[o][1] == shade]
                    if not same:
                        loose[i, j] = not smooth
                    for o in same:
                        if o not in done:
                            done.add(o)
                            todo.append(o)
            facet.edges = [(i, j, screen[i], screen[j], sharp) for (i, j), sharp in loose.items()]
            facet.sharp = all(loose.values())
            facet.depth = sum(p[2] for t in facet.corners for p in t) / 3 / len(facet.corners)
            out.append(facet)
    return out


def paint_order(items: list[Facet], fine: int = 64, spots=((1 / 3, 1 / 3),)) -> tuple[list[Facet], set[tuple[int, int]]]:
    """Visible facets from far to near, and which pairs of them overlap on the screen.

    Rays through `spots` of every triangle and through a grid tell which facet hides which. That order
    is exact but for facets that hide each other in turn, where the mean depth decides."""
    if not items:
        return [], set()
    xs, ys = zip(*((p[0], p[1]) for f in items for t in f.corners for p in t))
    x0, y0, cell = min(xs), min(ys), max(max(xs) - min(xs), max(ys) - min(ys), 1e-6) / fine
    cells, rays = defaultdict(list), []
    for k, f in enumerate(items):
        for a, b, c in f.corners:
            d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(d) < 1e-9:
                continue
            u = (c[1] - a[1]) / d, -(c[0] - a[0]) / d
            v = -(b[1] - a[1]) / d, (b[0] - a[0]) / d
            row = k, a[0], a[1], u, v, a[2], b[2] - a[2], c[2] - a[2]
            left, right = sorted((a[0], b[0], c[0]))[::2]
            low, high = sorted((a[1], b[1], c[1]))[::2]
            for i in range(int((left - x0) / cell), int((right - x0) / cell) + 1):
                for j in range(int((low - y0) / cell), int((high - y0) / cell) + 1):
                    cells[i, j].append(row)
            for r, s in spots:
                rays.append((a[0] + r * (b[0] - a[0]) + s * (c[0] - a[0]), a[1] + r * (b[1] - a[1]) + s * (c[1] - a[1])))
    rays += [(x0 + (i + g) * cell, y0 + (j + h) * cell) for i, j in cells for g, h in ((0.27, 0.31), (0.77, 0.69))[:max(1, len(spots))]]
    votes, seen = defaultdict(int), set()
    for x, y in rays:
        hits = []
        for k, ax, ay, u, v, z, zu, zv in cells.get((int((x - x0) / cell), int((y - y0) / cell)), ()):
            r = (x - ax) * u[0] + (y - ay) * u[1]
            if r >= 0:
                s = (x - ax) * v[0] + (y - ay) * v[1]
                if s >= 0 and r + s <= 1:
                    hits.append((z + r * zu + s * zv, k))
        if hits:
            hits.sort()
            seen.add(hits[-1][1])
            for (za, a), (zb, b) in zip(hits, hits[1:]):
                if a != b and zb - za > 1e-3:
                    votes[a, b] += 1
    after = defaultdict(set)
    # A hidden facet can stand between two that are seen, so the order is found with all of them
    waiting = dict.fromkeys(range(len(items)), 0)
    for (far, near), n in votes.items():
        if n > votes.get((near, far), 0):
            after[far].add(near)
            waiting[near] += 1
    ready, order = [(items[k].depth, k) for k, n in waiting.items() if not n], []
    heapify(ready)
    rest = sorted(waiting, key=lambda k: -items[k].depth)
    while len(order) < len(items):
        if not ready:  # a ring of facets that hide each other
            while rest[-1] not in waiting:
                rest.pop()
            ready.append((0, rest[-1]))
        k = heappop(ready)[1]
        if k not in waiting:
            continue
        del waiting[k]
        order.append(k)
        for near in after[k]:
            if near in waiting:
                waiting[near] -= 1
                if not waiting[near]:
                    heappush(ready, (items[near].depth, near))
    order = [k for k in order if k in seen]
    place = {k: i for i, k in enumerate(order)}
    return [items[k] for k in order], {(place[a], place[b]) for a, b in votes if a in place and b in place}


# Paths ---------------------------------------------------------------------------

def _path(points: list[tuple[int, int]], close: bool) -> str:
    """Relative path through whole-number points, without those that change nothing."""
    kept: list[tuple[int, int]] = []
    for p in points:
        if kept and kept[-1] == p:
            continue
        while len(kept) > 1:
            (ax, ay), (bx, by) = kept[-2:]
            if (bx - ax) * (p[1] - by) - (by - ay) * (p[0] - bx) or (bx - ax) * (p[0] - bx) + (by - ay) * (p[1] - by) < 0:
                break
            kept.pop()
        kept.append(p)
    if close and len(kept) > 1 and kept[0] == kept[-1]:
        kept.pop()
    if len(kept) < (3 if close else 2):
        return ""
    if close and not sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(kept, kept[1:] + kept[:1])):
        return ""
    steps = [f"{b[0] - a[0]} {b[1] - a[1]}" for a, b in zip(kept, kept[1:])]
    text = f"M{kept[0][0]} {kept[0][1]}l{' '.join(steps)}{'z' if close else ''}"
    return text.replace(" -", "-")


def _chains(edges: Iterable[tuple]) -> list[list]:
    """Directed edges joined end to end."""
    follow = defaultdict(list)
    for a, b in edges:
        follow[a].append(b)
    ends = defaultdict(int)
    for a, nexts in follow.items():
        ends[a] += len(nexts)
        for b in nexts:
            ends[b] -= 1
    chains = []
    for start in [*(p for p, n in ends.items() if n > 0), *follow]:
        while follow.get(start):
            chain = [start]
            while follow.get(chain[-1]):
                chain.append(follow[chain[-1]].pop())
            chains.append(chain)
    return chains


def _trace(edges: list[tuple], fit) -> str:
    """Path along edges given as (start, end, screen start, screen end, ...)."""
    where = {k: fit(p) for a, b, p, q, *_ in edges for k, p in ((a, p), (b, q))}
    return "".join(_path([where[k] for k in chain], chain[0] == chain[-1]) for chain in _chains(e[:2] for e in edges))


def _outlines(items: list[Facet], fit, order: set[tuple[int, int]] = frozenset()) -> list[tuple[str, str, str]]:
    """(fill, outline, sharp edges if not all of the outline) from far to near. Neighbours in the list
    that do not overlap and look the same share one path."""
    out, run = [], []
    for i, f in enumerate(items):
        fill = _trace(f.edges, fit)
        if not fill:
            continue
        lines = "" if f.sharp else _trace([e for e in f.edges if e[4]], fit) or "M0 0"
        if run and f.sharp and out[-1][0] == f.colour and not out[-1][2] and not any((k, i) in order for k in run):
            out[-1] = f.colour, out[-1][1] + fill, ""
            run.append(i)
        else:
            out.append((f.colour, fill, lines))
            run = [i]
    return out


# Pictures of parts ----------------------------------------------------------------

def _paint(material: str, light: float) -> str:
    return "#" + "".join(f"{min(255, round(c * light * 255)):02x}" for c in MATERIALS[material].rgb)


def picture(solids: list, view: View, size: int = SIZE) -> str:
    """Shaded drawing of solids, as the inside of an SVG with a square view box of `SIZE`."""
    items, order = paint_order(facets(solids, view, _paint), spots=((1 / 3, 1 / 3), (0.1, 0.1), (0.8, 0.1), (0.1, 0.8)))
    xs, ys = zip(*((p[0], p[1]) for f in items for t in f.corners for p in t))
    room = size - 24
    k = room / max(max(xs) - min(xs), max(ys) - min(ys))
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2

    def fit(p):
        return round((p[0] - cx) * k + size / 2), round((p[1] - cy) * k + size / 2)

    text = []
    for colour, outline, lines in _outlines(items, fit, order):
        if lines:
            text.append(f'<path fill="{colour}" stroke="{colour}" d="{outline}"/>')
            if lines != "M0 0":
                text.append(f'<path fill="none" d="{lines}"/>')
        else:
            text.append(f'<path fill="{colour}" d="{outline}"/>')
    return "".join(text)


def layout(faces: list[Face]) -> str:
    """The nested outlines of a DXF on the smallest usual sheet, to scale."""
    boxes = Compound(children=list(faces)).bounding_box()
    w, h = boxes.size.X, boxes.size.Y
    frame = next(((a, b) for a, b in ((400, 300), (300, 400), (600, 600)) if w <= a and h <= b), (w, h))
    k = (SIZE - 24) / max(frame)
    x0, y0 = (SIZE - frame[0] * k) / 2, (SIZE - frame[1] * k) / 2

    def fit(p):
        return (round(x0 + (p[0] - boxes.min.X + (frame[0] - w) / 2) * k),
                round(y0 + (boxes.max.Y - p[1] + (frame[1] - h) / 2) * k))

    text = []
    for face in faces:
        points, triangles = face.tessellate(TOLERANCE, ANGULAR)
        edges = {(t[i], t[i - 2]) for t in triangles for i in range(3)}
        rim = [(a, b, tuple(points[a]), tuple(points[b])) for a, b in edges if (b, a) not in edges]
        text.append(_trace(rim, fit))
    return (f'<path fill="#fff" stroke="#9aa7b2" stroke-dasharray="9 6" d="M{round(x0)} {round(y0)}h{round(frame[0] * k)}'
            f'v{round(frame[1] * k)}h{-round(frame[0] * k)}z"/><path fill="#f1dcb4" stroke="#b3261e" d="{"".join(text)}"/>')


def _fastener(code: str):
    """The fastener on its own, head up. The model has a T-slot screw and its nut as one solid."""
    _, _, thread, kind, length = STOCK_CODE.fullmatch(code).groups()
    d, length, down = int(thread[1]), int(length or 0), ((0, 0, 0), (0, 0, -1))
    if kind == "button":
        return part(cyl(d / 2, -length, 0.01) + cyl(0.95 * d, 0, 0.55 * d), code, "steel")
    if kind == "tnut":
        return part(t_nut() - cyl(d / 2, 0, 10), code, "steel")
    if kind == "nut":
        return nut((0, 0, 0), (0, 0, 1), d)
    if kind in ("washer", "penny"):
        return washer((0, 0, 0), (0, 0, 1), d, kind)
    if kind == "locknut":
        return locknut((0, 0, 0), (0, 0, 1), d)
    return {"csk": csk_screw, "cap": cap_screw, "grub": grub_screw}[kind](*down, length, d)


def _bar(length: float) -> str:
    """A whole 2020 profile, and its end four to ten times larger beside it."""
    bar = profile_2020(Plane.YZ, length, "bar")
    end = profile_2020(Plane.YZ, 38, "end")
    view = View(PART_TILT)
    return (f'<g transform="translate(0 130)">{picture([bar], view)}</g>'
            f'<g transform="translate(-10 -10) scale(.55)">{picture([end], view)}</g>')


# Drawn by hand, because the model does not have them. View box 0 0 96 96, scaled to `SIZE`.
def _icon(body: str) -> str:
    return f'<g class="icon" transform="scale(5)">{body}</g>'


_PCB = '<rect x="{0}" y="{1}" width="{2}" height="{3}" rx="3" fill="#cfe5d6"/>'
_PINS = '<path d="{}" stroke-dasharray="2 3"/>'
ICONS = {name: _icon(body) for name, body in {
    "e_board": _PCB.format(10, 20, 76, 56) + '<rect x="38" y="38" width="20" height="20" fill="#5c6b78"/>'
        '<path d="M16 27h9v8h-9zM30 27h9v8h-9zM44 27h9v8h-9zM58 27h9v8h-9zM72 27h9v8h-9z" fill="#fff"/>'
        + _PINS.format("M16 68h64M16 63h64"),
    "e_tmc2209": _PCB.format(28, 14, 40, 68) + '<path d="M36 32h24v30H36z" fill="#8a97a3"/><path d="M41 32v30M46 32v30M51 32v30M56 32v30"/>'
        + _PINS.format("M32 18v60M64 18v60"),
    "e_pca9685": _PCB.format(8, 26, 80, 44) + '<rect x="40" y="34" width="16" height="12" fill="#5c6b78"/>'
        '<rect x="14" y="32" width="14" height="10" fill="#fff"/>' + _PINS.format("M16 54h64M16 59h64M16 64h64"),
    "e_psu": '<path d="M12 34h50v30H12z" fill="#cdd5dc"/><path d="M12 34l8-8h50l-8 8zM62 34l8-8v30l-8 8z" fill="#e6eaee"/>'
        '<path d="M70 44c14 0 0 26 16 26M12 50H4" fill="none"/><path d="M40 38l-9 12h7l-3 10 10-13h-7z" fill="#f2b61c"/>'
        '<path d="M84 66h6v8h-6z" fill="#5c6b78"/>',
    "e_mains": '<path d="M30 34h26v24l-6 8H36l-6-8z" fill="#5c6b78"/><path d="M36 34V20M50 34V20" stroke-width="4"/>'
        '<path d="M43 66c0 22 34 14 34-6s8-20 14-20" fill="none" stroke-width="3"/>',
    "e_buck": _PCB.format(12, 28, 72, 40) + '<circle cx="48" cy="48" r="13" fill="#e0a15a"/><circle cx="48" cy="48" r="6" fill="#cfe5d6"/>'
        '<circle cx="24" cy="48" r="6" fill="#8a97a3"/><circle cx="72" cy="48" r="6" fill="#8a97a3"/>'
        '<path d="M16 34h5M16 62h5M75 34h5M75 62h5"/>',
    "e_usb": '<rect x="10" y="36" width="60" height="26" rx="5" fill="#cdd5dc"/><path d="M17 45h9v7h-9zM31 45h9v7h-9zM45 45h9v7h-9z" fill="#5c6b78"/>'
        '<path d="M70 49c16 0 2 24 18 24" fill="none" stroke-width="3"/><path d="M62 41h2"/>',
    "e_wire": '<g fill="none" stroke-width="3"><path d="M8 30c30 0 30 34 62 34" stroke="#b3261e"/><path d="M8 40c30 0 30 32 62 32" stroke="#1d2733"/>'
        '<path d="M8 50c30 0 30 30 62 30" stroke="#14606b"/></g><path d="M70 58h16v28H70z" fill="#fff"/><path d="M80 64h6M80 72h6M80 80h6"/>',
    "e_guard": '<path d="M14 30l34-14 34 14v38L48 84 14 68z" fill="#d5ebf2"/><path d="M14 30l34 14 34-14M48 44v40" fill="none"/>'
        '<path d="M42 56h12v14H42z" fill="#f2b61c"/><path d="M45 56v-5a3 3 0 0 1 6 0v5" fill="none"/>',
    "c_tape": '<path d="M48 78h40v-6H54" fill="#f3f5f7"/><circle cx="42" cy="48" r="30" fill="#f3f5f7"/><circle cx="42" cy="48" r="17" fill="#cdd5dc"/>'
        '<circle cx="42" cy="48" r="13" fill="#fff"/>',
    "c_glue": '<path d="M36 34h24l6 12v36H30V46z" fill="#f6efdd"/><path d="M44 34l2-18h4l2 18z" fill="#d94e1f"/><path d="M30 54h36v16H30z" fill="#e0b56c"/>',
    "c_ties": '<g fill="none" stroke-width="3"><path d="M22 84C10 52 20 18 46 16s38 22 30 44"/><path d="M34 86C22 56 32 30 50 28s28 18 20 38"/></g>'
        '<path d="M15 78h13v11H15zM29 80h13v11H29z" fill="#fff"/>',
    "c_threadlocker": '<path d="M32 36h32v46H32z" fill="#b3261e"/><path d="M40 36l5-24h6l5 24z" fill="#1d2733"/><path d="M32 50h32v18H32z" fill="#cfe0f5"/>'
        '<path d="M74 60c6 9 8 12 8 16a8 8 0 0 1-16 0c0-4 2-7 8-16z" fill="#3c78d8"/>',
    "c_cyanoacrylate": '<path d="M26 40h34l-3 46H29z" fill="#f3f5f7"/><path d="M36 40l4-14h6l4 14z" fill="#f2b61c"/><path d="M43 26V12" stroke-width="3"/>'
        '<path d="M27 54h32l-1 18H28z" fill="#f2b61c"/><path d="M76 40c5 8 7 11 7 14a7 7 0 0 1-14 0c0-3 2-6 7-14z" fill="#d5ebf2"/>',
    "v2_camera": _PCB.format(20, 20, 56, 56) + '<circle cx="48" cy="48" r="19" fill="#5c6b78"/><circle cx="48" cy="48" r="11" fill="#1d2733"/>'
        '<circle cx="44" cy="44" r="3" fill="#fff"/><path d="M26 26h1M69 26h1M26 70h1M69 70h1" stroke-width="4"/>',
    "v2_bearings": '<circle cx="36" cy="42" r="26" fill="#cdd5dc"/><circle cx="36" cy="42" r="18" fill="#fff"/><circle cx="36" cy="42" r="10" fill="#cdd5dc"/>'
        '<circle cx="36" cy="42" r="5" fill="#fff"/><path d="M36 28h.1M36 56h.1M22 42h.1M50 42h.1M26 32h.1M46 52h.1M46 32h.1M26 52h.1" stroke-width="6"/>'
        '<path d="M66 54h16v8H66zM70 62h8v24h-8z" fill="#8a97a3"/>',
}.items()}


# The bought units with more than one solid, by the kinds of their parts: patterns for `re.fullmatch`
UNITS = {
    "caster_frame": r"caster_(frame|wheel)",  # one of the four, see `part_picture`
    "lazy_susan_lower": r"lazy_susan_lower|turntable_upper",
    "as5600_pcb": r"as5600_pcb|as5600_chip",
    **{f"v2_c{n}": rf"C{n}_(?!nema17|leg).*" + (rf"|C{n}_leg" if n != 1 else "") for n in range(1, 5)},
}


def part_picture(cfg: SorterConfig, row: dict, own: list, parts: list) -> tuple[str, str]:
    """The picture of one row and a remark. `own` are its solids before the machine is posed, `parts`
    all solids of the machine."""
    key = row["id"]
    if key in ICONS:
        return ICONS[key], NOT_MODELLED
    if "file" in row:
        return layout(laser_sheets(cfg)[key]), ""
    if key == "v2_c1_2020_legs":
        return _bar(228), ""
    if STOCK_CODE.fullmatch(key):
        return (_bar(row["length_mm"]) if key.startswith("2020_") else picture([_fastener(key)], View(PART_TILT))), ""
    if key in UNITS:
        up = (0, 0, -1) if key == "as5600_pcb" else (0, 0, 1)  # its chip points down
        unit = [s for s in parts if re.fullmatch(UNITS[key], s.kind)]
        if key == "caster_frame":  # frame and wheel stand next to each other in the tree
            unit = unit[:2]
        return picture(unit, View(PART_TILT, up)), ""
    if not own:
        raise ValueError(f"no picture for {key}: neither modelled nor drawn")
    up = Vector(*PRINT_ORIENTATION.get(key, (0, 0, -1 if key == "drum_nema17" else 1)))  # its shaft points down
    if key == "drive_pinion":  # lies in the frame of the cartridge
        place = kits(cfg)[cfg.feeder].place
        up = (place * Pos(up)).position - place.position
    elif row["category"] == "Feeder drive and hardware":  # round parts on tilted axles
        up = tilted_frame(cfg).z_dir
    return picture(own[:1], View(PART_TILT, tuple(up))), ""


# Where it goes --------------------------------------------------------------------

def _zones(cfg: SorterConfig, parts: list) -> dict[str, list]:
    """Roughly where the things go that the model does not have. The electronics bay is 200 x 120 mm."""
    def zone(*bounds):
        return part(box(*bounds), "zone", "print")

    def like(pattern):
        return [s for s in parts if re.fullmatch(pattern, s.kind)]

    half, z = 330, cfg.base_top
    bay = zone(-half, -half + 200, -half - 25, -half, z + 30, z + 150)
    guard = zone(-half - 20, half + 20, -half - 20, half + 20, 0, cfg.feeder_plate_top)
    psu = zone(-60, 110, -half - 100, -half - 30, 0, 40)  # on the table, outside of the guard
    lead = zone(110, half, -half - 70, -half - 60, 0, 10)
    loom = zone(-half - 5, -half + 15, -half - 25, -half - 5, z + 150, cfg.feeder_plate_top)
    rotors, rings = like(r"C\d_rotor"), like(r"C\d_camera_ring")
    return {**dict.fromkeys(("e_board", "e_tmc2209", "e_pca9685", "e_buck", "e_usb"), [bay]),
            "e_psu": [psu], "e_mains": [psu, lead], "e_wire": [bay, loom], "e_guard": [guard],
            "c_tape": like("hood_cheek_(left|right)|chute_upper_side_(left|right)"),
            "c_glue": like("floor|hood_sill|deck_rib|locator_(inner|outer)|caster_plate_(upper|lower)"),
            "c_ties": like("chute_upper_side_left|chute_bracket|electronics_plate"), "c_cyanoacrylate": like("magnet_cap"),
            "c_threadlocker": like("pulley_20t|crank_arm|rod_collar|drum_nema17|drive_pinion"), "v2_bearings": rotors, "v2_camera": rings,
            **{tool: like(kind) for tool, (kind, _) in LOOSE.items()}}


def _whole(p) -> tuple[int, int]:
    return round(p[0]), round(p[1])


def _tone(_, light: float) -> str:
    return "0" if light > 0.95 else "1" if light > 0.72 else "2"


@dataclass
class Placed:
    """One solid as it stands in the picture of the machine."""
    spot: tuple[float, float, float]  # middle on the screen and half of its size
    facets: list[Facet]  # none if it is tiny
    outline: str = ""  # and then this


def placed(solid) -> Placed:
    view = View(MACHINE_TILT)
    points = [view(tuple(p)) for p in solid.tessellate(TOLERANCE, ANGULAR)[0]]
    (left, right), (low, high) = ((min(p[k] for p in points), max(p[k] for p in points)) for k in (0, 1))
    across = max(right - left, high - low)
    spot = (left + right) / 2, (low + high) / 2, across / 2
    if across < TINY:  # a few pixels at most, so its silhouette does
        return Placed(spot, [], _path(_hull({_whole(p) for p in points}), True))
    return Placed(spot, facets([solid], view, _tone))


def ghost(parts: list[Placed]) -> dict:
    """The whole machine in pale grey: one backdrop for every row. Screws and nuts are left out."""
    items, order = paint_order([f for p in parts for f in p.facets], 200, spots=())
    paths = [[int(tone), d] for tone, d, _ in _outlines(items, _whole, order)]
    xs, ys = zip(*(_whole(p) for f in items for t in f.corners for p in t))
    pad = 110  # room for rings, guard and, below, the power supply
    side = max(max(xs) - min(xs), max(ys) - min(ys)) + 2 * pad
    return {"box": [round((min(xs) + max(xs) - side) / 2), round((min(ys) + max(ys) - side) / 2) + 50, side], "paths": paths}


def _hull(points: set[tuple[int, int]]) -> list[tuple[int, int]]:
    """Convex outline."""
    def half(ordered):
        line = []
        for p in ordered:
            while len(line) > 1 and ((line[-1][0] - line[-2][0]) * (p[1] - line[-2][1])
                                     <= (line[-1][1] - line[-2][1]) * (p[0] - line[-2][0])):
                line.pop()
            line.append(p)
        return line[:-1]
    ordered = sorted(points)
    return half(ordered) + half(ordered[::-1])


def _clusters(spots: list[tuple[float, float, float]], reach: float = 130) -> list[tuple[float, float, float]]:
    """Circles round spots (x, y, radius) that lie close together."""
    groups: list[list] = []
    for s in spots:
        near = [g for g in groups if any(dist(s[:2], o[:2]) < reach for o in g)]
        groups = [g for g in groups if not any(g is n for n in near)] + [[s, *(o for g in near for o in g)]]
    out = []
    for g in groups:
        x, y = ((min(s[i] for s in g) + max(s[i] for s in g)) / 2 for i in (0, 1))
        out.append((x, y, max(hypot(s[0] - x, s[1] - y) + s[2] for s in g)))
    return out


def locator(solids: list[Placed], approximate: bool = False) -> str:
    """Every one of the solids in the accent colour, to lie over the backdrop. What would be lost at
    the size of a thumbnail gets a dot, and rings round each group."""
    items, order = paint_order([f for p in solids for f in p.facets])
    shown = {id(f) for f in items}
    dots = [_whole(p.spot) for p in solids if not any(id(f) in shown for f in p.facets)]  # tiny, or behind another one
    small = "".join(p.outline for p in solids)
    text = "".join(f'<path class="h{tone}" d="{d}"/>' for tone, d, _ in _outlines(items, _whole, order))
    if small:
        text += f'<path class="h1" d="{small}"/>'
    if approximate:
        text = f'<g class="zone">{text}</g>'
    if dots:
        text += f'<path class="dot" d="{"".join(f"M{x} {y}h0" for x, y in sorted(set(dots)))}"/>'
    groups = _clusters([p.spot for p in solids])
    if len(groups) <= 6:
        text += "".join(f'<circle class="ring" cx="{x:.0f}" cy="{y:.0f}" r="{max(r + 25, 60) + more:.0f}"/>'
                        for x, y, r in groups if r < SMALL for more in (0, 38))
    return text


def visuals(cfg: SorterConfig, sorter: Compound, rows: list[dict], row_ids: list[tuple[str, ...]]) -> dict:
    """The backdrop of one machine, and for every row its part, its place, how many solids are marked
    and what to say about either picture. `row_ids` are the rows of each of `leaves(sorter)`."""
    parts, own = list(leaves(sorter)), list(own_leaves(sorter))
    marked, before = defaultdict(list), defaultdict(list)
    for solid, first, ids in zip(parts, own, row_ids, strict=True):
        for i in ids:
            marked[i].append(solid)
            before[i].append(first)
    if lost := set(marked) - {r["id"] for r in rows}:
        raise ValueError(f"modelled, but without a row: {sorted(lost)}")
    zones, out = _zones(cfg, parts), {}
    stands = {id(s): placed(s) for s in parts}
    for r in rows:
        key = r["id"]
        image, remark = part_picture(cfg, r, before[key], parts)
        solids = marked[key] or zones.get(key)
        if not solids:
            raise ValueError(f"no place in the machine for {key}")
        where = "" if marked[key] else LOOSE.get(key, ("", ZONE))[1]
        if key == "hub_assembly_gauge_3mm":
            where = "the two shims stay in the machine; the four gauges are loose tools"
        out[key] = {"part": image, "where": locator([stands.get(id(s)) or placed(s) for s in solids], not marked[key]), "count": len(marked[key]),
                    "remarks": [remark, where]}
    return {"ghost": ghost(list(stands.values())), "rows": out}


def media(machines: dict[str, dict]) -> dict:
    """All machines for the page: equal pictures are stored once, and rows point at them by number."""
    pictures: dict[str, int] = {}

    def once(text):
        return pictures.setdefault(text, len(pictures))

    rows = {name: {key: [once(v["part"]), once(v["where"]), v["count"], *v["remarks"]] for key, v in m["rows"].items()}
            for name, m in machines.items()}
    return {"size": SIZE, "ghosts": {name: m["ghost"] for name, m in machines.items()}, "rows": rows,
            "pictures": list(pictures)}
