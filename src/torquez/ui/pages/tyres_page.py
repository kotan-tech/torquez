from __future__ import annotations

from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainter, QPainterPath

from ...core import chassis as C
from ..i18n import t
from ..page import Page
from ..theme import THEME
from ..widgets import Canvas, Chart, P, Series, cpen, mix, pen, stroker_path


class TyreSection(Canvas):
    """Cross-section of the tyre on its rim, to scale, plus the contact patch from below."""

    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-200, -260, 720, 330))
        self.page = page

    def paint_scene(self, p: QPainter) -> None:
        d = self.ctx.design
        ts = C.safe_tyre(d.tyres.front)
        W = ts.width
        sw = ts.sidewall
        ts.rim * 25.4 / 2
        load = float(self.page.demo["load"])
        defl = load / (d.suspension.tyre_rate * 1000) * 1000          # mm
        # section, with the road at y = 0 and the wheel centre above
        top = -(sw - defl)        # rim flange line relative to road
        # carcass outline
        outer = QPainterPath()
        outer.moveTo(-W / 2 + 10, top - 0)
        outer.cubicTo(-W / 2 - 18, top + sw * 0.25, -W / 2 - 8, -6, -W / 2 + 26, 0)
        outer.lineTo(W / 2 - 26, 0)
        outer.cubicTo(W / 2 + 8, -6, W / 2 + 18, top + sw * 0.25, W / 2 - 10, top)
        outer.lineTo(W / 2 - 34, top)
        outer.cubicTo(W / 2 - 2, top + sw * 0.3, W / 2 - 12, -18, W / 2 - 40, -16)
        outer.lineTo(-W / 2 + 40, -16)
        outer.cubicTo(-W / 2 + 12, -18, -W / 2 + 2, top + sw * 0.3, -W / 2 + 34, top)
        outer.closeSubpath()
        p.setPen(cpen(THEME.c("line"), 1))
        p.setBrush(THEME.c("rubber"))
        p.drawPath(outer)
        self.add_hit(outer, "sidewall", p)
        # tread blocks
        tread = QPainterPath()
        for k in range(6):
            x0 = -W / 2 + 30 + k * (W - 60) / 6
            tread.addRect(QRectF(x0 + 3, -14, (W - 60) / 6 - 10, 12))
        p.setBrush(mix(THEME.c("rubber"), THEME.c("text"), 0.12))
        p.drawPath(tread)
        self.add_hit(tread, "tread", p)
        # belts
        belt = QPainterPath()
        belt.moveTo(-W / 2 + 30, -22)
        belt.lineTo(W / 2 - 30, -22)
        belt.moveTo(-W / 2 + 34, -27)
        belt.lineTo(W / 2 - 34, -27)
        p.setPen(pen(THEME.c("metal"), 2))
        p.drawPath(belt)
        self.add_hit(stroker_path(belt, 12), "belt", p)
        # rim
        rim = QPainterPath()
        rim.addRect(QRectF(-W / 2 + 18, top - 60, W - 36, 50))
        rim.addRect(QRectF(-W / 2 + 6, top - 20, 22, 26))
        rim.addRect(QRectF(W / 2 - 28, top - 20, 22, 26))
        rim = rim.simplified()
        p.setPen(cpen(THEME.c("line"), 1))
        p.setBrush(THEME.c("metal"))
        p.drawPath(rim)
        self.add_hit(rim, "rim", p)
        # beads
        for x in (-W / 2 + 34, W / 2 - 34):
            p.setBrush(THEME.c("metal_dark"))
            p.drawEllipse(QPointF(x, top + 6), 7, 7)
        p.setPen(cpen(THEME.c("faint"), 1))
        p.drawLine(QPointF(-W, 0), QPointF(W * 3.4, 0))
        # contact patch seen from below, to the right
        area = load / (d.tyres.pressure * 1e5) * 1e6                 # mm^2
        pw = W * 0.86
        pl = area / pw
        cx = W * 1.7
        patch = QPainterPath()
        patch.addRoundedRect(QRectF(cx - pw / 2, -pl - 40, pw, pl), 30, 30)
        p.setPen(cpen(THEME.c("line"), 1))
        p.setBrush(THEME.c("accent", 170))
        p.drawPath(patch)
        self.add_hit(patch, "contact", p)
        p.setPen(cpen(THEME.c("canvas"), 2))
        for k in range(1, 4):
            x = cx - pw / 2 + pw * k / 4
            p.drawLine(QPointF(x, -pl - 40), QPointF(x, -40))
        self._dims = (W, sw, top, cx, pw, pl, area, defl)

    def paint_overlay(self, p: QPainter) -> None:
        d = self.ctx.design
        ts = C.safe_tyre(d.tyres.front)
        W, sw, top, cx, pw, pl, area, defl = self._dims
        from ..views.car_draw import dim_line
        dim_line(p, self, QPointF(-W / 2, 0), QPointF(W / 2, 0), f"{W:.0f} mm", off=26)
        dim_line(p, self, QPointF(W / 2, 0), QPointF(W / 2, -sw), f"{sw:.0f} mm", off=40, vertical=True)
        q = self.map(cx, -pl - 60)
        self.label(p, QPointF(q.x(), q.y() - 8), f"{area / 100:.0f} cm²  ({pw:.0f} × {pl:.0f} mm)", THEME.c("text"), 9,
                   mono=True, align=Qt.AlignmentFlag.AlignHCenter, bg=True)
        self.label(p, QPointF(20, 28), ts.label(), THEME.c("accent"), 18, bold=True, mono=True)
        self.label(p, QPointF(20, 54), t("e." + d.tyres.compound) + f" · {d.tyres.pressure:.1f} bar", THEME.c("dim"), 10)
        rows = [("Ø", f"{ts.diameter:.0f} mm"), ("r_dyn", f"{ts.radius_m * 1000:.0f} mm"),
                ("U", f"{ts.circumference * 1000:.0f} mm"), ("rev/km", f"{1000 / ts.circumference:.0f}"),
                ("μ", f"{C.tyre_mu(d, float(self.page.demo['load'])):.3f}"), ("Δz", f"{defl:.1f} mm")]
        self.hud(p, self.width() - 214, 16, rows, title=t("g.values").upper(), width=198)


class TyresPage(Page):
    key = "tyres"
    view_keys = []
    chart_keys = ["c.long", "c.lat"]

    def default_demo(self) -> dict[str, Any]:
        return {"load": 4000.0}

    def spec(self) -> list[P]:
        return [
            P("group", label="pg.demo"),
            P("float", "demo.load", 1000, 9000, 50, "N", 0, label="d.load", part="contact"),
            P("group", label="pg.tyres"),
            P("text", "tyres.front", part="size_code"),
            P("text", "tyres.rear", part="size_code"),
            P("enum", "tyres.compound", options=["eco", "street", "sport", "semi_slick", "winter"], part="tread"),
            P("float", "tyres.pressure", 1.4, 3.5, 0.05, "bar", 2, part="contact"),
            P("float", "tyres.rolling_resistance", 0.006, 0.02, 0.0005, "", 4, part="tread"),
            P("float", "suspension.tyre_rate", 150, 400, 5, "N/mm", 0, part="tyre_spring"),
        ]

    def build(self) -> None:
        self.sec = TyreSection(self.ctx, self)
        self.views = [self.sec]
        self.c_long = Chart(self.ctx, "slip")
        self.c_lat = Chart(self.ctx, "slip")
        self.charts = [self.c_long, self.c_lat]

    def on_param(self, path: str, value: Any) -> None:
        self.on_analysis()

    def on_design(self) -> None:
        self.on_analysis()

    def on_analysis(self) -> None:
        d = self.ctx.design
        load = float(self.demo["load"])
        pal = ["dim", "accent", "accent2"]
        c = self.c_long
        c.clear()
        c.title = t("c.long")
        c.xlabel, c.ylabel = t("ax.slip"), "kN"
        xs = [k * 0.5 for k in range(0, 81)]
        for j, fz in enumerate((load * 0.5, load, load * 1.5)):
            c.series.append(Series(f"{fz / 1000:.1f} kN", xs, [C.pacejka(x / 100, fz, d) / 1000 for x in xs], pal[j],
                                   width=2.2 if j == 1 else 1.3))
        c = self.c_lat
        c.clear()
        c.title = t("c.lat")
        c.xlabel, c.ylabel = t("ax.slipangle"), "kN"
        xs = [k * 0.25 for k in range(0, 81)]
        for j, fz in enumerate((load * 0.5, load, load * 1.5)):
            c.series.append(Series(f"{fz / 1000:.1f} kN", xs, [C.pacejka(x, fz, d, lateral=True) / 1000 for x in xs],
                                   pal[j], width=2.2 if j == 1 else 1.3))
        self.refresh_views()

    def live_values(self, pid: str) -> list[tuple[str, str]]:
        d = self.ctx.design
        ts = C.safe_tyre(d.tyres.front)
        return [(t("p.front"), ts.label()), ("Ø", f"{ts.diameter:.0f} mm"),
                ("sidewall", f"{ts.sidewall:.0f} mm"), ("μ", f"{C.tyre_mu(d, float(self.demo['load'])):.3f}")]
