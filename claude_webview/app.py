"""Mentis MX-714 | pywebview frontend wired to the calculator engine.

    pip install pywebview
    python app.py
"""
from pathlib import Path

import webview

from mvp_server import CalculatorController

UI_DIR = Path(__file__).resolve().parent / "ui"

# Calculator shell is 322px wide + 24px body padding on each side.
WIN_WIDTH = 388
WIN_HEIGHT = 784


class Api:
    """Exposed to JS as window.pywebview.api."""

    def __init__(self):
        # Underscore keeps pywebview from exposing the controller to JS.
        self._calc = CalculatorController()

    def press(self, payload):
        return self._calc.press_key(payload)


def main():
    webview.create_window(
        title="Mentis MX-714",
        url=str(UI_DIR / "index.html"),
        js_api=Api(),
        width=WIN_WIDTH,
        height=WIN_HEIGHT,
        resizable=False,
        background_color="#a7a7a7",
    )
    webview.start()


if __name__ == "__main__":
    main()
