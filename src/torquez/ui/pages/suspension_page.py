from __future__ import annotations

import math
from typing import Any

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QLinearGradient, QPainter, QPainterPath

from ...core import chassis as C
from ..gfx import car as K
from ..gfx import chassis as CH
from ..gfx import mesh as M
from ..gfx.mesh import R, T
from ..gfx.render import Node
from ..i18n import t
from ..page import Page
from ..theme import THEME
from ..views.car_draw import car_side, cog_point, draw_cog, wheel_centres
from ..views.scene3d import OrbitCanvas, RenderCanvas, studio
from ..widgets import Chart, P, Series, cpen, mix, pen


class LinkageView(OrbitCanvas):
    """One front corner moving through its travel."""

    YAW, PITCH, FOV = 62.0, 9.0, 24.0

    def _hub(self) -> tuple[float, float, float]:
        b = self.ctx.design.body
        return 0.0, b.track_front / 2, C.safe_tyre(self.ctx.design.tyres.front).diameter / 2

    def bounds(self):
        _, y, z = self._hub()
        return (0.0, y - 190, z + 145), 520.0

    def nodes(self):
        d = self.ctx.design
        w = self._hub()
        ps = self._pose = C.wishbone_pose(d, self.page.travel)
        ns = CH.front_corner(d, w, 1, self.page.travel, 0.0, self.page.phase * 0.4, pose=ps)
        ps0 = C.wishbone_pose(d, 0.0)
        dy = w[1] - ((ps0.lower_outer[0] + ps0.upper_outer[0]) / 2 + 110)
        dz = w[2] - ((ps0.lower_outer[1] + ps0.upper_outer[1]) / 2 - 40)

        def at(q: tuple[float, float], x: float = 0.0) -> tuple[float, float, float]:
            return (x, q[0] + dy, q[1] + dz)
        li, lo, ui, uo = at(ps.lower_inner), at(ps.lower_outer), at(ps.upper_inner), at(ps.upper_outer)
        mix_ = lambda a, b, u: tuple(p + (q - p) * u for p, q in zip(a, b))      # noqa: E731
        self._pts = {"la": mix_(li, lo, 0.35), "ua": mix_(uo, ui, 0.25), "sp": mix_(uo, ui, 0.75) if d.suspension.front_type == "macpherson" else (0, lo[1] - 160, lo[2] + 330),
                     "up": mix_(lo, uo, 0.45), "tr": (128, li[1] + 110, li[2] + 60)}
        # body side: strut tower and chassis rail
        ns.append(Node(("rail",), lambda: M.merge([M.rbox(620, 96, 120, 14, 5), M.xform(M.rbox(560, 60, 8, 6, 2), T(0, 0, 64))]), CH.BLACK_PAINT, T(0, li[1] - 74, li[2] + 4), "sprung"))
        if d.suspension.front_type == "macpherson":
            ns.append(Node(("tower", round(ui[1] - li[1])), lambda h=ui[2] - li[2] - 60, y=ui[1] - li[1] + 74: M.merge([
                M.xform(M.ring_extrude(M.circle(128, 48), M.circle(40, 48), 7, 2), T(0, y, h + 58)),
                M.xform(M.rbox(230, 8, h - 40, 4, 2), T(0, y - 128, h / 2 + 40)),
                M.xform(M.rbox(10, 128, h - 40, 4, 2), T(-112, y - 66, h / 2 + 40))]), CH.BLACK_PAINT, T(0, li[1] - 74, li[2] + 4), "sprung"))
        self._floor = w[2] - w[2] + (((ps.lower_outer[1] + ps.upper_outer[1]) - (ps0.lower_outer[1] + ps0.upper_outer[1])) / 2)
        return ns

    def look(self):
        return studio(floor=self._floor, reflect=0.10, car=K.text_only(self.ctx.design), light=(0.62, -0.50, 0.80))

    def paint_scene(self, p: QPainter) -> None:
        ns = self.nodes()
        self.shoot(p, ns, self.camera(), self.look())

    def paint_overlay(self, p: QPainter) -> None:
        pose = self._pose
        n = self._pts
        strut = self.ctx.design.suspension.front_type == "macpherson"
        for pid, pt, dx, dy in (("lower_arm", n["la"], -60, 46), ("strut" if strut else "upper_arm", n["ua"], -70, -30), ("spring", n["sp"], -80, -10), ("upright", n["up"], -90, 6),
                                ("tie_rod", n["tr"], -70, 26)):
            self.callout3d(p, pt, pid, dx, dy)
        d = self.ctx.design
        self.label(p, QPointF(20, 28), t("e." + d.suspension.front_type), THEME.c("accent"), 14, bold=True)
        rows = [(t("d.travel"), f"{pose.travel:+.0f} mm"), (t("p.static_camber"), f"{pose.camber:+.2f}°"),
                ("Δ track", f"{pose.track_change:+.1f} mm"),
                ("f_n", f"{C.corner_rates(d).natural_freq:.2f} Hz"),
                ("ζ", f"{C.corner_rates(d).damping_ratio:.2f}"),
                ("k_wheel", f"{C.corner_rates(d).spring / 1000:.1f} N/mm")]
        self.hud(p, self.width() - 214, 16, rows, title=t("g.values").upper(), width=198)


class QuarterCarView(RenderCanvas):
    """Sprung mass on spring and damper, wheel on its tyre, rolling over the road."""

    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-900, -1150, 1800, 1310))
        self.page = page

    def paint_scene(self, p: QPainter) -> None:
        run = self.page.run
        if not run.t:
            return
        d = self.ctx.design
        k = min(self.page.qi, len(run.t) - 1)
        sc = 4000.0       # displacements are drawn four times larger
        zw, zb = run.wheel[k] * sc, run.body[k] * sc
        x_now = float(self.page.demo["speed"]) / 3.6 * run.t[k]
        rt = C.safe_tyre(d.tyres.front).diameter / 2
        hub = rt + zw
        base = rt + 560 + zb
        ns = K.wheel_nodes(d, True, T(0, -60, hub), -1, x_now * 1000 / rt)
        ns += CH.coilover((0, 96, hub + 10), (0, 96, base + 8), 62, 6.4, 6.5, 0.5, 548.0)
        ns.append(Node(("qhub",), lambda: M.merge([M.xform(M.rbox(110, 190, 70, 14, 6), T(0, 10, 0)), M.xform(M.rbox(150, 60, 34, 10, 4), T(0, 96, 6))]), CH.ARM, T(0, 0, hub), "sprung"))

        def mass() -> np.ndarray:
            q = [M.xform(M.rbox(880, 330, 150, 26, 9), T(0, 60, 75)), M.xform(M.rbox(820, 300, 16, 20, 5), T(0, 60, 156))]
            q += [M.xform(M.bolt(30), T(sx * 380, 60 + sy * 110, 164)) for sx in (-1, 1) for sy in (-1, 1)]
            q += [M.xform(M.rbox(14, 336, 154, 4, 2), T(x, 60, 75)) for x in (-260, 260)]
            return M.merge(q)
        ns.append(Node(("qmass",), mass, K.paint(d), T(0, 0, base), "sprung"))
        # road: drawn first, the wheel stands in front of it
        road = QPainterPath()
        for j in range(-90, 91):
            y = -C.road_profile(self.page.demo["road"], x_now + j / 100.0) * sc
            (road.moveTo if j == -90 else road.lineTo)(QPointF(j * 10.0, y))
        edge = QPainterPath(road)
        road.lineTo(900, 170)
        road.lineTo(-900, 170)
        road.closeSubpath()
        g = QLinearGradient(0, -40, 0, 170)
        g.setColorAt(0, mix(THEME.c("panel2"), THEME.c("text"), 0.16))
        g.setColorAt(1, THEME.c("panel"))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(g)
        p.drawPath(road)
        p.save()
        p.setClipPath(road)
        p.setBrush(THEME.c("dim", 60))
        for j in range(150):                         # aggregate in the asphalt, moving with the road
            u = (j * 0.6180339887) % 1.0
            v = (j * 0.7548776662) % 1.0
            xx = ((u * 1800 - x_now * 1000) % 1800) - 900
            r = 3 + 6 * ((j * 0.5698402910) % 1.0)
            p.drawEllipse(QPointF(xx, -60 + v * 230), r, r * 0.7)
        p.restore()
        p.setPen(cpen(THEME.c("dim"), 2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(edge)
        self.add_hit(road, "road", p)
        self.ortho(p, ns, studio(car=K.text_only(d), light=(-0.40, -0.72, 0.80)), (1, 0, 0), (0, 0, 1), 760, focus=(0.0, 0.0, 480.0))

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


class RearAxleView(OrbitCanvas):
    """The rear axle seen from behind, both wheels, with the body rolling in a corner."""

    YAW, PITCH, FOV = 78.0, 10.0, 24.0

    def _axle(self) -> tuple[float, float]:
        b = self.ctx.design.body
        return b.front_overhang + b.wheelbase, C.safe_tyre(self.ctx.design.tyres.rear).diameter / 2

    def bounds(self):
        x, r = self._axle()
        return (x, 0.0, r + 150), self.ctx.design.body.width * 0.52

    def nodes(self):
        d = self.ctx.design
        x, r = self._axle()
        roll = T(0, 0, 80) @ R("x", -self.page.roll_deg) @ T(0, 0, -80)

        def on(px: float, py: float, pz: float) -> np.ndarray:
            return (roll @ np.array([px, py, pz, 1.0]))[:3]
        ns = CH.rear_axle(d, x, r, on, angle=self.page.phase * 0.5, twist=self.page.roll_deg * 1.6)
        ht = d.body.track_rear / 2
        ns += CH.arb(ht - 210, x + 190, r - 30, x + 40, r - 40, 9.5, roll, self.page.roll_deg * 5)
        b, sk = K.body_nodes(d, roll, 0.06, bd=self.body(d))
        self._sk = K.with_text(sk, d)
        return ns + b

    def look(self):
        return studio(floor=0.0, reflect=0.10, car=self._sk, light=(0.62, -0.42, 0.82))

    def paint_scene(self, p: QPainter) -> None:
        ns = self.nodes()
        self.shoot(p, ns, self.camera(), self.look())

    def paint_overlay(self, p: QPainter) -> None:
        d = self.ctx.design
        self.label(p, QPointF(20, 28), t("v.rear") + " · " + t("e." + d.suspension.rear_type), THEME.c("accent"), 14, bold=True)
        rows = [("a_y", f"{self.page.ay:+.2f} g"), ("roll", f"{self.page.roll_deg:+.2f}°"),
                ("°/g", f"{C.roll_gradient(d):.2f}"), ("f_n R", f"{C.corner_rates(d, False).natural_freq:.2f} Hz")]
        self.hud(p, self.width() - 214, 16, rows, title=t("g.values").upper(), width=198)


class BodyMotionView(RenderCanvas):
    """The whole car pitching under acceleration and braking, with the load moving between axles."""

    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-700, -2200, 6000, 2700))
        self.page = page

    def prepare(self) -> None:
        b = self.ctx.design.body
        self.scene = QRectF(-300, -b.height - 420, b.length + 600, b.height + 1080)

    def paint_scene(self, p: QPainter) -> None:
        d = self.ctx.design
        fc, rc, rf, rr = wheel_centres(d)
        car_side(self, p, d, self.page.phase * 2.0, pitch=self.page.pitch_deg)
        p.setPen(cpen(THEME.c("faint"), 1))
        p.drawLine(QPointF(-280, 0), QPointF(d.body.length + 280, 0))
        self.add_hit(draw_cog(p, cog_point(d), 40), "cog", p)
        loads = C.loads(d, 0.0, self.page.ax * 9.81)
        tot = loads.front + loads.rear
        for c, w in ((fc, loads.front), (rc, loads.rear)):
            h = 1100 * w / tot
            p.setPen(pen(THEME.c("accent"), 24))
            p.drawLine(QPointF(c.x(), 150), QPointF(c.x(), 150 + h * 0.5))
        self._l = (fc, rc, loads)

    def paint_overlay(self, p: QPainter) -> None:
        fc, rc, loads = self._l
        tot = loads.front + loads.rear
        for c, w in ((fc, loads.front), (rc, loads.rear)):
            q = self.map(c.x(), 120)
            self.label(p, QPointF(q.x(), q.y() - 14), f"{w / 9.81:,.0f} kg · {w / tot * 100:.0f}%".replace(",", " "),
                       THEME.c("accent"), 9, mono=True, align=Qt.AlignmentFlag.AlignHCenter, bg=True)
        d = self.ctx.design
        self.label(p, QPointF(20, 28), t("v.body_motion"), THEME.c("accent"), 14, bold=True)
        rows = [("a_x", f"{self.page.ax:+.2f} g"), ("pitch", f"{self.page.pitch_deg:+.2f}°"),
                ("pitch °/g", f"{C.pitch_gradient(d):.2f}"), ("roll °/g", f"{C.roll_gradient(d):.2f}")]
        self.hud(p, self.width() - 214, 16, rows, title=t("g.values").upper(), width=198)


class SuspensionPage(Page):
    key = "suspension"
    view_keys = ["v.geometry", "v.rear", "v.body_motion", "v.quarter"]
    chart_keys = ["c.quarter", "c.camber", "c.bumpsteer"]

    def default_demo(self) -> dict[str, Any]:
        return {"road": "bump", "speed": 30.0, "axle": "front", "amp": 70.0, "g": 0.8}

    def spec(self) -> list[P]:
        return [
            P("group", label="pg.demo"),
            P("enum", "demo.road", options=["bump", "pothole", "step", "washboard", "speed_hump"], label="d.road", part="road"),
            P("float", "demo.speed", 5, 120, 1, "km/h", 0, label="d.speed"),
            P("float", "demo.amp", 10, 100, 1, "mm", 0, label="d.travel", part="camber"),
            P("float", "demo.g", 0.1, 1.4, 0.05, "g", 2, label="d.g", part="arb"),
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
            P("float", "suspension.tie_rod_offset", -20, 20, 0.5, "mm", 1, part="bump_steer"),
        ]

    def build(self) -> None:
        self.phase = 0.0
        self.travel = 0.0
        self.qi = 0
        self.run = C.quarter_car(self.ctx.design, True, self.demo["road"], float(self.demo["speed"]))
        self.ay = 0.0
        self.ax = 0.0
        self.roll_deg = 0.0
        self.pitch_deg = 0.0
        self.link = LinkageView(self.ctx, self)
        self.rear = RearAxleView(self.ctx, self)
        self.motion = BodyMotionView(self.ctx, self)
        self.quarter = QuarterCarView(self.ctx, self)
        self.views = [self.link, self.rear, self.motion, self.quarter]
        self.c_q = Chart(self.ctx, "damper")
        self.c_cam = Chart(self.ctx, "camber")
        self.c_bs = Chart(self.ctx, "bump_steer")
        self.charts = [self.c_q, self.c_cam, self.c_bs]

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
        self.c_bs.cursor_x = self.travel
        g = float(self.demo.get("g", 0.8))
        self.ay = g * math.sin(self.phase * 0.8)
        self.ax = g * math.sin(self.phase * 0.6)
        self.roll_deg = C.roll_gradient(self.ctx.design) * self.ay
        self.pitch_deg = C.pitch_gradient(self.ctx.design) * self.ax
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
        if self.view_stack.currentIndex() == 3 and self.run.t:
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
        bs = C.bump_steer_curve(d)
        c = self.c_bs
        c.clear()
        c.title = t("c.bumpsteer")
        c.xlabel, c.ylabel = t("ax.travel"), "toe °"
        c.series = [Series("toe", [a for a, _ in bs], [b for _, b in bs], "accent", width=2.2)]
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
        if pid == "bump_steer":
            return [(f"{a:+.0f} mm", f"{b:+.3f}°") for a, b in C.bump_steer_curve(d, -80, 80, 5)]
        if pid == "camber":
            return [(f"{a:+.0f} mm", f"{b:+.2f}°") for a, b in C.camber_curve(d, -80, 80, 5)]
        return []
