"""Suspension, steering, brake hydraulics and the assembled running gear as renderer nodes.
Car axes: x rearwards from the front bumper, y sideways, z up from the road."""
from __future__ import annotations

import math
from typing import Any, Callable, Sequence

import numpy as np

from ...core import chassis as C
from . import car as K
from . import drive as DR
from . import engine as EN
from . import mesh as M
from . import parts as PT
from .mesh import R, S, T
from .render import (ALU, BLACK_OXIDE, CAST_ALU, CHROME, DARK_STEEL, PLASTIC, POLISHED, RUBBER, SPRING_BLUE, STEEL,
                     ZINC, Mat, Node)

Array = np.ndarray
ARM = Mat((0.50, 0.51, 0.52), 0.95, 0.42, kind=3)
BLACK_PAINT = Mat((0.026, 0.027, 0.030), 0.3, 0.40, 0.25)
DAMPER = Mat((0.70, 0.44, 0.02), 0.3, 0.30, 0.8)
FLUID_PIPE = Mat((0.62, 0.35, 0.16), 1.0, 0.32)


def _r1(*a: float) -> tuple:
    return tuple(round(float(v), 1) for v in a)


def link(p0: Sequence[float], p1: Sequence[float], r: float, mat: Mat, pid: str, eye: float = 0.0, joints: bool = True, axis: Sequence[float] = (1, 0, 0)) -> list[Node]:
    """A bar between two points with rubber-bushed eyes."""
    a, b = np.asarray(p0, float), np.asarray(p1, float)
    ln = float(np.linalg.norm(b - a))
    eye = eye or r * 1.9
    f = M.frame(a, b - a, axis)

    def bar() -> Array:
        z = np.linspace(eye * 0.7, ln - eye * 0.7, 12)
        rr = r * (1 + 0.35 * np.abs(np.linspace(-1, 1, 12)) ** 6)
        p = [M.tube(np.column_stack([0 * z, 0 * z, z]), rr, 18)]
        ringm = M.xform(M.ring_extrude(M.circle(eye, 32), M.circle(eye * 0.70, 32), r * 2.3, 1.5, -r * 1.15), R("y", 90))
        p += [ringm, M.xform(ringm, T(0, 0, ln))]
        return M.merge(p)
    out = [Node(("link", r, eye, round(ln, 1)), bar, mat, f, pid)]
    if joints:
        def bush() -> Array:
            q = M.xform(M.ring_extrude(M.circle(eye * 0.70, 28), M.circle(eye * 0.34, 28), r * 2.8, 1.0, -r * 1.4), R("y", 90))
            return M.merge([q, M.xform(q, T(0, 0, ln))])

        def pin() -> Array:
            q = M.merge([M.xform(M.cyl(eye * 0.34, r * 4.4, 1, seg=18), T(0, 0, -r * 2.2)), M.xform(M.bolt(eye * 0.62), T(0, 0, r * 1.6))])
            q = M.xform(q, R("y", 90))
            return M.merge([q, M.xform(q, T(0, 0, ln))])
        out += [Node(("linkb", r, eye, round(ln, 1)), bush, RUBBER, f, pid), Node(("linkp", r, eye, round(ln, 1)), pin, ZINC, f, pid)]
    return out


def a_arm(inner: Sequence[float], outer: Sequence[float], half: float, th: float, mat: Mat, pid: str) -> list[Node]:
    """Wishbone: two bushes at the inner pivot (spread ±half along x), ball joint at the outer end."""
    a, b = np.asarray(inner, float), np.asarray(outer, float)
    ln = float(np.linalg.norm(b - a))
    y = (b - a) / ln
    f = np.eye(4)
    f[:3, 0], f[:3, 1], f[:3, 2], f[:3, 3] = (1, 0, 0), y, np.cross((1, 0, 0), y), a
    if f[2, 2] < 0:
        f[:3, 0] *= -1
        f[:3, 2] *= -1
    h = half

    def arm() -> Array:
        w = 30.0
        o = np.array([(-h - 17, -6), (-h + 17, -6), (-h + 26, ln * 0.20), (-22, ln * 0.58), (22, ln * 0.58), (h - 26, ln * 0.20), (h - 17, -6), (h + 17, -6),
                      (h + 6, ln * 0.34), (w + 4, ln * 0.86), (w, ln + 4), (w * 0.5, ln + 20), (-w * 0.5, ln + 20), (-w, ln + 4), (-w - 4, ln * 0.86), (-h - 6, ln * 0.34)])
        p = [M.extrude(o, th, th * 0.30, 40, -th / 2)]
        for s in (-1, 1):
            p.append(M.xform(M.ring_extrude(M.circle(25, 36), M.circle(18, 36), 46, 2, -23), T(s * h, 0, 0) @ R("y", 90)))
            p.append(M.extrude(np.array([(s * (h + 2), ln * 0.14), (s * (h - 9), ln * 0.14), (s * 13, ln * 0.70), (s * 24, ln * 0.70)]), 7, 2, 40, th / 2 - 2))
        p.append(M.xform(M.cyl(24, th + 10, 3), T(0, ln, -th / 2 - 5)))
        return M.merge(p)

    def bush() -> Array:
        return M.merge([M.xform(M.ring_extrude(M.circle(18, 30), M.circle(8, 30), 50, 2, -25), T(s * h, 0, 0) @ R("y", 90)) for s in (-1, 1)])

    def bolts() -> Array:
        return M.merge([M.xform(M.merge([M.xform(M.cyl(7.6, 74, 1), T(0, 0, -37)), M.xform(M.bolt(15), T(0, 0, 30))]), T(s * h, 0, 0) @ R("y", 90 * s)) for s in (-1, 1)])
    k = _r1(ln, h, th)
    return [Node(("aarm", k), arm, mat, f, pid), Node(("aarmb", k), bush, RUBBER, f, pid), Node(("aarmp", k), bolts, ZINC, f, pid),
            Node(("ball", 15), lambda: PT.ball_joint(15), POLISHED, f @ T(0, ln, th / 2 + 7), pid)]


def coilover(lo: Sequence[float], hi: Sequence[float], r: float, wire: float, coils: float, body_frac: float = 0.52, free: float = 0.0, strut: bool = False) -> list[Node]:
    """Damper with its spring between two points."""
    a, b = np.asarray(lo, float), np.asarray(hi, float)
    ln = float(np.linalg.norm(b - a))
    f = M.frame(a, b - a, (1, 0, 0))
    ref = free or ln
    lb = ref * body_frac
    seat = lb * (0.66 if strut else 0.40)
    rb = r * (0.42 if strut else 0.44)
    s0, s1 = seat + 6, ln - 26
    n = ref - 26 - seat - 6
    pid = "strut" if strut else "damper"
    return [Node(("db", _r1(rb, lb)), lambda: PT.damper_body(rb, lb), BLACK_PAINT if strut else DAMPER, f, pid),
            Node(("dr", _r1(ref)), lambda: M.cyl(rb * 0.42, ref * 0.62, 1), CHROME, f @ T(0, 0, ln - ref * 0.62), "damper"),
            Node(("db2", _r1(rb)), lambda: PT.bellows(rb * 0.80, 74, 6), RUBBER, f @ T(0, 0, ln - 98), "damper"),
            Node(("ss", _r1(r)), lambda: PT.spring_seat(r), DARK_STEEL, f @ T(0, 0, seat), "spring"),
            Node(("tm", _r1(r)), lambda: PT.top_mount(r * 0.98), DARK_STEEL, f @ T(0, 0, ln - 28), pid),
            Node(("cs", _r1(r, wire, n, coils)), lambda: M.spring(r, wire, n, coils, 14, 28), SPRING_BLUE, f @ T(0, 0, s0) @ S(1, 1, (s1 - s0) / n), "spring")]


def _knuckle(lo: Array, uo: Array, hub: Array, side: int, arm_x: float, strut: bool) -> Array:
    """Upright: a forged column between the ball joints with the bearing housing and the steering arm."""
    p = []
    d = uo - lo
    mid = lo + d * 0.45
    path = M.smooth_path([lo + d * 0.02, lo + d * 0.22 + [0, side * 10, 0], mid + [0, side * 16, 0], lo + d * 0.75 + [0, side * 8, 0], uo], 24)
    rr = np.interp(np.linspace(0, 1, 24), [0, 0.15, 0.45, 0.8, 1], [22, 24, 33, 24, 26 if strut else 20])
    p.append(M.tube(path, rr, 22, squash=1.25))
    f = M.frame((hub[0], hub[1] - side * 66, hub[2]), (0, side, 0), (1, 0, 0))
    p.append(M.xform(M.lathe([(30, -14), (62, -14), (66, -10), (66, 16), (58, 24), (30, 24), (30, -14)], 56, 25), f))
    p.append(M.tube(np.array([mid + [0, side * 12, 0], [hub[0], hub[1] - side * 62, hub[2]]]), 36, 22))
    e = np.array([hub[0] + arm_x, hub[1] - side * 78, hub[2] - 34])
    p.append(M.tube(M.smooth_path([[hub[0] + arm_x * 0.22, hub[1] - side * 62, hub[2] - 14], [hub[0] + arm_x * 0.65, hub[1] - side * 64, hub[2] - 30], e], 12), np.linspace(20, 14, 12), 16))
    for q in (-1, 1):
        p.append(M.tube(np.array([[hub[0] + 20, hub[1] - side * 62, hub[2] + q * 30], [hub[0] + 104, hub[1] - side * 66, hub[2] + q * 46]]), 11, 12))
    return M.merge(p)


def front_corner(d: Any, w: Sequence[float], side: int, travel: float = 0.0, steer: float = 0.0, angle: float = 0.0, wheel: bool = True, camber: bool = True,
                 pose: Any = None, tie: bool = True, tyre: bool = True, rack_shift: float = 0.0) -> list[Node]:
    """One front corner; ``w`` = wheel centre at rest.  The linkage solution from the core is moved onto it."""
    s = d.suspension
    ps0 = C.wishbone_pose(d, 0.0)
    ps = pose or C.wishbone_pose(d, travel)
    half = d.body.track_front / 2
    hz0 = (ps0.lower_outer[1] + ps0.upper_outer[1]) / 2 - 40
    hy0 = (ps0.lower_outer[0] + ps0.upper_outer[0]) / 2 + 110
    dy, dz = abs(w[1]) - hy0, w[2] - hz0
    del half

    def P(q: Sequence[float]) -> Array:
        return np.array([w[0], side * (q[0] + dy), q[1] + dz])
    lo, uo, li, ui = (P(q) for q in (ps.lower_outer, ps.upper_outer, ps.lower_inner, ps.upper_inner))
    hub = np.array([w[0], side * ((ps.lower_outer[0] + ps.upper_outer[0]) / 2 + 110 + dy), (ps.lower_outer[1] + ps.upper_outer[1]) / 2 - 40 + dz])
    ns: list[Node] = []
    strut = s.front_type == "macpherson"
    lo_ = lo + [0, -side * 10, 0]
    ns += a_arm(li, lo_, 118, 25, ARM, "lower_arm")
    st = T(*lo_) @ R(uo - lo_, steer * 1.0) @ T(*-lo_)
    kn = _r1(*(uo - lo_), *(hub - lo_), side, strut)
    ns.append(Node(("kn", kn), lambda lo_=lo_, uo=uo, hub=hub: M.xform(_knuckle(lo_, uo, hub, side, 128.0, strut), T(*-lo_)), ARM, st @ T(*lo_), "upright"))
    if strut:
        ps_u = P(ps0.upper_outer)
        free = float(np.linalg.norm(P(ps0.upper_inner) - ps_u))
        ns += coilover(uo, ui, 68, 6.4, 5.6, 0.60, free, True)
    else:
        ns += a_arm(ui, uo, 92, 18, ARM, "upper_arm")
        q = np.array(ps.lower_inner) + (np.array(ps.lower_outer) - np.array(ps.lower_inner)) * 0.66
        q0 = np.array(ps0.lower_inner) + (np.array(ps0.lower_outer) - np.array(ps0.lower_inner)) * 0.66
        top = (q0[0] - 66, 740.0)
        ns += coilover(P(q) + [-0, 0, 26], P(top), 56, 6.0, 7.5, 0.50, float(np.linalg.norm(P(top) - P(q0) - [0, 0, 26])))
    # hub flange and stub axle
    hf = M.frame(hub, (0, side, 0), (0, 0, 1))
    ns.append(Node(("hubf", 1), lambda: M.merge([M.lathe([(0, -70), (28, -70), (28, -34), (40, -32), (74, -8), (74, 4), (32, 4), (31, 18), (0, 18)], 48, 25)]), STEEL, st @ hf @ R("z", math.degrees(angle)), "upright"))
    if tie:
        e = (st @ np.array([hub[0] + 128, hub[1] - side * 78, hub[2] - 34, 1.0]))[:3]
        inn = np.array([w[0] + 128, side * (abs(li[1]) + 6) + rack_shift, li[2] + 58 + s.tie_rod_offset])
        ns.append(Node(("tr", _r1(np.linalg.norm(e - inn))), lambda ln=float(np.linalg.norm(e - inn)): M.merge([M.cyl(8, ln, 1), M.xform(M.extrude(M.circle(13, 6), 26, 2, 10), T(0, 0, ln - 74)),
                       M.xform(PT.ball_joint(15), T(0, 0, ln)), M.xform(M.cyl(11, 40, 2), T(0, 0, ln - 48))]), ZINC, M.frame(inn, e - inn), "tie_rod"))
    # anti-roll bar link
    a1 = lo_ + (li - lo_) * 0.34 + [-46, 0, 14]
    a2 = a1 + [-10, -side * 14, 150]
    ns += link(a1, a2, 6.0, BLACK_OXIDE, "arb", 12, False)
    if wheel:
        cam = (ps.camber if camber else 0.0)
        ns += K.wheel_nodes(d, True, st @ T(*hub) @ R("x", -cam * side), side, angle, tyre=tyre)
    return ns


def arb(y0: float, x0: float, z0: float, xe: float, ze: float, r: float, m: Array | None = None, twist: float = 0.0) -> list[Node]:
    """Anti-roll bar: straight across, bent arms to the drop links."""
    y = y0
    p = [(xe, -y, ze - twist), (x0 + (xe - x0) * 0.25, -y + 12, z0), (x0, -y + 70, z0), (x0, 0, z0), (x0, y - 70, z0), (x0 + (xe - x0) * 0.25, y - 12, z0), (xe, y, ze + twist)]
    k = _r1(*np.asarray(p).ravel(), r)
    mm = np.eye(4) if m is None else m
    return [Node(("arb", k), lambda: M.tube(M.smooth_path(p, 80), r, 16), Mat((0.03, 0.20, 0.09), 0.3, 0.34, 0.6), mm, "arb"),
            Node(("arbb", _r1(y, x0, z0, r)), lambda: M.merge([M.xform(M.rbox(34, 36, 40, 9, 3), T(x0, s * (y * 0.55), z0)) for s in (-1, 1)]), RUBBER, mm, "arb")]


def rack_nodes(xc: float, y: float, z: float, shift: float, sw: float, column: bool = True) -> list[Node]:
    """Steering rack: housing, toothed bar, bellows, pinion with column."""
    fr = T(xc, 0, z) @ R("x", -90)                      # local z -> +y
    hl = y * 0.62
    ns = [Node(("rackh", _r1(hl)), lambda: M.lathe([(0, -hl), (27, -hl), (30, -hl + 6), (30, -hl * 0.4), (26, -hl * 0.36), (26, hl * 0.6), (30, hl * 0.64), (30, hl - 6), (27, hl), (0, hl)], 40, 25), CAST_ALU, fr, "rack"),
          Node(("rackb", _r1(y)), lambda: M.xform(M.cyl(12.5, 2 * y, 1), T(0, 0, -y)), POLISHED, fr @ T(0, 0, shift), "rack"),
          ]
    for s in (-1, 1):
        ln = y - hl + s * shift
        ns.append(Node(("rackbel", _r1(y - hl)), lambda: PT.bellows(27, y - hl, 9), RUBBER, fr @ T(0, 0, s * hl) @ (np.eye(4) if s > 0 else R("x", 180)) @ S(1, 1, max(ln, 20) / (y - hl)), "rack"))
    py = -y * 0.36
    ax = np.array([0.42, -0.12, 1.0])
    ax /= np.linalg.norm(ax)
    pf = M.frame((xc + 6, py, z), ax, (1, 0, 0))
    ns += [Node(("pinh", 1), lambda: M.lathe([(0, -46), (24, -46), (32, -38), (32, 34), (25, 44), (25, 78), (18, 84), (0, 84)], 40, 25), CAST_ALU, pf, "rack"),
           Node(("epas", 1), lambda: M.merge([M.xform(M.lathe([(0, 0), (36, 0), (40, 5), (40, 88), (32, 96), (0, 96)], 40, 25), R("y", 90))]), BLACK_PAINT, pf @ T(14, 0, 22), "rack")]
    if column:
        ns.append(Node(("col", 1), lambda: M.merge([M.cyl(11, 420, 1), M.xform(M.cyl(17, 60, 3), T(0, 0, 80)), M.xform(M.cyl(17, 60, 3), T(0, 0, 330))]), STEEL, pf @ R("z", sw) @ T(0, 0, 80), "rack"))
    return ns


# ------------------------------------------------------------------ rear axles
def rear_axle(d: Any, xc: float, z0: float, on: Callable[[float, float, float], Array], dz: tuple[float, float] = (0.0, 0.0), angle: float = 0.0, wheels: bool = True,
              twist: float = 0.0, tyre: bool = True) -> list[Node]:
    """Rear suspension; ``on(x, y, z)`` moves a body-fixed point with the body, ``dz`` = travel of the left/right wheel."""
    s = d.suspension
    ht = d.body.track_rear / 2
    kind = s.rear_type
    ns: list[Node] = []
    hubs = {q: np.array([xc, q * ht, z0 + dz[0 if q > 0 else 1]]) for q in (-1, 1)}
    for q in (1, -1):
        h = hubs[q]
        inner = h[1] - q * 92
        hf = M.frame(h, (0, q, 0), (0, 0, 1))
        ns.append(Node(("rhub", 1), lambda: M.lathe([(0, -92), (34, -92), (56, -84), (58, -52), (40, -40), (74, -10), (74, 4), (32, 4), (31, 18), (0, 18)], 48, 25), CAST_ALU, hf, "upright"))
        if kind == "torsion_beam":
            piv = on(xc - 430, q * (ht - 175), z0 + 38)
            mid = np.array([xc - 210, q * (ht - 150), z0 + 6 + dz[0 if q > 0 else 1] * 0.5])
            pts = [piv, mid, np.array([h[0], inner, h[2]])]
            k = _r1(*(pts[0] - h), *(pts[1] - h), q)
            ns.append(Node(("tarm", k), lambda pts=pts, h=h: M.xform(M.tube(M.smooth_path(pts, 24), np.linspace(30, 40, 24), 20, squash=1.25), T(*-h)), BLACK_PAINT, T(*h), "torsion_beam"))
            ns.append(Node(("tbush", 1), lambda: M.xform(M.merge([M.ring_extrude(M.circle(42, 36), M.circle(33, 36), 62, 2, -31), M.ring_extrude(M.circle(14, 36), M.circle(7, 36), 72, 1, -36)]), R("x", 90)), DARK_STEEL, T(*piv), "torsion_beam"))
            ns.append(Node(("tbushr", 1), lambda: M.xform(M.ring_extrude(M.circle(33, 36), M.circle(14, 36), 58, 2, -29), R("x", 90)), RUBBER, T(*piv), "torsion_beam"))
        elif kind == "multilink":
            for nm, (x0, y0, zz, x1, y1, z1, r) in {"a": (-40, 0, 128, -90, -330, 150, 10), "b": (60, 0, 110, 90, -300, 128, 10), "c": (70, 0, -66, 120, -420, -54, 15), "t": (-110, 0, -20, -130, -340, -10, 8.5)}.items():
                p0 = np.array([h[0] + x0, inner, h[2] + zz])
                p1 = on(xc + x1, q * ht + q * y1, z0 + z1)
                ns += link(p0, p1, r, ARM if nm != "t" else ZINC, "multilink")
            p1 = on(xc - 430, q * (ht - 170), z0 - 6)
            ns += link(np.array([h[0] - 60, inner, h[2] - 30]), p1, 15, ARM, "multilink", axis=(0, 1, 0))
            ns.append(Node(("rcar", q), lambda q=q: _carrier(q), ARM, T(h[0], inner, h[2]), "upright"))
        else:
            ns += a_arm(on(xc, q * (ht - 430), z0 - 88), np.array([h[0], inner, h[2] - 92]), 120, 24, ARM, "lower_arm")
            ns.append(Node(("rcar", q), lambda q=q: _carrier(q), ARM, T(h[0], inner, h[2]), "upright"))
            if kind != "macpherson":
                ns += a_arm(on(xc, q * (ht - 370), z0 + 150), np.array([h[0], inner, h[2] + 128]), 92, 17, ARM, "upper_arm")
        # springs and dampers
        if kind == "macpherson":
            top = on(xc + 10, q * (ht - 190), z0 + 520)
            ns += coilover(np.array([h[0], inner - q * 8, h[2] + 60]), top, 62, 6.2, 6, 0.58, 460, True)
        elif kind == "double_wishbone":
            ns += coilover(np.array([h[0], inner - q * 96, h[2] - 72]), on(xc, q * (ht - 250), z0 + 400), 52, 6.0, 7.5, 0.5, 480)
        else:
            sb = np.array([xc + (-120 if kind == "torsion_beam" else 96), q * (ht - 255), h[2] - 38 + (22 if kind == "torsion_beam" else -6)])
            st_ = on(sb[0], q * (ht - 255), z0 + 250)
            ln = float(st_[2] - sb[2])
            rl = 250 + 38 - (22 if kind == "torsion_beam" else -6)
            ns += [Node(("rsp", rl), lambda rl=rl: M.spring(58, 6.6, rl - 14, 6.0, 14, 28), SPRING_BLUE, M.frame(sb + [0, 0, 8], st_ - sb) @ S(1, 1, ln / rl), "spring"),
                   Node(("rseat", 1), lambda: PT.spring_seat(60), DARK_STEEL, T(*sb), "spring"), Node(("rseat", 1), lambda: PT.spring_seat(60), DARK_STEEL, T(*st_) @ R("x", 180), "spring")]
            dl = np.array([h[0] + 92, inner - q * 24, h[2] - 40])
            du = on(xc + 60, q * (ht - 170), z0 + 440)
            f = M.frame(dl, du - dl)
            L_ = float(np.linalg.norm(du - dl))
            ns += [Node(("rdb", 1), lambda: M.merge([PT.damper_body(26, 265), M.xform(M.torus(17, 7, 28, 10), T(0, 0, -14) @ R("y", 90))]), DAMPER, f @ T(0, 0, 16), "damper"),
                   Node(("rdr", 1), lambda: M.cyl(10, 300, 1), CHROME, f @ T(0, 0, L_ - 310), "damper"),
                   Node(("rdt", 1), lambda: PT.bellows(27, 60, 5), RUBBER, f @ T(0, 0, L_ - 68), "damper")]
        if wheels:
            ns += K.wheel_nodes(d, False, T(*h) @ R("x", q * 1.0), q, angle, tyre=tyre)
    if kind == "torsion_beam":
        l_, r_ = np.array([xc - 200, ht - 160, z0 + 6 + dz[0] * 0.5]), np.array([xc - 200, -(ht - 160), z0 + 6 + dz[1] * 0.5])

        def beam() -> Array:
            n = 34
            u = np.linspace(0, 1, n)
            rows = []
            for y_, z_ in ((-34, -30), (-30, 26), (0, 38), (30, 26), (34, -30), (27, -30), (23, 20), (0, 30), (-23, 20), (-27, -30)):
                tw = np.radians((u - 0.5) * twist * 2)
                c, sn = np.cos(tw), np.sin(tw)
                ctr = l_[None] + (r_ - l_)[None] * u[:, None]
                rows.append(ctr + np.column_stack([y_ * c - z_ * sn, 0 * u, y_ * sn + z_ * c]))
            k = len(rows)
            g = M.merge(M.grid(np.stack([rows[i], rows[(i + 1) % k]])) for i in range(k))
            return g
        ns.append(Node(("beam", _r1(*l_, *r_, twist * 2)), beam, BLACK_PAINT, np.eye(4), "torsion_beam"))
    else:
        # subframe
        c = [on(xc + sx * 170, sy * (ht - 400), z0 + 6) for sx, sy in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
        ns.append(Node(("rsub", _r1(*np.ravel(c))), lambda: M.merge([M.tube(np.array([c[i], c[(i + 1) % 4]]), 26, 16) for i in range(4)]), BLACK_PAINT, np.eye(4), "sprung"))
    return ns


def _carrier(q: int) -> Array:
    p = [M.xform(M.lathe([(34, -30), (62, -30), (66, -26), (66, 26), (60, 32), (34, 32), (34, -30)], 48, 25), R("x", 90))]
    for a in ((-40, 128), (60, 110), (0, -92), (70, -66), (-110, -20), (-60, -30)):
        p.append(M.tube(np.array([(a[0] * 0.3, 0, a[1] * 0.3), (a[0], 0, a[1])]), np.array([24, 15]), 16))
    del q
    return M.merge(p)


# ------------------------------------------------------------------ running gear of the whole car
def _radiator(w: float, h: float) -> dict[str, Array]:
    core = M.rbox(26, w, h, 3, 1)
    fins = [M.xform(M.rbox(28, w - 6, 1.6, 0.6, 0.2), T(0, 0, z)) for z in np.arange(-h / 2 + 8, h / 2 - 6, 9)]
    fins += [M.xform(M.rbox(30, 3.0, h - 8, 1, 0.3), T(0, y, 0)) for y in np.arange(-w / 2 + 12, w / 2, 24)]
    tanks = [M.xform(M.rbox(44, 40, h + 16, 12, 5), T(0, s * (w / 2 + 14), 0)) for s in (-1, 1)]
    return {"core": core, "fins": M.merge(fins), "tanks": M.merge(tanks)}


def powertrain_place(d: Any) -> dict[str, Any]:
    """Where engine, gearbox and final drives sit in the car."""
    b = d.body
    D = EN.Dims(d.engine)
    fwd = d.driveline.drive == "fwd"
    tf, tr = C.safe_tyre(d.tyres.front), C.safe_tyre(d.tyres.rear)
    zc = max(b.ground_clearance + 40 - D.sump * 0.92, 210.0)
    if D.e.layout == "boxer":
        zc = max(b.ground_clearance + D.hwb + 20, 250.0)
    xr = b.front_overhang + b.wheelbase
    if fwd:
        lt = D.length + 150
        ex, ey = b.front_overhang - 90.0, 110.0
        m = T(ex, ey, zc) @ R("z", 90)
        gx = np.array([ex, ey - D.length / 2 - 50, zc])
        gm = T(*gx) @ R("z", -90)
        gl = 330.0
    else:
        lt = D.length + 190
        ex = max(b.front_overhang + 90.0 - (0 if d.driveline.drive != "awd" or D.length < 300 else 60), 330 + lt / 2)
        m = T(ex, 0, zc) @ R("z", 180)
        gx = np.array([ex + D.length / 2 + 46, 0, zc])
        gm = T(*gx)
        gl = 640.0
    return {"engine": m, "gearbox": gm, "gl": gl, "gx": gx, "zc": zc, "rf": tf.diameter / 2, "rr": tr.diameter / 2, "xf": b.front_overhang, "xr": xr, "D": D, "lt": lt}


def running_gear(d: Any, theta: float = 0.0, wheel_a: float = 0.0, steer: tuple[float, float] = (0.0, 0.0), sw: float = 0.0, lift: float = 0.0, engine: bool = True,
                 flow: float = 0.0, mode: str = "full", tyres: bool = True, rack_shift: float = 0.0) -> list[Node]:
    """Everything under the body: engine, gearbox, driveline, axles, steering, exhaust, tank, radiator."""
    b = d.body
    pl = powertrain_place(d)
    drive = d.driveline.drive
    xf, xr = pl["xf"], pl["xr"]
    up = T(0, 0, lift)
    ns: list[Node] = []
    spread = lift * 0.45
    for side, st in ((1, steer[0]), (-1, steer[1])):
        ns += front_corner(d, (xf, side * (b.track_front / 2 + spread), pl["rf"]), side, 0.0, st, wheel_a, tyre=tyres, camber=False, rack_shift=rack_shift)
    ns += rear_axle(d, xr, pl["rr"], lambda x, y, z: np.array([x, y, z]), angle=wheel_a, tyre=tyres)
    li = b.track_front / 2 - d.suspension.lower_arm - 110
    ns += rack_nodes(xf + 128, max(li, 180.0) + 8, pl["rf"] + 6 if False else _rack_z(d, pl["rf"]), rack_shift, sw)
    ns += arb(max(li + 160, 330.0), xf - 210, _rack_z(d, pl["rf"]) - 20, xf - 60, _rack_z(d, pl["rf"]) + 92, 11)
    # front subframe
    yy = max(li, 200.0)
    z = _rack_z(d, pl["rf"]) - 62
    c = [(xf - 190, -yy, z), (xf - 190, yy, z), (xf + 190, yy, z), (xf + 190, -yy, z)]
    ns.append(Node(("fsub", _r1(*np.ravel(c))), lambda: M.merge([M.tube(np.array([c[i], c[(i + 1) % 4]]), 27, 16) for i in range(4)]), BLACK_PAINT, np.eye(4), "sprung"))
    if engine:
        ns += EN.engine_nodes(d, theta, 3000.0, mode, base=up @ pl["engine"])
        big = drive != "fwd"
        gl = pl["gl"]
        gk = ("gcase", big, d.transmission.kind == "automatic")
        ro = d.transmission.clutch_outer / 2 + 46
        ns.append(Node((gk, round(ro)), lambda: DR.gearbox_case(gl, (128 if gk[2] else 112), 74 if big else 100, ro), CAST_ALU, T(0, 0, lift * 0.62) @ pl["gearbox"], "countershaft"))
        g = pl["gx"]
        va = wheel_a * d.transmission.final_drive
        zt = lift * 0.62
        if drive in ("rwd", "awd"):
            p0, p1 = (g[0] + gl + 4, 0, g[2] + zt), (xr - 266, 0, pl["rr"])
            if p1[0] - p0[0] > 180:
                ns += DR.propshaft_nodes(p0, p1, va, 34, flow)
            ns += DR.diff_nodes(d, wheel_a, 0.0, (wheel_a, wheel_a), T(xr, 0, pl["rr"]))
            for s in (-1, 1):
                ns += DR.halfshaft_nodes((xr, s * 118, pl["rr"]), (xr, s * (b.track_rear / 2 - 96), pl["rr"]), wheel_a, 40, 14, flow)
        if drive == "awd":
            yb = 168.0
            ns.append(Node(("tcase", 1), lambda: M.merge([M.xform(M.extrude(M.capsule((0, 0), 86, (yb, -20), 62), 150, 14), EN.E2X)]), CAST_ALU, T(g[0] + gl - 170, 0, g[2] + zt), "transfer"))
            zf = pl["rf"] - 10
            ns += DR.propshaft_nodes((g[0] + gl - 172, yb, g[2] - 20 + zt), (xf + 150, yb, zf), va, 24, flow)
            ns.append(Node(("fdiff", 1), lambda: M.merge([M.xform(M.lathe([(0, -92), (46, -92), (60, -70), (96, -52), (104, -20), (104, 24), (90, 46), (60, 62), (46, 84), (0, 84)], 44, 28), R("x", -90)), M.xform(M.cyl(46, 150, 8), R("y", 90))]), CAST_ALU, T(xf, yb, zf), "spider"))
        if drive in ("fwd", "awd"):
            yd = -90.0 if drive == "fwd" else 168.0
            zf = pl["rf"] - (0 if drive == "fwd" else 10)
            if drive == "fwd":
                ns.append(Node(("tdiff", 1), lambda: M.xform(M.lathe([(0, -86), (44, -86), (60, -66), (112, -48), (120, -10), (120, 26), (104, 46), (58, 64), (44, 84), (0, 84)], 44, 28), R("x", -90)), CAST_ALU, T(xf, yd, zf), "spider"))
            for s in (-1, 1):
                a = (xf, yd + s * 100, zf)
                e = (xf, s * (b.track_front / 2 - 70), pl["rf"])
                if abs(e[1] - a[1]) > 230:
                    ns += DR.halfshaft_nodes(a, e, wheel_a, 40, 13, flow)
                else:
                    ns += [Node(("stub", 1), lambda: M.cyl(14, 1, 0), STEEL, M.frame(a, np.subtract(e, a)) @ S(1, 1, float(np.linalg.norm(np.subtract(e, a)))), "halfshaft")]
    # exhaust
    s_ = d
    zx = b.ground_clearance + 74
    x0 = pl["xf"] + (170 if drive == "fwd" else 420)
    yx = 150.0 if drive != "fwd" else 60.0
    xe = b.length - 170
    twin = s_.induction.kind == "turbo" or s_.engine.cylinders >= 6
    pth = [(x0, yx, zx + 60), (x0 + 200, yx + 10, zx), (xr - 700, yx + 10, zx), (xr - 330, yx + 90, zx + 20), (xr - 60, yx + 120, zx + 110), (xr + 210, yx + 110, zx + 60)]
    k = _r1(*np.ravel(pth), xe, twin, b.width)

    def exhaust() -> Array:
        yo = b.width * 0.30
        p = [M.tube(M.smooth_path(pth, 70), 27, 18)]
        cat = M.lathe([(27, 0), (30, 6), (56, 44), (58, 52), (58, 200), (56, 208), (30, 246), (27, 252)], 40, 30)
        p.append(M.xform(cat, T(x0 + 230, yx + 10, zx) @ R("y", 90) @ S(0.75, 1, 1)))
        w = 2 * yo * 0.86 if twin else 460
        p.append(M.xform(M.extrude(M.rounded_rect(230, w, 86, 8), 150, 40), T(xr + 330 if xr + 520 < b.length else b.length - 330, 0 if twin else yo * 0.55, zx + 14)))
        for q in ((-1, 1) if twin else (1,)):
            p.append(M.tube(M.smooth_path([(b.length - 330, q * yo * 0.86, zx + 80), (b.length - 240, q * yo, zx + 70), (b.length - 120, q * yo, zx + 48)], 16), 27, 18))
        return M.merge(p)
    ns.append(Node(("exh", k), exhaust, Mat((0.46, 0.44, 0.42), 1.0, 0.30, kind=4), np.eye(4), "exhaust_port"))
    zt_ = b.ground_clearance + 60
    ns.append(Node(("tank", _r1(b.width)), lambda: M.merge([M.xform(M.extrude(M.rounded_rect(520, b.width * 0.58, 90, 8), 190, 46), T(0, 0, 0)), M.xform(M.cyl(70, 12, 3), T(40, 120, 186)),
                    M.xform(M.rbox(500, 40, 5, 4, 1), T(0, -150, -1)), M.xform(M.rbox(500, 40, 5, 4, 1), T(0, 150, -1))]), Mat((0.05, 0.052, 0.058), 0.0, 0.5), T(xr - 560, -40, zt_ + 46), "fuel_tank"))
    rw, rh = b.width * 0.40, b.height * 0.23
    rad = lambda q: (lambda: EN._once(("rad", _r1(rw, rh)), lambda: _radiator(rw, rh))[q])                      # noqa: E731
    rm = T(150, 0, b.ground_clearance + 110 + rh / 2)
    ns += [Node(("radc", _r1(rw, rh)), rad("core"), Mat((0.012, 0.013, 0.015), 0.4, 0.6), rm, "radiator"), Node(("radf", _r1(rw, rh)), rad("fins"), ALU, rm, "radiator"),
           Node(("radt", _r1(rw, rh)), rad("tanks"), PLASTIC, rm, "radiator")]
    if d.induction.kind == "turbo" and d.induction.intercooler > 0.05:
        ns += [Node(("icc", _r1(rw)), lambda: M.merge([M.rbox(52, rw * 0.9, 96, 6, 3)] + [M.xform(M.rbox(56, rw * 0.88, 2, 0.8, 0.3), T(0, 0, z_)) for z_ in range(-40, 44, 9)]), ALU, T(98, 0, b.ground_clearance + 150), "intercooler")]
    return ns


def _rack_z(d: Any, r: float) -> float:
    ps = C.wishbone_pose(d, 0.0)
    return ps.lower_inner[1] + 58 + r - ((ps.lower_outer[1] + ps.upper_outer[1]) / 2 - 40) + d.suspension.tie_rod_offset


# ------------------------------------------------------------------ brake hydraulics
def pedal_box(u: float) -> list[Node]:
    """Pedal, push rod, booster, master cylinder with reservoir.  Axis along +x, pedal at the left end."""
    ns = []
    ang = 12 + 16 * u
    pv = np.array([0.0, 0, 250.0])

    def pedal() -> Array:
        p = [M.xform(M.extrude(np.array([(-13, 12), (13, 12), (11, -150), (14, -250), (-12, -252), (-10, -150)]), 12, 3, 40, -6), R("x", 90)),
             M.xform(M.cyl(18, 60, 2, 9), T(0, 30, 0) @ R("x", 90))]
        return M.merge(p)

    def pad() -> Array:
        q = [M.xform(M.extrude(M.rounded_rect(94, 62, 9), 12, 3), T(-10, 0, -262) @ R("y", -64) @ R("z", 90))]
        q += [M.xform(M.rbox(5, 52, 4, 1.5, 1), T(-10, 0, -262) @ R("y", -64) @ T((k - 2) * 11, 0, -1)) for k in range(5)]
        return M.merge(q)
    pm = T(*pv) @ R("y", -ang)
    ns += [Node(("bp", 0), pedal, STEEL, pm, "pedal"), Node(("bp", 1), pad, RUBBER, pm, "pedal"),
           Node(("bp", 2), lambda: M.merge([M.xform(M.rbox(70, 6, 90, 6, 1.5), T(6, s * 38, 14)) for s in (-1, 1)] + [M.xform(M.cyl(8, 92, 1), T(0, 46, 0) @ R("x", 90))]), BLACK_PAINT, T(*pv), "pedal")]
    j = (pm @ np.array([8, 0, -82, 1.0]))[:3]
    push = j[0] + 176
    ns.append(Node(("rodp", 1), lambda: M.merge([M.cyl(7.5, 178, 1), M.sphere(13, 18)]), ZINC, M.frame(j, np.array([push, 0, 168.0]) - j) , "pedal"))
    bm = T(196, 0, 168) @ R("y", 90)
    ns += [Node(("boo", 0), lambda: M.merge([M.lathe([(0, 0), (30, 0), (34, -26), (40, -26), (44, 0), (96, 8), (118, 26), (124, 40), (124, 50), (130, 52), (130, 58), (124, 60), (124, 74), (112, 100), (60, 116), (44, 118), (0, 118)], 72, 32)] +
                                              [M.xform(M.bolt(10), R("z", 90 * k + 45) @ T(78, 0, 2) @ R("x", 180)) for k in range(4)]), BLACK_PAINT, bm, "booster"),
           Node(("boo", 1), lambda: M.merge([M.xform(M.cyl(9, 40, 2, 6), T(0, 80, 98) @ R("x", -30))]), PLASTIC, bm, "booster")]
    mm = T(312, 0, 168) @ R("y", 90)
    cutp = (0.0, -1.0, 0.0, 0.0)
    ns += [Node(("mc", 0), lambda: M.merge([M.lathe([(16, 0), (44, 0), (46, 3), (46, 13), (34, 16), (30, 24), (30, 206), (26, 212), (0, 212), (0, 202), (16, 202), (16, 0)], 48, 25),
                                             M.xform(M.rbox(26, 26, 22, 5, 2), T(-34, 0, 70)), M.xform(M.rbox(26, 26, 22, 5, 2), T(-34, 0, 150))]), CAST_ALU, mm, "master", plane=cutp)]
    s0 = 34 * u
    pis = lambda: M.lathe([(0, 0), (15.6, 0), (15.6, 8), (11, 10), (11, 30), (15.6, 32), (15.6, 42), (0, 42)], 36, 25)        # noqa: E731
    fl = lambda ln: (lambda: M.cyl(15.8, ln, 0.5))                                                                          # noqa: E731
    hotc = (0.60 - 0.25 * u, 0.20 - 0.12 * u, 0.02)
    ns += [Node(("mcp", 0), pis, POLISHED, mm @ T(0, 0, 6 + s0), "master"), Node(("mcp", 0), pis, POLISHED, mm @ T(0, 0, 98 + s0 * 0.9), "master"),
           Node(("mcs", 0), lambda: M.spring(11, 1.6, 48, 6, 8, 18), SPRING_BLUE, mm @ T(0, 0, 49 + s0) @ S(1, 1, (48 - s0 * 0.1) / 48), "master"),
           Node(("mcs", 1), lambda: M.spring(11, 1.6, 60, 7, 8, 18), SPRING_BLUE, mm @ T(0, 0, 141 + s0 * 0.9) @ S(1, 1, (60 - s0 * 0.9) / 60), "master"),
           Node(("mcf", 0), fl(1), Mat(hotc, 0, 0.1), mm @ T(0, 0, 48 + s0) @ S(1, 1, 50 - s0 * 0.1), "master", plane=cutp, cap=hotc),
           Node(("mcf", 0), fl(1), Mat(hotc, 0, 0.1), mm @ T(0, 0, 140 + s0 * 0.9) @ S(1, 1, 61 - s0 * 0.9), "master", plane=cutp, cap=hotc)]
    ns += [Node(("res", 0), lambda: M.xform(M.extrude(M.rounded_rect(150, 64, 18, 6), 58, 8), T(110, 0, 48)), Mat((0.78, 0.72, 0.58), 0.0, 0.25, 0.4), T(312, 0, 168), "master"),
           Node(("res", 1), lambda: M.merge([M.xform(M.cyl(25, 18, 3, seg=24), T(110, 0, 106))] + [M.xform(M.rbox(3, 6, 16, 1, 0.5), T(110, 0, 115) @ R("z", 15 * k) @ T(25, 0, 0)) for k in range(24)]), PLASTIC, T(312, 0, 168), "master")]
    return ns


def abs_unit(on: bool, m: Array) -> list[Node]:
    return [Node(("abs", 0), lambda: M.merge([M.rbox(86, 74, 78, 5, 3)] + [M.xform(M.cyl(6.5, 14, 1.5, seg=18), T((k - 1.5) * 19, (q - 0.5) * 30, 38)) for k in range(4) for q in range(2)]), ALU if on else DARK_STEEL, m, "abs"),
            Node(("abs", 1), lambda: M.merge([M.xform(M.cyl(29, 74, 4), T(-43, 0, -4) @ R("y", -90))]), BLACK_OXIDE, m, "abs"),
            Node(("abs", 2), lambda: M.merge([M.xform(M.rbox(26, 78, 84, 6, 3), T(57, 0, 0)), M.xform(M.rbox(30, 34, 40, 5, 3), T(62, 0, 58))]), PLASTIC, m, "abs")]


def pipe(pts: Sequence[Sequence[float]], u: float, r: float = 3.4) -> Node:
    p = np.asarray(pts, float)
    c = FLUID_PIPE.tint((1.2, 0.10, 0.01), u * 0.85)
    return Node(("pipe", _r1(*p.ravel()), r), lambda: M.tube(M.smooth_path(p, 20 * len(p)), r, 10), c, np.eye(4), "line")

