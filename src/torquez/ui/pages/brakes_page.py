from __future__ import annotations

import math
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainter, QPainterPath, QRadialGradient

from ...core import chassis as C
from ..i18n import t
from ..page import Page
from ..theme import THEME
from ..widgets import Canvas, Chart, P, Series, cpen, heat_color, mix, pen, stroker_path


class BrakeSystem(Canvas):
    """Pedal → booster → master cylinder → two circuits → calipers on discs."""

    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-80, 20, 1360, 720))
        self.page = page

    def paint_scene(self, p: QPainter) -> None:
        d = self.ctx.design
        b = d.brakes
        u = float(self.page.pedal)
        rep = C.brake_report(d)
        pres = rep.line_pressure * u
        fluid = mix(THEME.c("warn"), THEME.c("bad"), min(1.0, pres / 120))
        # pedal (pivot at top)
        piv = QPointF(40, 120)
        ang = math.radians(10 + 22 * u)
        foot = QPointF(piv.x() + 230 * math.sin(ang) * 0.3, piv.y() + 230 * math.cos(ang))
        ped = QPainterPath()
        ped.moveTo(piv)
        ped.lineTo(foot)
        p.setPen(pen(THEME.c("metal"), 12))
        p.drawPath(ped)
        pad = QPainterPath()
        pad.addRoundedRect(QRectF(foot.x() - 40, foot.y() - 10, 80, 26), 6, 6)
        p.setPen(cpen(THEME.c("line"), 1))
        p.setBrush(THEME.c("rubber"))
        p.drawPath(pad)
        self.add_hit(stroker_path(ped, 20).united(pad), "pedal", p)
        push = 26 * u
        # pushrod
        p.setPen(pen(THEME.c("metal_dark"), 6))
        p.drawLine(QPointF(piv.x() + 30, piv.y() + 60), QPointF(170 + push, 160))
        # booster
        bo = QPainterPath()
        bo.addEllipse(QPointF(250 + push * 0.2, 160), 90, 110)
        p.setBrush(THEME.c("cast"))
        p.setPen(cpen(THEME.c("line"), 1))
        p.drawPath(bo)
        self.add_hit(bo, "booster", p)
        # master cylinder
        mc = QPainterPath()
        mc.addRect(QRectF(340, 130, 200, 60))
        p.setBrush(THEME.c("metal"))
        p.drawPath(mc)
        self.add_hit(mc, "master", p)
        p.setBrush(fluid)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRect(QRectF(360 + push * 2, 138, 170 - push * 2, 44))
        p.setBrush(THEME.c("metal_dark"))
        p.drawRect(QRectF(344 + push * 2, 136, 14, 48))
        # reservoir
        p.setBrush(THEME.c("warn", 90))
        p.setPen(cpen(THEME.c("line"), 1))
        p.drawRect(QRectF(380, 70, 120, 56))
        # brake lines: diagonal split to the four corners
        corners = {"FL": QPointF(900, 210), "FR": QPointF(1180, 210), "RL": QPointF(900, 560), "RR": QPointF(1180, 560)}
        lines = QPainterPath()
        for k, c in corners.items():
            r = (b.disc_front if k.startswith("F") else b.disc_rear) / 2 * 0.62
            yy = c.y() - r - 60
            lines.moveTo(540, 160)
            lines.lineTo(705, 160)
            lines.lineTo(705, yy)
            lines.lineTo(c.x(), yy)
            lines.lineTo(c.x(), c.y() - r - 22)
        p.setPen(pen(fluid, 4 + 3 * u))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(lines)
        self.add_hit(stroker_path(lines, 14), "line", p)
        # ABS unit
        abs_u = QPainterPath()
        abs_u.addRoundedRect(QRectF(660, 250, 90, 90), 10, 10)
        p.setBrush(THEME.c("accent2") if b.abs else THEME.c("faint"))
        p.setPen(cpen(THEME.c("line"), 1))
        p.drawPath(abs_u)
        self.add_hit(abs_u, "abs", p)
        # discs and calipers
        heat = self.page.heat
        for k, c in corners.items():
            front = k.startswith("F")
            r = (b.disc_front if front else b.disc_rear) / 2 * 0.62
            disc = QPainterPath()
            disc.addEllipse(c, r, r)
            hub = QPainterPath()
            hub.addEllipse(c, r * 0.45, r * 0.45)
            tn = min(1.0, heat[k] / 650.0)
            rg = QRadialGradient(c, r)
            rg.setColorAt(0.45, THEME.c("metal_dark"))
            rg.setColorAt(0.8, mix(THEME.c("metal"), heat_color(0.55 + 0.45 * tn), tn))
            rg.setColorAt(1.0, mix(THEME.c("metal_dark"), heat_color(0.55 + 0.45 * tn), tn))
            p.setBrush(rg)
            p.setPen(cpen(THEME.c("line"), 1))
            p.drawPath(disc.subtracted(hub))
            p.setBrush(THEME.c("metal"))
            p.drawPath(hub)
            # vents / drilled holes rotating
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(THEME.c("canvas", 160))
            for j in range(12):
                a = self.page.disc_angle + j * math.pi / 6
                p.drawEllipse(QPointF(c.x() + r * 0.72 * math.cos(a), c.y() + r * 0.72 * math.sin(a)), 4, 4)
            self.add_hit(disc.subtracted(hub), "disc", p)
            cal = QPainterPath()
            cal.addRoundedRect(QRectF(c.x() - 50, c.y() - r - 22, 100, 70), 14, 14)
            p.setBrush(THEME.c("accent"))
            p.setPen(cpen(THEME.c("line"), 1))
            p.drawPath(cal)
            self.add_hit(cal, "caliper", p)
            pad_ = QPainterPath()
            pad_.addRect(QRectF(c.x() - 36, c.y() - r + 2 - (1 - u) * 6, 72, 12))
            p.setBrush(THEME.c("exhaust"))
            p.drawPath(pad_)
            self.add_hit(pad_, "pad", p)
            self._labels = getattr(self, "_labels", {})
            self._labels[k] = QPointF(c.x(), c.y() + r + 30)

    def paint_overlay(self, p: QPainter) -> None:
        d = self.ctx.design
        rep = C.brake_report(d)
        u = float(self.page.pedal)
        for k, q in getattr(self, "_labels", {}).items():
            s = self.map(q.x(), q.y())
            self.label(p, QPointF(s.x(), s.y() + 8), f"{k} · {self.page.heat[k]:.0f} °C", THEME.c("text"), 9, mono=True,
                       align=Qt.AlignmentFlag.AlignHCenter, bg=True)
        rows = [(t("d.pedal"), f"{u * 100:.0f} %"), ("F_pedal", f"{rep.pedal_force * u:.0f} N"),
                ("p", f"{rep.line_pressure * u:.0f} bar"), ("T_F/wheel", f"{rep.torque_front * u:.0f} Nm"),
                ("T_R/wheel", f"{rep.torque_rear * u:.0f} Nm"), ("a", f"{rep.decel * u:.2f} g"),
                ("bias / ideal", f"{d.brakes.bias_front * 100:.0f} / {rep.ideal_bias * 100:.0f} %")]
        self.hud(p, 16, self.height() - 196, rows, title=t("g.values").upper(), width=210)


class BrakesPage(Page):
    key = "brakes"
    view_keys = ["v.hydraulics"]
    chart_keys = ["c.stopping", "c.bias"]

    def default_demo(self) -> dict[str, Any]:
        return {"auto": True, "pedal": 0.6}

    def spec(self) -> list[P]:
        return [
            P("group", label="pg.demo"),
            P("float", "demo.pedal", 0, 1, 0.01, "%", 0, label="d.pedal", part="pedal", scale=100),
            P("bool", "demo.auto", label="a.play"),
            P("group", label="pg.discs"),
            P("float", "brakes.disc_front", 240, 420, 1, "mm", 0, part="disc"),
            P("float", "brakes.disc_rear", 220, 400, 1, "mm", 0, part="disc"),
            P("float", "brakes.disc_thickness_front", 10, 40, 0.5, "mm", 1, part="disc"),
            P("int", "brakes.pistons_front", 1, 6, 1, "", part="caliper"),
            P("int", "brakes.pistons_rear", 1, 4, 1, "", part="caliper"),
            P("float", "brakes.piston_dia_front", 28, 70, 0.5, "mm", 1, part="caliper"),
            P("float", "brakes.piston_dia_rear", 24, 60, 0.5, "mm", 1, part="caliper"),
            P("float", "brakes.pad_mu", 0.25, 0.6, 0.01, "", 2, part="pad"),
            P("group", label="pg.hydraulics"),
            P("float", "brakes.master_cylinder", 17, 30, 0.1, "mm", 1, part="master"),
            P("float", "brakes.pedal_ratio", 2.5, 6.0, 0.1, ":1", 1, part="pedal"),
            P("float", "brakes.booster", 1.0, 10.0, 0.1, "×", 1, part="booster"),
            P("float", "brakes.bias_front", 0.5, 0.9, 0.005, "%", 1, part="bias", scale=100),
            P("bool", "brakes.abs", part="abs"),
        ]

    def build(self) -> None:
        self.pedal = 0.0
        self.time = 0.0
        self.disc_angle = 0.0
        self.heat = {"FL": 60.0, "FR": 60.0, "RL": 50.0, "RR": 50.0}
        self.sys = BrakeSystem(self.ctx, self)
        self.views = [self.sys]
        self.c_stop = Chart(self.ctx, "disc")
        self.c_bias = Chart(self.ctx, "bias")
        self.charts = [self.c_stop, self.c_bias]

    def tick(self, dt: float) -> None:
        self.time += dt
        if self.demo.get("auto", True):
            self.pedal = max(0.0, math.sin(self.time * 0.8)) ** 2 * float(self.demo["pedal"]) / 0.6 * 0.6
            self.pedal = min(1.0, self.pedal * 1.66)
        else:
            self.pedal = float(self.demo["pedal"])
        rep = C.brake_report(self.ctx.design)
        rise = rep.disc_temp_rise
        for k in self.heat:
            amb = 60.0 if k.startswith("F") else 50.0
            add = rise * (1.0 if k.startswith("F") else 0.6) * self.pedal * dt * 1.2
            self.heat[k] += add - (self.heat[k] - amb) * 0.08 * dt
        self.disc_angle += (1.0 - self.pedal) * dt * 3
        self.refresh_views()

    def progress(self) -> tuple[float, str]:
        return self.pedal, f"{t('d.pedal')} {self.pedal * 100:.0f} %"

    def scrub(self, u: float) -> None:
        self.demo["auto"] = False
        self.demo["pedal"] = u
        self.inspector.refresh()

    def on_design(self) -> None:
        self.on_analysis()

    def on_analysis(self) -> None:
        d = self.ctx.design
        rep = C.brake_report(d)
        c = self.c_stop
        c.clear()
        c.title = t("c.stopping")
        c.xlabel, c.ylabel = t("ax.m"), t("ax.kmh")
        v0 = 100 / 3.6
        a = rep.decel * 9.81
        xs, ys = [], []
        for k in range(0, 101):
            v = v0 * (1 - k / 100)
            xs.append(v0 * 0.15 + (v0 * v0 - v * v) / (2 * a))
            ys.append(v * 3.6)
        c.series = [Series(t("r.stop"), [0, v0 * 0.15] + xs, [100, 100] + ys, "accent", width=2.2)]
        c.marks = [(rep.stop_100, f"{rep.stop_100:.1f} m")]
        # bias: ideal front share vs deceleration and the fixed bias line
        c = self.c_bias
        c.clear()
        c.title = t("c.bias")
        c.xlabel, c.ylabel = t("ax.g"), "%"
        h = d.body.cog_height / 1000
        L = d.body.wheelbase / 1000
        gs = [k / 50 for k in range(0, 76)]
        ideal = [min(100, (d.body.front_weight + g * h / L) * 100) for g in gs]
        c.series = [Series("ideal", gs, ideal, "ok", width=2.2), Series("bias", gs, [d.brakes.bias_front * 100] * len(gs),
                                                                         "accent", width=2, dash=True)]
        c.cursor_x = rep.decel
        self.refresh_views()

    def live_values(self, pid: str) -> list[tuple[str, str]]:
        rep = C.brake_report(self.ctx.design)
        return [(t("r.stop"), f"{rep.stop_100:.1f} m"), ("a", f"{rep.decel:.2f} g"),
                ("F_pedal (1 g)", f"{rep.pedal_force:.0f} N"), ("p (1 g)", f"{rep.line_pressure:.0f} bar"),
                ("ΔT/stop", f"{rep.disc_temp_rise:.0f} K"),
                ("ideal bias", f"{rep.ideal_bias * 100:.0f} %")]
