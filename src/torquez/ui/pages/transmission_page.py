from __future__ import annotations

import math
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainter, QPainterPath, QLinearGradient

from ...core import chassis as C
from ...core import engine as E
from ..i18n import t
from ..page import Page
from ..theme import THEME
from ..widgets import Canvas, Chart, P, Series, cpen, gear_path, mix, pen, stroker_path

K0 = 1.45          # constant-mesh pair ratio (input -> countershaft)
CD = 82.0          # centre distance, mm


def pair_radii(ratio: float) -> tuple[float, float]:
    """(output-shaft gear radius, countershaft gear radius) for an overall gear ratio."""
    q = ratio / K0
    rc = CD / (1.0 + q)
    return CD - rc, rc


class GearboxCutaway(Canvas):
    """Side section of a three-shaft manual gearbox with the clutch at the front."""

    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-180, -170, 860, 330))
        self.page = page

    def prepare(self) -> None:
        n = len(self.ctx.design.transmission.gears)
        self.scene = QRectF(-190, -175, 290 + 70 * (n + 1) + 120, 340)

    def paint_scene(self, p: QPainter) -> None:
        d = self.ctx.design
        tr = d.transmission
        gears = tr.gears
        sel = int(self.page.demo["gear"])
        clutch = float(self.page.demo["clutch"])
        ang_in = self.page.angle
        y_main = -CD / 2
        y_ctr = CD / 2
        flow = THEME.c("accent")
        # housing
        width = 120 + 70 * (len(gears) + 1) + 60
        housing = QPainterPath()
        housing.addRoundedRect(QRectF(-10, -CD / 2 - 100, width, CD + 200), 18, 18)
        inner = QPainterPath()
        inner.addRoundedRect(QRectF(-2, -CD / 2 - 92, width - 16, CD + 184), 14, 14)
        p.setPen(cpen(THEME.c("line"), 1))
        p.setBrush(THEME.c("cast"))
        p.drawPath(housing.subtracted(inner))
        oil = QPainterPath()
        oil.addRect(QRectF(-2, CD / 2 + 55, width - 16, 37))
        p.setBrush(THEME.c("oil", 90))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPath(oil)
        # clutch assembly on the left
        gap = 6 * clutch
        fly = QRectF(-170, y_main - 120, 34, 240)
        disc = QRectF(-130 + 0, y_main - 104, 10, 208)
        plate = QRectF(-116 + gap, y_main - 100, 22, 200)
        p.setPen(cpen(THEME.c("line"), 1))
        for r_, pid, col in ((fly, "flywheel", THEME.c("metal_dark")), (disc, "clutch_disc", THEME.c("exhaust")),
                             (plate, "pressure_plate", THEME.c("metal"))):
            pp = QPainterPath()
            pp.addRoundedRect(r_, 3, 3)
            p.setBrush(col)
            p.drawPath(pp)
            self.add_hit(pp, pid, p)
        # diaphragm fingers + release bearing
        dia = QPainterPath()
        dia.moveTo(-94 + gap, y_main - 92)
        dia.lineTo(-60 + gap * 2.5, y_main - 14)
        dia.moveTo(-94 + gap, y_main + 92)
        dia.lineTo(-60 + gap * 2.5, y_main + 14)
        p.setPen(pen(THEME.c("accent2"), 3))
        p.drawPath(dia)
        self.add_hit(stroker_path(dia, 10), "pressure_plate", p)
        rb = QPainterPath()
        rb.addRect(QRectF(-58 + gap * 2.5, y_main - 22, 16, 44))
        p.setPen(cpen(THEME.c("line"), 1))
        p.setBrush(THEME.c("metal"))
        p.drawPath(rb)
        self.add_hit(rb, "release_bearing", p)
        slipping = clutch > 0.5
        # shafts
        shaft_in = QPainterPath()
        shaft_in.addRect(QRectF(-150, y_main - 7, 210, 14))
        x_end = 120 + 70 * (len(gears) + 1)
        shaft_out = QPainterPath()
        shaft_out.addRect(QRectF(64, y_main - 8, x_end, 16))
        shaft_c = QPainterPath()
        shaft_c.addRect(QRectF(10, y_ctr - 9, x_end - 20, 18))
        for path, pid, active in ((shaft_in, "input_shaft", not slipping), (shaft_c, "countershaft", not slipping),
                                  (shaft_out, "output_shaft", sel > 0 and not slipping)):
            p.setBrush(mix(THEME.c("metal"), flow, 0.55) if active else THEME.c("metal_dark"))
            p.setPen(cpen(THEME.c("line"), 1))
            p.drawPath(path)
            self.add_hit(path, pid, p)
        # constant-mesh pair at the front
        r_in = CD / (1 + K0)
        r_cm = CD - r_in
        x = 30
        self._gear_side(p, x, y_main, r_in, 22, ang_in, not slipping, "gear_pair")
        self._gear_side(p, x, y_ctr, r_cm, 22, -ang_in / K0, not slipping, "gear_pair")
        # ratio pairs
        ang_c = -ang_in / K0
        for i, g in enumerate(gears):
            ro, rc = pair_radii(g)
            gx = 120 + 70 * i
            active = sel == i + 1 and not slipping
            ang_o = -ang_c * rc / ro
            self._gear_side(p, gx, y_main, ro, 20, ang_o, active, "gear_pair")
            self._gear_side(p, gx, y_ctr, rc, 20, ang_c, not slipping, "gear_pair")
            p.setPen(THEME.c("dim"))
        # synchro sleeves between pairs (1-2, 3-4, 5-6 ...)
        for k in range(0, len(gears), 2):
            gx = 120 + 70 * k + 35
            target = 0.0
            if sel == k + 1:
                target = -1.0
            elif sel == k + 2:
                target = 1.0
            sx = gx + target * 12
            hub = QPainterPath()
            hub.addRect(QRectF(gx - 9, y_main - 26, 18, 52))
            sleeve = QPainterPath()
            sleeve.addRoundedRect(QRectF(sx - 13, y_main - 34, 26, 68), 3, 3)
            p.setPen(cpen(THEME.c("line"), 1))
            p.setBrush(THEME.c("metal_dark"))
            p.drawPath(hub)
            p.setBrush(THEME.c("accent") if target != 0 else THEME.c("metal"))
            p.drawPath(sleeve)
            self.add_hit(sleeve, "synchro", p)
            # selector fork
            fork = QPainterPath()
            fork.moveTo(sx, y_main - 34)
            fork.lineTo(sx, y_main - 70)
            fork.lineTo(sx + 26, y_main - 70)
            p.setPen(pen(THEME.c("warn"), 3))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(fork)
            self.add_hit(stroker_path(fork, 10), "selector", p)
        # selector rail
        p.setPen(pen(THEME.c("faint"), 2))
        p.drawLine(QPointF(100, y_main - 70), QPointF(x_end, y_main - 70))
        # reverse idler
        rx = 120 + 70 * len(gears)
        idler = gear_path(rx, CD / 2 + 0, 16, 20, 14, ang_c * 1.2)
        p.setPen(cpen(THEME.c("line"), 1))
        p.setBrush(THEME.c("metal_dark") if sel != -1 else flow)
        self._gear_side(p, rx, y_ctr, 22, 18, ang_c, False, "gear_pair")
        _ = idler
        # power-flow path
        if sel > 0 and not slipping:
            ro, rc = pair_radii(gears[sel - 1])
            gx = 120 + 70 * (sel - 1)
            path = QPainterPath()
            path.moveTo(-150, y_main)
            path.lineTo(x, y_main)
            path.lineTo(x, y_ctr)
            path.lineTo(gx, y_ctr)
            path.lineTo(gx, y_main)
            path.lineTo(x_end + 60, y_main)
            p.setPen(pen(THEME.c("accent"), 2.4, Qt.PenStyle.DashLine))
            p.setBrush(Qt.BrushStyle.NoBrush)
            dash = path
            p.drawPath(dash)

    def _gear_side(self, p: QPainter, x: float, y: float, r: float, w: float, ang: float, active: bool, pid: str) -> None:
        """A gear seen from the side: a rectangle with moving helical tooth lines."""
        rect = QRectF(x - w / 2, y - r, w, 2 * r)
        g = QLinearGradient(0, y - r, 0, y + r)
        base = mix(THEME.c("metal"), THEME.c("accent"), 0.35) if active else THEME.c("metal")
        g.setColorAt(0, mix(base, THEME.c("canvas"), 0.45))
        g.setColorAt(0.5, base)
        g.setColorAt(1, mix(base, THEME.c("canvas"), 0.55))
        path = QPainterPath()
        path.addRoundedRect(rect, 2, 2)
        p.setPen(cpen(THEME.c("line"), 1))
        p.setBrush(g)
        p.drawPath(path)
        teeth = max(12, int(r * 0.55))
        p.save()
        p.setClipPath(path)
        p.setPen(cpen(mix(base, THEME.c("canvas"), 0.6), 1))
        for k in range(teeth):
            a = ang + k * 2 * math.pi / teeth
            if math.cos(a) < 0:
                continue
            yy = y - r * math.sin(a)
            p.drawLine(QPointF(x - w / 2, yy - 4), QPointF(x + w / 2, yy + 4))
        p.restore()
        self.add_hit(path, pid, p)

    def paint_overlay(self, p: QPainter) -> None:
        d = self.ctx.design
        sel = int(self.page.demo["gear"])
        rpm = float(self.page.demo["rpm"])
        g = d.transmission.gears
        txt = "N" if sel == 0 else f"{sel}"
        self.label(p, QPointF(20, 28), f"{t('r.gear')}: {txt}", THEME.c("accent"), 15, bold=True)
        rows = [(t("pb.rpm"), f"{rpm:,.0f}".replace(",", " "))]
        if sel > 0:
            ratio = g[sel - 1]
            tq = E.torque_at(self.ctx.analysis.curve, rpm)
            zo, zc = C.gear_teeth(ratio / K0)
            rows += [(t("r.gear") + " i", f"{ratio:.3f}"), (t("p.final_drive"), f"{d.transmission.final_drive:.2f}"),
                     ("i × i_d", f"{ratio * d.transmission.final_drive:.2f}"),
                     ("z", f"{zo}:{zc}"),
                     (t("st.torque") + " out", f"{tq * ratio:.0f} Nm"),
                     ("rpm out", f"{rpm / ratio:,.0f}".replace(",", " ")),
                     ("v", f"{C.speed_at(d, rpm, sel) * 3.6:.0f} km/h")]
        rows.append(("clutch cap.", f"{C.clutch_capacity(d):.0f} Nm"))
        self.hud(p, self.width() - 214, 16, rows, title=t("g.values").upper(), width=198)
        if float(self.page.demo["clutch"]) > 0.5:
            self.label(p, QPointF(20, 54), t("d.clutch") + " ↓", THEME.c("warn"), 9, bold=True)


class GearMesh(Canvas):
    """Front view of the selected gear pair, teeth meshing at the right speeds."""

    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-260, -200, 520, 400))
        self.page = page

    def paint_scene(self, p: QPainter) -> None:
        d = self.ctx.design
        sel = max(1, int(self.page.demo["gear"]))
        ratio = d.transmission.gears[sel - 1] / K0
        z1, z2 = C.gear_teeth(ratio, 60)
        m = 4.0
        r1, r2 = m * z1 / 2, m * z2 / 2
        c1 = QPointF(-(r1 + r2) / 2 + r1 - r1, 0)
        c1 = QPointF(-(r2 - r1) / 2 - r1 / 1.0 + 0, 0)
        c1 = QPointF(-(r1 + r2) / 2, 0)
        c2 = QPointF((r1 + r2) / 2, 0)
        a1 = self.page.angle / K0
        a2 = -a1 * z1 / z2 + math.pi / z2
        for c, r, z, a, col, pid in ((c1, r1, z1, a1, THEME.c("metal"), "gear_pair"),
                                     (c2, r2, z2, a2, mix(THEME.c("metal"), THEME.c("accent"), 0.4), "gear_pair")):
            gp = gear_path(c.x(), c.y(), r - m * 1.1, r + m, z, a)
            p.setPen(cpen(THEME.c("line"), 1))
            p.setBrush(col)
            p.drawPath(gp)
            p.setBrush(THEME.c("canvas"))
            p.drawEllipse(c, r * 0.22, r * 0.22)
            p.setPen(cpen(THEME.c("faint"), 1, Qt.PenStyle.DashLine))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(c, r, r)
            # a marker tooth to follow the rotation
            p.setPen(pen(THEME.c("accent"), 3))
            p.drawLine(c, QPointF(c.x() + r * 0.8 * math.cos(a), c.y() + r * 0.8 * math.sin(a)))
            self.add_hit(gp, pid, p)
        self._g = (c1, c2, r1, r2, z1, z2)

    def paint_overlay(self, p: QPainter) -> None:
        c1, c2, r1, r2, z1, z2 = self._g
        q1 = self.map(c1.x(), c1.y() + r1 + 20)
        q2 = self.map(c2.x(), c2.y() + r2 + 20)
        self.label(p, QPointF(q1.x(), q1.y() + 12), f"z = {z1}", THEME.c("text"), 10, mono=True, align=Qt.AlignmentFlag.AlignHCenter)
        self.label(p, QPointF(q2.x(), q2.y() + 12), f"z = {z2}", THEME.c("text"), 10, mono=True, align=Qt.AlignmentFlag.AlignHCenter)
        sel = max(1, int(self.page.demo["gear"]))
        self.label(p, QPointF(20, 28), f"{sel}. {t('g.gear')}:  i = {z2}/{z1} × {K0:.2f} = {z2 / z1 * K0:.3f}",
                   THEME.c("accent"), 12, bold=True, mono=True)
        self.label(p, QPointF(20, 52), t("knowledge" if False else "c.geartable") + " — " +
                   "  ".join(f"{i + 1}: {g:.2f}" for i, g in enumerate(self.ctx.design.transmission.gears)),
                   THEME.c("dim"), 9, mono=True)


class TransmissionPage(Page):
    key = "transmission"
    view_keys = ["v.cutaway", "v.mesh"]
    chart_keys = ["c.gearchart", "c.traction"]

    def default_demo(self) -> dict[str, Any]:
        return {"gear": 1, "clutch": 0.0, "rpm": 2500.0}

    def spec(self) -> list[P]:
        n = len(self.ctx.design.transmission.gears)
        return [
            P("group", label="pg.demo"),
            P("int", "demo.gear", 0, n, 1, "", label="d.gear", part="synchro"),
            P("float", "demo.clutch", 0, 1, 0.01, "%", 0, label="d.clutch", part="clutch_disc", scale=100),
            P("float", "demo.rpm", 800, 9000, 50, "rpm", 0, label="pb.rpm", part="input_shaft"),
            P("group", label="pg.gearbox"),
            P("enum", "transmission.kind", options=["manual", "dct", "automatic"], part="dct"),
            P("float", "transmission.final_drive", 2.0, 6.0, 0.01, "", 2, part="ring_gear"),
            P("float", "transmission.shift_rpm", 2500, 12000, 50, "rpm", 0, part="gearchart"),
            P("float", "transmission.shift_time", 0.02, 1.0, 0.01, "s", 2, part="synchro"),
            P("float", "transmission.launch_rpm", 1000, 8000, 50, "rpm", 0, part="launch"),
            P("float", "transmission.mesh_efficiency", 0.95, 0.995, 0.001, "", 3, part="gear_pair"),
            P("float", "transmission.converter_stall", 1200, 4500, 50, "rpm", 0, part="converter",
              when=lambda d: d.transmission.kind == "automatic"),
            P("float", "transmission.converter_ratio", 1.2, 3.0, 0.05, "", 2, part="converter",
              when=lambda d: d.transmission.kind == "automatic"),
            P("group", label="pg.ratios"),
            P("gears", "transmission.gears"),
            P("float", "transmission.reverse", 2.5, 5.0, 0.01, "", 2, part="gear_pair"),
            P("group", label="pg.clutch"),
            P("float", "transmission.clutch_outer", 180, 320, 1, "mm", 0, part="clutch_disc"),
            P("float", "transmission.clutch_inner", 100, 240, 1, "mm", 0, part="clutch_disc"),
            P("float", "transmission.clutch_mu", 0.2, 0.6, 0.01, "", 2, part="clutch_disc"),
            P("float", "transmission.clutch_clamp", 2000, 20000, 50, "N", 0, part="pressure_plate"),
            P("int", "transmission.clutch_surfaces", 2, 8, 2, "", part="clutch_disc"),
        ]

    def build(self) -> None:
        self.angle = 0.0
        self.cut = GearboxCutaway(self.ctx, self)
        self.mesh = GearMesh(self.ctx, self)
        self.views = [self.cut, self.mesh]
        self.c_gear = Chart(self.ctx, "gearchart")
        self.c_trac = Chart(self.ctx, "traction_chart")
        self.charts = [self.c_gear, self.c_trac]

    def on_param(self, path: str, value: Any) -> None:
        if path == "transmission.gears" or path == "demo.rpm":
            self.on_analysis()
        self.refresh_views()

    def on_design(self) -> None:
        n = len(self.ctx.design.transmission.gears)
        if int(self.demo["gear"]) > n:
            self.demo["gear"] = n
        if len(self.inspector.spec) and self.inspector.spec[1].hi != n:
            self.inspector.spec = self.spec()
            self.inspector.build()
        self.refresh_views()

    def tick(self, dt: float) -> None:
        if float(self.demo["clutch"]) <= 0.5 or True:
            self.angle += float(self.demo["rpm"]) / 60.0 * 2 * math.pi * dt * 0.02
        self.refresh_views()

    def step(self, n: int) -> None:
        self.angle += n * 0.05
        self.refresh_views()

    def restart(self) -> None:
        self.angle = 0.0
        self.refresh_views()

    def scrub(self, u: float) -> None:
        self.angle = u * 2 * math.pi
        self.refresh_views()

    def progress(self) -> tuple[float, str]:
        sel = int(self.demo["gear"])
        return (self.angle % (2 * math.pi)) / (2 * math.pi), f"{t('r.gear')} {sel if sel else 'N'}  ·  {self.demo['rpm']:.0f} rpm"

    def on_analysis(self) -> None:
        d = self.ctx.design
        e = d.engine
        tr = d.transmission
        cv = self.ctx.analysis.curve
        c = self.c_gear
        c.clear()
        c.title = t("c.gearchart")
        c.xlabel, c.ylabel = t("ax.kmh"), t("ax.rpm")
        pal = ["accent", "accent2", "warn", "ok", "air", "exhaust", "fuel", "metal", "dim", "hot"]
        # sawtooth: accelerate in each gear up to the shift rpm, drop into the next
        xs, ys = [], []
        for i, g in enumerate(tr.gears):
            v_hi = C.speed_at(d, e.redline, i + 1) * 3.6
            c.series.append(Series(f"{i + 1}", [0, v_hi], [0, e.redline], pal[i % len(pal)], width=1, dash=True))
            lo = C.rpm_at(d, C.speed_at(d, tr.shift_rpm, i) / 1.0, i + 1) if i > 0 else e.idle
            lo = tr.shift_rpm * g / tr.gears[i - 1] if i > 0 else e.idle
            v_lo = C.speed_at(d, lo, i + 1) * 3.6
            top = tr.shift_rpm if i < len(tr.gears) - 1 else e.redline
            v_top = C.speed_at(d, top, i + 1) * 3.6
            xs += [v_lo, v_top]
            ys += [lo, top]
        c.series.append(Series(t("p.shift_rpm"), xs, ys, "text", width=2.2))
        c.hlines = [(e.redline, t("p.redline"), 0)]
        c.yrange = (0, e.redline * 1.08)
        c.xrange = (0, C.speed_at(d, e.redline, len(tr.gears)) * 3.6 * 1.02)
        # tractive force
        c = self.c_trac
        c.clear()
        c.title = t("c.traction")
        c.xlabel, c.ylabel = t("ax.kmh"), "kN"
        m = C.total_mass(d)
        for i, g in enumerate(tr.gears):
            sx, sy = [], []
            for pt in cv:
                v = C.speed_at(d, pt.rpm, i + 1)
                eff = C.driveline_efficiency(d, g)
                sx.append(v * 3.6)
                sy.append(pt.torque * g * tr.final_drive * eff / C.wheel_radius(d) / 1000)
            c.series.append(Series(f"{i + 1}", sx, sy, pal[i % len(pal)], width=1.8))
        vmax = C.speed_at(d, e.redline, len(tr.gears)) * 3.6
        rx = [v for v in range(0, int(vmax) + 10, 5)]
        res = []
        for v in rx:
            a = C.aero_forces(d, v / 3.6)
            res.append((a.drag + d.tyres.rolling_resistance * m * 9.81) / 1000)
        c.series.append(Series(t("r.drag"), rx, res, "bad", width=2, dash=True))
        grip = C.tyre_mu(d, m * 9.81 / 4) * (C.static_loads(d).front if d.driveline.drive == "fwd" else
                                               C.static_loads(d).rear if d.driveline.drive == "rwd" else m * 9.81) / 1000
        c.hlines = [(grip, "grip", 0)]
        c.yrange = (0, max(grip * 1.15, max(s.ys[0] for s in c.series[:1]) * 1.05))
        self.refresh_views()

    def live_values(self, pid: str) -> list[tuple[str, str]]:
        d = self.ctx.design
        if pid in ("clutch_disc", "pressure_plate"):
            tq = self.ctx.analysis.engine.peak_torque
            cap = C.clutch_capacity(d)
            return [(t("p.clutch_clamp"), f"{d.transmission.clutch_clamp:.0f} N"), ("T cap", f"{cap:.0f} Nm"),
                    (t("st.torque"), f"{tq:.0f} Nm"), ("×", f"{cap / tq:.2f}")]
        if pid in ("gear_pair", "output_shaft", "synchro"):
            return [(f"{r.gear}.", f"{r.ratio:.2f} · {r.top_kmh:.0f} km/h · {r.kmh_per_1000:.1f}/1000")
                    for r in self.ctx.analysis.gears]
        return []
