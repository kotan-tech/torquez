from __future__ import annotations

from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QLinearGradient, QPainter, QPainterPath

from ...core import chassis as C
from .. import knowledge
from ..gfx import parts as PT
from ..gfx.mesh import R, T
from ..gfx.render import BRONZE, CHROME, Mat, Node
from ..i18n import t
from ..page import Page
from ..theme import THEME
from ..views.scene3d import RenderCanvas, studio
from ..widgets import Chart, P, Series, cpen, mix


class TyreSection(RenderCanvas):
    """Cross-section of the tyre on its rim, to scale, plus the contact patch from below."""

    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-200, -260, 720, 330))
        self.page = page

    def prepare(self) -> None:
        ts = C.safe_tyre(self.ctx.design.tyres.front)
        W, h = ts.width, ts.sidewall + 100
        self.scene = QRectF(-W * 1.45, -h - 14, W * 4.35, h + 74)

    def paint_scene(self, p: QPainter) -> None:
        d = self.ctx.design
        ts = C.safe_tyre(d.tyres.front)
        W, sw = ts.width, ts.sidewall
        ro, rr = ts.diameter / 2, ts.rim * 12.7
        load = float(self.page.demo["load"])
        defl = load / (d.suspension.tyre_rate * 1000) * 1000          # mm
        k = round(defl, 1)
        rc = ro - k                                                   # wheel centre above the road
        sig = (ts.diameter, W, ts.rim, k)
        # the road under the section
        g = QLinearGradient(0, 0, 0, 60)
        g.setColorAt(0, mix(THEME.c("panel2"), THEME.c("text"), 0.20))
        g.setColorAt(1, THEME.c("panel"))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(g)
        p.drawRect(QRectF(-W * 0.86, 0, W * 1.72, 26))
        rubber = Mat((0.020, 0.020, 0.021), 0.0, 0.70)
        # wheel axis (local z) across the picture, local -y down
        m = T(0, 0, rc) @ R("x", 90)
        cut = (1.0, 0.0, 0.0, 0.0)
        cords = PT.tyre_cords
        ns = [Node(("tysec", sig), lambda: PT.section_tyre(ro, W, rr, k), rubber, m, "tread", plane=cut, cap=(0.075, 0.078, 0.085)),
              Node(("rim", (ts.diameter, W, ts.rim), "twin"), lambda: PT.rim(rr, W, "twin"), Mat((0.60, 0.61, 0.62), 1.0, 0.24), m, "rim", plane=cut)]
        for nm, mat, cap, pid in (("belt", CHROME, (0.80, 0.62, 0.30), "belt"), ("ply", BRONZE, (0.50, 0.16, 0.05), "sidewall"), ("bead", CHROME, (0.85, 0.85, 0.88), "sidewall")):
            ns.append(Node(("tycord", nm, sig), lambda nm=nm: PT.squash(cords(ro, W, rr)[nm], ro, W, rr, k, {"belt": 11.2, "ply": 15.2, "bead": 0.0}[nm]), mat, m @ T(0, 0, 0), pid, plane=(1.0, 0.0, 0.0, -0.6), cap=cap, shadow=False))
        # the same tyre seen from below: tread and contact patch
        cx = W * 1.42
        ph = sw + 100
        ns.append(Node(("tysec", sig), lambda: PT.section_tyre(ro, W, rr, k), Mat((0.055, 0.055, 0.058), 0.0, 0.58), T(-rc - 4, cx, ph / 2) @ R("y", -90) @ R("x", 90), "tread"))
        self.ortho(p, ns, studio(light=(0.75, -0.55, 0.55), hatch=6.0), (0, 1, 0), (0, 0, 1), ro * 1.1, focus=(0.0, 0.0, 0.0))
        # contact patch
        area = load / (d.tyres.pressure * 1e5) * 1e6                 # mm^2
        pw = W * 0.86
        pl = area / pw
        yc = -ph / 2
        patch = QPainterPath()
        patch.addRoundedRect(QRectF(cx - pw / 2, yc - pl / 2, pw, pl), 26, 26)
        p.setPen(cpen(THEME.c("accent"), 2))
        p.setBrush(THEME.c("accent", 95))
        p.drawPath(patch)
        self.add_hit(patch, "contact", p)
        # air
        self._dims = (W, sw, -(sw - defl), cx, pw, pl, area, defl, yc)
        self._pts = {"belt": (-1, W * 0.10, 12.4), "sidewall": (-1, -W / 2 - 1, (ro - rr) * 0.55), "rim": (-1, W * 0.12, ro - rr + 34 - k), "tread": (-1, -W * 0.18, 5)}

    def paint_overlay(self, p: QPainter) -> None:
        d = self.ctx.design
        ts = C.safe_tyre(d.tyres.front)
        W, sw, top, cx, pw, pl, area, defl, yc = self._dims
        from ..views.car_draw import dim_line
        dim_line(p, self, QPointF(-W / 2, 0), QPointF(W / 2, 0), f"{W:.0f} mm", off=26)
        dim_line(p, self, QPointF(W / 2, 0), QPointF(W / 2, -sw), f"{sw:.0f} mm", off=40, vertical=True)
        q = self.map(cx, yc - pl / 2 - 6)
        self.label(p, QPointF(q.x(), q.y() - 8), f"{area / 100:.0f} cm²  ({pw:.0f} × {pl:.0f} mm)", THEME.c("text"), 9,
                   mono=True, align=Qt.AlignmentFlag.AlignHCenter, bg=True)
        for pid, dx, dy in (("belt", 60, -70), ("sidewall", -46, -40), ("rim", 80, -30), ("tread", -70, 60)):
            q = self.project(self._pts[pid])[0]
            self.callout(p, q, knowledge.entry(pid)[0], dx, dy, pid=pid)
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
