"""Main window: stats strip, module rail, module pages, playback bar, menus."""
from __future__ import annotations

import json
import time
import webbrowser
from pathlib import Path

from PySide6.QtCore import QElapsedTimer, QPoint, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QActionGroup, QKeySequence, QPainter, QShortcut
from PySide6.QtWidgets import (QApplication, QFileDialog, QHBoxLayout, QLabel, QListWidget,
                               QListWidgetItem, QMainWindow, QMessageBox, QStackedWidget, QVBoxLayout,
                               QWidget)

from .. import __version__
from ..core.design import CarDesign
from ..core.presets import PRESETS
from .context import Context
from .i18n import LANGS, set_lang, t
from .theme import PALETTES, THEME
from .widgets import InfoPopup, PlaybackBar

MODULES = ["overview", "engine", "transmission", "driveline", "body", "suspension", "brakes", "steering",
           "tyres", "performance", "garage"]


class StatsStrip(QWidget):
    """The live figures across the top: they change the moment a parameter changes."""

    def __init__(self, ctx: Context) -> None:
        super().__init__()
        self.ctx = ctx
        self.setFixedHeight(64)
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.stale = False

    def paintEvent(self, _ev) -> None:
        p = QPainter(self)
        p.setLayoutDirection(Qt.LayoutDirection.LayoutDirectionAuto)  # text direction follows its own script
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), THEME.c("bg"))
        p.setPen(THEME.c("line"))
        p.drawLine(0, self.height() - 1, self.width(), self.height() - 1)
        a = self.ctx.analysis
        r = a.report
        pw, pu = self.ctx.power(r.engine.peak_power_kw)
        # design name block
        p.setFont(THEME.font(7.5, bold=True, caps=True))
        p.setPen(THEME.c("dim"))
        p.drawText(QRectF(18, 10, 300, 14), Qt.AlignmentFlag.AlignLeft, "torquez")
        p.setFont(THEME.font(14, bold=True))
        p.setPen(THEME.c("text"))
        name = self.ctx.design.name + (" •" if self.ctx.dirty else "")
        p.drawText(QRectF(18, 24, 300, 28), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, name)
        items = [
            (t("st.displacement"), f"{r.engine.displacement_cc:,.0f}".replace(",", " "), "cm³"),
            (t("st.power"), f"{pw:.0f}", f"{pu} @ {r.engine.peak_power_rpm:.0f}"),
            (t("st.torque"), f"{r.engine.peak_torque:.0f}", f"Nm @ {r.engine.peak_torque_rpm:.0f}"),
            (t("st.mass"), f"{r.mass:,.0f}".replace(",", " "), "kg"),
            (t("st.ptw"), f"{self.ctx.power(r.power_to_weight)[0]:.0f}", f"{pu}/t"),
            (t("st.0100"), f"{r.run.t_0_100:.2f}", "s"),
            (t("st.quarter"), f"{r.run.quarter_time:.2f}", f"s · {r.run.quarter_speed:.0f} km/h"),
            (t("st.vmax"), f"{r.run.top_speed:.0f}", "km/h"),
            (t("st.cda"), f"{r.drag_area:.3f}", "m²"),
        ]
        x = self.width() - 16
        p.setFont(THEME.font(16, mono=True, bold=True))
        for lab, val, unit in reversed(items):
            from PySide6.QtGui import QFontMetricsF
            fv = THEME.font(16, mono=True, bold=True)
            fu = THEME.font(7.5)
            w = max(QFontMetricsF(fv).horizontalAdvance(val) + 4 + QFontMetricsF(fu).horizontalAdvance(unit.split(" ")[0]),
                    QFontMetricsF(THEME.font(7.5, caps=True, bold=True)).horizontalAdvance(lab) + 4, 70)
            x -= w
            if x < 280:
                break
            p.setFont(THEME.font(7.5, caps=True, bold=True))
            p.setPen(THEME.c("dim"))
            p.drawText(QRectF(x, 10, w, 14), Qt.AlignmentFlag.AlignLeft, lab)
            p.setFont(fv)
            p.setPen(THEME.c("faint") if self.stale else THEME.c("text"))
            vw = QFontMetricsF(fv).horizontalAdvance(val)
            p.drawText(QRectF(x, 24, vw + 2, 26), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, val)
            p.setFont(fu)
            p.setPen(THEME.c("dim"))
            p.drawText(QRectF(x + vw + 4, 30, w, 18), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                       unit.split(" ")[0])
            p.setPen(THEME.c("line"))
            p.drawLine(int(x - 14), 14, int(x - 14), self.height() - 14)
            x -= 28
        p.end()


class Rail(QListWidget):
    """Numbered module list, drawn like the contents page of a workshop manual."""

    def __init__(self) -> None:
        super().__init__()
        self.setFixedWidth(232)
        self.setIconSize(QSize(1, 1))
        self.setSpacing(0)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

    def populate(self) -> None:
        cur = max(self.currentRow(), 0)
        self.clear()
        for i, k in enumerate(MODULES):
            it = QListWidgetItem()
            it.setData(Qt.ItemDataRole.UserRole, k)
            it.setSizeHint(QSize(220, 54))
            self.addItem(it)
            w = QWidget()
            lay = QHBoxLayout(w)
            lay.setContentsMargins(16, 6, 10, 6)
            num = QLabel(f"{i:02d}")
            num.setObjectName("mono")
            num.setFixedWidth(26)
            num.setStyleSheet(f"color: {THEME.p.faint}; font-family: '{THEME.mono_family}';")
            col = QVBoxLayout()
            col.setSpacing(0)
            a = QLabel(t("mod." + k))
            a.setStyleSheet("font-weight: 600;")
            b = QLabel(t("modsub." + k))
            b.setStyleSheet(f"color: {THEME.p.dim}; font-size: {THEME.ui_size - 1.5}pt;")
            col.addWidget(a)
            col.addWidget(b)
            lay.addWidget(num)
            lay.addLayout(col, 1)
            self.setItemWidget(it, w)
        self.setCurrentRow(cur)
        p = THEME.p
        self.setStyleSheet(
            f"QListWidget {{ background: {p.panel}; border-right: 1px solid {p.line}; }}"
            f" QListWidget::item {{ border-left: 3px solid transparent; }}"
            f" QListWidget::item:selected {{ background: {p.panel2}; border-left: 3px solid {p.accent}; }}"
            f" QListWidget::item:hover:!selected {{ background: {p.bg}; }}")


class MainWindow(QMainWindow):
    def __init__(self, ctx: Context, open_path: str | None = None) -> None:
        super().__init__()
        self.ctx = ctx
        self.setWindowTitle("torquez")
        self.resize(1560, 960)
        self.setMinimumSize(1100, 700)
        self.popup = InfoPopup(ctx, self)

        root = QWidget()
        rl = QVBoxLayout(root)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(0)
        self.stats = StatsStrip(ctx)
        rl.addWidget(self.stats)
        body = QHBoxLayout()
        body.setSpacing(0)
        self.rail = Rail()
        body.addWidget(self.rail)
        self.stack = QStackedWidget()
        body.addWidget(self.stack, 1)
        rl.addLayout(body, 1)
        self.bar = PlaybackBar()
        rl.addWidget(self.bar)
        self.setCentralWidget(root)

        from .pages import build_pages
        self.pages = build_pages(ctx)
        for pg in self.pages:
            self.stack.addWidget(pg)
            pg.explain.connect(self.explain)
        self.rail.populate()
        self.rail.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.rail.setCurrentRow(1)

        self.bar.playToggled.connect(self._play)
        self.bar.stepped.connect(lambda n: self.page().step(n))
        self.bar.restart.connect(lambda: self.page().restart())
        self.bar.scrubbed.connect(self._scrub)
        self._playing = True

        ctx.analysisReady.connect(self._on_analysis)
        ctx.designChanged.connect(self._on_design)
        ctx.fileChanged.connect(self._title)

        self.clock = QElapsedTimer()
        self.clock.start()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(int(1000 / max(10, int(ctx.settings["fps"]))))

        self._menus()
        self._title()
        QShortcut(QKeySequence(Qt.Key.Key_Space), self, activated=self.bar.toggle)
        QShortcut(QKeySequence(Qt.Key.Key_Period), self, activated=lambda: self.page().step(1))
        QShortcut(QKeySequence(Qt.Key.Key_Comma), self, activated=lambda: self.page().step(-1))
        for i in range(min(9, len(MODULES))):
            QShortcut(QKeySequence(f"Ctrl+{i + 1}"), self, activated=lambda i=i: self.rail.setCurrentRow(i + 1 if i + 1 < len(MODULES) else 0))
        if open_path:
            self.open_file(open_path)
        geo = ctx.settings["geometry"]
        if geo:
            try:
                self.restoreGeometry(bytes.fromhex(geo))
            except ValueError:
                pass
        if ctx.settings["check_updates"] and time.time() - float(ctx.settings["last_update_check"] or 0) > 86400:
            QTimer.singleShot(4000, lambda: self.check_updates(quiet=True))

    # ------------------------------------------------------------ loop
    def page(self):
        return self.stack.currentWidget()

    def _tick(self) -> None:
        dt = min(self.clock.restart() / 1000.0, 0.1)
        pg = self.page()
        if self._playing:
            pg.tick(dt * self.bar.factor())
        u, txt = pg.progress()
        self.bar.set_progress(u, txt)

    def _play(self, v: bool) -> None:
        self._playing = v

    def _scrub(self, u: float) -> None:
        self.page().scrub(u)

    def _on_design(self) -> None:
        self.stats.stale = True
        self.stats.update()
        self._title()

    def _on_analysis(self) -> None:
        self.stats.stale = False
        self.stats.update()

    def explain(self, pid: str, pos: QPoint) -> None:
        rows = self.page().live_values(pid)
        if not rows:
            for pg in self.pages:
                rows = pg.live_values(pid)
                if rows:
                    break
        self.popup.show_for(pid, pos, rows)

    def _title(self) -> None:
        name = Path(self.ctx.path).name if self.ctx.path else t("g.untitled")
        self.setWindowTitle(f"{name}{' •' if self.ctx.dirty else ''} — torquez {__version__}")

    # ------------------------------------------------------------ menus
    def _menus(self) -> None:
        mb = self.menuBar()
        mb.clear()
        f = mb.addMenu(t("m.file"))
        newm = f.addMenu(t("a.new"))
        for k in PRESETS:
            newm.addAction(t("preset." + k), lambda k=k: self.new_design(k))
        f.addAction(t("a.open"), self.open_dialog, QKeySequence.StandardKey.Open)
        rec = f.addMenu(t("a.recent"))
        for pth in self.ctx.settings["recent"]:
            rec.addAction(pth, lambda pth=pth: self.open_file(pth))
        rec.setEnabled(bool(self.ctx.settings["recent"]))
        cmpm = f.addMenu(t("a.compare"))
        for k in PRESETS:
            cmpm.addAction(t("preset." + k), lambda k=k: self.ctx.set_compare(PRESETS[k](), t("preset." + k).split(",")[0]))
        cmpm.addSeparator()
        cmpm.addAction(t("a.compare_file"), self.compare_dialog)
        cmpm.addAction(t("a.compare_current"), lambda: self.ctx.set_compare(self.ctx.design.copy(),
                                                                            self.ctx.design.name + " *"))
        cmpm.addSeparator()
        cmpm.addAction(t("a.compare_off"), lambda: self.ctx.set_compare(None))
        f.addSeparator()
        f.addAction(t("a.save"), self.save, QKeySequence.StandardKey.Save)
        f.addAction(t("a.save_as"), self.save_as, QKeySequence("Ctrl+Shift+S"))
        f.addSeparator()
        f.addAction(t("a.export_png"), self.export_png, QKeySequence("Ctrl+E"))
        f.addAction(t("a.export_report"), self.export_report)
        f.addAction(t("a.export_json"), self.export_json)
        f.addSeparator()
        f.addAction(t("a.quit"), self.close, QKeySequence.StandardKey.Quit)

        e = mb.addMenu(t("m.edit"))
        e.addAction(t("a.undo"), self.ctx.undo, QKeySequence.StandardKey.Undo)
        e.addAction(t("a.redo"), self.ctx.redo, QKeySequence.StandardKey.Redo)
        e.addSeparator()
        e.addAction(t("a.settings"), self.settings_dialog, QKeySequence("Ctrl+,"))

        v = mb.addMenu(t("m.view"))
        for i, k in enumerate(MODULES):
            v.addAction(f"{i:02d}  {t('mod.' + k)}", lambda i=i: self.rail.setCurrentRow(i))
        v.addSeparator()
        th = v.addMenu(t("a.theme"))
        grp = QActionGroup(self)
        for k in PALETTES:
            a = th.addAction(t("theme." + k), lambda k=k: self.set_theme(k))
            a.setCheckable(True)
            a.setChecked(k == self.ctx.settings["theme"])
            grp.addAction(a)
        lg = v.addMenu(t("a.language"))
        grp2 = QActionGroup(self)
        for k, name in LANGS.items():
            a = lg.addAction(name, lambda k=k: self.set_language(k))
            a.setCheckable(True)
            a.setChecked(k == self.ctx.settings["language"])
            grp2.addAction(a)
        v.addSeparator()
        v.addAction(t("a.reset_zoom"), self._reset_zoom, QKeySequence("Ctrl+0"))
        v.addAction(t("a.fullscreen"), self._fullscreen, QKeySequence("F11"))

        s = mb.addMenu(t("m.sim"))
        s.addAction(t("a.play"), self.bar.toggle)
        s.addAction(t("a.step_f"), lambda: self.page().step(1))
        s.addAction(t("a.step_b"), lambda: self.page().step(-1))
        sp = s.addMenu(t("a.speed"))
        for i, val in enumerate(PlaybackBar.SPEEDS):
            sp.addAction(f"{val:g}×", lambda i=i: self.bar.speed.setCurrentIndex(i))
        s.addSeparator()
        simple = s.addAction(t("a.simple"))
        simple.setCheckable(True)
        simple.setChecked(bool(self.ctx.settings["simple"]))
        simple.toggled.connect(lambda v: self.ctx.settings.__setitem__("simple", bool(v)))

        h = mb.addMenu(t("m.help"))
        h.addAction(t("a.howto"), self.howto, QKeySequence("F1"))
        h.addAction(t("a.update"), self.check_updates)
        h.addAction(t("a.website"), lambda: webbrowser.open("https://github.com/bayramkotan/torquez"))
        h.addSeparator()
        h.addAction(t("a.about"), self.about)

    def _reset_zoom(self) -> None:
        v = self.page().current_view()
        if v is not None and hasattr(v, "reset_view"):
            v.reset_view()

    def _fullscreen(self) -> None:
        self.showNormal() if self.isFullScreen() else self.showFullScreen()

    # ------------------------------------------------------------ theme / language
    def set_theme(self, key: str) -> None:
        self.ctx.settings["theme"] = key
        THEME.set(key)
        QApplication.instance().setStyleSheet(THEME.qss())
        self.rail.populate()
        self.bar.retheme()
        for pg in self.pages:
            pg.retheme()
        self.update()

    def apply_fonts(self) -> None:
        THEME.ui_family = self.ctx.settings["ui_font"]
        THEME.mono_family = self.ctx.settings["mono_font"]
        THEME.ui_size = int(self.ctx.settings["font_size"])
        THEME.resolve_fonts()
        QApplication.instance().setStyleSheet(THEME.qss())
        self.rail.populate()
        for pg in self.pages:
            pg.retheme()

    def set_language(self, k: str) -> None:
        self.ctx.settings["language"] = k
        set_lang(k)
        self._menus()
        self.rail.populate()
        self.bar.retranslate()
        for pg in self.pages:
            pg.retranslate()
            pg.on_analysis()
        self._title()
        self.stats.update()

    # ------------------------------------------------------------ files
    def _confirm_discard(self) -> bool:
        if not self.ctx.dirty:
            return True
        r = QMessageBox.question(self, "torquez", t("g.unsaved"),
                                 QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard |
                                 QMessageBox.StandardButton.Cancel)
        if r == QMessageBox.StandardButton.Save:
            return self.save()
        return r == QMessageBox.StandardButton.Discard

    def new_design(self, key: str) -> None:
        if not self._confirm_discard():
            return
        self.ctx.replace(PRESETS[key](), None, dirty=False)
        self.statusBar().showMessage(t("preset." + key), 3000)

    def open_dialog(self) -> None:
        if not self._confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(self, t("a.open"), str(Path.home()), t("g.design_files"))
        if path:
            self.open_file(path)

    def open_file(self, path: str) -> None:
        try:
            d = CarDesign.load(path)
        except (OSError, ValueError, KeyError) as ex:
            QMessageBox.warning(self, "torquez", str(ex))
            return
        self.ctx.replace(d, path, dirty=False)
        self.ctx.settings.add_recent(path)
        self._menus()
        self.statusBar().showMessage(t("g.loaded", path), 3000)

    def compare_dialog(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, t("a.compare_file"), str(Path.home()), t("g.design_files"))
        if not path:
            return
        try:
            d = CarDesign.load(path)
        except (OSError, ValueError, KeyError) as ex:
            QMessageBox.warning(self, "torquez", str(ex))
            return
        self.ctx.set_compare(d, d.name)
        self.rail.setCurrentRow(MODULES.index("performance"))

    def save(self) -> bool:
        if not self.ctx.path:
            return self.save_as()
        self.ctx.design.save(self.ctx.path)
        self.ctx.dirty = False
        self._title()
        self.stats.update()
        self.statusBar().showMessage(t("g.saved"), 2000)
        return True

    def save_as(self) -> bool:
        start = str(Path.home() / (self.ctx.design.name.replace(" ", "_") + ".torquez"))
        path, _ = QFileDialog.getSaveFileName(self, t("a.save_as"), start, t("g.design_files"))
        if not path:
            return False
        if not path.endswith(".torquez"):
            path += ".torquez"
        self.ctx.path = path
        self.ctx.settings.add_recent(path)
        self._menus()
        return self.save()

    def export_png(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, t("a.export_png"), str(Path.home() / "torquez.png"), "PNG (*.png)")
        if path:
            w = self.page()
            w.grab().save(path)

    def export_json(self) -> None:
        from dataclasses import asdict
        path, _ = QFileDialog.getSaveFileName(self, t("a.export_json"), str(Path.home() / "torquez_results.json"),
                                              "JSON (*.json)")
        if not path:
            return
        r = self.ctx.analysis.report
        data = {"design": self.ctx.design.to_dict()["design"], "engine": asdict(r.engine),
                "curve": [asdict(c) for c in self.ctx.analysis.curve], "cornering": asdict(r.cornering),
                "brakes": asdict(r.brakes), "cruise_90": asdict(r.cruise_90), "cruise_120": asdict(r.cruise_120),
                "run": {k: v for k, v in asdict(r.run).items() if k != "frames"}}
        Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def export_report(self) -> None:
        from .report import html_report
        path, _ = QFileDialog.getSaveFileName(self, t("a.export_report"), str(Path.home() / "torquez_report.html"),
                                              "HTML (*.html)")
        if path:
            Path(path).write_text(html_report(self.ctx), encoding="utf-8")

    # ------------------------------------------------------------ dialogs
    def settings_dialog(self) -> None:
        from .dialogs import SettingsDialog
        SettingsDialog(self.ctx, self).exec()

    def howto(self) -> None:
        from .dialogs import TextDialog
        TextDialog(t("a.howto"), t("howto.text"), self).exec()

    def about(self) -> None:
        QMessageBox.about(self, t("a.about"), t("about.text", __version__))

    def check_updates(self, quiet: bool = False) -> None:
        from .dialogs import check_updates
        self.ctx.settings["last_update_check"] = time.time()
        check_updates(self, quiet)

    def closeEvent(self, ev) -> None:
        if not self._confirm_discard():
            ev.ignore()
            return
        self.ctx.settings["geometry"] = bytes(self.saveGeometry()).hex()
        ev.accept()
