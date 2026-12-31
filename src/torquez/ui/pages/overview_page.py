from __future__ import annotations

from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainter, QPainterPath

from ...core import chassis as C
from ..i18n import t
from ..page import Page
from ..theme import THEME
from ..gfx import chassis as CH
from ..views.car_draw import car_side, cog_point, dim_line, draw_cog, wheel_centres
from ..views.scene3d import RenderCanvas
from ..widgets import Chart, P, Series, cpen


class OverviewCanvas(RenderCanvas):
    """Side elevation with the body see-through: machinery, centre of gravity, axle loads."""

    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-600, -2200, 5800, 2700))
        self.page = page
        self.angle = 0.0

    def prepare(self) -> None:
        b = self.ctx.design.body
        self.scene = QRectF(-260, -b.height - 260, b.length + 2500, b.height + 820)

    def paint_scene(self, p: QPainter) -> None:
        d = self.ctx.design
        b = d.body
        fc, rc, rf, rr = wheel_centres(d)
        gear = CH.running_gear(d, self.angle * 180, self.angle)
        for n in gear:                     # the near wheels are glassy so that what is behind them can be seen
            if n.pid in ("tread", "rim", "disc", "caliper", "pad") and n.m[1, 3] < 0:
                n.mat, n.pick = n.mat.ghost(0.20), False
        car_side(self, p, d, self.angle, alpha=0.13, extra=gear)
        p.setPen(cpen(THEME.c("faint"), 1))
        p.drawLine(QPointF(-240, 0), QPointF(b.length + 240, 0))
        cg = cog_point(d)
        self.add_hit(draw_cog(p, cg, 44), "cog", p)
        loads = C.static_loads(d)
        tot = loads.front + loads.rear
        for c, w in ((fc, loads.front), (rc, loads.rear)):
            h = 900 * w / tot
            p.setPen(cpen(THEME.c("accent"), 2.4))
            p.drawLine(QPointF(c.x(), 80), QPointF(c.x(), 60 + h * 0.5))
            p.setBrush(THEME.c("accent"))
            p.setPen(Qt.PenStyle.NoPen)
            arrow = QPainterPath()
            arrow.moveTo(c.x(), 24)
            arrow.lineTo(c.x() - 30, 92)
            arrow.lineTo(c.x() + 30, 92)
            arrow.closeSubpath()
            p.drawPath(arrow)
        self._fc, self._rc, self._cg = fc, rc, cg

    def paint_overlay(self, p: QPainter) -> None:
        d = self.ctx.design
        b = d.body
        dim_line(p, self, QPointF(0, 0), QPointF(b.length, 0), f"{b.length:.0f} mm", off=56)
        dim_line(p, self, QPointF(b.front_overhang, 0), QPointF(b.front_overhang + b.wheelbase, 0),
                 f"{t('p.wheelbase')} {b.wheelbase:.0f}", off=30)
        dim_line(p, self, QPointF(b.length, 0), QPointF(b.length, -b.height), f"{b.height:.0f}", off=40, vertical=True)
        loads = C.static_loads(d)
        fc, rc = self._fc, self._rc
        for c, w, lab in ((fc, loads.front, t("d.front_axle")), (rc, loads.rear, t("d.rear_axle"))):
            q = self.map(c.x(), 120)
            self.label(p, QPointF(q.x(), q.y() + 22), f"{lab}  {w / 9.81:,.0f} kg · {w / (loads.front + loads.rear) * 100:.1f}%"
                       .replace(",", " "), THEME.c("accent"), 9, mono=True, align=Qt.AlignmentFlag.AlignHCenter, bg=True)
        cg = self.map(self._cg.x(), self._cg.y())
        self.label(p, QPointF(cg.x() + 22, cg.y() - 18), f"CoG h={b.cog_height:.0f} mm", THEME.c("text"), 8.5, mono=True, bg=True)
        r = self.ctx.analysis.report
        pw, pu = self.ctx.power(r.engine.peak_power_kw)
        rows = [
            (t("p.style"), t("e." + b.style)), (t("p.drive"), t("e." + d.driveline.drive)),
            (t("mod.engine"), f"{t('e.' + d.engine.layout)}{d.engine.cylinders} {r.engine.displacement_cc / 1000:.1f} L"),
            (t("p.kind"), t("e." + d.induction.kind)), (t("st.power"), f"{pw:.0f} {pu}"),
            (t("st.torque"), f"{r.engine.peak_torque:.0f} Nm"), (t("pg.gearbox"), f"{t('e.' + d.transmission.kind)}"),
            (t("p.differential"), t("e." + d.driveline.differential)),
            (t("st.mass"), f"{r.mass:,.0f} kg".replace(",", " ")),
            (t("r.0_100"), f"{r.run.t_0_100:.2f} s"), (t("r.vmax"), f"{r.run.top_speed:.0f} km/h"),
            (t("r.stop"), f"{r.brakes.stop_100:.1f} m"), (t("r.skid"), f"{r.cornering.skidpad_g:.2f} g"),
            (t("r.cruise120"), f"{r.cruise_120.l_per_100:.1f} L/100"),
        ]
        self.hud(p, self.width() - 270, 16, rows, title=d.name.upper(), width=254)


class OverviewPage(Page):
    key = "overview"
    view_keys = []
    chart_keys = ["c.curve", "c.loads"]

    def default_demo(self) -> dict[str, Any]:
        return {}

    def spec(self) -> list[P]:
        return [
            P("group", label="g.parameters"),
            P("text", "name", label="p.name"),
            P("group", label="pg.dimensions"),
            P("enum", "body.style", options=["sedan", "hatchback", "coupe", "suv", "pickup", "roadster"], part="profile"),
            P("float", "body.length", 3000, 6000, 5, "mm", 0, part="profile"),
            P("float", "body.wheelbase", 2000, 3600, 5, "mm", 0, part="wheelbase"),
            P("float", "body.front_overhang", 500, 1300, 5, "mm", 0, part="wheelbase"),
            P("group", label="pg.mass"),
            P("enum", "body.material", options=["steel", "aluminium", "carbon"], part="car"),
            P("float", "body.curb_mass", 600, 3500, 5, "kg", 0, part="car"),
            P("float", "body.driver_mass", 0, 200, 1, "kg", 0),
            P("float", "body.front_weight", 0.35, 0.70, 0.005, "%", 1, part="cog", scale=100),
            P("float", "body.cog_height", 300, 900, 5, "mm", 0, part="cog"),
        ]

    def build(self) -> None:
        self.canvas = OverviewCanvas(self.ctx, self)
        self.views = [self.canvas]
        self.c_curve = Chart(self.ctx, "curve")
        self.c_loads = Chart(self.ctx, "cog")
        self.charts = [self.c_curve, self.c_loads]

    def tick(self, dt: float) -> None:
        self.canvas.angle += dt * 2.0
        self.canvas.update()

    def on_design(self) -> None:
        self.canvas.update()

    def on_analysis(self) -> None:
        cv = self.ctx.analysis.curve
        rpm = [c.rpm for c in cv]
        c = self.c_curve
        c.clear()
        pu = self.ctx.power(1)[1]
        c.title = t("c.curve")
        c.xlabel, c.ylabel, c.y2label = t("ax.rpm"), "Nm", pu
        c.series = [Series(t("st.torque"), rpm, [x.torque for x in cv], "accent", width=2.2),
                    Series(t("st.power"), rpm, [self.ctx.power(x.power)[0] for x in cv], "accent2", axis=1, width=2.2)]
        # axle loads during the launch run
        fr = self.ctx.analysis.report.run.frames
        c = self.c_loads
        c.clear()
        c.title = t("c.loads") + " · " + t("mod.performance")
        c.xlabel, c.ylabel = t("ax.s"), "kN"
        c.series = [Series(t("d.front_axle"), [f.t for f in fr], [f.load_front / 1000 for f in fr], "accent", width=2),
                    Series(t("d.rear_axle"), [f.t for f in fr], [f.load_rear / 1000 for f in fr], "accent2", width=2)]
        c.xrange = (0, min(20.0, fr[-1].t if fr else 1))
        self.refresh_views()

    def live_values(self, pid: str) -> list[tuple[str, str]]:
        d = self.ctx.design
        if pid == "cog":
            l = C.static_loads(d)
            return [(t("p.cog_height"), f"{d.body.cog_height:.0f} mm"),
                    (t("d.front_axle"), f"{l.front / 9.81:.0f} kg"), (t("d.rear_axle"), f"{l.rear / 9.81:.0f} kg"),
                    ("BIW", f"{C.body_in_white(d):.0f} kg")]
        if pid == "wheelbase":
            return [(t("p.wheelbase"), f"{d.body.wheelbase:.0f} mm")]
        return []
