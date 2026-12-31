from __future__ import annotations

import bisect
import math
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QRadialGradient
from PySide6.QtWidgets import QHBoxLayout, QHeaderView, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

from ..gfx import car as K
from ..gfx.mesh import R as R_
from ..gfx.mesh import S, T
from ..i18n import t
from ..page import Page
from ..theme import THEME
from ..views.car_draw import PLAN, car_side, ghost_side, wheel_centres
from ..views.scene3d import RenderCanvas, studio
from ..widgets import Canvas, Chart, Dial, P, Series, cpen, heat_color, mix, pen


def b_top(d: Any) -> float:
    return max(d.body.height, 1100.0)


def road(p: QPainter, r: QRectF, x: float, top: float, step: int, stop: float | None = None) -> list[tuple[float, int]]:
    """Straight road for a car driving to the left that has covered ``x`` mm; returns the distance boards."""
    left, right = r.x() - 3500, r.right() + 3500
    rail = mix(THEME.c("canvas"), THEME.c("metal"), 0.38)
    for k in range(int((x - right) // 2000), int((x - left) // 2000) + 1):
        p.fillRect(QRectF(x - k * 2000, -640, 90, 640), mix(rail, THEME.c("canvas"), 0.35))
    g = QLinearGradient(0, -800, 0, -520)
    for u, c in ((0.0, 0.10), (0.25, 0.65), (0.45, 0.20), (0.60, 0.75), (1.0, 0.05)):
        g.setColorAt(u, mix(THEME.c("canvas"), THEME.c("metal"), 0.12 + 0.45 * c))
    p.fillRect(QRectF(left, -800, right - left, 280), g)
    g = QLinearGradient(0, 0, 0, 700)
    g.setColorAt(0, mix(THEME.c("canvas"), THEME.c("text"), 0.15))
    g.setColorAt(1, mix(THEME.c("canvas"), THEME.c("text"), 0.07))
    p.fillRect(QRectF(left, 0, right - left, 900), g)
    for k in range(int((x - right) // 6000), int((x - left) // 6000) + 1):
        p.fillRect(QRectF(x - k * 6000, 330, 3000, 46), THEME.c("text", 150))
    if stop is not None:                         # chequered line where the car comes to rest
        for i in range(4):
            for j in range(6):
                p.fillRect(QRectF(x - stop - 200 + i * 100, 20 + j * 100, 100, 100), THEME.c("text", 230) if (i + j) % 2 else QColor(12, 12, 14, 230))
    out = []
    for k in range(max(0, int((x - right) // (step * 1000))), int((x - left) // (step * 1000)) + 1):
        sx = x - k * step * 1000
        p.fillRect(QRectF(sx - 30, -top - 340, 60, top + 340), rail)
        p.fillRect(QRectF(sx - 420, -top - 780, 840, 470), THEME.c("accent") if k == 0 else mix(THEME.c("canvas"), THEME.c("text"), 0.22))
        out.append((sx, k * step))
    return out


def paint_boards(p: QPainter, cv: Canvas, boards: list[tuple[float, int]], top: float) -> None:
    for sx, m in boards:
        cv.label(p, cv.map(sx, -top - 545), f"{m}", THEME.c("canvas") if m == 0 else THEME.c("text"), 11, mono=True, bold=True, align=Qt.AlignmentFlag.AlignHCenter)


class TrackView(RenderCanvas):
    """The car running down a straight, the camera following it, distance markers passing by."""

    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-2200, -2000, 9000, 2500))
        self.page = page
        self.allow_zoom = False
        self._boards: list[tuple[float, int]] = []

    def frame(self):
        return self.page.frame()

    def prepare(self) -> None:
        b = self.ctx.design.body
        self.scene = QRectF(-2300, -b.height - 1150, b.length + 4200, b.height + 1750)

    def paint_scene(self, p: QPainter) -> None:
        d = self.ctx.design
        f = self.frame()
        x = f.x * 1000 if f else 0.0
        r = self.scene
        self._boards = road(p, r, x, b_top(d), 25)
        cf = self.page.compare_frame()
        if cf is not None and self.ctx.compare is not None:
            ghost_side(p, self.ctx.compare, x - cf.x * 1000)
        rf = wheel_centres(d)[2]
        squat = max(-2.0, min(2.0, (f.a / 9.81) * 1.6)) if f else 0.0
        car_side(self, p, d, x / rf, pitch=squat)
        if f and getattr(f, "slip", False):
            fc, rc, _, _ = wheel_centres(d)
            c = fc if d.driveline.drive == "fwd" else rc
            p.setPen(Qt.PenStyle.NoPen)
            for k in range(26):
                u = (k * 0.6180339 + self.page.t * 1.7) % 1.0
                rr = 90 + 420 * u
                q = QPointF(c.x() + 160 + 1500 * u, -60 - 420 * u ** 1.4 * (0.5 + ((k * 0.7548) % 1.0)))
                g = QRadialGradient(q, rr)
                g.setColorAt(0, QColor(225, 228, 232, int(70 * (1 - u))))
                g.setColorAt(1, QColor(225, 228, 232, 0))
                p.setBrush(g)
                p.drawEllipse(q, rr, rr)

    def paint_overlay(self, p: QPainter) -> None:
        paint_boards(p, self, self._boards, b_top(self.ctx.design))
        f = self.frame()
        if not f:
            return
        self.label(p, QPointF(20, 28), f"{f.t:6.2f} s   ·   {f.x:7.1f} m", THEME.c("text"), 15, bold=True, mono=True)
        tags = []
        if f.slip:
            tags.append((t("r.wheelspin"), THEME.c("bad")))
        if f.shifting:
            tags.append((t("r.shift"), THEME.c("warn")))
        if f.boost < 0.95 and self.ctx.design.induction.kind == "turbo":
            tags.append((f"boost {f.boost * 100:.0f}%", THEME.c("accent2")))
        x = 20
        for txt, col in tags:
            r = self.label(p, QPointF(x, 56), txt, col, 10, bold=True, bg=True)
            x = r.right() + 16
        rows = [("v", f"{f.v * 3.6:6.1f} km/h"), ("a", f"{f.a / 9.81:+5.2f} g"), (t("r.gear"), f"{f.gear}"),
                ("rpm", f"{f.rpm:6.0f}"), ("T", f"{f.torque:5.0f} Nm"), ("F", f"{f.drive_force / 1000:5.2f} kN"),
                ("F_drag", f"{f.drag:5.0f} N"), ("Fz F/R", f"{f.load_front / 1000:.1f} / {f.load_rear / 1000:.1f} kN")]
        cf = self.page.compare_frame()
        if cf is not None:
            rows.append(("Δx " + self.ctx.compare_name[:10], f"{cf.x - f.x:+6.1f} m"))
        self.hud(p, self.width() - 214, 16, rows, title=t("g.values").upper(), width=198)


class TrackPanel(QWidget):
    def __init__(self, ctx, page) -> None:
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.track = TrackView(ctx, page)
        lay.addWidget(self.track, 3)
        row = QHBoxLayout()
        row.setContentsMargins(10, 6, 10, 6)
        e = ctx.design.engine
        self.speedo = Dial("km/h", 320, "km/h")
        self.tacho = Dial("rpm ×1000", 9000, "rpm", red=e.redline, major=1000, scale=1000)
        self.speedo.setMinimumSize(190, 190)
        self.tacho.setMinimumSize(190, 190)
        row.addStretch(1)
        row.addWidget(self.tacho)
        row.addSpacing(20)
        row.addWidget(self.speedo)
        row.addStretch(1)
        lay.addLayout(row, 2)
        self.partClicked = self.track.partClicked

    def paintEvent(self, _ev) -> None:
        p = QPainter(self)
        p.fillRect(self.rect(), THEME.c("canvas"))
        p.end()

    def update(self) -> None:   # noqa: D401 - refresh children
        self.track.update()
        self.speedo.update()
        self.tacho.update()
        super().update()


class BrakingView(RenderCanvas):
    """100–0 km/h stop: the car slows down, the distance grows, ABS pulses."""

    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-2000, -2200, 52000, 3000))
        self.page = page
        self.allow_zoom = False
        self._boards: list[tuple[float, int]] = []

    def prepare(self) -> None:
        b = self.ctx.design.body
        self.scene = QRectF(-6200, -b.height - 1300, b.length + 9600, b.height + 2300)

    def paint_scene(self, p: QPainter) -> None:
        d = self.ctx.design
        fr = self.ctx.analysis.braking
        if not fr:
            return
        f = self.page.brake_frame()
        L, x = fr[-1].x * 1000, f.x * 1000
        self._boards = road(p, self.scene, x, b_top(d), 5, L)
        fc, rc, rf, rr = wheel_centres(d)
        # rubber left on the road behind the wheels
        for c in (fc, rc):
            p.fillRect(QRectF(c.x(), 40, x, 34), QColor(0, 0, 0, 120))
        if self.ctx.compare_analysis is not None:
            cfr = self.ctx.compare_analysis.braking
            cf = cfr[min(bisect.bisect_left([q.t for q in cfr], self.page.bt), len(cfr) - 1)]
            ghost_side(p, self.ctx.compare, x - cf.x * 1000)
        car_side(self, p, d, x / rf, pitch=max(-2.4, f.a / 9.81 * 2.0))
        if f.abs_active:
            for c in (fc, rc):
                p.setPen(cpen(THEME.c("accent2"), 2.4))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawEllipse(c, rf + 50, rf + 50)

    def paint_overlay(self, p: QPainter) -> None:
        f = self.page.brake_frame()
        fr = self.ctx.analysis.braking
        if not fr:
            return
        paint_boards(p, self, self._boards, b_top(self.ctx.design))
        # the whole stop as a strip: distance covered and speed left
        x0, x1, y = 24.0, self.width() - 24.0, self.height() - 34.0
        n = fr[-1].x
        curve = QPainterPath(QPointF(x0, y))
        for q in fr:
            curve.lineTo(x0 + (x1 - x0) * q.x / n, y - 46 * q.v / fr[0].v)
        curve.lineTo(x1, y)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(THEME.c("accent", 60))
        p.drawPath(curve)
        p.setPen(cpen(THEME.c("dim"), 1))
        p.drawLine(QPointF(x0, y), QPointF(x1, y))
        for m in range(0, int(n) + 1, 10):
            q = QPointF(x0 + (x1 - x0) * m / n, y)
            p.drawLine(q, QPointF(q.x(), y + 5))
            self.label(p, QPointF(q.x(), y + 15), f"{m} m", THEME.c("dim"), 8, mono=True, align=Qt.AlignmentFlag.AlignHCenter)
        xx = x0 + (x1 - x0) * f.x / n
        p.setPen(cpen(THEME.c("accent"), 2))
        p.drawLine(QPointF(xx, y - 52), QPointF(xx, y + 4))
        self.label(p, QPointF(20, 28), f"{t('v.braking')} · 100 → 0 km/h", THEME.c("accent"), 14, bold=True)
        rows = [("t", f"{f.t:5.2f} s"), ("v", f"{f.v * 3.6:5.1f} km/h"), ("x", f"{f.x:5.1f} m"),
                ("a", f"{f.a / 9.81:+5.2f} g"), ("ABS", "●" if f.abs_active else "—"),
                (t("r.stop"), f"{fr[-1].x:.1f} m")]
        self.hud(p, self.width() - 214, 16, rows, title=t("g.values").upper(), width=198)


class SkidpadView(RenderCanvas):
    """Plan view of a 40 m circle at the grip limit: speed, lateral g, slip angles."""

    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-56000, -56000, 112000, 112000))
        self.page = page

    def paint_scene(self, p: QPainter) -> None:
        d = self.ctx.design
        s = self.ctx.analysis.skidpad
        R = s.radius * 1000
        p.setPen(pen(mix(THEME.c("canvas"), THEME.c("text"), 0.15), 9000))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPointF(0, 0), R, R)
        for rr in (R - 4400, R + 4400):
            p.setPen(cpen(THEME.c("text", 120), 1.4))
            p.drawEllipse(QPointF(0, 0), rr, rr)
        p.setPen(cpen(THEME.c("accent2", 170), 1.2, Qt.PenStyle.DashLine))
        p.drawEllipse(QPointF(0, 0), R, R)
        p.setPen(Qt.PenStyle.NoPen)
        for k in range(48):                                    # cones along the inner edge
            q = math.tau * k / 48
            p.setBrush(QColor(255, 120, 30))
            p.drawEllipse(QPointF((R - 5400) * math.cos(q), (R - 5400) * math.sin(q)), 330, 330)
        ring = QPainterPath()
        ring.addEllipse(QPointF(0, 0), R + 4500, R + 4500)
        inner = QPainterPath()
        inner.addEllipse(QPointF(0, 0), R - 4500, R - 4500)
        self.add_hit(ring.subtracted(inner), "skidpad", p)
        ang = self.page.skid_angle
        cx, cy = R * math.cos(ang), R * math.sin(ang)
        yaw = -(math.degrees(ang) + 180 + s.slip_rear * 0.6)
        zoom = 3.0                                             # the car is drawn three times its size
        delta = math.degrees(math.atan(d.body.wheelbase / R)) + s.slip_front - s.slip_rear
        car = T(cy, cx, 0) @ R_("z", yaw) @ S(zoom, zoom, zoom) @ T(-d.body.length / 2, 0, 0)
        ns, sk = K.car_nodes(d, self.page.skid_angle * 30, steer=(-delta, -delta), body=R_("x", s.roll), bd=self.body(d))
        for n in ns:
            n.m = car @ n.m
            n.pid = "cog"
        self.ortho(p, ns, studio(car=sk, light=(-0.35, -0.45, 0.95)), *PLAN, radius=d.body.length * zoom, focus=(cy, cx, 0.0))
        # lateral g arrow towards the centre
        p.setPen(pen(THEME.c("ok"), 700))
        k = 0.35
        p.drawLine(QPointF(cx, cy), QPointF(cx * (1 - k * s.lateral_g / 1.5), cy * (1 - k * s.lateral_g / 1.5)))

    def paint_overlay(self, p: QPainter) -> None:
        s = self.ctx.analysis.skidpad
        self.label(p, QPointF(20, 28), f"{t('v.skidpad')} · R {s.radius:.0f} m", THEME.c("accent"), 14, bold=True)
        rows = [("v", f"{s.speed * 3.6:5.1f} km/h"), ("a_y", f"{s.lateral_g:.3f} g"), ("t / lap", f"{s.lap_time:5.2f} s"),
                ("roll", f"{s.roll:4.1f}°"), ("α F / R", f"{s.slip_front:4.1f}° / {s.slip_rear:4.1f}°"),
                (t("r.balance"), t("r." + self.ctx.analysis.report.cornering.balance))]
        if self.ctx.compare_analysis is not None:
            cs = self.ctx.compare_analysis.skidpad
            rows.append((self.ctx.compare_name[:14], f"{cs.lateral_g:.3f} g · {cs.lap_time:.2f} s"))
        self.hud(p, self.width() - 230, 16, rows, title=t("g.values").upper(), width=214)


class LapView(Canvas):
    """A four-corner circuit coloured by speed, with the car (and the comparison car) going round."""

    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-200, -200, 1000, 600))
        self.page = page

    def prepare(self) -> None:
        L = self.ctx.analysis.lap
        if L.x:
            self.scene = QRectF(min(L.x) - 80, -max(L.y) - 80, (max(L.x) - min(L.x)) * 1.28 + 160, max(L.y) - min(L.y) + 160)

    def paint_scene(self, p: QPainter) -> None:
        L = self.ctx.analysis.lap
        if not L.x:
            return
        vmin, vmax = L.v_min, L.v_max
        p.setPen(pen(THEME.c("panel2"), 26))
        path = QPainterPath()
        path.moveTo(L.x[0], -L.y[0])
        for x, y in zip(L.x, L.y):
            path.lineTo(x, -y)
        path.closeSubpath()
        p.drawPath(path)
        from ..widgets import stroker_path
        self.add_hit(stroker_path(path, 30), "lap", p)
        for i in range(len(L.x)):
            j = (i + 1) % len(L.x)
            u = (L.v[i] - vmin) / max(vmax - vmin, 1e-6)
            p.setPen(pen(heat_color(0.15 + 0.85 * u), 8))
            p.drawLine(QPointF(L.x[i], -L.y[i]), QPointF(L.x[j], -L.y[j]))
        p.setPen(pen(THEME.c("text"), 3))
        p.drawLine(QPointF(L.x[0], -L.y[0] - 20), QPointF(L.x[0], -L.y[0] + 20))

        def marker(lap, tt, col) -> None:
            i = min(bisect.bisect_left(lap.t, tt % lap.lap_time), len(lap.x) - 1)
            p.setPen(cpen(THEME.c("canvas"), 2))
            p.setBrush(col)
            p.drawEllipse(QPointF(lap.x[i], -lap.y[i]), 11, 11)

        if self.ctx.compare_analysis is not None:
            marker(self.ctx.compare_analysis.lap, self.page.lt, THEME.c("faint"))
        marker(L, self.page.lt, THEME.c("accent"))

    def paint_overlay(self, p: QPainter) -> None:
        L = self.ctx.analysis.lap
        if not L.x:
            return
        i = min(bisect.bisect_left(L.t, self.page.lt % L.lap_time), len(L.x) - 1)
        self.label(p, QPointF(20, 28), f"{t('v.lap')} · {L.length:,.0f} m".replace(",", " "), THEME.c("accent"), 14, bold=True)
        rows = [("t", f"{self.page.lt % L.lap_time:6.2f} s"), ("v", f"{L.v[i] * 3.6:5.1f} km/h"), (t("r.gear"), f"{L.gear[i]}"),
                ("lap", f"{L.lap_time:6.2f} s"), ("v max", f"{L.v_max * 3.6:5.1f} km/h"), ("v min", f"{L.v_min * 3.6:5.1f} km/h")]
        if self.ctx.compare_analysis is not None:
            cl = self.ctx.compare_analysis.lap
            rows.append((self.ctx.compare_name[:12], f"{cl.lap_time:6.2f} s ({cl.lap_time - L.lap_time:+.2f})"))
        self.hud(p, self.width() - 230, 16, rows, title=t("g.values").upper(), width=214)


class PerformancePage(Page):
    key = "performance"
    view_keys = ["v.track", "v.braking", "v.skidpad", "v.lap"]
    chart_keys = ["c.speedtime", "c.rpmtime", "c.brakerun", "c.laptime", "c.results", "c.compare"]

    def default_demo(self) -> dict[str, Any]:
        return {}

    def spec(self) -> list[P]:
        return [
            P("group", label="pg.gearbox"),
            P("enum", "transmission.kind", options=["manual", "dct", "automatic"], part="dct"),
            P("float", "transmission.launch_rpm", 1000, 8000, 50, "rpm", 0, part="launch"),
            P("float", "transmission.shift_rpm", 2500, 12000, 50, "rpm", 0, part="gearchart"),
            P("float", "transmission.shift_time", 0.02, 1.0, 0.01, "s", 2, part="synchro"),
            P("float", "transmission.final_drive", 2.0, 6.0, 0.01, "", 2, part="ring_gear"),
            P("group", label="pg.drive"),
            P("enum", "driveline.drive", options=["fwd", "rwd", "awd"], part="transfer"),
            P("enum", "tyres.compound", options=["eco", "street", "sport", "semi_slick", "winter"], part="tread"),
            P("group", label="pg.mass"),
            P("float", "body.curb_mass", 600, 3500, 5, "kg", 0, part="car"),
            P("float", "body.cog_height", 300, 900, 5, "mm", 0, part="cog"),
            P("float", "aero.cd", 0.18, 0.60, 0.005, "", 3, part="drag"),
            P("float", "aero.cl_rear", -0.8, 0.4, 0.01, "", 2, part="downforce"),
            P("float", "brakes.bias_front", 0.5, 0.9, 0.005, "%", 1, part="bias", scale=100),
        ]

    def build(self) -> None:
        self.t = 0.0
        self.bt = 0.0
        self.lt = 0.0
        self.skid_angle = 0.0
        self._ts: list[float] = []
        self._cts: list[float] = []
        self.panel = TrackPanel(self.ctx, self)
        self.brk = BrakingView(self.ctx, self)
        self.skid = SkidpadView(self.ctx, self)
        self.lapv = LapView(self.ctx, self)
        self.views = [self.panel, self.brk, self.skid, self.lapv]
        self.c_v = Chart(self.ctx, "track")
        self.c_rpm = Chart(self.ctx, "tacho")
        self.c_brk = Chart(self.ctx, "abs")
        self.c_lap = Chart(self.ctx, "lap")
        self.table = QTableWidget()
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.c_cmp = Chart(self.ctx, "curve")
        self.charts = [self.c_v, self.c_rpm, self.c_brk, self.c_lap, self.table, self.c_cmp]
        self.ctx.compareChanged.connect(self.on_analysis)

    # ------------------------------------------------------------- frames
    def frames(self):
        return self.ctx.analysis.report.run.frames

    def frame(self):
        fr = self.frames()
        if not fr:
            return None
        i = min(bisect.bisect_left(self._ts, self.t), len(fr) - 1)
        return fr[i]

    def compare_frame(self):
        if self.ctx.compare_analysis is None:
            return None
        fr = self.ctx.compare_analysis.report.run.frames
        if not fr:
            return None
        i = min(bisect.bisect_left(self._cts, self.t), len(fr) - 1)
        return fr[i]

    def brake_frame(self):
        fr = self.ctx.analysis.braking
        i = min(bisect.bisect_left([f.t for f in fr], self.bt), len(fr) - 1)
        return fr[i]

    def _end(self) -> float:
        r = self.ctx.analysis.report.run
        return max(r.quarter_time + 3.0, min(r.km_time or 40.0, 40.0))

    def _brake_end(self) -> float:
        fr = self.ctx.analysis.braking
        return (fr[-1].t if fr else 3.0) + 1.0

    # ------------------------------------------------------------- playback
    def tick(self, dt: float) -> None:
        v = self.view_stack.currentIndex()
        if v == 0:
            self.t += dt * 2.0
            if self.t > self._end():
                self.t = 0.0
        elif v == 1:
            self.bt += dt * 1.0
            if self.bt > self._brake_end():
                self.bt = 0.0
        elif v == 2:
            s = self.ctx.analysis.skidpad
            self.skid_angle += dt * 2.0 * s.speed / s.radius
        else:
            self.lt += dt * 4.0
        self._sync()

    def step(self, n: int) -> None:
        v = self.view_stack.currentIndex()
        if v == 0:
            self.t = max(0.0, self.t + n * 0.05)
        elif v == 1:
            self.bt = max(0.0, self.bt + n * 0.05)
        elif v == 2:
            self.skid_angle += n * 0.05
        else:
            self.lt = max(0.0, self.lt + n * 0.2)
        self._sync()

    def restart(self) -> None:
        self.t = self.bt = self.lt = 0.0
        self._sync()

    def scrub(self, u: float) -> None:
        v = self.view_stack.currentIndex()
        if v == 0:
            self.t = u * self._end()
        elif v == 1:
            self.bt = u * self._brake_end()
        elif v == 2:
            self.skid_angle = u * 2 * math.pi
        else:
            self.lt = u * self.ctx.analysis.lap.lap_time
        self._sync()

    def progress(self) -> tuple[float, str]:
        v = self.view_stack.currentIndex()
        if v == 1:
            f = self.brake_frame()
            return self.bt / self._brake_end(), f"t {self.bt:5.2f} s · {f.v * 3.6:5.1f} km/h · {f.x:5.1f} m"
        if v == 2:
            a = math.degrees(self.skid_angle) % 360
            return a / 360, f"{a:5.1f}°"
        if v == 3:
            L = self.ctx.analysis.lap
            tt = self.lt % max(L.lap_time, 1e-6)
            return tt / max(L.lap_time, 1e-6), f"t {tt:6.2f} / {L.lap_time:6.2f} s"
        f = self.frame()
        vv = f.v * 3.6 if f else 0.0
        return self.t / self._end(), f"t {self.t:5.2f} s · {vv:5.1f} km/h"

    def _sync(self) -> None:
        f = self.frame()
        if f:
            self.panel.speedo.value = f.v * 3.6
            self.panel.tacho.value = f.rpm
            self.panel.tacho.sub = f"{f.gear}"
        self.c_v.cursor_x = self.t
        self.c_rpm.cursor_x = self.t
        self.c_brk.cursor_x = self.brake_frame().x
        L = self.ctx.analysis.lap
        if L.lap_time > 0:
            tt = self.lt % L.lap_time
            i = min(bisect.bisect_left(L.t, tt), len(L.s) - 1)
            self.c_lap.cursor_x = L.s[i]
        self.refresh_views()
        self.panel.update()

    # ------------------------------------------------------------- charts and table
    def on_analysis(self) -> None:
        a = self.ctx.analysis
        ca = self.ctx.compare_analysis
        cname = self.ctx.compare_name
        fr = self.frames()
        self._ts = [f.t for f in fr]
        self._cts = [f.t for f in ca.report.run.frames] if ca else []
        r = a.report
        run = r.run
        e = self.ctx.design.engine
        self.panel.tacho.red = e.redline
        self.panel.tacho.vmax = max(7000, (int(e.redline / 1000) + 1) * 1000)
        self.panel.speedo.vmax = max(200, (int(run.top_speed / 40) + 1) * 40)
        end = self._end()
        c = self.c_v
        c.clear()
        c.title = t("c.speedtime")
        c.xlabel, c.ylabel = t("ax.s"), t("ax.kmh")
        c.xrange = (0, end)
        c.series = [Series(self.ctx.design.name, [f.t for f in fr], [f.v * 3.6 for f in fr], "accent", width=2.2)]
        if ca:
            cf = ca.report.run.frames
            c.series.append(Series(cname, [f.t for f in cf], [f.v * 3.6 for f in cf], "dim", width=1.6, dash=True))
        c.marks = [(run.t_0_100, "100"), (run.quarter_time, "402 m")]
        if run.t_0_200:
            c.marks.append((run.t_0_200, "200"))
        c = self.c_rpm
        c.clear()
        c.title = t("c.rpmtime")
        c.xlabel, c.ylabel, c.y2label = t("ax.s"), "rpm", t("r.gear")
        c.xrange = (0, end)
        c.series = [Series("rpm", [f.t for f in fr], [f.rpm for f in fr], "accent2", width=1.8),
                    Series(t("r.gear"), [f.t for f in fr], [f.gear for f in fr], "warn", axis=1, width=1.4, step=True)]
        if self.ctx.design.induction.kind == "turbo":
            c.series.append(Series("boost %", [f.t for f in fr], [f.boost * 100 for f in fr], "ok", width=1.2, dash=True))
        c.y2range = (0, len(self.ctx.design.transmission.gears) + 1)
        c = self.c_brk
        c.clear()
        c.title = t("c.brakerun")
        c.xlabel, c.ylabel = t("ax.m"), t("ax.kmh")
        c.series = [Series(self.ctx.design.name, [f.x for f in a.braking], [f.v * 3.6 for f in a.braking], "accent", width=2.2)]
        if ca:
            c.series.append(Series(cname, [f.x for f in ca.braking], [f.v * 3.6 for f in ca.braking], "dim", width=1.6,
                                   dash=True))
        c.marks = [(a.braking[-1].x, f"{a.braking[-1].x:.1f} m")]
        c = self.c_lap
        c.clear()
        c.title = t("c.laptime") + f" · {a.lap.lap_time:.2f} s"
        c.xlabel, c.ylabel = t("ax.m"), t("ax.kmh")
        c.series = [Series(self.ctx.design.name, a.lap.s, [v * 3.6 for v in a.lap.v], "accent", width=2.0)]
        if ca:
            c.series.append(Series(cname, ca.lap.s, [v * 3.6 for v in ca.lap.v], "dim", width=1.4, dash=True))
        c = self.c_cmp
        c.clear()
        c.title = t("c.compare") + (f" · {self.ctx.design.name} / {cname}" if ca else "")
        pu = self.ctx.power(1)[1]
        c.xlabel, c.ylabel, c.y2label = t("ax.rpm"), "Nm", pu
        cv = a.curve
        c.series = [Series(t("st.torque"), [p.rpm for p in cv], [p.torque for p in cv], "accent", width=2.2),
                    Series(t("st.power"), [p.rpm for p in cv], [self.ctx.power(p.power)[0] for p in cv], "accent2", axis=1,
                           width=2.2)]
        if ca:
            c.series += [Series(cname + " Nm", [p.rpm for p in ca.curve], [p.torque for p in ca.curve], "accent", width=1.3,
                                dash=True),
                         Series(cname + " " + pu, [p.rpm for p in ca.curve], [self.ctx.power(p.power)[0] for p in ca.curve],
                                "accent2", axis=1, width=1.3, dash=True)]
        self._fill_table()
        self._sync()

    def _rows(self, a) -> list[tuple[str, float, str, bool]]:
        """(label, value, formatted, lower_is_better)"""
        r = a.report
        run = r.run
        pw = self.ctx.power(r.engine.peak_power_kw)
        return [
            (t("st.power"), pw[0], f"{pw[0]:.0f} {pw[1]}", False),
            (t("st.torque"), r.engine.peak_torque, f"{r.engine.peak_torque:.0f} Nm", False),
            (t("st.mass"), r.mass, f"{r.mass:,.0f} kg".replace(",", " "), True),
            (t("r.0_60"), run.t_0_60, f"{run.t_0_60:.2f} s", True),
            (t("r.0_100"), run.t_0_100, f"{run.t_0_100:.2f} s", True),
            (t("r.0_200"), run.t_0_200 or 99, f"{run.t_0_200:.2f} s" if run.t_0_200 else "—", True),
            (t("r.80_120"), run.t_80_120 or 99, f"{run.t_80_120:.2f} s" if run.t_80_120 else "—", True),
            (t("r.quarter"), run.quarter_time, f"{run.quarter_time:.2f} s @ {run.quarter_speed:.0f} km/h", True),
            (t("r.km"), run.km_time or 99, f"{run.km_time:.2f} s" if run.km_time else "—", True),
            (t("r.vmax"), run.top_speed, f"{run.top_speed:.0f} km/h ({run.top_speed_gear}.)", False),
            (t("r.stop"), a.braking[-1].x, f"{a.braking[-1].x:.1f} m", True),
            (t("r.skid"), a.skidpad.lateral_g, f"{a.skidpad.lateral_g:.2f} g · {a.skidpad.lap_time:.2f} s", False),
            (t("v.lap"), a.lap.lap_time, f"{a.lap.lap_time:.2f} s", True),
            (t("r.roll"), r.cornering.roll_deg, f"{r.cornering.roll_deg:.1f}°", True),
            (t("r.balance"), 0, t("r." + r.cornering.balance), True),
            (t("r.cruise90"), r.cruise_90.l_per_100, f"{r.cruise_90.l_per_100:.1f} L/100 km", True),
            (t("r.cruise120"), r.cruise_120.l_per_100, f"{r.cruise_120.l_per_100:.1f} L/100 km", True),
        ]

    def _fill_table(self) -> None:
        a = self.ctx.analysis
        ca = self.ctx.compare_analysis
        rows = self._rows(a)
        crow = self._rows(ca) if ca else None
        cols = 4 if ca else 2
        self.table.clear()
        self.table.setColumnCount(cols)
        heads = ["", self.ctx.design.name] + ([self.ctx.compare_name, "Δ"] if ca else [])
        self.table.setHorizontalHeaderLabels(heads)
        self.table.horizontalHeader().setVisible(True)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for k in range(1, cols):
            self.table.horizontalHeader().setSectionResizeMode(k, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setRowCount(len(rows))
        for i, (lab, val, txt, low) in enumerate(rows):
            self.table.setItem(i, 0, QTableWidgetItem(lab))
            it = QTableWidgetItem(txt)
            it.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.table.setItem(i, 1, it)
            if crow:
                _, cval, ctxt, _ = crow[i]
                it2 = QTableWidgetItem(ctxt)
                it2.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(i, 2, it2)
                diff = val - cval
                if val in (0, 99) or cval in (0, 99):
                    d_txt = ""
                else:
                    d_txt = f"{diff:+.2f}"
                di = QTableWidgetItem(d_txt)
                di.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                if d_txt:
                    better = (diff < 0) if low else (diff > 0)
                    di.setForeground(QColor(THEME.p.ok if better else THEME.p.bad))
                self.table.setItem(i, 3, di)

    def live_values(self, pid: str) -> list[tuple[str, str]]:
        a = self.ctx.analysis
        run = a.report.run
        if pid == "lap":
            return [("lap", f"{a.lap.lap_time:.2f} s"), ("v max", f"{a.lap.v_max * 3.6:.0f} km/h"),
                    ("v min", f"{a.lap.v_min * 3.6:.0f} km/h"), ("m", f"{a.lap.length:.0f}")]
        if pid == "skidpad":
            s = a.skidpad
            return [("a_y", f"{s.lateral_g:.2f} g"), ("v", f"{s.speed * 3.6:.1f} km/h"), ("t", f"{s.lap_time:.2f} s")]
        return [(t("r.0_100"), f"{run.t_0_100:.2f} s"), (t("r.quarter"), f"{run.quarter_time:.2f} s"),
                (t("r.vmax"), f"{run.top_speed:.0f} km/h")]
