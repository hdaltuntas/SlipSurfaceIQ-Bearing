"""SlipSurfaceIQ LE-style design system for SlipSurfaceIQ Bearing.

Light by default, dark on demand, with the same palette roles, workflow pills,
action rail and status toggles as SlipSurfaceIQ LE. The SVG brand assets stay
unchanged; printed/exported engineering reports keep their own light renderer.
"""
from __future__ import annotations

from functools import cache
from pathlib import Path
from string import Template

from PySide6.QtCore import QSettings
from PySide6.QtGui import QColor, QFont, QFontDatabase, QIcon, QPalette
from PySide6.QtWidgets import QApplication

THEME_NAME = "SlipSurface"
ASSETS_DIR = Path(__file__).resolve().parent / "assets"

#: One palette per appearance; the keys are shared by the QSS and the widgets
#: that paint themselves (plot placeholder, table row states, about links).
LIGHT = {
    "bg": "#f4f6fa", "base": "#ffffff", "card": "#ffffff", "input": "#ffffff",
    "text": "#253650", "border": "#d8e0ec", "mid": "#e9eef5", "hover": "#edf4ff",
    "checked": "#e1edff", "sel_bg": "#e1edff", "sel_text": "#2358a3",
    "disabled": "#74839a", "note": "#555f6d", "header": "#f0f3f8",
    "highlight": "#3978d4", "accent": "#2f6fd6",
    "ok": "#2e7d32", "warning": "#9a6a00", "error": "#c0392b",
    "warn_bg": "#fff6e0", "primary_text": "#ffffff",
}
DARK = {
    "bg": "#141e2d", "base": "#1d2a3c", "card": "#1d2a3c", "input": "#182437",
    "text": "#e5edf8", "border": "#34465e", "mid": "#27384e", "hover": "#2b405b",
    "checked": "#294b76", "sel_bg": "#294b76", "sel_text": "#ffffff",
    "disabled": "#91a2b9", "note": "#aab8cc", "header": "#233249",
    "highlight": "#78adf5", "accent": "#78adf5",
    "ok": "#8fce8f", "warning": "#f0c674", "error": "#ff9a9a",
    "warn_bg": "#3a3122", "primary_text": "#141e2d",
}

_DARK = False


def settings() -> QSettings:
    return QSettings("SlipSurface", "SlipSurface Bearing")


def is_dark() -> bool:
    return _DARK


def colors(dark: bool | None = None) -> dict:
    """The active palette, or the one for the appearance asked for."""
    return dict(DARK if (is_dark() if dark is None else dark) else LIGHT)


def app_icon() -> QIcon:
    return QIcon(str(ASSETS_DIR / "app_icon.svg"))


@cache
def interface_font() -> QFont:
    """Source Sans 3, bundled with the app (OFL), as in SlipSurfaceIQ LE.

    Registering the TTFs also gives text on the headless/offscreen Qt platform,
    whose font database is otherwise empty.
    """
    family = "Segoe UI"
    for name in ("Regular", "SemiBold", "Bold", "Italic"):
        font_id = QFontDatabase.addApplicationFont(
            str(ASSETS_DIR / "fonts" / f"SourceSans3-{name}.ttf")
        )
        if font_id >= 0:
            family = QFontDatabase.applicationFontFamilies(font_id)[0]
    return QFont(family, 10)


def symbol_icon() -> QIcon:
    return QIcon(str(ASSETS_DIR / "symbol.svg"))


def module_icon() -> QIcon:
    return QIcon(str(ASSETS_DIR / "bearing.svg"))


QSS = """
QWidget {
    background: $bg; color: $text;
    font-family: "Source Sans 3", "Segoe UI", "DejaVu Sans", sans-serif;
    font-size: 13px;
}
QMainWindow, QDialog, QSplitter, QScrollArea, QStackedWidget { background: $bg; }
QMenuBar, QMenu, QToolBar { background: $base; color: $text; }
QMenuBar { border-bottom: 1px solid $border; }
QMenuBar::item { padding: 6px 10px; background: transparent; }
QMenuBar::item:selected, QMenu::item:selected { background: $sel_bg; color: $sel_text; }
QMenu { border: 1px solid $border; padding: 4px 0; }
QMenu::item { padding: 7px 26px; }
QMenu::separator { height: 1px; background: $border; margin: 4px 10px; }
QToolBar { spacing: 4px; padding: 5px; border: 0; border-bottom: 1px solid $border; }
QToolBar::separator { background: $border; width: 1px; margin: 5px; }
QToolButton, QPushButton {
    background: $base; color: $text;
    border: 1px solid $border; border-radius: 6px;
    padding: 5px 10px; min-height: 20px;
}
QToolButton:hover, QPushButton:hover { background: $hover; border-color: $mid; }
QToolButton:checked, QPushButton:checked {
    background: $checked; color: $sel_text; border-color: $highlight;
}
QToolButton:disabled, QPushButton:disabled { background: $mid; color: $disabled; }
QToolButton:focus, QPushButton:focus { border-color: $highlight; }
QToolButton[workflowStep="true"] {
    border: 1px solid transparent; background: transparent;
    font-size: 13px; padding: 6px 10px;
}
QToolButton[workflowStep="true"]:hover { background: $hover; }
QToolButton[workflowStep="true"]:checked {
    background: $checked; color: $sel_text; font-weight: 600;
}
QToolButton[primaryAction="true"], QPushButton#settlePrimaryBtn {
    background: $highlight; color: $primary_text;
    border-color: $highlight; font-weight: 600;
}
QToolButton[primaryAction="true"]:hover, QPushButton#settlePrimaryBtn:hover {
    background: $accent; border-color: $accent;
}
QToolButton[primaryAction="true"]:disabled, QPushButton#settlePrimaryBtn:disabled {
    background: $mid; color: $disabled; border-color: $border;
}
QPushButton#settleSecondaryBtn { background: $base; }
QPushButton#settleDangerBtn { color: $error; border-color: $error; }
QPushButton#settleDangerBtn:hover { background: $warn_bg; }
QPushButton#settleLangBtn { color: $accent; font-weight: 600; }
QScrollArea#action_rail, QWidget#action_rail_content { background: $base; border: none; }
QScrollArea#action_rail { border-right: 1px solid $border; }
QLabel[railHeading="true"] {
    color: $disabled; font-size: 10px; font-weight: 600; padding: 2px 0;
    background: transparent;
}
QToolButton[railButton="true"] {
    background: transparent; border: 1px solid transparent; padding: 4px;
}
QToolButton[railButton="true"]:hover { background: $hover; }
QToolButton[railButton="true"]:checked { background: $checked; border-color: $highlight; }
QToolButton[railButton="true"]:disabled { background: transparent; }
QLabel[note="true"], QLabel#settleHintLabel, QLabel#settleFieldUnit {
    color: $note; background: transparent;
}
QLineEdit, QComboBox, QPlainTextEdit, QTextEdit, QAbstractItemView {
    background: $input; color: $text;
    selection-background-color: $sel_bg; selection-color: $sel_text;
    border: 1px solid $border; border-radius: 3px; padding: 4px;
}
QSpinBox, QDoubleSpinBox {
    background: $input; color: $text; min-height: 24px;
    border: 1px solid $border; border-radius: 3px;
}
QSpinBox QLineEdit, QDoubleSpinBox QLineEdit { padding: 0; border: none; }
QAbstractItemView::item:selected { background: $sel_bg; color: $sel_text; }
QHeaderView::section {
    background: $header; color: $text; padding: 6px; border: 1px solid $border;
}
QTableWidget, QTableView, QTreeWidget, QListWidget {
    border: 1px solid $border; alternate-background-color: $header;
    gridline-color: $border;
}
QTabWidget::pane { border: 1px solid $border; background: $base; }
QTabBar::tab { background: $header; color: $text; padding: 8px 13px; }
QTabBar::tab:selected {
    background: $base; color: $sel_text; border-bottom: 2px solid $highlight;
}
QGroupBox {
    border: 1px solid $border; border-radius: 6px;
    margin-top: 12px; padding-top: 10px; background: $card;
}
QGroupBox::title {
    subcontrol-origin: margin; left: 8px; padding: 0 4px;
    color: $note; font-weight: 600; background: transparent;
}
QCheckBox, QRadioButton { background: transparent; }
QSplitter::handle { background: $mid; }
QStatusBar { background: $base; color: $text; border-top: 1px solid $border; }
QStatusBar::item { border: none; }
QToolButton[statusToggle="true"] {
    background: transparent; color: $disabled; font-size: 12px;
    border: 1px solid transparent; padding: 2px 6px; font-weight: 600;
}
QToolButton[statusToggle="true"]:checked { background: $checked; color: $sel_text; }
QToolButton[statusToggle="true"]:hover { background: $hover; }
QScrollBar:vertical { width: 10px; background: $bg; margin: 0; }
QScrollBar:horizontal { height: 10px; background: $bg; margin: 0; }
QScrollBar::handle { background: $border; border-radius: 4px; }
QScrollBar::handle:vertical { min-height: 30px; }
QScrollBar::handle:horizontal { min-width: 30px; }
QScrollBar::handle:hover { background: $disabled; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QProgressBar { background: $header; color: $text; border: 0; text-align: center; }
QProgressBar::chunk { background: $highlight; }
QToolTip { background: $text; color: $bg; border: 0; padding: 5px; }

/* ---- Bearing workbench widgets ---------------------------------------- */
QFrame#settleMetricCard {
    background: $card; border: 1px solid $border; border-radius: 8px;
}
QFrame#settleMetricCard[checkState="ok"] { border-left: 4px solid $ok; }
QFrame#settleMetricCard[checkState="bad"] { border-left: 4px solid $error; }
QFrame#settleMetricCard[checkState="warn"] { border-left: 4px solid $warning; }
QLabel#settleMetricTitle { color: $note; font-size: 11px; background: transparent; }
QLabel#settleMetricValue {
    color: $text; font-size: 20px; font-weight: 600; background: transparent;
}
QLabel#settleMetricValue[checkState="ok"] { color: $ok; }
QLabel#settleMetricValue[checkState="bad"] { color: $error; }
QLabel#settleMetricValue[checkState="warn"] { color: $warning; }
QLabel#settleMetricSub { color: $note; font-size: 11px; background: transparent; }
QFrame#settleInfoStrip, QFrame#settleSectionPanel {
    background: $card; border: 1px solid $border; border-radius: 8px;
}
QFrame#settleInfoStrip { background: $mid; }
QLabel#settleSectionHeading { color: $text; font-weight: 600; background: transparent; }
QPlainTextEdit#settleReportText, QTableWidget#settleReportText {
    background: $base; font-family: Consolas, "DejaVu Sans Mono", monospace;
    font-size: 12px;
}
QFrame#settleWarningBanner {
    background: $warn_bg; border: 1px solid $warning; border-radius: 6px;
}
QFrame#settlePlotToolbar {
    background: $header; border: 1px solid $border; border-radius: 6px;
}
QPushButton#settlePlotToolBtn {
    background: transparent; border: 1px solid transparent; padding: 3px 8px;
}
QPushButton#settlePlotToolBtn:hover { background: $hover; }
QPushButton#settlePlotToolBtn:checked { background: $checked; border-color: $highlight; }
QPushButton#settlePillBtn {
    background: $base; border: 1px solid $border; border-radius: 10px;
    padding: 4px 10px;
}
QPushButton#settlePillBtn:hover { background: $hover; }
QPushButton#settlePillBtn:checked {
    background: $checked; color: $sel_text; border-color: $highlight; font-weight: 600;
}
QFrame#settleHeaderBar { background: $header; border: 1px solid $border; border-radius: 8px; }
QLabel#settleBrandTitle { font-size: 16px; font-weight: 700; background: transparent; }
QLabel#settleBrandSubtitle { color: $note; background: transparent; }
QLabel#settleIconBadge { background: $checked; border-radius: 8px; }
QDialog#settleAboutDialog { background: $bg; }
QFrame#settleAboutHero { background: $header; border: 1px solid $border; border-radius: 8px; }
QLabel#settleAboutTitle { font-size: 20px; font-weight: 700; background: transparent; }
QLabel#settleAboutDescriptor { color: $note; background: transparent; }
QLabel#settleAboutEdition { color: $accent; font-weight: 600; background: transparent; }
"""


def stylesheet(dark: bool | None = None) -> str:
    """The application QSS for the asked (or current) appearance."""
    return Template(QSS).substitute(colors(dark))


def apply_theme(dark: bool | None = None) -> bool:
    """Apply the palette, font and QSS; persist the choice. Returns `dark`."""
    global _DARK
    if dark is None:
        dark = settings().value("dark", False, type=bool)
    _DARK = bool(dark)
    settings().setValue("dark", _DARK)
    app = QApplication.instance()
    if app is None:
        return _DARK
    c = colors()
    pal = QPalette()
    for role in (QPalette.Window, QPalette.Button):
        pal.setColor(role, QColor(c["bg"]))
    for role in (QPalette.Base, QPalette.AlternateBase, QPalette.ToolTipBase):
        pal.setColor(role, QColor(c["base"]))
    for role in (QPalette.Text, QPalette.WindowText, QPalette.ButtonText, QPalette.ToolTipText):
        pal.setColor(role, QColor(c["text"]))
        pal.setColor(QPalette.Disabled, role, QColor(c["disabled"]))
    pal.setColor(QPalette.Highlight, QColor(c["highlight"]))
    pal.setColor(QPalette.HighlightedText, QColor("#ffffff"))
    pal.setColor(QPalette.PlaceholderText, QColor(c["disabled"]))
    pal.setColor(QPalette.Mid, QColor(c["border"]))
    app.setPalette(pal)
    app.setFont(interface_font())
    app.setStyleSheet(stylesheet())
    return _DARK
