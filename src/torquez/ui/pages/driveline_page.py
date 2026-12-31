from __future__ import annotations

from typing import Any

import numpy as np
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QPainter

from ...core import chassis as C
from ..gfx import car as K
from ..gfx import chassis as CH
from ..gfx import drive as DR
from ..gfx import mesh as M
from ..gfx.mesh import S, T
from ..gfx.render import Mat, Node
from ..i18n import t
from ..page import Page
from ..theme import THEME
from ..views.scene3d import OrbitCanvas, studio
from ..widgets import Chart, P, Series


YW = 440.0         # half distance between the wheels in the differential view (shortened axle)


class DiffView(OrbitCanvas):
    """Final drive and differential, opened, between two half-shafts and wheels."""

    YAW, PITCH, FOV = 62.0, 24.0, 22.0

    def bounds(self):
        return (-30.0, 0.0, -6.0), 330.0

    def nodes(self):
        g = self.page
        d = self.ctx.design
        base = np.eye(4)
        ns = DR.diff_nodes(d, g.case_angle, g.spider if abs(g.dw) > 0.02 else 0.0, (g.wheel_l, g.wheel_r), base)
        for s, a in ((-1, g.wheel_l), (1, g.wheel_r)):
            ns += DR.halfshaft_nodes((0, s * 112, 0), (0, s * (YW - 36), 0), a, 31, 12, 0.35)
            m = T(0, s * YW, 0) @ S(0.44, 0.44, 0.44)
            ns += K.wheel_nodes(d, False, m, s, a)
        if float(g.demo["grip_l"]) < 0.5:
            ns.append(Node(("ice",), lambda: M.extrude(M.rounded_rect(420, 190, 60, 10), 5, 2), Mat((0.25, 0.55, 0.75), 0.1, 0.04, 1.0), T(0, -YW, self._floor() - 1), "contact"))
        return ns

    def _floor(self) -> float:
        return -C.safe_tyre(self.ctx.design.tyres.rear).diameter * 0.22

    def look(self):
        return studio(floor=self._floor(), reflect=0.12, hatch=8.0, car=K.text_only(self.ctx.design))

    def paint_overlay(self, p: QPainter) -> None:
        sp = self.page.split
        s = self.page.state
        d = self.ctx.design
        self.label(p, QPointF(20, 28), t("e." + d.driveline.differential) + " · " + t("mod.driveline"),
                   THEME.c("accent"), 14, bold=True)
        rl, rr = self.project((0, -YW, -170), (0, YW, -170))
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


class LayoutView(OrbitCanvas):
    """The running gear: which wheels are driven and how torque is shared."""

    YAW, PITCH, FOV = -48.0, 34.0, 24.0

    def bounds(self):
        b = self.ctx.design.body
        return (b.length * 0.50, 0.0, 240.0), b.length * 0.345

    def nodes(self):
        a = self.page.case_angle
        return CH.running_gear(self.ctx.design, a * 400, a, flow=0.75)

    def look(self):
        return studio(floor=0.0, reflect=0.12, car=K.text_only(self.ctx.design))

    def paint_overlay(self, p: QPainter) -> None:
        d = self.ctx.design
        drive = d.driveline.drive
        split = d.driveline.awd_front_split if drive == "awd" else (1.0 if drive == "fwd" else 0.0)
        self.label(p, QPointF(20, 28), t("e." + drive), THEME.c("accent"), 14, bold=True)
        self.label(p, QPointF(20, 52), f"{t('d.front_axle')} {split * 100:.0f}%   ·   {t('d.rear_axle')} {(1 - split) * 100:.0f}%",
                   THEME.c("dim"), 10, mono=True)
        b = d.body
        for x, y, share in ((b.front_overhang, b.track_front / 2, split), (b.front_overhang + b.wheelbase, b.track_rear / 2, 1 - split)):
            if share > 0.001:
                for q in self.project((x, -y, 760), (x, y, 760)):
                    self.label(p, q, f"{share * 50:.0f}%", THEME.c("accent"), 11, mono=True, bold=True, align=Qt.AlignmentFlag.AlignHCenter, bg=True)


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
