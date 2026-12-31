from __future__ import annotations

import math
from typing import Any

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QPainter

from ...core import chassis as C
from ..gfx import car as K
from ..gfx import chassis as CH
from ..gfx import parts as PT
from ..gfx.mesh import R, T
from ..gfx.render import Node
from ..i18n import t
from ..page import Page
from ..theme import THEME
from ..views.scene3d import OrbitCanvas, studio
from ..widgets import Chart, P, Series


class BrakeSystem(OrbitCanvas):
    """Pedal → booster → master cylinder (opened) → ABS unit → pipes → calipers on discs."""

    YAW, PITCH, FOV = -14.0, 13.0, 24.0
    CORNERS = {"FL": (900.0, 330.0), "FR": (1330.0, 330.0), "RL": (900.0, -110.0), "RR": (1330.0, -110.0)}

    def bounds(self):
        return (735.0, 0.0, 100.0), 540.0

    def nodes(self):
        d = self.ctx.design
        g = self.page
        u = float(g.pedal)
        ns = CH.pedal_box(u) + CH.abs_unit(d.brakes.abs, T(640, 0, 20))
        # two circuits from the master cylinder to the ABS unit, four pipes on to the wheels
        ns += [CH.pipe([(312 + z, 0, 206), (312 + z, 0, 262 + k * 16), (560 + k * 20, 0, 262 + k * 16), (612 + k * 38, 15, 200), (612 + k * 38, 15, 72)], u) for k, z in enumerate((70, 150))]
        for k, (nm, (x, z)) in enumerate(self.CORNERS.items()):
            front = nm[0] == "F"
            r = (d.brakes.disc_front if front else d.brakes.disc_rear) / 2
            a = 640 + (k - 1.5) * 19
            sx = -1 if front else 1
            top = (170 if front else -330) - (k % 2) * 16
            y = 78.0
            end = (x + sx * (r + 6), y, z)
            if front:
                pts = [(a, -15, 72), (a, -15, 110 + k * 12), (a + 60, y, 128 + k * 12), (x - r - 60 + (k % 2) * 0, y, 128 + k * 12), (x - r - 34, y, z - 60), end]
            else:
                pts = [(a, -15, 72), (a + 8, 40, 104), (a + 60, y, 100 - (k % 2) * 14), (x + r + 40, y, 100 - (k % 2) * 14), (x + r + 46, y, z + 70), end]
            del top
            ns.append(CH.pipe(pts, u))
            w = K.wheel_nodes(d, front, T(x, 0, z), -1, g.disc_angle, heat=min(1.0, max(0.0, (g.heat[nm] - 180) / 480.0)), squeeze=u)
            ns += [n for n in w if n.pid in ("disc", "caliper", "pad")]
            ns.append(Node(("bhub", 1), PT.brake_hub, CH.ARM, T(x, 0, z) @ R("x", 90) @ R("z", math.degrees(g.disc_angle)), "disc"))
        return ns

    def look(self):
        return studio(floor=-330.0, reflect=0.10)

    def paint_overlay(self, p: QPainter) -> None:
        d = self.ctx.design
        rep = C.brake_report(d)
        u = float(self.page.pedal)
        for k, q in self.CORNERS.items():
            r = (d.brakes.disc_front if k[0] == "F" else d.brakes.disc_rear) / 2
            s = self.project((q[0], -60, q[1] + (r + 44 if k[0] == "F" else -r - 34)))[0]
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
