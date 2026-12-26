"""Shared application state: the design being edited, its analysis, settings and undo history."""
from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, QTimer, Signal

from ..core import chassis as C
from ..core import engine as E
from ..core import vehicle as V
from ..core.design import CarDesign, get_path, set_path
from ..core.presets import hatch


def config_dir() -> Path:
    if sys.platform.startswith("win"):
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    d = base / "torquez"
    d.mkdir(parents=True, exist_ok=True)
    return d


DEFAULT_SETTINGS: dict[str, Any] = {
    "language": "tr",
    "theme": "workshop",
    "ui_font": "Inter",
    "mono_font": "JetBrains Mono",
    "font_size": 10,
    "power_unit": "kw",
    "check_updates": True,
    "fps": 60,
    "simple": False,
    "antialias": True,
    "recent": [],
    "last_update_check": 0,
    "geometry": None,
}


class Settings:
    def __init__(self) -> None:
        self.path = config_dir() / "settings.json"
        self.data = dict(DEFAULT_SETTINGS)
        try:
            self.data.update(json.loads(self.path.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            pass

    def __getitem__(self, k: str) -> Any:
        return self.data.get(k, DEFAULT_SETTINGS.get(k))

    def __setitem__(self, k: str, v: Any) -> None:
        self.data[k] = v
        self.save()

    def save(self) -> None:
        try:
            self.path.write_text(json.dumps(self.data, indent=2, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass

    def add_recent(self, path: str) -> None:
        rec = [p for p in self["recent"] if p != path]
        rec.insert(0, path)
        self["recent"] = rec[:10]


@dataclass
class Analysis:
    curve: list[E.CurvePoint]
    engine: E.EngineSummary
    report: V.Report
    gears: list[C.GearRow]
    braking: list[V.BrakeFrame]
    skidpad: V.Skidpad
    lap: V.Lap


def analyse(design: CarDesign) -> Analysis:
    rep = V.full_report(design)
    curve = E.torque_curve(design)
    return Analysis(curve, rep.engine, rep, C.gear_table(design), V.braking_run(design), V.skidpad(design),
                    V.lap(design, curve))


class Context(QObject):
    designChanged = Signal()        # any parameter changed (immediately)
    analysisReady = Signal()        # recomputed numbers are available
    languageChanged = Signal()
    themeChanged = Signal()
    fileChanged = Signal()
    compareChanged = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.settings = Settings()
        self.design: CarDesign = hatch()
        self.path: str | None = None
        self.dirty = False
        self.analysis: Analysis = analyse(self.design)
        self.compare: CarDesign | None = None
        self.compare_name = ""
        self.compare_analysis: Analysis | None = None
        self._undo: list[str] = []
        self._redo: list[str] = []
        self._snapshot = self.design.to_json()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(140)
        self._timer.timeout.connect(self._recompute)
        self._commit_timer = QTimer(self)
        self._commit_timer.setSingleShot(True)
        self._commit_timer.setInterval(600)
        self._commit_timer.timeout.connect(self._commit_undo)

    # ------------------------------------------------------------ editing
    def get(self, path: str) -> Any:
        return get_path(self.design, path)

    def set(self, path: str, value: Any) -> None:
        if get_path(self.design, path) == value:
            return
        set_path(self.design, path, value)
        self.touch()

    def touch(self) -> None:
        self.dirty = True
        self.designChanged.emit()
        self._timer.start()
        self._commit_timer.start()

    def _commit_undo(self) -> None:
        now = self.design.to_json()
        if now != self._snapshot:
            self._undo.append(self._snapshot)
            self._undo = self._undo[-200:]
            self._redo.clear()
            self._snapshot = now

    def _recompute(self) -> None:
        self.analysis = analyse(self.design)
        self.analysisReady.emit()

    def recompute_now(self) -> None:
        self._timer.stop()
        self._recompute()

    def replace(self, design: CarDesign, path: str | None = None, dirty: bool = False) -> None:
        self._commit_undo()
        if self.design.to_json() != design.to_json():
            self._undo.append(self.design.to_json())
            self._redo.clear()
        self.design = design
        self._snapshot = design.to_json()
        self.path = path
        self.dirty = dirty
        self.designChanged.emit()
        self.fileChanged.emit()
        self.recompute_now()

    def can_undo(self) -> bool:
        return bool(self._undo) or self.design.to_json() != self._snapshot

    def can_redo(self) -> bool:
        return bool(self._redo)

    def undo(self) -> None:
        self._commit_timer.stop()
        self._commit_undo()
        if not self._undo:
            return
        self._redo.append(self.design.to_json())
        state = self._undo.pop()
        self.design = CarDesign.from_dict(json.loads(state))
        self._snapshot = state
        self.dirty = True
        self.designChanged.emit()
        self.recompute_now()

    def redo(self) -> None:
        if not self._redo:
            return
        self._undo.append(self.design.to_json())
        state = self._redo.pop()
        self.design = CarDesign.from_dict(json.loads(state))
        self._snapshot = state
        self.dirty = True
        self.designChanged.emit()
        self.recompute_now()

    # ------------------------------------------------------------ comparison
    def set_compare(self, design: CarDesign | None, name: str = "") -> None:
        self.compare = design
        self.compare_name = name or (design.name if design else "")
        self.compare_analysis = analyse(design) if design is not None else None
        self.compareChanged.emit()

    # ------------------------------------------------------------ units
    def power(self, kw: float) -> tuple[float, str]:
        u = self.settings["power_unit"]
        if u == "ps":
            return kw * 1.35962, "PS"
        if u == "hp":
            return kw * 1.34102, "hp"
        return kw, "kW"
