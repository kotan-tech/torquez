"""Reusable widgets: drawing canvas with clickable parts, charts, dials, the parameter
inspector, the explanation popup and the playback bar."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable

from PySide6.QtCore import QPoint, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import (QColor, QFontMetricsF, QIcon, QMouseEvent, QPainter, QPainterPath,
                           QPainterPathStroker, QPen, QPixmap, QPolygonF, QTransform, QWheelEvent)
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFrame, QGridLayout, QHBoxLayout,
                               QLabel, QLineEdit, QPushButton, QScrollArea, QSizePolicy, QSlider,
                               QSpinBox, QToolButton, QVBoxLayout, QWidget)

from . import knowledge
from .i18n import t
from .theme import THEME


# =========================================================================== drawing helpers
def pen(color: QColor | str, width: float = 1.0, style: Qt.PenStyle = Qt.PenStyle.SolidLine,
        cap: Qt.PenCapStyle = Qt.PenCapStyle.RoundCap) -> QPen:
    pn = QPen(QColor(color) if isinstance(color, str) else color, width)
    pn.setStyle(style)
    pn.setCapStyle(cap)
    pn.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    pn.setCosmetic(False)
    return pn


def cpen(color: QColor | str, width: float = 1.0, style: Qt.PenStyle = Qt.PenStyle.SolidLine) -> QPen:
    """Cosmetic pen: width in screen pixels whatever the zoom."""
    pn = pen(color, width, style)
    pn.setCosmetic(True)
    return pn


def mix(a: QColor, b: QColor, u: float) -> QColor:
    u = max(0.0, min(1.0, u))
    return QColor(int(a.red() + (b.red() - a.red()) * u), int(a.green() + (b.green() - a.green()) * u),
                  int(a.blue() + (b.blue() - a.blue()) * u), int(a.alpha() + (b.alpha() - a.alpha()) * u))


def heat_color(u: float) -> QColor:
    """0 = cold steel blue, 1 = white-hot."""
    stops = [(0.0, QColor("#3a6ea5")), (0.35, QColor("#7a4fa0")), (0.55, QColor("#d9452b")),
             (0.78, QColor("#ff9a1f")), (1.0, QColor("#fff2c4"))]
    u = max(0.0, min(1.0, u))
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if u <= b:
            return mix(ca, cb, (u - a) / (b - a))
    return stops[-1][1]


def rounded_rect_path(r: QRectF, rad: float) -> QPainterPath:
    p = QPainterPath()
    p.addRoundedRect(r, rad, rad)
    return p


def poly(points: list[tuple[float, float]]) -> QPolygonF:
    return QPolygonF([QPointF(x, y) for x, y in points])


def gear_path(cx: float, cy: float, r_root: float, r_tip: float, teeth: int, angle: float) -> QPainterPath:
    """A spur gear outline (trapezoid teeth)."""
    path = QPainterPath()
    n = max(teeth, 6)
    step = 2.0 * math.pi / n
    pts = []
    for i in range(n):
        a0 = angle + i * step
        pts.append((cx + r_root * math.cos(a0), cy + r_root * math.sin(a0)))
        pts.append((cx + r_tip * math.cos(a0 + step * 0.22), cy + r_tip * math.sin(a0 + step * 0.22)))
        pts.append((cx + r_tip * math.cos(a0 + step * 0.48), cy + r_tip * math.sin(a0 + step * 0.48)))
        pts.append((cx + r_root * math.cos(a0 + step * 0.70), cy + r_root * math.sin(a0 + step * 0.70)))
    path.addPolygon(poly(pts))
    path.closeSubpath()
    return path


def nice_step(span: float, target: int = 6) -> float:
    if span <= 0:
        return 1.0
    raw = span / target
    mag = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 2.5, 5, 10):
        if raw <= m * mag:
            return m * mag
    return 10 * mag


def fmt(v: float, dec: int = 1) -> str:
    s = f"{v:,.{dec}f}"
    return s.replace(",", " ")


# =========================================================================== canvas
class Canvas(QWidget):
    """Drawing surface with a logical scene, zoom/pan and clickable part regions."""

    partClicked = Signal(str, QPoint)

    def __init__(self, ctx, scene: QRectF, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)  # figures and drawings stay left-to-right
        self.ctx = ctx
        self.scene = scene
        self.zoom = 1.0
        self.pan = QPointF(0, 0)
        self._drag: QPointF | None = None
        self._moved = False
        self.hits: list[tuple[QPainterPath, str]] = []
        self.hover: str | None = None
        self.xf = QTransform()
        self.setMouseTracking(True)
        self.setMinimumSize(360, 260)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.allow_zoom = True
        self.grid = True

    # ---------------------------------------------------------- geometry
    def view_transform(self) -> QTransform:
        r = QRectF(self.rect()).adjusted(18, 18, -18, -18)
        s = min(r.width() / self.scene.width(), r.height() / self.scene.height()) * self.zoom
        tx = r.center().x() - (self.scene.center().x()) * s + self.pan.x()
        ty = r.center().y() - (self.scene.center().y()) * s + self.pan.y()
        return QTransform(s, 0, 0, s, tx, ty)

    def map(self, x: float, y: float) -> QPointF:
        return self.xf.map(QPointF(x, y))

    def scale(self) -> float:
        return self.xf.m11()

    def add_hit(self, path: QPainterPath | QRectF, pid: str, p: QPainter | None = None) -> None:
        if isinstance(path, QRectF):
            pp = QPainterPath()
            pp.addRect(path)
            path = pp
        xf = p.worldTransform() if p is not None else self.xf
        self.hits.append((xf.map(path), pid))

    def hl(self, pid: str) -> bool:
        return self.hover == pid

    def reset_view(self) -> None:
        self.zoom = 1.0
        self.pan = QPointF(0, 0)
        self.update()

    # ---------------------------------------------------------- painting
    def paintEvent(self, _ev) -> None:
        p = QPainter(self)
        p.setLayoutDirection(Qt.LayoutDirection.LayoutDirectionAuto)  # text direction follows its own script
        p.setRenderHint(QPainter.RenderHint.Antialiasing, bool(self.ctx.settings["antialias"]))
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.fillRect(self.rect(), THEME.c("canvas"))
        if self.grid:
            self._paint_grid(p)
        self.hits = []
        self.prepare()
        self.xf = self.view_transform()
        p.save()
        p.setTransform(self.xf)
        self.paint_scene(p)
        p.restore()
        if self.hover:
            for path, pid in self.hits:
                if pid == self.hover:
                    p.setPen(cpen(THEME.c("selection", 230), 1.6))
                    p.setBrush(THEME.c("selection", 28))
                    p.drawPath(path)
        self.paint_overlay(p)
        p.end()

    def _paint_grid(self, p: QPainter) -> None:
        g = THEME.c("grid")
        step = 24
        p.setPen(cpen(g, 1))
        w, h = self.width(), self.height()
        for x in range(0, w, step):
            p.drawLine(x, 0, x, h)
        for y in range(0, h, step):
            p.drawLine(0, y, w, y)
        p.setPen(cpen(mix(g, THEME.c("line"), 0.6), 1))
        for x in range(0, w, step * 5):
            p.drawLine(x, 0, x, h)
        for y in range(0, h, step * 5):
            p.drawLine(0, y, w, y)

    def prepare(self) -> None:
        """Called before the transform is computed; may adjust ``self.scene``."""

    def paint_scene(self, p: QPainter) -> None:   # pragma: no cover - overridden
        pass

    def paint_overlay(self, p: QPainter) -> None:
        pass

    # ---------------------------------------------------------- annotation helpers (screen space)
    def label(self, p: QPainter, pos: QPointF, text: str, color: QColor | None = None, size: float = 8.5,
              mono: bool = False, bold: bool = False, align: Qt.AlignmentFlag = Qt.AlignmentFlag.AlignLeft,
              bg: bool = False) -> QRectF:
        f = THEME.font(size, bold=bold, mono=mono)
        p.setFont(f)
        fm = QFontMetricsF(f)
        w = fm.horizontalAdvance(text)
        h = fm.height()
        x = pos.x()
        if align & Qt.AlignmentFlag.AlignHCenter:
            x -= w / 2
        elif align & Qt.AlignmentFlag.AlignRight:
            x -= w
        r = QRectF(x, pos.y() - h / 2, w, h)
        if bg:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(THEME.c("canvas", 215))
            p.drawRoundedRect(r.adjusted(-4, -1, 4, 1), 2, 2)
        p.setPen(color or THEME.c("text"))
        p.drawText(r, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, text)
        return r

    def callout(self, p: QPainter, anchor: QPointF, text: str, dx: float, dy: float,
                color: QColor | None = None, pid: str | None = None) -> None:
        col = color or THEME.c("dim")
        end = QPointF(anchor.x() + dx, anchor.y() + dy)
        p.setPen(cpen(col, 1))
        p.setBrush(col)
        p.drawEllipse(anchor, 2.2, 2.2)
        knee = QPointF(end.x() - (12 if dx > 0 else -12), end.y())
        p.drawLine(anchor, knee)
        p.drawLine(knee, end)
        align = Qt.AlignmentFlag.AlignLeft if dx > 0 else Qt.AlignmentFlag.AlignRight
        r = self.label(p, QPointF(end.x() + (4 if dx > 0 else -4), end.y()), text, THEME.c("text"), 8.5,
                       align=align, bg=True)
        if pid:
            pp = QPainterPath()
            pp.addRect(r.adjusted(-4, -2, 4, 2))
            self.hits.append((pp, pid))

    def hud(self, p: QPainter, x: float, y: float, rows: list[tuple[str, str]], title: str | None = None,
            width: float = 190) -> float:
        """Monospace readout block in screen coordinates; returns bottom y."""
        fm = QFontMetricsF(THEME.font(8.5, mono=True))
        lh = fm.height() + 3
        h = lh * len(rows) + (lh + 4 if title else 0) + 10
        p.setPen(cpen(THEME.c("line"), 1))
        p.setBrush(THEME.c("panel", 225))
        p.drawRect(QRectF(x, y, width, h))
        cy = y + 6
        if title:
            self.label(p, QPointF(x + 8, cy + lh / 2), title, THEME.c("dim"), 7.5, bold=True)
            cy += lh + 4
        for k, v in rows:
            self.label(p, QPointF(x + 8, cy + lh / 2), k, THEME.c("dim"), 8)
            self.label(p, QPointF(x + width - 8, cy + lh / 2), v, THEME.c("text"), 8.5, mono=True,
                       align=Qt.AlignmentFlag.AlignRight)
            cy += lh
        return y + h

    # ---------------------------------------------------------- mouse
    def _hit(self, pos: QPointF) -> str | None:
        for path, pid in reversed(self.hits):
            if path.contains(pos):
                return pid
        return None

    def mouseMoveEvent(self, ev: QMouseEvent) -> None:
        pos = ev.position()
        if self._drag is not None and self.allow_zoom:
            d = pos - self._drag
            if abs(d.x()) + abs(d.y()) > 3:
                self._moved = True
            if self._moved:
                self.pan += d
                self._drag = pos
                self.update()
                return
        h = self._hit(pos)
        if h != self.hover:
            self.hover = h
            self.setCursor(Qt.CursorShape.PointingHandCursor if h else Qt.CursorShape.ArrowCursor)
            self.update()

    def mousePressEvent(self, ev: QMouseEvent) -> None:
        if ev.button() == Qt.MouseButton.LeftButton:
            self._drag = ev.position()
            self._moved = False

    def mouseReleaseEvent(self, ev: QMouseEvent) -> None:
        if ev.button() == Qt.MouseButton.LeftButton:
            if not self._moved:
                h = self._hit(ev.position())
                if h:
                    self.partClicked.emit(h, ev.globalPosition().toPoint())
                else:
                    self.on_empty_click(ev.position())
            self._drag = None
            self._moved = False

    def on_empty_click(self, pos: QPointF) -> None:
        pass

    def mouseDoubleClickEvent(self, _ev: QMouseEvent) -> None:
        self.reset_view()

    def wheelEvent(self, ev: QWheelEvent) -> None:
        if not self.allow_zoom:
            return
        f = 1.0015 ** ev.angleDelta().y()
        new = max(0.4, min(8.0, self.zoom * f))
        f = new / self.zoom
        c = ev.position()
        self.pan = QPointF(c.x() - (c.x() - self.pan.x() - self.width() / 2) * f - self.width() / 2,
                           c.y() - (c.y() - self.pan.y() - self.height() / 2) * f - self.height() / 2)
        self.zoom = new
        self.update()

    def leaveEvent(self, _ev) -> None:
        if self.hover:
            self.hover = None
            self.update()


# =========================================================================== charts
@dataclass
class Series:
    name: str
    xs: list[float]
    ys: list[float]
    color: str = "accent"
    axis: int = 0
    width: float = 1.8
    dash: bool = False
    fill: bool = False
    step: bool = False


@dataclass
class Band:
    x0: float
    x1: float
    label: str
    color: str = "line"


class Chart(QWidget):
    """Line chart in the drafting style: hairline axes, tabular figures, hover read-out."""

    clicked = Signal(str, QPoint)

    def __init__(self, ctx, part: str | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)  # figures and drawings stay left-to-right
        self.ctx = ctx
        self.part = part
        self.series: list[Series] = []
        self.bands: list[Band] = []
        self.marks: list[tuple[float, str]] = []          # vertical marks
        self.hlines: list[tuple[float, str, int]] = []    # horizontal lines (y, label, axis)
        self.title = ""
        self.xlabel = ""
        self.ylabel = ""
        self.y2label = ""
        self.cursor_x: float | None = None
        self.xrange: tuple[float, float] | None = None
        self.yrange: tuple[float, float] | None = None
        self.y2range: tuple[float, float] | None = None
        self.points: list[tuple[float, float, str, int]] = []   # highlighted points
        self.mouse_x: float | None = None
        self.legend = True
        self.setMouseTracking(True)
        self.setMinimumHeight(150)

    def clear(self) -> None:
        self.series.clear()
        self.bands.clear()
        self.marks.clear()
        self.hlines.clear()
        self.points.clear()

    def _ranges(self) -> tuple[tuple[float, float], tuple[float, float], tuple[float, float] | None]:
        xs = [x for s in self.series for x in s.xs] or [0, 1]
        xr = self.xrange or (min(xs), max(xs))
        y0 = [y for s in self.series if s.axis == 0 for y in s.ys] + [h[0] for h in self.hlines if h[2] == 0]
        y1 = [y for s in self.series if s.axis == 1 for y in s.ys]
        yr = self.yrange or ((min(y0 + [0.0]), max(y0 + [1.0])) if y0 else (0.0, 1.0))
        if yr[1] - yr[0] < 1e-9:
            yr = (yr[0] - 1, yr[1] + 1)
        pad = (yr[1] - yr[0]) * 0.06
        if not self.yrange:
            yr = (yr[0] - (pad if yr[0] < 0 else 0), yr[1] + pad)
        y2 = None
        if y1:
            y2 = self.y2range or (min(y1 + [0.0]), max(y1) * 1.06 if max(y1) > 0 else 1.0)
        if xr[1] - xr[0] < 1e-9:
            xr = (xr[0], xr[0] + 1)
        return xr, yr, y2

    def plot_rect(self) -> QRectF:
        right = 54 if any(s.axis == 1 for s in self.series) else 16
        return QRectF(56, 40, self.width() - 56 - right, self.height() - 40 - 30)

    def paintEvent(self, _ev) -> None:
        p = QPainter(self)
        p.setLayoutDirection(Qt.LayoutDirection.LayoutDirectionAuto)  # text direction follows its own script
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), THEME.c("panel"))
        pr = self.plot_rect()
        xr, yr, y2 = self._ranges()

        def X(x: float) -> float:
            return pr.left() + (x - xr[0]) / (xr[1] - xr[0]) * pr.width()

        def Y(y: float, axis: int = 0) -> float:
            r = y2 if axis == 1 and y2 else yr
            return pr.bottom() - (y - r[0]) / (r[1] - r[0]) * pr.height()

        # title
        p.setFont(THEME.font(8, bold=True, caps=True))
        p.setPen(THEME.c("dim"))
        p.drawText(QRectF(12, 6, self.width() - 24, 18), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                   self.title)
        # bands
        for b in self.bands:
            x0, x1 = X(max(b.x0, xr[0])), X(min(b.x1, xr[1]))
            if x1 <= x0:
                continue
            col = THEME.c(b.color)
            col.setAlpha(34)
            p.fillRect(QRectF(x0, pr.top(), x1 - x0, pr.height()), col)
            p.setFont(THEME.font(7, bold=True, caps=True))
            p.setPen(THEME.c("dim"))
            p.drawText(QRectF(x0, pr.top() + 2, x1 - x0, 14), Qt.AlignmentFlag.AlignCenter, b.label)
        # grid + ticks
        p.setFont(THEME.font(7.5, mono=True))
        st = nice_step(xr[1] - xr[0], max(3, int(pr.width() / 80)))
        x = math.ceil(xr[0] / st) * st
        while x <= xr[1] + 1e-9:
            px = X(x)
            p.setPen(cpen(THEME.c("grid"), 1))
            p.drawLine(QPointF(px, pr.top()), QPointF(px, pr.bottom()))
            p.setPen(THEME.c("faint"))
            p.drawText(QRectF(px - 30, pr.bottom() + 3, 60, 14), Qt.AlignmentFlag.AlignCenter, _tick(x, st))
            x += st
        st = nice_step(yr[1] - yr[0], max(3, int(pr.height() / 34)))
        y = math.ceil(yr[0] / st) * st
        while y <= yr[1] + 1e-9:
            py = Y(y)
            p.setPen(cpen(THEME.c("grid"), 1))
            p.drawLine(QPointF(pr.left(), py), QPointF(pr.right(), py))
            p.setPen(THEME.c("faint"))
            p.drawText(QRectF(0, py - 7, pr.left() - 6, 14), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                       _tick(y, st))
            y += st
        if y2:
            st2 = nice_step(y2[1] - y2[0], max(3, int(pr.height() / 34)))
            y = math.ceil(y2[0] / st2) * st2
            while y <= y2[1] + 1e-9:
                py = Y(y, 1)
                p.setPen(THEME.c("faint"))
                p.drawText(QRectF(pr.right() + 6, py - 7, 50, 14), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                           _tick(y, st2))
                y += st2
        # axes
        p.setPen(cpen(THEME.c("line"), 1))
        p.drawLine(pr.bottomLeft(), pr.bottomRight())
        p.drawLine(pr.bottomLeft(), pr.topLeft())
        if 0 > yr[0] and 0 < yr[1]:
            p.setPen(cpen(THEME.c("faint"), 1, Qt.PenStyle.DashLine))
            p.drawLine(QPointF(pr.left(), Y(0)), QPointF(pr.right(), Y(0)))
        p.setFont(THEME.font(7.5))
        p.setPen(THEME.c("faint"))
        p.drawText(QRectF(pr.left(), self.height() - 14, pr.width(), 12), Qt.AlignmentFlag.AlignRight, self.xlabel)
        p.drawText(QRectF(8, 24, 120, 12), Qt.AlignmentFlag.AlignLeft, self.ylabel)
        if self.y2label:
            p.drawText(QRectF(self.width() - 128, 24, 120, 12), Qt.AlignmentFlag.AlignRight, self.y2label)
        # horizontal lines
        for yv, lab, axis in self.hlines:
            py = Y(yv, axis)
            p.setPen(cpen(THEME.c("bad"), 1, Qt.PenStyle.DashLine))
            p.drawLine(QPointF(pr.left(), py), QPointF(pr.right(), py))
            p.setFont(THEME.font(7.5))
            p.setPen(THEME.c("bad"))
            p.drawText(QRectF(pr.left() + 4, py - 14, 200, 12), Qt.AlignmentFlag.AlignLeft, lab)
        # series
        p.save()
        p.setClipRect(pr.adjusted(-2, -2, 2, 2))
        for s in self.series:
            if len(s.xs) < 2:
                continue
            col = THEME.c(s.color) if hasattr(THEME.p, s.color) else QColor(s.color)
            path = QPainterPath()
            first = True
            prev_y = None
            for xv, yv in zip(s.xs, s.ys):
                pt = QPointF(X(xv), Y(yv, s.axis))
                if first:
                    path.moveTo(pt)
                    first = False
                else:
                    if s.step and prev_y is not None:
                        path.lineTo(QPointF(pt.x(), Y(prev_y, s.axis)))
                    path.lineTo(pt)
                prev_y = yv
            if s.fill:
                fp = QPainterPath(path)
                fp.lineTo(QPointF(X(s.xs[-1]), Y(max(min(0, 0), (y2 if s.axis else yr)[0]), s.axis)))
                fp.lineTo(QPointF(X(s.xs[0]), Y(max(0, (y2 if s.axis else yr)[0]), s.axis)))
                fc = QColor(col)
                fc.setAlpha(36)
                p.fillPath(fp, fc)
            p.setPen(cpen(col, s.width, Qt.PenStyle.DashLine if s.dash else Qt.PenStyle.SolidLine))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(path)
        for xv, yv, col, axis in self.points:
            p.setPen(cpen(THEME.c("canvas"), 2))
            p.setBrush(THEME.c(col))
            p.drawEllipse(QPointF(X(xv), Y(yv, axis)), 4, 4)
        p.restore()
        # vertical marks
        for xv, lab in self.marks:
            px = X(xv)
            p.setPen(cpen(THEME.c("faint"), 1, Qt.PenStyle.DotLine))
            p.drawLine(QPointF(px, pr.top()), QPointF(px, pr.bottom()))
            p.setFont(THEME.font(7))
            p.setPen(THEME.c("dim"))
            p.drawText(QRectF(px - 40, pr.bottom() - 14, 80, 12), Qt.AlignmentFlag.AlignCenter, lab)
        # cursor
        if self.cursor_x is not None and xr[0] <= self.cursor_x <= xr[1]:
            px = X(self.cursor_x)
            p.setPen(cpen(THEME.c("accent"), 1.2))
            p.drawLine(QPointF(px, pr.top()), QPointF(px, pr.bottom()))
            for s in self.series:
                yv = _interp(s.xs, s.ys, self.cursor_x)
                if yv is None:
                    continue
                col = THEME.c(s.color) if hasattr(THEME.p, s.color) else QColor(s.color)
                p.setPen(cpen(THEME.c("canvas"), 1.5))
                p.setBrush(col)
                p.drawEllipse(QPointF(px, Y(yv, s.axis)), 3.5, 3.5)
        # legend
        if self.legend:
            lx = pr.right() - 6
            p.setFont(THEME.font(7.5))
            fm = QFontMetricsF(THEME.font(7.5))
            for s in reversed([s for s in self.series if s.name]):
                w = fm.horizontalAdvance(s.name)
                col = THEME.c(s.color) if hasattr(THEME.p, s.color) else QColor(s.color)
                p.setPen(THEME.c("dim"))
                p.drawText(QRectF(lx - w, 8, w, 14), Qt.AlignmentFlag.AlignVCenter, s.name)
                p.setPen(cpen(col, 2, Qt.PenStyle.DashLine if s.dash else Qt.PenStyle.SolidLine))
                p.drawLine(QPointF(lx - w - 18, 15), QPointF(lx - w - 5, 15))
                lx -= w + 30
        # hover read-out
        if self.mouse_x is not None and pr.left() <= self.mouse_x <= pr.right() and self.series:
            xv = xr[0] + (self.mouse_x - pr.left()) / pr.width() * (xr[1] - xr[0])
            rows = [(self.xlabel or "x", _tick(xv, nice_step(xr[1] - xr[0]) / 10))]
            for s in self.series:
                yv = _interp(s.xs, s.ys, xv)
                if yv is not None and s.name:
                    rows.append((s.name, f"{yv:,.2f}".replace(",", " ")))
            p.setPen(cpen(THEME.c("faint"), 1, Qt.PenStyle.DotLine))
            p.drawLine(QPointF(self.mouse_x, pr.top()), QPointF(self.mouse_x, pr.bottom()))
            fm = QFontMetricsF(THEME.font(7.5, mono=True))
            w = max(fm.horizontalAdvance(f"{a}  {b}") for a, b in rows) + 16
            h = len(rows) * (fm.height() + 2) + 8
            bx = self.mouse_x + 10 if self.mouse_x + 10 + w < self.width() else self.mouse_x - 10 - w
            box = QRectF(bx, pr.top() + 6, w, h)
            p.setPen(cpen(THEME.c("line"), 1))
            p.setBrush(THEME.c("panel2", 240))
            p.drawRect(box)
            p.setFont(THEME.font(7.5, mono=True))
            yy = box.top() + 4
            for a, b in rows:
                p.setPen(THEME.c("dim"))
                p.drawText(QRectF(box.left() + 8, yy, w, fm.height()), Qt.AlignmentFlag.AlignLeft, a)
                p.setPen(THEME.c("text"))
                p.drawText(QRectF(box.left(), yy, w - 8, fm.height()), Qt.AlignmentFlag.AlignRight, b)
                yy += fm.height() + 2
        p.end()

    def mouseMoveEvent(self, ev: QMouseEvent) -> None:
        self.mouse_x = ev.position().x()
        self.update()

    def leaveEvent(self, _ev) -> None:
        self.mouse_x = None
        self.update()

    def mouseReleaseEvent(self, ev: QMouseEvent) -> None:
        if self.part and ev.position().y() < 26:
            self.clicked.emit(self.part, ev.globalPosition().toPoint())


def _tick(v: float, st: float) -> str:
    if st >= 1:
        return f"{v:,.0f}".replace(",", " ")
    dec = max(0, min(3, -int(math.floor(math.log10(st)))))
    return f"{v:.{dec}f}"


def _interp(xs: list[float], ys: list[float], x: float) -> float | None:
    if not xs or x < min(xs[0], xs[-1]) or x > max(xs[0], xs[-1]):
        return None
    if xs[0] > xs[-1]:
        xs, ys = xs[::-1], ys[::-1]
    lo, hi = 0, len(xs) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if xs[mid] <= x:
            lo = mid
        else:
            hi = mid
    if xs[hi] == xs[lo]:
        return ys[lo]
    u = (x - xs[lo]) / (xs[hi] - xs[lo])
    return ys[lo] + (ys[hi] - ys[lo]) * u


# =========================================================================== dial
class Dial(QWidget):
    def __init__(self, title: str, vmax: float, unit: str, red: float | None = None,
                 major: float | None = None, scale: float = 1.0, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)  # figures and drawings stay left-to-right
        self.title = title
        self.vmax = vmax
        self.unit = unit
        self.red = red
        self.major = major or nice_step(vmax, 8)
        self.scale_div = scale     # tick labels divided by this (rpm shown as x1000)
        self.value = 0.0
        self.sub = ""
        self.setMinimumSize(170, 170)

    def sizeHint(self) -> QSize:
        return QSize(200, 200)

    def paintEvent(self, _ev) -> None:
        p = QPainter(self)
        p.setLayoutDirection(Qt.LayoutDirection.LayoutDirectionAuto)  # text direction follows its own script
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        side = min(self.width(), self.height()) - 8
        c = QPointF(self.width() / 2, self.height() / 2 + 6)
        r = side / 2
        a0, a1 = 225.0, -45.0

        def ang(v: float) -> float:
            return math.radians(a0 + (a1 - a0) * max(0.0, min(1.0, v / self.vmax)))

        p.setPen(cpen(THEME.c("line"), 1))
        p.setBrush(THEME.c("panel2"))
        p.drawEllipse(c, r, r)
        if self.red:
            arc = QRectF(c.x() - r + 8, c.y() - r + 8, 2 * r - 16, 2 * r - 16)
            start = a0 + (a1 - a0) * self.red / self.vmax
            p.setPen(pen(THEME.c("bad"), 5, cap=Qt.PenCapStyle.FlatCap))
            p.drawArc(arc, int(start * 16), int((a1 - start) * 16))
        v = 0.0
        minor = self.major / 5
        p.setFont(THEME.font(7.5, mono=True))
        while v <= self.vmax + 1e-9:
            a = ang(v)
            is_major = abs((v / self.major) - round(v / self.major)) < 1e-6
            r1 = r - 6
            r2 = r - (16 if is_major else 10)
            col = THEME.c("bad") if self.red and v >= self.red else THEME.c("text" if is_major else "faint")
            p.setPen(cpen(col, 1.6 if is_major else 1))
            p.drawLine(QPointF(c.x() + r1 * math.cos(a), c.y() - r1 * math.sin(a)),
                       QPointF(c.x() + r2 * math.cos(a), c.y() - r2 * math.sin(a)))
            if is_major:
                tr = r - 28
                p.setPen(THEME.c("dim"))
                p.drawText(QRectF(c.x() + tr * math.cos(a) - 16, c.y() - tr * math.sin(a) - 7, 32, 14),
                           Qt.AlignmentFlag.AlignCenter, f"{v / self.scale_div:g}")
            v += minor
        a = ang(self.value)
        p.setPen(pen(THEME.c("accent"), 2.6))
        p.drawLine(c, QPointF(c.x() + (r - 14) * math.cos(a), c.y() - (r - 14) * math.sin(a)))
        p.setBrush(THEME.c("accent"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(c, 5, 5)
        p.setPen(THEME.c("text"))
        p.setFont(THEME.font(15, mono=True, bold=True))
        p.drawText(QRectF(c.x() - 60, c.y() + r * 0.28, 120, 24), Qt.AlignmentFlag.AlignCenter, f"{self.value:,.0f}".replace(",", " "))
        p.setFont(THEME.font(7.5, caps=True, bold=True))
        p.setPen(THEME.c("dim"))
        p.drawText(QRectF(c.x() - 60, c.y() + r * 0.28 + 22, 120, 14), Qt.AlignmentFlag.AlignCenter, self.unit)
        p.drawText(QRectF(c.x() - 60, c.y() - r * 0.45, 120, 14), Qt.AlignmentFlag.AlignCenter, self.title)
        if self.sub:
            p.setPen(THEME.c("accent"))
            p.setFont(THEME.font(10, mono=True, bold=True))
            p.drawText(QRectF(c.x() - 60, c.y() - r * 0.30, 120, 18), Qt.AlignmentFlag.AlignCenter, self.sub)
        p.end()


# =========================================================================== explanation popup
class InfoPopup(QFrame):
    """Floating card that explains a part: detailed / plain words, plus its live values."""

    def __init__(self, ctx, parent: QWidget | None = None) -> None:
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.ctx = ctx
        self.setObjectName("info")
        self.setFixedWidth(400)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 14, 18, 14)
        lay.setSpacing(8)
        top = QHBoxLayout()
        self.kicker = QLabel()
        self.kicker.setObjectName("section")
        top.addWidget(self.kicker)
        top.addStretch(1)
        self.mode = QPushButton()
        self.mode.setCheckable(True)
        self.mode.setCursor(Qt.CursorShape.PointingHandCursor)
        self.mode.toggled.connect(self._render)
        top.addWidget(self.mode)
        lay.addLayout(top)
        self.title = QLabel()
        self.title.setWordWrap(True)
        lay.addWidget(self.title)
        self.body = QLabel()
        self.body.setWordWrap(True)
        self.body.setTextFormat(Qt.TextFormat.PlainText)
        lay.addWidget(self.body)
        self.hair = QFrame()
        self.hair.setObjectName("hair")
        lay.addWidget(self.hair)
        self.values = QLabel()
        self.values.setTextFormat(Qt.TextFormat.RichText)
        self.values.setWordWrap(True)
        lay.addWidget(self.values)
        self.pid = ""
        self.rows: list[tuple[str, str]] = []

    def show_for(self, pid: str, pos: QPoint, rows: list[tuple[str, str]]) -> None:
        self.pid = pid
        self.rows = rows
        self.mode.blockSignals(True)
        self.mode.setChecked(bool(self.ctx.settings["simple"]))
        self.mode.blockSignals(False)
        self._render()
        self.adjustSize()
        scr = self.screen().availableGeometry() if self.screen() else None
        x, y = pos.x() + 14, pos.y() + 14
        if scr is not None:
            if x + self.width() > scr.right():
                x = pos.x() - self.width() - 14
            if y + self.height() > scr.bottom():
                y = max(scr.top(), scr.bottom() - self.height())
        self.move(x, y)
        self.show()

    def _render(self) -> None:
        p = THEME.p
        self.setStyleSheet(f"QFrame#info {{ background: {p.panel}; border: 1px solid {p.line};"
                           f" border-top: 3px solid {p.accent}; }}")
        title, detail, plain = knowledge.entry(self.pid)
        simple = self.mode.isChecked()
        self.mode.setText(t("g.detailed") if simple else t("g.simple"))
        self.kicker.setText(t("g.explain").upper())
        self.title.setText(title)
        self.title.setStyleSheet(f"font-size: {THEME.ui_size + 4}pt; font-weight: 600; color: {p.text};")
        self.body.setText(plain if simple else detail)
        self.body.setStyleSheet(f"color: {p.text}; line-height: 140%;")
        if self.rows:
            html = (f"<div style='color:{p.dim}; font-size:{THEME.ui_size - 1}pt; letter-spacing:1px'>"
                    f"{t('g.values').upper()}</div><table width='100%' cellspacing='0' cellpadding='2'>")
            for k, v in self.rows:
                html += (f"<tr><td style='color:{p.dim}'>{k}</td><td align='right' style='font-family:"
                         f"\"{THEME.mono_family}\"; color:{p.text}'>{v}</td></tr>")
            html += "</table>"
            self.values.setText(html)
            self.values.show()
            self.hair.show()
        else:
            self.values.hide()
            self.hair.hide()
        self.adjustSize()


# =========================================================================== parameter inspector
@dataclass
class P:
    """One inspector row."""
    kind: str                     # group | float | int | enum | bool | text | gears
    path: str = ""
    lo: float = 0.0
    hi: float = 1.0
    step: float = 1.0
    unit: str = ""
    dec: int = 1
    options: list[str] = field(default_factory=list)
    label: str = ""               # i18n key (default: p.<last path part>)
    part: str = ""                # knowledge id for the ⓘ hint
    when: Callable[[Any], bool] | None = None   # visible only when this returns True for the design
    scale: float = 1.0            # shown value = stored * scale (e.g. 0..1 shown as %)


class ParamPanel(QScrollArea):
    """Builds labelled editors from a list of :class:`P` and keeps them in sync with the design.

    Paths starting with ``demo.`` belong to the page (view state), not to the design."""

    changed = Signal(str, object)
    explain = Signal(str, QPoint)

    def __init__(self, ctx, spec: list[P], demo: dict[str, Any] | None = None,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.ctx = ctx
        self.spec = spec
        self.demo = demo if demo is not None else {}
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.editors: dict[str, tuple[P, QWidget, QSlider | None, QWidget]] = {}
        self._sync = False
        self.build()
        ctx.designChanged.connect(self.refresh)

    def value(self, path: str) -> Any:
        if path.startswith("demo."):
            return self.demo.get(path[5:])
        return self.ctx.get(path)

    def put(self, path: str, v: Any) -> None:
        if path.startswith("demo."):
            self.demo[path[5:]] = v
            self.changed.emit(path, v)
        else:
            self.ctx.set(path, v)
            self.changed.emit(path, v)

    def build(self) -> None:
        host = QWidget()
        lay = QVBoxLayout(host)
        lay.setContentsMargins(14, 8, 14, 18)
        lay.setSpacing(0)
        grid: QGridLayout | None = None
        row = 0
        self.editors.clear()
        for item in self.spec:
            if item.kind == "group":
                head = QLabel(t(item.label).upper())
                head.setObjectName("section")
                head.setContentsMargins(0, 16, 0, 6)
                lay.addWidget(head)
                hair = QFrame()
                hair.setObjectName("hair")
                lay.addWidget(hair)
                box = QWidget()
                grid = QGridLayout(box)
                grid.setContentsMargins(0, 8, 0, 0)
                grid.setHorizontalSpacing(10)
                grid.setVerticalSpacing(5)
                grid.setColumnStretch(0, 1)
                lay.addWidget(box)
                row = 0
                continue
            if grid is None:
                continue
            if item.kind == "gears":
                w = self._gears_editor()
                grid.addWidget(w, row, 0, 1, 2)
                self.editors[item.path or "gears"] = (item, w, None, w)
                row += 1
                continue
            key = item.label or ("p." + item.path.split(".")[-1])
            lab = QLabel(t(key))
            lab.setObjectName("dim")
            lab.setWordWrap(True)
            if item.part:
                lab.setText(t(key) + "  <span style='color:%s'>ⓘ</span>" % THEME.p.faint)
                lab.setCursor(Qt.CursorShape.WhatsThisCursor)
                lab.mousePressEvent = (lambda ev, pid=item.part: self.explain.emit(pid, ev.globalPosition().toPoint()))  # type: ignore[assignment]
                _, detail, _ = knowledge.entry(item.part)
                lab.setToolTip(f"<div style='max-width:320px'>{detail}</div>")
            editor, slider = self._editor(item)
            cell = QWidget()
            cl = QVBoxLayout(cell)
            cl.setContentsMargins(0, 0, 0, 0)
            cl.setSpacing(2)
            cl.addWidget(editor)
            if slider is not None:
                cl.addWidget(slider)
            grid.addWidget(lab, row, 0, Qt.AlignmentFlag.AlignTop)
            grid.addWidget(cell, row, 1)
            self.editors[item.path] = (item, editor, slider, lab)
            row += 1
        lay.addStretch(1)
        self.setWidget(host)
        self.refresh()

    def _editor(self, it: P) -> tuple[QWidget, QSlider | None]:
        if it.kind == "enum":
            cb = QComboBox()
            for o in it.options:
                cb.addItem(t("e." + o), o)
            cb.currentIndexChanged.connect(lambda _i, cb=cb, it=it: self._sync or self.put(it.path, cb.currentData()))
            cb.setMinimumWidth(150)
            return cb, None
        if it.kind == "bool":
            ch = QCheckBox()
            ch.toggled.connect(lambda v, it=it: self._sync or self.put(it.path, bool(v)))
            return ch, None
        if it.kind == "text":
            le = QLineEdit()
            le.setMinimumWidth(150)
            le.editingFinished.connect(lambda le=le, it=it: self._sync or self.put(it.path, le.text().strip()))
            return le, None
        if it.kind == "int":
            sb = QSpinBox()
            sb.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
            sb.setRange(int(it.lo), int(it.hi))
            sb.setSingleStep(int(it.step) or 1)
            if it.unit:
                sb.setSuffix(" " + it.unit)
            sb.setMinimumWidth(150)
            sb.setAlignment(Qt.AlignmentFlag.AlignRight)
            sb.setKeyboardTracking(False)
            sb.valueChanged.connect(lambda v, it=it: self._sync or self.put(it.path, int(v)))
            return sb, None
        ds = QDoubleSpinBox()
        ds.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        ds.setDecimals(it.dec)
        ds.setRange(it.lo * it.scale, it.hi * it.scale)
        ds.setSingleStep(it.step * it.scale)
        if it.unit:
            ds.setSuffix(" " + it.unit)
        ds.setMinimumWidth(150)
        ds.setAlignment(Qt.AlignmentFlag.AlignRight)
        ds.setKeyboardTracking(False)
        sl = QSlider(Qt.Orientation.Horizontal)
        sl.setRange(0, 1000)
        sl.setFixedHeight(14)

        def from_spin(v: float, it: P = it, sl: QSlider = sl) -> None:
            if self._sync:
                return
            self._sync = True
            sl.setValue(int(round((v / it.scale - it.lo) / (it.hi - it.lo) * 1000)))
            self._sync = False
            self.put(it.path, float(v) / it.scale)

        def from_slider(i: int, it: P = it, ds: QDoubleSpinBox = ds) -> None:
            if self._sync:
                return
            v = it.lo + (it.hi - it.lo) * i / 1000.0
            v = round(v / it.step) * it.step
            self._sync = True
            ds.setValue(v * it.scale)
            self._sync = False
            self.put(it.path, float(v))

        ds.valueChanged.connect(from_spin)
        sl.valueChanged.connect(from_slider)
        return ds, sl

    def _gears_editor(self) -> QWidget:
        w = QWidget()
        lay = QGridLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setHorizontalSpacing(10)
        lay.setVerticalSpacing(4)
        self._gear_spins: list[QDoubleSpinBox] = []
        gears = self.ctx.design.transmission.gears
        for i, g in enumerate(gears):
            lab = QLabel(f"{i + 1}. {t('g.gear')}")
            lab.setObjectName("dim")
            sb = QDoubleSpinBox()
            sb.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
            sb.setDecimals(3)
            sb.setRange(0.3, 7.0)
            sb.setSingleStep(0.01)
            sb.setValue(g)
            sb.setKeyboardTracking(False)
            sb.setAlignment(Qt.AlignmentFlag.AlignRight)
            sb.setMinimumWidth(150)
            sb.valueChanged.connect(lambda v, i=i: self._set_gear(i, v))
            lay.addWidget(lab, i, 0)
            lay.addWidget(sb, i, 1)
            self._gear_spins.append(sb)
        btns = QHBoxLayout()
        add = QPushButton("+ " + t("g.add_gear"))
        rem = QPushButton("− " + t("g.remove_gear"))
        add.clicked.connect(self._add_gear)
        rem.clicked.connect(self._remove_gear)
        add.setEnabled(len(gears) < 10)
        rem.setEnabled(len(gears) > 3)
        btns.addWidget(add)
        btns.addWidget(rem)
        lay.addLayout(btns, len(gears), 0, 1, 2)
        return w

    def _set_gear(self, i: int, v: float) -> None:
        if self._sync:
            return
        gears = list(self.ctx.design.transmission.gears)
        gears[i] = float(v)
        self.ctx.design.transmission.gears = gears
        self.ctx.touch()
        self.changed.emit("transmission.gears", gears)

    def _add_gear(self) -> None:
        g = list(self.ctx.design.transmission.gears)
        g.append(round(g[-1] * (g[-1] / g[-2]) if len(g) > 1 else 0.8, 3))
        self.ctx.design.transmission.gears = g
        self.ctx.touch()
        self.build()

    def _remove_gear(self) -> None:
        g = list(self.ctx.design.transmission.gears)
        if len(g) > 3:
            g.pop()
        self.ctx.design.transmission.gears = g
        self.ctx.touch()
        self.build()

    def refresh(self) -> None:
        if self._sync:
            return
        self._sync = True
        try:
            for path, (it, ed, sl, lab) in self.editors.items():
                if it.kind == "gears":
                    gears = self.ctx.design.transmission.gears
                    if len(getattr(self, "_gear_spins", [])) != len(gears):
                        self._sync = False
                        self.build()
                        return
                    for sb, g in zip(self._gear_spins, gears):
                        sb.setValue(g)
                    continue
                v = self.value(path)
                if it.when is not None:
                    vis = bool(it.when(self.ctx.design))
                    ed.parentWidget().setVisible(vis)
                    lab.setVisible(vis)
                if it.kind == "enum":
                    i = ed.findData(v)
                    if i >= 0:
                        ed.setCurrentIndex(i)
                elif it.kind == "bool":
                    ed.setChecked(bool(v))
                elif it.kind == "text":
                    if not ed.hasFocus():
                        ed.setText(str(v))
                elif it.kind == "int":
                    ed.setValue(int(v))
                else:
                    ed.setValue(float(v) * it.scale)
                    if sl is not None:
                        sl.setValue(int(round((float(v) - it.lo) / (it.hi - it.lo) * 1000)))
        finally:
            self._sync = False


# =========================================================================== playback bar
def _icon(kind: str, color: QColor, size: int = 18) -> QIcon:
    pm = QPixmap(size * 2, size * 2)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(2, 2)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(color)
    s = size
    if kind == "play":
        p.drawPolygon(poly([(s * 0.30, s * 0.20), (s * 0.80, s * 0.50), (s * 0.30, s * 0.80)]))
    elif kind == "pause":
        p.drawRect(QRectF(s * 0.28, s * 0.22, s * 0.15, s * 0.56))
        p.drawRect(QRectF(s * 0.57, s * 0.22, s * 0.15, s * 0.56))
    elif kind == "fwd":
        p.drawPolygon(poly([(s * 0.25, s * 0.25), (s * 0.60, s * 0.50), (s * 0.25, s * 0.75)]))
        p.drawRect(QRectF(s * 0.64, s * 0.25, s * 0.10, s * 0.50))
    elif kind == "back":
        p.drawPolygon(poly([(s * 0.75, s * 0.25), (s * 0.40, s * 0.50), (s * 0.75, s * 0.75)]))
        p.drawRect(QRectF(s * 0.26, s * 0.25, s * 0.10, s * 0.50))
    elif kind == "restart":
        pn = QPen(color, s * 0.11)
        pn.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pn)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawArc(QRectF(s * 0.25, s * 0.25, s * 0.5, s * 0.5), 60 * 16, 270 * 16)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color)
        p.drawPolygon(poly([(s * 0.62, s * 0.14), (s * 0.80, s * 0.30), (s * 0.58, s * 0.36)]))
    p.end()
    return QIcon(pm)


class PlaybackBar(QFrame):
    playToggled = Signal(bool)
    stepped = Signal(int)
    restart = Signal()
    scrubbed = Signal(float)
    speedChanged = Signal(float)

    SPEEDS = [0.02, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("panel")
        self.setFixedHeight(48)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 6, 14, 6)
        lay.setSpacing(6)
        self.b_restart = QToolButton()
        self.b_back = QToolButton()
        self.b_play = QToolButton()
        self.b_fwd = QToolButton()
        for b in (self.b_restart, self.b_back, self.b_play, self.b_fwd):
            b.setIconSize(QSize(18, 18))
            b.setFixedSize(32, 32)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            lay.addWidget(b)
        self.b_play.setFixedSize(38, 32)
        self.playing = True
        self.b_play.clicked.connect(self.toggle)
        self.b_back.clicked.connect(lambda: self.stepped.emit(-1))
        self.b_fwd.clicked.connect(lambda: self.stepped.emit(1))
        self.b_restart.clicked.connect(self.restart.emit)
        lay.addSpacing(8)
        self.speed = QComboBox()
        for s in self.SPEEDS:
            self.speed.addItem(f"{s:g}×", s)
        self.speed.setCurrentIndex(3)
        self.speed.currentIndexChanged.connect(lambda _i: self.speedChanged.emit(self.speed.currentData()))
        self.speed.setFixedWidth(78)
        lay.addWidget(self.speed)
        lay.addSpacing(10)
        self.scrub = QSlider(Qt.Orientation.Horizontal)
        self.scrub.setRange(0, 1000)
        self.scrub.sliderMoved.connect(lambda v: self.scrubbed.emit(v / 1000.0))
        self.scrub.sliderPressed.connect(lambda: self.scrubbed.emit(self.scrub.value() / 1000.0))
        lay.addWidget(self.scrub, 1)
        lay.addSpacing(10)
        self.readout = QLabel()
        self.readout.setObjectName("mono")
        self.readout.setMinimumWidth(250)
        self.readout.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lay.addWidget(self.readout)
        self.retheme()
        self.retranslate()

    def retheme(self) -> None:
        col = THEME.c("text")
        self.b_restart.setIcon(_icon("restart", col))
        self.b_back.setIcon(_icon("back", col))
        self.b_fwd.setIcon(_icon("fwd", col))
        self.b_play.setIcon(_icon("pause" if self.playing else "play", THEME.c("accent")))

    def retranslate(self) -> None:
        self.b_restart.setToolTip(t("pb.restart"))
        self.b_back.setToolTip(t("pb.step_b") + "  [ , ]")
        self.b_fwd.setToolTip(t("pb.step_f") + "  [ . ]")
        self.b_play.setToolTip((t("pb.pause") if self.playing else t("pb.play")) + "  [Space]")
        self.speed.setToolTip(t("pb.speed"))

    def toggle(self) -> None:
        self.set_playing(not self.playing)

    def set_playing(self, v: bool) -> None:
        self.playing = v
        self.retheme()
        self.retranslate()
        self.playToggled.emit(v)

    def set_progress(self, u: float, text: str) -> None:
        if not self.scrub.isSliderDown():
            self.scrub.blockSignals(True)
            self.scrub.setValue(int(max(0.0, min(1.0, u)) * 1000))
            self.scrub.blockSignals(False)
        self.readout.setText(text)

    def factor(self) -> float:
        return float(self.speed.currentData())


class Segmented(QWidget):
    """Row of exclusive text buttons (view switcher)."""

    changed = Signal(int)

    def __init__(self, labels: list[str], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.lay = QHBoxLayout(self)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.lay.setSpacing(0)
        self.buttons: list[QPushButton] = []
        self.set_labels(labels)

    def set_labels(self, labels: list[str]) -> None:
        cur = self.current() if self.buttons else 0
        while self.lay.count():
            item = self.lay.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        self.buttons = []
        for i, lab in enumerate(labels):
            b = QPushButton(lab.replace("&", "&&"))
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _c=False, i=i: self.select(i))
            self.lay.addWidget(b)
            self.buttons.append(b)
        self.lay.addStretch(1)
        self.select(min(cur, len(labels) - 1), emit=False)
        self.restyle()

    def restyle(self) -> None:
        p = THEME.p
        self.setStyleSheet(
            f"QPushButton {{ background: transparent; border: none; border-bottom: 2px solid transparent;"
            f" border-radius: 0; padding: 7px 10px; color: {p.dim}; }}"
            f" QPushButton:hover {{ color: {p.text}; }}"
            f" QPushButton:checked {{ color: {p.text}; background: transparent; border-bottom: 2px solid {p.accent}; }}")

    def current(self) -> int:
        for i, b in enumerate(self.buttons):
            if b.isChecked():
                return i
        return 0

    def select(self, i: int, emit: bool = True) -> None:
        for j, b in enumerate(self.buttons):
            b.setChecked(i == j)
        if emit:
            self.changed.emit(i)


def hair() -> QFrame:
    f = QFrame()
    f.setObjectName("hair")
    return f


def stroker_path(path: QPainterPath, width: float) -> QPainterPath:
    s = QPainterPathStroker()
    s.setWidth(width)
    return s.createStroke(path)
