from __future__ import annotations

import math
from typing import Any

from ...core import engine as E
from ..i18n import t
from ..page import Page
from ..views.engine_view import CylinderStrip, EngineCutaway
from ..views.view3d import Engine3D
from ..widgets import Band, Chart, P, Series

V = lambda fn: (lambda d: fn(d))   # noqa: E731


class EnginePage(Page):
    key = "engine"
    view_keys = ["v.cutaway", "v.multicyl", "v.block3d"]
    chart_keys = ["c.pv", "c.ptheta", "c.valves", "c.curve", "c.cranktorque", "c.ve", "c.balance"]

    def default_demo(self) -> dict[str, Any]:
        return {"rpm": 3000.0, "throttle": 1.0, "explode": 0.0}

    def spec(self) -> list[P]:
        return [
            P("group", label="pg.demo"),
            P("float", "demo.rpm", 800, 9000, 50, "rpm", 0, label="pb.rpm", part="curve"),
            P("float", "demo.throttle", 0.0, 1.0, 0.01, "%", 0, label="pb.throttle", part="throttle", scale=100),
            P("float", "demo.explode", 0.0, 1.0, 0.05, "", 2, label="d.explode"),
            P("group", label="pg.layout"),
            P("enum", "engine.layout", options=["inline", "v", "boxer"], part="firing"),
            P("int", "engine.cylinders", 1, 12, 1, "", part="balance"),
            P("float", "engine.bank_angle", 45, 180, 1, "°", 0, part="balance",
              when=V(lambda d: d.engine.layout == "v")),
            P("enum", "engine.crank", options=["even", "shared_pin"], part="crank_type",
              when=V(lambda d: d.engine.layout == "v")),
            P("group", label="pg.geometry"),
            P("float", "engine.bore", 50, 130, 0.5, "mm", 1, part="cylinder"),
            P("float", "engine.stroke", 40, 130, 0.5, "mm", 1, part="crankshaft"),
            P("float", "engine.rod_length", 90, 220, 0.5, "mm", 1, part="conrod"),
            P("float", "engine.compression_ratio", 6, 22, 0.1, ":1", 1, part="chamber"),
            P("group", label="pg.combustion"),
            P("enum", "engine.fuel", options=["petrol", "e85", "diesel"], part="injector"),
            P("float", "engine.octane", 87, 110, 1, "", 0, part="knock",
              when=V(lambda d: d.engine.fuel != "diesel")),
            P("float", "engine.lambda_", 0.7, 2.0, 0.01, "", 2, part="chamber"),
            P("float", "engine.spark_advance", 0, 45, 0.5, "°", 1, part="spark_plug"),
            P("float", "engine.burn_duration", 20, 90, 1, "°", 0, part="chamber"),
            P("enum", "engine.heat_model", options=["woschni", "simple"], part="woschni"),
            P("float", "engine.wall_temp", 350, 650, 5, "K", 0, part="woschni",
              when=V(lambda d: d.engine.heat_model == "woschni")),
            P("group", label="pg.valvetrain"),
            P("int", "engine.valves_per_cylinder", 2, 5, 1, "", part="intake_valve"),
            P("float", "engine.intake_valve_diameter", 20, 50, 0.5, "mm", 1, part="intake_valve"),
            P("float", "engine.exhaust_valve_diameter", 18, 45, 0.5, "mm", 1, part="exhaust_valve"),
            P("float", "engine.intake_open", -20, 60, 1, "°", 0, part="camshaft_in"),
            P("float", "engine.intake_close", 0, 90, 1, "°", 0, part="camshaft_in"),
            P("float", "engine.exhaust_open", 0, 90, 1, "°", 0, part="camshaft_ex"),
            P("float", "engine.exhaust_close", -20, 60, 1, "°", 0, part="camshaft_ex"),
            P("float", "engine.intake_lift", 4, 16, 0.1, "mm", 1, part="camshaft_in"),
            P("float", "engine.exhaust_lift", 4, 16, 0.1, "mm", 1, part="camshaft_ex"),
            P("float", "engine.intake_runner", 100, 700, 5, "mm", 0, part="intake_port"),
            P("float", "engine.vvt_intake", 0, 70, 1, "°", 0, part="vvt"),
            P("float", "engine.vvt_exhaust", 0, 70, 1, "°", 0, part="vvt"),
            P("float", "engine.exhaust_primary", 0, 1200, 10, "mm", 0, part="header"),
            P("group", label="pg.induction"),
            P("enum", "induction.kind", options=["na", "turbo", "supercharger"], part="turbo"),
            P("float", "induction.boost", 0, 3, 0.05, "bar", 2, part="turbo",
              when=V(lambda d: d.induction.kind != "na")),
            P("float", "induction.spool_start", 800, 6000, 50, "rpm", 0, part="turbo",
              when=V(lambda d: d.induction.kind == "turbo")),
            P("float", "induction.spool_full", 1000, 7000, 50, "rpm", 0, part="turbo",
              when=V(lambda d: d.induction.kind == "turbo")),
            P("float", "induction.intercooler", 0, 1, 0.01, "%", 0, part="intercooler", scale=100,
              when=V(lambda d: d.induction.kind != "na")),
            P("float", "induction.lag", 0.0, 3.0, 0.05, "s", 2, part="turbo_lag",
              when=V(lambda d: d.induction.kind == "turbo")),
            P("float", "induction.ambient_temp", -30, 50, 1, "°C", 0),
            P("float", "induction.ambient_pressure", 0.6, 1.1, 0.005, "bar", 3),
            P("group", label="pg.moving"),
            P("float", "engine.piston_mass", 150, 1200, 5, "g", 0, part="piston"),
            P("float", "engine.rod_mass", 200, 1200, 5, "g", 0, part="conrod"),
            P("float", "engine.flywheel_inertia", 0.03, 0.5, 0.005, "kg·m²", 3, part="flywheel"),
            P("group", label="pg.limits"),
            P("float", "engine.redline", 3000, 12000, 50, "rpm", 0, part="valve_spring"),
            P("float", "engine.idle", 500, 1500, 10, "rpm", 0),
        ]

    def build(self) -> None:
        self.theta = 0.0
        self.rpm = self.demo["rpm"]
        self.cycle = E.run_cycle(self.ctx.design, self.rpm, self.demo["throttle"], 1.0)
        self.cut = EngineCutaway(self.ctx, self)
        self.strip = CylinderStrip(self.ctx, self)
        self.b3d = Engine3D(self.ctx, self)
        self.views = [self.cut, self.strip, self.b3d]
        self.c_pv = Chart(self.ctx, "pv")
        self.c_pt = Chart(self.ctx, "pv")
        self.c_valves = Chart(self.ctx, "camshaft_in")
        self.c_curve = Chart(self.ctx, "curve")
        self.c_ct = Chart(self.ctx, "crank_torque")
        self.c_ve = Chart(self.ctx, "ve")
        self.c_bal = Chart(self.ctx, "balance")
        self.charts = [self.c_pv, self.c_pt, self.c_valves, self.c_curve, self.c_ct, self.c_ve, self.c_bal]
        self.ctx.compareChanged.connect(self._fill_curves)

    # ------------------------------------------------------------- simulation
    def _recycle(self) -> None:
        self.rpm = float(self.demo["rpm"])
        self.cycle = E.run_cycle(self.ctx.design, self.rpm, float(self.demo["throttle"]), 1.0)

    def on_param(self, path: str, value: Any) -> None:
        if path.startswith("demo."):
            if path in ("demo.rpm", "demo.throttle"):
                self._recycle()
                self._fill_cycle_charts()
                self._cursor()
            self.refresh_views()

    def on_design(self) -> None:
        self._recycle()
        self._fill_cycle_charts()
        self.refresh_views()

    def on_analysis(self) -> None:
        self._recycle()
        self._fill_cycle_charts()
        self._fill_curves()
        self.refresh_views()

    def tick(self, dt: float) -> None:
        # 1x = one crank degree per 1/100 of real engine speed
        self.theta = (self.theta + self.rpm * 6.0 * dt * 0.01) % 720.0
        self.cut.time += dt * 4
        self._cursor()
        self.refresh_views()

    def step(self, n: int) -> None:
        self.theta = (self.theta + n * 2.0) % 720.0
        self._cursor()
        self.refresh_views()

    def restart(self) -> None:
        self.theta = 0.0
        self._cursor()
        self.refresh_views()

    def scrub(self, u: float) -> None:
        self.theta = u * 720.0
        self._cursor()
        self.refresh_views()

    def progress(self) -> tuple[float, str]:
        th = self.theta % 720.0
        return th / 720.0, f"θ {th:6.1f}°  ·  {t('stroke.' + E.stroke_name(th))}"

    def _cursor(self) -> None:
        th = self.theta % 720.0
        i = min(int(round(th)), len(self.cycle.theta) - 1)
        for c in (self.c_pt, self.c_valves, self.c_ct):
            c.cursor_x = th if c is not self.c_ct else th
        self.c_pv.points = [(self.cycle.volume[i] * 1e6, self.cycle.pressure[i] / 1e5, "accent", 0)]
        self.c_curve.cursor_x = self.rpm
        self.c_bal.cursor_x = th % 360.0

    # ------------------------------------------------------------- charts
    def _fill_cycle_charts(self) -> None:
        cy = self.cycle
        th = cy.theta
        bands = [Band(0, 180, t("stroke.intake"), "air"), Band(180, 360, t("stroke.compression"), "accent2"),
                 Band(360, 540, t("stroke.power"), "hot"), Band(540, 720, t("stroke.exhaust"), "exhaust")]
        c = self.c_pv
        c.clear()
        c.title = t("c.pv")
        c.xlabel, c.ylabel = t("ax.vol"), t("ax.bar")
        c.series = [Series("p(V)", [v * 1e6 for v in cy.volume], [p / 1e5 for p in cy.pressure], "accent", width=2)]
        c.hlines = []
        c = self.c_pt
        c.clear()
        c.title = t("c.ptheta")
        c.xlabel, c.ylabel, c.y2label = t("ax.deg"), "bar", "°C"
        c.bands = bands
        c.xrange = (0, 720)
        c.series = [Series("p", th, [p / 1e5 for p in cy.pressure], "accent", width=2),
                    Series("T", th, [x - 273.15 for x in cy.temperature], "hot", axis=1, width=1.2, dash=True)]
        e = self.ctx.design.engine
        c.marks = [(360 - e.spark_advance + (6 if e.fuel == "diesel" else 0), "⚡"), (cy.theta_pmax, "p max")]
        c = self.c_valves
        c.clear()
        c.title = t("c.valves")
        c.xlabel, c.ylabel = t("ax.deg"), "mm"
        c.bands = bands
        c.xrange = (0, 720)
        c.series = [Series(t("p.intake_lift"), th, cy.lift_in, "air", width=2, fill=True),
                    Series(t("p.exhaust_lift"), th, cy.lift_ex, "exhaust", width=2, fill=True),
                    Series("x_b", th, [b * max(e.intake_lift, e.exhaust_lift) for b in cy.burned], "faint", dash=True,
                           width=1)]
        ivo_t, ivc_t, evo_t, evc_t = E.timing(e, self.rpm)
        c.marks = [(180 + ivc_t, "IVC"), (540 - evo_t, "EVO"), (720 - ivo_t, "IVO"), (evc_t % 720, "EVC")]
        # crank torque, all cylinders
        th2, per, total = E.crank_torque(self.ctx.design, cy)
        c = self.c_ct
        c.clear()
        c.title = t("c.cranktorque")
        c.xlabel, c.ylabel = t("ax.deg"), "Nm"
        c.xrange = (0, 720)
        palette = ["air", "accent2", "warn", "ok", "exhaust", "fuel", "metal", "dim"]
        for k, row in enumerate(per[:8]):
            c.series.append(Series("" if k else "#1…", th2, row, palette[k % len(palette)], width=0.9))
        c.series.append(Series("Σ", th2, total, "accent", width=2.2))
        mean = sum(total) / len(total)
        c.hlines = [(mean, f"ort. {mean:.0f} Nm" if t("ax.rpm") == "devir/dk" else f"mean {mean:.0f} Nm", 0)]
        # balance
        bt = E.balance_trace(self.ctx.design, self.rpm)
        c = self.c_bal
        c.clear()
        c.title = t("c.balance") + f"  ·  {self.rpm:,.0f} rpm".replace(",", " ")
        c.xlabel, c.ylabel = t("ax.deg"), "kN"
        c.xrange = (0, 360)
        c.series = [Series("1. ↕", bt["theta"], [v / 1000 for v in bt["f1y"]], "accent", width=2),
                    Series("2. ↕", bt["theta"], [v / 1000 for v in bt["f2y"]], "accent2", width=2),
                    Series("1. ↔", bt["theta"], [v / 1000 for v in bt["f1x"]], "warn", dash=True),
                    Series("2. ↔", bt["theta"], [v / 1000 for v in bt["f2x"]], "ok", dash=True)]
        self._cursor()

    def _fill_curves(self) -> None:
        cv = self.ctx.analysis.curve
        rpm = [p.rpm for p in cv]
        c = self.c_curve
        c.clear()
        c.title = t("c.curve")
        pw_unit = self.ctx.power(1)[1]
        c.xlabel, c.ylabel, c.y2label = t("ax.rpm"), "Nm", pw_unit
        c.series = [Series(t("st.torque") + " Nm", rpm, [p.torque for p in cv], "accent", width=2.2),
                    Series(t("st.power") + " " + pw_unit, rpm, [self.ctx.power(p.power)[0] for p in cv], "accent2",
                           axis=1, width=2.2)]
        s = self.ctx.analysis.engine
        c.points = [(s.peak_torque_rpm, s.peak_torque, "accent", 0),
                    (s.peak_power_rpm, self.ctx.power(s.peak_power_kw)[0], "accent2", 1)]
        if any(p.boost > 0 for p in cv):
            c.series.append(Series("boost ×100", rpm, [p.boost * 100 for p in cv], "warn", dash=True, width=1.2))
        ca = self.ctx.compare_analysis
        if ca is not None:
            c.series.append(Series(self.ctx.compare_name[:16] + " Nm", [p.rpm for p in ca.curve], [p.torque for p in ca.curve],
                                   "faint", width=1.3, dash=True))
        c = self.c_ve
        c.clear()
        c.title = t("c.ve")
        c.xlabel, c.ylabel, c.y2label = t("ax.rpm"), "%", "g/kWh"
        c.series = [Series("VE %", rpm, [p.ve * 100 for p in cv], "air", width=2),
                    Series("η %", rpm, [p.efficiency * 100 for p in cv], "ok", width=2),
                    Series("knock %", rpm, [p.knock * 100 for p in cv], "bad", dash=True, width=1.2),
                    Series("BSFC", rpm, [p.bsfc for p in cv], "warn", axis=1, width=1.4)]
        c.hlines = [(100, "knock", 0)]
        self._cursor()

    def live_values(self, pid: str) -> list[tuple[str, str]]:
        e = self.ctx.design.engine
        g = E.geometry(e)
        cy = self.cycle
        th = self.theta % 720.0
        i = min(int(round(th)), len(cy.theta) - 1)
        omega = self.rpm * 2 * math.pi / 60
        s = self.ctx.analysis.engine
        common = {
            "piston": [(t("p.bore"), f"{e.bore:.1f} mm"), ("F = p·A", f"{(cy.pressure[i] - 1e5) * g.area / 1000:.1f} kN"),
                       ("v", f"{E.piston_dxdtheta(g, th) * omega:.2f} m/s"),
                       ("a", f"{E.piston_accel_factor(g, th) * omega ** 2 / 9.81:.0f} g"),
                       (t("p.piston_mass"), f"{e.piston_mass:.0f} g")],
            "cylinder": [("Vd", f"{g.vd * 1e6:.1f} cm³"), ("Σ Vd", f"{g.displacement_cc:.0f} cm³"),
                         ("B/S", f"{e.bore / e.stroke:.2f}")],
            "chamber": [("Vc", f"{g.vc * 1e6:.1f} cm³"), ("ε", f"{e.compression_ratio:.1f}:1"),
                        ("p max", f"{cy.p_max / 1e5:.1f} bar @ {cy.theta_pmax:.0f}°"),
                        ("T max", f"{cy.t_max - 273.15:.0f} °C"),
                        ("η_ideal", f"{(1 - e.compression_ratio ** (1 - 1.32)) * 100:.1f} %")],
            "conrod": [(t("p.rod_length"), f"{e.rod_length:.1f} mm"), ("l/r", f"{g.rod_ratio:.2f}"),
                       ("β", f"{math.degrees(E.rod_angle(g, th)):.1f}°")],
            "crankshaft": [(t("p.stroke"), f"{e.stroke:.1f} mm"), ("r", f"{e.stroke / 2:.1f} mm"),
                           (t("st.torque"), f"{cy.torque:.1f} Nm"), ("ω", f"{omega:.0f} rad/s")],
            "pv": [("IMEP", f"{cy.imep / 1e5:.2f} bar"), ("PMEP", f"{cy.pmep / 1e5:.2f} bar"),
                   ("FMEP", f"{cy.fmep / 1e5:.2f} bar"), ("BMEP", f"{cy.bmep / 1e5:.2f} bar"),
                   ("η_i", f"{cy.indicated_efficiency * 100:.1f} %")],
            "curve": [(t("st.torque"), f"{s.peak_torque:.0f} Nm @ {s.peak_torque_rpm:.0f}"),
                      (t("st.power"), f"{s.peak_power_kw:.1f} kW @ {s.peak_power_rpm:.0f}"),
                      ("kW/l", f"{s.specific_output:.1f}"), ("BSFC min", f"{s.best_bsfc:.0f} g/kWh")],
            "knock": [("p max", f"{cy.p_max / 1e5:.1f} bar"), ("limit", f"{E.knock_limit_bar(e):.0f} bar"),
                      ("index", f"{cy.knock_index:.2f}")],
            "intake_valve": [("lift", f"{cy.lift_in[i]:.2f} mm"),
                             ("IVO/IVC", "{:.0f}° / {:.0f}°".format(*E.timing(e, self.rpm)[:2])),
                             ("dur.", f"{E.intake_duration(e):.0f}°"), ("Mach Z", f"{cy.mach:.2f}")],
            "exhaust_valve": [("lift", f"{cy.lift_ex[i]:.2f} mm"), ("EVO/EVC", f"{e.exhaust_open:.0f}° / {e.exhaust_close:.0f}°"),
                              ("EGT", f"{cy.egt - 273.15:.0f} °C")],
            "intake_port": [("p_man", f"{cy.manifold_pressure / 1e5:.2f} bar"), ("VE", f"{cy.ve * 100:.1f} %"),
                            ("tuned", f"{E.tuned_rpm(e):.0f} rpm")],
            "turbo": [("boost", f"{cy.boost:.2f} bar"), ("T charge", f"{cy.charge_temp - 273.15:.0f} °C")],
            "spark_plug": [(t("p.spark_advance"), f"{e.spark_advance:.1f}°"), ("p max @", f"{cy.theta_pmax - 360:.1f}° ATDC")],
            "balance": [],
            "flywheel": [("I", f"{e.flywheel_inertia:.3f} kg·m²")],
            "vvt": [("adv. IN", f"{E.cam_phase(e, self.rpm)[0]:.1f}°"), ("ret. EX", f"{E.cam_phase(e, self.rpm)[1]:.1f}°"),
                    ("IVO/IVC/EVO/EVC", "{:.0f} / {:.0f} / {:.0f} / {:.0f}°".format(*E.timing(e, self.rpm))),
                    ("overlap", f"{E.overlap(e, self.rpm):.0f}°")],
            "woschni": [("Q_fuel", f"{cy.heat:.0f} J"), ("Q_wall", f"{cy.heat_wall:.0f} J"),
                        ("Q_wall / Q", f"{cy.heat_wall / max(cy.heat, 1e-9) * 100:.1f} %"), ("T_wall", f"{e.wall_temp:.0f} K")],
            "header": [(t("p.exhaust_primary"), f"{e.exhaust_primary:.0f} mm"),
                       ("rpm", f"{E.exhaust_tuned_rpm(e):.0f}" if e.exhaust_primary > 0 else "—")],
            "turbo_lag": [("τ", f"{self.ctx.design.induction.lag:.2f} s"), ("boost", f"{cy.boost:.2f} bar")],
        }
        if pid in ("balance", "firing", "crank_type"):
            b = E.balance(self.ctx.design, self.rpm)
            return [("F1", f"{b.primary_force / 1000:.2f} kN"), ("F2", f"{b.secondary_force / 1000:.2f} kN"),
                    ("M1", f"{b.primary_moment:.0f} Nm"), ("M2", f"{b.secondary_moment:.0f} Nm"),
                    ("#", "–".join(map(str, E.firing_sequence(e)))),
                    ("Δθ", " / ".join(f"{x:.0f}" for x in E.firing_intervals(e)))]
        return common.get(pid, [])
