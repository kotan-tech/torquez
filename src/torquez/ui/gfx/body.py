"""The car body: one smooth surface computed from the design.

The shape is an implicit function (lower body and cabin, each the rounded intersection of a side
silhouette, a plan outline and a cross-section), turned into a mesh with surface nets and
projected back onto the exact surface, so reflections run cleanly over the panels.  Windows, lamps,
grille, trim and panel gaps are painted into a mask atlas that the renderer cuts out or shades."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QBrush, QColor, QFont, QImage, QPainter, QPainterPath, QPainterPathStroker, QPen,
                           QTransform)

from ...core import chassis as C
from . import mesh as M

Array = np.ndarray


def smax(a: Array, b: Array, r: Any) -> Array:
    """Rounded maximum (circular fillet of radius r)."""
    u, v = np.maximum(r + a, 0.0), np.maximum(r + b, 0.0)
    return np.minimum(-r, np.maximum(a, b)) + np.hypot(u, v)


def smin(a: Array, b: Array, r: Any) -> Array:
    return -smax(-a, -b, r)


def step(x: Array, a: float, b: float) -> Array:
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


class Shape:
    """All body dimensions derived from a design, and its signed distance function (mm, z up, x rearwards)."""

    def __init__(self, d: Any) -> None:
        b = d.body
        self.d = d
        self.L, self.W, self.H = float(b.length), float(b.width), float(b.height)
        self.style = b.style
        self.clr = float(b.ground_clearance)
        tf, tr = C.safe_tyre(d.tyres.front), C.safe_tyre(d.tyres.rear)
        self.rf, self.rr = tf.diameter / 2, tr.diameter / 2
        self.tf, self.tr = tf, tr
        self.xf, self.xr = float(b.front_overhang), float(b.front_overhang + b.wheelbase)
        self.track_f, self.track_r = float(b.track_front), float(b.track_rear)
        self.arch_f, self.arch_r = self.rf + 34, self.rr + 34
        pts = sorted(([float(x) * self.L, max(float(z) * self.H, self.clr + 60)] for x, z in b.profile), key=lambda q: q[0])
        self._profile(np.asarray(pts))
        self._grids()

    # --------------------------------------------------------------- silhouettes
    def _profile(self, pts: Array) -> None:
        L, H = self.L, self.H
        # smooth outline through the design points
        q = M.smooth_path(np.column_stack([pts, np.zeros(len(pts))]), 700)[:, :2]
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
        ds = s[-1] / (len(q) - 1)
        k = np.arange(-60, 61)
        w = np.exp(-0.5 * (k * ds / 44.0) ** 2)
        w /= w.sum()
        ext = np.vstack([2 * q[0] - q[60:0:-1], q, 2 * q[-1] - q[-2:-62:-1]])
        q = np.column_stack([np.convolve(ext[:, i], w, "valid") for i in (0, 1)])
        q[:, 0] = np.clip(q[:, 0], 0, L)
        self.top = q
        xs = np.linspace(0, L, 801)
        x_, z_ = q[:, 0], q[:, 1]
        order = np.argsort(x_, kind="stable")
        self.xs = xs
        self.zt = np.interp(xs, x_[order], z_[order])
        # windscreen: the steepest rise between 15 % and 65 % of the length
        i = np.arange(len(pts) - 1)
        slope = (pts[i + 1, 1] - pts[i, 1]) / np.maximum(pts[i + 1, 0] - pts[i, 0], 1)
        mid = (pts[i + 1, 0] + pts[i, 0]) / 2
        ok = (mid > 0.12 * L) & (mid < 0.68 * L)
        iw = int(np.argmax(np.where(ok, slope, -9)))
        self.xw0, self.zw0 = pts[iw]                                    # cowl
        self.xw1, self.zw1 = pts[iw + 1]                                # windscreen header
        # rear window: walk back from the roof until the outline is down at deck or belt height
        belt_r = self.zw0 + 0.045 * H
        jr = iw + 1
        for j in range(iw + 1, len(pts)):
            if pts[j, 1] >= 0.90 * H:
                jr = j
        self.xb0, self.zb0 = pts[jr]                                    # end of the roof
        jb = jr + 1
        while jb < len(pts) - 1 and pts[jb, 1] > belt_r + 0.035 * H:
            jb += 1
        jb = min(jb, len(pts) - 1)
        x1, z1 = pts[jb]
        if z1 < belt_r:                                                 # cross the belt inside this segment
            x0_, z0_ = pts[jb - 1]
            u = (z0_ - belt_r) / max(z0_ - z1, 1)
            x1, z1 = x0_ + (x1 - x0_) * np.clip(u, 0, 1), belt_r
        self.xb1, self.zb1 = float(x1), float(z1)
        self.notch = self.xb1 < 0.90 * L                                # separate boot lid
        self.belt0, self.belt1 = float(self.zw0) - 6, float(max(self.zb1, self.zw0 + 0.012 * H) if self.notch else self.zw0 + 0.050 * H)

    def belt(self, x: Array) -> Array:
        u = np.clip((np.asarray(x, float) - self.xw0) / max(self.xb1 - self.xw0, 1), 0, 1.15)
        return self.belt0 + (self.belt1 - self.belt0) * (0.62 * u + 0.38 * u * u)

    def low_top(self, x: Array) -> Array:
        """Top line of the lower body: bonnet, belt, boot lid."""
        zt = np.interp(x, self.xs, self.zt)
        bl = self.belt(x)
        inside = step(x, self.xw0 - 160, self.xw0 + 60) * (1 - step(x, self.xb1 - 60, self.xb1 + 160) if self.notch else 1.0)
        return np.where(inside > 0, np.minimum(zt, bl) * inside + zt * (1 - inside), zt)

    def bottom(self, x: Array) -> Array:
        c = self.clr
        return c + 70 * (1 - step(x, 0, 520)) + 95 * step(x, self.xr + self.rr * 0.7, self.L)

    def _grids(self) -> None:
        """Signed distance of the two silhouettes on a regular (x, z) grid."""
        h = 16.0
        self.h = h
        self.gx = np.arange(-240, self.L + 240 + h, h)
        self.gz = np.arange(-40, self.H + 200 + h, h)
        n = 300
        xs = np.linspace(2, self.L - 2, n)
        lt = self.low_top(xs)
        up = np.column_stack([xs, lt])
        lo = np.column_stack([xs, self.bottom(xs)])[::-1]
        # rounded nose and tail between bumper top and bottom
        self.low_poly = np.vstack([up, lo])
        front = self.top[self.top[:, 0] < 0.16 * self.L]
        if len(front) > 4:
            keep = up[up[:, 0] > front[-1, 0]]
            tail = self.top[(self.top[:, 0] > 0.93 * self.L)]
            if self.notch or not len(tail):
                pass
            else:
                tail = tail[tail[:, 1] < self.belt(tail[:, 0]) + 1]
            if len(tail) > 2:
                keep = keep[keep[:, 0] < tail[0, 0]]
            self.low_poly = np.vstack([front, keep, tail, lo])
        cab_x = self.top[(self.top[:, 0] > self.xw0 - 420) & (self.top[:, 0] < min(self.xb1 + 420, self.L + 1))]
        zlow = min(self.belt0, self.belt1) - 230
        self.cab_poly = np.vstack([[cab_x[0, 0], zlow], cab_x, [cab_x[-1, 0], zlow]])
        self.g_low = self._sdf(self.low_poly)
        self.g_cab = self._sdf(self.cab_poly)

    def _sdf(self, poly: Array) -> Array:
        X, Z = np.meshgrid(self.gx, self.gz, indexing="ij")
        p = np.column_stack([X.ravel(), Z.ravel()]).astype(np.float32)
        a = _simplify(poly, 0.35).astype(np.float32)
        e = np.roll(a, -1, 0) - a
        keep = np.hypot(e[:, 0], e[:, 1]) > 1e-3
        a, e = a[keep], e[keep]
        best = np.full(len(p), 1e12, np.float32)
        ee = np.sum(e * e, 1)
        for i in range(0, len(p), 6000):
            q = p[i:i + 6000, None] - a[None]
            t = np.clip(np.einsum("ijk,jk->ij", q, e) / ee, 0, 1)
            r = q - e[None] * t[..., None]
            best[i:i + 6000] = np.min(r[..., 0] ** 2 + r[..., 1] ** 2, 1)
        path_in = np.zeros(len(p), bool)
        b = a + e
        for i in range(len(a)):
            y0, y1 = a[i, 1], b[i, 1]
            if y0 == y1:
                continue
            c = (p[:, 1] >= min(y0, y1)) & (p[:, 1] < max(y0, y1))
            path_in[c] ^= p[c, 0] < a[i, 0] + (p[c, 1] - y0) / (y1 - y0) * (b[i, 0] - a[i, 0])
        g = np.sqrt(best) * np.where(path_in, -1, 1)
        g = g.reshape(X.shape).astype(float)
        # gentle smoothing keeps second derivatives, and so reflections, continuous
        for ax in (0, 1):
            k = np.array([1, 4, 6, 4, 1]) / 16
            pad = [(2, 2) if i == ax else (0, 0) for i in (0, 1)]
            q = np.pad(g, pad, "edge")
            g = sum(w * np.take(q, range(i, i + g.shape[ax]), axis=ax) for i, w in enumerate(k))
        return g

    def _sample(self, g: Array, x: Array, z: Array) -> Array:
        """Quadratic B-spline interpolation (smooth first derivatives)."""
        u = np.clip((x - self.gx[0]) / self.h, 1, len(self.gx) - 2.001)
        v = np.clip((z - self.gz[0]) / self.h, 1, len(self.gz) - 2.001)
        i, j = np.rint(u).astype(np.int32), np.rint(v).astype(np.int32)
        i, j = np.clip(i, 1, len(self.gx) - 2), np.clip(j, 1, len(self.gz) - 2)
        a, b = u - i, v - j
        wa = (0.5 * (0.5 - a) ** 2, 0.75 - a * a, 0.5 * (0.5 + a) ** 2)
        wb = (0.5 * (0.5 - b) ** 2, 0.75 - b * b, 0.5 * (0.5 + b) ** 2)
        out = 0.0
        for p in range(3):
            for q in range(3):
                out = out + wa[p] * wb[q] * g[i + p - 1, j + q - 1]
        return out

    # --------------------------------------------------------------- plan and section
    def plan(self, x: Array) -> Array:
        """Half width of the widest section at x."""
        hw = self.W / 2
        nf, nr = self.xf + 80, self.L - self.xr + 60
        a = np.clip((nf - x) / nf, 0, 1.4)
        b = np.clip((x - (self.L - nr)) / nr, 0, 1.4)
        return hw * (1 - 0.235 * a ** 2.5 - 0.150 * b ** 2.6)

    def shoulder(self, x: Array) -> Array:
        return self.H * (0.468 + 0.050 * np.clip((x - self.xf) / (self.L - self.xf), 0, 1))

    def half_width(self, x: Array, z: Array) -> Array:
        """Lower-body half width at (x, z): tuck-under, scallop, shoulder crease, wheel-arch flares."""
        w = self.plan(x)
        zs = self.shoulder(x)
        sill = self.clr + 40
        lo = np.clip((zs - z) / (zs - sill), 0, 1.4)
        hi = np.clip((z - zs) / (0.20 * self.H), 0, 1.6)
        mid = step(x, self.xf + 150, self.xf + 700) * (1 - step(x, self.xr - 650, self.xr - 120))
        out = w - 20 * lo ** 1.7 - 26 * hi ** 1.6
        out = out - 17 * mid * np.exp(-((z - (sill + (zs - sill) * 0.52)) / 82.0) ** 2)      # door scallop
        out = out + 13 * mid * np.exp(-((z - (sill + 58)) / 46.0) ** 2)                      # sill
        crease = np.sqrt((z - zs) ** 2 + 70.0)
        body = step(x, self.xf - 60, self.xf + 380) * (1 - 0.7 * step(x, self.xr + 260, self.L))
        out = out + 10 * body * np.exp(-crease / 40.0)
        for xc, ra in ((self.xf, self.arch_f), (self.xr, self.arch_r)):
            zc = ra - 34
            r = np.hypot(x - xc, (z - zc))
            out = out + 17 * np.exp(-((np.maximum(r, ra) - ra) / 78.0) ** 2) * step(z, zc * 0.35, zc * 1.05)
        return out

    def cabin_width(self, x: Array, z: Array) -> Array:
        belt = self.belt(x)
        w0 = self.half_width(x, belt - 40) - 20
        h = np.clip(z - belt, -200, 700)
        taper = 46 * step(x, (self.xw1 + self.xb0) / 2, self.xb1 + 150) + 16 * (1 - step(x, self.xw0, self.xw1 + 200))
        return w0 - 0.215 * h - 0.00026 * h * np.abs(h) - taper

    def f(self, p: Array) -> Array:
        """Signed distance (approximately) of the painted body, negative inside."""
        x, y, z = p[:, 0], np.abs(p[:, 1]), p[:, 2]
        W2 = self.W / 2
        v = np.clip(y / W2, 0, 1.1)
        # lower body
        nose = 1 - step(x, 0, self.xf + 200)
        tail = step(x, self.xr - 100, self.L)
        crown = 30 * v ** 2 * (1 - 0.45 * step(x, self.xw0 - 200, self.xw0))
        sx = x - nose * 150 * v ** 2.2 + tail * 85 * v ** 2.4
        hood = step(x, 0.08 * self.L, 0.2 * self.L) * (1 - step(x, self.xw0 - 200, self.xw0 + 50))
        bulge = 9 * hood * np.exp(-((v - 0.47) / 0.10) ** 2)                                # twin bonnet creases
        d1 = self._sample(self.g_low, sx, z + crown * step(z, self.H * 0.42, self.H * 0.62) - bulge)
        d2 = (y - self.half_width(x, z)) * 0.97
        rr = 58 - 30 * step(x, self.xw0 - 60, self.xw0 + 120) * ((1 - step(x, self.xb1 - 60, self.xb1 + 160)) if self.notch else 1.0) + 14 * nose
        low = smax(d1, d2, rr)
        # cabin
        fr = 1 - step(x, self.xw0 + 60, self.xw1 + 260)
        rrr = step(x, self.xb0 - 100, self.xb1)
        cx = x - fr * 175 * v ** 2.3 + rrr * 120 * v ** 2.3
        c1 = self._sample(self.g_cab, cx, z + 26 * v ** 2)
        c2 = (y - self.cabin_width(x, z)) * 0.93
        cab = smax(c1, c2, 72.0)
        return smin(low, cab, 16.0)

    def normal(self, p: Array, e: float = 5.0) -> Array:
        n = np.empty_like(p)
        for k in range(3):
            a, b = p.copy(), p.copy()
            a[:, k] += e
            b[:, k] -= e
            n[:, k] = self.f(a) - self.f(b)
        return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)

    def side_y(self, x: Any, z: Any) -> Array:
        """y of the body side at (x, z), for parts mounted on the skin."""
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
        lo, hi = np.zeros(x.size), np.full(x.size, self.W * 0.62)
        for _ in range(26):
            m = (lo + hi) / 2
            i = self.f(np.column_stack([x.ravel(), m, z.ravel()])) < 0
            lo, hi = np.where(i, m, lo), np.where(i, hi, m)
        return lo.reshape(x.shape)

    def front_x(self, y: Any, z: Any, rear: bool = False) -> Array:
        """x of the nose (or tail) at (y, z)."""
        y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float))
        a = np.full(y.size, self.L + 60.0 if rear else -60.0)
        b = np.full(y.size, self.L * (0.8 if rear else 0.2))
        for _ in range(26):
            m = (a + b) / 2
            i = self.f(np.column_stack([m, y.ravel(), z.ravel()])) < 0
            a, b = np.where(i, a, m), np.where(i, m, b)
        return b.reshape(y.shape)

    def top_z(self, x: Any, y: Any) -> Array:
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
        a, b = np.full(x.size, self.H + 150.0), np.full(x.size, self.H * 0.30)
        for _ in range(26):
            m = (a + b) / 2
            i = self.f(np.column_stack([x.ravel(), y.ravel(), m])) < 0
            a, b = np.where(i, a, m), np.where(i, m, b)
        return b.reshape(x.shape)

    # --------------------------------------------------------------- mesh
    def mesh(self, cell: float = 20.0) -> Array:
        """Surface nets on the +y half, mirrored."""
        xs = np.arange(-60, self.L + 60 + cell, cell)
        ys = np.arange(-1.5, math.ceil((self.W / 2 + 60) / cell) + 1) * cell
        zs = np.arange(self.clr - 40, self.H + 60 + cell, cell)
        nx, ny, nz = len(xs), len(ys), len(zs)
        # coarse pass first: only cells near the surface are evaluated on the fine grid
        k = 4
        cx, cy, cz = xs[::k], ys[::k], zs[::k]
        X, Y, Z = np.meshgrid(cx, cy, cz, indexing="ij")
        cv = self.f(np.column_stack([X.ravel(), Y.ravel(), Z.ravel()])).reshape(X.shape)
        v = cv[np.ix_(np.minimum((np.arange(nx) + k // 2) // k, len(cx) - 1), np.minimum((np.arange(ny) + k // 2) // k, len(cy) - 1),
                      np.minimum((np.arange(nz) + k // 2) // k, len(cz) - 1))].copy()
        near = np.nonzero(np.abs(v) < cell * k * 1.05)
        v[near] = self.f(np.column_stack([xs[near[0]], ys[near[1]], zs[near[2]]]))
        s = v < 0
        c = np.zeros((nx - 1, ny - 1, nz - 1), np.int8)
        for i in (0, 1):
            for j in (0, 1):
                for k in (0, 1):
                    c += s[i:nx - 1 + i, j:ny - 1 + j, k:nz - 1 + k]
        act = (c > 0) & (c < 8)
        idx = np.full(act.shape, -1, np.int64)
        idx[act] = np.arange(int(act.sum()))
        I, J, K = np.nonzero(act)
        p = np.column_stack([xs[I] + cell / 2, ys[J] + cell / 2, zs[K] + cell / 2])
        for _ in range(4):
            e = 4.0
            g = np.empty_like(p)
            for a in range(3):
                q0, q1 = p.copy(), p.copy()
                q0[:, a] -= e
                q1[:, a] += e
                g[:, a] = (self.f(q1) - self.f(q0)) / (2 * e)
            fv = self.f(p)
            stp = g * (fv / np.maximum(np.sum(g * g, 1), 0.15))[:, None]
            ln = np.linalg.norm(stp, axis=1, keepdims=True)
            p = p - stp * np.minimum(1.0, cell * 0.8 / np.maximum(ln, 1e-9))
        n = self.normal(p)
        quads = []
        for ax in range(3):
            o = [slice(None)] * 3
            o1 = [slice(None)] * 3
            o[ax], o1[ax] = slice(0, -1), slice(1, None)
            a, b = s[tuple(o)], s[tuple(o1)]
            e_ = np.argwhere(a != b)
            u_, w_ = (ax + 1) % 3, (ax + 2) % 3
            e_ = e_[(e_[:, u_] > 0) & (e_[:, w_] > 0) & (e_[:, u_] < s.shape[u_] - 1) & (e_[:, w_] < s.shape[w_] - 1)]
            du, dw = np.zeros(3, int), np.zeros(3, int)
            du[u_], dw[w_] = 1, 1
            q = [idx[tuple((e_ - r).T)] for r in (du + dw, dw, 0 * du, du)]
            q = np.stack(q, 1)
            inside_first = a[tuple(e_.T)]
            q = np.where(inside_first[:, None], q, q[:, ::-1])
            quads.append(q)
        q = np.concatenate(quads)
        q = q[(q >= 0).all(1)]
        m = M._emit(p, n, q)
        t = m.reshape(-1, 3, 6)
        t = t[t[:, :, 1].max(1) > 0.01]
        t[:, :, 4] = np.where(t[:, :, 1] <= 0.5, 0.0, t[:, :, 4])
        t[:, :, 1] = np.maximum(t[:, :, 1], 0.0)
        half = t.reshape(-1, 6)
        half[:, 3:] /= np.maximum(np.linalg.norm(half[:, 3:], axis=1, keepdims=True), 1e-9)
        return M.merge([half, M.mirrored(half)])


# ------------------------------------------------------------------ skin masks
@dataclass
class Skin:
    """Uniforms and textures for the body passes of the renderer."""
    version: str
    car: tuple[float, float, float, float]
    atl: tuple[float, float, float, float]
    wheels: tuple[float, float, float, float]
    wheel_r: tuple[float, float, float, float]
    atlas: QImage
    atlas2: QImage
    tyre_r: float = 316.0
    rim_r: float = 216.0
    text: QImage | None = None
    text_version: str = ""

    def keep(self, p: Array, skin: str) -> Array:
        """Software path: which body points are paint (or glass)."""
        a = np.hypot(p[:, 0] - self.wheels[0], p[:, 2] - self.wheels[1]) < self.wheel_r[0]
        b = np.hypot(p[:, 0] - self.wheels[2], p[:, 2] - self.wheels[3]) < self.wheel_r[1]
        ok = ~((np.abs(p[:, 1]) > self.wheel_r[2]) & (a | b))
        L, H = self.car[0], self.atl[3]
        im = self._side()
        u = np.clip((p[:, 0] + 100) / (L + 200) * im.shape[1], 0, im.shape[1] - 1).astype(int)
        v = np.clip((0.5 - p[:, 2] / H * 0.5) * im.shape[0], 0, im.shape[0] - 1).astype(int)
        g = im[v, u] & (np.abs(p[:, 1]) > self.car[3] * 0.30)
        return ok & (g if skin == "glass" else ~g)

    def _side(self) -> Array:
        if not hasattr(self, "_np"):
            q = self.atlas.scaled(1024, 1024).convertToFormat(QImage.Format.Format_RGBA8888)
            self._np = np.frombuffer(bytes(q.constBits()), np.uint8).reshape(1024, 1024, 4)[..., 0] > 127
        return self._np


class _Paint:
    """Painter on one zone of the atlas, in millimetres."""

    def __init__(self, img: QImage, tr: QTransform, clip: QRectF) -> None:
        self.p = QPainter(img)
        self.p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.p.setClipRect(clip)
        self.p.setTransform(tr)
        self.p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)

    def fill(self, path: Any, col: QColor) -> None:
        path = path if isinstance(path, QPainterPath) else _path(path)
        self.p.setPen(Qt.PenStyle.NoPen)
        self.p.setBrush(QBrush(col))
        self.p.drawPath(path)

    def over(self, path: Any, col: QColor) -> None:
        """Fill, replacing whatever was there."""
        self.p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        self.fill(path, col)
        self.p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)

    def line(self, path: Any, col: QColor, w: float) -> None:
        path = path if isinstance(path, QPainterPath) else _path(path)
        pn = QPen(col, w)
        pn.setCapStyle(Qt.PenCapStyle.RoundCap)
        pn.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        self.p.setPen(pn)
        self.p.setBrush(Qt.BrushStyle.NoBrush)
        self.p.drawPath(path)


GLASS, GAP, TRIM = QColor(255, 0, 0), QColor(0, 255, 0), QColor(0, 0, 255)
LAMP_F, LAMP_R, CHROME_ = QColor(255, 0, 0), QColor(0, 255, 0), QColor(0, 0, 255)


def _path(pts: Any, close: bool = True, smooth: bool = False) -> QPainterPath:
    pts = [(float(a), float(b)) for a, b in pts]
    q = QPainterPath()
    if smooth:
        s = M.smooth_path([(a, b, 0) for a, b in pts], 60, closed=close)
        pts = [(a, b) for a, b, _ in s]
    q.moveTo(*pts[0])
    for a in pts[1:]:
        q.lineTo(*a)
    if close:
        q.closeSubpath()
    return q


def _simplify(p: Array, tol: float = 2.5) -> Array:
    """Douglas-Peucker on a closed outline."""
    p = np.asarray(p, float)

    def rec(i: int, j: int, out: list[int]) -> None:
        if j <= i + 1:
            return
        d = p[j] - p[i]
        q = p[i + 1:j] - p[i]
        ln = math.hypot(*d)
        e = np.abs(q[:, 0] * d[1] - q[:, 1] * d[0]) / ln if ln > 1e-6 else np.hypot(q[:, 0], q[:, 1])
        k = int(np.argmax(e))
        if e[k] > tol:
            k += i + 1
            rec(i, k, out)
            out.append(k)
            rec(k, j, out)
    far = int(np.argmax(np.hypot(*(p - p[0]).T)))
    a_: list[int] = []
    b_: list[int] = []
    rec(0, far, a_)
    rec(far, len(p) - 1, b_)
    return p[[0] + a_ + [far] + b_ + [len(p) - 1]]


def _inset(p: Array, r: float) -> Array:
    """Outline shrunk by r (largest piece)."""
    path = _path(_simplify(p))
    s = QPainterPathStroker()
    s.setWidth(2 * r)
    s.setJoinStyle(Qt.PenJoinStyle.BevelJoin)
    polys = path.subtracted(s.createStroke(path)).toSubpathPolygons()
    best = max((np.array([(q.x(), q.y()) for q in g]) for g in polys if len(g) > 3), key=lambda a: abs(M.signed_area(a)), default=np.asarray(p))
    return best


def _round(p: Array, r: float) -> Array:
    """Outline with rounded corners: resampled evenly and smoothed along its length."""
    p = np.asarray(p, float)
    q = np.vstack([p, p[:1]])
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
    n = max(48, int(d[-1] / max(r * 0.25, 2.0)))
    n = min(n, 700)
    u = np.linspace(0, d[-1], n, endpoint=False)
    v = np.column_stack([np.interp(u, d, q[:, i]) for i in (0, 1)])
    ds = d[-1] / n
    k = np.arange(-24, 25)
    w = np.exp(-0.5 * (k * ds / (0.62 * r)) ** 2)
    w /= w.sum()
    return sum(wi * np.roll(v, int(ki), 0) for wi, ki in zip(w, k))


def lamp_front(s: Shape) -> Array:
    """Head lamp outline on the unrolled nose: (arc length from the centre line, height)."""
    z = s.H * 0.468
    w = s.W / 2
    h = 50 if s.style != "suv" else 58
    a = 0.52 * w
    b = 1.30 * w
    return np.array([(a, z - 26), (a + 60, z - 40), (b - 190, z - 30), (b - 60, z + 6), (b, z + 58), (b - 40, z + 72),
                     (b - 230, z + h - 2), (a + 80, z + h - 28), (a, z + h - 44)])


def lamp_rear(s: Shape) -> Array:
    z = min(s.belt1 - 78, s.H * 0.615) if s.notch else s.H * 0.585
    w = s.W / 2
    a, b = 0.42 * w, 1.20 * w
    return np.array([(a, z - 24), (b - 130, z - 40), (b, z - 14), (b + 18, z + 34), (b - 70, z + 46), (a, z + 24)])


def signature(d: Any) -> tuple:
    b = d.body
    return (b.style, b.length, b.width, b.height, b.wheelbase, b.front_overhang, b.ground_clearance, b.track_front, b.track_rear,
            d.tyres.front, d.tyres.rear, tuple(tuple(q) for q in b.profile))


@dataclass
class Body:
    """Everything the views need about one body: shape, mesh, skin."""
    sig: tuple
    shape: Shape
    mesh: Array
    skin: Skin
    fine: bool


_bodies: dict[tuple, Body] = {}


def cached(sig: tuple) -> Body | None:
    return _bodies.get(sig)


def get(d: Any, fine: bool = True) -> Body:
    """The body of a design, cached.  ``fine=False`` may return a coarse mesh (quick, while a value is being dragged)."""
    sig = signature(d)
    b = _bodies.get(sig)
    if b is None or (fine and not b.fine):
        shape = b.shape if b else Shape(d)
        sk = b.skin if b else skin(d, shape, str(hash(sig)))
        b = Body(sig, shape, shape.mesh(20.0 if fine else 42.0), sk, fine)
        if len(_bodies) > 12:
            _bodies.pop(next(iter(_bodies)))
        _bodies[sig] = b
    return b


def skin(d: Any, s: Shape, version: str) -> Skin:
    L, W, H = s.L, s.W, s.H
    N = 4096
    ZH = H + 120.0
    R0 = 0.52 * W
    SH = 1.9 * W                                   # half the unrolled width shown in the nose and tail zones
    im1 = QImage(N, N, QImage.Format.Format_RGBA8888_Premultiplied)
    im2 = QImage(N, N, QImage.Format.Format_RGBA8888_Premultiplied)
    im1.fill(QColor(0, 0, 0, 0))
    im2.fill(QColor(0, 0, 0, 0))
    # zone transforms: u = (x+100)/(L+200), v = .5 - z/ZH*.5 …
    side_t = QTransform(N / (L + 200), 0, 0, -N * 0.5 / ZH, 100 * N / (L + 200), N * 0.5)
    top_t = QTransform(N / (L + 200), 0, 0, N * 0.25 / (W + 200), 100 * N / (L + 200), N * 0.625)
    nose_t = QTransform(N / (2 * SH), 0, 0, -N * 0.25 / ZH, N * 0.25, N)
    tail_t = QTransform(N / (2 * SH), 0, 0, -N * 0.25 / ZH, N * 0.75, N)
    r_side, r_top = QRectF(0, 0, N, N / 2), QRectF(0, N / 2, N, N / 4)
    r_nose, r_tail = QRectF(0, N * 0.75, N / 2, N / 4), QRectF(N / 2, N * 0.75, N / 2, N / 4)

    pick = s.style == "pickup"
    # ---------------------------------------------------------------- side
    a1, a2 = _Paint(im1, side_t, r_side), _Paint(im2, side_t, r_side)
    x0, x1 = s.xw0, min(s.xb1 + 260, L)
    xs = np.linspace(x0 - 80, x1, 160)
    zt = np.interp(xs, s.xs, s.zt)
    bl = s.belt(xs) + 14
    ok = zt > bl + 2
    cab = np.vstack([np.column_stack([xs[ok], zt[ok]]), np.column_stack([xs[ok], bl[ok]])[::-1]])
    frame = _round(_inset(cab, 30), 18)
    glass = _round(_inset(cab, 50), 24)
    soft = s.style == "roadster"
    pillar_b = x0 + (s.xb0 - x0) * (0.60 if s.L < 4000 or soft or s.style == "coupe" else 0.54)
    two_door = soft or s.style == "coupe"
    door_a = max(s.xf + s.arch_f + 90, x0 - 40)
    door_b = min(pillar_b, s.xr - 60)
    a1.fill(frame, TRIM)
    a1.over(glass, GLASS)
    zz = (0.0, H + 100)
    lean = 0.10
    gx0, gx1 = float(glass[:, 0].min()), float(glass[:, 0].max())
    a1.p.save()
    a1.p.setClipPath(_path(glass))
    for xp, wd in ((pillar_b, 58),) + (() if two_door or pick else ((min(s.xr + 40, gx1 - 170), 32),)):
        a1.over([(xp - wd / 2 + lean * (zz[0] - H * 0.8), zz[0]), (xp + wd / 2 + lean * (zz[0] - H * 0.8), zz[0]),
                 (xp + wd / 2 + lean * (zz[1] - H * 0.8), zz[1]), (xp - wd / 2 + lean * (zz[1] - H * 0.8), zz[1])], TRIM)
    a1.p.restore()
    if soft:
        a1.p.save()
        a1.p.setClipPath(_path(cab))
        a1.over([(pillar_b + 40, 0), (L, 0), (L, 3000), (pillar_b + 40, 3000)], TRIM)
        a1.p.restore()
    _ = gx0
    belt_line = _path(np.column_stack([xs[ok], bl[ok] + 20]), False)
    a2.line(belt_line, CHROME_, 9)
    # door cuts
    sill = s.clr + 105

    def door(xa: float, xb: float, arch: bool) -> QPainterPath:
        zb = float(s.belt(np.array([xb]))[0])
        q = QPainterPath()
        if arch:
            q.moveTo(xa, sill)
        else:
            q.moveTo(xa + 34, float(s.belt(np.array([xa]))[0]) + 30)
            q.cubicTo(xa - 6, zb * 0.82, xa - 4, zb * 0.55, xa + 10, sill + 60)
            q.quadTo(xa + 14, sill, xa + 80, sill)
        if arch:
            c = (s.xr, s.arch_r - 34)
            rr = s.arch_r + 46
            t0 = math.asin(max(-1.0, min(1.0, (sill - c[1]) / rr)))
            q.lineTo(c[0] - rr * math.cos(t0), sill)
            for k in range(1, 13):
                a = t0 + (1.05 - t0) * k / 12
                q.lineTo(c[0] - rr * math.cos(a), c[1] + rr * math.sin(a))
            q.quadTo(xb + 10, zb * 0.90, xb + 4, zb + 20)
        else:
            q.lineTo(xb - 60, sill)
            q.quadTo(xb, sill, xb, sill + 60)
            q.lineTo(xb + 6, zb + 30)
        return q
    a1.line(door(door_a, door_b, False), GAP, 6.0)
    doors = [(door_a, door_b)]
    if not two_door and not pick:
        xb = min(s.xr + 40, s.xb1 - 120)
        a1.line(door(door_b + 7, xb, True), GAP, 6.0)
        doors.append((door_b, min(xb, s.xr - 120)))
    # bumper and wing cuts, sill trim, fuel flap, side marker
    a1.line(_path([(s.xf - s.arch_f - 6, s.arch_f * 0.72), (s.xf - s.arch_f - 26, H * 0.44)], False), GAP, 5.5)
    a1.line(_path([(s.xr + s.arch_r + 6, s.arch_r * 0.72), (s.xr + s.arch_r + 30, H * 0.52), (L, H * 0.53)], False), GAP, 5.5)
    lowb = np.column_stack([np.linspace(0, L, 120), s.bottom(np.linspace(0, L, 120)) + 36])
    clad = 95 if s.style in ("suv", "pickup") else 34
    a1.fill(_path(np.vstack([lowb + [0, clad - 34], lowb[::-1] - [0, 160]])), TRIM)
    if s.style in ("suv", "pickup"):
        for xc, ra in ((s.xf, s.arch_f), (s.xr, s.arch_r)):
            q = QPainterPath()
            q.addEllipse(QPointF(xc, ra - 34), ra + 52, ra + 52)
            a1.fill(q, TRIM)
    ff = QPainterPath()
    ff.addRoundedRect(QRectF(min(s.xr + 40, L - 420), H * 0.555, 140, 120), 34, 34)
    a1.line(ff, GAP, 4.5)
    # head and tail lamps where they run round onto the flank are covered by the unrolled zones
    # ---------------------------------------------------------------- top view
    a1.p.end()
    a2.p.end()
    b1, b2 = _Paint(im1, top_t, r_top), _Paint(im2, top_t, r_top)
    yy = np.linspace(-1, 1, 61)
    wcowl = float(s.cabin_width(np.array([s.xw0 + 150.0]), np.array([s.zw0 + 40.0]))[0]) - 34
    whead = float(s.cabin_width(np.array([s.xw1]), np.array([s.zw1 - 30.0]))[0]) - 70
    v = np.abs(yy) * (wcowl / (W / 2))
    lo = np.column_stack([s.xw0 + 26 + 175 * v ** 2.3, yy * wcowl])
    v2 = np.abs(yy) * (whead / (W / 2))
    hi = np.column_stack([s.xw1 - 46 + 120 * v2 ** 2.3, yy * whead])
    b1.fill(np.vstack([lo - [58, 0], lo[::-1] + [30, 0]]), TRIM)                            # scuttle panel
    b1.over(_round(np.vstack([lo, hi[::-1]]), 36), GLASS)
    # rear window seen from above (raked) …
    wr0 = float(s.cabin_width(np.array([s.xb0]), np.array([s.zb0 - 30.0]))[0]) - 80
    wr1 = float(s.cabin_width(np.array([s.xb1 - 60]), np.array([s.belt1 + 40.0]))[0]) - 60
    xg = s.xb0 + (70 if s.notch else max(70, 0.40 * (s.xb1 - s.xb0)))
    lo = np.column_stack([xg - 110 * (np.abs(yy) * wr0 / (W / 2)) ** 2.3, yy * wr0])
    hi = np.column_stack([s.xb1 - 36 - 110 * (np.abs(yy) * wr1 / (W / 2)) ** 2.3, yy * wr1])
    if s.xb1 - s.xb0 > 150:
        if soft:
            b1.fill([(s.xw1 + 20, -W), (s.xb1 + 120, -W), (s.xb1 + 120, W), (s.xw1 + 20, W)], TRIM)
            mid_ = (lo.mean(0) + hi.mean(0)) / 2
            b1.over(_round((np.vstack([lo, hi[::-1]]) - mid_) * 0.72 + mid_, 30), GLASS)
        else:
            b1.fill(_round(np.vstack([lo, hi[::-1]]), 32), GLASS)
    # bonnet
    xh = 0.055 * L
    wh = W * 0.395
    hood = QPainterPath()
    hood.moveTo(s.xw0 - 24 + 60, -wh)
    hood.lineTo(xh + 330, -wh)
    hood.cubicTo(xh + 120, -wh, xh + 12, -wh * 0.75, xh, 0)
    hood.cubicTo(xh + 12, wh * 0.75, xh + 120, wh, xh + 330, wh)
    hood.lineTo(s.xw0 - 24 + 60, wh)
    b1.line(hood, GAP, 6.0)
    if s.notch and not pick:
        q = QPainterPath()
        q.moveTo(s.xb1 + 30, -W * 0.38)
        q.lineTo(L, -W * 0.38)
        q.moveTo(s.xb1 + 30, W * 0.38)
        q.lineTo(L, W * 0.38)
        q.moveTo(s.xb1 + 30, -W * 0.38)
        q.lineTo(s.xb1 + 30, W * 0.38)
        b1.line(q, GAP, 6.0)
    if pick and s.notch:
        b1.fill(_round(np.array([(s.xb1 + 60, -W * 0.36), (L - 90, -W * 0.36), (L - 90, W * 0.36), (s.xb1 + 60, W * 0.36)]), 30), TRIM)
    # ---------------------------------------------------------------- nose (unrolled)
    b1.p.end()
    b2.p.end()
    c1, c2 = _Paint(im1, nose_t, r_nose), _Paint(im2, nose_t, r_nose)
    lf = lamp_front(s)
    for sg in (-1, 1):
        q = _round(lf * [sg, 1], 13)
        c1.line(q, TRIM, 16)
        c2.fill(q, LAMP_F)
    zl = H * 0.468
    ga = 0.50 * W / 2
    hexa = QColor(0, 0, 255, 120)                          # alpha below 0.6 marks grille mesh
    up = _round(np.array([(-ga, zl - 34), (-ga * 0.94, zl + 10), (ga * 0.94, zl + 10), (ga, zl - 34), (ga * 0.86, zl - 78), (-ga * 0.86, zl - 78)]), 14)
    zb = float(s.bottom(np.array([60.0]))[0])
    gl = _round(np.array([(-0.62 * W / 2, zl - 118), (0.62 * W / 2, zl - 118), (0.80 * W / 2, zb + 78), (0.70 * W / 2, zb + 34), (-0.70 * W / 2, zb + 34),
                       (-0.80 * W / 2, zb + 78)]), 26)
    for g in (up, gl):
        c1.over(g, hexa)
    c2.line(up, CHROME_, 11)
    for sg in (-1, 1):
        pk = _round(np.array([(sg * 0.96 * W / 2, zl - 176), (sg * 1.12 * W / 2, zl - 150), (sg * 1.06 * W / 2, zb + 66), (sg * 0.90 * W / 2, zb + 60)]), 12)
        c1.fill(pk, TRIM)
        fog = QPainterPath()
        fog.addRoundedRect(QRectF(sg * 1.01 * W / 2 - 40, (zl - 140 + zb + 65) / 2 - 5, 80, 10), 5, 5)
        c2.fill(fog, CHROME_)
    c1.fill(_path([(-2 * W, zb + 22), (2 * W, zb + 22), (2 * W, -100), (-2 * W, -100)]), TRIM)
    # ---------------------------------------------------------------- tail (unrolled)
    c1.p.end()
    c2.p.end()
    e1, e2 = _Paint(im1, tail_t, r_tail), _Paint(im2, tail_t, r_tail)
    lr = lamp_rear(s)
    zr = float(lr[:, 1].mean())
    for sg in (-1, 1):
        q = _round(lr * [sg, 1], 14)
        e1.line(q, TRIM, 14)
        e2.fill(q, LAMP_R)
    e2.fill(_path([(-0.40 * W / 2, zr - 5), (0.40 * W / 2, zr - 5), (0.40 * W / 2, zr + 9), (-0.40 * W / 2, zr + 9)]), LAMP_R)
    if not s.notch:
        wq = wr1 - 10
        zt0, zt1 = s.zb0 - 95, s.belt1 + 34
        bw = _round(np.array([(-wr0 + 10, zt0), (wr0 - 10, zt0), (wq, zt1), (-wq, zt1)]), 34)
        e1.line(bw, TRIM, 30)
        e1.over(bw, GLASS)
    # tailgate / boot, number-plate recess, bumper, diffuser
    zk = H * 0.40
    q = QPainterPath()
    q.moveTo(-0.80 * W / 2, zr + 40)
    q.lineTo(-0.80 * W / 2, zk + 30)
    q.quadTo(-0.80 * W / 2, zk, -0.72 * W / 2, zk)
    q.lineTo(0.72 * W / 2, zk)
    q.quadTo(0.80 * W / 2, zk, 0.80 * W / 2, zk + 30)
    q.lineTo(0.80 * W / 2, zr + 40)
    e1.line(q, GAP, 6)
    plate = QPainterPath()
    zp = (zk + zr) / 2 - 10 if zr - zk > 190 else zk - 90
    plate.addRoundedRect(QRectF(-290, zp - 72, 580, 144), 24, 24)
    e1.line(plate, GAP, 5)
    zd = float(s.bottom(np.array([L - 60.0]))[0])
    dif = _round(np.array([(-0.78 * W / 2, zd + 96), (0.78 * W / 2, zd + 96), (0.92 * W / 2, zd - 40), (-0.92 * W / 2, zd - 40)]), 20)
    e1.fill(dif, TRIM)
    e1.fill(_path([(-2 * W, zd + 26), (2 * W, zd + 26), (2 * W, -100), (-2 * W, -100)]), TRIM)
    for sg in (-1, 1):
        rf = QPainterPath()
        rf.addRoundedRect(QRectF(sg * 0.86 * W / 2 - 70, zd + 120, 140, 20), 8, 8)
        e2.fill(rf, LAMP_R)
    e1.p.end()
    e2.p.end()
    im1 = im1.convertToFormat(QImage.Format.Format_RGBA8888)
    ty = s.tf
    sk = Skin(version, (L, R0, H, W), (max(s.xf - s.arch_f - 40, 200.0), min(s.xr + s.arch_r + 40, L - 200.0), SH, ZH),
              (s.xf, s.arch_f - 34, s.xr, s.arch_r - 34), (s.arch_f, s.arch_r, min(s.track_f, s.track_r) / 2 - 230, 0.0),
              im1, im2, ty.diameter / 2, ty.rim * 12.7)
    sk.plate_z = zp                 # type: ignore[attr-defined]
    sk.doors = doors                # type: ignore[attr-defined]
    return sk


def tyre_text(size: str) -> QImage:
    """Sidewall lettering, unrolled: u once round the tyre, v from the rim (0) to the tread (1)."""
    im = QImage(4096, 256, QImage.Format.Format_RGBA8888)
    im.fill(QColor(0, 0, 0))
    p = QPainter(im)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    f = QFont("Inter")
    f.setPixelSize(118)
    f.setWeight(QFont.Weight.Black)
    f.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 108)
    f.setStretch(66)
    p.setPen(QColor(255, 0, 0))
    p.setFont(f)
    for k, tx in enumerate(("TORQUEZ", size, "TORQUEZ", size)):
        p.drawText(QRectF(k * 1024, 34, 1024, 150), Qt.AlignmentFlag.AlignCenter, tx)
    f.setPixelSize(34)
    p.setFont(f)
    for k in range(4):
        p.drawText(QRectF(k * 1024 + 512, 180, 1024, 44), Qt.AlignmentFlag.AlignCenter, "TUBELESS  ·  RADIAL  ·  STEEL BELTED")
    p.setPen(QPen(QColor(150, 0, 0), 4))
    p.drawLine(0, 238, 4096, 238)
    p.drawLine(0, 22, 4096, 22)
    p.end()
    return im
