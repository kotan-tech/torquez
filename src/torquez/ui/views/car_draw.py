"""The car drawn in side elevation from its design (shared by several pages).

Scene units are millimetres, x from the front bumper rearwards, y downward with the road at y = 0."""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainter, QPainterPath

from ...core import chassis as C
from ..theme import THEME
from ..widgets import cpen, mix


def profile_path(design) -> QPainterPath:
    b = design.body
    pts = sorted(b.profile, key=lambda q: q[0])
    path = QPainterPath()
    path.moveTo(0, -b.ground_clearance)
    first = True
    for x, z in pts:
        pt = QPointF(x * b.length, -max(z * b.height, b.ground_clearance))
        if first:
            path.lineTo(pt)
            first = False
        else:
            path.lineTo(pt)
    path.lineTo(b.length, -b.ground_clearance)
    path.closeSubpath()
    return path


def smooth_profile_path(design) -> QPainterPath:
    """Same outline with rounded corners (quadratic through mid-points)."""
    b = design.body
    pts = [QPointF(0, -b.ground_clearance)] + \
        [QPointF(x * b.length, -max(z * b.height, b.ground_clearance)) for x, z in sorted(b.profile, key=lambda q: q[0])] + \
        [QPointF(b.length, -b.ground_clearance)]
    path = QPainterPath()
    path.moveTo(pts[0])
    for i in range(1, len(pts) - 1):
        mid = QPointF((pts[i].x() + pts[i + 1].x()) / 2, (pts[i].y() + pts[i + 1].y()) / 2)
        path.quadTo(pts[i], mid)
    path.lineTo(pts[-1])
    path.closeSubpath()
    return path


def wheel_centres(design) -> tuple[QPointF, QPointF, float, float]:
    b = design.body
    tf = C.safe_tyre(design.tyres.front)
    tr = C.safe_tyre(design.tyres.rear)
    rf = tf.diameter / 2
    rr = tr.diameter / 2
    return (QPointF(b.front_overhang, -rf), QPointF(b.front_overhang + b.wheelbase, -rr), rf, rr)


def draw_wheel(p: QPainter, c: QPointF, r: float, rim: float, angle: float, canvas=None, pid: str = "tread") -> None:
    tyre = QPainterPath()
    tyre.addEllipse(c, r, r)
    inner = QPainterPath()
    inner.addEllipse(c, rim, rim)
    p.setPen(cpen(THEME.c("line"), 1))
    p.setBrush(THEME.c("rubber"))
    p.drawPath(tyre.subtracted(inner))
    p.setBrush(mix(THEME.c("metal"), THEME.c("canvas"), 0.25))
    p.drawPath(inner)
    p.setPen(cpen(THEME.c("metal_dark"), 1.2))
    for k in range(5):
        a = angle + k * 2 * math.pi / 5
        p.drawLine(QPointF(c.x() + rim * 0.22 * math.cos(a), c.y() + rim * 0.22 * math.sin(a)),
                   QPointF(c.x() + rim * 0.92 * math.cos(a), c.y() + rim * 0.92 * math.sin(a)))
    p.setBrush(THEME.c("metal_dark"))
    p.drawEllipse(c, rim * 0.2, rim * 0.2)
    if canvas is not None:
        canvas.add_hit(tyre.subtracted(inner), pid, p)
        canvas.add_hit(inner, "rim", p)


def draw_car_side(p: QPainter, design, canvas=None, wheel_angle: float = 0.0, body_alpha: int = 255,
                  ghost: bool = False, wheels: bool = True, road: bool = True) -> QPainterPath:
    b = design.body
    body = smooth_profile_path(design)
    fc, rc, rf, rr = wheel_centres(design)
    # wheel arches
    arches = QPainterPath()
    arches.addEllipse(fc, rf + 30, rf + 30)
    arches.addEllipse(rc, rr + 30, rr + 30)
    shell = body.subtracted(arches)
    col = THEME.c("accent") if not ghost else THEME.c("faint")
    col.setAlpha(body_alpha)
    p.setPen(cpen(mix(col, THEME.c("text"), 0.2), 1.4))
    p.setBrush(col if not ghost else Qt.BrushStyle.NoBrush)
    p.drawPath(shell)
    # glasshouse
    belt = b.height * 0.62
    QPainterPath()
    clip = QPainterPath()
    clip.addRect(QRectF(0, -b.height * 1.1, b.length, b.height * 1.1 - belt - 30))
    g = body.intersected(clip)
    # inset the glass slightly by scaling about its centre
    br = g.boundingRect()
    if br.width() > 0:
        from PySide6.QtGui import QTransform
        tf = QTransform()
        tf.translate(br.center().x(), br.center().y() + 10)
        tf.scale(0.94, 0.8)
        tf.translate(-br.center().x(), -br.center().y())
        g = tf.map(g)
        gcol = mix(THEME.c("accent2"), THEME.c("canvas"), 0.55)
        gcol.setAlpha(min(body_alpha, 210))
        p.setBrush(gcol)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPath(g)
    # door lines
    p.setPen(cpen(mix(col, THEME.c("canvas"), 0.45), 1))
    for frac in (0.40, 0.62):
        x = b.length * frac + (b.front_overhang - 900) * 0.5
        p.drawLine(QPointF(x, -b.ground_clearance - 60), QPointF(x, -belt + 10))
    if canvas is not None:
        canvas.add_hit(shell, "profile", p)
    tf_ = C.safe_tyre(design.tyres.front)
    tr_ = C.safe_tyre(design.tyres.rear)
    if wheels:
        draw_wheel(p, fc, rf, tf_.rim * 25.4 / 2, wheel_angle, canvas)
        draw_wheel(p, rc, rr, tr_.rim * 25.4 / 2, wheel_angle * rf / rr, canvas)
    # lights
    lamp = QPainterPath()
    lamp.addRoundedRect(QRectF(20, -b.height * 0.52, 140, 50), 18, 18)
    lamp = lamp.intersected(body)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(THEME.c("warn", min(body_alpha, 230)))
    p.drawPath(lamp)
    tail = QPainterPath()
    tail.addRoundedRect(QRectF(b.length - 120, -b.height * 0.6, 100, 60), 14, 14)
    tail = tail.intersected(body)
    p.setBrush(THEME.c("bad", min(body_alpha, 230)))
    p.drawPath(tail)
    if design.aero.wing:
        a = math.radians(design.aero.wing_angle)
        wx = b.length * 0.93
        wy = -b.height * 0.86 - 70
        wing = QPainterPath()
        L = 300
        wing.moveTo(wx - L / 2 * math.cos(a), wy - L / 2 * math.sin(a))
        wing.lineTo(wx + L / 2 * math.cos(a), wy + L / 2 * math.sin(a))
        wing.lineTo(wx + L / 2 * math.cos(a), wy + L / 2 * math.sin(a) + 18)
        wing.lineTo(wx - L / 2 * math.cos(a), wy - L / 2 * math.sin(a) + 14)
        wing.closeSubpath()
        p.setPen(cpen(THEME.c("line"), 1))
        p.setBrush(THEME.c("rubber"))
        p.drawPath(wing)
        p.drawRect(QRectF(wx - 10, wy + 10, 20, b.height * 0.86 + 70 - b.height * 0.80))
        if canvas is not None:
            canvas.add_hit(wing, "wing", p)
    if road:
        p.setPen(cpen(THEME.c("faint"), 1))
        p.drawLine(QPointF(-400, 0), QPointF(b.length + 400, 0))
    return body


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
