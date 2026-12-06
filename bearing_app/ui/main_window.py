"""Main PySide6 window for standalone SlipSurfaceIQ Bearing.

SlipSurfaceIQ LE-style shell:

menu bar
workflow bar   Project › Foundation › Criteria › Study › Soil profile (the
               steps of the input schema), Compute at the right
toolbars       one contextual toolbar per workflow step, in a scrollable strip
left rail      FILE / ANALYSIS / RESULTS / VIEW / HELP action groups
centre         the schema-driven input workbench and the results workspace
status bar     hints, plus LIGHT/DARK and TR/EN toggles
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QAction, QCloseEvent, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QSizePolicy,
    QSplitter,
    QStackedWidget,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .. import APP_NAME, __version__
from ..core import render
from ..core.web.session import Session
from .about import AboutDialog
from .icons import icon as vector_icon
from .input_panel import InputPanel
from .results_panel import ResultsPanel
from .theme import app_icon, apply_theme
from .toolrail import ActionRail, ToolStrip
from .widgets import say
from .workflow import WorkflowBar

PROJECT_EXT = "bearing"
HAS_STUDY = True
HAS_HEIGHTS = False
HAS_GENERATE = False
HAS_SUGGEST = False
HAS_DXF = False
MOD_KEY = "bearing"


class MainWindow(QMainWindow):
    """Single-window LE-style workbench for SlipSurfaceIQ Bearing."""

    def __init__(self, lang: str = "tr", project_path: Optional[str] = None, parent=None):
        super().__init__(parent)
        self.lang = lang if lang in ("tr", "en") else "tr"
        self.dark = apply_theme()
        self.theme_name = "dark" if self.dark else "light"
        self.session = Session(lang=self.lang, theme=self.theme_name)
        self.project_path: Optional[Path] = None
        self.dirty = False
        self._last_result: Optional[dict] = None
        self._themed_actions: list[tuple[QAction, str]] = []
        self._rail_groups: list[tuple[QWidget, str, str]] = []
        self.workflow: Optional[WorkflowBar] = None

        self.setWindowIcon(app_icon())
        self.setIconSize(QSize(22, 22))
        self.resize(1500, 920)
        self.setMinimumSize(1180, 720)

        self._poll_timer = QTimer(self)
        self._poll_timer.setInterval(120)
        self._poll_timer.timeout.connect(self._poll_background_job)

        self._build_menus()
        self._build_body()

        meta = self.session.meta()
        self.input_panel.build_from_meta(meta, meta.get("defaults"), lang=self.lang)
        self.results_panel.update_meta(meta, self.lang)
        self._rebuild_steps()
        self._refresh_study_choices()
        self.retranslate_chrome(self.lang)

        if project_path:
            self.open_project_file(project_path)
        else:
            self.run_analysis(show_errors=False)
            self._set_dirty(False)

    # ------------------------------------------------------------------ actions
    def _iconify(self, action: QAction, name: str) -> QAction:
        action.setIcon(vector_icon(name, self.dark))
        self._themed_actions.append((action, name))
        return action

    def _build_menus(self) -> None:
        bar = self.menuBar()

        self.menu_file = bar.addMenu("")
        self.act_new = self._iconify(QAction(self), "new")
        self.act_new.setShortcut(QKeySequence.StandardKey.New)
        self.act_new.triggered.connect(self.new_project)

        self.act_open = self._iconify(QAction(self), "open")
        self.act_open.setShortcut(QKeySequence.StandardKey.Open)
        self.act_open.triggered.connect(self.open_project_dialog)

        self.act_save = self._iconify(QAction(self), "save")
        self.act_save.setShortcut(QKeySequence.StandardKey.Save)
        self.act_save.triggered.connect(self.save_project)

        self.act_save_as = QAction(self)
        self.act_save_as.setShortcut(QKeySequence.StandardKey.SaveAs)
        self.act_save_as.triggered.connect(self.save_project_as)

        self.menu_export = self.menu_file.addMenu("")
        self.act_export_pdf = self._iconify(QAction("PDF (.pdf)", self), "report")
        self.act_export_pdf.triggered.connect(lambda: self.export_report("pdf"))
        self.act_export_html = QAction("HTML (.html)", self)
        self.act_export_html.triggered.connect(lambda: self.export_report("html"))
        self.act_export_docx = QAction("Word (.docx)", self)
        self.act_export_docx.triggered.connect(lambda: self.export_report("docx"))
        self.menu_export.addAction(self.act_export_pdf)
        self.menu_export.addAction(self.act_export_html)
        self.menu_export.addAction(self.act_export_docx)
        if HAS_DXF:
            self.act_export_dxf = QAction("CAD Drawing (.dxf)", self)
            self.act_export_dxf.triggered.connect(self.export_dxf)
            self.menu_export.addAction(self.act_export_dxf)

        self.act_quit = QAction(self)
        self.act_quit.setShortcut(QKeySequence.StandardKey.Quit)
        self.act_quit.triggered.connect(self.close)

        self.menu_file.addAction(self.act_new)
        self.menu_file.addAction(self.act_open)
        self.menu_file.addSeparator()
        self.menu_file.addAction(self.act_save)
        self.menu_file.addAction(self.act_save_as)
        self.menu_file.addSeparator()
        self.menu_file.addMenu(self.menu_export)
        self.menu_file.addSeparator()
        self.menu_file.addAction(self.act_quit)

        self.menu_analysis = bar.addMenu("")
        self.act_run = self._iconify(QAction(self), "compute")
        self.act_run.setShortcuts([QKeySequence("F5"), QKeySequence("Ctrl+Return")])
        self.act_run.triggered.connect(self.run_analysis)
        self.menu_analysis.addAction(self.act_run)

        if HAS_STUDY or HAS_HEIGHTS:
            self.menu_analysis.addSeparator()
            self.act_study_run = self._iconify(QAction(self), "study")
            self.act_study_run.triggered.connect(self.start_study)
            self.act_study_cancel = self._iconify(QAction(self), "cancel")
            self.act_study_cancel.setEnabled(False)
            self.act_study_cancel.triggered.connect(self.cancel_study)
            self.menu_analysis.addAction(self.act_study_run)
            self.menu_analysis.addAction(self.act_study_cancel)

        self.act_export_csv = self._iconify(QAction(self), "export")
        self.act_export_csv.triggered.connect(lambda: self.export_study("csv"))
        self.act_export_xlsx = self._iconify(QAction(self), "export")
        self.act_export_xlsx.triggered.connect(lambda: self.export_study("xlsx"))

        # Contextual soil-table tools
        self.act_tbl_add = self._iconify(QAction(self), "add")
        self.act_tbl_add.triggered.connect(lambda: self._table_call("add_row"))
        self.act_tbl_dup = self._iconify(QAction(self), "copy")
        self.act_tbl_dup.triggered.connect(lambda: self._table_call("duplicate_selected"))
        self.act_tbl_up = self._iconify(QAction(self), "up")
        self.act_tbl_up.triggered.connect(lambda: self._table_call("move_selected", -1))
        self.act_tbl_down = self._iconify(QAction(self), "down")
        self.act_tbl_down.triggered.connect(lambda: self._table_call("move_selected", 1))
        self.act_tbl_del = self._iconify(QAction(self), "delete")
        self.act_tbl_del.triggered.connect(lambda: self._table_call("remove_selected"))

        self.menu_view = bar.addMenu("")
        self.act_view_summary = self._iconify(QAction(self), "summary")
        self.act_view_summary.triggered.connect(lambda: self.show_results(0))
        self.act_view_charts = self._iconify(QAction(self), "interpret")
        self.act_view_charts.triggered.connect(lambda: self.show_results(1))
        self.act_view_study = self._iconify(QAction(self), "study")
        self.act_view_study.triggered.connect(lambda: self.show_results(2))
        self.act_view_report = self._iconify(QAction(self), "report")
        self.act_view_report.triggered.connect(lambda: self.show_results(3))

        self.act_lang_tr = QAction("Türkçe", self)
        self.act_lang_tr.setCheckable(True)
        self.act_lang_tr.triggered.connect(lambda: self.set_language("tr"))
        self.act_lang_en = QAction("English", self)
        self.act_lang_en.setCheckable(True)
        self.act_lang_en.triggered.connect(lambda: self.set_language("en"))
        self.act_lang_toggle = self._iconify(QAction(self), "language")
        self.act_lang_toggle.triggered.connect(self.toggle_language)
        self.act_theme = self._iconify(QAction(self), "theme")
        self.act_theme.setCheckable(True)
        self.act_theme.setChecked(self.dark)
        self.act_theme.triggered.connect(lambda: self.set_theme(not self.dark))

        self.menu_view.addAction(self.act_view_summary)
        self.menu_view.addAction(self.act_view_charts)
        if HAS_STUDY or HAS_HEIGHTS:
            self.menu_view.addAction(self.act_view_study)
        self.menu_view.addAction(self.act_view_report)
        self.menu_view.addSeparator()
        self.menu_view.addAction(self.act_theme)
        self.menu_view.addAction(self.act_lang_toggle)
        self.menu_view.addAction(self.act_lang_tr)
        self.menu_view.addAction(self.act_lang_en)

        self.menu_help = bar.addMenu("")
        self.act_about = self._iconify(QAction(self), "info")
        self.act_about.setShortcut(QKeySequence("F1"))
        self.act_about.triggered.connect(self.show_about)
        self.menu_help.addAction(self.act_about)

    # ------------------------------------------------------------------ shell
    def _build_body(self) -> None:
        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # workflow bar: steps on the left, Compute / Summary on the right
        self.workflow_toolbar = QToolBar(self)
        self.workflow_toolbar.setObjectName("workflow_bar")
        self.workflow_toolbar.setMovable(False)
        self.workflow_toolbar.setIconSize(QSize(22, 22))
        root.addWidget(self.workflow_toolbar)

        # one contextual toolbar per step, scrollable like the LE modeler
        self.context_stack = QStackedWidget()
        self.context_stack.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        root.addWidget(self.context_stack)

        workspace = QWidget()
        workspace.setObjectName("bearing_workspace")
        row = QVBoxLayout(workspace)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)

        body = QWidget()
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)

        horizontal = QHBoxLayout()
        horizontal.setContentsMargins(0, 0, 0, 0)
        horizontal.setSpacing(0)
        self.rail = ActionRail(self)
        self._build_rail()
        horizontal.addWidget(self.rail)

        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.input_panel = InputPanel(self.lang, self)
        self.results_panel = ResultsPanel(self.lang, self)
        self.input_panel.setMinimumWidth(400)
        self.results_panel.setMinimumWidth(520)

        self.input_panel.inputsChanged.connect(self._on_inputs_changed)
        self.input_panel.studyRunRequested.connect(self.start_study)
        self.input_panel.generateRequested.connect(self.generate_layers)
        self.input_panel.suggestRequested.connect(self.suggest_dimensions)

        self.results_panel.analysisFigureRequested.connect(self._draw_analysis_figure)
        self.results_panel.studyFigureRequested.connect(self._draw_study_figure)
        self.results_panel.studyRunRequested.connect(self.start_study)
        self.results_panel.studyCancelRequested.connect(self.cancel_study)
        self.results_panel.exportCsvRequested.connect(lambda: self.export_study("csv"))
        self.results_panel.exportXlsxRequested.connect(lambda: self.export_study("xlsx"))
        self.results_panel.exportPdfRequested.connect(lambda: self.export_report("pdf"))
        self.results_panel.exportHtmlRequested.connect(lambda: self.export_report("html"))
        self.results_panel.exportDocxRequested.connect(lambda: self.export_report("docx"))
        self.results_panel.exportDxfRequested.connect(self.export_dxf)

        self.splitter.addWidget(self.input_panel)
        self.splitter.addWidget(self.results_panel)
        self.splitter.setSizes([520, 960])
        self.splitter.setStretchFactor(0, 4)
        self.splitter.setStretchFactor(1, 6)
        horizontal.addWidget(self.splitter, 1)
        body_layout.addLayout(horizontal, 1)
        row.addWidget(body, 1)
        root.addWidget(workspace, 1)

        # the workflow steps replace the input tab bar, as in the LE modeler
        self.input_panel.tabs.tabBar().setVisible(False)

        self.setCentralWidget(central)
        self._build_statusbar()

    def _build_rail(self) -> None:
        groups = [
            ("FILE", "FILE", "DOSYA", [self.act_new, self.act_open, self.act_save]),
            ("ANALYSIS", "ANALYSIS", "ANALİZ",
             [self.act_run] + ([self.act_study_run, self.act_study_cancel]
                               if (HAS_STUDY or HAS_HEIGHTS) else [])),
            ("RESULTS", "RESULTS", "SONUÇLAR",
             [self.act_view_summary, self.act_view_charts]
             + ([self.act_view_study] if (HAS_STUDY or HAS_HEIGHTS) else [])
             + [self.act_view_report]),
            ("VIEW", "VIEW", "GÖRÜNÜM", [self.act_theme, self.act_lang_toggle]),
            ("HELP", "HELP", "YARDIM", [self.act_about]),
        ]
        for key, en, tr, actions in groups:
            group = self.rail.add_group(en, actions)
            self._rail_groups.append((group, en, tr))

    def _build_statusbar(self) -> None:
        self.statusBar().showMessage(say(self.lang, "F1 for Help", "Yardım için F1"))
        self.status_theme = QToolButton(self)
        self.status_theme.setProperty("statusToggle", True)
        self.status_theme.setCheckable(True)
        self.status_theme.setChecked(self.dark)
        self.status_theme.toggled.connect(self.set_theme)
        self.statusBar().addPermanentWidget(self.status_theme)

        self.status_lang = QToolButton(self)
        self.status_lang.setProperty("statusToggle", True)
        self.status_lang.clicked.connect(self.toggle_language)
        self.statusBar().addPermanentWidget(self.status_lang)

    # ------------------------------------------------------------------ workflow
    def _rebuild_steps(self) -> None:
        """(Re)build the workflow pills and contextual toolbars from the schema."""
        tabs = self.input_panel.tabs
        labels = [tabs.tabText(i) for i in range(tabs.count())]
        if self.workflow is None and labels:
            self.workflow = WorkflowBar(labels, self)
            self.workflow.step_changed.connect(self.set_step)
            self.workflow_toolbar.addWidget(self.workflow)
            spacer = QWidget(self)
            spacer.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            self.workflow_toolbar.addWidget(spacer)
            self.workflow_toolbar.addAction(self.act_run)
            self.workflow_toolbar.addAction(self.act_view_summary)
            for action, primary in ((self.act_run, True), (self.act_view_summary, False)):
                button = self.workflow_toolbar.widgetForAction(action)
                if isinstance(button, QToolButton):
                    button.setProperty("primaryAction", primary)
                    button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        elif self.workflow is not None:
            for i, label in enumerate(labels):
                if i < len(self.workflow.buttons):
                    self.workflow.buttons[i].setText(f"{i + 1}  {label}")
                    self.workflow.buttons[i].setAccessibleName(label)

        while self.context_stack.count():
            widget = self.context_stack.widget(0)
            self.context_stack.removeWidget(widget)
            widget.deleteLater()
        for i, name in enumerate(self.input_panel.tab_names):
            toolbar = QToolBar(tabs.tabText(i), self)
            toolbar.setObjectName(f"context_{name}")
            toolbar.setMovable(False)
            toolbar.setIconSize(QSize(20, 20))
            toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            self._populate_context(toolbar, name)
            self.context_stack.addWidget(ToolStrip(toolbar, self))
        self.set_step(max(tabs.currentIndex(), 0), emit=False)

    def _populate_context(self, toolbar: QToolBar, name: str) -> None:
        if name == "soil" or name in self.input_panel._tables:
            for action in (self.act_tbl_add, self.act_tbl_dup, self.act_tbl_up,
                           self.act_tbl_down, self.act_tbl_del):
                toolbar.addAction(action)
            return
        if name == "study" and (HAS_STUDY or HAS_HEIGHTS):
            toolbar.addAction(self.act_study_run)
            toolbar.addAction(self.act_study_cancel)
            toolbar.addSeparator()
            toolbar.addAction(self.act_export_csv)
            toolbar.addAction(self.act_export_xlsx)
            return
        if name == "project":
            for action in (self.act_new, self.act_open, self.act_save, self.act_save_as):
                toolbar.addAction(action)
            return
        toolbar.addAction(self.act_run)
        toolbar.addSeparator()
        toolbar.addAction(self.act_export_pdf)

    def set_step(self, index: int, emit: bool = True) -> None:
        tabs = self.input_panel.tabs
        if not 0 <= index < tabs.count():
            return
        tabs.setCurrentIndex(index)
        self.context_stack.setCurrentIndex(index)
        if self.workflow is not None and self.workflow.current != index:
            self.workflow.set_current(index, emit=emit)

    def show_results(self, index: int) -> None:
        """The RESULTS rail: summary, charts, study and report tabs."""
        if index < self.results_panel.tabs.count():
            self.results_panel.tabs.setCurrentIndex(index)

    def _current_table(self):
        current = self.input_panel.tabs.currentWidget()
        for table in self.input_panel._tables.values():
            if current is table or (current is not None and current.isAncestorOf(table)):
                return table
        return next(iter(self.input_panel._tables.values()), None)

    def _table_call(self, method: str, *args) -> None:
        table = self._current_table()
        if table is not None:
            getattr(table, method)(*args)

    # ------------------------------------------------------------------ appearance
    def set_theme(self, dark: bool) -> None:
        self.dark = apply_theme(bool(dark))
        self.theme_name = "dark" if self.dark else "light"
        self.session.set_theme(self.theme_name)
        for action, name in self._themed_actions:
            action.setIcon(vector_icon(name, self.dark))
        self.act_theme.setChecked(self.dark)
        self.status_theme.setChecked(self.dark)
        self.status_theme.setText("DARK" if self.dark else "LIGHT")
        self._redraw_figures()

    def _redraw_figures(self) -> None:
        key = self.results_panel.analysis_plot.current_view()
        if key and self.session.analysis is not None:
            self._draw_analysis_figure(key)
        else:
            self.results_panel.analysis_plot.clear_plot()
        if self.session.study is not None and self.session.study.rows:
            self.results_panel._emit_study_figure()
        else:
            self.results_panel.study_plot.clear_plot()

    # ------------------------------------------------------------------ Language & Chrome
    def toggle_language(self) -> None:
        self.set_language("en" if self.lang == "tr" else "tr")

    def set_language(self, lang: str) -> None:
        if lang not in ("tr", "en") or lang == self.lang:
            return
        values = self.input_panel.get_values()
        was_dirty = self.dirty
        self.lang = lang
        self.session.set_language(lang)
        meta = self.session.meta()
        self.input_panel.build_from_meta(meta, values, lang=lang)
        self.results_panel.update_meta(meta, lang)
        self._rebuild_steps()
        self._refresh_study_choices()
        self.retranslate_chrome(lang)
        self.run_analysis(show_errors=False)
        if HAS_STUDY and self.session.state().get("has_study"):
            self.results_panel.set_study_payload(self.session.study_payload())
        elif HAS_HEIGHTS and self.session.state().get("has_heights"):
            self.results_panel.set_study_payload(self.session.heights_payload())
        self._set_dirty(was_dirty)

    def retranslate_chrome(self, lang: str) -> None:
        self.menu_file.setTitle(say(lang, "&File", "&Dosya"))
        self.act_new.setText(say(lang, "&New Project", "&Yeni Proje"))
        self.act_open.setText(say(lang, "&Open…", "&Aç…"))
        self.act_save.setText(say(lang, "&Save", "&Kaydet"))
        self.act_save_as.setText(say(lang, "Save &As…", "&Farklı Kaydet…"))
        self.menu_export.setTitle(say(lang, "Export Report", "Raporu Dışa Aktar"))
        self.act_quit.setText(say(lang, "&Exit", "&Çıkış"))

        self.menu_analysis.setTitle(say(lang, "&Analysis", "&Analiz"))
        self.act_run.setText(say(lang, "Compute", "Hesapla"))
        self.act_run.setToolTip(say(lang, "Run Analysis (F5)", "Analizi Çalıştır (F5)"))
        if HAS_STUDY or HAS_HEIGHTS:
            self.act_study_run.setText(say(lang, "Run Study", "Çalışmayı Başlat"))
            self.act_study_cancel.setText(say(lang, "Cancel Study", "Çalışmayı İptal Et"))
        self.act_export_csv.setText(say(lang, "Export CSV", "CSV Dışa Aktar"))
        self.act_export_xlsx.setText(say(lang, "Export XLSX", "XLSX Dışa Aktar"))

        self.act_tbl_add.setText(say(lang, "Add Layer", "Tabaka Ekle"))
        self.act_tbl_dup.setText(say(lang, "Duplicate Layer", "Tabakayı Çoğalt"))
        self.act_tbl_up.setText(say(lang, "Move Layer Up", "Tabakayı Yukarı Taşı"))
        self.act_tbl_down.setText(say(lang, "Move Layer Down", "Tabakayı Aşağı Taşı"))
        self.act_tbl_del.setText(say(lang, "Delete Layer", "Tabakayı Sil"))

        self.menu_view.setTitle(say(lang, "&View", "&Görünüm"))
        self.act_view_summary.setText(say(lang, "Summary", "Özet"))
        self.act_view_charts.setText(say(lang, "Charts", "Grafikler"))
        self.act_view_study.setText(say(lang, "Study Results", "Parametrik Çalışma"))
        self.act_view_report.setText(say(lang, "Calculation Report", "Hesap Raporu"))
        self.act_theme.setText(say(lang, "Dark Theme", "Koyu Tema"))
        self.act_lang_toggle.setText(say(lang, "Switch Language", "Dili Değiştir"))
        self.act_lang_tr.setChecked(lang == "tr")
        self.act_lang_en.setChecked(lang == "en")

        self.menu_help.setTitle(say(lang, "&Help", "&Yardım"))
        self.act_about.setText(say(lang, f"About {APP_NAME}", f"{APP_NAME} Hakkında"))

        for group, en, tr in self._rail_groups:
            heading = group.findChild(QLabel)
            if heading is not None:
                heading.setText(tr if lang == "tr" else en)
        self.status_theme.setText("DARK" if self.dark else "LIGHT")
        self.status_theme.setToolTip(say(lang, "Toggle dark theme", "Koyu temayı aç/kapat"))
        self.status_lang.setText("TR" if lang == "tr" else "EN")
        self.status_lang.setToolTip(say(lang, "Switch to English", "Türkçe'ye geç"))
        self._update_window_title()

    def _update_window_title(self) -> None:
        name = self.project_path.name if self.project_path else say(self.lang, "Untitled", "Adsız Proje")
        star = " *" if self.dirty else ""
        self.setWindowTitle(f"{name}{star} — {APP_NAME} v{__version__}")

    def _set_dirty(self, dirty: bool) -> None:
        self.dirty = dirty
        self._update_window_title()

    def _on_inputs_changed(self) -> None:
        self._set_dirty(True)
        self._refresh_study_choices()

    def _refresh_study_choices(self) -> None:
        if not HAS_STUDY:
            return
        try:
            resp = self.session.study_variables(self.input_panel.get_values())
            self.input_panel.set_study_choices(resp.get("choices", []))
        except Exception:
            pass

    # ------------------------------------------------------------------ Analysis & Figures
    def run_analysis(self, show_errors: bool = True) -> bool:
        values = self.input_panel.get_values()
        try:
            res = self.session.analyse(values)
        except Exception as exc:
            msg = str(exc)
            self.statusBar().showMessage(msg)
            if show_errors:
                QMessageBox.warning(
                    self,
                    say(self.lang, "Input Validation Error", "Girdi Doğrulama Hatası"),
                    msg,
                )
            return False

        self._last_result = res
        self.results_panel.set_result(res)
        self.statusBar().showMessage(
            f"{say(self.lang, 'Analysis complete.', 'Analiz tamamlandı.')}  "
            f"{res.get('headline', '')}"
        )
        return True

    def _draw_analysis_figure(self, key: str) -> None:
        if not key:
            return
        try:
            if self.session.analysis is None:
                return
            fig = render.analysis_figure(self.session.analysis, key, self.lang, self.theme_name)
            self.results_panel.analysis_plot.set_figure(fig)
        except Exception as exc:
            self.results_panel.analysis_plot.clear_plot(str(exc))

    def _draw_study_figure(self, view: str, output: str) -> None:
        try:
            if HAS_STUDY and self.session.study is not None and self.session.study.rows:
                fig = render.study_figure(
                    self.session.study,
                    view,
                    output or "FS",
                    self.lang,
                    self.theme_name,
                )
                self.results_panel.study_plot.set_figure(fig)
            elif HAS_HEIGHTS and self.session.heights is not None and self.session.heights.rows:
                fig = render.height_figure(self.session.heights, view, self.lang, self.theme_name)
                self.results_panel.study_plot.set_figure(fig)
        except Exception as exc:
            self.results_panel.study_plot.clear_plot(str(exc))

    # ------------------------------------------------------------------ Special Module Actions
    def generate_layers(self) -> None:
        if not HAS_GENERATE:
            return
        try:
            resp = self.session.generate(self.input_panel.get_values())
            if resp.get("ok") and "layers" in resp:
                vals = self.input_panel.get_values()
                vals["layers"] = resp["layers"]
                self.input_panel.set_values(vals)
                self._set_dirty(True)
                self.run_analysis(show_errors=False)
                self.statusBar().showMessage(
                    say(self.lang, "Reinforcement layers generated.", "Donatı tabakaları üretildi.")
                )
        except Exception as exc:
            QMessageBox.warning(self, APP_NAME, str(exc))

    def suggest_dimensions(self) -> None:
        if not HAS_SUGGEST:
            return
        try:
            resp = self.session.suggest(self.input_panel.get_values())
            if resp.get("ok") and "values" in resp:
                vals = self.input_panel.get_values()
                vals.update(resp["values"])
                self.input_panel.set_values(vals)
                self._set_dirty(True)
                self.run_analysis(show_errors=False)
                self.statusBar().showMessage(
                    say(self.lang, "Preliminary dimensions applied.", "Ön boyutlar uygulandı.")
                )
        except Exception as exc:
            QMessageBox.warning(self, APP_NAME, str(exc))

    # ------------------------------------------------------------------ Study / Height Study
    def start_study(self) -> None:
        if not (HAS_STUDY or HAS_HEIGHTS):
            return
        values = self.input_panel.get_values()
        if not self.run_analysis(show_errors=True):
            return
        resp = (
            self.session.start_heights(values)
            if HAS_HEIGHTS
            else self.session.start_study(values)
        )
        if not resp.get("ok"):
            QMessageBox.information(
                self,
                say(self.lang, "Study", "Çalışma"),
                str(
                    resp.get("error")
                    or say(self.lang, "Could not start study.", "Çalışma başlatılamadı.")
                ),
            )
            return

        self.results_panel.tabs.setCurrentIndex(2)
        self.results_panel.set_study_running(
            True, say(self.lang, "Running study…", "Çalışma çalıştırılıyor…")
        )
        self.act_study_run.setEnabled(False)
        self.act_study_cancel.setEnabled(True)
        if self.input_panel.btn_run_study is not None:
            self.input_panel.btn_run_study.setEnabled(False)
        self._poll_timer.start()

    def cancel_study(self) -> None:
        if HAS_STUDY or HAS_HEIGHTS:
            self.session.cancel()

    def _poll_background_job(self) -> None:
        st = self.session.state()
        job = st.get("job")
        if job == "running":
            self.results_panel.set_study_progress(int(st.get("done", 0)), int(st.get("total", 0)))
            return
        self._poll_timer.stop()
        self.results_panel.set_study_running(False)
        self.act_study_run.setEnabled(True)
        self.act_study_cancel.setEnabled(False)
        if self.input_panel.btn_run_study is not None:
            self.input_panel.btn_run_study.setEnabled(True)
        if job == "error":
            QMessageBox.warning(
                self,
                say(self.lang, "Study Error", "Çalışma Hatası"),
                str(st.get("error", "Error")),
            )
            return
        payload = self.session.heights_payload() if HAS_HEIGHTS else self.session.study_payload()
        note = str(st.get("note", ""))
        self.results_panel.set_study_payload(payload, note=note)
        if note:
            self.statusBar().showMessage(note)

    # ------------------------------------------------------------------ Exports
    def export_report(self, fmt: str) -> None:
        if self._last_result is None and not self.run_analysis(show_errors=True):
            return
        ext = fmt.lower()
        filters = {
            "pdf": "PDF (*.pdf)",
            "html": "HTML (*.html *.htm)",
            "docx": "Word (*.docx)",
        }
        default_stem = self.project_path.stem if self.project_path else f"{MOD_KEY}_report"
        path, _ = QFileDialog.getSaveFileName(
            self,
            say(self.lang, f"Export {ext.upper()} Report", f"{ext.upper()} Raporu Dışa Aktar"),
            f"{default_stem}.{ext}",
            filters.get(ext, "All Files (*)"),
        )
        if not path:
            return
        if not path.lower().endswith(f".{ext}"):
            path += f".{ext}"
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            self.session.report(ext, path)
            self.statusBar().showMessage(
                say(self.lang, f"Report saved: {path}", f"Rapor kaydedildi: {path}")
            )
        except Exception as exc:
            QMessageBox.critical(self, say(self.lang, "Export Error", "Dışa Aktarma Hatası"), str(exc))
        finally:
            QApplication.restoreOverrideCursor()

    def export_dxf(self) -> None:
        if not HAS_DXF:
            return
        if self._last_result is None and not self.run_analysis(show_errors=True):
            return
        path, _ = QFileDialog.getSaveFileName(
            self,
            say(self.lang, "Export DXF Drawing", "DXF Çizimini Dışa Aktar"),
            "retaining_wall.dxf",
            "AutoCAD DXF (*.dxf)",
        )
        if not path:
            return
        if not path.lower().endswith(".dxf"):
            path += ".dxf"
        try:
            raw = self.session.dxf()
            Path(path).write_bytes(raw)
            self.statusBar().showMessage(
                say(self.lang, f"DXF saved: {path}", f"DXF kaydedildi: {path}")
            )
        except Exception as exc:
            QMessageBox.critical(self, say(self.lang, "DXF Error", "DXF Hatası"), str(exc))

    def export_study(self, kind: str) -> None:
        if not (HAS_STUDY or HAS_HEIGHTS):
            return
        ext = "xlsx" if kind == "xlsx" else "csv"
        filt = "Excel (*.xlsx)" if ext == "xlsx" else "CSV (*.csv)"
        path, _ = QFileDialog.getSaveFileName(
            self,
            say(self.lang, f"Export Study ({ext.upper()})", f"Çalışma Çıktısı ({ext.upper()})"),
            f"{MOD_KEY}_study.{ext}",
            filt,
        )
        if not path:
            return
        if not path.lower().endswith(f".{ext}"):
            path += f".{ext}"
        try:
            if HAS_HEIGHTS:
                self.session.export_heights(ext, path)
            else:
                self.session.export_study(ext, path)
            self.statusBar().showMessage(
                say(self.lang, f"Exported: {path}", f"Dışa aktarıldı: {path}")
            )
        except Exception as exc:
            QMessageBox.critical(self, say(self.lang, "Export Error", "Dışa Aktarma Hatası"), str(exc))

    # ------------------------------------------------------------------ Project Files
    def _confirm_discard(self) -> bool:
        if not self.dirty:
            return True
        reply = QMessageBox.question(
            self,
            say(self.lang, "Unsaved Changes", "Kaydedilmemiş Değişiklikler"),
            say(
                self.lang,
                "Save changes before continuing?",
                "Devam etmeden önce değişiklikler kaydedilsin mi?",
            ),
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
        )
        if reply == QMessageBox.StandardButton.Save:
            return self.save_project()
        return reply == QMessageBox.StandardButton.Discard

    def new_project(self) -> None:
        if not self._confirm_discard():
            return
        self.project_path = None
        meta = self.session.meta()
        self.input_panel.set_values(meta.get("defaults", {}))
        self.results_panel.clear_study()
        self.run_analysis(show_errors=False)
        self._set_dirty(False)

    def open_project_dialog(self) -> None:
        if not self._confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(
            self,
            say(self.lang, "Open Project", "Proje Aç"),
            "",
            f"Project (*.{PROJECT_EXT} *.json);;All Files (*)",
        )
        if path:
            self.open_project_file(path)

    def open_project_file(self, path: str) -> bool:
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            loaded = self.session.load_project(data)
            values = loaded["values"]
        except Exception as exc:
            QMessageBox.critical(self, say(self.lang, "Open Error", "Açma Hatası"), str(exc))
            return False
        self.project_path = Path(path)
        self.input_panel.set_values(values)
        self.results_panel.clear_study()
        self.run_analysis(show_errors=False)
        self._set_dirty(False)
        self.statusBar().showMessage(say(self.lang, f"Opened: {path}", f"Açıldı: {path}"))
        return True

    def save_project(self) -> bool:
        if self.project_path is None:
            return self.save_project_as()
        return self._write_project(self.project_path)

    def save_project_as(self) -> bool:
        default_name = str(self.project_path) if self.project_path else f"project.{PROJECT_EXT}"
        path, _ = QFileDialog.getSaveFileName(
            self,
            say(self.lang, "Save Project", "Projeyi Kaydet"),
            default_name,
            f"Project (*.{PROJECT_EXT});;JSON (*.json)",
        )
        if not path:
            return False
        if not (path.lower().endswith(f".{PROJECT_EXT}") or path.lower().endswith(".json")):
            path += f".{PROJECT_EXT}"
        return self._write_project(Path(path))

    def _write_project(self, path: Path) -> bool:
        try:
            payload = self.session.project_file(self.input_panel.get_values())
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, indent=2, ensure_ascii=False)
            self.project_path = path
            self._set_dirty(False)
            self.statusBar().showMessage(say(self.lang, f"Saved: {path}", f"Kaydedildi: {path}"))
            return True
        except Exception as exc:
            QMessageBox.critical(self, say(self.lang, "Save Error", "Kaydetme Hatası"), str(exc))
            return False

    def show_about(self) -> None:
        AboutDialog(self.lang, self).exec()

    def closeEvent(self, event: QCloseEvent) -> None:
        self._poll_timer.stop()
        if HAS_STUDY or HAS_HEIGHTS:
            self.session.cancel()
        if not self._confirm_discard():
            event.ignore()
            return
        event.accept()


def launch_gui(lang: str = "tr", project_path: Optional[str] = None) -> int:
    if os.environ.get("QT_QPA_PLATFORM") == "":
        os.environ.pop("QT_QPA_PLATFORM", None)
    app = QApplication.instance() or QApplication([])
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(__version__)
    app.setWindowIcon(app_icon())
    app.setStyle("Fusion")
    apply_theme()
    window = MainWindow(lang=lang, project_path=project_path)
    window.showMaximized()
    return app.exec()
