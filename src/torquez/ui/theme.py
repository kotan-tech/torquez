"""Colour themes and fonts.

The look is borrowed from workshop manuals and engineering drawings rather than
from app templates: flat graphite surfaces, hairline rules, numbered sections,
tabular monospace figures and one signal colour for whatever matters right now.
"""
from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtGui import QColor, QFont, QFontDatabase


@dataclass(frozen=True)
class Palette:
    key: str
    dark: bool
    bg: str          # window
    panel: str       # side panels
    panel2: str      # raised fields
    canvas: str      # drawing area
    grid: str        # drawing grid
    line: str        # hairlines
    text: str
    dim: str
    faint: str
    accent: str      # signal colour
    accent2: str     # secondary (coolant / data)
    ok: str
    warn: str
    bad: str
    metal: str       # machined steel
    metal_dark: str
    cast: str        # cast iron / aluminium block
    rubber: str
    air: str         # intake charge
    exhaust: str
    fuel: str
    oil: str
    hot: str
    selection: str


PALETTES: dict[str, Palette] = {
    "workshop": Palette(
        "workshop", True,
        bg="#101214", panel="#16191c", panel2="#1d2124", canvas="#0c0e10", grid="#1a1e22",
        line="#2a2f34", text="#e9e6df", dim="#9399a0", faint="#5c6268",
        accent="#ff7a1a", accent2="#4cc3d9", ok="#7bd389", warn="#f5c044", bad="#ff5a4f",
        metal="#b9bec5", metal_dark="#6d737b", cast="#3a3f45", rubber="#2a2c2e",
        air="#5fb3ff", exhaust="#b98a62", fuel="#e3c55a", oil="#c9902f", hot="#ff4d2e",
        selection="#ff7a1a",
    ),
    "blueprint": Palette(
        "blueprint", True,
        bg="#0b2240", panel="#0e294c", panel2="#123158", canvas="#0a2342", grid="#16375f",
        line="#26507f", text="#eef4ff", dim="#a3bbdc", faint="#5f80aa",
        accent="#ffd166", accent2="#7fe0ff", ok="#8de0a6", warn="#ffd166", bad="#ff7b72",
        metal="#dbe8ff", metal_dark="#8fa9cf", cast="#1d4171", rubber="#16304f",
        air="#7fe0ff", exhaust="#ffb38a", fuel="#ffe08a", oil="#ffc46b", hot="#ff7b5a",
        selection="#ffd166",
    ),
    "drafting": Palette(
        "drafting", False,
        bg="#efece5", panel="#f7f5f0", panel2="#ffffff", canvas="#fbfaf6", grid="#ebe6da",
        line="#d6cfbf", text="#1c1d1f", dim="#62625e", faint="#a19c90",
        accent="#d9480f", accent2="#1b6f8c", ok="#2f8a4a", warn="#b7791f", bad="#c53030",
        metal="#8d939a", metal_dark="#4f555c", cast="#c7c2b7", rubber="#3b3b3b",
        air="#2b7bd0", exhaust="#9a5b2f", fuel="#b8941f", oil="#a8741a", hot="#e03b1f",
        selection="#d9480f",
    ),
    "carbon": Palette(
        "carbon", True,
        bg="#09090a", panel="#121214", panel2="#19191c", canvas="#060607", grid="#141417",
        line="#26262b", text="#f2f2f2", dim="#9a9aa2", faint="#55555c",
        accent="#e8112d", accent2="#00d2be", ok="#5ad17a", warn="#ffb020", bad="#ff4040",
        metal="#c4c7cc", metal_dark="#6a6e75", cast="#2c2d31", rubber="#232325",
        air="#4fb7ff", exhaust="#c4875a", fuel="#e6c94e", oil="#c98d2c", hot="#ff3b1f",
        selection="#e8112d",
    ),
}

DEFAULT_THEME = "workshop"


class Theme:
    """Current palette plus fonts, shared by every widget."""

    def __init__(self) -> None:
        self.p: Palette = PALETTES[DEFAULT_THEME]
        self.ui_family = "Inter"
        self.mono_family = "JetBrains Mono"
        self.ui_size = 10

    def set(self, key: str) -> None:
        self.p = PALETTES.get(key, PALETTES[DEFAULT_THEME])

    def c(self, name: str, alpha: int | None = None) -> QColor:
        col = QColor(getattr(self.p, name))
        if alpha is not None:
            col.setAlpha(alpha)
        return col

    def resolve_fonts(self) -> None:
        fams = set(QFontDatabase.families())
        for cand in (self.ui_family, "Inter", "IBM Plex Sans", "Segoe UI", "SF Pro Text", "Cantarell", "DejaVu Sans"):
            if cand in fams:
                self.ui_family = cand
                break
        for cand in (self.mono_family, "JetBrains Mono", "IBM Plex Mono", "Cascadia Mono", "Consolas",
                     "SF Mono", "DejaVu Sans Mono"):
            if cand in fams:
                self.mono_family = cand
                break

    def font(self, size: float | None = None, bold: bool = False, mono: bool = False,
             caps: bool = False) -> QFont:
        f = QFont(self.mono_family if mono else self.ui_family)
        f.setPointSizeF(size or self.ui_size)
        if bold:
            f.setWeight(QFont.Weight.DemiBold)
        if caps:
            f.setCapitalization(QFont.Capitalization.AllUppercase)
            from .i18n import lang
            if lang() not in ("ar", "fa", "zh"):  # letter spacing breaks Arabic joining and CJK rhythm
                f.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 108)
        if mono:
            f.setStyleHint(QFont.StyleHint.Monospace)
        return f

    def qss(self) -> str:
        p = self.p
        return f"""
* {{ font-family: "{self.ui_family}"; font-size: {self.ui_size}pt; }}
QMainWindow, QDialog {{ background: {p.bg}; color: {p.text}; }}
QWidget {{ color: {p.text}; }}
QToolTip {{ background: {p.panel2}; color: {p.text}; border: 1px solid {p.line}; padding: 6px 8px; }}
QMenuBar {{ background: {p.bg}; border-bottom: 1px solid {p.line}; padding: 2px 6px; }}
QMenuBar::item {{ padding: 5px 10px; background: transparent; border-radius: 3px; }}
QMenuBar::item:selected {{ background: {p.panel2}; }}
QMenu {{ background: {p.panel}; border: 1px solid {p.line}; padding: 6px 0; }}
QMenu::item {{ padding: 6px 28px 6px 16px; }}
QMenu::item:selected {{ background: {p.panel2}; color: {p.accent}; }}
QMenu::separator {{ height: 1px; background: {p.line}; margin: 5px 10px; }}
QMenu::indicator {{ width: 12px; height: 12px; margin-left: 4px; }}
QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; border: none; }}
QScrollBar:vertical {{ background: transparent; width: 9px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {p.line}; border-radius: 3px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {p.faint}; }}
QScrollBar:horizontal {{ background: transparent; height: 9px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {p.line}; border-radius: 3px; min-width: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: none; }}
QAbstractSpinBox, QLineEdit, QComboBox {{
    background: {p.panel2}; border: 1px solid {p.line}; border-radius: 3px;
    padding: 3px 6px; selection-background-color: {p.accent}; selection-color: #111;
    font-family: "{self.mono_family}";
}}
QAbstractSpinBox:hover, QLineEdit:hover, QComboBox:hover {{ border-color: {p.faint}; }}
QAbstractSpinBox:focus, QLineEdit:focus, QComboBox:focus {{ border-color: {p.accent}; }}
QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {{ width: 0; border: none; }}
QComboBox {{ font-family: "{self.ui_family}"; padding-right: 18px; }}
QComboBox::drop-down {{ border: none; width: 18px; }}
QComboBox QAbstractItemView {{ background: {p.panel}; border: 1px solid {p.line};
    selection-background-color: {p.panel2}; selection-color: {p.accent}; outline: none; }}
QCheckBox {{ spacing: 7px; }}
QCheckBox::indicator {{ width: 14px; height: 14px; border: 1px solid {p.faint}; border-radius: 2px; background: {p.panel2}; }}
QCheckBox::indicator:checked {{ background: {p.accent}; border-color: {p.accent}; }}
QSlider::groove:horizontal {{ height: 2px; background: {p.line}; }}
QSlider::sub-page:horizontal {{ background: {p.accent}; }}
QSlider::handle:horizontal {{ width: 10px; height: 10px; margin: -4px 0; border-radius: 5px;
    background: {p.text}; border: 2px solid {p.bg}; }}
QSlider::handle:horizontal:hover {{ background: {p.accent}; }}
QPushButton {{ background: {p.panel2}; border: 1px solid {p.line}; border-radius: 3px; padding: 5px 12px; }}
QPushButton:hover {{ border-color: {p.faint}; }}
QPushButton:pressed {{ background: {p.line}; }}
QPushButton:checked {{ background: {p.accent}; color: #111; border-color: {p.accent}; }}
QPushButton#primary {{ background: {p.accent}; color: #111; border-color: {p.accent}; font-weight: 600; }}
QToolButton {{ background: transparent; border: 1px solid transparent; border-radius: 3px; padding: 4px; }}
QToolButton:hover {{ border-color: {p.line}; background: {p.panel2}; }}
QToolButton:checked {{ color: {p.accent}; border-color: {p.line}; background: {p.panel2}; }}
QTabWidget::pane {{ border: none; }}
QTabBar::tab {{ background: transparent; color: {p.dim}; padding: 6px 12px; border: none;
    border-bottom: 2px solid transparent; }}
QTabBar::tab:selected {{ color: {p.text}; border-bottom: 2px solid {p.accent}; }}
QTabBar::tab:hover {{ color: {p.text}; }}
QListWidget {{ background: transparent; border: none; outline: none; }}
QTableWidget {{ background: {p.panel}; border: 1px solid {p.line}; gridline-color: {p.line};
    font-family: "{self.mono_family}"; }}
QHeaderView::section {{ background: {p.panel2}; color: {p.dim}; border: none; border-bottom: 1px solid {p.line};
    padding: 4px 6px; }}
QSplitter::handle {{ background: {p.line}; }}
QSplitter::handle:horizontal {{ width: 1px; }}
QSplitter::handle:vertical {{ height: 1px; }}
QStatusBar {{ background: {p.bg}; color: {p.dim}; border-top: 1px solid {p.line}; }}
QFrame#panel {{ background: {p.panel}; }}
QFrame#hair {{ background: {p.line}; max-height: 1px; min-height: 1px; }}
QLabel#section {{ color: {p.dim}; font-size: {self.ui_size - 1}pt; letter-spacing: 1px; }}
QLabel#dim {{ color: {p.dim}; }}
QLabel#mono {{ font-family: "{self.mono_family}"; }}
QTextBrowser {{ background: transparent; border: none; }}
"""


THEME = Theme()
