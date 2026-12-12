from __future__ import annotations

import bisect
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QHBoxLayout, QHeaderView, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

from ..i18n import t
from ..page import Page
from ..theme import THEME
from ..views.car_draw import draw_car_side
from ..widgets import Canvas, Chart, Dial, P, Series, cpen


class TrackView(Canvas):
    """The car running down a straight, the camera following it, distance markers passing by."""

    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-2200, -2000, 9000, 2500))
        self.page = page
        self.allow_zoom = False

    def paint_scene(self, p: QPainter) -> None:
        d = self.ctx.design
        f = self.page.frame()
        x = f.x * 1000 if f else 0.0
        b = d.body
        # markers every 25 m relative to the car
        p.setPen(cpen(THEME.c("line"), 1))
        base = x - 3000
        m0 = int(base // 25000) * 25000
        for k in range(8):
            mx = m0 + k * 25000
            sx = mx - x
            if -3500 <= sx <= 8500:
                p.setPen(cpen(THEME.c("accent") if mx in (0, 402336 // 1000 * 1000) else THEME.c("faint"), 1))
                p.drawLine(QPointF(sx, 0), QPointF(sx, 400))
        # dashes moving under the car
        p.setPen(cpen(THEME.c("faint"), 2))
        off = -(x % 4000)
        for k in range(-2, 6):
            xx = off + k * 4000
            p.drawLine(QPointF(xx, 260), QPointF(xx + 2000, 260))
        p.save()
        p.translate(0, 0)
        ang = (f.x * 1000 / (b.height * 0.3)) if f else 0.0
        draw_car_side(p, d, self, ang)
        p.restore()
        # wheelspin smoke
        if f and f.slip:
            from ..views.car_draw import wheel_centres
            fc, rc, rf, rr = wheel_centres(d)
            c = fc if d.driveline.drive == "fwd" else rc
            p.setPen(cpen(THEME.c("dim", 40), 1))
            p.setBrush(THEME.c("dim", 60))
            for k in range(7):
                p.drawEllipse(QPointF(c.x() + 500 + k * 220, -200 - (k % 3) * 120), 180 + k * 30, 140 + k * 20)

    def paint_overlay(self, p: QPainter) -> None:
        f = self.page.frame()
        if not f:
            return
        self.label(p, QPointF(20, 28), f"{f.t:6.2f} s   ·   {f.x:7.1f} m", THEME.c("text"), 15, bold=True, mono=True)
        tags = []
        if f.slip:
            tags.append((t("r.wheelspin"), THEME.c("bad")))
        if f.shifting:
            tags.append((t("r.shift"), THEME.c("warn")))
        x = 20
        for txt, col in tags:
            r = self.label(p, QPointF(x, 56), txt, col, 10, bold=True, bg=True)
            x = r.right() + 16
        rows = [("v", f"{f.v * 3.6:6.1f} km/h"), ("a", f"{f.a / 9.81:+5.2f} g"), (t("r.gear"), f"{f.gear}"),
                ("rpm", f"{f.rpm:6.0f}"), ("T", f"{f.torque:5.0f} Nm"), ("F", f"{f.drive_force / 1000:5.2f} kN"),
                ("F_drag", f"{f.drag:5.0f} N"), ("Fz F/R", f"{f.load_front / 1000:.1f} / {f.load_rear / 1000:.1f} kN")]
        self.hud(p, self.width() - 214, 16, rows, title=t("g.values").upper(), width=198)


class TrackPanel(QWidget):
    def __init__(self, ctx, page) -> None:
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.track = TrackView(ctx, page)
        lay.addWidget(self.track, 3)
        row = QHBoxLayout()
        row.setContentsMargins(10, 6, 10, 6)
        e = ctx.design.engine
        self.speedo = Dial("km/h", 320, "km/h")
        self.tacho = Dial("rpm ×1000", 9000, "rpm", red=e.redline, major=1000, scale=1000)
        self.speedo.setMinimumSize(190, 190)
        self.tacho.setMinimumSize(190, 190)
        row.addStretch(1)
        row.addWidget(self.tacho)
        row.addSpacing(20)
        row.addWidget(self.speedo)
        row.addStretch(1)
        lay.addLayout(row, 2)
        self.partClicked = self.track.partClicked

    def update(self) -> None:   # noqa: D401 - refresh children
        self.track.update()
        self.speedo.update()
        self.tacho.update()
        super().update()


class PerformancePage(Page):
    key = "performance"
    view_keys = []
    chart_keys = ["c.speedtime", "c.rpmtime", "c.results"]

    def default_demo(self) -> dict[str, Any]:
        return {}

    def spec(self) -> list[P]:
        return [
            P("group", label="pg.gearbox"),
            P("enum", "transmission.kind", options=["manual", "dct", "automatic"], part="dct"),
            P("float", "transmission.launch_rpm", 1000, 8000, 50, "rpm", 0, part="launch"),
            P("float", "transmission.shift_rpm", 2500, 12000, 50, "rpm", 0, part="gearchart"),
            P("float", "transmission.shift_time", 0.02, 1.0, 0.01, "s", 2, part="synchro"),
            P("float", "transmission.final_drive", 2.0, 6.0, 0.01, "", 2, part="ring_gear"),
            P("group", label="pg.drive"),
            P("enum", "driveline.drive", options=["fwd", "rwd", "awd"], part="transfer"),
            P("enum", "tyres.compound", options=["eco", "street", "sport", "semi_slick", "winter"], part="tread"),
            P("group", label="pg.mass"),
            P("float", "body.curb_mass", 600, 3500, 5, "kg", 0, part="car"),
            P("float", "body.cog_height", 300, 900, 5, "mm", 0, part="cog"),
            P("float", "aero.cd", 0.18, 0.60, 0.005, "", 3, part="drag"),
        ]

    def build(self) -> None:
        self.t = 0.0
        self.panel = TrackPanel(self.ctx, self)
        self.views = [self.panel]
        self.c_v = Chart(self.ctx, "track")
        self.c_rpm = Chart(self.ctx, "tacho")
        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.horizontalHeader().setVisible(False)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.charts = [self.c_v, self.c_rpm, self.table]

    def frames(self):
        return self.ctx.analysis.report.run.frames

    def frame(self):
        fr = self.frames()
        if not fr:
            return None
        ts = self._ts
        i = min(bisect.bisect_left(ts, self.t), len(fr) - 1)
        return fr[i]

    def _end(self) -> float:
        r = self.ctx.analysis.report.run
        return max(r.quarter_time + 3.0, min(r.km_time or 40.0, 40.0))

    def tick(self, dt: float) -> None:
        self.t += dt * 2.0
        if self.t > self._end():
            self.t = 0.0
        self._sync()

    def step(self, n: int) -> None:
        self.t = max(0.0, self.t + n * 0.05)
        self._sync()

    def restart(self) -> None:
        self.t = 0.0
        self._sync()

    def scrub(self, u: float) -> None:
        self.t = u * self._end()
        self._sync()

    def progress(self) -> tuple[float, str]:
        f = self.frame()
        v = f.v * 3.6 if f else 0.0
        return self.t / self._end(), f"t {self.t:5.2f} s · {v:5.1f} km/h"

    def _sync(self) -> None:
        f = self.frame()
        if f:
            self.panel.speedo.value = f.v * 3.6
            self.panel.tacho.value = f.rpm
            self.panel.tacho.sub = f"{f.gear}"
        self.c_v.cursor_x = self.t
        self.c_rpm.cursor_x = self.t
        self.refresh_views()
        self.panel.update()

    def on_analysis(self) -> None:
        fr = self.frames()
        self._ts = [f.t for f in fr]
        r = self.ctx.analysis.report
        run = r.run
        e = self.ctx.design.engine
        self.panel.tacho.red = e.redline
        self.panel.tacho.vmax = max(7000, (int(e.redline / 1000) + 1) * 1000)
        self.panel.speedo.vmax = max(200, (int(run.top_speed / 40) + 1) * 40)
        end = self._end()
        c = self.c_v
        c.clear()
        c.title = t("c.speedtime")
        c.xlabel, c.ylabel = t("ax.s"), t("ax.kmh")
        c.xrange = (0, end)
        c.series = [Series("v", [f.t for f in fr], [f.v * 3.6 for f in fr], "accent", width=2.2)]
        c.marks = [(run.t_0_100, "100"), (run.quarter_time, "402 m")]
        if run.t_0_200:
            c.marks.append((run.t_0_200, "200"))
        c = self.c_rpm
        c.clear()
        c.title = t("c.rpmtime")
        c.xlabel, c.ylabel, c.y2label = t("ax.s"), "rpm", t("r.gear")
        c.xrange = (0, end)
        c.series = [Series("rpm", [f.t for f in fr], [f.rpm for f in fr], "accent2", width=1.8),
                    Series(t("r.gear"), [f.t for f in fr], [f.gear for f in fr], "warn", axis=1, width=1.4, step=True)]
        c.y2range = (0, len(self.ctx.design.transmission.gears) + 1)
        rows = [
            (t("r.0_60"), f"{run.t_0_60:.2f} s"), (t("r.0_100"), f"{run.t_0_100:.2f} s"),
            (t("r.0_200"), f"{run.t_0_200:.2f} s" if run.t_0_200 else "—"),
            (t("r.80_120"), f"{run.t_80_120:.2f} s" if run.t_80_120 else "—"),
            (t("r.quarter"), f"{run.quarter_time:.2f} s @ {run.quarter_speed:.0f} km/h"),
            (t("r.km"), f"{run.km_time:.2f} s" if run.km_time else "—"),
            (t("r.vmax"), f"{run.top_speed:.0f} km/h ({run.top_speed_gear}.)"),
            (t("r.vmax_by"), t("r." + run.top_limited_by)),
            (t("r.stop"), f"{r.brakes.stop_100:.1f} m"),
            (t("r.skid"), f"{r.cornering.skidpad_g:.2f} g"), (t("r.skid200"), f"{r.cornering.g_at_200:.2f} g"),
            (t("r.roll"), f"{r.cornering.roll_deg:.1f}°"), (t("r.balance"), t("r." + r.cornering.balance)),
            (t("r.cruise90"), f"{r.cruise_90.l_per_100:.1f} L/100 km"),
            (t("r.cruise120"), f"{r.cruise_120.l_per_100:.1f} L/100 km"),
            (t("st.ptw"), f"{self.ctx.power(r.power_to_weight)[0]:.0f} {self.ctx.power(1)[1]}/t"),
        ]
        self.table.setRowCount(len(rows))
        for i, (a, b) in enumerate(rows):
            self.table.setItem(i, 0, QTableWidgetItem(a))
            it = QTableWidgetItem(b)
            it.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.table.setItem(i, 1, it)
        self._sync()

    def live_values(self, pid: str) -> list[tuple[str, str]]:
        run = self.ctx.analysis.report.run
        return [(t("r.0_100"), f"{run.t_0_100:.2f} s"), (t("r.quarter"), f"{run.quarter_time:.2f} s"),
                (t("r.vmax"), f"{run.top_speed:.0f} km/h")]
