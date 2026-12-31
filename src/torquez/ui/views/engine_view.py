"""Engine cutaway: one cylinder drawn to scale from the design, animated crank angle by crank
angle, plus a strip of all cylinders in firing order."""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QRadialGradient, QTransform

from ...core import engine as E
from ..gfx import engine as EN
from ..i18n import t
from ..theme import THEME
from ..widgets import cpen, heat_color, mix, pen
from .scene3d import OrbitCanvas, RenderCanvas, studio


def knowledge_title(pid: str) -> str:
    from .. import knowledge
    return knowledge.entry(pid)[0]


class EngineCutaway(RenderCanvas):
    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-260, -420, 520, 560))
        self.page = page
        self.time = 0.0

    # --------------------------------------------------------------- geometry helpers
    def prepare(self) -> None:
        D = EN.Dims(EN.single(self.ctx.design.engine))
        top = D.deck + D.hh * 1.24
        hw = D.case + 60
        self.scene = QRectF(-hw, -top, 2 * hw, top - D.sump + 16)
        self.D = D

    def paint_scene(self, p: QPainter) -> None:
        e = self.ctx.design.engine
        D = self.D
        R, deck = D.R, D.deck
        local = self.page.theta % 720.0
        tr = math.radians(local)
        cyc = self.page.cycle
        i = min(int(round(local / (cyc.theta[1] - cyc.theta[0]))), len(cyc.theta) - 1)
        temp, burned = cyc.temperature[i], cyc.burned[i]
        lift_in, lift_ex = cyc.lift_in[i], cyc.lift_ex[i]
        pin_v = D.a * math.cos(tr) + math.sqrt(D.L ** 2 - (D.a * math.sin(tr)) ** 2)
        crown_y = -(pin_v + D.ch)
        head_y = -deck
        c = THEME

        nodes = EN.engine_nodes(self.ctx.design, local, self.page.rpm, "slice", one=True)
        look = studio(clip=(1.0, 0.0, 0.0, 0.0), light=(0.62, -0.50, 0.78), hatch=8.0)
        mid = (deck + D.hh + D.sump) / 2
        self.ortho(p, nodes, look, (0, 1, 0), (0, 0, 1), (deck + D.hh * 1.2 - D.sump) * 0.62, focus=(0.0, 0.0, mid))

        # ---------------------------------------------------------- gas in the cylinder, over the picture
        gas = QPainterPath()
        gas.addRect(QRectF(-R, head_y, D.B, crown_y - head_y))
        stroke = E.stroke_name(local)
        tn = max(0.0, min(1.0, (temp - 300.0) / 2400.0))
        if stroke == "intake":
            gcol = c.c("air", 70)
        elif stroke == "compression":
            gcol = mix(c.c("air", 80), heat_color(tn * 0.7), min(1.0, tn * 1.6))
            gcol.setAlpha(95)
        elif stroke == "power":
            gcol = heat_color(tn)
            gcol.setAlpha(int(80 + 110 * tn))
        else:
            gcol = mix(c.c("exhaust"), heat_color(tn), 0.4)
            gcol.setAlpha(90)
        glow = QLinearGradient(-R, 0, R, 0)
        edge = QColor(gcol)
        edge.setAlpha(int(gcol.alpha() * 0.55))
        glow.setColorAt(0.0, edge)
        glow.setColorAt(0.5, gcol)
        glow.setColorAt(1.0, edge)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(glow)
        p.drawPath(gas)
        if 0.0 < burned < 0.999 and stroke in ("compression", "power"):
            p.save()
            p.setClipPath(gas)
            rad = burned * (D.B * 0.95)
            rg = QRadialGradient(QPointF(0, head_y), max(rad, 1.0))
            rg.setColorAt(0.0, QColor(255, 246, 214, 235))
            rg.setColorAt(0.55, QColor(255, 176, 66, 205))
            rg.setColorAt(0.86, QColor(255, 96, 24, 170))
            rg.setColorAt(1.0, QColor(255, 60, 10, 0))
            p.setBrush(rg)
            p.drawEllipse(QPointF(0, head_y), rad, rad)
            p.restore()
        if stroke == "intake" and e.fuel != "diesel":
            p.setBrush(c.c("fuel", 150))
            for k in range(30):
                u, v = (k * 0.6180339) % 1.0, (k * 0.381966 + self.time * 0.6) % 1.0
                p.drawEllipse(QPointF(-R + 4 + u * (D.B - 8), head_y + 3 + v * max(crown_y - head_y - 6, 1)), 0.8, 0.8)
        self.add_hit(gas, "chamber", p)

        # ---------------------------------------------------------- gas in the ports
        flip = QTransform(1, 0, 0, -1, 0, -deck)
        port_in, port_ex = flip.map(D.port(True)), flip.map(D.port(False))
        for path, col, pid in ((port_in, c.c("air", 46 + int(80 * min(1.0, lift_in / max(e.intake_lift, 1)))), "intake_port"),
                               (port_ex, mix(c.c("exhaust"), heat_color(0.6), 0.45), "exhaust_port")):
            if pid == "exhaust_port":
                col.setAlpha(46 + int(90 * min(1.0, lift_ex / max(e.exhaust_lift, 1))))
            p.setBrush(col)
            p.drawPath(path)
            self.add_hit(path, pid, p)
        self._particles(p, port_in, lift_in / max(e.intake_lift, 1), c.c("text", 210), inward=True)
        self._particles(p, port_ex, lift_ex / max(e.exhaust_lift, 1), c.c("text", 170), inward=False)

        # spark or injection
        diesel = e.fuel == "diesel"
        start = 360.0 - e.spark_advance + (6.0 if diesel else 0.0)
        if (local - start) % 720.0 < 7.0:
            tip = QPointF(0, head_y - 1)
            if diesel:
                for k in range(-3, 4):
                    p.setPen(pen(c.c("fuel", 210), 1.0))
                    p.drawLine(tip, QPointF(tip.x() + k * D.B * 0.12, tip.y() + D.B * 0.10))
            else:
                g = QRadialGradient(tip, 13)
                g.setColorAt(0, QColor(235, 245, 255, 255))
                g.setColorAt(0.35, QColor(140, 190, 255, 190))
                g.setColorAt(1, QColor(90, 140, 255, 0))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(g)
                p.drawEllipse(tip, 13, 13)

        # TDC/BDC marks
        p.setPen(cpen(c.c("dim"), 1, Qt.PenStyle.DashLine))
        x1 = D.hwb + 12
        tdc, bdc = -(D.a + D.L + D.ch), -(D.L - D.a + D.ch)
        for yy in (tdc, bdc):
            p.drawLine(QPointF(x1, yy), QPointF(x1 + 26, yy))
        mark = QPainterPath()
        mark.addRect(QRectF(x1, tdc - 4, 50, bdc - tdc + 8))
        self.add_hit(mark, "tdc", p)
        self._marks = (QPointF(x1 + 28, tdc), QPointF(x1 + 28, bdc))
        k = D.stem + D.base + 6
        su, cv = D.valve_axis(False)
        si, ci = D.valve_axis(True)
        self._anchors = {
            "camshaft_in": QPointF(D.ui + si * k, -(deck + ci * k)),
            "camshaft_ex": QPointF(D.ue + su * k, -(deck + cv * k)),
            "intake_port": QPointF(-D.hwb + 2, head_y - D.hh * 0.30),
            "exhaust_port": QPointF(D.hwb - 2, head_y - D.hh * 0.30),
            "piston": QPointF(-R * 0.62, crown_y + D.B * 0.06),
            "conrod": QPointF(D.a * math.sin(tr) * 0.5, -(pin_v + D.a * math.cos(tr)) / 2),
            "crankshaft": QPointF(0, 0),
            "water_jacket": QPointF(-R - D.wall - D.jacket * 0.6, -(D.low + (deck - D.low) * 0.72)),
            "chamber": QPointF(R * 0.7, (head_y + crown_y) / 2),
            "sump": QPointF(D.case * 0.62, -D.sump - 16),
            "valve_spring": QPointF(D.ue + su * D.stem * 0.7 + D.dve * 0.3, -(deck + cv * D.stem * 0.7)),
        }

    def _particles(self, p: QPainter, path: QPainterPath, open_frac: float, col: QColor, inward: bool) -> None:
        if open_frac <= 0.02:
            return
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(col)
        # centreline: sample the mid-points of the port's two boundary curves
        n = 14
        for k in range(n):
            u = (k / n + self.time * (0.35 + 0.9 * open_frac)) % 1.0
            if not inward:
                u = 1.0 - u
            a_ = path.pointAtPercent(u * 0.45)
            b_ = path.pointAtPercent(1.0 - u * 0.45 - 0.05)
            m = QPointF((a_.x() + b_.x()) / 2, (a_.y() + b_.y()) / 2)
            p.drawEllipse(m, 1.4, 1.4)

    def paint_overlay(self, p: QPainter) -> None:
        e = self.ctx.design.engine
        cyc = self.page.cycle
        local = self.page.theta % 720.0
        i = min(int(round(local / (cyc.theta[1] - cyc.theta[0]))), len(cyc.theta) - 1)
        stroke = E.stroke_name(local)
        # stroke title
        self.label(p, QPointF(20, 26), t("stroke." + stroke), THEME.c("accent"), 15, bold=True)
        self.label(p, QPointF(20, 50), f"θ = {local:6.1f}°   ·   {self.page.rpm:,.0f} {t('ax.rpm')}".replace(",", " "),
                   THEME.c("dim"), 9, mono=True)
        g = E.geometry(e)
        omega = self.page.rpm * 2 * math.pi / 60
        x = E.piston_x(g, local) * 1000
        vel = E.piston_dxdtheta(g, local) * omega
        acc = E.piston_accel_factor(g, local) * omega * omega
        rows = [
            ("p", f"{cyc.pressure[i] / 1e5:7.2f} bar"),
            ("T", f"{cyc.temperature[i] - 273.15:7.0f} °C"),
            ("V", f"{cyc.volume[i] * 1e6:7.1f} cm³"),
            (t("p.stroke"), f"{x:7.1f} mm"),
            ("v", f"{vel:7.2f} m/s"),
            ("a", f"{acc / 9.81:7.0f} g"),
            ("x_b", f"{cyc.burned[i] * 100:7.1f} %"),
            ("IN", f"{cyc.lift_in[i]:7.2f} mm"),
            ("EX", f"{cyc.lift_ex[i]:7.2f} mm"),
        ]
        self.hud(p, self.width() - 214, 16, rows, title=t("g.values").upper(), width=198)
        an = getattr(self, "_anchors", {})
        for pid, (dx, dy) in {"camshaft_in": (-70, -14), "camshaft_ex": (70, -14), "valve_spring": (84, 6), "intake_port": (-54, -8), "exhaust_port": (54, 14),
                              "water_jacket": (-64, 8), "piston": (-104, 10), "conrod": (-150, 6), "crankshaft": (-170, 34), "chamber": (96, 0),
                              "sump": (70, 14)}.items():
            if pid in an:
                self.callout(p, self.map(an[pid].x(), an[pid].y()), knowledge_title(pid), dx, dy, pid=pid)
        if hasattr(self, "_marks"):
            for pt, lab in zip(self._marks, ("ÜÖN" if t("ax.rpm") == "devir/dk" else "TDC",
                                             "AÖN" if t("ax.rpm") == "devir/dk" else "BDC")):
                q = self.map(pt.x(), pt.y())
                self.label(p, QPointF(q.x() + 4, q.y()), lab, THEME.c("dim"), 8, mono=True, bg=True)
        if self.page.cycle.knock_index > 1.0:
            self.label(p, QPointF(20, self.height() - 24), "⚠ " + t("r.knock") +
                       f"  ({self.page.cycle.knock_index:.2f})", THEME.c("bad"), 10, bold=True, bg=True)


class CylinderStrip(RenderCanvas):
    """All cylinders cut open side by side; V and boxer engines are laid out flat, one bank up and one down."""

    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(0, 0, 1000, 520))
        self.page = page

    def prepare(self) -> None:
        D = self.D = EN.Dims(self.ctx.design.engine)
        top = (D.deck + D.hh * 1.12 + 78) * (1.14 if D.twin else 1.0)
        low = top if D.twin else D.a * 1.42 + 40
        w = D.length + 90
        self.scene = QRectF(-w / 2, -top, w, top + low)

    def paint_scene(self, p: QPainter) -> None:
        d = self.ctx.design
        e, D = d.engine, self.D
        th = self.page.theta % 720.0
        nodes = EN.engine_nodes(d, th, self.page.rpm, "strip", flat=True)
        reach = max(D.length / 2, D.deck + D.hh)
        self.ortho(p, nodes, studio(light=(-0.45, -0.75, 0.72), hatch=8.0), (1, 0, 0), (0, 0, 1), reach * 1.15,
                   focus=(0.0, 0.0, 0.0 if D.twin else (D.deck + D.hh) * 0.42))
        phases = E.cylinder_phases(e)
        cyc = self.page.cycle
        self._tags = []
        for ci in range(D.n):
            sgn = 1 if (not D.twin or ci % 2 == 0) else -1
            local = (th - phases[ci]) % 720.0
            kk = min(int(round(local / (cyc.theta[1] - cyc.theta[0]))), len(cyc.theta) - 1)
            tr = math.radians(local)
            crown = D.a * math.cos(tr) + math.sqrt(D.L ** 2 - (D.a * math.sin(tr)) ** 2) + D.ch
            stroke = E.stroke_name(local)
            tn = max(0.0, min(1.0, (cyc.temperature[kk] - 300) / 2400))
            col = {"intake": THEME.c("air"), "compression": mix(THEME.c("air"), heat_color(tn), min(1.0, tn * 1.4)),
                   "power": heat_color(tn), "exhaust": mix(THEME.c("exhaust"), heat_color(tn), 0.4)}[stroke]
            x = D.slot_x(ci)
            y0, y1 = sorted((-sgn * D.deck, -sgn * crown))
            g = QLinearGradient(x - D.R, 0, x + D.R, 0)
            for u, al in ((0.0, 60), (0.5, 125 if stroke != "power" else 90 + int(120 * tn)), (1.0, 60)):
                q = QColor(col)
                q.setAlpha(al)
                g.setColorAt(u, q)
            r = QRectF(x - D.R, y0, D.B, y1 - y0)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(g)
            p.drawRect(r)
            self.add_hit(r, "firing", p)
            self._tags.append((x, -sgn * (D.deck + D.hh * 1.12 + 40), ci, stroke))

    def paint_overlay(self, p: QPainter) -> None:
        e = self.ctx.design.engine
        for x, y, ci, stroke in getattr(self, "_tags", []):
            q = self.map(x, y)
            on = stroke == "power"
            self.label(p, QPointF(q.x(), q.y() - 8), f"#{ci + 1}", THEME.c("text"), 11, mono=True, bold=True, align=Qt.AlignmentFlag.AlignHCenter)
            self.label(p, QPointF(q.x(), q.y() + 9), t("stroke." + stroke), THEME.c("accent") if on else THEME.c("dim"), 7.5, bold=True,
                       align=Qt.AlignmentFlag.AlignHCenter)
        order = "–".join(str(c) for c in E.firing_sequence(e))
        order += "   (" + " / ".join(f"{x:.0f}°" for x in E.firing_intervals(e)) + ")"
        self.label(p, QPointF(20, 24), f"{t('p.layout')}: {t('e.' + e.layout)} {e.cylinders}   ·   "
                   f"{knowledge_title('firing')}: {order}", THEME.c("text"), 10, bold=True, bg=True)
        self.label(p, QPointF(20, 46), f"θ = {self.page.theta % 720:6.1f}°", THEME.c("dim"), 9, mono=True, bg=True)


class Engine3D(OrbitCanvas):
    """The complete engine, opened along its cylinders, turning on a stand."""

    YAW, PITCH, FOV = -36.0, 17.0, 24.0

    def bounds(self):
        D = EN.Dims(self.ctx.design.engine)
        ex = self.page.demo.get("explode", 0.0)
        r = max((D.length + 260) * 0.56, (D.deck + D.hh) * 1.02 * {"boxer": 1.3, "v": 1.22}.get(D.e.layout.lower(), 1.0)) * (1 + 0.55 * ex)
        return (0.0, 0.0, 0.0 if D.e.layout == "boxer" else D.deck * (0.72 if D.twin else 0.50) + ex * D.B * 0.5), r

    def nodes(self):
        return EN.engine_nodes(self.ctx.design, self.page.theta, self.page.rpm, "cut", explode=float(self.page.demo.get("explode", 0.0)))

    def look(self):
        D = EN.Dims(self.ctx.design.engine)
        low = min(D.sump, -(D.R + 130) if D.e.layout == "boxer" else 0) - 24 - float(self.page.demo.get("explode", 0.0)) * D.B * 1.6
        return studio(floor=low, reflect=0.10)

    def paint_overlay(self, p: QPainter) -> None:
        e = self.ctx.design.engine
        self.label(p, QPointF(20, 26), f"{t('e.' + e.layout)}{e.cylinders}  ·  {E.geometry(e).displacement_cc:,.0f} cm³".replace(",", " "), THEME.c("text"), 13, bold=True)
        self.label(p, QPointF(20, 50), f"θ = {self.page.theta % 720:6.1f}°", THEME.c("dim"), 9, mono=True)
