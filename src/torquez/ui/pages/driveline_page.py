from __future__ import annotations

import math
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainter, QPainterPath

from ...core import chassis as C
from ..i18n import t
from ..page import Page
from ..theme import THEME
from ..widgets import Canvas, Chart, P, Series, cpen, gear_path, mix, pen, stroker_path


class DiffView(Canvas):
    """Top view of a differential between two half-shafts and wheels, in a turn."""

    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-560, -300, 1120, 600))
        self.page = page

    def paint_scene(self, p: QPainter) -> None:
        d = self.ctx.design
        s = self.page.state
        case_a = self.page.case_angle
        # wheels (top view): rectangles with tread lines moving at each wheel's speed
        for side, wa, pid in ((-1, self.page.wheel_l, "halfshaft"), (1, self.page.wheel_r, "halfshaft")):
            x = side * 470
            wheel = QPainterPath()
            wheel.addRoundedRect(QRectF(x - 45, -150, 90, 300), 14, 14)
            p.setPen(cpen(THEME.c("line"), 1))
            p.setBrush(THEME.c("rubber"))
            p.drawPath(wheel)
            p.save()
            p.setClipPath(wheel)
            p.setPen(cpen(THEME.c("faint"), 2))
            for k in range(14):
                yy = -150 + ((k * 300 / 14 + wa * 60) % 300)
                p.drawLine(QPointF(x - 45, yy), QPointF(x + 45, yy - 14))
            p.restore()
            grip = s["grip_l"] if side < 0 else 1.0
            if grip < 0.5:
                ice = QPainterPath()
                ice.addRect(QRectF(x - 70, -170, 140, 340))
                p.setBrush(THEME.c("accent2", 40))
                p.setPen(Qt.PenStyle.NoPen)
                p.drawPath(ice)
            self.add_hit(wheel, "contact", p)
            # half-shaft with CV joints
            sh = QPainterPath()
            sh.addRect(QRectF(min(x, side * 130), -9, abs(x - side * 130), 18))
            p.setPen(cpen(THEME.c("line"), 1))
            p.setBrush(THEME.c("metal"))
            p.drawPath(sh)
            for cvx in (side * 160, x - side * 70):
                p.setBrush(THEME.c("rubber"))
                p.drawEllipse(QPointF(cvx, 0), 26, 26)
            self.add_hit(sh, "halfshaft", p)
            # rotating marks on the shaft
            p.setPen(pen(THEME.c("accent"), 2))
            for k in range(3):
                u = (wa / (2 * math.pi) + k / 3) % 1.0
                yy = 9 * math.cos(u * 2 * math.pi)
                xx = side * 200 + side * (abs(x) - 300) * ((k + 0.5) / 3)
                p.drawLine(QPointF(xx, yy - 0), QPointF(xx + 1, -yy))
        # differential case
        case = QPainterPath()
        case.addEllipse(QPointF(0, 0), 130, 130)
        p.setPen(cpen(THEME.c("line"), 1))
        p.setBrush(mix(THEME.c("cast"), THEME.c("canvas"), 0.2))
        p.drawPath(case)
        self.add_hit(case, "spider", p)
        # ring gear (seen edge-on) and pinion
        ring = QPainterPath()
        ring.addRect(QRectF(60, -150, 34, 300))
        p.setBrush(THEME.c("metal"))
        p.drawPath(ring)
        p.save()
        p.setClipPath(ring)
        p.setPen(cpen(THEME.c("metal_dark"), 1))
        for k in range(20):
            yy = -150 + ((k * 15 + case_a * 40) % 300)
            p.drawLine(QPointF(60, yy), QPointF(94, yy + 6))
        p.restore()
        self.add_hit(ring, "ring_gear", p)
        pin = QPainterPath()
        pin.moveTo(94, -40)
        pin.lineTo(150, -28)
        pin.lineTo(150, 28)
        pin.lineTo(94, 40)
        pin.closeSubpath()
        p.setBrush(mix(THEME.c("metal"), THEME.c("accent"), 0.3))
        p.drawPath(pin)
        pshaft = QPainterPath()
        pshaft.addRect(QRectF(150, -12, 140, 24))
        p.setBrush(THEME.c("metal_dark"))
        p.drawPath(pshaft)
        self.add_hit(pin, "pinion", p)
        self.add_hit(pshaft, "propshaft", p)
        # side gears
        for side in (-1, 1):
            sg = QPainterPath()
            sg.moveTo(side * 40, -55)
            sg.lineTo(side * 75, -70)
            sg.lineTo(side * 75, 70)
            sg.lineTo(side * 40, 55)
            sg.closeSubpath()
            p.setBrush(THEME.c("metal"))
            p.drawPath(sg)
            self.add_hit(sg, "side_gears", p)
        # spider gears: rotate on their pin by the speed difference
        spin = self.page.spider
        for sy in (-1, 1):
            g = gear_path(0, sy * 52, 22, 30, 10, spin * sy)
            p.setBrush(THEME.c("accent") if abs(self.page.dw) > 0.02 else THEME.c("metal_dark"))
            p.drawPath(g)
            self.add_hit(g, "spider", p)
        p.setPen(pen(THEME.c("metal_dark"), 6))
        p.drawLine(QPointF(0, -80), QPointF(0, 80))
        # LSD clutch packs
        if d.driveline.differential in ("lsd",):
            for side in (-1, 1):
                pk = QPainterPath()
                for k in range(5):
                    pk.addRect(QRectF(side * (82 + k * 7), -46, 3, 92))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(THEME.c("exhaust"))
                p.drawPath(pk)
                self.add_hit(stroker_path(pk, 6), "lsd", p)
        if d.driveline.differential == "torsen":
            for sy in (-1, 1):
                worm = QPainterPath()
                worm.addRoundedRect(QRectF(-30, sy * 100 - 10, 60, 20), 8, 8)
                p.setBrush(THEME.c("warn"))
                p.setPen(cpen(THEME.c("line"), 1))
                p.drawPath(worm)
                self.add_hit(worm, "torsen", p)
        if d.driveline.differential == "locked":
            lk = QPainterPath()
            lk.addRect(QRectF(-12, -120, 24, 240))
            p.setBrush(THEME.c("bad", 150))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawPath(lk)

    def paint_overlay(self, p: QPainter) -> None:
        sp = self.page.split
        s = self.page.state
        d = self.ctx.design
        self.label(p, QPointF(20, 28), t("e." + d.driveline.differential) + " · " + t("mod.driveline"),
                   THEME.c("accent"), 14, bold=True)
        rl = self.map(-470, 190)
        rr = self.map(470, 190)
        vl, vr = self.page.v_l, self.page.v_r
        self.label(p, QPointF(rl.x(), rl.y() + 10), f"{vl * 3.6:5.1f} km/h · {sp.left:5.0f} Nm", THEME.c("text"), 9.5,
                   mono=True, align=Qt.AlignmentFlag.AlignHCenter, bg=True)
        self.label(p, QPointF(rr.x(), rr.y() + 10), f"{vr * 3.6:5.1f} km/h · {sp.right:5.0f} Nm", THEME.c("text"), 9.5,
                   mono=True, align=Qt.AlignmentFlag.AlignHCenter, bg=True)
        rows = [(t("d.turn"), "∞" if s["radius"] >= 999 else f"{s['radius']:.0f} m"),
                (t("d.grip_left"), f"{s['grip_l'] * 100:.0f} %"),
                ("Δv", f"{(vr - vl) * 3.6:+.1f} km/h"),
                ("lock", f"{sp.locked_fraction * 100:.0f} %"),
                ("Σ Nm", f"{sp.left + sp.right:.0f}")]
        self.hud(p, self.width() - 214, 16, rows, title=t("g.values").upper(), width=198)


class LayoutView(Canvas):
    """Plan view of the drivetrain: which wheels are driven and how torque is shared."""

    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-1200, -1300, 2400, 5600))
        self.page = page

    def prepare(self) -> None:
        b = self.ctx.design.body
        self.scene = QRectF(-b.width * 0.9, -200, b.width * 1.8, b.length + 400)

    def paint_scene(self, p: QPainter) -> None:
        d = self.ctx.design
        b = d.body
        drive = d.driveline.drive
        body = QPainterPath()
        body.addRoundedRect(QRectF(-b.width / 2, 0, b.width, b.length), 260, 260)
        p.setPen(cpen(THEME.c("faint"), 1.2))
        p.setBrush(THEME.c("panel2", 120))
        p.drawPath(body)
        xf = b.front_overhang
        xr = b.front_overhang + b.wheelbase
        split = d.driveline.awd_front_split if drive == "awd" else (1.0 if drive == "fwd" else 0.0)
        flow = THEME.c("accent")
        for y, track, share, pid in ((xf, b.track_front, split, "halfshaft"), (xr, b.track_rear, 1 - split, "halfshaft")):
            driven = share > 0.001
            for side in (-1, 1):
                w = QPainterPath()
                w.addRoundedRect(QRectF(side * track / 2 - 110, y - 330, 220, 660), 40, 40)
                p.setPen(cpen(THEME.c("line"), 1))
                p.setBrush(flow if driven else THEME.c("rubber"))
                p.drawPath(w)
                self.add_hit(w, "contact", p)
            ax = QPainterPath()
            ax.addRect(QRectF(-track / 2 + 110, y - 22, track - 220, 44))
            p.setBrush(mix(THEME.c("metal"), flow, 0.6) if driven else THEME.c("metal_dark"))
            p.drawPath(ax)
            self.add_hit(ax, pid, p)
            if driven:
                diff = QPainterPath()
                diff.addEllipse(QPointF(0, y), 120, 120)
                p.setBrush(THEME.c("metal"))
                p.drawPath(diff)
                self.add_hit(diff, "spider", p)
        # engine + gearbox
        e = d.engine
        eng_l = 160 + (e.bore + 12) * (e.cylinders if e.layout == "inline" else (e.cylinders + 1) // 2)
        if drive == "fwd":
            eng = QRectF(-eng_l / 2 - 150, xf - 520, eng_l, 420)
            gb = QRectF(eng.right(), xf - 420, 320, 300)
        else:
            eng = QRectF(-260, xf - 300, 520, eng_l)
            gb = QRectF(-170, eng.bottom(), 340, 520)
        pe = QPainterPath()
        pe.addRoundedRect(eng, 30, 30)
        p.setBrush(THEME.c("cast"))
        p.setPen(cpen(THEME.c("line"), 1))
        p.drawPath(pe)
        self.add_hit(pe, "block", p)
        pg = QPainterPath()
        pg.addRoundedRect(gb, 30, 30)
        p.setBrush(mix(THEME.c("cast"), THEME.c("metal"), 0.3))
        p.drawPath(pg)
        self.add_hit(pg, "countershaft", p)
        if drive in ("rwd", "awd"):
            ps = QPainterPath()
            ps.addRect(QRectF(-25, gb.bottom(), 50, xr - 120 - gb.bottom()))
            p.setBrush(mix(THEME.c("metal"), flow, 0.6))
            p.drawPath(ps)
            self.add_hit(ps, "propshaft", p)
        if drive == "awd":
            tc = QPainterPath()
            tc.addRoundedRect(QRectF(-120, gb.bottom() - 80, 240, 160), 30, 30)
            p.setBrush(THEME.c("warn"))
            p.drawPath(tc)
            self.add_hit(tc, "transfer", p)
            fs = QPainterPath()
            fs.addRect(QRectF(80, xf + 120, 40, gb.bottom() - xf - 200))
            p.setBrush(mix(THEME.c("metal"), flow, 0.6))
            p.drawPath(fs)

    def paint_overlay(self, p: QPainter) -> None:
        d = self.ctx.design
        drive = d.driveline.drive
        split = d.driveline.awd_front_split if drive == "awd" else (1.0 if drive == "fwd" else 0.0)
        self.label(p, QPointF(20, 28), t("e." + drive), THEME.c("accent"), 14, bold=True)
        self.label(p, QPointF(20, 52), f"{t('d.front_axle')} {split * 100:.0f}%   ·   {t('d.rear_axle')} {(1 - split) * 100:.0f}%",
                   THEME.c("dim"), 10, mono=True)


class DrivelinePage(Page):
    key = "driveline"
    view_keys = ["v.diff", "v.layout"]
    chart_keys = ["c.split"]

    def default_demo(self) -> dict[str, Any]:
        return {"radius": 25.0, "grip_l": 1.0, "speed": 30.0}

    @property
    def state(self) -> dict[str, Any]:
        return self.demo

    def spec(self) -> list[P]:
        return [
            P("group", label="pg.demo"),
            P("float", "demo.radius", 5, 999, 1, "m", 0, label="d.turn", part="spider"),
            P("float", "demo.grip_l", 0.0, 1.0, 0.01, "%", 0, label="d.grip_left", part="lsd", scale=100),
            P("float", "demo.speed", 5, 120, 1, "km/h", 0, label="d.speed"),
            P("group", label="pg.drive"),
            P("enum", "driveline.drive", options=["fwd", "rwd", "awd"], part="transfer"),
            P("float", "driveline.awd_front_split", 0.0, 1.0, 0.01, "%", 0, part="transfer", scale=100,
              when=lambda d: d.driveline.drive == "awd"),
            P("group", label="pg.diff"),
            P("enum", "driveline.differential", options=["open", "lsd", "torsen", "locked"], part="spider"),
            P("float", "driveline.lsd_preload", 0, 300, 5, "Nm", 0, part="lsd",
              when=lambda d: d.driveline.differential == "lsd"),
            P("float", "driveline.lsd_ramp", 0.0, 0.9, 0.01, "", 2, part="lsd",
              when=lambda d: d.driveline.differential == "lsd"),
            P("float", "driveline.torsen_bias", 1.5, 6.0, 0.1, "", 1, part="torsen",
              when=lambda d: d.driveline.differential == "torsen"),
            P("float", "transmission.final_drive", 2.0, 6.0, 0.01, "", 2, part="ring_gear"),
        ]

    def build(self) -> None:
        self.case_angle = 0.0
        self.wheel_l = 0.0
        self.wheel_r = 0.0
        self.spider = 0.0
        self.dw = 0.0
        self.v_l = self.v_r = 0.0
        self.split = C.DiffSplit(0, 0, 0)
        self.diff = DiffView(self.ctx, self)
        self.lay_v = LayoutView(self.ctx, self)
        self.views = [self.diff, self.lay_v]
        self.c_split = Chart(self.ctx, "lsd")
        self.charts = [self.c_split]

    def _compute(self) -> None:
        d = self.ctx.design
        v = float(self.demo["speed"]) / 3.6
        rad = float(self.demo["radius"])
        if rad >= 999:
            self.v_l = self.v_r = v
        else:
            self.v_l, self.v_r = C.corner_wheel_speeds(d, v, rad)
        tq = self.ctx.analysis.engine.peak_torque * d.transmission.gears[0] * d.transmission.final_drive
        if d.driveline.drive == "awd":
            tq *= (1 - d.driveline.awd_front_split)
        load = C.total_mass(d) * 9.81 / 4
        rw = C.wheel_radius(d)
        grip_full = C.tyre_mu(d, load) * load * rw
        self.split = C.differential_split(d, tq, grip_full * float(self.demo["grip_l"]), grip_full)

    def tick(self, dt: float) -> None:
        self._compute()
        rw = C.wheel_radius(self.ctx.design)
        wl = self.v_l / rw
        wr = self.v_r / rw
        k = 0.15
        if self.ctx.design.driveline.differential == "locked":
            wl = wr = (wl + wr) / 2
        self.wheel_l += wl * dt * k
        self.wheel_r += wr * dt * k
        self.case_angle += (wl + wr) / 2 * dt * k
        self.dw = wr - wl
        self.spider += self.dw * dt * k * 3
        self.refresh_views()

    def on_param(self, path: str, value: Any) -> None:
        self._compute()
        self.on_analysis()

    def on_analysis(self) -> None:
        d = self.ctx.design
        self._compute()
        load = C.total_mass(d) * 9.81 / 4
        rw = C.wheel_radius(d)
        grip_full = C.tyre_mu(d, load) * load * rw
        tq = self.ctx.analysis.engine.peak_torque * d.transmission.gears[0] * d.transmission.final_drive
        c = self.c_split
        c.clear()
        c.title = t("c.split") + " · 1. " + t("g.gear")
        c.xlabel, c.ylabel = t("d.grip_left") + " %", "kNm"
        orig = d.driveline.differential
        pal = {"open": "dim", "lsd": "accent2", "torsen": "warn", "locked": "bad"}
        xs = [k for k in range(0, 101, 2)]
        for kind in ("open", "lsd", "torsen", "locked"):
            d.driveline.differential = kind
            ys = [(lambda s: (s.left + s.right) / 1000)(C.differential_split(d, tq, grip_full * x / 100, grip_full))
                  for x in xs]
            c.series.append(Series(t("e." + kind), xs, ys, pal[kind], width=2.6 if kind == orig else 1.2,
                                   dash=kind != orig))
        d.driveline.differential = orig
        c.cursor_x = float(self.demo["grip_l"]) * 100
        self.refresh_views()

    def live_values(self, pid: str) -> list[tuple[str, str]]:
        if pid in ("spider", "lsd", "torsen", "side_gears"):
            return [("L", f"{self.split.left:.0f} Nm · {self.v_l * 3.6:.1f} km/h"),
                    ("R", f"{self.split.right:.0f} Nm · {self.v_r * 3.6:.1f} km/h"),
                    ("lock", f"{self.split.locked_fraction * 100:.0f} %")]
        return []
