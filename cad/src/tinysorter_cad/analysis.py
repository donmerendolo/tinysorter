"""Engineering numbers measured on the solids themselves."""

from copy import copy
from dataclasses import dataclass
from math import acos, atan2, ceil, cos, hypot, pi, radians, sin, tan

import numpy as np
from build123d import BoundBox, Compound, Location, Shape, Solid, Vector, Vertex
from nanocct.Bnd import Bnd_OBB
from nanocct.BRep import BRep_Builder, BRep_Tool
from nanocct.BRepAdaptor import BRepAdaptor_Surface
from nanocct.BRepBndLib import BRepBndLib
from nanocct.BRepExtrema import BRepExtrema_DistShapeShape
from nanocct.BRepGProp import BRepGProp
from nanocct.BRepLProp import BRepLProp_SLProps
from nanocct.BRepMesh import BRepMesh_IncrementalMesh
from nanocct.BRepTools import BRepTools
from nanocct.gp import gp_Dir, gp_Lin, gp_Pnt
from nanocct.GProp import GProp_GProps
from nanocct.IntCurvesFace import IntCurvesFace_ShapeIntersector
from nanocct.TopAbs import TopAbs_Orientation
from nanocct.TopLoc import TopLoc_Location
from nanocct.TopoDS import TopoDS_Compound

try:
    import manifold3d as _m3d
except ImportError:
    _m3d = None

from . import mini_helical as mini
from .assembly import build_sorter, machine_leaves, sub
from .bins import bin_centers, bin_solid, flat_litres, payload
from .channels import channel_center, travel
from .chute import split_z
from .core import MATERIALS, box, child, leaves
from .params import BEAM, LAMP, PRESETS, SorterConfig
from .zones import PLAY, _resample

G = 9.81
BED, PRINTER = (400.0, 300.0), 220.0  # what has to fit the laser cutter, and the printer in every direction
EXACT_OCCT = False  # set True via pytest --exact to run pure OCCT B-rep intersection checks
MESH_LIN, MESH_ANG = 0.05, 0.25
_UNBUILT = object()
_BASE_MESH: dict = {}  # TopoDS_TShape -> (verts_f32, tris_u32, Manifold | None | _UNBUILT)
_LOCAL_PROPS: dict = {}  # TopoDS_TShape -> (volume, cog_np3, inertia_np3x3)
_MIN_WALL_CACHE: dict = {}  # (TShape, step) -> (thickness, local_spot_np3)
_IS_VALID: dict = {}  # TopoDS_TShape -> bool
_OBB: dict = {}  # TopoDS_TShape -> its box, turned as it is tightest
_COMMON: dict = {}  # (TShape, TShape, placement of the second in the first, exact) -> mm3
_BOXES: dict = {}  # (TopoDS_TShape, placement) -> (x0, y0, z0, x1, y1, z1)


def is_valid(solid: Shape) -> bool:
    """Cached B-rep validity check keyed by TShape."""
    key = solid.wrapped.TShape()
    if key not in _IS_VALID:
        _IS_VALID[key] = solid.is_valid
    return _IS_VALID[key]


# Interference ------------------------------------------------------------

def _boxes(solids):
    """Each shape with its box, cached by TShape and placement: the same parts are asked for again and again."""
    out = []
    for s in solids:
        key = s.wrapped.TShape(), _trsf_mat34(s).tobytes()
        if key not in _BOXES:
            b = s.bounding_box(optimal=False)
            _BOXES[key] = (*b.min, *b.max)
        out.append((s, _BOXES[key]))
    return out


def _apart(a, b, margin=0.0):
    return any(a[i] > b[i + 3] + margin or b[i] > a[i + 3] + margin for i in range(3))


class _Meet:
    """Whether two solids can have any volume in common: exact, and far cheaper than the Boolean that measures it.
    Without two faces that may touch, one of them would have to lie inside the other as a whole."""

    def __init__(self):
        self._known = {}

    def _of(self, solid):
        if id(solid) not in self._known:  # the solid is kept as well, so that its id stays its own
            self._known[id(solid)] = [solid, _tight(solid, -1e-6), None]
        return self._known[id(solid)]

    def _faces(self, solid, other_box):
        entry = self._of(solid)
        if entry[2] is None:
            entry[2] = [(box, _tight(f, 1e-4)) for f, box in _boxes(solid.faces())]
        return [f for f in entry[2] if not _apart(f[0], other_box)]

    def __call__(self, a, box_a, b, box_b) -> bool:
        if _apart(box_a, box_b, -1e-6) or self._of(a)[1].IsOut(self._of(b)[1]):
            return False
        others = self._faces(b, box_a)
        if any(not _apart(p, q) and not tight.IsOut(other) for p, tight in self._faces(a, box_b) for q, other in others):
            return True
        return _holds_a_corner(a, box_a, b) or _holds_a_corner(b, box_b, a)


def _tight(shape, more: float):
    """A box that is turned with the shape, `more` mm larger on each side. A board that leans has a very large upright
    one. A nanometre less, and two boards that lie flat on each other are apart. It is measured once for every shape and moved along."""
    key, move = shape.wrapped.TShape(), shape.wrapped.Location().Transformation()
    if key not in _OBB:
        _OBB[key] = Bnd_OBB()
        BRepBndLib.AddOBB_s(shape.wrapped.Located(TopLoc_Location()), _OBB[key], False, False, False)
    b = _OBB[key]
    return Bnd_OBB(gp_Pnt(b.Center()).Transformed(move), *(gp_Dir(d).Transformed(move) for d in (b.XDirection(), b.YDirection(), b.ZDirection())),
                   *(max(half + more, 0) for half in (b.XHSize(), b.YHSize(), b.ZHSize())))


def _holds_a_corner(outer, box, inner) -> bool:
    corners = [Vector(s.vertices()[0]) for s in inner.solids()]
    return any(not _apart((*c, *c), box) and any(s.is_inside(c) for s in outer.solids()) for c in corners)


def common_volume(a: Shape, b: Shape) -> float:
    return sum(s.volume for s in a.intersect(b))


def _trsf_mat34(shape: Shape) -> np.ndarray:
    trsf = shape.wrapped.Location().Transformation()
    return np.array([[trsf.Value(r, c) for c in range(1, 5)] for r in range(1, 4)], dtype=np.float64)


def _face_mesh_np(face) -> tuple[np.ndarray, np.ndarray]:
    """Read already-computed OCCT triangulation for a single face directly as numpy arrays."""
    loc = TopLoc_Location()
    poly = BRep_Tool.Triangulation_s(face.wrapped, loc)
    if poly is None:
        return np.empty((0, 3), dtype=np.float64), np.empty((0, 3), dtype=np.int64)
    nodes = np.asarray(poly.InternalNodes(), dtype=np.float64)
    if not loc.IsIdentity():
        trsf = loc.Transformation()
        mat = np.array([[trsf.Value(r, c) for c in range(1, 5)] for r in range(1, 4)], dtype=np.float64)
        nodes = nodes @ mat[:, :3].T + mat[:, 3]
    tris = np.asarray(poly.InternalTriangles(), dtype=np.int64) - 1
    if face.wrapped.Orientation() == TopAbs_Orientation.TopAbs_REVERSED:
        tris = tris[:, [0, 2, 1]]
    return nodes, tris


def _extract_mesh(local_solid: Solid) -> tuple[np.ndarray, np.ndarray]:
    """Extract concatenated triangles of an already-meshed solid without Python per-vertex loops."""
    verts_list, tris_list, offset = [], [], 0
    for face in local_solid.faces():
        nodes, tris = _face_mesh_np(face)
        if not len(nodes) or not len(tris):
            continue
        verts_list.append(nodes)
        tris_list.append(tris + offset)
        offset += len(nodes)
    if not verts_list:
        return np.empty((0, 3), dtype=np.float32), np.empty((0, 3), dtype=np.uint32)
    return np.vstack(verts_list).astype(np.float32, copy=False), np.vstack(tris_list).astype(np.uint32, copy=False)


def _local_props(key, local_solid: Solid) -> tuple[float, np.ndarray, np.ndarray]:
    if key not in _LOCAL_PROPS:
        gp = GProp_GProps()
        BRepGProp.VolumeProperties_s(local_solid.wrapped, gp)
        c = gp.CentreOfMass()
        m = gp.MatrixOfInertia()
        mat = np.array([[m.Value(r, k) for k in range(1, 4)] for r in range(1, 4)], dtype=np.float64)
        _LOCAL_PROPS[key] = (gp.Mass(), np.array([c.X(), c.Y(), c.Z()], dtype=np.float64), mat)
    return _LOCAL_PROPS[key]


def _build_manifold(verts: np.ndarray, tris: np.ndarray, vol_occt: float | None = None):
    if _m3d is None or not len(verts) or not len(tris):
        return None
    try:
        cand = _m3d.Manifold(_m3d.Mesh(vert_properties=verts, tri_verts=tris).merge())
        vol_m = cand.volume()
        if cand.status() != _m3d.Error.NoError or vol_m <= 0:
            return None
        if vol_occt is not None and abs(vol_m - vol_occt) / max(vol_occt, 1e-6) >= 0.05:
            return None
        return cand
    except Exception:
        return None


def _warm_meshes(solids) -> None:
    """Tessellate any uncached unique solid TShapes together in parallel and build watertight Manifold meshes when available."""
    missing = {}
    for s in solids:
        key = s.wrapped.TShape()
        if key not in _BASE_MESH:
            missing[key] = Solid(s.wrapped.Located(TopLoc_Location()))
    if not missing:
        return
    BRepMesh_IncrementalMesh(Compound(children=list(missing.values())).wrapped, MESH_LIN, False, MESH_ANG, True)
    for key, sl in missing.items():
        verts, tris = _extract_mesh(sl)
        vol = _local_props(key, sl)[0]
        mf = _build_manifold(verts, tris, vol) if _m3d is not None else None
        _BASE_MESH[key] = (verts, tris, mf)


def _placed_manifold(solid: Shape, cache: dict):
    sid = id(solid)
    if sid in cache:
        return cache[sid]
    key = solid.wrapped.TShape()
    verts, tris, base = _BASE_MESH[key]
    if base is _UNBUILT:
        base = _build_manifold(verts, tris)
        _BASE_MESH[key] = (verts, tris, base)
    if base is None:
        val = None
    elif solid.wrapped.Location().IsIdentity():
        val = base
    else:
        val = base.transform(_trsf_mat34(solid))
    cache[sid] = val
    return val


def _as_one(manifolds):
    """Solids that share no volume, as one mesh; None if the kernel does not take it."""
    if not manifolds:
        return None
    verts, tris, n = [], [], 0
    for one in manifolds:
        mesh = one.to_mesh64()
        verts.append(np.asarray(mesh.vert_properties)[:, :3])
        tris.append(np.asarray(mesh.tri_verts) + n)
        n += len(verts[-1])
    body = _m3d.Manifold(_m3d.Mesh64(vert_properties=np.concatenate(verts), tri_verts=np.concatenate(tris).astype(np.uint64)))
    return body if body.status() == _m3d.Error.NoError else None


def filled(solid: Shape, probes) -> bool:
    """Is there material in all of every probe? They lie apart. Told by the meshes, whose flat faces are exact, or by the kernel."""
    probes = list(probes)
    if not EXACT_OCCT and _m3d is not None:
        _warm_meshes([solid, *probes])
        cache: dict = {}
        body, many = _placed_manifold(solid, cache), [_placed_manifold(p, cache) for p in probes]
        if body is not None and None not in many and all((m - body).volume() <= 1e-3 for m in many):
            return True
    whole = sum(p.volume for p in probes)
    return abs(common_volume(solid, Compound(children=[copy(p) for p in probes])) - whole) <= 1e-4 * whole


def _candidate_pairs(boxes_a, boxes_b, self_mode: bool = False):
    """Vectorized AABB broadphase returning index pairs whose boxes overlap by more than -1e-6 mm."""
    if self_mode:
        boxes_b = boxes_a
    na, nb = len(boxes_a), len(boxes_b)
    if not na or not nb:
        return []
    a = np.asarray(boxes_a, dtype=np.float64)
    b = np.asarray(boxes_b, dtype=np.float64)
    m = -1e-6
    hit = (
        (a[:, None, 0] <= b[None, :, 3] + m) & (b[None, :, 0] <= a[:, None, 3] + m)
        & (a[:, None, 1] <= b[None, :, 4] + m) & (b[None, :, 1] <= a[:, None, 4] + m)
        & (a[:, None, 2] <= b[None, :, 5] + m) & (b[None, :, 2] <= a[:, None, 5] + m)
    )
    if self_mode:
        hit = np.triu(hit, k=1)
    return list(zip(*np.nonzero(hit)))


def _check_overlap(a: Shape, box_a, b: Shape, box_b, meet: _Meet, mf_cache: dict, tolerance: float) -> float:
    """Volume in common. Two solids that lie to each other as two others of the same shapes did share the same."""
    ma, mb = _trsf_mat34(a), _trsf_mat34(b)
    key = (a.wrapped.TShape(), b.wrapped.TShape(), EXACT_OCCT, (np.round(ma[:, :3].T @ np.column_stack((mb[:, :3], mb[:, 3] - ma[:, 3])), 7) + 0.0).tobytes())
    if key not in _COMMON:
        _COMMON[key] = _measure_overlap(a, box_a, b, box_b, meet, mf_cache)
    return _COMMON[key]


def _measure_overlap(a: Shape, box_a, b: Shape, box_b, meet: _Meet, mf_cache: dict) -> float:
    if not EXACT_OCCT and _m3d is not None:
        ma = _placed_manifold(a, mf_cache)
        mb = _placed_manifold(b, mf_cache)
        if ma is not None and mb is not None:
            if (ma ^ mb).volume() <= 1e-4:
                return 0.0
            return common_volume(a, b)
    return common_volume(a, b) if meet(a, box_a, b, box_b) else 0.0


def interferences(first, second, tolerance: float = 1e-3) -> list[tuple[str, str, float]]:
    """Exact overlaps in mm3 between two sets of solids: fast watertight Manifold prefilter confirmed by OCCT, or pure OCCT when EXACT_OCCT."""
    first_b, second_b = _boxes(first), _boxes(second)
    pairs = _candidate_pairs([b for _, b in first_b], [b for _, b in second_b])
    return _named(_overlaps(first_b, second_b, pairs, tolerance)) if pairs else []


def _named(found) -> list[tuple[str, str, float]]:
    return [(a.label, b.label, volume) for a, b, volume in found]


def _overlaps(first_b, second_b, pairs, tolerance: float) -> list[tuple[Shape, Shape, float]]:
    use_m3d = not EXACT_OCCT and _m3d is not None
    if use_m3d and len(pairs) > 25:
        obb_a = {i: _tight(first_b[i][0], -1e-6) for i in {p[0] for p in pairs}}
        obb_b = {j: _tight(second_b[j][0], -1e-6) for j in {p[1] for p in pairs}}
        pairs = [(i, j) for i, j in pairs if not obb_a[i].IsOut(obb_b[j])]
        if not pairs:
            return []
    if use_m3d:
        needed = {first_b[i][0] for i, _ in pairs} | {second_b[j][0] for _, j in pairs}
        _warm_meshes(needed)
    meet, mf_cache, found = _Meet(), {}, []
    for i, j in pairs:
        a, box_a = first_b[i]
        b, box_b = second_b[j]
        volume = _check_overlap(a, box_a, b, box_b, meet, mf_cache, tolerance)
        if volume > tolerance:
            found.append((a, b, volume))
    return found


def self_interferences(parts, tolerance: float = 1e-3) -> list[tuple[str, str, float]]:
    """Overlaps among the solids of one set."""
    boxed = _boxes(parts)
    pairs = _candidate_pairs([b for _, b in boxed], (), self_mode=True)
    return _named(_overlaps(boxed, boxed, pairs, tolerance)) if pairs else []


def _short(values) -> list[float]:
    return [round(v, 2) + 0.0 for v in values]  # no -0.0


def clash_details(first, second=None, tolerance: float = 1e-3, *, self_mode: bool = False) -> list[dict]:
    """Where the solids of two sets, or of one set in `self_mode`, overlap. Only pairs that do clash are cut by the kernel."""
    first_b = _boxes(first)
    second_b = first_b if self_mode else _boxes(second)
    pairs = _candidate_pairs([b for _, b in first_b], [b for _, b in second_b], self_mode)
    out = []
    for a, b, _ in _overlaps(first_b, second_b, pairs, tolerance) if pairs else ():
        pieces = a.intersect(b)
        boxes = [p.bounding_box() for p in pieces]
        low = [min(v) for v in zip(*(tuple(q.min) for q in boxes))]
        high = [max(v) for v in zip(*(tuple(q.max) for q in boxes))]
        out.append({"a": a.label, "b": b.label, "volume_mm3": round(sum(p.volume for p in pieces), 2), "center": _short((p + q) / 2 for p, q in zip(low, high)),
                    "min": _short(low), "max": _short(high), "size": _short(q - p for p, q in zip(low, high))})
    return out


def format_clashes(first, second=None, *, tolerance: float = 1e-3, self_mode: bool = False) -> str:
    """One line per clash, as the message of an `assert`, which works it out only when it fails."""
    found = clash_details(first, second, tolerance, self_mode=self_mode)
    return "\n".join([f"{len(found)} clash(es), mm:", *(f"  {c['a']} <-> {c['b']}  vol {c['volume_mm3']}  center {c['center']}  size {c['size']}" for c in found)])


_DIST_PAIR: dict = {}  # in-memory only; never serialized to disk


def clearance_between(first, second) -> dict:
    """Exact smallest distance between two sets of solids, and where it is. Pair by pair, nearest boxes first, on the bare solids of the kernel:
    in a compound it does not see that one solid lies inside another, and finds a gap there."""
    first_b, second_b = _boxes(first), _boxes(second)
    if not first_b or not second_b:
        raise ValueError("clearance_between needs at least one solid on each side")
    a, b = (np.asarray([box_ for _, box_ in boxed]) for boxed in (first_b, second_b))
    gaps = np.linalg.norm(np.maximum(0, np.maximum(a[:, None, :3] - b[None, :, 3:], b[None, :, :3] - a[:, None, 3:])), axis=2)
    best = None
    for k in np.argsort(gaps, axis=None, kind="stable"):
        i, j = np.unravel_index(k, gaps.shape)
        if best and (best[0] <= 0 or gaps[i, j] >= best[0]):
            break
        one, other = first_b[i][0], second_b[j][0]
        ma, mb = _trsf_mat34(one), _trsf_mat34(other)
        rel_bytes = (np.round(ma[:, :3].T @ np.column_stack((mb[:, :3], mb[:, 3] - ma[:, 3])), 7) + 0.0).tobytes()
        key = (one.wrapped.TShape(), other.wrapped.TShape(), int(one.wrapped.Orientation().value), int(other.wrapped.Orientation().value), rel_bytes)
        hit = _DIST_PAIR.get(key)
        if hit is None:
            ext = BRepExtrema_DistShapeShape(one.wrapped, other.wrapped)
            if not ext.IsDone() or not ext.NbSolution():
                raise RuntimeError(f"the kernel found no distance between {one.label} and {other.label}")
            p, q = ext.PointOnShape1(1), ext.PointOnShape2(1)
            ra_t, ta = ma[:, :3].T, ma[:, 3]
            pl = ra_t @ (np.array([p.X(), p.Y(), p.Z()]) - ta)
            ql = ra_t @ (np.array([q.X(), q.Y(), q.Z()]) - ta)
            hit = (float(ext.Value()), pl, ql)
            _DIST_PAIR[key] = hit
        d, pl, ql = hit
        if best is None or d < best[0]:
            pw = ma[:, :3] @ pl + ma[:, 3]
            qw = ma[:, :3] @ ql + ma[:, 3]
            best = d, one.label, other.label, pw, qw
    distance, label_a, label_b, p, q = best
    return {"distance_mm": round(distance, 2), "a": label_a, "b": label_b, "point_a": _short(p), "point_b": _short(q)}


class StaticSet:
    """Pre-boxed stationary solids with lazy mesh warming for fast repeated sweep checks."""

    def __init__(self, solids):
        self.boxed = _boxes(solids)
        self.arr = np.asarray([b for _, b in self.boxed], dtype=np.float64) if self.boxed else np.empty((0, 6))
        self.mf_cache: dict = {}

    def _ensure_static(self, indices) -> None:
        if EXACT_OCCT or _m3d is None or not indices:
            return
        need = [self.boxed[j][0] for j in indices if id(self.boxed[j][0]) not in self.mf_cache]
        if need:
            _warm_meshes(need)
            for s in need:
                _placed_manifold(s, self.mf_cache)

    def interferences(self, moving, tolerance: float = 1e-3) -> list[tuple[str, str, float]]:
        moving_b = _boxes(moving)
        if not moving_b or not self.boxed:
            return []
        a = np.asarray([b for _, b in moving_b], dtype=np.float64)
        b = self.arr
        m = -1e-6
        hit = (
            (a[:, None, 0] <= b[None, :, 3] + m) & (b[None, :, 0] <= a[:, None, 3] + m)
            & (a[:, None, 1] <= b[None, :, 4] + m) & (b[None, :, 1] <= a[:, None, 4] + m)
            & (a[:, None, 2] <= b[None, :, 5] + m) & (b[None, :, 2] <= a[:, None, 5] + m)
        )
        pairs = list(zip(*np.nonzero(hit)))
        if not pairs:
            return []
        if not EXACT_OCCT and _m3d is not None:
            _warm_meshes({moving_b[i][0] for i, _ in pairs})
            self._ensure_static({j for _, j in pairs})
        meet, mf_cache, found = _Meet(), dict(self.mf_cache), []
        for i, j in pairs:
            sa, ba = moving_b[i]
            sb, bb = self.boxed[j]
            vol = _check_overlap(sa, ba, sb, bb, meet, mf_cache, tolerance)
            if vol > tolerance:
                found.append((sa.label, sb.label, vol))
        return found

    def check_rotation(self, base_solids, angles_deg, tolerance: float = 1e-3) -> list[tuple[float, str, str, float]]:
        """Check `base_solids` rotated about Z at every angle in `angles_deg` against this set."""
        if not base_solids or not self.boxed:
            return []
        if EXACT_OCCT or _m3d is None:
            found = []
            for angle in angles_deg:
                loc = Location((0, 0, 0), (0, 0, angle)) if angle else None
                rotated = [s.moved(loc) for s in base_solids] if loc is not None else list(base_solids)
                for la, lb, vol in self.interferences(rotated, tolerance):
                    found.append((angle, la, lb, vol))
            return found
        _warm_meshes(base_solids)
        m0_cache: dict = {}
        valid_m, fallback_base = [], []
        for sa in base_solids:
            m0 = _placed_manifold(sa, m0_cache)
            if m0 is None:
                fallback_base.append(sa)
            else:
                valid_m.append((sa, m0))
        b = self.arr
        m = -1e-6
        rz_hit = None
        if valid_m:
            ra_min, ra_max, za0, za1 = [], [], [], []
            for sa, _ in valid_m:
                verts, _, _ = _BASE_MESH[sa.wrapped.TShape()]
                if not len(verts):
                    ra_min.append(0.0)
                    ra_max.append(float("inf"))
                    za0.append(-float("inf"))
                    za1.append(float("inf"))
                    continue
                wv = verts.astype(np.float64)
                if not sa.wrapped.Location().IsIdentity():
                    mat = _trsf_mat34(sa)
                    wv = wv @ mat[:, :3].T + mat[:, 3]
                rr = np.hypot(wv[:, 0], wv[:, 1])
                ra_min.append(float(rr.min()) - MESH_LIN)
                ra_max.append(float(rr.max()) + MESH_LIN)
                za0.append(float(wv[:, 2].min()) - MESH_LIN)
                za1.append(float(wv[:, 2].max()) + MESH_LIN)
            ra_min_a = np.asarray(ra_min, dtype=np.float64)
            ra_max_a = np.asarray(ra_max, dtype=np.float64)
            za0_a = np.asarray(za0, dtype=np.float64)
            za1_a = np.asarray(za1, dtype=np.float64)
            rb_max = np.hypot(np.maximum(np.abs(b[:, 0]), np.abs(b[:, 3])), np.maximum(np.abs(b[:, 1]), np.abs(b[:, 4])))
            rb_min = np.hypot(np.maximum(0.0, np.maximum(b[:, 0], -b[:, 3])), np.maximum(0.0, np.maximum(b[:, 1], -b[:, 4])))
            rz_full = (
                (ra_min_a[:, None] <= rb_max[None, :] + 1e-6) & (ra_max_a[:, None] >= rb_min[None, :] - 1e-6)
                & (za0_a[:, None] <= b[None, :, 5] + 1e-6) & (za1_a[:, None] >= b[None, :, 2] - 1e-6)
            )
            keep = np.nonzero(rz_full.any(axis=1))[0]
            valid_m = [valid_m[i] for i in keep.tolist()]
            rz_hit = rz_full[keep]
            bbs = [m0.bounding_box() for _, m0 in valid_m]
            corners_xy = np.array(
                [[[x0, y0], [x1, y0], [x0, y1], [x1, y1]] for x0, y0, _, x1, y1, _ in bbs],
                dtype=np.float64,
            ) if bbs else np.empty((0, 4, 2), dtype=np.float64)
            z0_arr = np.array([bb[2] for bb in bbs], dtype=np.float64)
            z1_arr = np.array([bb[5] for bb in bbs], dtype=np.float64)
        # What stands still is one body, and so is what turns: one Boolean for every angle. Only if they share anything are the pairs looked at
        fixed = np.nonzero(rz_hit.any(axis=0))[0].tolist() if valid_m else []
        self._ensure_static(fixed)
        still = [body for j in fixed if (body := self.mf_cache[id(self.boxed[j][0])]) is not None]
        whole = _as_one(still), _as_one([m0 for _, m0 in valid_m])
        found = []
        for angle in angles_deg:
            loc = Location((0, 0, 0), (0, 0, angle)) if angle else None
            if fallback_base:
                fb_rot = [sa.moved(loc) for sa in fallback_base] if loc is not None else list(fallback_base)
                for la, lb, vol in self.interferences(fb_rot, tolerance):
                    found.append((angle, la, lb, vol))
            if not valid_m:
                continue
            c, s_ang = cos(radians(angle)), sin(radians(angle))
            rot = np.array([[c, -s_ang, 0.0, 0.0], [s_ang, c, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0]], dtype=np.float64)
            if len(still) == len(fixed) and None not in whole and (whole[1].transform(rot) ^ whole[0]).volume() <= 1e-4:
                continue
            r2 = np.array([[c, -s_ang], [s_ang, c]], dtype=np.float64)
            rot_xy = corners_xy @ r2.T
            mn = rot_xy.min(axis=1)
            mx = rot_xy.max(axis=1)
            a = np.column_stack((mn[:, 0], mn[:, 1], z0_arr, mx[:, 0], mx[:, 1], z1_arr))
            hit = rz_hit & (
                (a[:, None, 0] <= b[None, :, 3] + m) & (b[None, :, 0] <= a[:, None, 3] + m)
                & (a[:, None, 1] <= b[None, :, 4] + m) & (b[None, :, 1] <= a[:, None, 4] + m)
                & (a[:, None, 2] <= b[None, :, 5] + m) & (b[None, :, 2] <= a[:, None, 5] + m)
            )
            pairs = list(zip(*np.nonzero(hit)))
            if not pairs:
                continue
            rot_m: dict = {}
            self._ensure_static({j for _, j in pairs})
            for ii, j in pairs:
                sa, m0 = valid_m[ii]
                if ii not in rot_m:
                    rot_m[ii] = m0 if angle == 0 else m0.transform(rot)
                mr = rot_m[ii]
                sb, _ = self.boxed[j]
                sm = self.mf_cache[id(sb)]
                if sm is not None and (mr ^ sm).volume() <= 1e-4:
                    continue
                sa_rot = sa.moved(loc) if loc is not None else sa
                vol = common_volume(sa_rot, sb)
                if vol > tolerance:
                    found.append((angle, sa.label, sb.label, vol))
        return found


def clearance_to_faces(solids, target_face_boxes, search: float = 40.0) -> float:
    """Exact smallest distance from `solids` to a prefiltered list of `(face, box)` pairs, up to `search` mm. Taken between the faces
    whose boxes are that close, so only `interferences` notices a face that is buried in a solid."""
    boxed = _boxes(solids)
    if not boxed or not target_face_boxes:
        return search
    builder = BRep_Builder()
    comp_a, comp_b = TopoDS_Compound(), TopoDS_Compound()
    builder.MakeCompound(comp_a)
    builder.MakeCompound(comp_b)
    # A tilted lip or cheek can span much of a bin's axis-aligned box. Boxes expanded by half the search distance
    # in every local direction must meet if the faces are close enough. Keep the OCCT distance on all remaining faces.
    near_t, targets = {}, {}
    for s, box_s in boxed:
        some = [(f, fb) for f, fb in target_face_boxes if not _apart(fb, box_s, search)]
        for g, box_g in _boxes(s.faces()) if some else ():
            close = [f for f, fb in some if not _apart(fb, box_g, search)]
            if not close:
                continue
            expanded = _tight(g, search / 2)
            for f in close:
                if id(f) not in targets:
                    targets[id(f)] = _tight(f, search / 2)
            touched = [f for f in close if not expanded.IsOut(targets[id(f)])]
            if touched:
                builder.Add(comp_a, g.wrapped)
                near_t.update((id(f), f) for f in touched)
    if not near_t:
        return search
    for f in near_t.values():
        builder.Add(comp_b, f.wrapped)
    ext = BRepExtrema_DistShapeShape(comp_a, comp_b)
    if ext.IsDone() and ext.NbSolution() > 0:
        return min(search, float(ext.Value()))
    best = search
    for a, box_a in boxed:
        near_a = [g for g in target_face_boxes if not _apart(g[1], box_a, best)]
        if not near_a:
            continue
        for f, box_f in _boxes(a.faces()):
            for g, box_g in near_a:
                if not _apart(box_f, box_g, best):
                    best = min(best, f.distance_to(g))
    return best


# Mass properties ---------------------------------------------------------

@dataclass(frozen=True)
class MassProps:
    mass: float = 0.0  # kg
    moment: tuple[float, float, float] = (0.0, 0.0, 0.0)  # kg mm
    inertia_z: float = 0.0  # kg m2 about the drum axis

    def __add__(self, o):
        return MassProps(self.mass + o.mass, tuple(a + b for a, b in zip(self.moment, o.moment)),
                         self.inertia_z + o.inertia_z)

    @property
    def cog(self) -> Vector:
        return Vector(*self.moment) / self.mass


def solid_props(solid: Shape, density: float) -> MassProps:
    key = solid.wrapped.TShape()
    if key not in _LOCAL_PROPS:
        local = Solid(solid.wrapped.Located(TopLoc_Location()))
        _local_props(key, local)
    vol, lc, li = _LOCAL_PROPS[key]
    mass = vol * density * 1e-9
    if solid.wrapped.Location().IsIdentity():
        cx, cy, cz = lc
        izz = li[2, 2] * density * 1e-15
    else:
        m = _trsf_mat34(solid)
        rot, t = m[:, :3], m[:, 3]
        cx, cy, cz = rot @ lc + t
        izz = float((rot @ li @ rot.T)[2, 2]) * density * 1e-15
    return MassProps(mass, (float(cx * mass), float(cy * mass), float(cz * mass)),
                     float(izz + mass * (cx**2 + cy**2) * 1e-6))


def mass_props(solids) -> MassProps:
    return sum((solid_props(s, MATERIALS[s.mat].density) for s in solids), MassProps())


def envelope(sorter: Compound) -> BoundBox:
    """Of the machine alone, without keep-outs and probes."""
    return Compound(list(machine_leaves(sorter))).bounding_box()


def loads(cfg: SorterConfig) -> dict[int, list[MassProps]]:
    """LEGO in every full bin, by level."""
    density = cfg.lego_density_kg_l * 1000
    out = {}
    for level in range(1, cfg.levels + 1):
        base = solid_props(payload(cfg, level), density)
        cx0, cy0, cz0 = base.cog
        z_off = cfg.level_z(level)
        row = []
        for a in bin_centers(cfg, level):
            ca, sa = cos(radians(a)), sin(radians(a))
            cx, cy, cz = cx0 * ca - cy0 * sa, cx0 * sa + cy0 * ca, cz0 + z_off
            row.append(MassProps(base.mass, (cx * base.mass, cy * base.mass, cz * base.mass), base.inertia_z))
        out[level] = row
    return out


# Drive of the drum --------------------------------------------------------------

def loaded_inertia(cfg: SorterConfig) -> float:
    """Of the drum with every bin full, kg m2 about its axis."""
    return mass_props(leaves(sub(build_sorter(cfg, 0.0), "drum"))).inertia_z + sum(p.inertia_z for level in loads(cfg).values() for p in level)


def drum_drive(cfg: SorterConfig, inertia: float, seconds: float = 3.0) -> dict:
    """A move of 180 deg, half accelerating and half braking, with the planetary gearbox. The conservative torque is the share of the
    holding torque that is still there at speed; the other one is what the motor holds with at rest."""
    speed_up = 4 * pi / seconds**2
    # the rotor turns `reduction` times as fast, so it counts with the square of that
    needed = (inertia + cfg.rotor_inertia_kg_m2 * cfg.reduction**2) * speed_up + cfg.friction_nm
    holding = cfg.nema17_holding_nm * cfg.reduction * cfg.gear_efficiency
    return {"torque_needed_nm": round(needed, 3), "torque_running_nm": round(holding * cfg.dynamic_torque_fraction, 2),
            "torque_holding_nm": round(holding, 2), "margin": round(holding * cfg.dynamic_torque_fraction / needed, 2),
            "margin_holding": round(holding / needed, 2), "peak_drum_rpm": round(2 * 180 / seconds / 6, 1),
            "inertia_ratio_at_rotor": round(inertia / cfg.reduction**2 / cfg.rotor_inertia_kg_m2, 1),
            "rim_mm_per_full_step": round(2 * pi * cfg.drum_outer_radius / (200 * cfg.reduction), 2)}


# Local strength and fits, measured on the solids ------------------------------

def min_wall(solid: Shape, step: float = 4.0) -> tuple[float, tuple[float, float, float]]:
    """Thinnest wall of a solid and where it is: from a grid of points on every face, straight in
    along the normal to the first face on the way out. Points within 0.3 mm of an edge are left
    out. A sampled measure: features smaller than `step` are met by the points on their own faces."""
    key = (solid.wrapped.TShape(), step)
    if key not in _MIN_WALL_CACHE:
        local = Solid(solid.wrapped.Located(TopLoc_Location()))
        rays = IntCurvesFace_ShapeIntersector()
        rays.Load(local.wrapped, 1e-6)
        best, spot = float("inf"), np.zeros(3, dtype=np.float64)
        for face in local.faces():
            surf = BRepAdaptor_Surface(face.wrapped)
            u0, u1, v0, v1 = BRepTools.UVBounds_s(face.wrapped)
            vm, um = 0.5 * (v0 + v1), 0.5 * (u0 + u1)
            p_u = [surf.Value(u0 + (u1 - u0) * t, vm) for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
            p_v = [surf.Value(um, v0 + (v1 - v0) * t) for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
            du = sum(a.Distance(b) for a, b in zip(p_u, p_u[1:]))
            dv = sum(a.Distance(b) for a, b in zip(p_v, p_v[1:]))
            if du <= 1e-3:
                du = max(face.bounding_box(optimal=False).size)
            if dv <= 1e-3:
                dv = max(face.bounding_box(optimal=False).size)
            nu = max(3, min(24, ceil(du / step)))
            nv = max(3, min(24, ceil(dv / step)))
            rev = face.wrapped.Orientation() == TopAbs_Orientation.TopAbs_REVERSED
            sl = BRepLProp_SLProps(surf, 1, 1e-6)
            wires = None
            for i in range(nu):
                u = u0 + (u1 - u0) * (i + 0.5) / nu
                for j in range(nv):
                    sl.SetParameters(u, v0 + (v1 - v0) * (j + 0.5) / nv)
                    if not sl.IsNormalDefined():
                        continue
                    p, n = sl.Value(), sl.Normal()
                    d = gp_Dir(n.X(), n.Y(), n.Z()) if rev else gp_Dir(-n.X(), -n.Y(), -n.Z())
                    rays.PerformNearest(gp_Lin(p, d), 1e-3, min(best, 1e4))
                    if not rays.NbPnt() or rays.WParameter(1) >= best:
                        continue
                    pt = (p.X(), p.Y(), p.Z())
                    if face.is_inside(pt):  # slower, so only asked about candidates
                        if wires is None:
                            wires = list(face.wires())
                        if min(w.distance_to(Vertex(*pt)) for w in wires) >= 0.3:
                            best, spot = rays.WParameter(1), np.array(pt, dtype=np.float64)
        _MIN_WALL_CACHE[key] = (round(best, 6), spot)
    thickness, lspot = _MIN_WALL_CACHE[key]
    if solid.wrapped.Location().IsIdentity():
        return thickness, tuple(round(float(v), 1) for v in lspot)
    m = _trsf_mat34(solid)
    wspot = m[:, :3] @ lspot + m[:, 3]
    return thickness, tuple(round(float(v), 1) for v in wspot)


def first_hits(solid: Shape, segments) -> list[float | None]:
    """For straight lines (start, end) that start outside of a solid, how far along each of them the kernel finds its first face, or None if there is none."""
    rays, out = IntCurvesFace_ShapeIntersector(), []
    rays.Load(solid.wrapped, 1e-6)
    for a, b in segments:
        way = Vector(*b) - Vector(*a)
        rays.PerformNearest(gp_Lin(gp_Pnt(*a), gp_Dir(*way)), 0.0, way.length)
        out.append(rays.WParameter(1) if rays.NbPnt() else None)
    return out


# Envelopes that have to be made in one piece ------------------------------------

def _size(solid: Shape) -> tuple[float, float, float]:
    return tuple(round(v, 1) for v in solid.bounding_box().size)


def chute_halves(cfg: SorterConfig, sorter: Compound) -> list[tuple[float, float, float]]:
    """Size of both parts of the chute, square to its own frame, when it is divided at `split_z`."""
    body, z = child(sub(sorter, "chute"), "chute_body"), split_z(cfg)
    return [_size(body & box(0, 400, -200, 200, *span)) for span in ((z, 600), (0, z))]


def plate_parts(cfg: SorterConfig, sorter: Compound, rows: int = 1) -> list[tuple[float, float, float]]:
    """Size of both halves of the feeder plate, when it is cut over a gantry beam, or of its four quarters if it is also cut along the middle: `rows` = 2."""
    plate = child(sub(sorter, "frame"), "feeder_plate")
    y0, y1 = cfg.frame_y
    middle = (y0 + y1) / 2
    return [_size(plate & box(*span, *row, 0, 800)) for span in ((-400, cfg.gantry), (cfg.gantry, 400)) for row in (((y0, y1),) if rows == 1 else ((y0, middle), (middle, y1)))]


def beam_spare(cfg: SorterConfig, beam=BEAM) -> float:
    """What a 1 x 15 beam, flat on the floor of a bin of level 1 and pointing at the axis, leaves free along its length."""
    rays, spots = IntCurvesFace_ShapeIntersector(), []
    rays.Load(bin_solid(cfg, 1).wrapped, 1e-6)
    long, wide, high = beam
    for y in (-wide / 2, wide / 2):
        for z in (cfg.cardboard + 0.1, cfg.cardboard + high):
            free = 0.0
            for way in (-1, 1):
                rays.PerformNearest(gp_Lin(gp_Pnt(110, y, z), gp_Dir(way, 0, 0)), 1e-3, 1e4)
                free += rays.WParameter(1)
            spots.append(free - long)
    return round(min(spots), 2)


def psu_cuts(sorter: Compound) -> int:
    """How many parts of the machine cut into the space of the certified power supply, which has to stay whole."""
    return len(interferences([child(sub(sorter, "keepouts"), "keepout_psu")], list(machine_leaves(sorter))))


# Can a ball pass? ------------------------------------------------------------

def ball_path_discharge(cfg: SorterConfig, diameter: float, step: float = 3.0) -> list[Vector]:
    """Centre of a ball that leaves the barrel at the lowest line, tips over the lip under the camera ring and drops into C3."""
    r, frame = diameter / 2 + PLAY, mini.tube_frame(cfg)

    def inside(z, over):
        return frame.from_local_coords(Vector(over - mini.INNER, 0, z))

    lip = inside(mini.LENGTH, 0)
    over = (inside(mini.LENGTH, 1) - lip).normalized()
    path = [inside(mini.LENGTH - 12, r + 2), lip + over * (r + 1)]
    path += [lip + (over * cos(a) + Vector(1, 0, 0) * sin(a)).normalized() * (r + 1) for a in (radians(9 * k) for k in range(11))]
    path.append(Vector(path[-1].X, path[-1].Y, channel_center(cfg, "C3").Z + 18 + r))
    where = Location((0, 0, cfg.feeder_plate_top)) * mini.place(cfg)
    return [(where * Location(tuple(p))).position for p in _resample(path, step)]


def _point_tri_hits(pts: np.ndarray, verts: np.ndarray, tris: np.ndarray, thresh: float) -> np.ndarray:
    """Boolean mask of length len(pts): True where exact distance to any triangle is <= thresh."""
    out = np.zeros(len(pts), dtype=bool)
    if not len(pts) or not len(tris):
        return out
    a, b, c = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    tmin = np.minimum(np.minimum(a, b), c)
    tmax = np.maximum(np.maximum(a, b), c)
    t2 = thresh * thresh
    chunk = max(1, 400_000 // max(1, len(tris)))
    for start in range(0, len(pts), chunk):
        pblk = pts[start:start + chunk]
        dx = np.maximum(0.0, np.maximum(tmin[None, :, 0] - pblk[:, None, 0], pblk[:, None, 0] - tmax[None, :, 0]))
        dy = np.maximum(0.0, np.maximum(tmin[None, :, 1] - pblk[:, None, 1], pblk[:, None, 1] - tmax[None, :, 1]))
        dz = np.maximum(0.0, np.maximum(tmin[None, :, 2] - pblk[:, None, 2], pblk[:, None, 2] - tmax[None, :, 2]))
        mi, ti = np.nonzero(dx * dx + dy * dy + dz * dz <= t2)
        if not len(mi):
            continue
        p, ta, tb, tc = pblk[mi], a[ti], b[ti], c[ti]
        # Exact closest point on triangle (Ericson, Real-Time Collision Detection §5.1.5)
        ab, ac, ap = tb - ta, tc - ta, p - ta
        d1 = np.einsum("ij,ij->i", ab, ap)
        d2 = np.einsum("ij,ij->i", ac, ap)
        m1 = (d1 <= 0.0) & (d2 <= 0.0)

        bp = p - tb
        d3 = np.einsum("ij,ij->i", ab, bp)
        d4 = np.einsum("ij,ij->i", ac, bp)
        m2 = ~m1 & (d3 >= 0.0) & (d4 <= d3)

        vc = d1 * d4 - d3 * d2
        m3 = ~m1 & ~m2 & (vc <= 0.0) & (d1 >= 0.0) & (d3 <= 0.0)

        cp = p - tc
        d5 = np.einsum("ij,ij->i", ab, cp)
        d6 = np.einsum("ij,ij->i", ac, cp)
        m4 = ~m1 & ~m2 & ~m3 & (d6 >= 0.0) & (d5 <= d6)

        vb = d5 * d2 - d1 * d6
        m5 = ~m1 & ~m2 & ~m3 & ~m4 & (vb <= 0.0) & (d2 >= 0.0) & (d6 <= 0.0)

        va = d3 * d6 - d5 * d4
        m6 = ~m1 & ~m2 & ~m3 & ~m4 & ~m5 & (va <= 0.0) & ((d4 - d3) >= 0.0) & ((d5 - d6) >= 0.0)

        m7 = ~(m1 | m2 | m3 | m4 | m5 | m6)
        closest = np.empty_like(p)
        closest[m1] = ta[m1]
        closest[m2] = tb[m2]
        if m3.any():
            den = d1[m3] - d3[m3]
            v = np.where(np.abs(den) > 1e-18, d1[m3] / np.where(np.abs(den) > 1e-18, den, 1.0), 0.0)
            closest[m3] = ta[m3] + v[:, None] * ab[m3]
        closest[m4] = tc[m4]
        if m5.any():
            den = d2[m5] - d6[m5]
            w = np.where(np.abs(den) > 1e-18, d2[m5] / np.where(np.abs(den) > 1e-18, den, 1.0), 0.0)
            closest[m5] = ta[m5] + w[:, None] * ac[m5]
        if m6.any():
            num = d4[m6] - d3[m6]
            den = num + (d5[m6] - d6[m6])
            w = np.where(np.abs(den) > 1e-18, num / np.where(np.abs(den) > 1e-18, den, 1.0), 0.0)
            closest[m6] = tb[m6] + w[:, None] * (tc[m6] - tb[m6])
        if m7.any():
            s = va[m7] + vb[m7] + vc[m7]
            ok = np.abs(s) > 1e-18
            denom = np.where(ok, 1.0 / np.where(ok, s, 1.0), 0.0)
            v = vb[m7] * denom
            w = vc[m7] * denom
            # For degenerate triangles (s ≈ 0), set closest = p so exact OCCT confirms.
            cand_pt = ta[m7] + v[:, None] * ab[m7] + w[:, None] * ac[m7]
            closest[m7] = np.where(ok[:, None], cand_pt, p[m7])
        d2_tri = np.einsum("ij,ij->i", p - closest, p - closest)
        hit_m = mi[d2_tri <= t2]
        if len(hit_m):
            out[start + hit_m] = True
    return out


def ball_passage(path, diameter: float, solids, reach: float = 30.0) -> tuple[list[tuple], float]:
    """Carry a solid ball along a path. Returns its overlaps with the machine in mm3 and its
    smallest gap, up to `reach`. Uses an exact vectorized point-to-triangle prefilter confirmed by OCCT."""
    r, ball = diameter / 2, Solid.make_sphere(diameter / 2)
    margin = r + reach
    p_arr = np.array([tuple(p) for p in path], dtype=np.float64)
    pbox = (*p_arr.min(axis=0), *p_arr.max(axis=0))
    boxed = [(s, b) for s, b in _boxes(solids) if not _apart(pbox, b, margin)]
    if not boxed:
        return [], reach
    if not EXACT_OCCT:
        thresh = r + MESH_LIN + 0.01
        max_step = max(((b - a).length for a, b in zip(path, path[1:])), default=0.0)
        b_arr = np.asarray([b for _, b in boxed], dtype=np.float64)
        near_mask = (
            (p_arr[:, None, 0] >= b_arr[None, :, 0] - thresh) & (p_arr[:, None, 0] <= b_arr[None, :, 3] + thresh)
            & (p_arr[:, None, 1] >= b_arr[None, :, 1] - thresh) & (p_arr[:, None, 1] <= b_arr[None, :, 4] + thresh)
            & (p_arr[:, None, 2] >= b_arr[None, :, 2] - thresh) & (p_arr[:, None, 2] <= b_arr[None, :, 5] + thresh)
        )
        active = np.nonzero(near_mask.any(axis=0))[0]
        if len(active):
            _warm_meshes([boxed[j][0] for j in active])
        hits = []
        face_boxes: dict = {}
        for j in active.tolist():
            solid, solid_box = boxed[j]
            p_idx = np.nonzero(near_mask[:, j])[0]
            verts, tris, _ = _BASE_MESH[solid.wrapped.TShape()]
            if not len(tris):
                cand = p_idx.tolist()
            else:
                wverts = verts.astype(np.float64)
                if not solid.wrapped.Location().IsIdentity():
                    mat = _trsf_mat34(solid)
                    wverts = wverts @ mat[:, :3].T + mat[:, 3]
                cand_set = set(p_idx[_point_tri_hits(p_arr[p_idx], wverts, tris, thresh)].tolist())
                if max_step < r - 0.1:
                    if 0 in p_idx and 0 not in cand_set and not _apart((*path[0], *path[0]), solid_box, 0):
                        cand_set.add(0)
                else:
                    for i in p_idx.tolist():
                        if i not in cand_set and not _apart((*path[i], *path[i]), solid_box, 0):
                            cand_set.add(i)
                cand = sorted(cand_set)
            for i in cand:
                if id(solid) not in face_boxes:
                    face_boxes[id(solid)] = _boxes(solid.faces())
                p = path[i]
                centre, where = Vertex(*p), (*p, *p)
                near_d = [f.distance_to(centre) for f, fb in face_boxes[id(solid)] if not _apart(where, fb, r)]
                if near_d:
                    away = min(near_d) - r
                elif (i == 0 or max_step >= r - 0.1) and not _apart(where, solid_box, 0) and any(s.is_inside(p) for s in solid.solids()):
                    away = -r
                else:
                    continue
                if away <= 1e-6:
                    volume = common_volume(solid, ball.moved(Location(p)))
                    if volume > 1e-3:
                        hits.append((f"ball_{i}", solid.label, volume))
        return hits, 0.0
    face_boxes = {id(s): _boxes(s.faces()) for s, _ in boxed}
    hits, gap = [], reach
    for i, p in enumerate(path):
        centre, where = Vertex(*p), (*p, *p)
        for solid, solid_box in boxed:
            if _apart(where, solid_box, r + gap):
                continue
            near_d = [f.distance_to(centre) for f, fb in face_boxes[id(solid)] if not _apart(where, fb, r + gap)]
            if near_d:
                away = min(near_d) - r
            elif i == 0 and not _apart(where, solid_box, 0) and any(s.is_inside(p) for s in solid.solids()):
                away = -r
            else:
                continue
            gap = min(gap, away)
            if away <= 1e-6:
                volume = common_volume(solid, ball.moved(Location(p)))
                if volume > 1e-3:
                    hits.append((f"ball_{i}", solid.label, volume))
    return hits, gap


# Drive of the helix -----------------------------------------------------------

def litres_to_the_lip(cfg: SorterConfig) -> float:
    """What lies still in the barrel before the first piece slides out over the lip, the volume of the flight not taken off."""
    r, a, n, total = mini.INNER, radians(cfg.helical_tilt), 400, 0.0
    for i in range(n):
        z = mini.LENGTH * (i + 0.5) / n
        half = acos(max(-1.0, min(1.0, 1 - (mini.LENGTH - z) * tan(a) / r)))  # of the segment under the level
        total += r * r * (half - sin(half) * cos(half)) * mini.LENGTH / n
    return round(total / 1e6, 2)


def gear_drive(cfg: SorterConfig) -> dict:
    """Can the pinion turn the loaded barrel, and does the barrel stay on its rollers?

    LEGO rides up the wall to its angle of repose in motion, so its weight acts off centre. The pinion supplies that moment, plus the
    drag of the three bearings. It sits on the lowest line, so the teeth push the barrel up with the tangent of their pressure angle
    and sideways with their pull; only weight holds it down, and the empty barrel is the worse case."""
    tilt, contact, r = radians(cfg.helical_tilt), radians(mini.CONTACT), mini.MODULE * mini.TEETH / 2000
    own = solid_props(mini.barrel(), MATERIALS["print_wall"].density)
    lego_kg, bore, length = cfg.helical_litres * cfg.lego_density_kg_l, mini.INNER / 1000, mini.LENGTH / 1000
    lo, hi, area = 0.0, pi, cfg.helical_litres / 1000 / length  # the load fills a segment of the bore
    for _ in range(50):
        half = (lo + hi) / 2
        lo, hi = (half, hi) if bore**2 * (half - sin(half) * cos(half)) < area else (lo, half)
    centroid = 2 * bore * sin(half)**3 / (3 * (half - sin(half) * cos(half)))
    track, lego_z = sum(mini.TRACK_Z) / 2, 0.4 * mini.LENGTH  # assumed centre of the load along the barrel

    def case(load):
        weight = (load + own.mass) * G * cos(tilt)
        front = (load * lego_z + own.mass * own.cog.Z) * G * cos(tilt) / track  # on both rollers, over the rear bearing
        drag = 0.02 * (weight / cos(contact) + (load + own.mass) * G * sin(tilt)) * mini.TRACK / 1000
        pull = (load * G * cos(tilt) * centroid * sin(radians(cfg.repose_moving_deg)) + drag) / r
        up, side = pull * tan(mini.PRESSURE), pull
        least = ((front - up) / cos(contact) - side / sin(contact)) / 2  # on the roller that the pull unloads
        return pull, front, least

    (pull, front, least), empty = case(lego_kg), case(0.0)
    motor = pull * mini.MODULE * mini.PINION / 2000 / 0.9
    margin = cfg.nema17_holding_nm * cfg.dynamic_torque_fraction / motor
    return {"barrel_kg": round(own.mass, 2), "lego_kg": round(lego_kg, 2), "litres_to_the_lip": litres_to_the_lip(cfg),
            "gear_ratio": mini.TEETH / mini.PINION, "tooth_force_n": round(pull, 1),
            "weight_on_front_rollers_n": round(front, 1), "least_roller_load_n": round(min(least, empty[2]), 1),
            "nema17_torque_needed_nm": round(motor, 3), "nema17_margin": round(margin, 2)}


# Report ------------------------------------------------------------------

def tipping(cfg: SorterConfig, props: MassProps, push_height: float) -> dict:
    """Distance from the centre of gravity to the nearest edge of the polygon between the feet, one under the middle of every post, and the horizontal
    push at that height that would start to tip the machine. Negative if the centre lies outside."""
    c, feet = props.cog, [start[:2] for name, start, _, _ in cfg.bars if name == "post"]
    mx, my = (sum(v) / len(feet) for v in zip(*feet))
    feet.sort(key=lambda p: atan2(p[1] - my, p[0] - mx))  # counter-clockwise, so that the inside is on the left of every edge
    margin = min(((bx - ax) * (c.Y - ay) - (by - ay) * (c.X - ax)) / hypot(bx - ax, by - ay) for (ax, ay), (bx, by) in zip(feet, feet[1:] + feet[:1]))
    return {"cog_mm": [round(v, 1) for v in c], "edge_margin_mm": round(margin, 1), "tipping_push_n": round(props.mass * G * margin / push_height, 1)}


def report(name: str, cfg: SorterConfig | None = None) -> dict:
    cfg = cfg or PRESETS[name]
    sorter = build_sorter(cfg, 0.0)
    parts, drum = list(machine_leaves(sorter)), mass_props(leaves(sub(sorter, "drum")))
    size, machine = envelope(sorter).size, mass_props(parts)
    lego = sum((p for level in loads(cfg).values() for p in level), MassProps())
    inertia, weight = (drum + lego).inertia_z, (drum + lego).mass * G
    c3 = cfg.feeder_plate_top + cfg.c3_drop
    motor = child(sub(sorter, "shaft_and_drive"), "nema17_pg5").bounding_box().max.Z
    return {
        "variant": name, "bins": cfg.bin_count, "solids": len(parts), "zones": sum(1 for _ in leaves(sorter)) - len(parts),
        "envelope_mm": [round(size.X, 1), round(size.Y, 1), round(envelope(sorter).max.Z, 1)],  # the height counts from the desk
        "feeder_plate_height_mm": cfg.feeder_plate_top, "loading_height_mm": round(cfg.feeder_plate_top + mini.lip(cfg).Z, 1),
        "c3_lamp_top_mm": c3 + LAMP[1], "drive_under_c3_mm": round(c3 - motor, 1),
        "chute_halves_mm": chute_halves(cfg, sorter), "barrel_mm": _size(mini.barrel()), "feeder_plate_halves_mm": plate_parts(cfg, sorter), "feeder_plate_quarters_mm": plate_parts(cfg, sorter, 2),
        "mass_modelled_kg": round(machine.mass, 2), "drum_kg": round(drum.mass, 2), "drum_loaded_kg": round((drum + lego).mass, 2),
        "bin_litres": {level: round(payload(cfg, level).volume / 1e6, 2) for level in range(1, cfg.levels + 1)},
        "bin_flat_litres": {level: round(flat_litres(cfg, level), 2) for level in range(1, cfg.levels + 1)},
        "bearing_load_n": round(weight, 1), "bearing_margin": round(cfg.bearing_static_n / 2 / weight, 1),
        "inertia_empty_kg_m2": round(drum.inertia_z, 4), "inertia_loaded_kg_m2": round(inertia, 4), "drum_drive_180deg_3s": drum_drive(cfg, inertia),
        "beam_1x15_spare_mm": beam_spare(cfg), "helical_drive": gear_drive(cfg),
        "travel_deg": {n: round(travel(cfg, n, tuple(mini.lip(cfg))[:2] if n == "C3" else None)) for n in ("C3", "C4")},
        "tipping": tipping(cfg, machine, cfg.feeder_plate_top), "psu_cuts": psu_cuts(sorter),
    }
