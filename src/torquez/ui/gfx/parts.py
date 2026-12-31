"""Meshes of the single parts: tyres, rims, brakes, dampers, joints."""
from __future__ import annotations

import math

import numpy as np

from . import mesh as M
from .mesh import R, T

Array = np.ndarray


# ------------------------------------------------------------------ tyre (local z = outboard)
def tyre_profile(ro: float, w: float, rr: float, n: int = 44) -> Array:
    """Outer outline (r, z) from the inboard bead over the tread to the outboard bead."""
    sh = ro - rr
    hw = w / 2
    pts = [(rr + 4, -hw + 26), (rr + 15, -hw + 9), (rr + 0.30 * sh, -hw - 3), (rr + 0.55 * sh, -hw - 6), (rr + 0.80 * sh, -hw + 2),
           (ro - 9, -hw + 15), (ro - 3.0, -hw + 30), (ro - 0.6, -hw * 0.5), (ro, 0)]
    pts = pts + [(r, -z) for r, z in pts[-2::-1]]
    return M.smooth_path([(a, b, 0) for a, b in pts], n * 2 + 1)[:, :2]


def _inside(ro: float, w: float, rr: float) -> tuple[Array, Array, Array]:
    """Points of the outline, their inward normals and the depth of the carcass ply below the surface."""
    e = tyre_profile(ro, w, rr, 40)[1:-1]
    t = np.gradient(e, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    nrm = np.column_stack([-t[:, 1], t[:, 0]])
    if nrm[len(e) // 2, 0] > 0:
        nrm = -nrm
    return e, nrm, np.interp(e[:, 0], [rr, rr + 30, ro - 12, ro], [15.0, 6.0, 7.5, 15.2])[:, None]


def tyre(ro: float, w: float, rr: float) -> Array:
    """Tyre with carved tread blocks: circumferential grooves, slanted sipes, shoulder blocks."""
    pr = tyre_profile(ro, w, rr, 52)
    nz = len(pr)
    hw = w / 2
    na = 360
    ang = M.TAU * np.arange(na) / na
    z = pr[:, 1]
    tread = np.clip((hw - 14 - np.abs(z)) / 5.0, 0, 1) * (pr[:, 0] > ro - 14)
    depth = np.zeros((na, nz))
    gw = w * 0.022
    for g in (-0.27, -0.09, 0.09, 0.27):
        depth = np.maximum(depth, np.clip((gw + 1.2 - np.abs(z - g * w)) / 1.6, 0, 1)[None, :] * 7.5)
    pitches = 60
    ph = (ang * pitches / M.TAU)[:, None]
    zz = z[None, :] / w
    for lo, hi, slant, off, dp in ((-0.27, -0.09, 1.6, 0.0, 4.5), (0.09, 0.27, 1.6, 0.4, 4.5), (0.29, 0.56, 0.5, 0.2, 6.0), (-0.56, -0.29, 0.5, 0.7, 6.0)):
        f = np.abs(((ph + zz * slant * np.sign(lo + hi) * 2 + off) % 1.0) - 0.5) * 2
        inside = (zz > lo) & (zz < hi)
        depth = np.maximum(depth, np.clip((f - 0.70) / 0.16, 0, 1) * inside * dp)
    r = pr[None, :, 0] - depth * tread[None, :]
    rid = (np.abs(pr[:, 0] - (rr + 13)) < 5) * 2.5
    r = r + rid[None, :] * 0
    p = np.stack([r * np.cos(ang)[:, None], r * np.sin(ang)[:, None], np.broadcast_to(z, r.shape)], -1)
    skin = M.grid(p, wrap_u=True)
    c = np.einsum("ij,ij->i", skin[:, :2], skin[:, 3:5]).mean()
    if c < 0:
        skin = M.flipped(skin)
    q, nrm, d = _inside(ro, w, rr)
    liner = q + nrm * (d + 4.5)
    ends = tyre_profile(ro, w, rr, 40)
    inner = M.lathe([tuple(v) for v in np.vstack([ends[-1:], liner[::-1], ends[:1]])], 90, 50)
    return M.merge([skin, inner])


def rim(rr: float, w: float, style: str = "twin") -> Array:
    """Alloy wheel: barrel, lips, hub and spokes."""
    hw = w / 2
    ro = rr + 11
    z1, z0 = hw - 9, -hw + 9
    barrel = [(ro - 2, z1 + 3), (ro, z1 + 1), (ro, z1 - 5), (rr + 1, z1 - 9), (rr - 3, z1 - 30), (rr - 17, z1 - 48), (rr - 20, z0 + 60), (rr - 4, z0 + 28), (rr + 1, z0 + 8),
              (ro, z0 + 5), (ro, z0 - 1), (ro - 3, z0 - 2), (rr - 6, z0 + 3), (rr - 10, z0 + 26), (rr - 25, z0 + 60), (rr - 25, z1 - 44), (rr - 13, z1 - 14), (rr - 5, z1 - 1)]
    parts = [M.lathe(barrel[::-1], 96, 40, closed=True)]
    zh = 24.0                                    # face of the hub, outboard of the wheel centre
    parts.append(M.lathe([(30, -8), (74, -8), (80, 0), (80, zh - 14), (72, zh - 3), (60, zh), (34, zh), (31, zh - 5), (30, zh - 5), (30, -8)], 64, 30))
    rs = rr - 9

    def spoke(a0: float, w0: float, a1: float, w1: float, dish: float = 20.0, thick: float = 24.0) -> Array:
        """One spoke from angle a0 at the hub to a1 at the rim (degrees), lofted with rounded edges."""
        n = 22
        u = np.linspace(0, 1, n)
        r = 58 + (rs - 58) * u
        ang = np.radians(a0 + (a1 - a0) * u)
        half = (w0 + (w1 - w0) * u ** 0.9) / 2 * (1 + 0.30 * np.exp(-((1 - u) / 0.08) ** 2) + 0.15 * np.exp(-(u / 0.08) ** 2))
        zt = zh - 4 + (z1 - 9 - zh) * u ** 1.7 - dish * np.sin(np.pi * u) ** 1.2 * 0.35
        th = thick * (1 - 0.35 * np.sin(np.pi * u))
        prof = [(-1.0, -0.50), (-1.0, -0.14), (-0.80, 0.0), (-0.50, -0.03), (0.0, -0.10), (0.50, -0.03), (0.80, 0.0), (1.0, -0.14), (1.0, -0.50), (0.62, -1.0), (-0.62, -1.0)]
        rows = []
        for px, pz in prof:
            x, y = r, half * px
            rows.append(np.column_stack([x * np.cos(ang) - y * np.sin(ang), x * np.sin(ang) + y * np.cos(ang), zt + th * pz]))
        out = []
        k = len(rows)
        for i in range(k):
            out.append(M.grid(np.stack([rows[i], rows[(i + 1) % k]])))
        g = M.merge(out)
        c = np.array([(58 + rs) / 2 * math.cos(math.radians((a0 + a1) / 2)), (58 + rs) / 2 * math.sin(math.radians((a0 + a1) / 2))])
        t = M.xform(g, R("z", -(a0 + a1) / 2))
        s = np.sign(np.sum(t[:, 1] * t[:, 4]))
        _ = c
        return g if s > 0 else M.flipped(g)
    if style == "twin":
        for k in range(5):
            for o in (-1, 1):
                parts.append(spoke(72 * k + o * 9, 26, 72 * k + o * 13.5, 30))
    elif style == "split":
        for k in range(5):
            parts.append(spoke(72 * k, 46, 72 * k - 13, 22, 26, 28))
            parts.append(spoke(72 * k, 46, 72 * k + 13, 22, 26, 28))
    elif style == "ten":
        for k in range(10):
            parts.append(spoke(36 * k, 26, 36 * k, 25, 14, 24))
    else:
        for k in range(6):
            parts.append(spoke(60 * k, 44, 60 * k, 56, 10, 30))
    return M.merge(parts)


def lugs() -> Array:
    n = M.merge([M.xform(M.extrude(M.circle(10.5, 6), 20, 2.0, 10), T(0, 0, 12))])
    return M.merge(M.xform(n, R("z", 72 * k + 36) @ T(52, 0, 0)) for k in range(5))


# ------------------------------------------------------------------ brakes (local z = outboard, disc centred on z=0)
def brake_disc(ro: float, th: float) -> Array:
    """Ventilated disc: two friction rings, cooling vanes between them, drilled holes."""
    ri = ro * 0.62
    parts = []
    vent = th > 14
    if vent:
        t = th * 0.30
        for sg in (-1, 1):
            z0, z1 = (th / 2 - t, th / 2) if sg > 0 else (-th / 2, -th / 2 + t)
            parts.append(M.lathe([(ri, z0), (ro - 1, z0), (ro, z0 + 1), (ro, z1 - 1), (ro - 1, z1), (ri, z1), (ri, z0)], 96))
        n = 36
        vane = M.extrude(M.rounded_rect(ro * 0.34, 4.6, 2, 3), th - 2 * t + 0.4, 0, z0=-(th / 2 - t) - 0.2)
        parts += [M.xform(vane, R("z", 360 * k / n) @ T((ri + ro) / 2 + 2, 0, 0) @ R("z", 24)) for k in range(n)]
    else:
        parts.append(M.lathe([(ri, -th / 2), (ro - 1, -th / 2), (ro, -th / 2 + 1), (ro, th / 2 - 1), (ro - 1, th / 2), (ri, th / 2), (ri, -th / 2)], 96))
    hole = M.lathe([(4.6, 0.25), (3.9, 0.25), (3.5, -0.2), (0, -0.2)], 14, 20)
    dots = []
    for k in range(18):
        for j in range(4):
            a = 20 * k + j * 5.2
            rr = ri + (ro - ri) * (0.18 + 0.21 * j)
            for sg in (1, -1):
                dots.append(M.xform(hole, R("z", a) @ T(rr, 0, sg * th / 2) @ (np.eye(4) if sg > 0 else R("x", 180))))
    return M.merge(parts + dots)


def disc_hat(ro: float, th: float) -> Array:
    ri = ro * 0.62
    pr = [(34, 26), (ri * 0.80, 26), (ri * 0.86, 20), (ri * 0.90, 4), (ri + 5, 3), (ri + 5, -3), (ri * 0.84, -3), (ri * 0.80, 14), (ri * 0.74, 20), (34, 20), (34, 26)]
    m = [M.lathe(pr[::-1], 72, 25)]
    m += [M.xform(M.socket_bolt(8, 5), R("z", 36 * k) @ T(ri - 3, 0, 3)) for k in range(10)]
    return M.merge(m)


def caliper(ro: float, th: float, pistons: int) -> Array:
    """Fixed caliper body over the edge of the disc, centred on +x."""
    half = 17 + 5 * min(pistons, 6)
    r0, r1 = ro * 0.70, ro + 20
    a = np.radians(np.linspace(-half, half, 26))

    def arc(r: float, k: float = 1.0) -> Array:
        return np.column_stack([r * np.cos(a * k), r * np.sin(a * k)])
    outer = np.vstack([arc(r1), arc(r0 * 1.02, 0.80)[::-1]])
    parts = []
    t2 = th / 2 + 14
    for sg in (1, -1):
        z = t2 if sg > 0 else -t2 - 32
        parts.append(M.extrude(outer, 32, 8, 40, z))
        np_ = max(1, pistons // 2)
        rp = min(20.0, ro * math.radians(half) / max(np_, 1) * 0.62)
        for k in range(np_):
            an = (k - (np_ - 1) / 2) * (2 * half * 0.78 / max(np_, 1))
            boss = M.lathe([(0, 9), (rp * 0.86, 9), (rp, 6), (rp * 1.08, -2)][::-1], 28, 25)
            rc = (r0 + ro) / 2 + 8
            m = R("z", an) @ T(rc, 0, sg * (t2 + 32))
            parts.append(M.xform(boss, m @ (np.eye(4) if sg > 0 else R("x", 180))))
    br = np.vstack([arc(r1), arc(ro + 7)[::-1]])
    n = 26
    for i0, i1 in ((0, 6), (10, 16), (20, 26)):
        seg = np.vstack([br[i0:i1], br[2 * n - i1:2 * n - i0]])
        parts.append(M.extrude(seg, 2 * t2 + 8, 2, 40, -t2 - 4))
    parts.append(M.xform(M.cyl(5, 14, 1.5, seg=14), R("z", -half * 0.8) @ T(r1 - 3, 0, t2 + 16) @ R("y", 90)))
    return M.merge(parts)


def pads(ro: float, th: float) -> Array:
    r0, r1 = ro * 0.66, ro - 3
    a = np.radians(np.linspace(-21, 21, 16))
    o = np.vstack([np.column_stack([r1 * np.cos(a), r1 * np.sin(a)]), np.column_stack([r0 * np.cos(a), r0 * np.sin(a)])[::-1]])
    return M.merge([M.extrude(o, 11, 1, 40, th / 2 + 0.8), M.extrude(o, 11, 1, 40, -th / 2 - 11.8)])


# ------------------------------------------------------------------ dampers and joints (local z = up)
def damper_body(r: float, h: float) -> Array:
    return M.lathe([(0, 0), (r * 0.9, 0), (r, 3), (r, h - 6), (r * 1.06, h - 6), (r * 1.06, h - 1), (r * 0.96, h), (r * 0.4, h)], 32, 25)


def spring_seat(r: float) -> Array:
    return M.lathe([(r * 0.40, 0), (r * 0.95, 0), (r * 1.12, 5), (r * 1.15, 12), (r * 1.08, 12), (r * 1.02, 6), (r * 0.9, 4), (r * 0.40, 4), (r * 0.40, 0)], 48, 30)


def top_mount(r: float) -> Array:
    m = [M.lathe([(0, 0), (r * 0.9, 0), (r, 4), (r * 0.96, 16), (r * 0.6, 24), (r * 0.5, 34), (0, 34)], 40, 30)]
    m += [M.xform(M.bolt(9, None, 4), R("z", 120 * k) @ T(r * 0.74, 0, 18)) for k in range(3)]
    return M.merge(m)


def bellows(r: float, h: float, n: int = 7) -> Array:
    pr = [(r * 0.6, 0)]
    for k in range(n):
        pr += [(r, h * (k + 0.25) / n), (r * 0.74, h * (k + 0.85) / n)]
    pr.append((r * 0.6, h))
    return M.lathe(pr, 36, 70)


def bush(r: float, w: float) -> Array:
    return M.merge([M.lathe([(r * 0.62, -w / 2), (r * 0.98, -w / 2), (r, -w / 2 + 1.5), (r, w / 2 - 1.5), (r * 0.98, w / 2), (r * 0.62, w / 2), (r * 0.62, -w / 2)], 32)])


def ball_joint(r: float) -> Array:
    return M.merge([M.sphere(r, 24), M.xform(M.lathe([(r * 1.2, -r * 0.9), (r * 1.3, -r * 0.4), (r * 1.15, r * 0.5), (r * 0.62, r * 1.3), (r * 0.5, r * 1.35)], 28, 40), T())])


def tyre_cords(ro: float, w: float, rr: float) -> dict[str, Array]:
    """What is inside the rubber: two steel belts, the carcass ply and the bead wires."""
    hw = w / 2
    b = []
    for r, k in ((ro - 11.2, 0.80), (ro - 13.6, 0.72)):
        b.append(M.lathe([(r, -hw * k), (r + 1.3, -hw * k), (r + 1.3, hw * k), (r, hw * k), (r, -hw * k)], 90))
    e, nrm, d = _inside(ro, w, rr)
    a, c = e + nrm * d, e + nrm * (d + 0.9)
    ply = M.lathe([tuple(q) for q in np.vstack([a, c[::-1], a[:1]])], 90, 60)
    beads = M.merge([M.xform(M.torus(rr + 13, 4.6, 90, 14), T(0, 0, s * (hw - 20))) for s in (-1, 1)])
    return {"belt": M.merge(b), "ply": ply, "bead": beads}


def steering_wheel() -> dict[str, Array]:
    """Steering wheel facing +z, 370 mm across, twelve o'clock at +y."""
    a = np.linspace(0, M.TAU, 73)
    r = 172.0
    ring = np.column_stack([r * np.cos(a), np.where(np.sin(a) < -0.86, -r * 0.86, r * np.sin(a)), np.zeros(73)])
    rim = M.tube(ring, 15.5, 18)
    stitch = M.merge([M.xform(M.rbox(2.2, 7, 1.6, 0.6, 0.4), T(158.5 * math.cos(q), max(158.5 * math.sin(q), -134), 6) @ R("z", math.degrees(q) + 62)) for q in np.linspace(0, M.TAU, 150)[:-1]])
    hub = M.extrude(M.smooth_path([(-62, 40, 0), (0, 52, 0), (62, 40, 0), (70, 0, 0), (52, -44, 0), (0, -58, 0), (-52, -44, 0), (-70, 0, 0), (-62, 40, 0)], 60)[:-1, :2], 30, 11, 20, -6)
    sp = [M.xform(M.extrude(np.array([(58, 14), (164, 9), (164, -20), (58, -30)]), 13, 4, 20, -4), T(0, 0, 0)), M.xform(M.extrude(np.array([(-58, -30), (-164, -20), (-164, 9), (-58, 14)]), 13, 4, 20, -4), T(0, 0, 0)),
          M.extrude(np.array([(-13, -50), (-10, -148), (10, -148), (13, -50)]), 12, 4, 20, -4)]
    pads_ = M.merge([M.xform(M.rbox(34, 25, 5, 5, 2), T(s * 98, -5, 10)) for s in (-1, 1)] + [M.xform(M.cyl(6, 3, 1, seg=18), T(s * 98 + k * 9, -5, 12)) for s in (-1, 1) for k in (-1, 1)])
    return {"rim": rim, "stitch": stitch, "hub": hub, "spokes": M.merge(sp), "pads": pads_, "mark": M.tube(np.array([(r * math.cos(q), r * math.sin(q), 0) for q in np.linspace(1.50, 1.64, 6)]), 16.4, 18),
            "badge": M.xform(M.cyl(17, 3, 1.2, seg=40), T(0, 0, 23))}


def swheel_nodes(m: Array, pid: str = "steering_wheel") -> list:
    from .engine import _once
    from .render import BLACK_OXIDE, CHROME, LEATHER, PLASTIC, Mat, Node
    mats = {"rim": LEATHER, "stitch": Mat((0.60, 0.13, 0.03), 0, 0.6), "hub": PLASTIC, "spokes": Mat((0.30, 0.31, 0.33), 1.0, 0.3), "pads": BLACK_OXIDE, "mark": Mat((0.75, 0.12, 0.02), 0, 0.6), "badge": CHROME}
    return [Node(("sw", k), lambda k=k: _once(("sw",), steering_wheel)[k], mt, m, pid) for k, mt in mats.items()]


def section_tyre(ro: float, w: float, rr: float, defl: float) -> Array:
    """Tyre pressed onto the road by ``defl`` mm: flat at the bottom (local -y), sidewalls bulging there."""
    return squash(tyre(ro, w, rr), ro, w, rr, defl)


def squash(mesh: Array, ro: float, w: float, rr: float, defl: float, inset: float = 0.0) -> Array:
    q = mesh.copy()
    y, z = q[:, 1], q[:, 2]
    r = np.hypot(q[:, 0], y)
    u = np.clip((-y - rr) / max(ro - rr, 1.0), 0.0, 1.0)            # 0 at the bead height, 1 on the road
    lim = -(ro - defl) + inset
    grow = np.where(y < lim, lim - y, 0.0)
    q[:, 1] = y - (y < -rr) * 0 + np.where(r > rr + 4, defl * u * np.clip((-y / np.maximum(r, 1.0) - 0.75) / 0.25, 0, 1), 0.0)
    q[:, 1] = np.where(q[:, 1] < lim, np.minimum(lim, q[:, 1] + grow), q[:, 1])
    bulge = np.sin(np.pi * u) * np.clip(-y / np.maximum(r, 1.0), 0, 1) ** 6 * defl * 0.55
    q[:, 2] = z + np.sign(z) * bulge * np.clip(np.abs(z) / (w / 2) * 2 - 1, 0, 1)
    return q


def brake_hub() -> Array:
    """Hub flange with five studs, along +z."""
    return M.merge([M.lathe([(0, -60), (30, -60), (34, -40), (34, -6), (66, -4), (70, 2), (70, 9), (36, 10), (33, 26), (29, 30), (0, 30)], 48, 28)] +
                   [M.xform(M.cyl(6, 38, 1.5, seg=18), R("z", 72 * k) @ T(54, 0, 0)) for k in range(5)])
