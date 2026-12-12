from __future__ import annotations

import math
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainter, QPainterPath

from ...core import chassis as C
from ..i18n import t
from ..page import Page
from ..theme import THEME
from ..widgets import Canvas, Chart, P, Series, cpen, mix, pen, stroker_path


def spring_path(a: QPointF, b: QPointF, coils: int, width: float) -> QPainterPath:
    dx, dy = b.x() - a.x(), b.y() - a.y()
    ln = math.hypot(dx, dy) or 1
    nx, ny = -dy / ln, dx / ln
    path = QPainterPath()
    path.moveTo(a)
    for k in range(1, coils * 2 + 1):
        u = k / (coils * 2 + 1)
        s = 1 if k % 2 else -1
        path.lineTo(a.x() + dx * u + nx * width * s, a.y() + dy * u + ny * width * s)
    path.lineTo(b)
    return path


class LinkageView(Canvas):
    """Front view of the front-left corner: arms, upright, wheel, spring/damper, moving through travel."""

    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-200, -1100, 1300, 1260))
        self.page = page

    def prepare(self) -> None:
        h = self.ctx.design.body.track_front / 2
        self.scene = QRectF(h - 1150, -1100, 1500, 1280)

    def paint_scene(self, p: QPainter) -> None:
        d = self.ctx.design
        s = d.suspension
        travel = self.page.travel
        pose = C.wishbone_pose(d, travel)
        flip = lambda q: QPointF(q[0], -q[1])  # noqa: E731
        lo, uo, li, ui = flip(pose.lower_outer), flip(pose.upper_outer), flip(pose.lower_inner), flip(pose.upper_inner)
        tyre = C.safe_tyre(d.tyres.front)
        R = tyre.diameter / 2
        W = tyre.width
        # wheel attached to the upright, tilted by camber
        cam = math.radians(pose.camber)
        hub = QPointF(lo.x() + 120 * math.cos(cam), lo.y() - (R - 150 - travel * 0) - 0)
        hub = QPointF((lo.x() + uo.x()) / 2 + 110, (lo.y() + uo.y()) / 2 + 40)
        p.save()
        p.translate(hub)
        p.rotate(-pose.camber)
        wheel = QPainterPath()
        wheel.addRoundedRect(QRectF(-W / 2, -R, W, 2 * R), 40, 40)
        rim = QPainterPath()
        rim.addRect(QRectF(-W / 2 + 20, -tyre.rim * 25.4 / 2, W - 40, tyre.rim * 25.4))
        p.setPen(cpen(THEME.c("line"), 1))
        p.setBrush(THEME.c("rubber"))
        p.drawPath(wheel.subtracted(rim))
        p.setBrush(mix(THEME.c("metal"), THEME.c("canvas"), 0.3))
        p.drawPath(rim)
        self.add_hit(wheel.subtracted(rim), "camber", p)
        p.setPen(cpen(THEME.c("faint"), 1, Qt.PenStyle.DashLine))
        p.drawLine(QPointF(0, -R - 80), QPointF(0, R + 80))
        p.restore()
        # ground under the tyre follows the travel
        ground_y = hub.y() + R
        p.setPen(cpen(THEME.c("faint"), 1))
        p.drawLine(QPointF(hub.x() - 500, ground_y), QPointF(hub.x() + 500, ground_y))
        # body side (chassis) block
        ch = QPainterPath()
        ch.addRect(QRectF(li.x() - 260, -1050, 220, 1050 - 60))
        p.setBrush(mix(THEME.c("cast"), THEME.c("canvas"), 0.3))
        p.setPen(cpen(THEME.c("line"), 1))
        p.drawPath(ch)
        self.add_hit(ch, "sprung", p)
        # arms
        la = QPainterPath()
        la.moveTo(li)
        la.lineTo(lo)
        p.setPen(pen(THEME.c("metal"), 22))
        p.drawPath(la)
        self.add_hit(stroker_path(la, 30), "lower_arm", p)
        # upright
        up = QPainterPath()
        up.moveTo(lo)
        up.lineTo(uo)
        p.setPen(pen(THEME.c("metal_dark"), 28))
        p.drawPath(up)
        self.add_hit(stroker_path(up, 34), "upright", p)
        if s.front_type == "macpherson":
            top = ui
            st = QPainterPath()
            st.moveTo(uo)
            st.lineTo(top)
            p.setPen(pen(THEME.c("metal"), 34))
            p.drawPath(st)
            self.add_hit(stroker_path(st, 40), "strut", p)
            mid = QPointF((uo.x() + top.x()) / 2, (uo.y() + top.y()) / 2)
            sp = spring_path(QPointF(mid.x() + (top.x() - mid.x()) * 0.1, mid.y() + (top.y() - mid.y()) * 0.1), top, 7, 60)
            p.setPen(pen(THEME.c("accent2"), 7))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(sp)
            self.add_hit(stroker_path(sp, 120), "spring", p)
        else:
            ua = QPainterPath()
            ua.moveTo(ui)
            ua.lineTo(uo)
            p.setPen(pen(THEME.c("metal"), 18))
            p.drawPath(ua)
            self.add_hit(stroker_path(ua, 30), "upper_arm", p)
            # coil-over from the lower arm to the body
            base = QPointF(li.x() + (lo.x() - li.x()) * 0.7, li.y() + (lo.y() - li.y()) * 0.7)
            topm = QPointF(base.x() - 60, -760)
            sp = spring_path(base, topm, 8, 55)
            p.setPen(pen(THEME.c("accent2"), 7))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(sp)
            self.add_hit(stroker_path(sp, 120), "spring", p)
            dm = QPainterPath()
            dm.moveTo(base)
            dm.lineTo(topm)
            p.setPen(pen(THEME.c("warn"), 14))
            p.drawPath(dm)
            self.add_hit(stroker_path(dm, 16), "damper", p)
        # joints
        for q in (li, lo, uo, ui):
            p.setPen(cpen(THEME.c("line"), 1))
            p.setBrush(THEME.c("canvas"))
            p.drawEllipse(q, 16, 16)
        # instant centre (extensions of the arms)
        if s.front_type != "macpherson":
            p.setPen(cpen(THEME.c("faint"), 1, Qt.PenStyle.DotLine))
            for a_, b_ in ((li, lo), (ui, uo)):
                dx, dy = a_.x() - b_.x(), a_.y() - b_.y()
                p.drawLine(b_, QPointF(b_.x() + dx * 4, b_.y() + dy * 4))
        self._pose = pose
        self._hub = hub

    def paint_overlay(self, p: QPainter) -> None:
        pose = self._pose
        d = self.ctx.design
        self.label(p, QPointF(20, 28), t("e." + d.suspension.front_type), THEME.c("accent"), 14, bold=True)
        rows = [(t("d.travel"), f"{pose.travel:+.0f} mm"), (t("p.static_camber"), f"{pose.camber:+.2f}°"),
                ("Δ track", f"{pose.track_change:+.1f} mm"),
                ("f_n", f"{C.corner_rates(d).natural_freq:.2f} Hz"),
                ("ζ", f"{C.corner_rates(d).damping_ratio:.2f}"),
                ("k_wheel", f"{C.corner_rates(d).spring / 1000:.1f} N/mm")]
        self.hud(p, self.width() - 214, 16, rows, title=t("g.values").upper(), width=198)


class QuarterCarView(Canvas):
    """Sprung mass on spring+damper, unsprung mass on the tyre spring, rolling over the road."""

    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-900, -1100, 1800, 1300))
        self.page = page

    def paint_scene(self, p: QPainter) -> None:
        run = self.page.run
        i = self.page.qi
        if not run.t:
            return
        k = min(i, len(run.t) - 1)
        sc = 4000.0       # exaggerate displacement on screen (m -> mm * 4)
        run.road[k] * sc
        zw = run.wheel[k] * sc
        zb = run.body[k] * sc
        v = float(self.page.demo["speed"]) / 3.6
        x_now = v * run.t[k]
        # road profile scrolling under the wheel
        road = QPainterPath()
        first = True
        for j in range(-90, 91):
            xx = j * 10.0
            xm = x_now + xx / 1000.0 * 1.0
            from ...core.chassis import road_profile
            y = -road_profile(self.page.demo["road"], xm) * sc
            pt = QPointF(xx * 1.0, y)
            if first:
                road.moveTo(pt)
                first = False
            else:
                road.lineTo(pt)
        road.lineTo(900, 160)
        road.lineTo(-900, 160)
        road.closeSubpath()
        p.setPen(cpen(THEME.c("faint"), 1.2))
        p.setBrush(THEME.c("panel2"))
        p.drawPath(road)
        self.add_hit(road, "road", p)
        # tyre (spring)
        wy = -260 - zw
        tyre = QPainterPath()
        tyre.addEllipse(QPointF(0, wy), 250, 250)
        p.setPen(cpen(THEME.c("line"), 1))
        p.setBrush(THEME.c("rubber"))
        p.drawPath(tyre)
        self.add_hit(tyre, "tyre_spring", p)
        p.setBrush(THEME.c("metal"))
        p.drawEllipse(QPointF(0, wy), 150, 150)
        # unsprung block
        um = QPainterPath()
        um.addRoundedRect(QRectF(-170, wy - 40, 340, 80), 10, 10)
        p.setBrush(THEME.c("metal_dark"))
        p.drawPath(um)
        self.add_hit(um, "sprung", p)
        # sprung mass
        by = -900 - zb
        body = QPainterPath()
        body.addRoundedRect(QRectF(-420, by - 120, 840, 240), 12, 12)
        p.setBrush(THEME.c("accent"))
        p.drawPath(body)
        self.add_hit(body, "sprung", p)
        # spring and damper between them
        sp = spring_path(QPointF(-110, wy - 40), QPointF(-110, by + 120), 9, 45)
        p.setPen(pen(THEME.c("accent2"), 9))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(sp)
        self.add_hit(stroker_path(sp, 100), "spring", p)
        top_y = by + 120
        bot_y = wy - 40
        mid = (top_y + bot_y) / 2
        cyl = QPainterPath()
        cyl.addRect(QRectF(80, mid, 70, bot_y - mid))
        rod = QPainterPath()
        rod.addRect(QRectF(106, top_y, 18, mid - top_y + 40))
        p.setPen(cpen(THEME.c("line"), 1))
        p.setBrush(THEME.c("warn"))
        p.drawPath(cyl)
        p.setBrush(THEME.c("metal"))
        p.drawPath(rod)
        self.add_hit(cyl.united(rod), "damper", p)

    def paint_overlay(self, p: QPainter) -> None:
        run = self.page.run
        if not run.t:
            return
        k = min(self.page.qi, len(run.t) - 1)
        self.label(p, QPointF(20, 28), t("e." + self.page.demo["road"]) + f" · {self.page.demo['speed']:.0f} km/h",
                   THEME.c("accent"), 14, bold=True)
        self.label(p, QPointF(20, 52), "× 4", THEME.c("dim"), 9, mono=True)
        rows = [("t", f"{run.t[k]:.3f} s"), ("z_road", f"{run.road[k] * 1000:+.1f} mm"),
                ("z_wheel", f"{run.wheel[k] * 1000:+.1f} mm"), ("z_body", f"{run.body[k] * 1000:+.1f} mm"),
                ("a_body", f"{run.body_acc[k] / 9.81:+.2f} g"), ("ΔF_tyre", f"{run.tyre_load[k]:+.0f} N")]
        self.hud(p, self.width() - 214, 16, rows, title=t("g.values").upper(), width=198)


class SuspensionPage(Page):
    key = "suspension"
    view_keys = ["v.geometry", "v.quarter"]
    chart_keys = ["c.quarter", "c.camber"]

    def default_demo(self) -> dict[str, Any]:
        return {"road": "bump", "speed": 30.0, "axle": "front", "amp": 70.0}

    def spec(self) -> list[P]:
        return [
            P("group", label="pg.demo"),
            P("enum", "demo.road", options=["bump", "pothole", "step", "washboard", "speed_hump"], label="d.road", part="road"),
            P("float", "demo.speed", 5, 120, 1, "km/h", 0, label="d.speed"),
            P("float", "demo.amp", 10, 100, 1, "mm", 0, label="d.travel", part="camber"),
            P("group", label="pg.linkage"),
            P("enum", "suspension.front_type", options=["macpherson", "double_wishbone"], part="strut"),
            P("enum", "suspension.rear_type", options=["torsion_beam", "multilink", "double_wishbone", "macpherson"], part="sprung"),
            P("float", "suspension.upper_arm", 150, 450, 1, "mm", 0, part="upper_arm",
              when=lambda d: d.suspension.front_type != "macpherson"),
            P("float", "suspension.lower_arm", 250, 550, 1, "mm", 0, part="lower_arm"),
            P("float", "suspension.upright", 180, 420, 1, "mm", 0, part="upright"),
            P("group", label="pg.springs"),
            P("float", "suspension.spring_front", 10, 200, 0.5, "N/mm", 1, part="spring"),
            P("float", "suspension.spring_rear", 10, 200, 0.5, "N/mm", 1, part="spring"),
            P("float", "suspension.motion_ratio_front", 0.5, 1.1, 0.01, "", 2, part="spring"),
            P("float", "suspension.motion_ratio_rear", 0.5, 1.1, 0.01, "", 2, part="spring"),
            P("float", "suspension.damper_front", 500, 9000, 50, "N·s/m", 0, part="damper"),
            P("float", "suspension.damper_rear", 500, 9000, 50, "N·s/m", 0, part="damper"),
            P("float", "suspension.unsprung_front", 15, 90, 1, "kg", 0, part="sprung"),
            P("float", "suspension.unsprung_rear", 15, 90, 1, "kg", 0, part="sprung"),
            P("float", "suspension.tyre_rate", 150, 400, 5, "N/mm", 0, part="tyre_spring"),
            P("group", label="pg.arb"),
            P("float", "suspension.arb_front", 0, 80, 0.5, "N/mm", 1, part="arb"),
            P("float", "suspension.arb_rear", 0, 80, 0.5, "N/mm", 1, part="arb"),
            P("group", label="pg.alignment"),
            P("float", "suspension.static_camber", -4, 1, 0.05, "°", 2, part="camber"),
            P("float", "suspension.caster", 0, 12, 0.1, "°", 1, part="camber"),
            P("float", "suspension.toe_front", -0.5, 0.5, 0.01, "°", 2, part="tie_rod"),
        ]

    def build(self) -> None:
        self.phase = 0.0
        self.travel = 0.0
        self.qi = 0
        self.run = C.quarter_car(self.ctx.design, True, self.demo["road"], float(self.demo["speed"]))
        self.link = LinkageView(self.ctx, self)
        self.quarter = QuarterCarView(self.ctx, self)
        self.views = [self.link, self.quarter]
        self.c_q = Chart(self.ctx, "damper")
        self.c_cam = Chart(self.ctx, "camber")
        self.charts = [self.c_q, self.c_cam]

    def _rerun(self) -> None:
        self.run = C.quarter_car(self.ctx.design, True, self.demo["road"], float(self.demo["speed"]))

    def on_param(self, path: str, value: Any) -> None:
        if path in ("demo.road", "demo.speed"):
            self._rerun()
            self.qi = 0
            self.on_analysis()

    def on_design(self) -> None:
        self._rerun()
        self.on_analysis()

    def tick(self, dt: float) -> None:
        self.phase += dt * 1.2
        self.travel = float(self.demo["amp"]) * math.sin(self.phase)
        if self.run.t:
            step = self.run.t[1] - self.run.t[0]
            self.qi = (self.qi + max(1, int(round(dt * 0.6 / step)))) % len(self.run.t)
            self.c_q.cursor_x = self.run.t[self.qi]
        self.c_cam.cursor_x = self.travel
        self.refresh_views()

    def step(self, n: int) -> None:
        self.qi = (self.qi + n) % max(1, len(self.run.t))
        self.phase += n * 0.05
        self.travel = float(self.demo["amp"]) * math.sin(self.phase)
        self.refresh_views()

    def restart(self) -> None:
        self.qi = 0
        self.phase = 0.0
        self.refresh_views()

    def scrub(self, u: float) -> None:
        self.qi = int(u * (len(self.run.t) - 1))
        self.phase = u * 2 * math.pi
        self.travel = float(self.demo["amp"]) * math.sin(self.phase)
        self.refresh_views()

    def progress(self) -> tuple[float, str]:
        if self.view_stack.currentIndex() == 1 and self.run.t:
            return self.qi / max(1, len(self.run.t) - 1), f"t {self.run.t[self.qi]:.3f} s"
        return (self.phase % (2 * math.pi)) / (2 * math.pi), f"{t('d.travel')} {self.travel:+.0f} mm"

    def on_analysis(self) -> None:
        r = self.run
        c = self.c_q
        c.clear()
        c.title = t("c.quarter")
        c.xlabel, c.ylabel = t("ax.s"), "mm"
        c.series = [Series(t("d.road"), r.t, [v * 1000 for v in r.road], "faint", width=1.4, dash=True),
                    Series("wheel", r.t, [v * 1000 for v in r.wheel], "accent2", width=1.6),
                    Series("body", r.t, [v * 1000 for v in r.body], "accent", width=2.2)]
        cc = C.camber_curve(self.ctx.design)
        c = self.c_cam
        c.clear()
        c.title = t("c.camber") + " · " + t("e." + self.ctx.design.suspension.front_type)
        c.xlabel, c.ylabel = t("ax.travel"), "°"
        c.series = [Series(t("p.static_camber"), [a for a, _ in cc], [b for _, b in cc], "accent", width=2.2)]
        d = self.ctx.design
        orig = d.suspension.front_type
        other = "double_wishbone" if orig == "macpherson" else "macpherson"
        d.suspension.front_type = other
        cc2 = C.camber_curve(d)
        d.suspension.front_type = orig
        c.series.append(Series(t("e." + other), [a for a, _ in cc2], [b for _, b in cc2], "dim", width=1.2, dash=True))
        self.refresh_views()

    def live_values(self, pid: str) -> list[tuple[str, str]]:
        d = self.ctx.design
        f = C.corner_rates(d, True)
        r = C.corner_rates(d, False)
        if pid in ("spring", "damper", "sprung", "tyre_spring", "arb"):
            return [("f_n F / R", f"{f.natural_freq:.2f} / {r.natural_freq:.2f} Hz"),
                    ("ζ F / R", f"{f.damping_ratio:.2f} / {r.damping_ratio:.2f}"),
                    ("hop F / R", f"{f.wheel_hop:.1f} / {r.wheel_hop:.1f} Hz"),
                    ("roll", f"{C.roll_gradient(d):.2f} °/g"),
                    ("balance", f"{C.understeer_balance(d):+.3f}")]
        if pid == "camber":
            return [(f"{a:+.0f} mm", f"{b:+.2f}°") for a, b in C.camber_curve(d, -80, 80, 5)]
        return []
