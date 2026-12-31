"""The complete car as renderer nodes: body skin, glass, lamps, wheels, brakes, suspension, interior,
engine bay and driveline, all placed from the design."""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from ...core import chassis as C
from . import body as B
from . import mesh as M
from . import parts as PT
from .mesh import R, S, T
from .render import BLACK_OXIDE, CHROME, DARK_STEEL, LEATHER, PLASTIC, Mat, Node

Array = np.ndarray

PAINTS = {
    "orange": ((0.78, 0.105, 0.010), 0.30), "red": ((0.42, 0.006, 0.008), 0.35), "blue": ((0.008, 0.055, 0.26), 0.45),
    "green": ((0.010, 0.085, 0.045), 0.40), "yellow": ((0.86, 0.47, 0.012), 0.10), "silver": ((0.50, 0.515, 0.53), 0.75),
    "white": ((0.80, 0.80, 0.79), 0.0), "graphite": ((0.050, 0.054, 0.060), 0.65),
}


def paint(d: Any) -> Mat:
    c, m = PAINTS.get(getattr(d.body, "paint", "orange"), PAINTS["orange"])
    return Mat(c, m, 0.34, 1.0, kind=1)


HEADLIGHT = Mat((3.4, 3.5, 3.7), kind=7, emit=1.0)
TAILLIGHT = Mat((1.9, 0.03, 0.02), kind=7, emit=1.0)
REFLECTOR = Mat((0.75, 0.76, 0.78), 1.0, 0.12)
TRIM_IN = Mat((0.020, 0.020, 0.022), 0.0, 0.70, kind=2)


# ------------------------------------------------------------------ wheels
def wheel_nodes(d: Any, front: bool, m: Array, side: int, angle: float = 0.0, key: str = "", brakes: bool = True,
                steer: float = 0.0, tyre: bool = True, heat: float = 0.0, squeeze: float = 1.0) -> list[Node]:
    """A wheel with its brake.  ``m`` places the wheel centre, ``angle`` (rad) is the roll angle,
    ``heat`` 0…1 makes the disc glow, ``squeeze`` 0…1 closes the pads."""
    ts = C.safe_tyre(d.tyres.front if front else d.tyres.rear)
    b = d.brakes
    sig = (ts.diameter, ts.width, ts.rim)
    out = m @ R("z", steer) @ R("x", -90 if side > 0 else 90)
    spin = out @ R("z", math.degrees(angle) * (-1 if side > 0 else 1))
    style = {"suv": "y", "pickup": "y", "coupe": "split", "roadster": "ten", "sedan": "ten", "hatchback": "twin"}.get(d.body.style, "twin")
    if d.body.style == "hatchback" and d.tyres.compound in ("sport", "semi_slick"):
        style = "split"
    if d.body.style == "sedan" and d.driveline.drive == "awd":
        style = "split"
    pid = "tread" if tyre else ""
    rim = {"twin": Mat((0.60, 0.61, 0.62), 1.0, 0.24), "split": Mat((0.085, 0.088, 0.095), 0.9, 0.24, 0.5)}.get(style, Mat((0.52, 0.53, 0.55), 1.0, 0.22, 0.3))
    ns = []
    if tyre:
        ns.append(Node(("tyre", sig), lambda: PT.tyre(ts.diameter / 2, ts.width, ts.rim * 12.7), Mat((0.017, 0.017, 0.018), 0.0, 0.72, kind=6), spin, pid))
    ns += [Node(("rim", sig, style), lambda: PT.rim(ts.rim * 12.7, ts.width, style), rim, spin, "rim"),
           Node(("lugs", 1), PT.lugs, CHROME, spin, "rim"),
           Node(("cap", 1), lambda: M.xform(M.cyl(30, 12, 3), T(0, 0, 18)), BLACK_OXIDE, spin, "rim")]
    if brakes:
        dd = b.disc_front if front else b.disc_rear
        th = b.disc_thickness_front if front else 12.0
        dd = min(dd, ts.rim * 25.4 - 46)
        zc = -ts.width * 0.5 + 62
        dm = spin @ T(0, 0, zc)
        ns.append(Node(("disc", dd, th), lambda: PT.brake_disc(dd / 2, th), Mat((0.50, 0.50, 0.505), 1.0, 0.26, kind=4).tint((1.0, 0.16, 0.02), min(1.0, heat * 1.3)) if heat <= 0 else
                       Mat((1.0, 0.20, 0.03), 1.0 - 0.6 * min(1, heat), 0.4, emit=2.2 * heat ** 1.5).tint((0.5, 0.5, 0.505), max(0.0, 1 - heat * 2.2)), dm, "disc"))
        ns.append(Node(("hat", dd, th), lambda: PT.disc_hat(dd / 2, th), DARK_STEEL, dm, "disc"))
        rot = 180 if front else 0                       # front caliper behind the axle, rear one in front of it
        cal = out @ T(0, 0, zc) @ R("z", rot + (12 if front else -12))
        np_ = int(b.pistons_front if front else b.pistons_rear)
        cc = {"split": (0.62, 0.015, 0.010), "ten": (0.62, 0.40, 0.01)}.get(style, (0.10, 0.105, 0.115))
        ns.append(Node(("caliper", dd, th, np_), lambda: PT.caliper(dd / 2, th, np_), Mat(cc, 0.1, 0.35, 0.6), cal, "caliper"))
        ns.append(Node(("pads", dd, th), lambda: PT.pads(dd / 2, th), Mat((0.16, 0.12, 0.095), 0.1, 0.8, kind=3), cal @ S(1, 1, 1 + 0.22 * (1 - squeeze)), "pad"))
    return ns


# ------------------------------------------------------------------ body furniture
def _arch_lips(s: B.Shape) -> Array:
    parts = []
    for xc, ra in ((s.xf, s.arch_f), (s.xr, s.arch_r)):
        zc = ra - 34
        lo = math.asin(max(-0.95, min(0.95, (s.clr + 30 - zc) / ra)))
        a = np.linspace(lo, math.pi - lo, 72)
        x, z = xc + ra * np.cos(a), zc + ra * np.sin(a)
        y = s.side_y(x, z)
        rows = []
        for dr, dy in ((3.0, 0.6), (-1.0, 1.0), (-5.0, -1.5), (-6.0, -9.0), (-5.0, -42.0)):
            rows.append(np.column_stack([xc + (ra + dr) * np.cos(a), y + dy, zc + (ra + dr) * np.sin(a)]))
        parts.append(M.grid(np.stack(rows), flip=True))
    m = M.merge(parts)
    return M.merge([m, M.mirrored(m)])


def _liners(s: B.Shape) -> Array:
    parts = []
    for xc, ra, tr in ((s.xf, s.arch_f, s.track_f), (s.xr, s.arch_r, s.track_r)):
        zc = ra - 34
        y0, y1 = tr / 2 - 235, s.W / 2 - 34
        a = np.radians(np.linspace(-28, 208, 40))
        pr = np.stack([np.column_stack([xc + (ra + 12) * np.cos(a), np.full(40, y), zc + (ra + 12) * np.sin(a)]) for y in (y0, y1)])
        g = M.grid(pr)
        fan = np.column_stack([xc + (ra + 12) * np.cos(a), np.full(40, y0), zc + (ra + 12) * np.sin(a)])
        c = np.array([xc, y0, zc])
        tri = np.stack([np.repeat(c[None], 39, 0), fan[1:], fan[:-1]], 1)
        parts += [g, M.flipped(g), M.flat(tri), M.flat(tri[:, ::-1])]
    m = M.merge(parts)
    return M.merge([m, M.mirrored(m)])


def _mirrors(s: B.Shape) -> tuple[Array, Array, Array]:
    x = s.xw0 + 250
    z = float(s.belt(np.array([x]))[0]) + 52
    y = float(s.side_y(x, z - 58))
    a = np.linspace(0, 1, 14)
    # housing: a rounded shell, lofted from the front to the glass
    rows = []
    for u in a:
        k = math.sin(min(1.0, u * 1.25) * math.pi / 2) ** 0.62
        w, h = 104 * k, 66 * k
        q = M.rounded_rect(max(2 * w, 2), max(2 * h, 2), max(min(w, h) * 0.86, 0.5), 7)
        rows.append(np.column_stack([np.full(len(q), x + 24 + 118 * u + 0.18 * q[:, 0]), y + 118 + q[:, 0], z + 26 + q[:, 1] + 5 * u]))
    shell = M.grid(np.stack(rows), wrap_v=True)
    n = np.einsum("ij,ij->i", shell[:, :3] - np.array([x + 80, y + 118, z + 26]), shell[:, 3:]).mean()
    if n < 0:
        shell = M.flipped(shell)
    last = rows[-1]
    c = last.mean(0)
    tri = np.stack([np.repeat(c[None], len(last), 0), last, np.roll(last, -1, 0)], 1)
    glass = M.flat(np.concatenate([tri, tri[:, ::-1]]))
    arm = M.tube(M.smooth_path([(x + 60, y - 30, z - 32), (x + 62, y + 14, z - 20), (x + 74, y + 60, z + 4)], 12), np.linspace(24, 17, 12), 14, squash=0.55)
    return tuple(M.merge([q, M.mirrored(q)]) for q in (shell, glass, arm))


def _handles(s: B.Shape, doors: list[tuple[float, float]]) -> Array:
    parts = []
    for a, b in doors:
        xs = np.linspace(b - 210, b - 62, 14)
        z = np.interp(xs, [xs[0], xs[-1]], [0, 5]) + float(s.belt(np.array([b]))[0]) - 118
        y = s.side_y(xs, z)
        lift = 17 * np.sin(np.linspace(0, math.pi, 14)) ** 0.45
        parts.append(M.tube(np.column_stack([xs, y + lift, z]), 10.0, 12, squash=0.62))
    m = M.merge(parts)
    return M.merge([m, M.mirrored(m)])


def _wipers(s: B.Shape) -> Array:
    parts = []
    for y0, y1 in ((-0.02, -0.56), (0.50, 0.03)):
        ys = np.linspace(y0, y1, 26) * s.W / 2 * 1.25
        v = np.abs(ys) / (s.W / 2)
        x = s.xw0 + 58 + 175 * v ** 2.3 + 80 * np.abs(np.linspace(0, 1, 26) - 0.0) ** 1.2 * 0.3
        z = s.top_z(x, ys)
        parts.append(M.tube(np.column_stack([x, ys, z + 8]), 5.0, 8))
        parts.append(M.tube(np.column_stack([x - 14, ys, z + 17])[:18], np.linspace(9, 5, 18), 8, squash=0.6))
    return M.merge(parts)


def _lamps(s: B.Shape) -> tuple[Array, Array, Array, Array, Array]:
    """(front reflectors, projector lenses, front light signature, rear light bars, bezels)."""
    r0 = 0.52 * s.W
    lf = B.lamp_front(s)
    refl, lens, drl, bez = [], [], [], []

    def nose(u: Any, z: Any, depth: float, rear: bool = False) -> Array:
        """Point behind the skin at arc length u on the unrolled nose."""
        u, z = np.broadcast_arrays(np.asarray(u, float), np.asarray(z, float))
        a = u / r0
        cx = s.L - r0 if rear else r0
        sg = 1.0 if rear else -1.0
        lo, hi = np.zeros(u.size), np.full(u.size, s.W)
        for _ in range(24):
            m = (lo + hi) / 2
            q = np.column_stack([cx + sg * m * np.cos(a.ravel()), m * np.sin(a.ravel()), z.ravel()])
            i = s.f(q) < 0
            lo, hi = np.where(i, m, lo), np.where(i, hi, m)
        k = lo - depth
        return np.column_stack([cx + sg * k * np.cos(a.ravel()), k * np.sin(a.ravel()), z.ravel()])
    z0 = float(lf[:, 1].min())
    # pod behind the cover glass
    us = np.linspace(lf[:, 0].min() - 14, lf[:, 0].max() + 10, 30)
    zs = np.linspace(z0 - 16, float(lf[:, 1].max()) + 16, 8)
    U, Z = np.meshgrid(us, zs, indexing="ij")
    g = nose(U, Z, 62).reshape(30, 8, 3)
    bez += [M.grid(g), M.flipped(M.grid(g))]
    span = lf[:, 0].max() - lf[:, 0].min()
    for f_, r in ((0.33, 20), (0.60, 24)):
        u = lf[:, 0].min() + span * f_
        zc = float(np.interp(f_, [0.0, 0.3, 0.56, 1.0], [-22.0, -11.0, 0.0, 30.0])) + s.H * 0.468
        c = nose(u, zc, 52)[0]
        fr = M.frame(c, (-1, 0.10, 0.0), (0, 1, 0))
        refl.append(M.xform(M.lathe([(r * 1.18, 0), (r * 1.18, 16), (r * 1.05, 18), (r * 1.0, 12), (r * 0.98, 0)], 36), fr))
        prof = [(r * math.cos(a), 6 + 15 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 9)]
        lens.append(M.xform(M.lathe(prof, 32, 60), fr))
    k = np.linspace(0.03, 0.985, 26)
    ub = lf[:, 0].min() + span * k
    zb = np.interp(k, np.linspace(0, 1, 5), [z0 + 22, z0 + 9, z0 + 14, z0 + 44, z0 + 84])
    drl.append(M.tube(nose(ub, zb, 15), 5.2, 10))
    lr = B.lamp_rear(s)
    sp = lr[:, 0].max() - lr[:, 0].min()
    zr0, zr1 = lr[:, 1].min(), lr[:, 1].max()
    tl = []
    for f0, f1, za, zb_, r in ((0.05, 0.94, 0.72, 0.80, 5.5), (0.05, 0.86, 0.36, 0.30, 5.5), (0.10, 0.70, 0.54, 0.56, 9.0)):
        u = lr[:, 0].min() + sp * np.linspace(f0, f1, 24)
        tl.append(M.tube(nose(u, zr0 + (zr1 - zr0) * np.linspace(za, zb_, 24), 17, True), r, 10))
    ub = np.linspace(-0.40 * s.W / 2, 0.40 * s.W / 2, 40)
    tl.append(M.tube(nose(ub, np.full(40, float(lr[:, 1].mean()) + 2), 13, True), 5.0, 8))
    us = np.linspace(lr[:, 0].min() - 12, lr[:, 0].max() + 10, 26)
    U, Z = np.meshgrid(us, np.linspace(zr0 - 14, zr1 + 14, 6), indexing="ij")
    g = nose(U, Z, 44, True).reshape(26, 6, 3)
    bez += [M.grid(g), M.flipped(M.grid(g))]
    ub = np.linspace(-0.43 * s.W / 2, 0.43 * s.W / 2, 30)
    U, Z = np.meshgrid(ub, float(lr[:, 1].mean()) + np.array([-14, 2, 18]), indexing="ij")
    g = nose(U, Z, 30, True).reshape(30, 3, 3)
    mid = [M.grid(g), M.flipped(M.grid(g))]

    def both(q: list[Array]) -> Array:
        a = M.merge(q)
        return M.merge([a, M.mirrored(a)])
    return both(refl), both(lens), both(drl), both(tl), M.merge([both(bez)] + mid)


def _plate(s: B.Shape, sk: Any, rear: bool) -> Array:
    z = getattr(sk, "plate_z", s.H * 0.45) if rear else s.H * 0.468 - 97
    sg = 1.0 if rear else -1.0
    y = np.linspace(-250, 250, 25)                       # the plate follows the curve of the bumper
    t_ = np.clip((250 - np.abs(y)) / 8.0, 0.0, 1.0)
    hz = 52.0 - 6.0 * (1 - np.sqrt(1 - (1 - t_) ** 2))
    xs = [np.array([float(s.front_x(float(v), z + q, rear)) for v in y]) for q in (40.0, -40.0)]
    xm = (xs[0] + xs[1]) / 2
    xm = xm.max() - 0.86 * (xm.max() - xm) if sg > 0 else xm.min() + 0.86 * (xm - xm.min())
    tilt = (xs[0] - xs[1]) / 80.0

    def edge(o: float, q: float) -> Array:
        return np.column_stack([xm + sg * o + tilt * q * hz, y, z + q * hz])
    ring = [edge(9, 1), edge(9, -1), edge(1, -1), edge(1, 1), edge(9, 1)]
    out = M.merge([M.grid(np.stack([ring[i], ring[i + 1]], 1)) for i in range(4)])
    c = out[:, 0] * out[:, 3]
    front = np.abs(out[:, 3]) > 0.7
    if (c[front] * sg).sum() < 0 and (out[front, 3] * sg).mean() < 0:
        out = M.flipped(out)
    return out


def _exhaust_tips(s: B.Shape, twin: bool) -> Array:
    z = float(s.bottom(np.array([s.L - 80.0]))[0]) + 34
    parts = []
    for y in ((-1, 1) if twin else (1,)):
        yy = y * s.W * 0.30
        x = float(s.front_x(yy, z + 50, True))
        t = M.lathe([(36, -150), (40, -146), (40, -4), (37, 0), (33, -4), (33, -146)], 32)
        q = M.xform(t, T(x + 6, yy, z) @ R("y", 90))
        parts.append(q)
    return M.merge(parts)


def _underbody(s: B.Shape) -> Array:
    x = np.linspace(110, s.L - 110, 40)
    w = np.minimum(s.half_width(x, np.full(40, s.clr + 60.0)) - 60, 1e9)
    for xc, ra, tr in ((s.xf, s.arch_f, s.track_f), (s.xr, s.arch_r, s.track_r)):
        w = np.where(np.abs(x - xc) < ra + 20, np.minimum(w, tr / 2 - 215), w)
    z = s.bottom(x) + 14
    rows = np.stack([np.column_stack([x, k * w, z + 0 * abs(k)]) for k in np.linspace(-1, 1, 7)])
    g = M.grid(rows)
    return M.merge([g, M.flipped(g)])


def _interior(s: B.Shape, two: bool) -> dict[str, Array]:
    """Floor tub, dashboard, steering wheel, seats."""
    zf = s.clr + 110
    zb = float(s.belt(np.array([s.xw1]))[0])
    hw = float(s.cabin_width(np.array([s.xw1 + 200.0]), np.array([zb]))[0]) - 70
    x0, x1 = s.xw0 + 60, min(s.xb1 - 120, s.xr - s.arch_r - 50)
    trim, seat, wheel = [], [], []
    trim.append(M.xform(M.rbox(x1 - x0, 2 * hw, 30, 40), T((x0 + x1) / 2, 0, zf)))
    for sg in (-1, 1):
        trim.append(M.xform(M.rbox(x1 - x0 - 120, 26, zb - zf - 40, 10), T((x0 + x1) / 2 + 40, sg * (hw + 6), (zf + zb) / 2 - 10)))
    dash = [(x0 - 60, zb - 40), (x0 + 60, zb + 4), (x0 + 260, zb + 12), (x0 + 372, zb - 14), (x0 + 392, zb - 70), (x0 + 350, zb - 190), (x0 + 250, zb - 260),
            (x0 + 40, zb - 330)]
    trim.append(M.xform(M.extrude(np.array(dash), 2 * hw, 22), M.frame((0, hw, 0), (0, -1, 0), (1, 0, 0)) @ np.eye(4)))
    trim.append(M.xform(M.rbox(760, 210, 230, 40, 18), T(x0 + 760, 0, zf + 120)))
    xe = min(s.xb1 - 60, s.L - 260)
    if xe > x1 + 60:
        wi = min(s.track_r / 2 - 250, hw)
        trim.append(M.xform(M.rbox(xe - x1 + 40, 2 * wi, 30, 30), T((x1 + xe) / 2, 0, zf + 250)))
    # steering wheel on the left (+y is the left side when looking forward along -x … the driver's side here)
    dy = -hw * 0.50
    cx, cz = x0 + 500, zb - 34
    fr = M.frame((cx, dy, cz), (0.90, 0, 0.36), (0, 1, 0))
    wheel += [M.xform(M.torus(182, 15, 56, 14), fr), M.xform(M.xform(M.sphere(62, 28), S(1.0, 0.86, 0.42)), fr @ T(0, 0, -4))]
    for a in (0, 180, 270):
        c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
        wheel.append(M.xform(M.tube(np.array([(50 * c, 50 * s_, 0), (178 * c, 178 * s_, 0)]), 12, 10, squash=1.0), fr))
    wheel.append(M.rod((cx - 20, dy, cz - 8), (x0 + 330, dy, cz - 78), 34, 4, 20))

    def one_seat(x: float, y: float, w: float, h: float) -> list[Array]:
        q = []
        cush = M.xform(M.extrude(M.rounded_rect(500, w, 60, 5), 120, 42), T(x, y, zf + 190) @ R("y", -7))
        back = M.xform(M.extrude(M.rounded_rect(h, w * 0.96, 90, 6), 110, 44), M.frame((x + 248, y, zf + 290), (-0.95, 0, 0.32), (0.32, 0, 0.95)) @ T(h * 0.46, 0, -60))
        head = M.xform(M.extrude(M.rounded_rect(170, w * 0.50, 50, 6), 92, 36), M.frame((x + 248, y, zf + 290), (-0.95, 0, 0.32), (0.32, 0, 0.95)) @ T(h + 105, 0, -50))
        q += [cush, back, head]
        for k in (-1, 1):
            q.append(M.xform(M.extrude(M.rounded_rect(h * 0.72, 74, 34, 5), 118, 32), M.frame((x + 248, y, zf + 290), (-0.95, 0, 0.32), (0.32, 0, 0.95)) @
                             T(h * 0.42, k * w * 0.43, -34)))
        return q
    hs = min(590.0, (s.H - zf - 300) * 0.80)
    xs = x0 + 830
    for y in (-hw * 0.50, hw * 0.50):
        seat += one_seat(xs, y, min(500.0, hw * 0.86), hs)
    if not two and s.xb1 - xs > 1100:
        for y in (-hw * 0.50, hw * 0.50):
            seat += one_seat(min(xs + 830, s.xr - 120), y, hw * 0.98, hs * 0.92)
    return {"trim": M.merge(trim), "seat": M.merge(seat), "wheel": M.merge(wheel)}


def _wing(d: Any, s: B.Shape) -> tuple[Array, Array]:
    chord = max(180.0, min(420.0, d.aero.wing_area * 1e6 / (s.W * 0.86)))
    span = s.W * 0.86
    u = np.concatenate([np.linspace(1, 0, 22) ** 1.6, np.linspace(0, 1, 22)[1:] ** 1.6])
    yt = 0.6 * (0.2969 * np.sqrt(u) - 0.126 * u - 0.3516 * u ** 2 + 0.2843 * u ** 3 - 0.1036 * u ** 4)
    sg = np.concatenate([np.ones(22), -np.ones(21)])
    camb = -0.09 * 4 * u * (1 - u)
    foil = np.column_stack([(u - 0.3) * chord, (camb + sg * yt) * chord])
    foil = foil[:-1]
    x, z = s.L * 0.945, max(float(np.interp(s.L * 0.945, s.xs, s.zt)) + 210, s.H * 0.80)
    a = d.aero.wing_angle
    fr = T(x, span / 2, z) @ R("y", -a) @ M.frame((0, 0, 0), (0, -1, 0), (1, 0, 0))
    main = M.xform(M.extrude(foil, span, 1.0), fr)
    ends = []
    for sgn in (-1, 1):
        ends.append(M.xform(M.extrude(M.rounded_rect(chord * 1.12, 150, 30), 8, 2), T(x + chord * 0.18, sgn * span / 2 + 4, z - 22) @ M.frame((0, 0, 0), (0, -1, 0), (1, 0, 0))))
        y = sgn * span * 0.28
        zb = float(s.top_z(x + 10, y))
        neck = np.array([(x - 60, zb - 20), (x + 90, zb - 20), (x + 70, z - 4), (x - 30, z - 4)])
        ends.append(M.xform(M.extrude(neck - [x, 0], 12, 3), T(x, y + 6, 0) @ M.frame((0, 0, 0), (0, -1, 0), (1, 0, 0))))
    return main, M.merge(ends)


def body_nodes(d: Any, m: Array | None = None, alpha: float = 1.0, fine: bool = True, interior: bool = True, bd: Any = None) -> tuple[list[Node], Any]:
    """Painted shell with everything fixed to it; returns the nodes and the skin record for :class:`Look`."""
    bd = bd or B.get(d, fine)
    s, sk = bd.shape, bd.skin
    m = np.eye(4) if m is None else m
    k = bd.sig
    mat = paint(d)
    if alpha < 1.0:
        g = Mat(tuple(0.45 * c + 0.26 for c in mat.color), 0.1, 0.25, 0.0, alpha)
        ns = [Node(("body", k, bd.fine), bd.mesh, g, m, "", skin="ghost", pick=False, shadow=False)]
        return ns, sk
    twin = d.induction.kind == "turbo" or d.engine.cylinders >= 6
    two = d.body.style in ("coupe", "roadster")
    lam = ("lamps", k)

    def L(i: int) -> Any:
        return lambda: _memo(lam, lambda: _lamps(s))[i]

    def I_(q: str) -> Any:
        return lambda: _memo(("int", k), lambda: _interior(s, two))[q]

    def mi(i: int) -> Any:
        return lambda: _memo(("mir", k), lambda: _mirrors(s))[i]
    ns = [
        Node(("body", k, bd.fine), bd.mesh, mat, m, "profile", skin="body"),
        Node(("lips", k), lambda: _arch_lips(s), PLASTIC if d.body.style in ("suv", "pickup") else mat, m, "profile"),
        Node(("liners", k), lambda: _liners(s), Mat((0.012, 0.012, 0.013), 0, 0.9), m, "profile"),
        Node(("under", k), lambda: _underbody(s), Mat((0.02, 0.02, 0.022), 0, 0.85), m, "profile"),
        Node(("mirr", k, 0), mi(0), mat, m, "profile"), Node(("mirr", k, 1), mi(1), CHROME, m, "profile"),
        Node(("mirr", k, 2), mi(2), PLASTIC, m, "profile"),
        Node(("handles", k), lambda: _handles(s, getattr(sk, "doors", [])), mat, m, "profile"),
        Node(("wipers", k), lambda: _wipers(s), PLASTIC, m, "profile"),
        Node(("lamp", k, 0), L(0), REFLECTOR, m, "profile"), Node(("lamp", k, 1), L(1), Mat((0.30, 0.36, 0.42), 0.9, 0.04, 1.0, emit=0.6), m, "profile"),
        Node(("lamp", k, 2), L(2), HEADLIGHT, m, "profile"), Node(("lamp", k, 3), L(3), TAILLIGHT, m, "profile"),
        Node(("lamp", k, 4), L(4), Mat((0.018, 0.019, 0.021), 0.4, 0.35), m, "profile"),
        Node(("plate", k, 0), lambda: _plate(s, sk, False), Mat((0.80, 0.80, 0.78), 0, 0.4), m, "profile"),
        Node(("plate", k, 1), lambda: _plate(s, sk, True), Mat((0.80, 0.80, 0.78), 0, 0.4), m, "profile"),
        Node(("tips", k, twin), lambda: _exhaust_tips(s, twin), CHROME, m, "exhaust_port"),
    ]
    if interior:
        ns += [Node(("int", k, "trim"), I_("trim"), TRIM_IN, m, "car", pick=False),
               Node(("int", k, "seat"), I_("seat"), Mat((0.055, 0.050, 0.047), 0.0, 0.55, kind=2), m, "car", pick=False),
               Node(("int", k, "wheel"), I_("wheel"), LEATHER, m, "steering_wheel", pick=False)]
    if d.aero.wing:
        wk = ("wing", k, d.aero.wing_angle, d.aero.wing_area)
        ns += [Node(wk + (0,), lambda: _memo(wk, lambda: _wing(d, s))[0], Mat((0.02, 0.021, 0.023), 0.1, 0.3, 0.8, kind=5), m, "wing"),
               Node(wk + (1,), lambda: _memo(wk, lambda: _wing(d, s))[1], PLASTIC, m, "wing")]
    ns.append(Node(("body", k, bd.fine), bd.mesh, PLASTIC, m, "profile", skin="glass", pick=False))
    return ns, sk


_mem: dict[Any, Any] = {}


def _memo(k: Any, f: Any) -> Any:
    if k not in _mem:
        if len(_mem) > 80:
            _mem.clear()
        _mem[k] = f()
    return _mem[k]


_texts: dict[str, Any] = {}


def with_text(sk: Any, d: Any) -> Any:
    """Attach the sidewall lettering of the front tyre size."""
    size = str(d.tyres.front).upper()
    if size not in _texts:
        _texts[size] = B.tyre_text(size)
    sk.text, sk.text_version = _texts[size], size
    return sk


def text_only(d: Any) -> Any:
    """Skin record for scenes with a tyre but no body."""
    ts = C.safe_tyre(d.tyres.front)
    sk = B.Skin("none", (1, 1, 1, 1), (0, 0, 1, 1), (0, 0, 0, 0), (0, 0, 1e9, 0), None, None, ts.diameter / 2, ts.rim * 12.7)
    return with_text(sk, d)


def wheel_places(d: Any) -> list[tuple[bool, int, tuple[float, float, float]]]:
    b = d.body
    tf, tr = C.safe_tyre(d.tyres.front), C.safe_tyre(d.tyres.rear)
    xr = b.front_overhang + b.wheelbase
    return [(True, 1, (b.front_overhang, b.track_front / 2, tf.diameter / 2)), (True, -1, (b.front_overhang, -b.track_front / 2, tf.diameter / 2)),
            (False, 1, (xr, b.track_rear / 2, tr.diameter / 2)), (False, -1, (xr, -b.track_rear / 2, tr.diameter / 2))]


def car_nodes(d: Any, wheel_angle: float = 0.0, steer: tuple[float, float] = (0.0, 0.0), body: Array | None = None, alpha: float = 1.0,
              fine: bool = True, wheels: bool = True, bd: Any = None) -> tuple[list[Node], Any]:
    """The whole outside of the car.  ``steer`` = angles of the left (+y) and right front wheels, degrees."""
    ns, sk = body_nodes(d, body, alpha, fine, bd=bd)
    if wheels:
        for front, side, c in wheel_places(d):
            st = (steer[0] if side > 0 else steer[1]) if front else 0.0
            ns = wheel_nodes(d, front, T(*c), side, wheel_angle, steer=st) + ns
    return ns, with_text(sk, d)


