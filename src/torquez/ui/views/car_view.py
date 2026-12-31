"""The whole car on a studio floor: painted, see-through with its machinery, or pulled apart."""
from __future__ import annotations

from typing import Any

from PySide6.QtCore import QPointF
from PySide6.QtGui import QPainter

from ...core import engine as E
from ..gfx import car as K
from ..gfx import chassis as CH
from ..gfx.mesh import T
from ..i18n import t
from ..theme import THEME
from .scene3d import OrbitCanvas, studio


class Car3D(OrbitCanvas):
    YAW, PITCH, FOV = -36.0, 9.0, 24.0

    def __init__(self, ctx, page) -> None:
        super().__init__(ctx, page)
        self.wheel_a = 0.0
        self._skin: Any = None

    def bounds(self):
        b = self.ctx.design.body
        ex = float(self.page.demo.get("explode", 0.0))
        return (b.length / 2, 0.0, b.height * 0.40 + ex * 520), b.length * (0.44 + 0.16 * ex)

    def nodes(self):
        d = self.ctx.design
        demo = self.page.demo
        ex = float(demo.get("explode", 0.0))
        xray = bool(demo.get("xray", False))
        inside = bool(demo.get("engine", True)) and (xray or ex > 0.01)
        bd = self.body(d)
        lift = T(0, 0, ex * 1150)
        if inside:
            ns = CH.running_gear(d, self.wheel_a * 200, self.wheel_a, lift=ex * 330)
            b, sk = K.body_nodes(d, lift, 0.13 if xray and ex < 0.01 else 1.0, bd=bd)
            K.with_text(sk, d)
            ns += b
        else:
            ns, sk = K.car_nodes(d, self.wheel_a, body=lift, alpha=0.13 if xray else 1.0, bd=bd)
        self._skin = sk
        return ns

    def look(self):
        return studio(floor=0.0, reflect=0.11, car=self._skin)

    def paint_scene(self, p: QPainter) -> None:
        ns = self.nodes()                # sets the skin that look() needs
        self.shoot(p, ns, self.camera(), self.look())

    def paint_overlay(self, p: QPainter) -> None:
        d = self.ctx.design
        rep = self.ctx.analysis.report
        pw, unit = self.ctx.power(rep.engine.peak_power_kw)
        self.label(p, QPointF(20, 28), d.name, THEME.c("text"), 15, bold=True)
        self.label(p, QPointF(20, 54), f"{t('e.' + d.body.style)} · {t('e.' + d.driveline.drive)} · {t('e.' + d.engine.layout)}{d.engine.cylinders} "
                   f"{E.geometry(d.engine).displacement_cc / 1000:.1f} · {pw:.0f} {unit} · {rep.mass:,.0f} kg".replace(",", " "), THEME.c("dim"), 9)
