from __future__ import annotations

import math
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainter, QPainterPath

from ...core import chassis as C
from ..i18n import t
from ..page import Page
from ..theme import THEME
from ..widgets import Canvas, Chart, P, Series, cpen, pen, stroker_path


class SteeringPlan(Canvas):
    """Plan view: front wheels steered with Ackermann, their axes meeting the rear axle line."""

    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-3000, -1200, 9000, 6000))
        self.page = page

    def prepare(self) -> None:
        b = self.ctx.design.body
        self.scene = QRectF(-b.track_front * 1.6, -900, b.track_front * 3.2 + 3000, b.wheelbase + 1900)

    def paint_scene(self, p: QPainter) -> None:
        d = self.ctx.design
        b = d.body
        sw = self.page.wheel
        geo = C.steering_geometry(d, sw)
        sign = 1 if sw >= 0 else -1
        tf = C.safe_tyre(d.tyres.front)
        R = tf.diameter / 2
        W = tf.width
        hf = b.track_front / 2
        hr = b.track_rear / 2
        L = b.wheelbase
        # body outline
        body = QPainterPath()
        body.addRoundedRect(QRectF(-b.width / 2, -b.front_overhang + 0, b.width, b.length), 240, 240)
        p.setPen(cpen(THEME.c("faint"), 1))
        p.setBrush(THEME.c("panel2", 90))
        p.drawPath(body)
        # rear axle
        p.setPen(pen(THEME.c("metal_dark"), 30))
        p.drawLine(QPointF(-hr, L), QPointF(hr, L))
        for side in (-1, 1):
            rw = QPainterPath()
            rw.addRoundedRect(QRectF(side * hr - W / 2, L - R, W, 2 * R), 30, 30)
            p.setPen(cpen(THEME.c("line"), 1))
            p.setBrush(THEME.c("rubber"))
            p.drawPath(rw)
        # front wheels: inner (turning side) gets the larger angle
        inner_x = sign * hf
        outer_x = -sign * hf
        angles = {inner_x: geo.max_wheel_angle * sign, outer_x: geo.outer_angle * sign}
        if abs(sw) < 0.5:
            angles = {inner_x: 0.0, outer_x: 0.0}
        for x, a in angles.items():
            p.save()
            p.translate(x, 0)
            p.rotate(a)
            w = QPainterPath()
            w.addRoundedRect(QRectF(-W / 2, -R, W, 2 * R), 30, 30)
            p.setPen(cpen(THEME.c("line"), 1))
            p.setBrush(THEME.c("accent"))
            p.drawPath(w)
            self.add_hit(w, "ackermann", p)
            # steering arm
            arm = QPainterPath()
            arm.moveTo(0, 0)
            ax = -x / abs(x) * 160
            arm.lineTo(ax, 170)
            p.setPen(pen(THEME.c("metal"), 20))
            p.drawPath(arm)
            p.restore()
            # axis line towards the turn centre
            if abs(a) > 0.5:
                ar = math.radians(a)
                dirx, diry = math.cos(ar), math.sin(ar)
                end = QPointF(x + dirx * 9000 * sign, 0 + diry * 9000 * sign)
                p.setPen(cpen(THEME.c("accent", 150), 1, Qt.PenStyle.DashLine))
                p.drawLine(QPointF(x, 0), end)
        # rack + tie rods
        rack_shift = geo.rack_travel * sign * 3
        rack = QPainterPath()
        rack.addRect(QRectF(-hf * 0.55 + rack_shift, 200, hf * 1.1, 46))
        p.setPen(cpen(THEME.c("line"), 1))
        p.setBrush(THEME.c("metal"))
        p.drawPath(rack)
        self.add_hit(rack, "rack", p)
        p.save()
        p.setClipPath(rack)
        p.setPen(cpen(THEME.c("metal_dark"), 1))
        for k in range(-40, 40):
            xx = k * 18 + rack_shift
            p.drawLine(QPointF(xx, 200), QPointF(xx, 246))
        p.restore()
        for side in (-1, 1):
            tr = QPainterPath()
            tr.moveTo(side * hf * 0.55 + rack_shift, 223)
            tr.lineTo(side * (hf - 150), 175)
            p.setPen(pen(THEME.c("warn"), 14))
            p.drawPath(tr)
            self.add_hit(stroker_path(tr, 30), "tie_rod", p)
        # pinion + column
        col = QPainterPath()
        col.addEllipse(QPointF(-hf * 0.25, 223), 50, 50)
        p.setBrush(THEME.c("metal_dark"))
        p.setPen(cpen(THEME.c("line"), 1))
        p.drawPath(col)
        self.add_hit(col, "rack", p)
        # turning circle
        if abs(sw) > 0.5:
            ri = L / math.tan(math.radians(max(geo.max_wheel_angle, 0.1)))
            centre = QPointF(inner_x + sign * ri, L)
            p.setPen(cpen(THEME.c("accent2", 140), 1.2, Qt.PenStyle.DashLine))
            p.setBrush(Qt.BrushStyle.NoBrush)
            r_out = math.hypot(centre.x() - outer_x, centre.y())
            r_in = math.hypot(centre.x() - inner_x, centre.y())
            p.drawEllipse(centre, r_out, r_out)
            p.drawEllipse(centre, r_in, r_in)
            p.setBrush(THEME.c("accent2"))
            p.drawEllipse(centre, 40, 40)
            circ = QPainterPath()
            circ.addEllipse(centre, r_out, r_out)
            self.add_hit(stroker_path(circ, 60), "turning_circle", p)
            p.setPen(cpen(THEME.c("faint"), 1, Qt.PenStyle.DotLine))
            p.drawLine(QPointF(-hr - 500, L), QPointF(centre.x() + 600 * sign, L))
        # steering wheel (top-left inset)
        swc = QPointF(-hf * 1.25, 900)
        swp = QPainterPath()
        swp.addEllipse(swc, 260, 260)
        inner = QPainterPath()
        inner.addEllipse(swc, 210, 210)
        p.setBrush(THEME.c("rubber"))
        p.setPen(cpen(THEME.c("line"), 1))
        p.drawPath(swp.subtracted(inner))
        p.save()
        p.translate(swc)
        p.rotate(sw)
        p.setPen(pen(THEME.c("metal"), 26))
        p.drawLine(QPointF(-210, 0), QPointF(210, 0))
        p.drawLine(QPointF(0, 0), QPointF(0, 210))
        p.setPen(pen(THEME.c("accent"), 18))
        p.drawLine(QPointF(0, -260), QPointF(0, -210))
        p.restore()
        self.add_hit(swp, "steering_wheel", p)
        self._swc = swc

    def paint_overlay(self, p: QPainter) -> None:
        d = self.ctx.design
        geo = C.steering_geometry(d, self.page.wheel)
        rows = [(t("d.wheel"), f"{self.page.wheel:+.0f}°"), ("δ inner", f"{geo.max_wheel_angle:.1f}°"),
                ("δ outer", f"{geo.outer_angle:.1f}°"), ("δ outer ideal", f"{geo.ideal_outer:.1f}°"),
                (t("p.ackermann"), f"{d.steering.ackermann * 100:.0f} %"),
                ("rack", f"{geo.rack_travel:.0f} mm"),
                ("Ø " + t("knowledge" if False else "p.lock_to_lock"), f"{C.steering_geometry(d).turning_circle:.1f} m")]
        self.hud(p, self.width() - 214, 16, rows, title=t("g.values").upper(), width=198)


class SteeringPage(Page):
    key = "steering"
    view_keys = []
    chart_keys = ["c.ackermann"]

    def default_demo(self) -> dict[str, Any]:
        return {"auto": True, "wheel": 200.0}

    def spec(self) -> list[P]:
        return [
            P("group", label="pg.demo"),
            P("float", "demo.wheel", -540, 540, 1, "°", 0, label="d.wheel", part="steering_wheel"),
            P("bool", "demo.auto", label="a.play"),
            P("group", label="pg.steering"),
            P("float", "steering.ratio", 8, 22, 0.1, ":1", 1, part="steering_wheel"),
            P("float", "steering.lock_to_lock", 1.2, 4.5, 0.05, "", 2, part="rack"),
            P("float", "steering.ackermann", 0.0, 1.2, 0.01, "%", 0, part="ackermann", scale=100),
            P("enum", "steering.assist", options=["none", "hydraulic", "electric"], part="rack"),
            P("float", "body.wheelbase", 2000, 3600, 5, "mm", 0, part="turning_circle"),
            P("float", "body.track_front", 1200, 1800, 5, "mm", 0, part="ackermann"),
            P("float", "suspension.toe_front", -0.5, 0.5, 0.01, "°", 2, part="tie_rod"),
        ]

    def build(self) -> None:
        self.time = 0.0
        self.wheel = 0.0
        self.plan = SteeringPlan(self.ctx, self)
        self.views = [self.plan]
        self.c_ack = Chart(self.ctx, "ackermann")
        self.charts = [self.c_ack]

    def tick(self, dt: float) -> None:
        self.time += dt
        max_sw = self.ctx.design.steering.lock_to_lock * 180
        if self.demo.get("auto", True):
            self.wheel = max_sw * math.sin(self.time * 0.5)
        else:
            self.wheel = max(-max_sw, min(max_sw, float(self.demo["wheel"])))
        self.c_ack.cursor_x = abs(self.wheel) / self.ctx.design.steering.ratio
        self.refresh_views()

    def scrub(self, u: float) -> None:
        self.demo["auto"] = False
        max_sw = self.ctx.design.steering.lock_to_lock * 180
        self.demo["wheel"] = (u * 2 - 1) * max_sw
        self.inspector.refresh()

    def progress(self) -> tuple[float, str]:
        max_sw = self.ctx.design.steering.lock_to_lock * 180
        return (self.wheel / max_sw + 1) / 2, f"{t('d.wheel')} {self.wheel:+.0f}°"

    def on_design(self) -> None:
        self.on_analysis()

    def on_analysis(self) -> None:
        d = self.ctx.design
        c = self.c_ack
        c.clear()
        c.title = t("c.ackermann")
        c.xlabel, c.ylabel = "δ inner °", "δ outer °"
        xs, ys, ideal = [], [], []
        max_sw = d.steering.lock_to_lock * 180
        for k in range(1, 61):
            sw = max_sw * k / 60
            g = C.steering_geometry(d, sw)
            xs.append(g.max_wheel_angle)
            ys.append(g.outer_angle)
            ideal.append(g.ideal_outer)
        c.series = [Series("100 %", xs, ideal, "ok", width=1.6, dash=True), Series("design", xs, ys, "accent", width=2.2),
                    Series("0 %", xs, xs, "dim", width=1.0, dash=True)]
        self.refresh_views()
