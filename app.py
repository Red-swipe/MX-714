"""Mentis MX-714 | pywebview frontend wired to the calculator engine.

    py -3.12-64 app.py
"""

from __future__ import annotations

import copy
import threading
from pathlib import Path
from typing import Any

from mvp_server import CalculatorController

UI_DIR = Path(__file__).resolve().parent / "ui"
TITLE = "Mentis MX-714"

# Calculator shell is 322px wide + 24px body padding on each side.
WIN_WIDTH = 388
WIN_HEIGHT = 784
BACKGROUND_COLOR = "#a7a7a7"

_FALLBACK_STATE: dict[str, Any] = {
    "ok": True,
    "state": "INPUT",
    "poweredOn": True,
    "display": "",
    "expression": "",
    "result": None,
    "resultDisplayed": False,
    "cursorPosition": 0,
    "expressionViewport": 0,
    "ans": "0",
    "error": None,
    "mode": "CALC",
    "modeName": "Calculate",
    "modeNumber": "1",
    "shift": False,
    "alpha": False,
    "insertMode": False,
    "settings": {
        "inputOutput": "MathI/MathO",
        "angleUnit": "Degree",
        "numberFormat": "Norm",
        "numberFormatPrecision": 1,
        "engineeringSymbols": False,
        "fractionResult": "d/c",
        "statisticsFrequency": False,
        "autoCalc": True,
        "showCell": "Value",
    },
    "menuPage": 1,
    "menuIndex": 0,
    "base": 10,
    "selectedMode": "Calculate",
    "matrices": {
        name: {"rows": 0, "cols": 0, "data": []} for name in ("A", "B", "C", "D")
    },
    "vectors": {name: {"dim": 0, "data": []} for name in ("A", "B", "C", "D")},
    "statistics": {"type": 0, "data": []},
    "distribution": {"type": 0, "params": {}, "result": None},
    "spreadsheet": {},
    "ratio": {"type": 1, "a": None, "b": None, "c_or_d": None, "x": None},
    "variables": {
        name: 0.0 for name in ("A", "B", "C", "D", "E", "F", "M", "X", "Y")
    },
}

_RESET_ATTRIBUTES = (
    ("shift", False),
    ("alpha", False),
    ("insert_mode", False),
    ("menu_page", 1),
    ("menu_index", 0),
    ("base_n_base", 10),
    ("expression_viewport", 0),
)


def _key_hint(value: Any) -> str | None:
    if value is None:
        return None
    return value if isinstance(value, str) else repr(value)


class Api:
    """Exposed to JavaScript as window.pywebview.api."""

    def __init__(self, controller: Any | None = None) -> None:
        # Underscore keeps these attributes from being exposed to JavaScript.
        self._calc = (
            controller if controller is not None else CalculatorController()
        )
        self._lock = threading.Lock()

    def get_state(self) -> dict[str, Any]:
        """Return a deep copy of the complete controller display state."""
        with self._lock:
            try:
                state = self._calc.get_state()
                if not isinstance(state, dict):
                    raise TypeError("controller get_state did not return an object")
                return copy.deepcopy(state)
            except Exception as exc:
                return self._error_state("get_state", exc)

    def press(self, payload: Any) -> dict[str, Any]:
        """Forward a validated key payload to the controller and return state."""
        if not isinstance(payload, dict):
            error = TypeError("payload must be a JSON object/dict")
            return self._error_state("press", error, None)
        key = payload.get("key")
        if not isinstance(key, str) or not key.strip():
            error = ValueError("payload key must be a non-empty string")
            return self._error_state("press", error, _key_hint(key))

        action = payload.get("action")
        is_reset = isinstance(action, str) and action.strip().upper() == "RESET"
        operation = "reset" if is_reset else "press"
        with self._lock:
            try:
                if is_reset:
                    result = self._reset_all_locked()
                else:
                    result = self._calc.press_key(dict(payload))
                if not isinstance(result, dict):
                    raise TypeError(
                        f"controller {operation} did not return an object"
                    )
                return copy.deepcopy(result)
            except Exception as exc:
                return self._error_state(operation, exc, key)

    def _reset_all_locked(self) -> dict[str, Any]:
        response = self._calc.reset_calculator("all")
        if not isinstance(response, dict) or response.get("ok") is not True:
            detail = (
                response.get("error", "unknown error")
                if isinstance(response, dict)
                else "invalid response"
            )
            raise RuntimeError(f"reset_calculator('all') failed: {detail}")
        for attribute, value in _RESET_ATTRIBUTES:
            if hasattr(self._calc, attribute):
                setattr(self._calc, attribute, value)
        undo_stack = getattr(self._calc, "undo_stack", None)
        if isinstance(undo_stack, list):
            undo_stack.clear()
        state = self._calc.get_state()
        if not isinstance(state, dict):
            raise TypeError("controller get_state did not return an object")
        return state

    def _error_state(
        self, operation: str, exc: BaseException, key: str | None = None
    ) -> dict[str, Any]:
        state = self._snapshot_for_error()
        detail = str(exc).strip()
        message = (
            f"Bridge error ({type(exc).__name__}): {detail}"
            if detail
            else f"Bridge error ({type(exc).__name__})"
        )
        state.update(
            {
                "ok": False,
                "state": "ERROR",
                "error": message,
                "display": message,
                "bridgeError": {
                    "operation": operation,
                    "type": type(exc).__name__,
                    "message": detail,
                    "key": key,
                },
            }
        )
        return state

    def _snapshot_for_error(self) -> dict[str, Any]:
        snapshot_getter = getattr(self._calc, "_state", None)
        if callable(snapshot_getter):
            try:
                snapshot = snapshot_getter()
                if isinstance(snapshot, dict):
                    state = copy.deepcopy(snapshot)
                    for field, default in _FALLBACK_STATE.items():
                        state.setdefault(field, copy.deepcopy(default))
                    return state
            except Exception:
                pass
        return copy.deepcopy(_FALLBACK_STATE)


def main() -> None:
    """Create the calculator window and start the pywebview event loop."""
    try:
        import webview
    except ImportError as exc:
        raise RuntimeError(
            "pywebview is required to launch MX-714. "
            "Install it with: pip install pywebview"
        ) from exc

    webview.create_window(
        title=TITLE,
        url=str(UI_DIR / "index.html"),
        js_api=Api(),
        width=WIN_WIDTH,
        height=WIN_HEIGHT,
        resizable=False,
        background_color=BACKGROUND_COLOR,
    )
    webview.start()


if __name__ == "__main__":
    main()
