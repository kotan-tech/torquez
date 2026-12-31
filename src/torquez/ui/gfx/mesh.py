"""Triangle meshes built from numbers: lathed, extruded, swept and lofted solids, involute gears,
springs, bolts.

A mesh is an ``(n, 6)`` float32 array of triangle corners (position, normal), three rows per
triangle, ready for the renderer.  Lengths are millimetres."""
from __future__ import annotations

import math
from typing import Iterable, Sequence

import numpy as np

Array = np.ndarray
TAU = 2.0 * math.pi


# ------------------------------------------------------------------ matrices
def T(x: float = 0.0, y: float = 0.0, z: float = 0.0) -> Array:
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def S(x: float, y: float | None = None, z: float | None = None) -> Array:
    return np.diag([x, x if y is None else y, x if z is None else z, 1.0])


def R(axis: str | Sequence[float], deg: float) -> Array:
    """Rotation about 'x', 'y', 'z' or an arbitrary axis, degrees, right-handed."""
    if isinstance(axis, str):
        axis = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis]
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    x, y, z = a
    m = np.eye(4)
    m[:3, :3] = [[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                 [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                 [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]]
    return m


def frame(origin: Sequence[float], zaxis: Sequence[float], xhint: Sequence[float] = (1, 0, 0)) -> Array:
    """Local z along ``zaxis``, local x as close as possible to ``xhint``."""
    z = np.asarray(zaxis, float)
    z = z / (np.linalg.norm(z) or 1.0)
    x = np.asarray(xhint, float)
    x = x - z * x.dot(z)
    if np.linalg.norm(x) < 1e-6:
        x = np.array((0.0, 1.0, 0.0)) if abs(z[1]) < 0.9 else np.array((1.0, 0.0, 0.0))
        x = x - z * x.dot(z)
    x = x / np.linalg.norm(x)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(z, x), z, origin
    return m


def xform(m: Array, a: Array) -> Array:
    out = np.empty_like(m)
    out[:, :3] = m[:, :3] @ a[:3, :3].T + a[:3, 3]
    nm = np.linalg.inv(a[:3, :3])
    n = m[:, 3:] @ nm
    out[:, 3:] = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    if np.linalg.det(a[:3, :3]) < 0:
        out = out.reshape(-1, 3, 6)[:, ::-1].reshape(-1, 6)
    return out.astype(np.float32)


def merge(parts: Iterable[Array]) -> Array:
    parts = [p for p in parts if len(p)]
    return np.concatenate(parts).astype(np.float32) if parts else np.zeros((0, 6), np.float32)


def mirrored(m: Array, axis: str = "y") -> Array:
    return xform(m, S(*[(-1.0 if a == axis else 1.0) for a in "xyz"]))


def ring_copies(m: Array, n: int, axis: str = "z", start: float = 0.0) -> Array:
    return merge(xform(m, R(axis, start + 360.0 * k / n)) for k in range(n))


# ------------------------------------------------------------------ grids
def _emit(p: Array, n: Array, quads: Array) -> Array:
    """Corner array from vertex positions/normals and quads (a, b, c, d) counter-clockwise."""
    tri = np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
    idx = tri.reshape(-1)
    out = np.concatenate([p[idx], n[idx]], axis=1)
    t = out.reshape(-1, 3, 6)
    area = np.linalg.norm(np.cross(t[:, 1, :3] - t[:, 0, :3], t[:, 2, :3] - t[:, 0, :3]), axis=1)
    return t[area > 1e-9].reshape(-1, 6).astype(np.float32)


def grid(p: Array, wrap_u: bool = False, wrap_v: bool = False, flip: bool = False) -> Array:
    """Smooth surface through ``p[i, j]``; normals from central differences (di × dj outward)."""
    nu, nv = p.shape[:2]
    du = np.empty_like(p)
    dv = np.empty_like(p)
    if wrap_u:
        du[:] = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    else:
        du[1:-1] = p[2:] - p[:-2]
        du[0], du[-1] = p[1] - p[0], p[-1] - p[-2]
    if wrap_v:
        dv[:] = np.roll(p, -1, 1) - np.roll(p, 1, 1)
    else:
        dv[:, 1:-1] = p[:, 2:] - p[:, :-2]
        dv[:, 0], dv[:, -1] = p[:, 1] - p[:, 0], p[:, -1] - p[:, -2]
    n = np.cross(du, dv)
    ln = np.linalg.norm(n, axis=2, keepdims=True)
    n = n / np.maximum(ln, 1e-9)
    if flip:
        n = -n
    i = np.arange(nu if wrap_u else nu - 1)
    j = np.arange(nv if wrap_v else nv - 1)
    ii, jj = np.meshgrid(i, j, indexing="ij")
    i2, j2 = (ii + 1) % nu, (jj + 1) % nv
    a, b, c, d = ii * nv + jj, i2 * nv + jj, i2 * nv + j2, ii * nv + j2
    q = np.stack([a, b, c, d] if not flip else [a, d, c, b], -1).reshape(-1, 4)
    return _emit(p.reshape(-1, 3), n.reshape(-1, 3), q)


def flat(tris: Array) -> Array:
    """Flat-shaded triangles from an (m, 3, 3) position array."""
    tris = np.asarray(tris, float)
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    ln = np.linalg.norm(n, axis=1)
    keep = ln > 1e-9
    tris, n = tris[keep], n[keep] / ln[keep, None]
    return np.concatenate([tris, np.repeat(n[:, None], 3, 1)], 2).reshape(-1, 6).astype(np.float32)


# ------------------------------------------------------------------ lathe
def lathe(profile: Sequence[tuple[float, float]], seg: int = 48, crease: float = 28.0, closed: bool = False,
          arc: float = 360.0, start: float = 0.0) -> Array:
    """Revolve (r, z) points around z.  Walk the outline so that the material is on the left when z points
    up and r points right (outer wall upwards).  Corners sharper than ``crease`` degrees stay sharp."""
    pts = np.asarray(profile, float)
    if closed:
        pts = np.vstack([pts, pts[:1]])
    d = np.diff(pts, axis=0)
    ln = np.linalg.norm(d, axis=1)
    keep = ln > 1e-9
    pts = np.vstack([pts[:-1][keep], pts[-1:]])
    d = np.diff(pts, axis=0)
    d = d / np.linalg.norm(d, axis=1, keepdims=True)
    nrm = np.stack([d[:, 1], -d[:, 0]], 1)
    k = len(nrm)
    n0, n1 = nrm.copy(), nrm.copy()
    cc = math.cos(math.radians(crease))
    for i in range(k if closed else k - 1):
        j = (i + 1) % k
        if float(nrm[i] @ nrm[j]) > cc:
            m = nrm[i] + nrm[j]
            m = m / np.linalg.norm(m)
            n1[i] = n0[j] = m
    full = arc >= 359.999
    na = seg + 1
    ang = np.radians(start + np.linspace(0, arc, na))
    if full:
        ang[-1] = ang[0]
    c, s = np.cos(ang), np.sin(ang)

    def ringp(rz: Array) -> Array:
        return np.stack([rz[:, None, 0] * c, rz[:, None, 0] * s, np.repeat(rz[:, None, 1], na, 1)], -1)
    pa, pb = ringp(pts[:-1]), ringp(pts[1:])
    qa, qb = ringp(n0), ringp(n1)
    corners = [np.concatenate([x[:, sl], y[:, sl]], -1) for x, y, sl in
               ((pa, qa, slice(0, -1)), (pa, qa, slice(1, None)), (pb, qb, slice(1, None)), (pb, qb, slice(0, -1)))]
    a, b, cc_, dd = (q.reshape(-1, 6) for q in corners)
    out = np.stack([a, b, cc_, a, cc_, dd], 1)
    area = np.linalg.norm(np.cross(out[:, 1, :3] - out[:, 0, :3], out[:, 2, :3] - out[:, 0, :3]), axis=1) + \
        np.linalg.norm(np.cross(out[:, 4, :3] - out[:, 3, :3], out[:, 5, :3] - out[:, 3, :3]), axis=1)
    out = out[area > 1e-9].reshape(-1, 6)
    if not full:
        caps = []
        poly = pts[:-1] if closed else pts
        tri = earclip(poly)
        for a_, flip in ((ang[0], False), (ang[-1], True)):
            p3 = np.stack([poly[:, 0] * math.cos(a_), poly[:, 0] * math.sin(a_), poly[:, 1]], 1)
            t = tri if not flip else tri[:, ::-1]
            caps.append(flat(p3[t]))
        out = np.concatenate([out] + caps)
    return out.astype(np.float32)


def disc_profile(r: float, h: float, bevel: float = 0.0, bore: float = 0.0) -> list[tuple[float, float]]:
    """Outline of a cylinder of radius r from z=0 to h, with bevelled rims and an optional bore."""
    b = min(bevel, r * 0.45, h * 0.45)
    out = [(bore, 0.0), (r - b, 0.0), (r, b), (r, h - b), (r - b, h), (bore, h)]
    if bore > 0:
        out.append((bore, 0.0))
    return out


def cyl(r: float, h: float, bevel: float = 0.0, bore: float = 0.0, seg: int = 40) -> Array:
    """Cylinder along +z from z=0."""
    return lathe(disc_profile(r, h, bevel, bore), seg)


def rod(p0: Sequence[float], p1: Sequence[float], r: float, bevel: float = 0.0, seg: int = 20, bore: float = 0.0) -> Array:
    """Cylinder between two points."""
    a, b = np.asarray(p0, float), np.asarray(p1, float)
    return xform(cyl(r, float(np.linalg.norm(b - a)), bevel, bore, seg), frame(a, b - a))


def sphere(r: float, seg: int = 28) -> Array:
    a = np.linspace(-math.pi / 2, math.pi / 2, seg // 2 + 1)
    return lathe([(r * math.cos(x) if abs(x) < 1.57 else 0.0, r * math.sin(x)) for x in a], seg, crease=60)


def torus(rr: float, r: float, seg: int = 64, sub: int = 14) -> Array:
    return lathe([(rr + r * math.cos(TAU * k / sub), r * math.sin(TAU * k / sub)) for k in range(sub)], seg, crease=60, closed=True)


# ------------------------------------------------------------------ polygons
def signed_area(p: Array) -> float:
    x, y = p[:, 0], p[:, 1]
    return float(0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def earclip(poly: Array) -> Array:
    """Triangulate a simple polygon; returns counter-clockwise index triples."""
    p = np.asarray(poly, float)
    n = len(p)
    idx = list(range(n))
    if signed_area(p) < 0:
        idx.reverse()
    out = []
    guard = 0
    px, py = p[:, 0].tolist(), p[:, 1].tolist()
    i = 0
    while len(idx) > 3 and guard < 4 * n * n:
        guard += 1
        m = len(idx)
        i %= m
        a, b, c = idx[i - 1], idx[i], idx[(i + 1) % m]
        ax, ay, bx, by, cx, cy = px[a], py[a], px[b], py[b], px[c], py[c]
        cr = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        ok = cr > 1e-12
        if ok:
            for k in idx:
                if k in (a, b, c):
                    continue
                x, y = px[k], py[k]
                if ((bx - ax) * (y - ay) - (by - ay) * (x - ax) >= 0 and (cx - bx) * (y - by) - (cy - by) * (x - bx) >= 0
                        and (ax - cx) * (y - cy) - (ay - cy) * (x - cx) >= 0):
                    ok = False
                    break
        if ok or guard > 3 * m * m + n:
            if cr > 1e-12 or guard > 3 * m * m + n:
                out.append((a, b, c))
            idx.pop(i)
            guard = 0 if ok else guard
        else:
            i += 1
    if len(idx) == 3:
        out.append(tuple(idx))
    return np.asarray(out, int).reshape(-1, 3)


def offset_poly(p: Array, d: float) -> Array:
    """Move every vertex of a counter-clockwise polygon inwards by d (mitred, limited)."""
    e = np.roll(p, -1, 0) - p
    e = e / np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-9)
    n = np.stack([-e[:, 1], e[:, 0]], 1)
    n0 = np.roll(n, 1, 0)
    m = n + n0
    k = np.maximum(np.sum(m * m, 1, keepdims=True), 0.5)
    return p + 2.0 * d * m / k


def _wall(a: Array, b: Array, crease: float) -> Array:
    """Quads between two closed outlines (same count); normals smooth unless the outline turns sharply."""
    n = len(a)
    nxt = np.roll(np.arange(n), -1)
    fn = np.cross(a[nxt] - a, b - a)
    fl = np.linalg.norm(fn, axis=1, keepdims=True)
    alt = np.cross(b[nxt] - a, b - a)
    fn = np.where(fl > 1e-9, fn, alt)
    fn = fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-9)
    prev = np.roll(fn, 1, 0)
    after = np.roll(fn, -1, 0)
    cc = math.cos(math.radians(crease))

    def blend(x: Array, y: Array) -> Array:
        s = np.where(np.sum(x * y, 1, keepdims=True) > cc, x + y, x)
        return s / np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1e-9)
    n0, n1 = blend(fn, prev), blend(fn, after)
    A = np.concatenate([a, n0], 1)
    B = np.concatenate([a[nxt], n1], 1)
    C = np.concatenate([b[nxt], n1], 1)
    D = np.concatenate([b, n0], 1)
    return np.stack([A, B, C, A, C, D], 1).reshape(-1, 6)


def extrude(poly: Sequence[tuple[float, float]] | Array, h: float, bevel: float = 0.0, crease: float = 35.0,
            z0: float = 0.0) -> Array:
    """Prism of a simple polygon from z0 to z0+h with bevelled edges."""
    p = np.asarray(poly, float)
    if signed_area(p) < 0:
        p = p[::-1]
    b = min(bevel, h * 0.45)
    q = offset_poly(p, b) if b > 0 else p

    def at(pp: Array, z: float) -> Array:
        return np.column_stack([pp, np.full(len(pp), z)])
    parts = []
    if b > 0:
        parts += [_wall(at(q, z0), at(p, z0 + b), crease), _wall(at(p, z0 + b), at(p, z0 + h - b), crease),
                  _wall(at(p, z0 + h - b), at(q, z0 + h), crease)]
    else:
        parts.append(_wall(at(p, z0), at(p, z0 + h), crease))
    tri = earclip(q)
    parts.append(flat(at(q, z0 + h)[tri]))
    parts.append(flat(at(q, z0)[tri[:, ::-1]]))
    return merge(parts)


def ring_extrude(outer: Array, inner: Array, h: float, bevel: float = 0.0, z0: float = 0.0, crease: float = 35.0) -> Array:
    """Prism between two outlines with the same number of points (both counter-clockwise)."""
    o, i = np.asarray(outer, float), np.asarray(inner, float)
    b = min(bevel, h * 0.45)
    oq = offset_poly(o, b) if b else o
    iq = offset_poly(i, -b) if b else i

    def at(pp: Array, z: float) -> Array:
        return np.column_stack([pp, np.full(len(pp), z)])
    parts = []
    levels_o = [(oq, z0), (o, z0 + b), (o, z0 + h - b), (oq, z0 + h)] if b else [(o, z0), (o, z0 + h)]
    levels_i = [(iq, z0), (i, z0 + b), (i, z0 + h - b), (iq, z0 + h)] if b else [(i, z0), (i, z0 + h)]
    for (a, za), (c, zc) in zip(levels_o, levels_o[1:]):
        parts.append(_wall(at(a, za), at(c, zc), crease))
    for (a, za), (c, zc) in zip(levels_i, levels_i[1:]):
        parts.append(_wall(at(c, zc), at(a, za), crease))
    for z, up in ((z0 + h, True), (z0, False)):
        a, c = at(oq, z), at(iq, z)
        a2, c2 = np.roll(a, -1, 0), np.roll(c, -1, 0)
        t = np.concatenate([np.stack([c, a, a2], 1), np.stack([c, a2, c2], 1)])
        parts.append(flat(t if up else t[:, ::-1]))
    return merge(parts)


def circle(r: float, n: int = 48, cx: float = 0.0, cy: float = 0.0, start: float = 0.0) -> Array:
    a = start + TAU * np.arange(n) / n
    return np.column_stack([cx + r * np.cos(a), cy + r * np.sin(a)])


def rounded_rect(w: float, h: float, r: float, n: int = 6, cx: float = 0.0, cy: float = 0.0) -> Array:
    r = min(r, w / 2 - 1e-3, h / 2 - 1e-3)
    out = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            out.append((cx + sx * (w / 2 - r) + r * math.cos(a), cy + sy * (h / 2 - r) + r * math.sin(a)))
    return np.asarray(out)


def hull(points: Array) -> Array:
    """Counter-clockwise convex hull."""
    pts = sorted(map(tuple, np.asarray(points, float)))

    def half(it: Iterable) -> list:
        h: list = []
        for q in it:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= 1e-9:
                h.pop()
            h.append(q)
        return h
    a, b = half(pts), half(reversed(pts))
    return np.asarray(a[:-1] + b[:-1])


def capsule(p0: Sequence[float], r0: float, p1: Sequence[float], r1: float, n: int = 40) -> Array:
    """Outline around two circles."""
    return hull(np.vstack([circle(r0, n, *p0), circle(r1, n, *p1)]))


def rbox(sx: float, sy: float, sz: float, r: float = 4.0, bevel: float | None = None) -> Array:
    """Box centred on the origin with rounded vertical edges and bevelled rims."""
    return extrude(rounded_rect(sx, sy, r), sz, r * 0.5 if bevel is None else bevel, z0=-sz / 2)


# ------------------------------------------------------------------ sweeps
def smooth_path(pts: Sequence[Sequence[float]], n: int = 40, closed: bool = False) -> Array:
    """Centripetal Catmull-Rom through the points, resampled evenly."""
    p = np.asarray(pts, float)
    if closed:
        p = np.vstack([p[-1:], p, p[:2]])
    else:
        p = np.vstack([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1:i + 3]
        t0 = 0.0
        t1 = t0 + max(np.linalg.norm(p1 - p0), 1e-6) ** 0.5
        t2 = t1 + max(np.linalg.norm(p2 - p1), 1e-6) ** 0.5
        t3 = t2 + max(np.linalg.norm(p3 - p2), 1e-6) ** 0.5
        t = np.linspace(t1, t2, 16, endpoint=False)[:, None]
        a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
        a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
        a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
        b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
        b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
        out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    out.append(p[-2][None])
    q = np.vstack(out)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    u = np.linspace(0, s[-1], n)
    return np.column_stack([np.interp(u, s, q[:, k]) for k in range(q.shape[1])])


def tube(path: Array, r: float | Array, seg: int = 14, closed: bool = False, caps: bool = True,
         squash: float = 1.0) -> Array:
    """Round (or elliptic) tube along a 3D polyline with a twist-free frame."""
    p = np.asarray(path, float)
    n = len(p)
    if closed:
        t = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    else:
        t = np.gradient(p, axis=0)
    t = t / np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    u = np.cross(t[0], (0.0, 0.0, 1.0))
    if np.linalg.norm(u) < 1e-3:
        u = np.cross(t[0], (0.0, 1.0, 0.0))
    u = u / np.linalg.norm(u)
    us = np.empty_like(p)
    for i in range(n):
        u = u - t[i] * u.dot(t[i])
        u = u / (np.linalg.norm(u) or 1.0)
        us[i] = u
    vs = np.cross(t, us)
    rad = np.broadcast_to(np.asarray(r, float), (n,))[:, None, None]
    a = TAU * np.arange(seg) / seg
    ring = us[:, None] * np.cos(a)[None, :, None] + vs[:, None] * np.sin(a)[None, :, None] * squash
    pts = p[:, None] + ring * rad
    parts = [grid(pts, wrap_u=closed, wrap_v=True, flip=True)]
    if caps and not closed:
        for i, flip in ((0, False), (n - 1, True)):
            q = pts[i]
            tri = np.stack([np.repeat(p[i][None], seg, 0), np.roll(q, -1, 0), q], 1)
            parts.append(flat(tri if not flip else tri[:, ::-1]))
    return merge(parts)


def spring(r: float, wire: float, h: float, coils: float, seg: int = 12, per: int = 26, dead: float = 0.75) -> Array:
    """Compression spring along +z with closed end coils."""
    n = max(12, int(coils * per))
    u = np.linspace(0, 1, n)
    turns = coils * u
    active = max(coils - 2 * dead, 0.5)
    lift = np.clip((turns - dead) / active, 0, 1)
    pitch_dead = wire * 2.0 * 0.98
    z = wire + np.minimum(turns, dead) * pitch_dead * 0.6 + lift * (h - 2 * wire - 2 * dead * pitch_dead * 0.6) + \
        np.clip(turns - (coils - dead), 0, None) * pitch_dead * 0.6
    a = TAU * turns
    return tube(np.column_stack([r * np.cos(a), r * np.sin(a), z]), wire, seg)


# ------------------------------------------------------------------ fasteners
def bolt(d: float, head: float | None = None, shank: float = 0.0) -> Array:
    """Hex head sitting on z=0 (pointing up) with a washer flange and an optional shank below."""
    af = d * 0.95
    hh = head if head is not None else d * 0.62
    hexa = circle(af, 6)
    parts = [lathe([(0, 0), (af * 1.12, 0), (af * 1.12, hh * 0.16), (af * 0.96, hh * 0.24), (0, hh * 0.24)], 24),
             extrude(hexa, hh * 0.8, d * 0.07, crease=10, z0=hh * 0.2)]
    if shank:
        parts.append(xform(cyl(d / 2, shank, d * 0.08, seg=16), T(0, 0, -shank)))
    return merge(parts)


def socket_bolt(d: float, h: float | None = None) -> Array:
    h = h or d * 0.9
    return lathe([(0, h * 0.35), (d * 0.42, h * 0.35), (d * 0.42, h), (d * 0.7, h), (d * 0.78, h * 0.9), (d * 0.78, 0), (0, 0)][::-1], 20)


# ------------------------------------------------------------------ gears
def involute_outline(z: int, m: float, alpha: float = 20.0, add: float = 1.0, ded: float = 1.2, shift: float = 0.0,
                     flank: int = 6, internal: bool = False) -> Array:
    """Tooth outline of a spur gear, counter-clockwise, tooth 0 centred on angle 0."""
    z = max(int(z), 6)
    r = m * z / 2
    al = math.radians(alpha)
    rb = r * math.cos(al)
    ra = r + m * add
    rf = max(r - m * ded, r * 0.3)
    if internal:
        ra, rf = r + m * ded, r - m * add

    def inv(x: float) -> float:
        return math.tan(x) - x
    half = (math.pi / 2 + 2 * shift * math.tan(al)) / z
    rs = np.linspace(max(rf, rb * 1.0005), ra, flank)
    th = np.array([half + inv(al) - inv(math.acos(min(1.0, rb / x))) for x in rs])
    if internal:
        th = np.maximum(th, 0.12 / z)
    th = np.maximum(th, 0.10 * half)
    pitch = TAU / z
    prof: list[tuple[float, float]] = []
    root_h = min(pitch / 2 * 0.96, th[0] + 0.10 * pitch)
    prof.append((rf, -root_h))
    if rf < rs[0] * 0.999:
        prof.append((rf + (rs[0] - rf) * 0.35, -(th[0] + 0.03 * pitch)))
    prof += [(x, -a) for x, a in zip(rs, th)]
    prof += [(x, a) for x, a in zip(rs[::-1], th[::-1])]
    if rf < rs[0] * 0.999:
        prof.append((rf + (rs[0] - rf) * 0.35, th[0] + 0.03 * pitch))
    prof.append((rf, root_h))
    pr = np.asarray(prof)
    ang = (pitch * np.arange(z))[:, None] + pr[None, :, 1]
    rad = np.broadcast_to(pr[None, :, 0], ang.shape)
    return np.column_stack([(rad * np.cos(ang)).ravel(), (rad * np.sin(ang)).ravel()])


def _ring_faces(outline: Array, inner_r: float, z: float, up: bool) -> Array:
    ang = np.arctan2(outline[:, 1], outline[:, 0])
    inner = np.column_stack([inner_r * np.cos(ang), inner_r * np.sin(ang)])
    a = np.column_stack([outline, np.full(len(outline), z)])
    c = np.column_stack([inner, np.full(len(outline), z)])
    a2, c2 = np.roll(a, -1, 0), np.roll(c, -1, 0)
    t = np.concatenate([np.stack([c, a, a2], 1), np.stack([c, a2, c2], 1)])
    return flat(t if up else t[:, ::-1])


def gear(z: int, m: float, w: float, helix: float = 0.0, bore: float = 0.0, hub: float = 0.0, web: float = 0.0,
         holes: int = 0, chamfer: float | None = None, slices: int = 7) -> Array:
    """Helical (or spur) gear centred on z=0.  ``helix`` in degrees at the pitch circle, ``hub`` radius of the
    raised hub, ``web`` thickness of the thinned disc between hub and rim (0 = solid)."""
    r = m * z / 2
    ch = min(m * 0.35, w * 0.12) if chamfer is None else chamfer
    out = involute_outline(z, m)
    k = (r - ch * 0.8) / r
    zs = [-w / 2, -w / 2 + ch] + list(np.linspace(-w / 2 + ch, w / 2 - ch, max(2, slices if helix else 2)))[1:-1] + [w / 2 - ch, w / 2]
    tw = math.tan(math.radians(helix)) / r
    rings = []
    for i, zz in enumerate(zs):
        a = zz * tw
        c, s = math.cos(a), math.sin(a)
        o = out * (k if i in (0, len(zs) - 1) else 1.0)
        rings.append(np.column_stack([o[:, 0] * c - o[:, 1] * s, o[:, 0] * s + o[:, 1] * c, np.full(len(o), zz)]))
    parts = [_wall(a, b, 30.0) for a, b in zip(rings, rings[1:])]
    rim = m * z / 2 - m * 1.25 - max(m * 1.4, 2.5)
    bore = max(bore, 0.5)
    hub = max(hub, bore * 1.25)
    if web and rim > hub + 6 and web < w * 0.9:
        for up in (True, False):
            sg = 1 if up else -1
            parts.append(_ring_faces(rings[-1 if up else 0][:, :2], rim, sg * w / 2, up))
            f = min((w - web) / 2 * 0.7, (rim - hub) * 0.25)
            pr = [(rim, w / 2), (rim - f * 0.3, web / 2 + f * 0.5), (rim - f, web / 2), (hub + f, web / 2),
                  (hub + f * 0.3, web / 2 + f * 0.5), (hub, w / 2 - 0.6), (hub - 0.6, w / 2), (bore, w / 2)]
            pr = [(a, sg * b) for a, b in pr]
            parts.append(lathe(pr if up else pr[::-1], 48, 50))
        if holes:
            rc = (rim + hub) / 2
            rh = min((rim - hub) * 0.3, rc * math.sin(math.pi / holes) * 0.6)
            for up in (1, -1):
                ring = lathe([(rh * 1.14, 0.0), (rh * 1.05, 0.9), (rh, 0.9), (rh * 0.94, -web * 0.4), (0, -web * 0.4)], 20)
                for q in range(holes):
                    a = TAU * q / holes
                    mm = T(rc * math.cos(a), rc * math.sin(a), up * (web / 2 + 0.05)) @ (np.eye(4) if up > 0 else R("x", 180))
                    parts.append(xform(ring, mm))
    else:
        for up in (True, False):
            parts.append(_ring_faces(rings[-1 if up else 0][:, :2], bore, (w / 2 if up else -w / 2), up))
    parts.append(_flip(lathe([(bore, -w / 2), (bore, w / 2)], 32)))
    return merge(parts)


def _flip(m: Array) -> Array:
    q = m.reshape(-1, 3, 6)[:, ::-1].reshape(-1, 6).copy()
    q[:, 3:] *= -1
    return q


flipped = _flip


def ring_gear(z: int, m: float, w: float, r_out: float, helix: float = 0.0) -> Array:
    """Internal gear centred on z=0."""
    o = involute_outline(z, m, internal=True)
    ang = np.arctan2(o[:, 1], o[:, 0])
    outer = np.column_stack([r_out * np.cos(ang), r_out * np.sin(ang)])
    return ring_extrude(outer, o, w, min(1.2, w * 0.1), z0=-w / 2, crease=30)


def bevel_gear(z: int, r: float, cone: float, face: float, back: float = 6.0, bore: float = 0.0, m: float | None = None,
               spiral: float = 0.0, slices: int = 8) -> Array:
    """Bevel gear: pitch radius ``r`` at the large end, pitch cone half-angle ``cone`` (deg), apex at the origin,
    axis +z (the gear sits at z = r / tan(cone), teeth looking towards the apex)."""
    m = m or 2 * r / z
    c = math.radians(cone)
    zc = r / math.tan(c)
    L = r / math.sin(c)
    o = involute_outline(z, m, add=0.9, ded=1.1)
    rad = np.hypot(o[:, 0], o[:, 1])
    ang = np.arctan2(o[:, 1], o[:, 0])
    h = rad - r                                   # height over the pitch cone, perpendicular to it
    rings = []
    for q in range(slices + 1):
        u = 1.0 - (face / L) * q / slices
        tw = math.radians(spiral) * q / slices
        rr = (r + h * math.cos(c)) * u
        zz = (zc - h * math.sin(c)) * u
        rings.append(np.column_stack([rr * np.cos(ang + tw), rr * np.sin(ang + tw), zz]))
    parts = [_wall(b, a, 30.0) for a, b in zip(rings, rings[1:])]
    # front (small end) and back faces
    small, big = rings[-1], rings[0]
    rs = float(np.hypot(small[:, 0], small[:, 1]).min()) * 0.96
    bore = max(bore, 0.5)
    zs = float(small[:, 2].max())

    def ringface(outer: Array, r_in: float, z_in: float, up: bool) -> Array:
        a_ = np.arctan2(outer[:, 1], outer[:, 0])
        inn = np.column_stack([r_in * np.cos(a_), r_in * np.sin(a_), np.full(len(a_), z_in)])
        o2, i2 = np.roll(outer, -1, 0), np.roll(inn, -1, 0)
        t = np.concatenate([np.stack([inn, outer, o2], 1), np.stack([inn, o2, i2], 1)])
        return flat(t if up else t[:, ::-1])
    parts.append(ringface(small, max(bore, rs * 0.8), zs, False))
    if bore < rs * 0.8:
        parts.append(lathe([(bore, zs), (rs * 0.8, zs)], 40))
    zb = float(big[:, 2].max()) + back
    rb = float(np.hypot(big[:, 0], big[:, 1]).min())
    parts.append(ringface(big, rb * 0.97, zb - back * 0.6, True))
    parts.append(lathe([(rb * 0.97, zb - back * 0.6), (rb * 0.94, zb), (bore, zb)], 56, 30))
    parts.append(_flip(lathe([(bore, zs), (bore, zb)], 32)))
    return merge(parts)


def splines(r: float, h: float, n: int = 24, depth: float = 1.2) -> Array:
    """Splined shaft section along +z."""
    a = TAU * np.arange(n * 4) / (n * 4)
    rr = np.where((np.arange(n * 4) % 4) < 2, r, r - depth)
    return extrude(np.column_stack([rr * np.cos(a), rr * np.sin(a)]), h, 0.4, 20)
