"""Engine cutaway: one cylinder drawn to scale from the design, animated crank angle by crank
angle, plus a strip of all cylinders in firing order."""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QRadialGradient, QLinearGradient

from ...core import engine as E
from ..i18n import t
from ..theme import THEME
from ..widgets import Canvas, cpen, heat_color, mix, pen, stroker_path


def _valve_angle(e) -> float:
    return 14.0 if e.valves_per_cylinder >= 4 else 10.0


class EngineCutaway(Canvas):
    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(-260, -420, 520, 560))
        self.page = page
        self.time = 0.0

    # --------------------------------------------------------------- geometry helpers
    def dims(self):
        e = self.ctx.design.engine
        g = E.geometry(e)
        B = e.bore
        S = e.stroke
        a = S / 2.0
        L = max(e.rod_length, a * 1.25)
        ch = 0.34 * B                       # compression height (pin to crown)
        hc = g.vc / g.area * 1000.0         # clearance height (mm)
        crown_tdc = -(a + L) - ch
        head_y = crown_tdc - hc
        return e, g, B, S, a, L, ch, hc, crown_tdc, head_y

    def paint_scene(self, p: QPainter) -> None:
        e, g, B, S, a, L, ch, hc, crown_tdc, head_y = self.dims()
        th = self.page.theta
        local = th % 720.0
        tr = math.radians(local)
        cyc = self.page.cycle
        i = min(int(round(local / (cyc.theta[1] - cyc.theta[0]))), len(cyc.theta) - 1)
        cyc.pressure[i]
        temp = cyc.temperature[i]
        burned = cyc.burned[i]
        lift_in = cyc.lift_in[i]
        lift_ex = cyc.lift_ex[i]

        R = B / 2.0
        pin_y = -(a * math.cos(tr) + math.sqrt(L * L - (a * math.sin(tr)) ** 2))
        crank_pin = QPointF(a * math.sin(tr), -a * math.cos(tr))
        crown_y = pin_y - ch
        skirt_y = pin_y + 0.38 * B
        wall = max(6.0, B * 0.07)
        jacket = max(8.0, B * 0.11)
        bdc_skirt = a + 0 - L + 0.38 * B - 0  # approximate
        liner_bottom = -(L - a) + 0.38 * B + 8.0
        _ = bdc_skirt

        c = THEME
        cast = c.c("cast")
        metal = c.c("metal")
        metal_d = c.c("metal_dark")

        # ---------------------------------------------------------- crankcase + sump
        case_w = R + wall + jacket + 40 + max(a * 1.5, 30)
        case_top = liner_bottom - 10
        case = QPainterPath()
        case.moveTo(-case_w, case_top)
        case.lineTo(case_w, case_top)
        case.lineTo(case_w, a + 52)
        case.lineTo(case_w - 30, a + 120)
        case.lineTo(-case_w + 30, a + 120)
        case.lineTo(-case_w, a + 52)
        case.closeSubpath()
        p.setPen(cpen(c.c("line"), 1))
        p.setBrush(mix(cast, c.c("canvas"), 0.35))
        p.drawPath(case)
        oil = QPainterPath()
        oil.addRect(QRectF(-case_w + 28, a + 92, 2 * case_w - 56, 26))
        oilc = c.c("oil")
        oilc.setAlpha(150)
        p.setBrush(oilc)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPath(oil)
        self.add_hit(case, "block", p)
        self.add_hit(oil, "sump", p)

        # ---------------------------------------------------------- block with water jacket
        top = head_y
        blk_l = -(R + wall + jacket + wall)
        blk = QPainterPath()
        blk.addRect(QRectF(blk_l, top, -2 * blk_l, liner_bottom - top))
        bore_cut = QPainterPath()
        bore_cut.addRect(QRectF(-R, top, B, liner_bottom - top + 1))
        jl = QPainterPath()
        jl.addRect(QRectF(-R - wall - jacket, top + 10, jacket, (liner_bottom - top) * 0.62))
        jr = QPainterPath()
        jr.addRect(QRectF(R + wall, top + 10, jacket, (liner_bottom - top) * 0.62))
        body = blk.subtracted(bore_cut).subtracted(jl).subtracted(jr)
        grad = QLinearGradient(blk_l, 0, -blk_l, 0)
        grad.setColorAt(0, mix(cast, c.c("text"), 0.06))
        grad.setColorAt(0.5, cast)
        grad.setColorAt(1, mix(cast, c.c("canvas"), 0.3))
        p.setBrush(grad)
        p.setPen(cpen(c.c("line"), 1))
        p.drawPath(body)
        self.add_hit(body, "block", p)
        water = c.c("accent2")
        water.setAlpha(110)
        p.setBrush(water)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPath(jl)
        p.drawPath(jr)
        self.add_hit(jl, "water_jacket", p)
        self.add_hit(jr, "water_jacket", p)
        # liner hone marks
        p.setPen(cpen(mix(cast, c.c("text"), 0.2), 1))
        liner = QPainterPath()
        liner.addRect(QRectF(-R - 2, top, 2, liner_bottom - top))
        liner.addRect(QRectF(R, top, 2, liner_bottom - top))
        p.setBrush(mix(metal_d, cast, 0.5))
        p.drawPath(liner)
        self.add_hit(liner, "cylinder", p)

        # ---------------------------------------------------------- gas in the cylinder
        gas = QPainterPath()
        gas.addRect(QRectF(-R, head_y, B, crown_y - head_y))
        stroke = E.stroke_name(local)
        tn = max(0.0, min(1.0, (temp - 300.0) / 2400.0))
        if stroke == "intake":
            gcol = c.c("air", 90)
        elif stroke == "compression":
            gcol = mix(c.c("air", 90), heat_color(tn * 0.7), min(1.0, tn * 1.6))
            gcol.setAlpha(120)
        elif stroke == "power":
            gcol = heat_color(tn)
            gcol.setAlpha(int(110 + 120 * tn))
        else:
            gcol = mix(c.c("exhaust"), heat_color(tn), 0.4)
            gcol.setAlpha(110)
        p.setBrush(gcol)
        p.drawPath(gas)
        # flame front during combustion
        if 0.0 < burned < 0.999 and stroke in ("compression", "power"):
            p.save()
            p.setClipPath(gas)
            fx = 0.0
            fy = head_y
            rad = burned * (B * 0.9)
            rg = QRadialGradient(QPointF(fx, fy), max(rad, 1.0))
            rg.setColorAt(0.0, QColor(255, 244, 200, 230))
            rg.setColorAt(0.7, QColor(255, 140, 40, 200))
            rg.setColorAt(1.0, QColor(255, 80, 20, 0))
            p.setBrush(rg)
            p.drawEllipse(QPointF(fx, fy), rad, rad)
            p.restore()
        if stroke == "intake" and self.ctx.design.engine.fuel != "diesel":
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(c.c("fuel", 140))
            for k in range(22):
                u = ((k * 0.6180339) % 1.0)
                v = ((k * 0.381966 + self.time * 0.6) % 1.0)
                p.drawEllipse(QPointF(-R + 4 + u * (B - 8), head_y + 3 + v * max(crown_y - head_y - 6, 1)), 0.9, 0.9)
        self.add_hit(gas, "chamber", p)

        # ---------------------------------------------------------- connecting rod
        p.setPen(cpen(c.c("line"), 1))
        rod = QPainterPath()
        pin = QPointF(0, pin_y)
        dx = crank_pin.x() - pin.x()
        dy = crank_pin.y() - pin.y()
        ln = math.hypot(dx, dy)
        nx, ny = -dy / ln, dx / ln
        w_small = B * 0.13
        w_big = B * 0.22
        rod.moveTo(pin.x() + nx * w_small, pin.y() + ny * w_small)
        rod.lineTo(crank_pin.x() + nx * w_big * 0.7, crank_pin.y() + ny * w_big * 0.7)
        rod.lineTo(crank_pin.x() - nx * w_big * 0.7, crank_pin.y() - ny * w_big * 0.7)
        rod.lineTo(pin.x() - nx * w_small, pin.y() - ny * w_small)
        rod.closeSubpath()
        rod.addEllipse(pin, w_small * 1.25, w_small * 1.25)
        rod.addEllipse(crank_pin, w_big, w_big)
        rod = rod.simplified()
        rg = QLinearGradient(pin, crank_pin)
        rg.setColorAt(0, metal)
        rg.setColorAt(1, metal_d)
        p.setBrush(rg)
        p.drawPath(rod)
        self.add_hit(rod, "conrod", p)

        # ---------------------------------------------------------- crankshaft
        cw = QPainterPath()
        cw_r = a * 1.45 + 14
        phi = math.atan2(-crank_pin.y(), -crank_pin.x())
        cw.moveTo(0, 0)
        for k in range(0, 25):
            ang = phi - math.radians(62) + math.radians(124) * k / 24
            cw.lineTo(cw_r * math.cos(ang), cw_r * math.sin(ang))
        cw.closeSubpath()
        p.setBrush(mix(metal_d, cast, 0.4))
        p.drawPath(cw)
        self.add_hit(cw, "counterweight", p)
        web = QPainterPath()
        web.moveTo(0, 0)
        web.addEllipse(QPointF(0, 0), 16, 16)
        web.addEllipse(crank_pin, w_big * 0.62 + 4, w_big * 0.62 + 4)
        web = web.simplified()
        hull = QPainterPath()
        hull.moveTo(crank_pin.x() + nx * 0, crank_pin.y())
        p.setBrush(metal_d)
        arm = QPainterPath()
        cx, cy = crank_pin.x(), crank_pin.y()
        ux, uy = cx / max(a, 1e-6), cy / max(a, 1e-6)
        px_, py_ = -uy, ux
        arm.moveTo(px_ * 15, py_ * 15)
        arm.lineTo(cx + px_ * 13, cy + py_ * 13)
        arm.lineTo(cx - px_ * 13, cy - py_ * 13)
        arm.lineTo(-px_ * 15, -py_ * 15)
        arm.closeSubpath()
        crank = arm.united(web)
        p.drawPath(crank)
        p.setBrush(metal)
        p.drawEllipse(crank_pin, w_big * 0.62, w_big * 0.62)
        p.drawEllipse(QPointF(0, 0), 11, 11)
        self.add_hit(crank, "crankshaft", p)
        # rotation arrow
        p.setPen(cpen(c.c("faint"), 1, Qt.PenStyle.DashLine))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPointF(0, 0), a, a)

        # ---------------------------------------------------------- piston
        piston = QPainterPath()
        piston.addRoundedRect(QRectF(-R + 0.6, crown_y, B - 1.2, skirt_y - crown_y), 2, 2)
        cut = QPainterPath()
        cut.addRect(QRectF(-R * 0.55, pin_y - B * 0.05, R * 1.1, skirt_y - pin_y + B * 0.06))
        body_p = piston.subtracted(cut)
        pg = QLinearGradient(-R, 0, R, 0)
        pg.setColorAt(0, mix(metal, c.c("canvas"), 0.15))
        pg.setColorAt(0.45, metal)
        pg.setColorAt(1, mix(metal, c.c("canvas"), 0.35))
        p.setPen(cpen(c.c("line"), 1))
        p.setBrush(pg)
        p.drawPath(body_p)
        self.add_hit(body_p, "piston", p)
        # crown heat tint
        if stroke == "power":
            hc_col = heat_color(tn * 0.8)
            hc_col.setAlpha(int(90 * tn))
            p.setBrush(hc_col)
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRect(QRectF(-R + 0.6, crown_y, B - 1.2, 3))
        # rings
        rings = QPainterPath()
        for k, yy in enumerate((crown_y + B * 0.06, crown_y + B * 0.11, crown_y + B * 0.17)):
            rings.addRect(QRectF(-R - 0.6, yy, B + 1.2, B * (0.022 if k < 2 else 0.032)))
        p.setBrush(c.c("metal_dark"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPath(rings)
        self.add_hit(stroker_path(rings, 3), "rings", p)
        # wrist pin
        wp = QPainterPath()
        wp.addEllipse(pin, w_small, w_small)
        p.setBrush(c.c("metal"))
        p.setPen(cpen(c.c("line"), 1))
        p.drawPath(wp)
        self.add_hit(wp, "wrist_pin", p)

        # ---------------------------------------------------------- cylinder head, ports, valves, cams
        va = math.radians(_valve_angle(e))
        dvi = e.intake_valve_diameter
        dve = e.exhaust_valve_diameter
        head_h = B * 0.95 + 40
        head_top = head_y - head_h
        hb = QPainterPath()
        hb.addRect(QRectF(blk_l - 6, head_top, -2 * blk_l + 12, head_h))
        # valve axes: seat centres on the head face
        xi = -R * 0.48
        xe = R * 0.50
        # ports: curved channels from the sides into the seats
        port_in = QPainterPath()
        pw_i = dvi * 0.86
        port_in.moveTo(blk_l - 6, head_y - head_h * 0.55 - pw_i / 2)
        port_in.cubicTo(xi - 30, head_y - head_h * 0.55 - pw_i / 2, xi - dvi * 0.2, head_y - pw_i * 1.2,
                        xi - dvi / 2, head_y)
        port_in.lineTo(xi + dvi / 2, head_y)
        port_in.cubicTo(xi + dvi * 0.2, head_y - pw_i * 0.4, xi - 20, head_y - head_h * 0.55 + pw_i / 2,
                        blk_l - 6, head_y - head_h * 0.55 + pw_i / 2)
        port_in.closeSubpath()
        port_ex = QPainterPath()
        pw_e = dve * 0.84
        port_ex.moveTo(-blk_l + 6, head_y - head_h * 0.55 - pw_e / 2)
        port_ex.cubicTo(xe + 30, head_y - head_h * 0.55 - pw_e / 2, xe + dve * 0.2, head_y - pw_e * 1.2,
                        xe + dve / 2, head_y)
        port_ex.lineTo(xe - dve / 2, head_y)
        port_ex.cubicTo(xe - dve * 0.2, head_y - pw_e * 0.4, xe + 20, head_y - head_h * 0.55 + pw_e / 2,
                        -blk_l + 6, head_y - head_h * 0.55 + pw_e / 2)
        port_ex.closeSubpath()
        head_body = hb.subtracted(port_in).subtracted(port_ex)
        hg = QLinearGradient(0, head_top, 0, head_y)
        hg.setColorAt(0, mix(cast, c.c("canvas"), 0.2))
        hg.setColorAt(1, cast)
        p.setBrush(hg)
        p.setPen(cpen(c.c("line"), 1))
        p.drawPath(head_body)
        self.add_hit(head_body, "head", p)
        # port contents
        ain = c.c("air", 70 + int(110 * min(1.0, lift_in / max(e.intake_lift, 1))))
        p.setBrush(ain)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPath(port_in)
        aex = mix(c.c("exhaust"), heat_color(0.55), 0.3)
        aex.setAlpha(70 + int(110 * min(1.0, lift_ex / max(e.exhaust_lift, 1))))
        p.setBrush(aex)
        p.drawPath(port_ex)
        self.add_hit(port_in, "intake_port", p)
        self.add_hit(port_ex, "exhaust_port", p)
        # flow particles
        self._particles(p, port_in, lift_in / max(e.intake_lift, 1), c.c("text", 200), inward=True)
        self._particles(p, port_ex, lift_ex / max(e.exhaust_lift, 1), c.c("text", 160), inward=False)

        # valves (poppet): stem along the valve axis, head on the seat, pushed down by lift
        for side, xv, dv, lift, pid, cam_pid, spring_pid, cam_lift_fn, peak in (
                (-1, xi, dvi, lift_in, "intake_valve", "camshaft_in", "valve_spring", E.intake_lift, e.intake_lift),
                (1, xe, dve, lift_ex, "exhaust_valve", "camshaft_ex", "valve_spring", E.exhaust_lift, e.exhaust_lift)):
            ang = side * va
            ax, ay = math.sin(ang), -math.cos(ang)      # axis direction (up the stem)
            seat = QPointF(xv, head_y)
            hx, hy = seat.x() - ax * lift, seat.y() - ay * lift
            stem_len = head_h * 0.95
            tip = QPointF(hx + ax * stem_len, hy + ay * stem_len)
            v = QPainterPath()
            perp = (-ay, ax)
            v.moveTo(hx + perp[0] * dv / 2, hy + perp[1] * dv / 2)
            v.lineTo(hx - perp[0] * dv / 2, hy - perp[1] * dv / 2)
            v.lineTo(hx - perp[0] * dv / 2 + ax * 3, hy - perp[1] * dv / 2 + ay * 3)
            v.lineTo(hx - perp[0] * 3.5 + ax * dv * 0.45, hy - perp[1] * 3.5 + ay * dv * 0.45)
            v.lineTo(tip.x() - perp[0] * 3.5, tip.y() - perp[1] * 3.5)
            v.lineTo(tip.x() + perp[0] * 3.5, tip.y() + perp[1] * 3.5)
            v.lineTo(hx + perp[0] * 3.5 + ax * dv * 0.45, hy + perp[1] * 3.5 + ay * dv * 0.45)
            v.lineTo(hx + perp[0] * dv / 2 + ax * 3, hy + perp[1] * dv / 2 + ay * 3)
            v.closeSubpath()
            vcol = mix(metal, c.c("hot"), 0.25) if side > 0 else metal
            p.setBrush(vcol)
            p.setPen(cpen(c.c("line"), 1))
            p.drawPath(v)
            self.add_hit(v, pid, p)
            # spring (zig-zag) between retainer and head
            sp = QPainterPath()
            s0 = QPointF(seat.x() + ax * stem_len * 0.50, seat.y() + ay * stem_len * 0.50)
            s1 = QPointF(tip.x() - ax * 14, tip.y() - ay * 14)
            coils = 9
            sw = dv * 0.36
            sp.moveTo(s0)
            for k in range(1, coils * 2 + 1):
                u = k / (coils * 2)
                bx = s0.x() + (s1.x() - s0.x()) * u + perp[0] * sw * (1 if k % 2 else -1)
                by = s0.y() + (s1.y() - s0.y()) * u + perp[1] * sw * (1 if k % 2 else -1)
                sp.lineTo(bx, by)
            sp.lineTo(s1)
            p.setPen(pen(c.c("accent2"), 1.6))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(sp)
            self.add_hit(stroker_path(sp, 8), spring_pid, p)
            # retainer
            p.setPen(cpen(c.c("line"), 1))
            p.setBrush(metal_d)
            rt = QPainterPath()
            rt.moveTo(s1.x() + perp[0] * sw * 1.2, s1.y() + perp[1] * sw * 1.2)
            rt.lineTo(s1.x() - perp[0] * sw * 1.2, s1.y() - perp[1] * sw * 1.2)
            rt.lineTo(s1.x() - perp[0] * sw * 0.6 + ax * 5, s1.y() - perp[1] * sw * 0.6 + ay * 5)
            rt.lineTo(s1.x() + perp[0] * sw * 0.6 + ax * 5, s1.y() + perp[1] * sw * 0.6 + ay * 5)
            rt.closeSubpath()
            p.drawPath(rt)
            # cam above the stem tip (bucket follower)
            base = 15.0
            cam_c = QPointF(seat.x() + ax * (stem_len + base + 6 + 0.0), seat.y() + ay * (stem_len + base + 6))
            follower = QPainterPath()
            fw = dv * 0.55
            ft = QPointF(tip.x() + ax * 1, tip.y() + ay * 1)
            follower.moveTo(ft.x() + perp[0] * fw, ft.y() + perp[1] * fw)
            follower.lineTo(ft.x() - perp[0] * fw, ft.y() - perp[1] * fw)
            follower.lineTo(ft.x() - perp[0] * fw + ax * 5, ft.y() - perp[1] * fw + ay * 5)
            follower.lineTo(ft.x() + perp[0] * fw + ax * 5, ft.y() + perp[1] * fw + ay * 5)
            follower.closeSubpath()
            p.setBrush(metal)
            p.drawPath(follower)
            cam = QPainterPath()
            facing = math.atan2(-ay, -ax)          # direction from cam centre towards the valve
            for k in range(0, 361, 4):
                phi = math.radians(k)
                cyc_angle = (local + 2.0 * k) % 720.0   # cam turns at half crank speed
                rr = base + cam_lift_fn(e, cyc_angle, self.page.rpm)
                a_ = facing + phi
                pt = QPointF(cam_c.x() + rr * math.cos(a_), cam_c.y() + rr * math.sin(a_))
                if k == 0:
                    cam.moveTo(pt)
                else:
                    cam.lineTo(pt)
            cam.closeSubpath()
            p.setBrush(mix(metal_d, metal, 0.3))
            p.drawPath(cam)
            p.setBrush(c.c("canvas"))
            p.drawEllipse(cam_c, 4, 4)
            self.add_hit(cam, cam_pid, p)
            _ = peak

        # spark plug or injector
        plug = QPainterPath()
        plug.addRect(QRectF(-4.5, head_y - head_h * 0.78, 9, head_h * 0.78 - 2))
        plug.addRect(QRectF(-8, head_y - head_h * 0.98, 16, head_h * 0.22))
        plug = plug.simplified()
        p.setBrush(QColor("#e9e4d6") if not THEME.p.dark else QColor("#d8d2c2"))
        p.setPen(cpen(c.c("line"), 1))
        p.drawPath(plug)
        diesel = e.fuel == "diesel"
        self.add_hit(plug, "injector" if diesel else "spark_plug", p)
        start = 360.0 - e.spark_advance + (6.0 if diesel else 0.0)
        if (local - start) % 720.0 < 6.0:
            p.setPen(Qt.PenStyle.NoPen)
            col = c.c("fuel") if diesel else QColor(180, 220, 255)
            for k in range(8):
                ang = k * math.pi / 4 + self.time
                ln = 6 + 4 * (k % 2)
                p.setPen(pen(col, 1.2))
                p.drawLine(QPointF(0, head_y - 1), QPointF(math.cos(ang) * ln, head_y - 1 + abs(math.sin(ang)) * ln))
        # head gasket line
        p.setPen(cpen(c.c("faint"), 1, Qt.PenStyle.DashLine))
        p.drawLine(QPointF(blk_l - 6, head_y), QPointF(-blk_l + 6, head_y))

        # TDC/BDC marks
        p.setPen(cpen(c.c("faint"), 1, Qt.PenStyle.DotLine))
        bdc_crown = -(L - a) - ch
        for yy in (crown_tdc, bdc_crown):
            p.drawLine(QPointF(-blk_l + 14, yy), QPointF(-blk_l + 40, yy))
        tdc_marker = QPainterPath()
        tdc_marker.addRect(QRectF(-blk_l + 12, crown_tdc - 4, 60, bdc_crown - crown_tdc + 8))
        self.add_hit(tdc_marker, "tdc", p)
        self._marks = (QPointF(-blk_l + 42, crown_tdc), QPointF(-blk_l + 42, bdc_crown))
        self._anchors = {
            "head": QPointF(blk_l - 6, head_top + 10),
            "intake_port": QPointF(blk_l + 4, head_y - head_h * 0.55),
            "exhaust_port": QPointF(-blk_l - 4, head_y - head_h * 0.55),
            "piston": QPointF(-R + 6, crown_y + B * 0.25),
            "conrod": QPointF((pin.x() + crank_pin.x()) / 2, (pin.y() + crank_pin.y()) / 2),
            "crankshaft": QPointF(0, 0),
            "water_jacket": QPointF(-R - wall - jacket / 2, top + 40),
            "chamber": QPointF(R * 0.7, (head_y + crown_y) / 2),
            "sump": QPointF(case_w - 40, a + 104),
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
        names = {"head": t("mod.engine")}
        _ = names
        for pid, (dx, dy) in {"intake_port": (-40, -40), "exhaust_port": (40, -40), "head": (-30, -24),
                              "water_jacket": (-60, 10), "piston": (-70, 0), "conrod": (-80, 30),
                              "crankshaft": (-110, 40), "chamber": (70, 0), "sump": (40, 20)}.items():
            if pid in an:
                from .. import knowledge
                self.callout(p, self.map(an[pid].x(), an[pid].y()), knowledge.entry(pid)[0], dx, dy, pid=pid)
        if hasattr(self, "_marks"):
            for pt, lab in zip(self._marks, ("TDC/ÜÖN" if False else ("ÜÖN" if t("ax.rpm") == "devir/dk" else "TDC"),
                                             "AÖN" if t("ax.rpm") == "devir/dk" else "BDC")):
                q = self.map(pt.x(), pt.y())
                self.label(p, QPointF(q.x() + 4, q.y()), lab, THEME.c("faint"), 7.5, mono=True)
        if self.page.cycle.knock_index > 1.0:
            self.label(p, QPointF(20, self.height() - 24), "⚠ " + t("r.knock") +
                       f"  ({self.page.cycle.knock_index:.2f})", THEME.c("bad"), 10, bold=True, bg=True)


class CylinderStrip(Canvas):
    """All cylinders side by side (two rows for V and boxer engines) with their current stroke."""

    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, QRectF(0, 0, 1000, 520))
        self.page = page

    def _layout(self):
        e = self.ctx.design.engine
        n = int(e.cylinders)
        twin = e.layout in ("v", "boxer") and n > 1
        per_row = (n + 1) // 2 if twin else n
        cell = 1000.0 / max(per_row, 1)
        g = E.geometry(e)
        k = min(cell * 0.6, 150.0) / e.bore
        a = e.stroke / 2 * k
        L = e.rod_length * k
        Bv = e.bore * k
        clear = g.vc / g.area * 1000 * k
        reach = a + L + Bv * 0.34 + clear + 70     # crank centre to the label above the head
        return e, n, twin, per_row, cell, k, a, L, Bv, clear, reach

    def prepare(self) -> None:
        e, n, twin, per_row, cell, k, a, L, Bv, clear, reach = self._layout()
        below = reach if twin else a + 40
        self.scene = QRectF(-20, -reach - 20, 1040, reach + below + 40)

    def paint_scene(self, p: QPainter) -> None:
        e, n, twin, per_row, cell, k, a, L, Bv, clear, reach = self._layout()
        phases = E.cylinder_phases(e)
        cyc = self.page.cycle
        rows = [list(range(0, n, 2)), list(range(1, n, 2))] if twin else [list(range(n))]
        p.setPen(cpen(THEME.c("line"), 1))
        p.setBrush(THEME.c("metal_dark"))
        p.drawRect(QRectF(0, -6, 1000, 12))
        crank_hit = QPainterPath()
        crank_hit.addRect(QRectF(0, -12, 1000, 24))
        self.add_hit(crank_hit, "crankshaft", p)
        for r_i, row in enumerate(rows):
            sgn = -1 if r_i == 0 else 1
            for j, ci in enumerate(row):
                cx = cell * (j + 0.5)
                local = (self.page.theta - phases[ci]) % 720.0
                kk = min(int(round(local / (cyc.theta[1] - cyc.theta[0]))), len(cyc.theta) - 1)
                tr = math.radians(local)
                pin_dist = a * math.cos(tr) + math.sqrt(L * L - (a * math.sin(tr)) ** 2)
                crown = sgn * (pin_dist + Bv * 0.34)
                head = sgn * (a + L + Bv * 0.34 + clear)
                liner_end = sgn * (L - a - Bv * 0.1)
                stroke = E.stroke_name(local)
                tn = max(0.0, min(1.0, (cyc.temperature[kk] - 300) / 2400))
                col = {"intake": THEME.c("air", 120), "compression": mix(THEME.c("air", 120), heat_color(tn), 0.5),
                       "power": heat_color(tn), "exhaust": THEME.c("exhaust", 140)}[stroke]
                # block around the bore
                blk = QRectF(cx - Bv / 2 - 8, min(head, liner_end) - (8 if sgn < 0 else 0), Bv + 16,
                             abs(head - liner_end) + 8)
                p.setPen(cpen(THEME.c("line"), 1))
                p.setBrush(THEME.c("cast"))
                p.drawRect(blk)
                p.setBrush(THEME.c("canvas"))
                p.drawRect(QRectF(cx - Bv / 2, min(head, liner_end), Bv, abs(head - liner_end)))
                y0, y1 = sorted((head, crown))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(col)
                p.drawRect(QRectF(cx - Bv / 2, y0, Bv, y1 - y0))
                pis_h = Bv * 0.62
                pis = QRectF(cx - Bv / 2 + 1, crown if sgn < 0 else crown - pis_h, Bv - 2, pis_h)
                p.setBrush(mix(THEME.c("metal"), THEME.c("hot"), 0.3 * tn) if stroke == "power" else THEME.c("metal"))
                p.setPen(cpen(THEME.c("line"), 1))
                p.drawRoundedRect(pis, 2, 2)
                pin = QPointF(cx, sgn * pin_dist)
                cp = QPointF(cx + a * math.sin(tr), sgn * a * math.cos(tr))
                p.setPen(pen(THEME.c("metal_dark"), max(3.0, Bv * 0.13)))
                p.drawLine(pin, cp)
                p.setPen(cpen(THEME.c("line"), 1))
                p.setBrush(THEME.c("metal"))
                p.drawEllipse(cp, Bv * 0.09, Bv * 0.09)
                hit = QPainterPath()
                hit.addRect(blk)
                self.add_hit(hit, "firing", p)
                ly = head - 46 if sgn < 0 else head + 8
                p.setPen(THEME.c("text"))
                p.setFont(THEME.font(11, mono=True, bold=True))
                p.save()
                p.resetTransform()
                q = self.map(cx, ly + 10)
                p.drawText(QRectF(q.x() - 50, q.y() - 10, 100, 20), Qt.AlignmentFlag.AlignCenter, f"#{ci + 1}")
                p.setFont(THEME.font(7.5, bold=True, caps=True))
                p.setPen(THEME.c("accent") if stroke == "power" else THEME.c("dim"))
                p.drawText(QRectF(q.x() - 70, q.y() + 10, 140, 14), Qt.AlignmentFlag.AlignCenter, t("stroke." + stroke))
                p.restore()

    def paint_overlay(self, p: QPainter) -> None:
        e = self.ctx.design.engine
        order = "–".join(str(c) for c in E.firing_sequence(e))
        order += "   (" + " / ".join(f"{x:.0f}°" for x in E.firing_intervals(e)) + ")"
        self.label(p, QPointF(20, 24), f"{t('p.layout')}: {t('e.' + e.layout)} {e.cylinders}   ·   "
                   f"{knowledge_title('firing')}: {order}", THEME.c("text"), 10, bold=True, bg=True)
        self.label(p, QPointF(20, 46), f"θ = {self.page.theta % 720:6.1f}°", THEME.c("dim"), 9, mono=True, bg=True)


def knowledge_title(pid: str) -> str:
    from .. import knowledge
    return knowledge.entry(pid)[0]
