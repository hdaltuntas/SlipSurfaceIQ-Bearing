"""Headless PySide6 UI, report export, and CLI tests for SlipSurfaceIQ Bearing."""
from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication

from bearing_app.cli import main as cli_main
from bearing_app.ui.about import AboutDialog
from bearing_app.ui.main_window import MainWindow
from bearing_app.ui.theme import apply_theme, stylesheet


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance() or QApplication([])
    apply_theme(False)
    app.setStyleSheet(stylesheet())
    return app


@pytest.fixture
def window(qapp):
    win = MainWindow(lang="tr")
    win.show()
    qapp.processEvents()
    yield win
    win.dirty = False
    win.close()
    apply_theme(False)
    qapp.processEvents()


def test_startup_analysis_and_results(window):
    assert window._last_result is not None
    assert window._last_result.get("ok") is True
    assert window.results_panel.report_text.toPlainText().strip()
    assert not window.dirty


def test_interactive_charts_render(window, qapp):
    window.results_panel.tabs.setCurrentIndex(1)
    figs = list(window._last_result.get("figures") or [])
    assert figs
    for key in figs[:4]:
        window.results_panel.analysis_plot._select_view(key)
        qapp.processEvents()
        assert window.results_panel.analysis_plot.figure is not None
        assert len(window.results_panel.analysis_plot.figure.axes) >= 1


def test_bilingual_switch_tr_en(window, qapp):
    before_text = window.results_panel.report_text.toPlainText()
    window.toggle_language()
    qapp.processEvents()
    assert window.lang == "en"
    en_text = window.results_panel.report_text.toPlainText()
    assert en_text and en_text != before_text
    window.toggle_language()
    qapp.processEvents()
    assert window.lang == "tr"


def test_project_save_and_reload(window, tmp_path):
    proj = tmp_path / "sample.bearing"
    assert window._write_project(proj)
    assert proj.exists()
    assert window.open_project_file(str(proj))
    assert not window.dirty


def test_report_pdf_and_html_export(window, tmp_path):
    pdf = tmp_path / "out.pdf"
    html = tmp_path / "out.html"
    window.session.report("pdf", str(pdf))
    window.session.report("html", str(html))
    assert pdf.exists() and pdf.stat().st_size > 1500
    assert html.exists() and html.stat().st_size > 1000


def test_cli_example_and_run(tmp_path):
    proj = tmp_path / "demo.bearing"
    assert cli_main(["example", "-o", str(proj)]) == 0
    assert proj.exists()
    assert cli_main(["--lang", "tr", "run", str(proj)]) == 0


def test_about_dialog(qapp):
    for lang in ("tr", "en"):
        dlg = AboutDialog(lang=lang)
        assert dlg.library_table.rowCount() >= 5
        assert "AGPL-3.0-only" in dlg.overview.toPlainText()
        dlg.close()


# --------------------------------------------------------------------------- #
#  The LE-style shell: workflow steps, contextual tools, rail, appearance
# --------------------------------------------------------------------------- #

def test_workflow_steps_match_the_input_schema(window):
    tabs = window.input_panel.tabs
    assert [b.text().split("  ", 1)[-1] for b in window.workflow.buttons] == [
        tabs.tabText(i) for i in range(tabs.count())
    ]
    assert window.context_stack.count() == tabs.count()
    assert not tabs.tabBar().isVisible()


def test_workflow_step_switches_form_and_context(window, qapp):
    for index in range(window.input_panel.tabs.count()):
        window.workflow.buttons[index].click()
        qapp.processEvents()
        assert window.input_panel.tabs.currentIndex() == index
        assert window.context_stack.currentIndex() == index


def test_rail_groups_and_result_shortcuts(window):
    assert len(window._rail_groups) == 5
    assert window.act_run in window.rail.buttons
    window.act_view_charts.trigger()
    assert window.results_panel.tabs.currentIndex() == 1
    window.act_view_summary.trigger()
    assert window.results_panel.tabs.currentIndex() == 0


def test_soil_step_has_layer_tools(window, qapp):
    index = window.input_panel.tab_names.index("soil")
    window.set_step(index)
    strip = window.context_stack.currentWidget()
    actions = strip.toolbar.actions()
    for action in (window.act_tbl_add, window.act_tbl_dup, window.act_tbl_up,
                   window.act_tbl_down, window.act_tbl_del):
        assert action in actions
    table = window._current_table()
    assert not table.toolbar.isVisible()      # the context toolbar owns the tools
    before = table.table.rowCount()
    window.act_tbl_add.trigger()
    qapp.processEvents()
    assert table.table.rowCount() == before + 1
    window.act_tbl_del.trigger()
    qapp.processEvents()
    assert table.table.rowCount() == before


def test_theme_toggle_changes_palette_and_figures(window, qapp):
    light_qss = qapp.styleSheet()
    window.set_theme(True)
    qapp.processEvents()
    assert window.dark and window.theme_name == "dark"
    assert window.session.theme == "dark"
    assert qapp.styleSheet() != light_qss
    assert window.status_theme.text() == "DARK"
    window.set_theme(False)
    qapp.processEvents()
    assert not window.dark and window.theme_name == "light"
    assert qapp.styleSheet() == light_qss
    assert window.status_theme.text() == "LIGHT"


def test_language_switch_retranslates_the_shell(window, qapp):
    window.toggle_language()
    qapp.processEvents()
    assert window.status_lang.text() == "EN"
    assert window.act_run.text() == "Compute"
    assert window.workflow.buttons[0].text().endswith("Project")
    window.toggle_language()
    qapp.processEvents()
    assert window.status_lang.text() == "TR"
    assert window.act_run.text() == "Hesapla"
