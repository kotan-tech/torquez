import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")


@pytest.fixture(scope="module")
def window(tmp_path_factory):
    os.environ["XDG_CONFIG_HOME"] = str(tmp_path_factory.mktemp("cfg"))
    from PySide6.QtWidgets import QApplication

    from torquez.ui.context import Context
    from torquez.ui.main_window import MainWindow
    from torquez.ui.theme import THEME
    app = QApplication.instance() or QApplication([])
    THEME.resolve_fonts()
    ctx = Context()
    w = MainWindow(ctx)
    w.resize(1500, 900)
    w.show()
    yield app, ctx, w
    ctx.dirty = False
    w.close()


def test_every_page_runs(window):
    app, ctx, w = window
    for i, pg in enumerate(w.pages):
        w.rail.setCurrentRow(i)
        for k in range(len(pg.views) or 1):
            if pg.view_keys:
                pg.view_tabs.select(k)
            for _ in range(3):
                pg.tick(0.05)
            pg.step(1)
            pg.scrub(0.5)
            app.processEvents()
            assert not w.grab().isNull()
        for k in range(len(pg.chart_keys)):
            pg.chart_tabs.select(k)
            app.processEvents()


def test_edit_recomputes(window):
    app, ctx, w = window
    before = ctx.analysis.engine.peak_power_kw
    ctx.set("engine.bore", 92.0)
    ctx.recompute_now()
    assert ctx.analysis.engine.peak_power_kw > before
    ctx._commit_undo()
    ctx.undo()
    assert ctx.design.engine.bore == 86.0


def test_presets_and_themes(window):
    from torquez.core.presets import PRESETS
    from torquez.ui.theme import PALETTES
    app, ctx, w = window
    for k in PRESETS:
        ctx.dirty = False
        w.new_design(k)
        app.processEvents()
    for k in PALETTES:
        w.set_theme(k)
    w.set_language("en")
    w.set_language("tr")
    app.processEvents()


def test_popup_for_every_known_part(window):
    from torquez.ui import knowledge
    app, ctx, w = window
    for pid in knowledge.K:
        title, detail, plain = knowledge.entry(pid)
        assert title and detail and plain
