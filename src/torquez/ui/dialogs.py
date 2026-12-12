"""Settings, help text and the update check."""
from __future__ import annotations

import json
import subprocess
import sys
import urllib.request

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QMessageBox,
                               QSpinBox, QTabWidget, QTextBrowser, QVBoxLayout, QWidget)

from .. import __version__
from .i18n import LANGS, t
from .theme import PALETTES


class SettingsDialog(QDialog):
    def __init__(self, ctx, win) -> None:
        super().__init__(win)
        self.ctx = ctx
        self.win = win
        self.setWindowTitle(t("set.title"))
        self.setMinimumWidth(520)
        lay = QVBoxLayout(self)
        tabs = QTabWidget()
        lay.addWidget(tabs)
        s = ctx.settings
        # general
        g = QWidget()
        fg = QFormLayout(g)
        self.lang = QComboBox()
        for k, name in LANGS.items():
            self.lang.addItem(name, k)
        self.lang.setCurrentIndex(max(0, self.lang.findData(s["language"])))
        fg.addRow(t("set.language"), self.lang)
        self.simple = QCheckBox()
        self.simple.setChecked(bool(s["simple"]))
        fg.addRow(t("set.simple_default"), self.simple)
        self.fps = QSpinBox()
        self.fps.setRange(15, 120)
        self.fps.setValue(int(s["fps"]))
        fg.addRow(t("set.fps"), self.fps)
        tabs.addTab(g, t("set.general"))
        # appearance
        a = QWidget()
        fa = QFormLayout(a)
        self.theme = QComboBox()
        for k in PALETTES:
            self.theme.addItem(t("theme." + k), k)
        self.theme.setCurrentIndex(max(0, self.theme.findData(s["theme"])))
        fa.addRow(t("set.theme"), self.theme)
        fams = sorted(QFontDatabase.families())
        self.ui_font = QComboBox()
        self.ui_font.addItems(fams)
        self.ui_font.setCurrentText(s["ui_font"])
        self.ui_font.setEditable(True)
        fa.addRow(t("set.ui_font"), self.ui_font)
        self.mono = QComboBox()
        self.mono.addItems([f for f in fams if QFontDatabase.isFixedPitch(f)] or fams)
        self.mono.setCurrentText(s["mono_font"])
        self.mono.setEditable(True)
        fa.addRow(t("set.mono_font"), self.mono)
        self.size = QSpinBox()
        self.size.setRange(8, 16)
        self.size.setValue(int(s["font_size"]))
        fa.addRow(t("set.font_size"), self.size)
        self.aa = QCheckBox()
        self.aa.setChecked(bool(s["antialias"]))
        fa.addRow(t("set.antialias"), self.aa)
        fa.addRow(QLabel(t("set.restart_note")))
        tabs.addTab(a, t("set.appearance"))
        # units
        u = QWidget()
        fu = QFormLayout(u)
        self.power = QComboBox()
        for k in ("kw", "ps", "hp"):
            self.power.addItem(t("e." + k), k)
        self.power.setCurrentIndex(max(0, self.power.findData(s["power_unit"])))
        fu.addRow(t("set.power_unit"), self.power)
        tabs.addTab(u, t("set.units"))
        # updates
        up = QWidget()
        fup = QFormLayout(up)
        self.upd = QCheckBox()
        self.upd.setChecked(bool(s["check_updates"]))
        fup.addRow(t("set.check_updates"), self.upd)
        tabs.addTab(up, t("set.updates"))
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.apply)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def apply(self) -> None:
        s = self.ctx.settings
        s["simple"] = self.simple.isChecked()
        s["fps"] = self.fps.value()
        s["power_unit"] = self.power.currentData()
        s["check_updates"] = self.upd.isChecked()
        s["antialias"] = self.aa.isChecked()
        s["ui_font"] = self.ui_font.currentText()
        s["mono_font"] = self.mono.currentText()
        s["font_size"] = self.size.value()
        self.win.timer.setInterval(int(1000 / self.fps.value()))
        self.win.apply_fonts()
        if self.theme.currentData() != s["theme"]:
            self.win.set_theme(self.theme.currentData())
        if self.lang.currentData() != s["language"]:
            self.win.set_language(self.lang.currentData())
        else:
            for pg in self.win.pages:
                pg.on_analysis()
        self.win.stats.update()
        self.accept()


class TextDialog(QDialog):
    def __init__(self, title: str, html: str, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(640, 520)
        lay = QVBoxLayout(self)
        tb = QTextBrowser()
        tb.setHtml(html)
        tb.setOpenExternalLinks(True)
        lay.addWidget(tb)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)


def _vtuple(v: str) -> tuple[int, ...]:
    out = []
    for part in v.split("."):
        num = "".join(ch for ch in part if ch.isdigit())
        out.append(int(num or 0))
    return tuple(out)


def latest_version(timeout: float = 6.0) -> str:
    with urllib.request.urlopen("https://pypi.org/pypi/torquez/json", timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))["info"]["version"]


class _Check(QThread):
    done = Signal(str, str)

    def run(self) -> None:
        try:
            self.done.emit(latest_version(), "")
        except Exception as ex:   # noqa: BLE001 - network errors of every kind end up here
            self.done.emit("", str(ex))


def check_updates(win, quiet: bool = False) -> None:
    th = _Check(win)
    win._update_thread = th

    def finished(latest: str, err: str) -> None:
        if err:
            if not quiet:
                QMessageBox.warning(win, t("a.update"), t("up.failed", err))
            return
        if _vtuple(latest) <= _vtuple(__version__):
            if not quiet:
                QMessageBox.information(win, t("a.update"), t("up.latest", __version__))
            return
        r = QMessageBox.question(win, t("a.update"), t("up.available", latest, __version__))
        if r != QMessageBox.StandardButton.Yes:
            return
        win.statusBar().showMessage(t("up.running"))
        cmd = [sys.executable, "-m", "pip", "install", "--upgrade", "torquez"]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 and "externally-managed" in (res.stderr or ""):
            res = subprocess.run(cmd + ["--break-system-packages"], capture_output=True, text=True)
        if res.returncode == 0:
            QMessageBox.information(win, t("a.update"), t("up.done"))
        else:
            QMessageBox.warning(win, t("a.update"), t("up.failed", (res.stderr or res.stdout)[-600:]))
        win.statusBar().clearMessage()

    th.done.connect(finished, Qt.ConnectionType.QueuedConnection)
    th.start()
