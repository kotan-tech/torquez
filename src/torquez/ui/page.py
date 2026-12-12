"""A module page: views on top, charts below, inspector on the right."""
from __future__ import annotations

from typing import Any

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QSplitter, QStackedWidget, QVBoxLayout, QWidget

from .i18n import t
from .widgets import Chart, ParamPanel, P, Segmented


class Page(QWidget):
    explain = Signal(str, QPoint)      # part id, global position
    key = "page"
    view_keys: list[str] = []
    chart_keys: list[str] = []

    def __init__(self, ctx) -> None:
        super().__init__()
        self.ctx = ctx
        self.demo: dict[str, Any] = self.default_demo()
        self.playing = True
        self.views: list[QWidget] = []
        self.charts: list[QWidget] = []

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.split = QSplitter(Qt.Orientation.Horizontal)
        outer.addWidget(self.split)

        center = QWidget()
        cl = QVBoxLayout(center)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.setSpacing(0)
        self.vsplit = QSplitter(Qt.Orientation.Vertical)
        top = QWidget()
        tl = QVBoxLayout(top)
        tl.setContentsMargins(0, 0, 0, 0)
        tl.setSpacing(0)
        head = QWidget()
        head.setObjectName("panel")
        hl = QHBoxLayout(head)
        hl.setContentsMargins(14, 0, 10, 0)
        self.title = QLabel()
        self.title.setStyleSheet("font-weight: 600;")
        hl.addWidget(self.title)
        hl.addSpacing(18)
        self.view_tabs = Segmented([t(k) for k in self.view_keys] or [""])
        self.view_tabs.changed.connect(self._show_view)
        hl.addWidget(self.view_tabs, 1)
        self.hint = QLabel()
        self.hint.setObjectName("dim")
        hl.addWidget(self.hint)
        tl.addWidget(head)
        self.view_stack = QStackedWidget()
        tl.addWidget(self.view_stack, 1)
        self.vsplit.addWidget(top)

        bottom = QWidget()
        bl = QVBoxLayout(bottom)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(0)
        chead = QWidget()
        chead.setObjectName("panel")
        chl = QHBoxLayout(chead)
        chl.setContentsMargins(14, 0, 10, 0)
        self.chart_tabs = Segmented([t(k) for k in self.chart_keys] or [""])
        self.chart_tabs.changed.connect(self._show_chart)
        chl.addWidget(self.chart_tabs, 1)
        bl.addWidget(chead)
        self.chart_stack = QStackedWidget()
        bl.addWidget(self.chart_stack, 1)
        self.vsplit.addWidget(bottom)
        self.vsplit.setStretchFactor(0, 5)
        self.vsplit.setStretchFactor(1, 3)
        cl.addWidget(self.vsplit)
        self.split.addWidget(center)

        self.inspector = ParamPanel(ctx, self.spec(), self.demo)
        self.inspector.setMinimumWidth(320)
        self.inspector.setMaximumWidth(460)
        self.inspector.changed.connect(self.on_param)
        self.inspector.explain.connect(self.explain.emit)
        self.split.addWidget(self.inspector)
        self.split.setStretchFactor(0, 1)
        self.split.setStretchFactor(1, 0)
        self.split.setSizes([1100, 350])

        self.build()
        for v in self.views:
            self.view_stack.addWidget(v)
            if hasattr(v, "partClicked"):
                v.partClicked.connect(self.explain.emit)
        for c in self.charts:
            self.chart_stack.addWidget(c)
            if isinstance(c, Chart):
                c.clicked.connect(self.explain.emit)
        if not self.charts:
            bottom.hide()
        self.ctx.analysisReady.connect(self.on_analysis)
        self.ctx.designChanged.connect(self.on_design)
        self.retranslate()
        self.on_analysis()

    # ------------------------------------------------------------- to override
    def default_demo(self) -> dict[str, Any]:
        return {}

    def spec(self) -> list[P]:
        return []

    def build(self) -> None:
        pass

    def tick(self, dt: float) -> None:
        """Advance the animation by ``dt`` seconds (already multiplied by the speed factor)."""

    def step(self, n: int) -> None:
        pass

    def restart(self) -> None:
        pass

    def progress(self) -> tuple[float, str]:
        return 0.0, ""

    def scrub(self, u: float) -> None:
        pass

    def on_param(self, path: str, value: Any) -> None:
        pass

    def on_design(self) -> None:
        pass

    def on_analysis(self) -> None:
        pass

    def live_values(self, pid: str) -> list[tuple[str, str]]:
        return []

    # ------------------------------------------------------------- helpers
    def current_view(self) -> QWidget | None:
        return self.view_stack.currentWidget()

    def _show_view(self, i: int) -> None:
        self.view_stack.setCurrentIndex(i)
        self.on_view_changed(i)

    def on_view_changed(self, i: int) -> None:
        pass

    def _show_chart(self, i: int) -> None:
        self.chart_stack.setCurrentIndex(i)

    def refresh_views(self) -> None:
        w = self.view_stack.currentWidget()
        if w is not None:
            w.update()
        c = self.chart_stack.currentWidget()
        if c is not None:
            c.update()

    def retranslate(self) -> None:
        self.title.setText(t("mod." + self.key))
        self.hint.setText(t("g.click_hint"))
        if self.view_keys:
            self.view_tabs.set_labels([t(k) for k in self.view_keys])
        else:
            self.view_tabs.hide()
        if self.chart_keys:
            self.chart_tabs.set_labels([t(k) for k in self.chart_keys])
        self.inspector.spec = self.spec()
        self.inspector.build()

    def retheme(self) -> None:
        self.view_tabs.restyle()
        self.chart_tabs.restyle()
        self.inspector.build()
        self.update()
