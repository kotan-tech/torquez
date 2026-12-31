from __future__ import annotations

import math
from typing import Any

from ..page import Page
from ..views.car_view import Car3D
from ..widgets import P

PAINTS = ["orange", "red", "yellow", "green", "blue", "white", "silver", "graphite"]


class GaragePage(Page):
    key = "garage"
    view_keys = []
    chart_keys = []

    def default_demo(self) -> dict[str, Any]:
        return {"xray": False, "engine": True, "explode": 0.0, "spin": True}

    def spec(self) -> list[P]:
        return [
            P("group", label="pg.demo"),
            P("bool", "demo.xray", label="d.xray", part="profile"),
            P("bool", "demo.engine", label="d.show_engine", part="block"),
            P("float", "demo.explode", 0.0, 1.0, 0.05, "", 2, label="d.explode"),
            P("bool", "demo.spin", label="a.play"),
            P("enum", "body.paint", options=PAINTS, part="profile"),
            P("group", label="pg.dimensions"),
            P("enum", "body.style", options=["sedan", "hatchback", "coupe", "suv", "pickup", "roadster"], part="profile"),
            P("float", "body.length", 3000, 6000, 5, "mm", 0, part="profile"),
            P("float", "body.width", 1500, 2200, 5, "mm", 0, part="drag"),
            P("float", "body.height", 1000, 2000, 5, "mm", 0, part="drag"),
            P("float", "body.wheelbase", 2000, 3600, 5, "mm", 0, part="wheelbase"),
            P("float", "body.ground_clearance", 60, 300, 1, "mm", 0, part="cog"),
            P("text", "tyres.front", part="size_code"),
            P("text", "tyres.rear", part="size_code"),
            P("bool", "aero.wing", part="wing"),
        ]

    def build(self) -> None:
        self.car = Car3D(self.ctx, self)
        self.views = [self.car]
        self.charts = []

    def on_param(self, path: str, value: Any) -> None:
        self.car.update()

    def on_design(self) -> None:
        self.car.update()

    def tick(self, dt: float) -> None:
        if self.demo.get("spin", True):
            self.car.yaw += dt * 0.22
            self.car.wheel_a += dt * 0.5
            self.car.update()

    def progress(self) -> tuple[float, str]:
        a = math.degrees(self.car.yaw) % 360
        return a / 360, f"{a:5.1f}°"

    def scrub(self, u: float) -> None:
        self.car.yaw = math.radians(u * 360)
        self.car.update()
