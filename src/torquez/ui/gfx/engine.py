"""The engine as renderer nodes: crank train, valve train, castings, manifolds and ancillaries.

Axes: x along the crankshaft, y sideways, z up; the crank axis is the origin.  Each bank has its own
frame with u sideways and v along the cylinder axis; the intake side is u < 0."""
from __future__ import annotations

import copy
import math
from typing import Any

import numpy as np
from PySide6.QtCore import QRectF
from PySide6.QtGui import QPainterPath

from ...core import engine as E
from . import mesh as M
from .mesh import R, S, T
from .render import (ALU, BLACK_OXIDE, BRONZE, CAST_ALU, CAST_IRON, CERAMIC, DARK_STEEL, FORGED, GROUND, POLISHED,
                     SPRING_BLUE, STEEL, ZINC, Mat, Node)

Array = np.ndarray
E2X = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)     # extrusion (px, py, h) -> (h, u=px, v=py)

PISTON = Mat((0.63, 0.63, 0.64), 1.0, 0.36)
WATER = Mat((0.02, 0.30, 0.42), 0.0, 0.15)
OIL = Mat((0.36, 0.15, 0.012), 0.0, 0.08, 0.6)
COVER = Mat((0.11, 0.115, 0.125), 0.5, 0.48, kind=3)
INCONEL = Mat((0.36, 0.33, 0.31), 1.0, 0.34)
HEADER = Mat((0.47, 0.40, 0.34), 1.0, 0.30)
BELT = Mat((0.02, 0.02, 0.022), 0.0, 0.7, kind=2)


class Dims:
    """Engine dimensions shared by the 3D parts and the 2D overlays, millimetres."""

    def __init__(self, e: Any) -> None:
        g = E.geometry(e)
        self.e = e
        self.B, self.Sk = float(e.bore), float(e.stroke)
        self.a = self.Sk / 2
        self.R = self.B / 2
        self.L = max(float(e.rod_length), self.a * 1.25)
        self.ch = 0.34 * self.B
        self.hc = g.vc / g.area * 1000.0
        self.deck = self.a + self.L + self.ch + self.hc
        self.wall = max(6.0, self.B * 0.07)
        self.jacket = max(8.0, self.B * 0.10)
        self.hwb = self.R + self.wall + self.jacket + self.wall           # half width of the block
        self.hh = self.B * 0.95 + 40                                       # head height
        self.floor = self.hh * 0.50                                        # cam-box floor above the deck
        self.case = self.a * 1.45 + 48                                     # half width of the crankcase
        self.low = self.L - self.a - 0.10 * self.B                         # lower end of the liners
        self.sump = -(self.a + 100)
        self.pitch = self.B + 12
        self.twin = e.layout in ("v", "boxer")
        self.n = int(e.cylinders)
        self.throws = (self.n + 1) // 2 if self.twin else self.n
        self.length = self.throws * self.pitch
        self.va = 14.0 if e.valves_per_cylinder >= 4 else 10.0
        self.ui, self.ue = -self.R * 0.48, self.R * 0.50
        self.dvi, self.dve = float(e.intake_valve_diameter), float(e.exhaust_valve_diameter)
        self.stem = self.hh * 0.95
        self.base = 15.0
        self.pin_r = self.B * 0.145
        self.jr = max(self.B * 0.30, 22.0)
        self.wp = self.B * 0.115

    def slot_x(self, i: int) -> float:
        s = i // 2 if self.twin else i
        off = (self.B * 0.12 if i % 2 else -self.B * 0.12) if self.twin else 0.0
        return -self.length / 2 + self.pitch * (s + 0.5) + off

    def port(self, intake: bool) -> QPainterPath:
        """Port outline in the (u, v above the deck) plane."""
        w = (self.dvi if intake else self.dve)
        sg = -1.0 if intake else 1.0
        u0 = self.ui if intake else self.ue
        h = self.hh * 0.30
        hw = w * 0.40
        x1 = sg * (self.hwb + 8)
        q = QPainterPath()
        q.moveTo(x1, h + hw)
        q.cubicTo(u0 + sg * w * 0.9, h + hw, u0 - sg * w * 0.16, h + hw * 0.7, u0 - sg * w * 0.44, w * 0.10)
        q.lineTo(u0 - sg * w * 0.47, -0.5)
        q.lineTo(u0 + sg * w * 0.47, -0.5)
        q.lineTo(u0 + sg * w * 0.44, w * 0.10)
        q.cubicTo(u0 + sg * w * 0.62, h - hw * 1.05, u0 + sg * w * 1.0, h - hw, x1, h - hw)
        q.closeSubpath()
        return q

    def valve_axis(self, intake: bool) -> tuple[float, float]:
        a = math.radians(self.va) * (-1 if intake else 1)
        return math.sin(a), math.cos(a)


def _polys(p: QPainterPath) -> list[Array]:
    return [np.array([(q.x(), q.y()) for q in g])[:-1] for g in p.toSubpathPolygons() if len(g) > 4]


# ------------------------------------------------------------------ crank train
def piston(B: float, ch: float) -> Array:
    r = B / 2 - 0.35
    sk = 0.36 * B
    g = [(0, ch - B * 0.022), (r * 0.62, ch - B * 0.022), (r * 0.72, ch), (r - 1.2, ch), (r, ch - 1.2)]
    z = ch - B * 0.055
    for h in (0.020, 0.020, 0.030):
        g += [(r, z), (r - B * 0.040, z), (r - B * 0.040, z - B * h), (r, z - B * h)]
        z -= B * (h + 0.030)
    g += [(r - 0.1, z - 1), (r, z - B * 0.10), (r, -sk + 3), (r - 1.5, -sk), (r - B * 0.040, -sk), (r - B * 0.045, z - B * 0.16), (r - B * 0.09, z + B * 0.01),
          (r * 0.55, ch - B * 0.13), (0, ch - B * 0.14)]
    parts = [M.lathe(g[::-1], 72, 24)]
    # pin bosses
    boss = M.lathe([(B * 0.115, 0), (B * 0.20, 0), (B * 0.21, 3), (B * 0.21, r * 0.52), (B * 0.115, r * 0.52), (B * 0.115, 0)], 36)
    for s in (1, -1):
        parts.append(M.xform(boss, T(s * r * 0.40, 0, 0) @ R("y", 90 * s)))
    return M.merge(parts)


def rings(B: float, ch: float) -> Array:
    r = B / 2 + 0.05
    z = ch - B * 0.055
    out = []
    for h in (0.020, 0.020, 0.030):
        out.append(M.lathe([(r - B * 0.036, z - B * h + 0.2), (r, z - B * h + 0.2), (r, z - 0.2), (r - B * 0.036, z - 0.2), (r - B * 0.036, z - B * h + 0.2)], 72))
        z -= B * (h + 0.030)
    return M.merge(out)


def conrod(L: float, B: float, pin_r: float, wp: float) -> Array:
    """I-beam rod lying in the (u, v) plane, big end at the origin, small end at v = L, thickness along x."""
    t = B * 0.21
    rb, rs = pin_r + B * 0.075, wp + B * 0.055
    n = 56
    parts = [M.ring_extrude(M.circle(rb, n), M.circle(pin_r + 1.6, n), t, 2.0, -t / 2),
             M.ring_extrude(M.circle(rs, n, 0, L), M.circle(wp + 0.6, n, 0, L), t, 1.8, -t / 2)]
    # shoulders and bolts of the bearing cap
    for s in (-1, 1):
        parts.append(M.extrude(M.rounded_rect(B * 0.115, rb * 1.35, 3, 4, s * (rb - B * 0.012), 0), t * 0.92, 2.2, z0=-t * 0.46))
        parts.append(M.xform(M.bolt(B * 0.085, None, 0), np.linalg.inv(E2X) @ T(0, s * (rb - B * 0.012), -rb * 0.68) @ R("x", 180)))
    y0, y1 = rb * 0.80, L - rs * 0.80
    w0, w1 = B * 0.150, B * 0.105
    parts.append(M.extrude(np.array([(w0, y0), (w1, y1), (-w1, y1), (-w0, y0)]), t * 0.30, 0.6, z0=-t * 0.15))
    f = B * 0.034
    for s in (-1, 1):
        parts.append(M.extrude(np.array([(s * w0, y0), (s * w1, y1), (s * (w1 - f), y1), (s * (w0 - f), y0)]), t * 0.82, 1.4, z0=-t * 0.41))
    parts.append(M.extrude(M.hull(np.vstack([M.circle(rb * 0.98, 20)[:11], [(w0, rb * 1.35), (-w0, rb * 1.35)]])), t * 0.62, 1.5, z0=-t * 0.31))
    parts.append(M.extrude(np.array([(rs * 0.86, L - rs * 0.4), (-rs * 0.86, L - rs * 0.4), (-w1, L - rs * 1.45), (w1, L - rs * 1.45)]), t * 0.62, 1.5, z0=-t * 0.31))
    return M.xform(M.merge(parts), E2X)


def shells(pin_r: float, B: float) -> Array:
    t = B * 0.20
    return M.xform(M.ring_extrude(M.circle(pin_r + 1.7, 48), M.circle(pin_r + 0.2, 48), t, 0.2, -t / 2), E2X)


def web_outline(a: float, jr: float, pr: float, cw: float, weight: bool = True) -> Array:
    """Crank web seen along the crank, pin on +v."""
    n = 160
    ph = M.TAU * np.arange(n) / n                        # measured from +v
    h = M.capsule((0, 0), jr * 0.98, (0, a), pr + 9, 60)
    r = np.zeros(n)
    for i, p in enumerate(ph):
        d = np.array((math.sin(p), math.cos(p)))
        e = np.roll(h, -1, 0) - h
        den = d[0] * e[:, 1] - d[1] * e[:, 0]
        t = (h[:, 0] * e[:, 1] - h[:, 1] * e[:, 0]) / np.where(np.abs(den) < 1e-12, 1e-12, den)
        s = (h[:, 0] * d[1] - h[:, 1] * d[0]) / np.where(np.abs(den) < 1e-12, 1e-12, den)
        ok = (t > 0) & (s >= -1e-9) & (s <= 1 + 1e-9)
        r[i] = t[ok].max() if ok.any() else jr
    if weight:
        off = np.abs(np.abs(ph - math.pi))
        lim = math.radians(66)
        k = np.clip((lim - off) / math.radians(9), 0, 1)
        r = np.maximum(r, jr + (cw - jr) * k * k * (3 - 2 * k))
    return np.column_stack([r * np.sin(ph), r * np.cos(ph)])


def crank_length(D: Dims) -> tuple[float, float]:
    return -D.length / 2 - 34, D.length / 2 + 74


def crankshaft(D: Dims, phases: list[float], banks: list[float], one: bool = False) -> tuple[Array, Array]:
    """(shaft with journals, webs) at crank angle 0: pin i points to angle bank - phase from +z towards +y."""
    a, jr, pr = D.a, D.jr, D.pin_r
    x0, x1 = crank_length(D)
    jl = D.pitch * 0.11
    turned, webs = [], []
    wt = max(D.B * 0.115, 9.0)
    cw = a * 1.42 + 14
    turned.append(M.xform(M.cyl(jr, 40, 1.5, seg=48), T(x0, 0, 0) @ R("y", 90)))

    def place(x: float, ang: float) -> Array:
        return T(x, 0, 0) @ R("x", -ang)
    for s in range(D.throws):
        cyls = [i for i in range(D.n) if (i // 2 if D.twin else i) == s]
        xl = -D.length / 2 + D.pitch * s
        xr = xl + D.pitch
        turned.append(M.xform(M.cyl(jr, 2 * jl + 6, 1.0, seg=48), T(xl - jl - 3, 0, 0) @ R("y", 90)))
        angs = [banks[i] - phases[i] for i in cyls]
        same = len(angs) < 2 or abs((angs[0] - angs[1] + 180) % 360 - 180) < 0.5
        for x, an in ((xl + jl + 1, angs[0]), (xr - jl - 1 - wt, angs[-1]))[:1 if one else 2]:
            webs.append(M.xform(M.extrude(web_outline(a, jr, pr, cw), wt, min(2.4, wt * 0.2)), place(x, an) @ E2X))
        px0, px1 = xl + jl + wt - 1, xr - jl - wt + 1
        if same:
            turned.append(M.xform(M.cyl(pr, px1 - px0, 1.0, seg=44), place(px0, angs[0]) @ T(0, 0, a) @ R("y", 90)))
        else:
            mid = (px0 + px1) / 2
            for p0, p1, an in ((px0, mid, angs[0]), (mid, px1, angs[1])):
                turned.append(M.xform(M.cyl(pr, p1 - p0, 1.0, seg=44), place(p0, an) @ T(0, 0, a) @ R("y", 90)))
            o = M.hull(np.vstack([web_outline(a, jr * 0.9, pr, cw, False), [(x_, y_) for x_, y_ in
                       (np.array([[math.cos(math.radians(angs[1] - angs[0])), math.sin(math.radians(angs[1] - angs[0]))],
                                  [-math.sin(math.radians(angs[1] - angs[0])), math.cos(math.radians(angs[1] - angs[0]))]]) @
                        web_outline(a, jr * 0.9, pr, cw, False).T).T]]))
            webs.append(M.xform(M.extrude(o, 7, 1.5), place(mid - 3.5, angs[0]) @ E2X))
    if one:
        turned = turned[:-1] + [M.xform(M.cyl(pr, D.B * 0.30, 1.0, seg=44), R("x", -angs[0]) @ T(-D.B * 0.18, 0, a) @ R("y", 90))]
        return M.merge(turned), M.merge(webs)
    turned.append(M.xform(M.cyl(jr, jl + 24, 1.5, seg=48), T(D.length / 2 - jl, 0, 0) @ R("y", 90)))
    turned.append(M.xform(M.cyl(jr * 0.62, x1 - D.length / 2, 2.0, seg=40), T(D.length / 2, 0, 0) @ R("y", 90)))
    turned.append(M.xform(M.cyl(jr * 1.5, 12, 1.5, seg=48), T(x0 - 6, 0, 0) @ R("y", 90)))
    return M.merge(turned), M.merge(webs)


def flywheel(D: Dims) -> tuple[Array, Array]:
    r = max(D.a + 72, 118.0)
    z = int(2 * r / 2.6)
    ring = M.gear(z, 2 * (r + 7) / z, 12, 0, r - 8, slices=2)
    pr = [(20, 0), (r - 3, 0), (r, 3), (r, 25), (r - 3, 28), (r * 0.78, 28), (r * 0.76, 22), (r * 0.42, 22), (r * 0.40, 26), (20, 26), (20, 0)]
    body = [M.lathe(pr, 96, 25)]
    body += [M.xform(M.bolt(11, None, 0), R("z", 60 * k) @ T(r * 0.30, 0, 26)) for k in range(6)]
    body += [M.xform(M.cyl(4.5, 6, 1, seg=14), R("z", 40 * k + 20) @ T(r * 0.90, 0, 27)) for k in range(9)]
    return M.merge(body), M.xform(ring, T(0, 0, 12))


# ------------------------------------------------------------------ valve train
def valve(d: float, stem: float) -> Array:
    """Poppet valve, face on z = 0, stem upwards."""
    r = d / 2
    return M.lathe([(0, 0), (r - 0.8, 0), (r, 0.8), (r, 1.8), (r - 2.4, 4.4), (r * 0.52, 6.6), (r * 0.27, 12.5), (3.4, d * 0.50), (3.3, stem - 7), (2.7, stem - 6), (2.7, stem - 4),
                    (3.3, stem - 3.4), (3.3, stem - 0.8), (2.6, stem), (0, stem)], 40, 32)


def cam_lobe(e: Any, intake: bool, rpm: float, base: float, w: float) -> Array:
    """One lobe, extruded along x, nose direction for crank angle 0 with the valve towards -v (cam angle 0)."""
    fn = E.intake_lift if intake else E.exhaust_lift
    k = np.arange(0, 360, 3.0)
    rr = np.array([base + fn(e, (2.0 * q) % 720.0, rpm) for q in k])
    a = np.radians(k)
    # local phi measured from the direction towards the valve (-v)
    out = np.column_stack([-rr * np.sin(a) * 1.0, -rr * np.cos(a)])
    return M.xform(M.extrude(out, w, 1.0, 30, -w / 2), E2X)


def retainer(sw: float) -> Array:
    return M.lathe([(3.4, 0), (sw * 0.55, 0), (sw * 0.62, 1.5), (sw * 1.12, 1.5), (sw * 1.16, 3), (sw * 1.1, 5), (sw * 0.6, 6.5), (3.4, 6.5), (3.4, 0)], 36, 30)


def bucket(r: float) -> Array:
    return M.lathe([(0, 0), (r - 1.2, 0), (r, -1.2), (r, -17), (r - 1.6, -17), (r - 1.6, -3), (0, -3)][::-1], 40)


def spark_plug(h: float) -> dict[str, Array]:
    """Electrode end at z = 0."""
    thread = [(6.6, 2.0)]
    for k in range(11):
        thread += [(7.2, 2.6 + k * 1.5), (6.3, 3.35 + k * 1.5)]
    shell = [(5.0, 1.0), (6.2, 1.0)] + thread[1:] + [(7.0, 20), (9.4, 20.5), (9.4, 23), (0, 23)]
    return {
        "shell": M.merge([M.lathe([(0, 1.0)] + shell[:-1] + [(9.4, 23), (0, 23)], 32, 20), M.extrude(M.circle(11.0, 6), 13, 1.2, 10, z0=23),
                          M.lathe([(0, 36), (8.8, 36), (8.2, 40), (0, 40)], 28),
                          M.tube(M.smooth_path([(6.0, 0, 1.0), (6.0, 0, -2.6), (4.6, 0, -3.7), (-0.6, 0, -3.7)], 14), 1.15, 8)]),
        "ceramic": M.lathe([(0, -0.8), (2.0, -0.8), (3.1, 2.0), (3.1, 6)] + [(6.4, 40)] + sum(([(6.6, 42 + 5 * k), (5.6, 44.4 + 5 * k)] for k in range(5)), []) +
                           [(5.2, 72), (0, 72)], 28, 50),
        "tip": M.merge([M.lathe([(0, -2.2), (1.2, -2.2), (1.2, 0), (0, 0)], 12), M.lathe([(0, 71), (3.2, 71), (3.2, max(h, 82)), (0, max(h, 82))], 16)]),
    }


# ------------------------------------------------------------------ castings
def _cell(w: float, dep: float, r: float, cx: float = 0.0) -> tuple[Array, Array]:
    n = 72
    a = M.TAU * (np.arange(n) + 0.5) / n
    c, s = np.cos(a), np.sin(a)
    k = np.minimum((w / 2) / np.maximum(np.abs(c), 1e-9), (dep / 2) / np.maximum(np.abs(s), 1e-9))
    return np.column_stack([k * c + cx, k * s]), np.column_stack([r * c + cx, r * s])


def block_bank(D: Dims, xs: list[float]) -> dict[str, Array]:
    """Cylinder bank: liners, water jacket, outer walls.  Local axes (x, u, v)."""
    lin, cast, water = [], [], []
    v0, v1 = D.low, D.deck
    vj = v0 + (v1 - v0) * 0.36
    x0, x1 = -D.length / 2 - 14, D.length / 2 + 14
    for i, x in enumerate(xs):
        c = -D.length / 2 + D.pitch * (i + 0.5)
        wl = c - D.pitch / 2 if i else x0
        wr = c + D.pitch / 2 if i < len(xs) - 1 else x1
        w, cc = wr - wl, (wl + wr) / 2
        n = 72
        lin.append(M.xform(M.ring_extrude(M.circle(D.R + 3.2, n), M.circle(D.R, n), v1 - v0, 0.4), T(x, 0, v0)))
        o, _ = _cell(w, 2 * D.hwb, 1)
        o = o + [cc - x, 0]
        # solid lower part, then an open jacket between liner support and outer wall
        cast.append(M.xform(M.ring_extrude(o, M.circle(D.R + 3.2, n, start=math.pi / n), vj - v0, 0), T(x, 0, v0)))
        jr0 = min(D.R + D.wall, D.pitch / 2 - 3.0)
        cast.append(M.xform(M.ring_extrude(M.circle(jr0, n), M.circle(D.R + 3.2, n), v1 - vj, 0), T(x, 0, vj)))
        ji = np.column_stack([np.clip(o[:, 0], wl - x + (D.wall if i == 0 else 0.01), wr - x - (D.wall if i == len(xs) - 1 else 0.01)),
                              np.clip(o[:, 1], -D.hwb + D.wall, D.hwb - D.wall)])
        water.append(M.xform(M.ring_extrude(ji * 0.999, M.circle(jr0 + 0.15, n, start=math.pi / n), v1 - vj - 7, 0), T(x, 0, vj + 0.2)))
    # outer wall of the jacket: two long sides and two ends
    h = v1 - vj
    for s in (-1, 1):
        cast.append(M.xform(M.rbox(x1 - x0, D.wall, h, 2.5, 0.4), T((x0 + x1) / 2, s * (D.hwb - D.wall / 2), vj + h / 2)))
    for xe in (x0 + D.wall / 2, x1 - D.wall / 2):
        cast.append(M.xform(M.rbox(D.wall, 2 * D.hwb, h, 1.5, 0.4), T(xe, 0, vj + h / 2)))
    # deck flange, ribs and head studs bosses on the flanks
    for s in (-1, 1):
        cast.append(M.xform(M.rbox(x1 - x0 + 6, 9, 13, 3, 1.5), T((x0 + x1) / 2, s * (D.hwb + 2), v1 - 7)))
        cast.append(M.xform(M.rbox(x1 - x0, 7, 10, 3, 1.5), T((x0 + x1) / 2, s * (D.hwb + 1), vj)))
        for i in range(len(xs) + 1):
            x = -D.length / 2 + D.pitch * i
            cast.append(M.xform(M.cyl(8.5, v1 - v0 - 8, 2, seg=20), T(x, s * (D.hwb + 1), v0)))
    return {"liner": M.merge(lin), "cast": M.merge(cast), "water": M.merge(water)}


def crankcase(D: Dims, one: bool) -> dict[str, Array]:
    """Crankcase skirt, main bearing walls, sump, oil."""
    x0, x1 = -D.length / 2 - 16, D.length / 2 + 16
    c, w = D.case, 9.0
    if D.e.layout == "inline" or one:
        top = D.low + 4
        hw = D.hwb
        outer = np.array([(hw, top), (hw + 4, top - 12), (c, min(top - 34, D.a + 40)), (c, -26), (c + 9, -28), (c + 9, -40), (-c - 9, -40), (-c - 9, -28), (-c, -26),
                          (-c, min(top - 34, D.a + 40)), (-hw - 4, top - 12), (-hw, top)])
        inner = np.array([(D.R + 2, top + 1), (D.R + 8, top - 14), (c - w, min(top - 48, D.a + 26)), (c - w, -41), (-c + w, -41), (-c + w, min(top - 48, D.a + 26)),
                          (-D.R - 8, top - 14), (-D.R - 2, top + 1)])
    else:
        top = c + 4
        outer = np.array([(c * 0.98 * math.cos(a), c * 0.98 * math.sin(a)) for a in np.linspace(-0.2, math.pi + 0.2, 25)] + [(-c - 9, -28), (-c - 9, -40), (c + 9, -40), (c + 9, -28)])
        inner = np.array([((c - w) * math.cos(a), (c - w) * math.sin(a)) for a in np.linspace(-0.2, math.pi + 0.2, 25)] + [(-c + w, -41), (c - w, -41)])
        outer = outer[np.argsort(np.arctan2(outer[:, 1] + 10, outer[:, 0]))]
        inner = inner[np.argsort(np.arctan2(inner[:, 1] + 10, inner[:, 0]))]
    qo, qi = QPainterPath(), QPainterPath()
    for q, pts in ((qo, outer), (qi, inner)):
        q.moveTo(*map(float, pts[0]))
        for p in pts[1:]:
            q.lineTo(*map(float, p))
        q.closeSubpath()
    side = [M.xform(M.extrude(p, x1 - x0, 1.2, 25, x0), E2X) for p in _polys(qo.subtracted(qi)) if abs(M.signed_area(p)) > 20]
    walls = []
    jl = D.pitch * 0.10
    ang = np.linspace(0, M.TAU, 60, endpoint=False)
    ho = np.column_stack([np.clip(np.cos(ang) * 2 * c, -c + w, c - w), np.clip(np.sin(ang) * 2 * c, -40, min(D.low - 2, D.jr + 46))])
    hi = np.column_stack([np.cos(ang), np.sin(ang)]) * (D.jr + 2.2)
    for i in range(D.throws + 1):
        x = -D.length / 2 + D.pitch * i
        walls.append(M.xform(M.ring_extrude(ho, hi, 2 * jl, 1.5, x - jl, 20), E2X))
        for s in (-1, 1):
            walls.append(M.xform(M.bolt(13, None, 0), T(x, s * (D.jr + 18), -40) @ R("x", 180)))
    # sump: a rounded tray
    z0, z1 = D.sump, -40.0
    rows = []
    for u in np.linspace(0, 1, 9):
        k = math.sqrt(max(0.0, 1 - (1 - min(1.0, u * 1.9)) ** 2)) if u < 0.53 else 1.0
        ins = (1 - k) * 26 + (1 - u) * 14
        q = M.rounded_rect((x1 - x0) - 2 * ins, 2 * (c + 4) - 2 * ins, 34, 7)
        rows.append(np.column_stack([q[:, 0] + (x0 + x1) / 2, q[:, 1], np.full(len(q), z0 + (z1 - z0) * u)]))
    rows = np.stack(rows)
    inn = rows * 1.0
    cen = np.array([(x0 + x1) / 2, 0, 0])
    inn[..., :2] = (rows[..., :2] - cen[:2]) * [1 - 9 / (x1 - x0), 1 - 9 / (2 * c)] + cen[:2]
    inn[..., 2] = rows[..., 2] + 4 * (1 - (rows[..., 2] - z0) / (z1 - z0))

    def disc(r: Array, up: bool) -> Array:
        ce = r.mean(0)
        t = np.stack([np.repeat(ce[None], len(r), 0), r, np.roll(r, -1, 0)], 1)
        return M.flat(t if up else t[:, ::-1])
    pan = [M.grid(rows, wrap_v=True, flip=True), M.grid(inn, wrap_v=True), disc(rows[0], False), disc(inn[0], True)]
    rim = [M._wall(rows[-1], inn[-1], 30)]
    fl = M.ring_extrude(M.rounded_rect(x1 - x0 + 8, 2 * c + 26, 36, 7), M.rounded_rect(x1 - x0 - 12, 2 * c - 6, 30, 7), 6, 1.2)
    pan += rim + [M.xform(fl, T((x0 + x1) / 2, 0, -46))]
    for i in range(max(3, D.throws + 1)):
        for s in (-1, 1):
            pan.append(M.xform(M.bolt(8, 5), T(x0 + 18 + (x1 - x0 - 36) * i / max(2, D.throws), s * (c + 6), -46.5) @ R("x", 180)))
    for k in range(6):
        y = (k - 2.5) * c * 0.26
        pan.append(M.xform(M.rbox(max(40.0, (x1 - x0) * 0.62), 4, 7, 1.9, 1.2), T((x0 + x1) / 2, y, z0 - 2)))
    pan.append(M.xform(M.bolt(16, 8), T(x0 + (x1 - x0) * 0.78, c * 0.5, z0 - 1) @ R("x", 180)))
    lvl = z0 + 9
    q = np.array([np.interp(lvl, rows[:, 0, 2], rows[:, j, 0]) for j in range(rows.shape[1])])
    qy = np.array([np.interp(lvl, rows[:, 0, 2], rows[:, j, 1]) for j in range(rows.shape[1])])
    oil = M.xform(M.extrude((np.column_stack([q, qy]) - cen[:2]) * 0.97 + cen[:2], 26, 0.0), T(0, 0, z0 + 6))
    return {"case": M.merge(side), "walls": M.merge(walls), "pan": M.merge(pan), "oil": oil}


def head(D: Dims, one: bool) -> dict[str, Array]:
    """Cylinder head of one bank, v measured from the deck."""
    x0, x1 = -D.length / 2 - 14, D.length / 2 + 14
    q = QPainterPath()
    wt, top = 8.0, D.hh * 0.80
    q.addRect(QRectF(-D.hwb - 3, 0, 2 * D.hwb + 6, top))
    cav = QPainterPath()
    cav.addRect(QRectF(-D.hwb - 3 + wt, D.floor, 2 * D.hwb + 6 - 2 * wt, top))
    solid = q.subtracted(cav)
    if one:
        solid = solid.subtracted(D.port(True)).subtracted(D.port(False))
        # spark-plug well
        w = QPainterPath()
        w.addRect(QRectF(-12.5, D.hh * 0.26, 25, D.hh))
        solid = solid.subtracted(w)
        # valve guide bores are filled by the bronze guides
    cast = [M.xform(M.extrude(p, x1 - x0, 1.0, 25, x0), E2X) for p in _polys(solid) if abs(M.signed_area(p)) > 12]
    # end walls of the cam box and bearing caps
    for x in ((x0 + 4, x1 - 4) if not one else ()):
        cast.append(M.xform(M.rbox(8, 2 * D.hwb + 6, top - D.floor + 2, 2, 0.5), T(x, 0, (top + D.floor) / 2)))
    if not one:
        for s in (-1, 1):
            for i in range(D.throws):
                x = -D.length / 2 + D.pitch * (i + 0.5)
                h = D.hh * 0.30
                w = (D.dvi if s < 0 else D.dve)
                cast.append(M.xform(M.extrude(M.rounded_rect(D.pitch * 0.80, w * 1.6, 12), 10, 2.5), T(x, s * (D.hwb + 1), h) @ M.frame((0, 0, 0), (0, s, 0), (1, 0, 0))))
        for i in range(D.throws + 1):
            x = -D.length / 2 + D.pitch * i
            for s in (-1, 1):
                cast.append(M.xform(M.bolt(11, None, 0), T(x if 0 < i < D.throws else x * 0.985, s * D.hwb * 0.66, D.floor)))
    guides = []
    for intake in (True, False):
        su, cv = D.valve_axis(intake)
        u0 = D.ui if intake else D.ue
        g = M.lathe([(3.6, 0), (6.4, 0), (6.8, 2), (6.8, D.hh * 0.20), (5.6, D.hh * 0.24), (3.6, D.hh * 0.24), (3.6, 0)], 24)
        seat = (D.dvi if intake else D.dve) / 2
        s_ = M.lathe([(seat * 0.84, 0.2), (seat + 1.8, 0.2), (seat + 1.8, 6), (seat * 0.80, 6), (seat * 0.84, 0.2)], 48)
        for dx in _valve_x(D, one):
            fr = M.frame((dx, u0, 0), (0, su, cv), (1, 0, 0))
            guides.append(M.xform(g, fr @ T(0, 0, D.hh * 0.36)))
            guides.append(M.xform(s_, fr))
    return {"cast": M.merge(cast), "guides": M.merge(guides)}


def _valve_x(D: Dims, one: bool) -> list[float]:
    if one or D.e.valves_per_cylinder < 3:
        return [0.0]
    return [-D.B * 0.245, D.B * 0.245]


def cam_cover(D: Dims) -> Array:
    x0, x1 = -D.length / 2 - 18, D.length / 2 + 18
    base = D.hh * 0.80
    crown = D.hh * 1.32
    w = 2 * D.hwb + 10
    rows = []
    for u, ins, z in ((0, 0, base), (0, 0, base + 7), (1, 5, base + 9), (1, 7, crown - 16), (1, 13, crown - 5), (1, 24, crown)):
        q = M.rounded_rect(x1 - x0 - 2 * ins, w - 2 * ins, 20, 6)
        rows.append(np.column_stack([q[:, 0] + (x0 + x1) / 2, q[:, 1], np.full(len(q), z)]))
    r = np.stack(rows)
    parts = [M._wall(r[i], r[i + 1], 40) for i in range(len(rows) - 1)]
    c = r[-1].mean(0)
    parts.append(M.flat(np.stack([np.repeat(c[None], r.shape[1], 0), r[-1], np.roll(r[-1], -1, 0)], 1)))
    n = max(4, D.throws + 1)
    for i in range(n):
        for s in (-1, 1):
            parts.append(M.xform(M.merge([M.cyl(10, 9, 2, seg=20), M.xform(M.bolt(8, 5), T(0, 0, 9))]),
                                 T(x0 + 14 + (x1 - x0 - 28) * i / (n - 1), s * (w / 2 - 4), base + 4)))
    for s in (-1, 1):
        for k in range(4):
            parts.append(M.xform(M.rbox((x1 - x0) * 0.80, 5, 6, 2.2, 1.6), T(0, s * (D.hwb * 0.38 + k * 11), crown + 0.5)))
    return M.merge(parts)


# ------------------------------------------------------------------ manifolds and ancillaries
def intake_manifold(D: Dims, xs: list[float], sigma: int, bank: float, v_shape: bool) -> dict[str, Array]:
    """Runners from the ports to a plenum; built in the bank frame (x, u, v), v from the crank axis."""
    h = D.deck + D.hh * 0.30
    r = D.dvi * 0.44
    u0 = -(D.hwb + 10)
    run = min(max(D.e.intake_runner, 150.0), 520.0)
    pts = []
    if v_shape:
        # the plenum sits in the valley, on the engine's centre line
        b = math.radians(abs(bank))
        reach = (D.deck + D.hh * 0.95) / max(math.cos(b), 0.5)
        c, s = math.cos(b), math.sin(b)
        pu, pv = -reach * s, reach * c
        pl = np.array((pu * 0.93, pv * 0.97))
    else:
        pl = np.array((u0 - run * 0.34, h + run * 0.26))
    for x in xs:
        p = [(x, u0, h), (x, u0 - 38, h + 4), (x, (u0 + pl[0]) / 2 - (0 if v_shape else run * 0.13), (h + pl[1]) / 2 + (34 if v_shape else -8)), (x, pl[0], pl[1] - (0 if v_shape else r))]
        pts.append(M.tube(M.smooth_path(p, 26), np.linspace(r, r * 1.12, 26), 20))
        pts.append(M.xform(M.extrude(M.rounded_rect(D.pitch * 0.78, D.dvi * 1.5, 12), 10, 2), T(x, u0 + 4, h) @ M.frame((0, 0, 0), (0, -1, 0), (1, 0, 0))))
    return {"run": M.merge(pts), "pl": pl}


def plenum(D: Dims, y: float, z: float) -> Array:
    x0, x1 = -D.length / 2 - 6, D.length / 2 + 10
    r = max(D.B * 0.44, 34.0)
    m = [M.xform(M.lathe([(0, 0), (r * 0.72, 3), (r * 0.94, 14), (r, 30), (r, x1 - x0 - 20), (r * 0.95, x1 - x0 - 8), (r * 0.70, x1 - x0), (r * 0.68, x1 - x0 + 10), (0, x1 - x0 + 10)], 44, 38), T(x0, y, z) @ R("y", 90))]
    for k in range(5):
        m.append(M.xform(M.torus(r + 0.3, 2.4, 44, 10), T(x0 + 34 + (x1 - x0 - 66) * k / 4, y, z) @ R("y", 90)))
    return M.merge(m)


def throttle_body(D: Dims, y: float, z: float) -> tuple[Array, Array]:
    x = D.length / 2 + 20
    r = max(D.B * 0.30, 24.0)
    b = M.merge([M.xform(M.lathe([(r, 0), (r + 13, 0), (r + 13, 9), (r + 6, 11), (r + 5, 40), (r + 8, 42), (r + 8, 48), (r, 48), (r, 0)], 40), T(x, y, z) @ R("y", 90)),
                 M.xform(M.rbox(40, 44, 54, 9, 3), T(x + 26, y + r + 28, z))])
    pl = M.xform(M.cyl(r - 0.6, 2.4, 0.5, seg=36), T(x + 25, y, z) @ R("y", 62))
    return b, pl


def exhaust_header(D: Dims, xs: list[float], turbo: bool) -> tuple[Array, Array]:
    """Primaries into a collector; returns (tubes, flanges) in the bank frame."""
    h = D.deck + D.hh * 0.30
    r = D.dve * 0.46
    u0 = D.hwb + 10
    n = len(xs)
    tb, fl = [], []
    cx = 0.0 if turbo else (xs[0] + xs[-1]) / 2 - D.pitch * 0.25
    cv = h - (D.B * 0.72 if turbo else D.B * 1.9)
    cu = u0 + (D.B * 1.05 if turbo else D.B * 0.85)
    for i, x in enumerate(xs):
        k = (i - (n - 1) / 2)
        off = (k * r * 0.95, 0.0)
        p = [(x, u0, h), (x, u0 + D.B * 0.36, h - 4), ((x * 0.55 + cx * 0.45), u0 + D.B * 0.66 + abs(k) * 5, h - D.B * 0.36), (cx + off[0], cu, cv + 40), (cx + off[0] * 0.55, cu, cv)]
        tb.append(M.tube(M.smooth_path(p, 40), r, 18))
        fl.append(M.xform(M.extrude(M.rounded_rect(D.pitch * 0.80, D.dve * 1.7, 13), 9, 1.5), T(x, u0 - 4, h) @ M.frame((0, 0, 0), (0, 1, 0), (1, 0, 0))))
        for s in (-1, 1):
            fl.append(M.xform(M.bolt(9, None, 0), T(x + s * D.pitch * 0.31, u0 + 5, h + s * D.dve * 0.45) @ M.frame((0, 0, 0), (0, 1, 0), (1, 0, 0))))
    if not turbo:
        tb.append(M.xform(M.lathe([(r * 1.9, 0), (r * 1.7, -30), (r * 1.25, -90), (r * 1.25, -150), (r * 1.15, -150), (r * 1.15, -88), (r * 1.6, -28), (r * 1.8, 0)][::-1], 36, 40), T(cx, cu, cv + 12)))
    return M.merge(tb), M.merge(fl)


def turbocharger(r: float) -> dict[str, Array]:
    """Shaft along x, turbine at +x, compressor at -x."""
    def volute(sg: int, rr: float) -> Array:
        a = np.radians(np.linspace(0, 352, 70))
        w = rr * (0.17 + 0.20 * np.linspace(0, 1, 70))
        path = np.column_stack([np.full(70, sg * rr * 0.62), (rr * 0.78 + w * 0.5) * np.cos(a), (rr * 0.78 + w * 0.5) * np.sin(a)])
        end = path[-1]
        d = path[-1] - path[-2]
        d /= np.linalg.norm(d)
        ext = np.array([end + d * k for k in np.linspace(8, rr * 1.1, 10)])
        return M.tube(np.vstack([path, ext]), np.concatenate([w, np.full(10, w[-1])]), 20)
    cold = [volute(-1, r), M.xform(M.lathe([(r * 0.40, 0), (r * 0.56, 0), (r * 0.58, 4), (r * 0.58, r * 0.5), (r * 0.80, r * 0.72), (r * 0.80, r * 0.9), (0, r * 0.9)], 48, 25), T(-r * 1.55, 0, 0) @ R("y", 90))]
    hot = [volute(1, r * 0.92), M.xform(M.lathe([(r * 0.40, 0), (r * 0.60, 0), (r * 0.62, 5), (r * 0.56, 12), (r * 0.56, r * 0.55), (r * 0.76, r * 0.75), (0, r * 0.75)], 48, 25), T(r * 1.42, 0, 0) @ R("y", -90))]
    chra = [M.xform(M.lathe([(0, -r * 0.62), (r * 0.60, -r * 0.62), (r * 0.62, -r * 0.45), (r * 0.42, -r * 0.35), (r * 0.42, r * 0.30), (r * 0.62, r * 0.40), (r * 0.62, r * 0.6), (0, r * 0.6)], 40, 25), R("y", 90))]
    chra.append(M.xform(M.cyl(r * 0.16, r * 0.62, 2), T(0, 0, 0)))
    wheel = []
    for k in range(11):
        u = np.linspace(0, 1, 9)
        rows = []
        for h_ in (0.12, 1.0):
            rr_ = r * (0.12 + (0.40 - 0.12) * h_) * (0.80 + 0.2 * u)
            an = math.radians(360 * k / 11) + u * 0.75
            rows.append(np.column_stack([-r * 1.42 + u * r * 0.5, rr_ * np.cos(an), rr_ * np.sin(an)]))
        g = M.grid(np.stack(rows))
        wheel += [g, M.flipped(g)]
    wheel.append(M.xform(M.lathe([(0, 0), (r * 0.07, 0), (r * 0.12, r * 0.18), (r * 0.16, r * 0.55), (0, r * 0.55)], 24, 40), T(-r * 1.5, 0, 0) @ R("y", 90)))
    return {"cold": M.merge(cold), "hot": M.merge(hot), "chra": M.merge(chra), "wheel": M.merge(wheel)}


def pulley(r: float, w: float) -> Array:
    pr = [(8, 0), (r * 0.45, 0), (r * 0.5, 4), (r * 0.84, 4), (r * 0.86, 0), (r, 0)]
    n = 5
    for k in range(n):
        z = 1.5 + (w - 3) * k / n
        pr += [(r, z), (r - 2.6, z + (w - 3) / n / 2)]
    pr += [(r, w - 1.5), (r, w), (r * 0.86, w), (r * 0.84, w - 5), (r * 0.5, w - 5), (r * 0.45, w), (8, w), (8, 0)]
    return M.merge([M.lathe(pr, 56, 24), M.xform(M.bolt(16), T(0, 0, w - 1))])


def belt_loop(circles: list[tuple[float, float, float]], w: float, th: float) -> Array:
    """Flat belt around pulleys (centre u, v, radius), extruded along +h."""
    o = M.hull(np.vstack([M.circle(r + th, 60, u, v) for u, v, r in circles]))
    i = M.hull(np.vstack([M.circle(r, 60, u, v) for u, v, r in circles]))

    def res(p: Array, n: int = 200) -> Array:
        q = np.vstack([p, p[:1]])
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
        c = p.mean(0)
        k = np.column_stack([np.interp(np.linspace(0, s[-1], 1200, endpoint=False), s, q[:, j]) for j in (0, 1)])
        a = np.arctan2(k[:, 1] - c[1], k[:, 0] - c[0])
        order = np.argsort(a)
        tgt = np.linspace(-math.pi, math.pi, n, endpoint=False)
        return np.column_stack([np.interp(tgt, a[order], k[order, j], period=2 * math.pi) for j in (0, 1)])
    return M.ring_extrude(res(o), res(i), w, 0.5)


def alternator(r: float) -> tuple[Array, Array]:
    b = [M.lathe([(0, 0), (r * 0.8, 0), (r, 8), (r, r * 1.5), (r * 0.8, r * 1.62), (0, r * 1.62)], 40, 25)]
    fins = [M.xform(M.rbox(3.2, 10, r * 1.1, 1.4, 0.8), R("z", 15 * k) @ T(0, r + 1, r * 0.75)) for k in range(24)]
    return M.merge(b + fins), M.xform(pulley(r * 0.55, 22), T(0, 0, r * 1.62 + 6))


# ------------------------------------------------------------------ assembly
_mem: dict[Any, Any] = {}


def _once(k: Any, f: Any) -> Any:
    if k not in _mem:
        if len(_mem) > 60:
            _mem.clear()
        _mem[k] = f()
    return _mem[k]


def single(e: Any) -> Any:
    q = copy.copy(e)
    q.cylinders, q.layout = 1, "inline"
    return q


def engine_nodes(d: Any, theta: float = 0.0, rpm: float = 3000.0, mode: str = "cut", explode: float = 0.0, base: Array | None = None,
                 one: bool = False, flat: bool = False) -> list[Node]:
    """``mode``: 'cut' = every bank opened along its cylinder axes, 'full' = closed engine with ancillaries,
    'slice' = one cylinder cut across the crank (use with ``one``), 'strip' = cylinders and crank train only,
    cut lengthwise.  ``flat`` lays the two banks of a V or boxer engine out above and below the crank.  ``base`` places the engine (crank axis at its origin)."""
    e = single(d.engine) if one else d.engine
    D = Dims(e)
    ind = d.induction
    base = np.eye(4) if base is None else base
    phases = E.cylinder_phases(e)
    banks = [E.bank_direction(e, i) for i in range(D.n)]
    if flat and D.twin:
        banks = [0.0 if b == max(banks) else 180.0 for b in banks]
    sig = (e.layout, flat, D.n, D.B, D.Sk, D.L, round(D.hc, 2), D.dvi, D.dve, e.valves_per_cylinder, e.bank_angle, tuple(np.round(phases, 2)), one)
    out: list[Node] = []
    full = mode == "full"

    def add(key: Any, mesh: Any, mat: Mat, m: Array, pid: str, **kw: Any) -> None:
        out.append(Node((key, sig), mesh, mat, base @ m, pid, **kw))
    spin = R("x", -(theta % 720.0))
    inner = not full
    strip = mode == "strip"
    cr = lambda i: (lambda: _once(("crank", sig), lambda: crankshaft(D, phases, banks, one))[i])      # noqa: E731
    if inner:
        add(("crank", 0), cr(0), POLISHED if one else GROUND, spin, "crankshaft", clip=False)
        add(("crank", 1), cr(1), FORGED, spin, "counterweight" if one else "crankshaft", clip=False)
    if not one and not strip:
        x0, _ = crank_length(D)
        fm = spin @ T(x0 - 6, 0, 0) @ R("y", -90)
        fw = lambda i: (lambda: _once(("fly", sig), lambda: flywheel(D))[i])                       # noqa: E731
        add(("fly", 0), fw(0), STEEL, fm, "flywheel", clip=False)
        add(("fly", 1), fw(1), DARK_STEEL, fm, "flywheel", clip=False)
    order = sorted(set(banks), key=lambda q: -q)
    xs_all = {bk: [D.slot_x(i) for i in range(D.n) if banks[i] == bk] for bk in order}

    # ---- moving parts per cylinder
    if inner:
        for i in range(D.n):
            bk = banks[i]
            bm = R("x", -bk)
            loc = (theta - phases[i]) % 720.0
            tr = math.radians(loc)
            x = 0.0 if one else D.slot_x(i)
            pu, pv = D.a * math.sin(tr), D.a * math.cos(tr)
            s = pv + math.sqrt(D.L ** 2 - pu ** 2)
            ex = T(0, 0, explode * D.B * 1.7)
            ang = math.degrees(math.atan2(-pu, s - pv))
            rm = bm @ ex @ T(x, pu, pv) @ R("x", -ang)
            add("rod", lambda: conrod(D.L, D.B, D.pin_r, D.wp), FORGED if not one else Mat((0.42, 0.42, 0.43), 1.0, 0.40, kind=3), rm, "conrod", clip=False)
            add("shell", lambda: shells(D.pin_r, D.B), BRONZE, rm, "conrod", clip=False)
            pm = bm @ ex @ T(x, 0, s) @ (R("z", 90) if one else np.eye(4))
            hot = max(0.0, 1.0 - abs(loc - 380) / 120.0) if E.stroke_name(loc) == "power" else 0.0
            pmat = PISTON.tint((0.75, 0.30, 0.16), 0.45 * hot)
            # opened pistons show their section in the cutaway; elsewhere they stay whole
            add("piston", lambda: piston(D.B, D.ch), pmat, pm, "piston", clip=one)
            add("rings", lambda: rings(D.B, D.ch), BLACK_OXIDE, pm, "rings", clip=one)
            wl = D.B * 0.78
            add("wpin", lambda: M.xform(M.cyl(D.wp, wl, 1.5, D.wp * 0.55, 40), T(-wl / 2, 0, 0) @ R("y", 90)), POLISHED, pm if not one else bm @ ex @ T(x, 0, s), "wrist_pin", clip=False)

    # ---- banks
    for bi, bk in enumerate(order):
        xs = [0.0] if one else xs_all[bk]
        bm = R("x", -bk)
        sg = 1 if bk >= 0 else -1                    # mirrored so that the intake side faces the V
        hm = bm @ S(1, sg, 1)
        lift = explode * D.B * 2.6
        up = bm @ T(0, 0, lift)
        uph = up @ S(1, sg, 1)
        nb = (base[:3, :3] @ bm[:3, :3])
        plane = None
        if strip:
            n = np.array((0.0, -1.0, 0.0))
            plane = (*n, 0.0)
        elif mode == "cut":
            n = nb @ np.array((0.0, -1.0 if e.layout == "inline" else (sg if e.layout == "v" else -1.0 * sg), 0.0))
            if e.layout == "boxer":
                n = base[:3, :3] @ np.array((0.0, 0.0, 1.0))
            plane = (*n, -float(n @ base[:3, 3]))
        cv = dict(plane=plane) if plane else {}
        if one and mode == "slice":
            cv = {}
        block_mat = CAST_IRON if e.fuel == "diesel" else CAST_ALU
        bb = lambda q, xs=tuple(xs), bi=bi: (lambda: _once(("bank", sig, bi), lambda: block_bank(D, list(xs)))[q])      # noqa: E731
        solid = not full
        add(("liner", bi), bb("liner"), GROUND, bm, "cylinder", **cv)
        add(("bank", bi), bb("cast"), block_mat, bm, "block", **cv)
        if solid:
            add(("water", bi), bb("water"), WATER, bm, "water_jacket", cap=(0.010, 0.16, 0.26), **cv)
        hd = lambda q: (lambda: _once(("head", sig), lambda: head(D, one))[q])                                        # noqa: E731
        add("head", hd("cast"), CAST_ALU, uph @ T(0, 0, D.deck), "head", **cv)
        if solid:
            for xo in xs:
                add("guides", hd("guides"), BRONZE, uph @ T(xo, 0, D.deck), "head", clip=False)
        if solid:
            _valves(add, d, e, D, xs, [i for i in range(D.n) if banks[i] == bk], phases, theta, rpm, uph, one)
        if full or mode == "cut":
            add("cover", lambda: cam_cover(D), COVER, uph @ T(0, 0, D.deck + explode * D.B * 1.2), "head", **cv)
        # manifolds
        if not one and not strip and (full or explode < 0.02):
            turbo = ind.kind == "turbo"
            vee = e.layout == "v"
            im = lambda q, xs=tuple(xs), bk=bk, vee=vee: (lambda: _once(("im", sig, bk, d.engine.intake_runner), lambda: intake_manifold(D, list(xs), 1, bk, vee))[q])  # noqa: E731
            ih = lambda q, xs=tuple(xs), bk=bk, tb=turbo: (lambda: _once(("eh", sig, bk, tb), lambda: exhaust_header(D, list(xs), tb))[q])  # noqa: E731
            show_in = full or e.layout != "inline"
            if show_in:
                add(("imr", bk, d.engine.intake_runner), im("run"), ALU, hm, "intake_port", clip=False)
                pl = im("pl")()
                if not vee or bi == 0:
                    py, pz = pl[0], pl[1]
                    w = (hm @ np.array((0, py, pz, 1.0)))[:3]
                    if vee:
                        w = np.array((0.0, 0.0, w[2]))
                    add(("plen", bk, round(w[1]), round(w[2])), lambda w=w: plenum(D, w[1], w[2]), CAST_ALU, np.eye(4), "intake_port", clip=False)
                    tbd = lambda q, w=w: (lambda: _once(("tbd", sig, round(w[1]), round(w[2])), lambda: throttle_body(D, w[1], w[2]))[q])  # noqa: E731
                    add(("thb", bk, round(w[1]), round(w[2])), tbd(0), ALU, np.eye(4), "throttle", clip=False)
                    add(("thp", bk, round(w[1]), round(w[2])), tbd(1), STEEL, np.eye(4), "throttle", clip=False)
            add(("ehr", bk, turbo), ih(0), HEADER, hm, "exhaust_port", clip=False)
            add(("ehf", bk, turbo), ih(1), DARK_STEEL, hm, "exhaust_port", clip=False)
            if turbo and (bi == 0 or e.layout == "v"):
                r = max(D.B * 0.62, 46.0)
                h = D.deck + D.hh * 0.30
                cu, cvv = D.hwb + 10 + D.B * 1.05, h - D.B * 0.72 - r * 1.05
                tm = hm @ T(-r * 0.62, cu, cvv)
                if sg < 0:
                    tm = tm @ S(1, -1, 1)
                for nm, mt, pid in (("cold", CAST_ALU, "turbo"), ("hot", CAST_IRON.tint((0.3, 0.16, 0.1), 0.5), "turbo"), ("chra", CAST_IRON, "turbo"), ("wheel", POLISHED, "turbo")):
                    mm = tm if nm != "wheel" else tm @ R("x", theta * 6.0)
                    out.append(Node(("turbo", nm, round(r)), (lambda nm=nm: _once(("turbo", round(r)), lambda: turbocharger(r))[nm]), mt, base @ mm, pid, clip=False))

    if strip:
        return out
    # ---- crankcase and sump
    cc = lambda q: (lambda: _once(("case", sig), lambda: crankcase(D, one))[q])                          # noqa: E731
    cplane = None
    if mode == "cut":
        n = base[:3, :3] @ np.array((0.0, -1.0, 0.0))
        cplane = (*n, -float(n @ base[:3, 3]))
    ck = dict(plane=cplane) if cplane else {}
    add("case", cc("case"), CAST_IRON if e.fuel == "diesel" else CAST_ALU, np.eye(4), "block", **ck)
    if not one:
        add("mwalls", cc("walls"), CAST_ALU if e.fuel != "diesel" else CAST_IRON, np.eye(4), "block", **ck)
    dn = T(0, 0, -explode * D.B * 1.6)
    add("pan", cc("pan"), Mat((0.075, 0.078, 0.085), 0.6, 0.42), dn, "sump", **ck)
    if inner:
        add("oil", cc("oil"), OIL, dn, "sump", cap=(0.42, 0.17, 0.012), **ck)

    # ---- timing drive and accessory belt at the front
    if not one:
        xf = D.length / 2 + 18
        r1 = max(D.jr * 0.9, 24.0)
        loops = []
        for bi, bk in enumerate(order):
            sg = 1 if bk >= 0 else -1
            hm = R("x", -bk) @ S(1, sg, 1)
            cams = []
            for intake in (True, False):
                su, cv_ = D.valve_axis(intake)
                u0 = D.ui if intake else D.ue
                k = D.stem + D.base + 6
                cams.append((u0 + su * k, D.deck + cv_ * k))
            r2 = min(2 * r1, (cams[1][0] - cams[0][0]) / 2 - 3)
            xb = xf + bi * 13
            loops.append((xb, hm, cams, r2))
            cir = [(0.0, 0.0, r2 / 2)] + [(u, v, r2) for u, v in cams]
            add(("tbelt", bi, round(r2, 1)), lambda cir=cir: M.xform(belt_loop(cir, 11, 3.0), E2X), BELT, hm @ T(xb, 0, 0), "timing", clip=False)
            for j, (u, v) in enumerate(cams):
                z = max(16, int(r2 / 1.6))
                add(("cspr", round(r2, 1)), lambda r2=r2, z=z: M.xform(M.gear(z, 2 * r2 / z, 12, 0, 8, 14, 5, 5, slices=2), R("y", 90)), DARK_STEEL,
                    hm @ T(xb + 5.5, u, v) @ R("x", -theta / 2), "timing", clip=False)
        r2 = loops[0][3]
        z = max(9, int(r2 / 3.2))
        add(("kspr", round(r2, 1)), lambda: M.xform(M.gear(z, r2 / z, 28, 0, 8, slices=2), R("y", 90)), DARK_STEEL, spin @ T(xf + 13, 0, 0), "timing", clip=False)
        px = xf + 13 * len(order) + 20
        rp = max(D.a * 1.05 + 22, 58.0)
        add(("dpul", round(rp)), lambda: M.xform(pulley(rp, 26), R("y", 90)), BLACK_OXIDE, spin @ T(px, 0, 0), "crankshaft", clip=False)
        if full:
            ra = 52.0
            ay, az = (D.case + 46, D.a + 66) if e.layout != "boxer" else (D.case * 0.55, D.B * 0.9 + 88)
            am = T(px - ra * 1.62 - 4, ay, az) @ R("y", 90)
            alt = lambda q: (lambda: _once(("alt", 52), lambda: alternator(ra))[q])                                # noqa: E731
            add(("alt", 0), alt(0), CAST_ALU, am, "block")
            add(("alt", 1), alt(1), STEEL, am, "block")
            cir = [(0.0, 0.0, rp - 2), (ay, az, ra * 0.55 - 1)]
            add(("abelt", round(rp), round(ay), round(az)), lambda: M.xform(belt_loop(cir, 20, 4.0), E2X), BELT, T(px + 3, 0, 0), "timing", clip=False)
            add("filter", lambda: M.lathe([(0, 0), (38, 0), (40, 3), (40, 78), (34, 88), (0, 90)], 40, 25), Mat((0.55, 0.05, 0.02), 0.1, 0.35, 0.5),
                T(-D.length * 0.18, -D.case - 4, -4) @ R("x", 104), "sump")
    return out


def _valves(add: Any, d: Any, e: Any, D: Dims, xs: list[float], idx: list[int], phases: list[float], theta: float, rpm: float, hm: Array, one: bool) -> None:
    diesel = e.fuel == "diesel"
    cam_sig = (e.intake_open, e.intake_close, e.exhaust_open, e.exhaust_close, e.intake_lift, e.exhaust_lift, e.vvt_intake, e.vvt_exhaust,
               round(rpm / 250) if e.vvt_intake or e.vvt_exhaust else 0)
    rq = round(rpm / 250) * 250.0 if e.vvt_intake or e.vvt_exhaust else rpm
    dxs = _valve_x(D, one)
    for x, i in zip(xs, idx):
        loc = (theta - phases[i]) % 720.0
        for intake in (True, False):
            su, cv = D.valve_axis(intake)
            u0 = D.ui if intake else D.ue
            dv = D.dvi if intake else D.dve
            lift = (E.intake_lift if intake else E.exhaust_lift)(e, loc, rpm)
            sw = dv * 0.36
            pid = "intake_valve" if intake else "exhaust_valve"
            mat = STEEL if intake else INCONEL
            free = D.stem - 14 - D.stem * 0.50
            for dx in dxs:
                fr = hm @ T(0, 0, D.deck) @ M.frame((x + dx, u0, 0), (0, su, cv), (1, 0, 0))
                mv = fr @ T(0, 0, -lift)
                add(("valve", dv), lambda dv=dv: valve(dv, D.stem), mat, mv, pid, clip=False)
                add(("spring", dv), lambda sw=sw: M.spring(sw, 1.9, free, 6.8, 10, 24), SPRING_BLUE, fr @ T(0, 0, D.stem * 0.50) @ S(1, 1, (free - lift) / free), "valve_spring", clip=False)
                add(("ret", dv), lambda sw=sw: retainer(sw), DARK_STEEL, mv @ T(0, 0, D.stem - 14), "valve_spring", clip=False)
                add(("bucket", dv), lambda sw=sw: bucket(sw * 1.42), STEEL, mv @ T(0, 0, D.stem + 3), pid, clip=False)
                w = 13.0 if len(dxs) > 1 else 17.0
                k = D.stem + D.base + 6 - 3
                cm = fr @ T(0, 0, k + 0.0)
                # the lobe is drawn with the valve towards -v; cam speed is half the crank speed
                add(("lobe", intake, w) + cam_sig, lambda intake=intake, w=w: cam_lobe(e, intake, rq, D.base, w), GROUND, cm @ R("x", loc / 2.0), "camshaft_in" if intake else "camshaft_ex", clip=False)
        if diesel:
            add("inj", lambda: M.lathe([(0, 0), (2.2, 0), (3.4, 5), (3.6, 26), (6.4, 28), (6.4, 58), (10.5, 62), (10.5, D.hh * 0.98), (6, D.hh * 1.04), (6, D.hh * 1.16), (0, D.hh * 1.16)], 30, 25),
                ZINC, hm @ T(x, 0, D.deck - 2.0), "injector", clip=False)
        else:
            sp = lambda q: (lambda: _once(("plug", round(D.hh)), lambda: spark_plug(D.hh * 0.98))[q])             # noqa: E731
            pm = hm @ T(x, 0, D.deck + 3.2)
            add(("plug", 0), sp("shell"), ZINC, pm, "spark_plug", clip=False)
            add(("plug", 1), sp("ceramic"), CERAMIC, pm, "spark_plug", clip=False)
            add(("plug", 2), sp("tip"), STEEL, pm, "spark_plug", clip=False)
    # camshaft core shafts
    for intake in (True, False):
        su, cv = D.valve_axis(intake)
        u0 = D.ui if intake else D.ue
        k = D.stem + D.base + 3
        ln = D.length + (36 if not one else 0)
        c = (u0 + su * k, D.deck + cv * k)

        def shaft(ln: float = ln) -> Array:
            p = [M.cyl(9.6, ln, 1.0, seg=32)]
            if not one:
                p += [M.xform(M.cyl(13.5, D.pitch * 0.16, 1.0, seg=36), T(0, 0, ln * 0 + 18 + D.pitch * i - D.pitch * 0.08)) for i in range(D.throws + 1)]
            return M.xform(M.merge(p), T(-ln / 2, 0, 0) @ R("y", 90))
        add(("camshaft", round(ln)), shaft, GROUND, hm @ T(0, c[0], c[1]) @ R("x", -theta / 2), "camshaft_in" if intake else "camshaft_ex", clip=False)

