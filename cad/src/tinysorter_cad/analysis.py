"""Engineering numbers measured on the solids themselves."""

from copy import copy
from dataclasses import dataclass
from math import acos, ceil, cos, pi, radians, sin, tan

import numpy as np
from build123d import Axis, BoundBox, Compound, GeomType, Location, Plane, Shape, Solid, Vector, Vertex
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
from .assembly import build_sorter, sub
from .bins import bin_centers, bin_solid, payload
from .channels import LAMP, channel_center, travel
from .chute import flap_ends
from .core import MATERIALS, is_module, leaves, pieces
from .export import laser_sheets
from .feeder import tilted_frame
from .params import PRESETS, SorterConfig

G = 9.81
BED, PRINTER = (400.0, 300.0), 220.0  # of the laser, and side and height of what the printer takes
EXACT_OCCT = False  # set True via pytest --exact to run pure OCCT B-rep intersection checks
MESH_LIN, MESH_ANG = 0.05, 0.25
_UNBUILT = object()
_BASE_MESH: dict = {}  # TopoDS_TShape -> (verts_f32, tris_u32, Manifold | None | _UNBUILT)
_LOCAL_PROPS: dict = {}  # TopoDS_TShape -> (volume, cog_np3, inertia_np3x3)
_UNSUPPORTED_CACHE: dict = {}  # (TShape, local_up_key, above) -> list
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
    if not pairs:
        return []
    return _overlaps(first_b, second_b, pairs, tolerance)


def _overlaps(first_b, second_b, pairs, tolerance: float) -> list[tuple[str, str, float]]:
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
            found.append((a.label, b.label, volume))
    return found


def self_interferences(parts, tolerance: float = 1e-3) -> list[tuple[str, str, float]]:
    """Overlaps among the solids of one set."""
    boxed = _boxes(parts)
    pairs = _candidate_pairs([b for _, b in boxed], (), self_mode=True)
    return _overlaps(boxed, boxed, pairs, tolerance) if pairs else []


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
        still = [m for j in fixed if (m := self.mf_cache[id(self.boxed[j][0])]) is not None]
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


def clearance(first, second, search: float = 40.0) -> float:
    """Smallest distance between two sets of solids, up to `search` mm. Exact, and taken between
    single faces whose boxes are close enough to matter, which is much faster than between whole
    panels. A solid buried inside another would go unnoticed: `interferences` is there for that."""
    faces, second, best = {}, _boxes(second), search

    def near(solid, other_box):
        if id(solid) not in faces:
            faces[id(solid)] = _boxes(solid.faces())
        return [f for f in faces[id(solid)] if not _apart(f[1], other_box, best)]

    for a, box_a in _boxes(first):
        for b, box_b in second:
            if _apart(box_a, box_b, best):
                continue
            others = near(b, box_a)
            for f, box_f in near(a, box_b):
                for g, box_g in others:
                    if not _apart(box_f, box_g, best):
                        best = min(best, f.distance_to(g))
    return best


def clearance_to_faces(solids, target_face_boxes, search: float = 40.0) -> float:
    """Exact smallest distance from `solids` to a prefiltered list of `(face, box)` pairs, up to `search` mm. Taken between the faces
    whose boxes are that close, so, as with `clearance`, only `interferences` notices a face that is buried in a solid."""
    boxed = _boxes(solids)
    if not boxed or not target_face_boxes:
        return search
    builder = BRep_Builder()
    comp_a, comp_b = TopoDS_Compound(), TopoDS_Compound()
    builder.MakeCompound(comp_a)
    builder.MakeCompound(comp_b)
    near_t = {}
    for s, box_s in boxed:
        some = [(f, fb) for f, fb in target_face_boxes if not _apart(fb, box_s, search)]
        for g, box_g in _boxes(s.faces()) if some else ():
            touched = [f for f, fb in some if not _apart(fb, box_g, search)]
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


def mass_props(node: Compound) -> MassProps:
    return sum((solid_props(s, MATERIALS[s.mat].density) for s in leaves(node)), MassProps())


def envelope(sorter: Compound) -> BoundBox:
    return sorter.bounding_box()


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
    return mass_props(sub(build_sorter(cfg, 0.0), "drum")).inertia_z + sum(p.inertia_z for level in loads(cfg).values() for p in level)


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


# Which way is up on the print bed, as a vector in the machine with the drum at 0 deg and the flaps closed. What belongs to the
# barrel is tilted with it: see `print_up`
PRINT_ORIENTATION: dict[str, tuple[float, float, float]] = {
    "bottom_journal": (0, 0, -1), "top_journal": (0, 0, 1), "shelf_hub": (0, 0, -1),
    "shelf_clamp_ring": (0, 0, 1), "bin_clip": (0, 0, -1), "hood_visor": (0, 0, -1), "switch_guard": (1, 0, 0), "buck_clip": (-1, 0, 0),
    "bottom_bearing_housing": (0, 0, 1), "top_bearing_housing": (0, 0, 1),
    "chute_top": (-1, 0, 0), "chute_lower": (-1, 0, 0), "servo_standoff": (0, 1, 0),
    **{f"{kind}_{level}": (0, 1, 0) for kind in ("sill", "flap_panel") for level in (1, 2)},
    "helical_barrel": (0, 0, 1), "drive_pinion": (0, 0, -1),
}
TILTED = ("helical_barrel", "drive_pinion")  # given along the axis of the barrel
OF_THE_CHUTE = ("chute_", "sill_", "flap_panel_", "servo_standoff", "hood_visor")  # and in the frame of the chute
STEEPEST = -0.71  # 45 deg, with a little room for rounding; 1 deg more on the facets of curved faces
BRIDGED_BORE = 4.0  # radius of a level hole that any printer closes without support


def unsupported(solid: Shape, up, above: float = 0.8) -> list[tuple[str, float, tuple]]:
    """Faces that would need support when `up` is up on the print bed: kind, mm2 and place of all that
    face down by more than 45 deg, start more than `above` mm over the bed and measure over 10 mm2.
    Flat and vertical cylindrical faces are handled analytically; curved faces are checked with vectorized numpy."""
    up_w = np.asarray(tuple(Vector(*up).normalized()), dtype=np.float64)
    if solid.wrapped.Location().IsIdentity():
        local_up, rot, trans = up_w, None, None
    else:
        m = _trsf_mat34(solid)
        rot, trans = m[:, :3], m[:, 3]
        local_up = rot.T @ up_w
    key = (solid.wrapped.TShape(), tuple(round(float(v), 5) for v in local_up), round(above, 4))
    if key not in _UNSUPPORTED_CACHE:
        local = Solid(solid.wrapped.Located(TopLoc_Location()))
        if key[0] in _BASE_MESH:  # not a loose box: that of a helix reaches below what is left of it
            verts = _BASE_MESH[key[0]][0].astype(np.float64)
            floor = float((verts @ local_up).min()) + above
        else:
            vs, _ = local.tessellate(0.1, 0.1)
            verts = np.array([tuple(v) for v in vs], dtype=np.float64)
            floor = float((verts @ local_up).min()) + above
        found, curved = [], []
        for face in local.faces():
            gt = face.geom_type
            if gt == GeomType.CYLINDER:
                if face.radius <= BRIDGED_BORE:
                    continue
                ax = BRepAdaptor_Surface(face.wrapped).Cylinder().Axis().Direction()
                if abs(ax.X() * local_up[0] + ax.Y() * local_up[1] + ax.Z() * local_up[2]) > 0.999:
                    continue
            if gt == GeomType.CONE:
                ax = BRepAdaptor_Surface(face.wrapped).Cone().Axis().Direction()
                if abs(ax.X() * local_up[0] + ax.Y() * local_up[1] + ax.Z() * local_up[2]) > 0.999:
                    n = np.asarray(tuple(face.normal_at(face.position_at(0.5, 0.5))), dtype=np.float64)
                    if float(n @ local_up) >= -0.72:
                        continue
            if gt == GeomType.PLANE:
                n = np.asarray(tuple(face.normal_at()), dtype=np.float64)
                if float(n @ local_up) >= STEEPEST:
                    continue
                fv = np.array([tuple(v) for v in face.vertices()], dtype=np.float64)
                fh = fv @ local_up
                if float(fh.max()) <= floor:
                    continue
                if float(fh.min()) > floor:
                    area = face.area
                    if area > 10:
                        found.append((gt.name.lower(), round(area, 1), np.asarray(tuple(face.center()), dtype=np.float64)))
                    continue
            curved.append((face, gt))
        if curved and not any(gt == GeomType.PLANE for _, gt in curved) and key[0] in _BASE_MESH:
            verts, tris, _ = _BASE_MESH[key[0]]
            if len(tris):
                pts = verts.astype(np.float64)
                tri = pts[tris]
                cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
                lengths = np.linalg.norm(cross, axis=1)
                heights = tri.mean(axis=1) @ local_up
                mask = (lengths > 1e-9) & ((cross @ local_up) < -0.718 * lengths) & (heights > floor)
                if float(lengths[mask].sum() / 2.0) <= 8.0:
                    curved = []
        if curved:
            BRepMesh_IncrementalMesh(local.wrapped, 0.05, False, 0.10, True)
            for face, gt in curved:
                pts, idx = _face_mesh_np(face)
                if not len(idx):
                    continue
                tri = pts[idx]
                cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
                lengths = np.linalg.norm(cross, axis=1)
                limit = STEEPEST if gt == GeomType.PLANE else -0.72
                heights = (tri.mean(axis=1)) @ local_up
                mask = (lengths > 1e-9) & ((cross @ local_up) < limit * lengths) & (heights > floor)
                area = float(lengths[mask].sum() / 2.0)
                if area > 10:
                    found.append((gt.name.lower(), round(area, 1), np.asarray(tuple(face.center()), dtype=np.float64)))
        _UNSUPPORTED_CACHE[key] = found
    result = _UNSUPPORTED_CACHE[key]
    if rot is None:
        return [(kind, area, tuple(round(float(v), 1) for v in c)) for kind, area, c in result]
    return [(kind, area, tuple(round(float(v), 1) for v in (rot @ c + trans))) for kind, area, c in result]


def print_up(cfg: SorterConfig, solid: Shape) -> Vector:
    up = Vector(*PRINT_ORIENTATION[solid.kind])
    if solid.kind in TILTED:
        return tilted_frame(cfg).z_dir * up.Z
    return up.rotate(Axis.Z, cfg.chute_angle) if solid.kind.startswith(OF_THE_CHUTE) else up


def printed(cfg: SorterConfig, sorter: Compound) -> list[Shape]:
    """Every part to print; the V2 channels are not ours. `sorter` has to stand with its drum at 0 deg and its flaps closed."""
    return [s for s in leaves(sorter) if s.mat.startswith("print")]


def print_size(solid: Shape, up: Vector) -> tuple[float, float, float]:
    """Width, depth and height on the print bed, with the sides of the solid's own frame along those of the bed."""
    to_own = solid.location.inverse() * Location((0, 0, 0))
    own_up = Vector(*(to_own * Location(tuple(up))).position) - Vector(*to_own.position)
    here = solid.located(Location()).moved(Plane(origin=(0, 0, 0), z_dir=own_up).location.inverse())
    return tuple(round(v, 1) for v in here.bounding_box().size)


def beam_spare(cfg: SorterConfig, beam=(119.0, 8.0, 7.0)) -> float:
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
    """How many parts of the machine cut into the certified power supply, which has to stay whole."""
    supply = [p.solids for p in pieces(sorter) if p.kind == "power_supply"]
    if len(supply) != 1:
        raise ValueError(f"{len(supply)} power supplies")
    others = [s for p in pieces(sorter) if p.kind != "power_supply" for s in p.solids]
    return len(interferences(supply[0], others))


# Can a ball pass? ------------------------------------------------------------

PLAY = 0.1  # the ball is carried this far off every surface it rolls on


def _resample(points, step: float) -> list[Vector]:
    """Points along a polyline, no more than `step` apart."""
    out = [points[0]]
    for a, b in zip(points, points[1:]):
        n = max(1, ceil((b - a).length / step))
        out += [a + (b - a) * (i / n) for i in range(1, n + 1)]
    return out


def ball_path(cfg: SorterConfig, level: int, diameter: float, step: float = 4.0) -> list[Vector]:
    """Centre of a ball, in the machine, that falls down the middle of what the closed flaps leave free, rolls down the ramp of a level, open flap and
    lip in one line, tips over the lip and drops to the floor of its bin."""
    r, a, last = diameter / 2 + PLAY, radians(cfg.ramp_deg), level == cfg.levels
    near = cfg.chute_near + cfg.chute_wall
    lines = [min((near + cfg.hinge(1)[0] - cfg.flap_barrel) / 2, cfg.chute_far - r)]
    if last:  # past the closed flap of the middle level into the narrow end
        left = near if cfg.levels == 2 else cfg.hinge(level - 1)[0] + cfg.flap_barrel
        lines.append((left + cfg.chute_far) / 2)
    x_tip, z_tip = cfg.lip(level)
    rise = 0.0 if last else 1.0  # of the sliding face of a flap over the line of the lip
    tip, normal = Vector(x_tip, 0, z_tip + rise), Vector(-sin(a), 0, cos(a))
    edge = tip + normal * r

    def on_ramp(x):
        return edge.Z + (x - edge.X) * tan(a)

    path = [Vector(lines[0], 0, cfg.feeder_plate_top + r)]
    if len(lines) > 1:
        narrow = cfg.hinge(1)[1] - 40 if cfg.levels == 2 else cfg.hinge(level - 1)[1] + 100
        path += [Vector(lines[0], 0, narrow), Vector(lines[1], 0, narrow - 20)]
    elif level > 1:  # between the end of the closed flap of level 1 and the nose of the sill beside it
        low = flap_ends(cfg, 1)[0]
        path += [Vector(lines[0] + d, 0, low - 7 * d) for d in (0, 1.5, 3)]
    path += [Vector(path[-1].X, 0, on_ramp(path[-1].X)), edge]
    path += [tip + Vector(-r * sin(b), 0, r * cos(b)) for b in (a + (pi / 2 - a) * k / 12 for k in range(1, 13))]
    path.append(Vector(path[-1].X, 0, cfg.level_z(level) + cfg.cardboard + r))
    return _resample([Vector(*cfg.from_chute(p.X, p.Y), p.Z) for p in path], step)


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
            "gear_ratio": mini.TEETH / mini.PINION, "contact_ratio": round(mini.contact_ratio(), 2), "tooth_force_n": round(pull, 1),
            "weight_on_front_rollers_n": round(front, 1), "least_roller_load_n": round(min(least, empty[2]), 1),
            "nema17_torque_needed_nm": round(motor, 3), "nema17_margin": round(margin, 2)}


# Report ------------------------------------------------------------------

def tipping(cfg: SorterConfig, props: MassProps, push_height: float) -> dict:
    """Distance from the centre of gravity to the nearest edge of the rectangle between the feet, and the horizontal push at that height
    that would start to tip the machine."""
    c, (x0, x1) = props.cog, cfg.frame_x
    margin = min(c.X - x0 - 35, x1 - 35 - c.X, cfg.frame_half - abs(c.Y))
    return {"cog_mm": [round(v, 1) for v in c], "edge_margin_mm": round(margin, 1), "tipping_push_n": round(props.mass * G * margin / push_height, 1)}


def report(name: str, cfg: SorterConfig | None = None) -> dict:
    cfg = cfg or PRESETS[name]
    sorter = build_sorter(cfg, 0.0)
    box_, drum, machine = envelope(sorter), mass_props(sub(sorter, "drum")), mass_props(sorter)
    lego = sum((p for level in loads(cfg).values() for p in level), MassProps())
    inertia = (drum + lego).inertia_z
    parts, kinds = list(leaves(sorter)), list(pieces(sorter))
    prints = printed(cfg, sorter)
    sizes = {s.label: print_size(s, print_up(cfg, s)) for s in prints}
    sheets = {n: tuple(round(v, 1) for v in tuple(Compound(children=list(f)).bounding_box().size)[:2]) for n, (f, _) in laser_sheets(cfg).items()}
    c3 = cfg.feeder_plate_top + cfg.c3_drop
    motor = max(s.bounding_box().max.Z for s in parts if s.label == "nema17_pg5_motor")
    weight = (drum + lego).mass * G
    return {
        "variant": name, "bins": cfg.bin_count,
        "envelope_mm": [round(v, 1) for v in box_.size], "bounding_volume_l": round(box_.size.X * box_.size.Y * box_.size.Z / 1e6, 1),
        "frame_mm": [round(cfg.frame_x[1] - cfg.frame_x[0], 1), 2 * cfg.frame_y],
        "feeder_plate_height_mm": cfg.feeder_plate_top, "loading_height_mm": round(cfg.feeder_plate_top + mini.lip(cfg).Z, 1),
        "c3_lamp_top_mm": c3 + LAMP[1], "drive_under_c3_mm": round(c3 - motor, 1),
        "solids": len(parts), "pieces": len(kinds), "fasteners": sum(s.kind.startswith(("m3_", "m5_", "m8_", "t_slot")) for s in parts),
        "modules": sum(is_module(n) for n in _nodes(sorter)), "printed_parts": len(prints),
        "printed_kg": round(sum(solid_props(s, MATERIALS[s.mat].density).mass for s in prints), 2),
        "largest_print_mm": max(sizes.items(), key=lambda kv: max(kv[1])), "prints_fit": all(max(v) <= PRINTER for v in sizes.values()),
        "overhang_mm2": round(sum(f[1] for s in prints for f in unsupported(s, print_up(cfg, s))), 1),
        "dxf_files": len(sheets), "sheets_mm": sheets, "sheets_fit": all(max(v) <= BED[0] and min(v) <= BED[1] for v in sheets.values()),
        "mass_empty_kg": round(machine.mass, 2), "drum_kg": round(drum.mass, 2), "drum_loaded_kg": round((drum + lego).mass, 2),
        "bin_litres": {level: round(payload(cfg, level).volume / 1e6, 2) for level in range(1, cfg.levels + 1)},
        "bearing_load_n": round(weight, 1), "bearing_margin": round(cfg.bearing_static_n / 2 / weight, 1),
        "inertia_empty_kg_m2": round(drum.inertia_z, 4), "inertia_loaded_kg_m2": round(inertia, 4), "drum_drive_180deg_3s": drum_drive(cfg, inertia),
        "beam_1x15_spare_mm": beam_spare(cfg), "helical_drive": gear_drive(cfg),
        "travel_deg": {n: round(travel(cfg, n, tuple(mini.lip(cfg))[:2] if n == "C3" else None)) for n in ("C3", "C4")},
        "tipping": tipping(cfg, machine, cfg.feeder_plate_top), "psu_cuts": psu_cuts(sorter),
    }


def _nodes(node: Shape):
    yield node
    for c in node.children:
        yield from _nodes(c)
