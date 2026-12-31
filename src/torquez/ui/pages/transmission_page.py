from __future__ import annotations

import math
from typing import Any

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QPainter, QPainterPath

from ...core import chassis as C
from ...core import engine as E
from ..gfx import drive as DR
from ..i18n import t
from ..page import Page
from ..theme import THEME
from ..views.scene3d import OrbitCanvas, studio
from ..widgets import Chart, P, Series, cpen

K0 = 1.45          # constant-mesh pair ratio (input -> countershaft)


class GearboxCutaway(OrbitCanvas):
    """Three-shaft gearbox behind its clutch, the casing opened along the shafts."""

    YAW, PITCH, FOV = -10.0, 14.0, 22.0

    def bounds(self):
        n = len(self.ctx.design.transmission.gears)
        x1 = DR.X0 + DR.DX * n + 20
        return ((x1 - 110) / 2 + 14, 0.0, -DR.CD / 2 + 6), (x1 + 330) * 0.335

    def nodes(self):
        g = self.page
        ns, self._info = DR.gearbox_nodes(self.ctx.design, g.angle, int(g.engaged), float(g.clutch_now()), g.sleeves, g.syncing, g.sync_dir)
        return ns

    def look(self):
        return studio(floor=-DR.CD - 150, reflect=0.10, hatch=8.0)

    def paint_scene(self, p: QPainter) -> None:
        super().paint_scene(p)
        # the way the torque takes
        pts = DR.flow_path(int(self.page.engaged), self._info)
        if pts and self.page.clutch_now() < 0.5:
            q = self.project(*pts)
            path = QPainterPath()
            path.moveTo(q[0])
            for a in q[1:]:
                path.lineTo(a)
            p.save()
            p.resetTransform()
            pn = cpen(THEME.c("accent", 235), 2.4, Qt.PenStyle.CustomDashLine)
            pn.setDashPattern([5, 3.2])
            pn.setDashOffset(-self.page.angle * 3.0)
            p.setPen(cpen(THEME.c("canvas", 150), 5))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(path)
            p.setPen(pn)
            p.drawPath(path)
            e, f = q[-1], q[-2]
            a = math.atan2(e.y() - f.y(), e.x() - f.x())
            tip = QPainterPath()
            tip.moveTo(e.x() + 11 * math.cos(a), e.y() + 11 * math.sin(a))
            for k in (2.5, -2.5):
                tip.lineTo(e.x() + 8 * math.cos(a + k), e.y() + 8 * math.sin(a + k))
            tip.closeSubpath()
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(THEME.c("accent"))
            p.drawPath(tip)
            p.restore()

    def paint_overlay(self, p: QPainter) -> None:
        for i, x in enumerate(self._info["gx"]):
            on = i + 1 == int(self.page.engaged)
            q = self.project((x, 0, -DR.CD - 128))[0]
            self.label(p, q, f"{i + 1}", THEME.c("accent") if on else THEME.c("dim"), 11, mono=True, bold=True, align=Qt.AlignmentFlag.AlignHCenter)
        d = self.ctx.design
        sel = int(self.page.engaged)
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
        if self.page.clutch_now() > 0.5:
            self.label(p, QPointF(20, 54), t("d.clutch") + " ↓", THEME.c("warn"), 9, bold=True)
        if self.page.syncing is not None:
            self.label(p, QPointF(20, 76), t("d.syncing"), THEME.c("warn"), 9, bold=True)


class GearMesh(OrbitCanvas):
    """The selected gear pair, teeth meshing at the right speeds."""

    YAW, PITCH, FOV = -16.0, 13.0, 24.0

    def _teeth(self) -> tuple[int, int]:
        sel = max(1, int(self.page.demo["gear"]))
        return C.gear_teeth(self.ctx.design.transmission.gears[sel - 1] / K0, 60)

    def bounds(self):
        return (0.0, 0.0, -8.0), 142.0

    def nodes(self):
        z2, z1 = self._teeth()
        self._g = (2.0 * z1 * 1.0, 2.0 * z2 * 1.0, z1, z2)
        return DR.pair_nodes(z1, z2, 4.0, self.page.angle / K0)

    def look(self):
        return studio(floor=-150.0, reflect=0.12)

    def paint_overlay(self, p: QPainter) -> None:
        r1, r2, z1, z2 = self._g
        x1 = -(r1 + r2) / 2 - (r2 - r1) / 2
        q1, q2 = self.project((x1, -24, -r1 - 14), (x1 + r1 + r2, -24, -r2 - 14))
        self.label(p, QPointF(q1.x(), q1.y() + 12), f"z = {z1}", THEME.c("text"), 10, mono=True, align=Qt.AlignmentFlag.AlignHCenter)
        self.label(p, QPointF(q2.x(), q2.y() + 12), f"z = {z2}", THEME.c("text"), 10, mono=True, align=Qt.AlignmentFlag.AlignHCenter)
        sel = max(1, int(self.page.demo["gear"]))
        self.label(p, QPointF(20, 28), f"{sel}. {t('g.gear')}:  i = {z2}/{z1} × {K0:.2f} = {z2 / z1 * K0:.3f}",
                   THEME.c("accent"), 12, bold=True, mono=True)
        self.label(p, QPointF(20, 52), t("c.geartable") + " — " +
                   "  ".join(f"{i + 1}: {g:.2f}" for i, g in enumerate(self.ctx.design.transmission.gears)),
                   THEME.c("dim"), 9, mono=True)


class DCTView(OrbitCanvas):
    """Dual-clutch gearbox: odd gears on the inner input shaft (clutch K1), even gears on the
    hollow outer shaft (K2). The next gear waits pre-selected; a shift swaps the clutches."""

    YAW, PITCH, FOV = -16.0, 15.0, 22.0

    def bounds(self):
        n = len(self.ctx.design.transmission.gears)
        x1 = 58.0 * n + 40
        return ((x1 - 160) / 2 + 10, 0.0, -34.0), (x1 + 280) * 0.35

    def nodes(self):
        d = self.ctx.design
        cur = max(1, int(self.page.engaged))
        target = max(1, int(self.page.demo["gear"]))
        blend = self.page.dct_blend if target != cur or self.page.shift_phase else 1.0
        k1 = (blend if target % 2 == 1 else 1 - blend) if target != cur else (1.0 if cur % 2 == 1 else 0.0)
        self._k = (k1, 1.0 - k1)
        ns, self._xs = DR.dct_nodes(d, self.page.angle, cur, target, k1, 1.0 - k1)
        return ns

    def look(self):
        return studio(floor=-240.0, reflect=0.12, hatch=8.0)

    def paint_overlay(self, p: QPainter) -> None:
        cur = max(1, int(self.page.engaged))
        target = max(1, int(self.page.demo["gear"]))
        k1, k2 = self._k
        for g, x in self._xs.items():
            q = self.project((x, -40, -92 - 96))[0]
            col = THEME.c("accent") if g == cur else THEME.c("warn") if g == target and g != cur else THEME.c("dim")
            self.label(p, QPointF(q.x(), q.y()), f"{g}", col, 11, mono=True, bold=True, align=Qt.AlignmentFlag.AlignHCenter)
        self.label(p, QPointF(20, 28), t("v.dct"), THEME.c("accent"), 14, bold=True)
        self.label(p, QPointF(20, 52), f"K1 (1-3-5…) {k1 * 100:3.0f}%   ·   K2 (2-4-6…) {k2 * 100:3.0f}%", THEME.c("dim"), 9.5, mono=True)
        nxt = target if target != cur else (cur + 1 if cur < len(self.ctx.design.transmission.gears) else cur - 1)
        self.label(p, QPointF(20, 74), f"{t('r.gear')} {cur} → {t('d.preselected')} {nxt}", THEME.c("text"), 9.5, mono=True)


class PlanetaryView(OrbitCanvas):
    """A simple planetary gear set as used in automatic gearboxes: sun, three planets on a carrier,
    and the ring gear. Holding or driving different members gives reduction, direct drive,
    overdrive or reverse."""

    S, P, R = 30, 21, 72

    MODES = {
        # name: (input, held, output)
        "low": ("sun", "ring", "carrier"),
        "direct": ("sun", "lock", "carrier"),
        "overdrive": ("carrier", "sun", "ring"),
        "reverse": ("sun", "carrier", "ring"),
    }

    YAW, PITCH, FOV = -20.0, 14.0, 24.0

    def bounds(self):
        return (0.0, 0.0, 0.0), 150.0

    def mode(self) -> str:
        g = int(self.page.engaged)
        n = len(self.ctx.design.transmission.gears)
        if g == 0:
            return "reverse" if self.page.demo.get("reverse", False) else "low"
        if g == 1:
            return "low"
        if g >= n:
            return "overdrive"
        return "direct" if g == n - 1 or g > n // 2 else "low"

    def speeds(self, mode: str, w_in: float) -> tuple[float, float, float]:
        """(sun, carrier, ring) angular speeds from Willis: S·ws + R·wr = (S+R)·wc."""
        S, R = self.S, self.R
        inp, held, _ = self.MODES[mode]
        if held == "lock":
            return w_in, w_in, w_in
        ws = wc = wr = 0.0
        if inp == "sun":
            ws = w_in
        elif inp == "carrier":
            wc = w_in
        if held == "ring":
            wc = S * ws / (S + R)
        elif held == "sun":
            wr = (S + R) * wc / R
        elif held == "carrier":
            wr = -S * ws / R
        return ws, wc, wr

    def nodes(self):
        m = self.mode()
        a = self.page.angle
        ws, wc, wr = self.speeds(m, 1.0)
        inp, held, out = self.MODES[m]
        tints: dict[str, tuple[tuple[float, float, float], float]] = {}
        for k in ("sun", "carrier", "ring"):
            if k == inp:
                tints[k] = (DR.FLOW, 0.60)
            elif k == out:
                tints[k] = ((0.03, 0.45, 0.62), 0.55)
            elif k == held or held == "lock":
                tints[k] = ((0.42, 0.02, 0.02), 0.55)
        return DR.planetary_nodes(self.S, self.P, self.R, a * ws, a * wc, a * wr, tints)

    def look(self):
        return studio(floor=-134.0, reflect=0.12)

    def paint_overlay(self, p: QPainter) -> None:
        m = self.mode()
        ws, wc, wr = self.speeds(m, 1.0)
        inp, held, out = self.MODES[m]
        w_out = {"sun": ws, "carrier": wc, "ring": wr}[out]
        ratio = 1.0 / w_out if abs(w_out) > 1e-9 else 0.0
        self.label(p, QPointF(20, 28), t("v.planetary") + " · " + t("pl." + m), THEME.c("accent"), 14, bold=True)
        rows = [(t("pl.input"), t("pl." + inp)), (t("pl.held"), t("pl." + held)), (t("pl.output"), t("pl." + out)),
                ("i", f"{ratio:+.3f}"), ("z S/P/R", f"{self.S}/{self.P}/{self.R}"),
                ("ω s/c/r", f"{ws:+.2f} / {wc:+.2f} / {wr:+.2f}")]
        self.hud(p, self.width() - 224, 16, rows, title=t("g.values").upper(), width=208)


class TransmissionPage(Page):
    key = "transmission"
    view_keys = ["v.cutaway", "v.mesh", "v.dct", "v.planetary"]
    chart_keys = ["c.gearchart", "c.traction"]

    def default_demo(self) -> dict[str, Any]:
        return {"gear": 1, "clutch": 0.0, "rpm": 2500.0, "auto_shift": True}

    def spec(self) -> list[P]:
        n = len(self.ctx.design.transmission.gears)
        return [
            P("group", label="pg.demo"),
            P("int", "demo.gear", 0, n, 1, "", label="d.gear", part="synchro"),
            P("bool", "demo.auto_shift", label="d.auto_shift", part="synchro"),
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
        self.engaged = int(self.demo["gear"])
        self.sleeves: dict[int, float] = {}
        self._sleeve_targets()
        self.sleeves = dict(self._targets)
        self.shift_phase = ""          # "" | clutch_in | select | clutch_out
        self.shift_t = 0.0
        self.anim_clutch = 0.0
        self.syncing: int | None = None
        self.sync_dir = 0
        self.auto_t = 0.0
        self.dct_blend = 1.0
        self.cut = GearboxCutaway(self.ctx, self)
        self.mesh = GearMesh(self.ctx, self)
        self.dct = DCTView(self.ctx, self)
        self.planet = PlanetaryView(self.ctx, self)
        self.views = [self.cut, self.mesh, self.dct, self.planet]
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

    # ------------------------------------------------------------- shift sequence
    def _sleeve_targets(self, gear: int | None = None) -> None:
        gear = self.engaged if gear is None else gear
        n = len(self.ctx.design.transmission.gears)
        self._targets = {}
        for k in range(0, n, 2):
            v = 0.0
            if gear == k + 1:
                v = -1.0
            elif gear == k + 2:
                v = 1.0
            self._targets[k] = v

    def clutch_now(self) -> float:
        return max(float(self.demo["clutch"]), self.anim_clutch)

    def _advance_shift(self, dt: float) -> None:
        target = int(self.demo["gear"])
        kind = self.ctx.design.transmission.kind
        if not self.shift_phase and target != self.engaged:
            self.shift_phase = "clutch_in"
            self.shift_t = 0.0
            self.dct_blend = 0.0
        if not self.shift_phase:
            return
        self.shift_t += dt
        if self.shift_phase == "clutch_in":
            self.anim_clutch = min(1.0, self.shift_t / 0.3)
            if self.shift_t >= 0.3:
                self.shift_phase, self.shift_t = "select", 0.0
                self._sleeve_targets(0)          # through neutral first
        elif self.shift_phase == "select":
            self._sleeve_targets(0 if self.shift_t < 0.25 else target)
            done = True
            self.syncing = None
            for k, goal in self._targets.items():
                cur = self.sleeves.get(k, 0.0)
                step = dt / 0.22
                nxt = cur + max(-step, min(step, goal - cur))
                if goal != 0.0 and 0.15 < abs(nxt) < 0.75:
                    self.syncing = k
                    self.sync_dir = int(goal)
                    nxt = cur + (nxt - cur) * 0.35     # the cone holds the sleeve back while speeds match
                self.sleeves[k] = nxt
                if abs(nxt - goal) > 1e-3:
                    done = False
            if done and self.shift_t > 0.3:
                self.engaged = target
                self.syncing = None
                self.shift_phase, self.shift_t = "clutch_out", 0.0
        elif self.shift_phase == "clutch_out":
            self.anim_clutch = max(0.0, 1.0 - self.shift_t / 0.35)
            if self.shift_t >= 0.35:
                self.anim_clutch = 0.0
                self.shift_phase = ""
        if kind == "dct":
            self.dct_blend = min(1.0, self.dct_blend + dt / 0.25)

    def tick(self, dt: float) -> None:
        self.angle += float(self.demo["rpm"]) / 60.0 * 2 * math.pi * dt * 0.02 * (1.0 - 0.9 * self.clutch_now())
        if self.demo.get("auto_shift", False) and not self.shift_phase:
            self.auto_t += dt
            if self.auto_t > 2.2:
                self.auto_t = 0.0
                n = len(self.ctx.design.transmission.gears)
                self.demo["gear"] = int(self.demo["gear"]) % n + 1
                self.inspector.refresh()
        self._advance_shift(dt)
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
