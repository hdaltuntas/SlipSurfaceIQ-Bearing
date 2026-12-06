"""Capture verified light/dark PySide6 screenshots of SlipSurfaceIQ Bearing."""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PySide6.QtWidgets import QApplication  # noqa: E402

from bearing_app.ui.main_window import MainWindow  # noqa: E402
from bearing_app.ui.theme import apply_theme  # noqa: E402


def main() -> int:
    out_dir = ROOT / "docs" / "screenshots"
    out_dir.mkdir(parents=True, exist_ok=True)

    app = QApplication.instance() or QApplication([])
    apply_theme(False)

    win = MainWindow(lang="tr")
    win.resize(1500, 920)
    win.show()
    app.processEvents()

    def shot(name: str) -> None:
        app.processEvents()
        win.grab().save(str(out_dir / name))

    figs = list(win._last_result.get("figures") or [])
    first = "schematic" if "schematic" in figs else (figs[0] if figs else "")
    second = "envelope" if "envelope" in figs else (figs[1] if len(figs) > 1 else first)

    # light appearance (default)
    win.set_theme(False)
    win.show_results(0)
    shot("bearing-summary-light.png")
    if first:
        win.show_results(1)
        win.results_panel.analysis_plot._select_view(first)
        shot("bearing-chart-light.png")
    if "soil" in win.input_panel.tab_names:
        win.show_results(0)
        win.set_step(win.input_panel.tab_names.index("soil"))
        shot("bearing-soil-light.png")

    # dark appearance
    win.set_theme(True)
    win.set_step(0)
    win.show_results(0)
    shot("bearing-summary-dark.png")
    if first:
        win.show_results(1)
        win.results_panel.analysis_plot._select_view(first)
        shot("bearing-chart-dark.png")
    if second:
        win.results_panel.analysis_plot._select_view(second)
        shot("bearing-chart2-dark.png")

    win.dirty = False
    win.close()
    print("Captured screenshots in", out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
