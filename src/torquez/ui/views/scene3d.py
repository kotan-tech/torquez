"""Canvases that show rendered 3D parts.

``RenderCanvas`` keeps the 2D scene coordinates (zoom, pan, overlays) and draws the parts with an
orthographic camera that matches them.  ``OrbitCanvas`` has a perspective camera that is turned with
the mouse.  Hovering and clicking use the part ids of the rendered picture."""
from __future__ import annotations

import copy
import math
import os
import threading
import time
from dataclasses import replace
from typing import Any

import numpy as np
from PySide6.QtCore import QObject, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QMouseEvent, QPainter, QWheelEvent

from ..gfx import body as B
from ..gfx import render as G
from ..theme import THEME
from ..widgets import Canvas, mix

Array = np.ndarray


# ------------------------------------------------------------------ render quality that follows the machine
class _Quality:
    """Picture size and antialiasing are reduced while frames take too long and restored when there is room."""

    def __init__(self) -> None:
        self.ema = 0.0
        self.level = 0
        self.fixed = os.environ.get("TORQUEZ_QUALITY", "") == "high"
        self.hold = 0

    LEVELS = ((2.0, 1.0), (1.0, 1.0), (1.0, 0.72), (1.0, 0.5))

    def get(self) -> tuple[float, float]:
        return self.LEVELS[0 if self.fixed else self.level]

    def note(self, dt: float) -> None:
        self.ema = dt if self.ema == 0 else self.ema * 0.8 + dt * 0.2
        self.hold += 1
        if self.hold < 6:
            return
        if self.ema > 0.055 and self.level < 3:
            self.level += 1
            self.hold, self.ema = 0, 0.0
        elif self.ema < 0.012 and self.level > 0 and self.hold > 90:
            self.level -= 1
            self.hold, self.ema = 0, 0.0


QUALITY = _Quality()


# ------------------------------------------------------------------ body meshes computed in the background
class _Bodies(QObject):
    ready = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.last: B.Body | None = None
        self.want: Any = None
        self.busy = False
        self.lock = threading.Lock()

    def get(self, d: Any) -> B.Body:
        """Best body available now; a better one is computed in a thread and announced with ``ready``."""
        sig = B.signature(d)
        b = B.cached(sig)
        if b is None and self.last is None:
            b = B.get(d, False)
        if b is None or not b.fine:
            with self.lock:
                self.want = (sig, copy.deepcopy(d))
                if not self.busy:
                    self.busy = True
                    threading.Thread(target=self._work, daemon=True).start()
        if b is not None:
            self.last = b
        return b or self.last      # type: ignore[return-value]

    def _work(self) -> None:
        while True:
            with self.lock:
                job, self.want = self.want, None
                if job is None:
                    self.busy = False
                    return
            sig, d = job
            try:
                if B.cached(sig) is None:
                    B.get(d, False)
                    self.ready.emit()
                if self.want is None:
                    B.get(d, True)
                    self.ready.emit()
            except RuntimeError:           # the application is closing
                with self.lock:
                    self.busy = False
                return


_bodies: _Bodies | None = None


def bodies() -> _Bodies:
    global _bodies
    if _bodies is None:
        _bodies = _Bodies()
    return _bodies


# ------------------------------------------------------------------ look
def studio(**kw: Any) -> G.Look:
    """Lighting and colours that go with the current theme."""
    light = not THEME.p.dark
    cv = THEME.c("canvas")
    base = dict(bright=1.0 if light else 0.0, accent=G.rgb(THEME.c("selection")), exposure=0.92 if light else 1.0,
                floor_color=G.rgb(mix(cv, THEME.c("text"), 0.02 if light else 0.16)) if light else tuple(1.0 * v + 0.010 for v in G.rgb(mix(cv, THEME.c("metal_dark"), 0.22))))
    base.update(kw)
    return G.Look(**base)       # type: ignore[arg-type]


class RenderCanvas(Canvas):
    """2D canvas with rendered parts under its drawing."""

    def __init__(self, ctx, scene: QRectF, parent=None) -> None:
        super().__init__(ctx, scene, parent)
        self.frame3d: G.Frame | None = None
        self.cam: G.Camera | None = None
        self.uses_body = False

    def body(self, d: Any) -> B.Body:
        if not self.uses_body:
            self.uses_body = True
            bodies().ready.connect(self.update)
        return bodies().get(d)

    def shoot(self, p: QPainter, nodes: list[G.Node], cam: G.Camera, look: G.Look) -> None:
        """Render and paint into the widget (painter in any transform)."""
        ss, k = QUALITY.get()
        if not self.ctx.settings["antialias"]:
            ss = 1.0
        look.ssaa = ss
        look.highlight = self.hover or ""
        if look.bright > 0.5:                      # a see-through body has to be darker than the paper
            for n in nodes:
                if n.skin == "ghost":
                    n.mat = replace(n.mat, color=tuple(0.16 * v for v in n.mat.color), alpha=min(0.5, n.mat.alpha * 1.3))
        r = self.devicePixelRatioF() * k
        w, h = max(8, int(self.width() * r)), max(8, int(self.height() * r))
        c = copy.copy(cam)
        c.scale, c.centre = cam.scale * r, (cam.centre[0] * r, cam.centre[1] * r)
        t0 = time.perf_counter()
        self.frame3d = G.render(nodes, c, w, h, look, True)
        QUALITY.note(time.perf_counter() - t0)
        self.cam = cam
        p.save()
        p.resetTransform()
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.drawImage(QRectF(0, 0, self.width(), self.height()), self.frame3d.image)
        p.restore()

    def ortho(self, p: QPainter, nodes: list[G.Node], look: G.Look, right: tuple[float, float, float], up: tuple[float, float, float], radius: float,
              origin: tuple[float, float, float] = (0.0, 0.0, 0.0), focus: tuple[float, float, float] | None = None) -> None:
        """Draw with a camera in which scene (x, y) = right·x − up·y from ``origin``."""
        o, f = np.asarray(origin, float), np.asarray(focus if focus is not None else origin, float)
        r_, u_ = np.asarray(right, float), np.asarray(up, float)
        q = self.map(float((f - o) @ r_), -float((f - o) @ u_))
        self.shoot(p, nodes, G.Camera(f, r_, u_, self.scale(), (q.x(), q.y()), 0.0, radius * 3.5, radius), look)

    def project(self, *pts: Any) -> list[QPointF]:
        """World points to widget pixels."""
        if self.cam is None:
            return [QPointF() for _ in pts]
        return [QPointF(float(a), float(b)) for a, b in self.cam.project(np.asarray(pts, float), max(self.width(), 8), max(self.height(), 8))]

    def _hit(self, pos: QPointF) -> str | None:
        h = super()._hit(pos)
        if h or self.frame3d is None:
            return h
        r = self.frame3d.w / max(self.width(), 1)
        return self.frame3d.pick(pos.x() * r, pos.y() * r)


class OrbitCanvas(RenderCanvas):
    """Perspective view turned with the mouse: drag to orbit, right-drag to move, wheel to zoom."""

    YAW, PITCH, FOV = -30.0, 16.0, 26.0

    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-1, -1, 2, 2))
        self.page = page
        self.yaw, self.pitch, self.zoom3 = math.radians(self.YAW), math.radians(self.PITCH), 1.0
        self.shift = QPointF(0, 0)
        self._orbit: tuple[QPointF, bool] | None = None
        self.grid = False

    # ---- to override
    def nodes(self) -> list[G.Node]:
        return []

    def bounds(self) -> tuple[tuple[float, float, float], float]:
        """(centre, radius) of what should fill the picture."""
        return (0.0, 0.0, 0.0), 500.0

    def look(self) -> G.Look:
        return studio()

    # ----
    def reset_view(self) -> None:
        self.yaw, self.pitch, self.zoom3 = math.radians(self.YAW), math.radians(self.PITCH), 1.0
        self.shift = QPointF(0, 0)
        self.update()

    def camera(self) -> G.Camera:
        c, r = self.bounds()
        cy, sy, cp, sp = math.cos(self.yaw), math.sin(self.yaw), math.cos(self.pitch), math.sin(self.pitch)
        right = np.array((cy, sy, 0.0))
        fwd = np.array((-sy * cp, cy * cp, -sp))
        w, h = max(self.width(), 8), max(self.height(), 8)
        asp = w / h
        dist = r / math.tan(math.radians(self.FOV) / 2) / self.zoom3 * (1.0 if asp > 1.0 else 1.0)
        return G.Camera(np.asarray(c, float), right, np.cross(right, fwd), 1.0, (w / 2 + self.shift.x(), h / 2 + self.shift.y()), self.FOV, dist, r * 1.25)

    def paint_scene(self, p: QPainter) -> None:
        self.shoot(p, self.nodes(), self.camera(), self.look())

    # ---- mouse
    def mousePressEvent(self, ev: QMouseEvent) -> None:
        if ev.button() in (Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton, Qt.MouseButton.MiddleButton):
            pan = ev.button() != Qt.MouseButton.LeftButton or bool(ev.modifiers() & Qt.KeyboardModifier.ShiftModifier)
            self._orbit = (ev.position(), pan)
            self._moved = False

    def mouseMoveEvent(self, ev: QMouseEvent) -> None:
        if self._orbit is not None:
            last, pan = self._orbit
            dv = ev.position() - last
            if not self._moved and abs(dv.x()) + abs(dv.y()) < 4:
                return
            self._moved = True
            if pan:
                self.shift += dv
            else:
                self.yaw -= dv.x() * 0.0075
                self.pitch = max(math.radians(-12), min(math.radians(88), self.pitch + dv.y() * 0.006))
            self._orbit = (ev.position(), pan)
            self.update()
            return
        h = self._hit(ev.position())
        if h != self.hover:
            self.hover = h
            self.setCursor(Qt.CursorShape.PointingHandCursor if h else Qt.CursorShape.OpenHandCursor)
            self.update()

    def mouseReleaseEvent(self, ev: QMouseEvent) -> None:
        if self._orbit is not None and not self._moved and ev.button() == Qt.MouseButton.LeftButton:
            h = self._hit(ev.position())
            if h:
                self.partClicked.emit(h, ev.globalPosition().toPoint())
        self._orbit = None

    def wheelEvent(self, ev: QWheelEvent) -> None:
        self.zoom3 = max(0.4, min(9.0, self.zoom3 * 1.0013 ** ev.angleDelta().y()))
        self.update()

    def callout3d(self, p: QPainter, point: Any, pid: str, dx: float, dy: float) -> None:
        from .. import knowledge
        self.callout(p, self.project(point)[0], knowledge.entry(pid)[0], dx, dy, pid=pid)
