"""Start the desktop application."""
from __future__ import annotations

import sys


def run(argv: list[str] | None = None, open_path: str | None = None) -> int:
    from PySide6.QtWidgets import QApplication

    from .context import Context
    from .i18n import set_lang
    from .main_window import MainWindow
    from .theme import THEME

    app = QApplication.instance() or QApplication(argv if argv is not None else sys.argv)
    app.setApplicationName("torquez")
    app.setOrganizationName("bayramkotan")
    ctx = Context()
    set_lang(ctx.settings["language"])
    THEME.set(ctx.settings["theme"])
    THEME.ui_family = ctx.settings["ui_font"]
    THEME.mono_family = ctx.settings["mono_font"]
    THEME.ui_size = int(ctx.settings["font_size"])
    THEME.resolve_fonts()
    app.setStyleSheet(THEME.qss())
    w = MainWindow(ctx, open_path)
    w.show()
    return app.exec()
