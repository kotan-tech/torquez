"""The car in the side elevation and plan views, plus the small drawing helpers those views share.

Scene units are millimetres, x from the front bumper rearwards, y downward with the road at y = 0."""
from __future__ import annotations

from typing import Any

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainter, QPainterPath, QRadialGradient

from ...core import chassis as C
from ..gfx import car as K
from ..gfx.mesh import R, T
from ..gfx.render import Node
from ..theme import THEME
from ..widgets import cpen
from .scene3d import RenderCanvas, studio

SIDE = ((1.0, 0.0, 0.0), (0.0, 0.0, 1.0))         # camera axes of the side elevation (seen from -y)
PLAN = ((0.0, 1.0, 0.0), (-1.0, 0.0, 0.0))        # seen from above, front of the car up


def wheel_centres(design) -> tuple[QPointF, QPointF, float, float]:
    b = design.body
    rf = C.safe_tyre(design.tyres.front).diameter / 2
    rr = C.safe_tyre(design.tyres.rear).diameter / 2
    return (QPointF(b.front_overhang, -rf), QPointF(b.front_overhang + b.wheelbase, -rr), rf, rr)


def pitched(design, pitch: float) -> np.ndarray:
    """Body matrix for a pitch angle in degrees, nose up positive, about the centre of gravity."""
    c = cog_point(design)
    return T(c.x(), 0, -c.y()) @ R("y", pitch) @ T(-c.x(), 0, c.y())


def car_side(canvas: RenderCanvas, p: QPainter, design, wheel_angle: float = 0.0, x: float = 0.0, pitch: float = 0.0,
             ghosts: list[tuple[Any, float]] | None = None, alpha: float = 1.0, extra: list[Node] | None = None, shadow: bool = True) -> None:
    """Render the car in side elevation at scene position ``x``; ``ghosts`` = (design, x) shown see-through."""
    b = design.body
    if shadow:
        ground_shadow(p, x, b.length)
    m = pitched(design, pitch) if pitch else np.eye(4)
    ns, sk = K.car_nodes(design, wheel_angle, body=m, alpha=alpha, bd=canvas.body(design), wheels=extra is None)
    ns += extra or []
    off = T(x, 0, 0)
    for n in ns:
        n.m = off @ n.m
    look = studio(car=sk, light=(-0.30, -0.80, 0.80))
    canvas.ortho(p, ns, look, *SIDE, radius=b.length * 0.62, focus=(x + b.length / 2, 0.0, b.height * 0.45))
    for g, gx in ghosts or []:
        ghost_side(p, g, gx)


def ghost_side(p: QPainter, design, x: float) -> None:
    """Outline of another car (comparison run)."""
    p.save()
    p.translate(x, 0)
    p.setPen(cpen(THEME.c("dim"), 1.4, Qt.PenStyle.DashLine))
    p.setBrush(THEME.c("dim", 26))
    p.drawPath(outline(design))
    fc, rc, rf, rr = wheel_centres(design)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawEllipse(fc, rf, rf)
    p.drawEllipse(rc, rr, rr)
    p.restore()


def outline(design) -> QPainterPath:
    """Smooth side silhouette through the profile points."""
    from ..gfx import mesh as M
    b = design.body
    pts = [(x * b.length, max(z * b.height, b.ground_clearance), 0.0) for x, z in sorted(b.profile, key=lambda q: q[0])]
    s = M.smooth_path(pts, 160)
    path = QPainterPath()
    path.moveTo(0, -b.ground_clearance)
    for q in s:
        path.lineTo(float(q[0]), -float(q[1]))
    path.lineTo(b.length, -b.ground_clearance)
    path.closeSubpath()
    return path


def ground_shadow(p: QPainter, x: float, length: float) -> None:
    p.save()
    p.translate(x + length / 2, 26)
    p.scale(1.0, 0.045)
    r = length * 0.56
    g = QRadialGradient(QPointF(0, 0), r)
    dark = 0 if THEME.p.dark else 90
    for u, a in ((0.0, 210), (0.75, 170), (1.0, 0)):
        c = THEME.c("canvas")
        c.setRgb(dark // 2, dark // 2, dark // 2, a if THEME.p.dark else a // 2)
        g.setColorAt(u, c)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(g)
    p.drawEllipse(QPointF(0, 0), r, r)
    p.restore()


def cog_point(design) -> QPointF:
    b = design.body
    x = b.front_overhang + b.wheelbase * (1.0 - b.front_weight)
    return QPointF(x, -b.cog_height)


def draw_cog(p: QPainter, c: QPointF, r: float = 34) -> QPainterPath:
    p.setPen(cpen(THEME.c("text"), 1.2))
    p.setBrush(THEME.c("canvas"))
    p.drawEllipse(c, r, r)
    p.setBrush(THEME.c("text"))
    p.setPen(Qt.PenStyle.NoPen)
    path = QPainterPath()
    path.moveTo(c)
    path.arcTo(QRectF(c.x() - r, c.y() - r, 2 * r, 2 * r), 0, 90)
    path.closeSubpath()
    path.moveTo(c)
    path.arcTo(QRectF(c.x() - r, c.y() - r, 2 * r, 2 * r), 180, 90)
    path.closeSubpath()
    p.drawPath(path)
    hit = QPainterPath()
    hit.addEllipse(c, r, r)
    return hit


def dim_line(p: QPainter, canvas, a: QPointF, b: QPointF, text: str, off: float = 0.0, vertical: bool = False) -> None:
    """Engineering dimension with arrows, drawn in screen space between two scene points."""
    pa = canvas.map(a.x(), a.y())
    pb = canvas.map(b.x(), b.y())
    p.save()
    p.resetTransform()
    col = THEME.c("dim")
    p.setPen(cpen(col, 1))
    if vertical:
        pa = QPointF(pa.x() + off, pa.y())
        pb = QPointF(pa.x(), pb.y())
    else:
        pa = QPointF(pa.x(), pa.y() + off)
        pb = QPointF(pb.x(), pa.y())
    p.drawLine(pa, pb)
    for q, s in ((pa, 1), (pb, -1)):
        if vertical:
            p.drawLine(q, QPointF(q.x() - 3, q.y() + 6 * s))
            p.drawLine(q, QPointF(q.x() + 3, q.y() + 6 * s))
        else:
            p.drawLine(q, QPointF(q.x() + 6 * s, q.y() - 3))
            p.drawLine(q, QPointF(q.x() + 6 * s, q.y() + 3))
    mid = QPointF((pa.x() + pb.x()) / 2, (pa.y() + pb.y()) / 2)
    canvas.label(p, QPointF(mid.x() + (6 if vertical else 0), mid.y() - (0 if vertical else 9)), text, THEME.c("text"),
                 8, mono=True, align=Qt.AlignmentFlag.AlignLeft if vertical else Qt.AlignmentFlag.AlignHCenter, bg=True)
    p.restore()
