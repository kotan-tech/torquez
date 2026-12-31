from __future__ import annotations

import math
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainter, QPainterPath

from ...core import chassis as C
from ..gfx import car as K
from ..gfx import chassis as CH
from ..gfx import parts as PT
from ..gfx.mesh import R, S, T
from ..i18n import t
from ..page import Page
from ..theme import THEME
from ..views.car_draw import PLAN
from ..views.scene3d import RenderCanvas, studio
from ..widgets import Chart, P, Series, cpen, stroker_path


class SteeringPlan(RenderCanvas):
    """Plan view: front wheels steered with Ackermann, their axes meeting the rear axle line."""

    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-3000, -1200, 9000, 6000))
        self.page = page

    def prepare(self) -> None:
        b = self.ctx.design.body
        self.scene = QRectF(-b.track_front * 1.35, -b.front_overhang - 160, b.track_front * 3.2 + 1500, b.length + 320)

    def paint_scene(self, p: QPainter) -> None:
        d = self.ctx.design
        b = d.body
        sw = self.page.wheel
        geo = C.steering_geometry(d, sw)
        sign = 1 if sw >= 0 else -1
        hf = b.track_front / 2
        hr = b.track_rear / 2
        L = b.wheelbase
        inner_x = sign * hf
        outer_x = -sign * hf
        on = abs(sw) >= 0.5
        angles = {inner_x: geo.max_wheel_angle * sign if on else 0.0, outer_x: geo.outer_angle * sign if on else 0.0}
        # turning circle under the car
        if on:
            ri = L / math.tan(math.radians(max(geo.max_wheel_angle, 0.1)))
            centre = QPointF(inner_x + sign * ri, L)
            p.setPen(cpen(THEME.c("accent2", 150), 1.4, Qt.PenStyle.DashLine))
            p.setBrush(Qt.BrushStyle.NoBrush)
            r_out = math.hypot(centre.x() - outer_x, centre.y())
            r_in = math.hypot(centre.x() - inner_x, centre.y())
            p.drawEllipse(centre, r_out, r_out)
            p.drawEllipse(centre, r_in, r_in)
            circ = QPainterPath()
            circ.addEllipse(centre, r_out, r_out)
            self.add_hit(stroker_path(circ, 60), "turning_circle", p)
            p.setPen(cpen(THEME.c("faint"), 1, Qt.PenStyle.DotLine))
            p.drawLine(QPointF(-hr - 500, L), QPointF(centre.x() + 600 * sign, L))
        # the running gear from above, the body as a glass shell over it
        shift = -geo.rack_travel * sign if on else 0.0
        ns = CH.running_gear(d, 0.0, 0.0, steer=(-angles[hf], -angles[-hf]), sw=sw, rack_shift=shift)
        body, sk = K.body_nodes(d, None, 0.07, bd=self.body(d))
        for n in body:
            n.pick = False
        K.with_text(sk, d)
        # steering wheel, drawn larger beside the car
        ns += PT.swheel_nodes(T(b.front_overhang + 900, -b.width / 2 - 620, 900) @ R("z", 90 - sw) @ S(2.3, 2.3, 2.3))
        self.ortho(p, ns + body, studio(car=sk, light=(-0.35, -0.45, 0.95)), *PLAN, radius=b.length * 0.75, origin=(b.front_overhang, 0.0, 0.0),
                   focus=(b.length / 2, 0.0, 400.0))
        # wheel axes meeting at the turning centre
        if on:
            for x, a in angles.items():
                ar = math.radians(a)
                p.setPen(cpen(THEME.c("accent", 190), 1.2, Qt.PenStyle.DashLine))
                p.drawLine(QPointF(x, 0), QPointF(x + math.cos(ar) * 9000 * sign, math.sin(ar) * 9000 * sign))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(THEME.c("accent2"))
            p.drawEllipse(centre, 40, 40)

    def paint_overlay(self, p: QPainter) -> None:
        d = self.ctx.design
        geo = C.steering_geometry(d, self.page.wheel)
        rows = [(t("d.wheel"), f"{self.page.wheel:+.0f}°"), ("δ inner", f"{geo.max_wheel_angle:.1f}°"),
                ("δ outer", f"{geo.outer_angle:.1f}°"), ("δ outer ideal", f"{geo.ideal_outer:.1f}°"),
                (t("p.ackermann"), f"{d.steering.ackermann * 100:.0f} %"),
                ("rack", f"{geo.rack_travel:.0f} mm"),
                ("Ø " + t("p.lock_to_lock"), f"{C.steering_geometry(d).turning_circle:.1f} m")]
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
