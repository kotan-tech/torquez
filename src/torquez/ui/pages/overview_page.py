from __future__ import annotations

from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainter, QPainterPath

from ...core import chassis as C
from ..i18n import t
from ..page import Page
from ..theme import THEME
from ..views.car_draw import cog_point, dim_line, draw_car_side, draw_cog, wheel_centres
from ..widgets import Canvas, Chart, P, Series, cpen, mix


class OverviewCanvas(Canvas):
    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-600, -2200, 5800, 2700))
        self.page = page
        self.angle = 0.0

    def prepare(self) -> None:
        b = self.ctx.design.body
        self.scene = QRectF(-700, -b.height - 700, b.length + 2900, b.height + 1300)

    def paint_scene(self, p: QPainter) -> None:
        d = self.ctx.design
        b = d.body
        draw_car_side(p, d, self, self.angle, body_alpha=70)
        fc, rc, rf, rr = wheel_centres(d)
        e = d.engine
        # engine block in the bay
        drive = d.driveline.drive
        eng_len = 140 + (e.bore + 12) * (e.cylinders if e.layout == "inline" else (e.cylinders + 1) // 2)
        eh = e.stroke + e.rod_length + e.bore * 1.2
        ex0 = b.front_overhang * 0.25 if drive == "fwd" else b.front_overhang * 0.55
        ew = (eng_len if drive != "fwd" else e.bore * 2.2 + 200)
        eng = QRectF(ex0, -b.ground_clearance - 140 - eh, ew, eh)
        pe = QPainterPath()
        pe.addRoundedRect(eng, 24, 24)
        p.setPen(cpen(THEME.c("line"), 1))
        p.setBrush(THEME.c("cast", 215))
        p.drawPath(pe)
        self.add_hit(pe, "block", p)
        # cylinders hint
        p.setPen(cpen(THEME.c("metal"), 1))
        n = e.cylinders if drive != "fwd" else 1
        for k in range(min(n, 12)):
            cx = eng.left() + 70 + (eng.width() - 140) * (k + 0.5) / max(n, 1)
            p.drawLine(QPointF(cx, eng.top() + 30), QPointF(cx, eng.bottom() - 60))
        # gearbox
        gb = QRectF(eng.right() - 20, eng.bottom() - eh * 0.75, 420 if drive != "fwd" else 300, eh * 0.62)
        pg = QPainterPath()
        pg.addRoundedRect(gb, 30, 30)
        p.setBrush(mix(THEME.c("cast"), THEME.c("metal"), 0.3))
        p.setPen(cpen(THEME.c("line"), 1))
        p.drawPath(pg)
        self.add_hit(pg, "countershaft", p)
        # driveline
        if drive in ("rwd", "awd"):
            ps = QPainterPath()
            ps.moveTo(gb.right(), gb.center().y())
            ps.lineTo(rc.x() - 120, rc.y())
            p.setPen(cpen(THEME.c("metal_dark"), 4))
            p.drawPath(ps)
            from ..widgets import stroker_path
            self.add_hit(stroker_path(ps, 60), "propshaft", p)
            diff = QPainterPath()
            diff.addEllipse(rc, 150, 150)
            p.setBrush(THEME.c("metal_dark"))
            p.setPen(cpen(THEME.c("line"), 1))
            p.drawPath(diff)
            self.add_hit(diff, "ring_gear", p)
        # radiator
        rad = QPainterPath()
        rad.addRect(QRectF(60, -b.ground_clearance - 520, 60, 420))
        p.setBrush(THEME.c("accent2", 120))
        p.drawPath(rad)
        self.add_hit(rad, "radiator", p)
        # fuel tank
        ft = QPainterPath()
        ft.addRoundedRect(QRectF(rc.x() - 900, -b.ground_clearance - 260, 600, 230), 30, 30)
        p.setBrush(mix(THEME.c("fuel"), THEME.c("canvas"), 0.5))
        p.drawPath(ft)
        self.add_hit(ft, "fuel_tank", p)
        # springs over the wheels
        for c in (fc, rc):
            sp = QPainterPath()
            top = -b.height * 0.55
            sp.moveTo(c.x(), c.y() - 60)
            n_c = 7
            for k in range(1, n_c * 2 + 1):
                u = k / (n_c * 2)
                sp.lineTo(c.x() + (55 if k % 2 else -55), c.y() - 60 + (top - c.y() + 60) * u)
            p.setPen(cpen(THEME.c("accent2"), 1.6))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(sp)
            from ..widgets import stroker_path
            self.add_hit(stroker_path(sp, 120), "spring", p)
        # CoG
        cg = cog_point(d)
        self.add_hit(draw_cog(p, cg, 44), "cog", p)
        # axle load arrows
        loads = C.static_loads(d)
        tot = loads.front + loads.rear
        for c, w in ((fc, loads.front), (rc, loads.rear)):
            h = 900 * w / tot
            p.setPen(cpen(THEME.c("accent"), 2))
            p.drawLine(QPointF(c.x(), 60), QPointF(c.x(), 60 + h * 0.5))
            p.setBrush(THEME.c("accent"))
            p.setPen(Qt.PenStyle.NoPen)
            arrow = QPainterPath()
            arrow.moveTo(c.x(), 30)
            arrow.lineTo(c.x() - 30, 90)
            arrow.lineTo(c.x() + 30, 90)
            arrow.closeSubpath()
            p.drawPath(arrow)
        body_hit = QPainterPath()
        body_hit.addRect(QRectF(0, -b.height, b.length, b.height))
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
