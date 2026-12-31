from __future__ import annotations

import math
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QMouseEvent, QPainter, QPainterPath

from ...core import chassis as C
from ..i18n import t
from ..page import Page
from ..theme import THEME
from ..gfx import car as K
from ..views.car_draw import car_side, cog_point, dim_line, draw_cog, outline, wheel_centres
from ..views.car_view import Car3D
from ..views.scene3d import RenderCanvas, studio
from ..widgets import Chart, P, Series, cpen, heat_color, mix, pen


PAINTS = ["orange", "red", "yellow", "green", "blue", "white", "silver", "graphite"]


def top_at(design, x: float) -> float:
    """Height (mm) of the body outline at distance x from the front bumper, rounded like the sheet metal."""
    w = 130.0
    n = design.body.length
    return sum(k * _top(design, min(max(x + q * w, 0.0), n) if 0 <= x <= n else x) for q, k in ((-2, 0.1), (-1, 0.2), (0, 0.4), (1, 0.2), (2, 0.1)))


def _top(design, x: float) -> float:
    b = design.body
    u = x / b.length
    pts = sorted(design.body.profile, key=lambda q: q[0])
    if u <= pts[0][0]:
        return pts[0][1] * b.height
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        if x0 <= u <= x1:
            w = 0 if x1 == x0 else (u - x0) / (x1 - x0)
            return (z0 + (z1 - z0) * w) * b.height
    return 0.0 if u > 1.0 else pts[-1][1] * b.height


class ProfileEditor(RenderCanvas):
    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-1500, -2600, 8000, 3000))
        self.page = page
        self.drag_i: int | None = None
        self.flow_t = 0.0

    def prepare(self) -> None:
        b = self.ctx.design.body
        self.scene = QRectF(-900, -b.height - 720, b.length + 2300, b.height + 1080)

    def _stream(self, k: int, n: int) -> list[QPointF]:
        d = self.ctx.design
        b = d.body
        base = (k + 1) * (b.height * 1.25) / n
        pts = []
        lag = 0.0
        x = -1200.0
        while x <= b.length + 1200:
            top = top_at(d, x) if 0 <= x <= b.length else 0.0
            target = max(base, top + base * 0.35 + 20) if base < b.height * 1.15 else base + top * 0.25
            if x < 0:
                # air lifts before the nose
                s = math.exp(x / 500.0)
                target = base + (max(base, top_at(d, 0) + base * 0.35 + 20) - base) * s
            if x > b.length:
                # wake: the flow comes back down slowly (separated region)
                lag = lag + (base - lag) * 0.045
                target = lag
            else:
                lag = target
            pts.append(QPointF(x, -target))
            x += 50
        return pts

    def paint_scene(self, p: QPainter) -> None:
        d = self.ctx.design
        b = d.body
        n = 9
        # streamlines
        for k in range(n):
            pts = self._stream(k, n)
            path = QPainterPath()
            path.moveTo(pts[0])
            for q in pts[1:]:
                path.lineTo(q)
            p.setPen(cpen(THEME.c("accent2", 90), 1))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(path)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(THEME.c("accent2", 200))
            for j in range(6):
                u = (self.flow_t * 0.12 + j / 6 + k * 0.071) % 1.0
                q = path.pointAtPercent(u)
                p.drawEllipse(q, 14, 14)
            if k == 0:
                from ..widgets import stroker_path
                self.add_hit(stroker_path(path, 60), "stream", p)
        # wake
        wake = QPainterPath()
        wake.addEllipse(QRectF(b.length - 100, -b.height * 0.72, 900, b.height * 0.66))
        p.setBrush(THEME.c("bad", 26))
        p.setPen(cpen(THEME.c("bad", 70), 1, Qt.PenStyle.DotLine))
        p.drawPath(wake)
        self.add_hit(wake, "drag", p)
        car_side(self, p, d, self.flow_t * 0.6)
        if self.drag_i is not None:
            p.setPen(cpen(THEME.c("accent"), 2))
            p.setBrush(THEME.c("accent", 30))
            p.drawPath(outline(d))
        # pressure tint along the outline: slope facing the flow = high pressure
        pts = sorted(b.profile, key=lambda q: q[0])
        for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
            a = QPointF(x0 * b.length, -z0 * b.height)
            c = QPointF(x1 * b.length, -z1 * b.height)
            slope = (z1 - z0) * b.height / max((x1 - x0) * b.length, 1)
            cp = max(-1.0, min(1.0, slope * 1.6))
            col = heat_color(0.5 + cp * 0.5) if cp > 0 else mix(THEME.c("air"), THEME.c("accent2"), -cp)
            col.setAlpha(215)
            n_ = QPointF(-(c.y() - a.y()), c.x() - a.x())
            ln = math.hypot(n_.x(), n_.y()) or 1.0
            off = QPointF(n_.x() / ln * -46, n_.y() / ln * -46)
            p.setPen(pen(col, 22))
            p.drawLine(a + off, c + off)
        # control points
        self.handles = []
        for i, (x, z) in enumerate(pts):
            c = QPointF(x * b.length, -z * b.height)
            self.handles.append(c)
            p.setPen(cpen(THEME.c("text"), 1.4))
            p.setBrush(THEME.c("accent") if i == self.drag_i else THEME.c("canvas"))
            r = 9 / max(self.scale(), 1e-6)
            p.drawRect(QRectF(c.x() - r, c.y() - r, 2 * r, 2 * r))
        cg = cog_point(d)
        self.add_hit(draw_cog(p, cg, 40), "cog", p)
        # downforce / lift arrows at 200 km/h
        a = C.aero_forces(d, 200 / 3.6)
        fc, rc, rf, rr = wheel_centres(d)
        for c, f in ((fc, a.lift_front), (rc, a.lift_rear)):
            ln = max(-900, min(900, f * 0.9))
            col = THEME.c("ok") if f < 0 else THEME.c("bad")
            p.setPen(pen(col, 18))
            top = QPointF(c.x(), -b.height - 120)
            p.drawLine(top, QPointF(c.x(), top.y() - ln))
        drag_len = min(1600, a.drag * 1.0)
        p.setPen(pen(THEME.c("bad"), 18))
        p.drawLine(QPointF(b.length + 150, -b.height * 0.45), QPointF(b.length + 150 + drag_len, -b.height * 0.45))

    def paint_overlay(self, p: QPainter) -> None:
        d = self.ctx.design
        b = d.body
        dim_line(p, self, QPointF(0, 0), QPointF(b.length, 0), f"{b.length:.0f}", off=40)
        dim_line(p, self, QPointF(0, 0), QPointF(0, -b.height), f"{b.height:.0f}", off=-60, vertical=True)
        a = C.aero_forces(d, 200 / 3.6)
        rows = [("Cd", f"{C.drag_coefficient(d):.3f}"), ("A", f"{C.frontal_area(d):.2f} m²"),
                ("Cd·A", f"{C.drag_coefficient(d) * C.frontal_area(d):.3f} m²"),
                ("F_drag @200", f"{a.drag:.0f} N"), ("P_drag @200", f"{a.power / 1000:.1f} kW"),
                ("L_front @200", f"{a.lift_front:+.0f} N"), ("L_rear @200", f"{a.lift_rear:+.0f} N")]
        self.hud(p, self.width() - 214, 16, rows, title=t("pg.aero").upper(), width=198)
        self.label(p, QPointF(20, 28), t("mod.body"), THEME.c("accent"), 14, bold=True)
        self.label(p, QPointF(20, 52), "⇲ " + ("Noktaları sürükleyerek profili değiştirin" if t("ax.rpm") == "devir/dk"
                                               else "Drag the points to reshape the profile"), THEME.c("dim"), 9)

    # --------------------------------------------------------------- dragging the outline
    def mousePressEvent(self, ev: QMouseEvent) -> None:
        pos = ev.position()
        for i, h in enumerate(getattr(self, "handles", [])):
            q = self.map(h.x(), h.y())
            if abs(q.x() - pos.x()) < 10 and abs(q.y() - pos.y()) < 10:
                self.drag_i = i
                self._moved = True
                return
        super().mousePressEvent(ev)

    def mouseMoveEvent(self, ev: QMouseEvent) -> None:
        if self.drag_i is not None:
            inv, _ = self.xf.inverted()
            s = inv.map(ev.position())
            d = self.ctx.design
            pts = sorted(d.body.profile, key=lambda q: q[0])
            i = self.drag_i
            lo = pts[i - 1][0] + 0.005 if i > 0 else 0.0
            hi = pts[i + 1][0] - 0.005 if i < len(pts) - 1 else 1.0
            x = min(max(s.x() / d.body.length, lo), hi)
            if i == 0:
                x = 0.0
            if i == len(pts) - 1:
                x = 1.0
            z = min(max(-s.y() / d.body.height, 0.12), 1.0)
            pts[i] = [round(x, 4), round(z, 4)]
            d.body.profile = pts
            self.ctx.touch()
            self.update()
            return
        for i, h in enumerate(getattr(self, "handles", [])):
            q = self.map(h.x(), h.y())
            if abs(q.x() - ev.position().x()) < 10 and abs(q.y() - ev.position().y()) < 10:
                self.setCursor(Qt.CursorShape.SizeAllCursor)
                return
        super().mouseMoveEvent(ev)

    def mouseReleaseEvent(self, ev: QMouseEvent) -> None:
        if self.drag_i is not None:
            self.drag_i = None
            self._drag = None
            self.update()
            return
        super().mouseReleaseEvent(ev)


class FrontView(RenderCanvas):
    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-1300, -1900, 2600, 2100))
        self.page = page

    def prepare(self) -> None:
        b = self.ctx.design.body
        self.scene = QRectF(-b.width * 0.70, -b.height - 160, b.width * 1.40, b.height + 420)

    def paint_scene(self, p: QPainter) -> None:
        d = self.ctx.design
        b = d.body
        hw = b.width / 2
        ns, sk = K.car_nodes(d, 0.4, bd=self.body(d))
        self.ortho(p, ns, studio(car=sk, light=(-0.75, 0.35, 0.80)), (0, -1, 0), (0, 0, 1), b.length * 0.62, focus=(b.length / 2, 0.0, b.height * 0.45))
        p.setBrush(THEME.c("accent2", 16))
        p.setPen(cpen(THEME.c("accent2"), 1, Qt.PenStyle.DashLine))
        p.drawRect(QRectF(-hw, -b.height, b.width, b.height - b.ground_clearance))
        p.setPen(cpen(THEME.c("faint"), 1))
        p.drawLine(QPointF(-hw * 1.35, 0), QPointF(hw * 1.35, 0))
        self.add_hit(draw_cog(p, QPointF(0, -b.cog_height), 36), "cog", p)

    def paint_overlay(self, p: QPainter) -> None:
        d = self.ctx.design
        b = d.body
        dim_line(p, self, QPointF(-b.width / 2, 0), QPointF(b.width / 2, 0), f"{b.width:.0f}", off=30)
        dim_line(p, self, QPointF(-b.track_front / 2, 0), QPointF(b.track_front / 2, 0), f"{t('p.track_front')} {b.track_front:.0f}", off=56)
        self.label(p, QPointF(20, 28), f"A = {C.frontal_area(d):.2f} m²", THEME.c("accent"), 14, bold=True, mono=True)


class BodyPage(Page):
    key = "body"
    view_keys = ["v.profile", "v.front", "v.body3d"]
    chart_keys = ["c.aero"]

    def default_demo(self) -> dict[str, Any]:
        return {"xray": False, "engine": False, "explode": 0.0}

    def spec(self) -> list[P]:
        return [
            P("group", label="pg.dimensions"),
            P("enum", "body.style", options=["sedan", "hatchback", "coupe", "suv", "pickup", "roadster"], part="profile"),
            P("float", "body.length", 3000, 6000, 5, "mm", 0, part="profile"),
            P("float", "body.width", 1500, 2200, 5, "mm", 0, part="drag"),
            P("float", "body.height", 1000, 2000, 5, "mm", 0, part="drag"),
            P("float", "body.wheelbase", 2000, 3600, 5, "mm", 0, part="wheelbase"),
            P("float", "body.front_overhang", 500, 1300, 5, "mm", 0, part="wheelbase"),
            P("float", "body.track_front", 1200, 1800, 5, "mm", 0, part="wheelbase"),
            P("float", "body.track_rear", 1200, 1800, 5, "mm", 0, part="wheelbase"),
            P("float", "body.ground_clearance", 60, 300, 1, "mm", 0, part="cog"),
            P("group", label="pg.mass"),
            P("enum", "body.paint", options=PAINTS, part="profile"),
            P("enum", "body.material", options=["steel", "aluminium", "carbon"], part="car"),
            P("float", "body.curb_mass", 600, 3500, 5, "kg", 0, part="car"),
            P("float", "body.front_weight", 0.35, 0.70, 0.005, "%", 1, part="cog", scale=100),
            P("float", "body.cog_height", 300, 900, 5, "mm", 0, part="cog"),
            P("group", label="pg.aero"),
            P("float", "aero.cd", 0.18, 0.60, 0.005, "", 3, part="drag"),
            P("float", "aero.frontal_area", 0.0, 3.5, 0.01, "m²", 2, part="drag"),
            P("float", "aero.cl_front", -0.6, 0.4, 0.01, "", 2, part="downforce"),
            P("float", "aero.cl_rear", -0.8, 0.4, 0.01, "", 2, part="downforce"),
            P("float", "aero.air_density", 0.9, 1.35, 0.01, "kg/m³", 2, part="drag"),
            P("group", label="pg.wing"),
            P("bool", "aero.wing", part="wing"),
            P("float", "aero.wing_angle", -5, 25, 0.5, "°", 1, part="wing", when=lambda d: d.aero.wing),
            P("float", "aero.wing_area", 0.1, 1.2, 0.01, "m²", 2, part="wing", when=lambda d: d.aero.wing),
        ]

    def build(self) -> None:
        self.editor = ProfileEditor(self.ctx, self)
        self.front = FrontView(self.ctx, self)
        self.car3d = Car3D(self.ctx, self)
        self.views = [self.editor, self.front, self.car3d]
        self.c_aero = Chart(self.ctx, "drag")
        self.charts = [self.c_aero]

    def tick(self, dt: float) -> None:
        self.editor.flow_t += dt * 3
        self.car3d.wheel_a += dt * 0.6
        self.refresh_views()

    def on_design(self) -> None:
        self.on_analysis()

    def on_analysis(self) -> None:
        d = self.ctx.design
        c = self.c_aero
        c.clear()
        c.title = t("c.aero")
        c.xlabel, c.ylabel, c.y2label = t("ax.kmh"), "N", "kW"
        vs = list(range(0, 301, 5))
        f = [C.aero_forces(d, v / 3.6) for v in vs]
        c.series = [Series("drag N", vs, [a.drag for a in f], "bad", width=2.2),
                    Series("lift F N", vs, [a.lift_front for a in f], "accent2", width=1.6),
                    Series("lift R N", vs, [a.lift_rear for a in f], "ok", width=1.6),
                    Series("P kW", vs, [a.power / 1000 for a in f], "warn", axis=1, width=1.4, dash=True)]
        self.refresh_views()

    def live_values(self, pid: str) -> list[tuple[str, str]]:
        d = self.ctx.design
        if pid in ("drag", "downforce", "stream", "wing", "profile"):
            rows = []
            for v in (50, 100, 150, 200):
                a = C.aero_forces(d, v / 3.6)
                rows.append((f"{v} km/h", f"{a.drag:.0f} N · {a.power / 1000:.1f} kW · {a.lift_front + a.lift_rear:+.0f} N"))
            return rows
        return []
