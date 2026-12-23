"""Bridge, root-structure, and startup-configuration tests.

These tests exercise the Python Api bridge directly without a GUI.
"""

import copy
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

REQUIRED_STATE_KEYS = {
    "ok",
    "state",
    "poweredOn",
    "display",
    "expression",
    "result",
    "resultDisplayed",
    "cursorPosition",
    "expressionViewport",
    "ans",
    "error",
    "mode",
    "modeName",
    "modeNumber",
    "shift",
    "alpha",
    "insertMode",
    "settings",
    "menuPage",
    "menuIndex",
    "base",
    "selectedMode",
    "matrices",
    "vectors",
    "statistics",
    "distribution",
    "spreadsheet",
    "ratio",
    "variables",
}

BASE_STATE = {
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


def load_app():
    import app

    return app


def assert_complete_state(state):
    assert isinstance(state, dict)
    assert REQUIRED_STATE_KEYS.issubset(state)
    assert json.dumps(state)


def assert_bridge_error_state(state):
    assert_complete_state(state)
    assert state["ok"] is False
    assert state["state"] == "ERROR"
    assert isinstance(state["error"], str)
    assert "Bridge error" in state["error"]
    assert state["display"] == state["error"]
    bridge_error = state["bridgeError"]
    assert isinstance(bridge_error, dict)
    assert isinstance(bridge_error.get("type"), str)
    assert bridge_error["type"]
    assert isinstance(bridge_error.get("message"), str)
    assert bridge_error.get("operation")


def test_root_structure_establishes_entry_point_and_preserves_prototype():
    assert (ROOT / "app.py").is_file()
    assert (ROOT / "requirements.txt").is_file()

    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert "pywebview" in requirements.lower()

    ui = ROOT / "ui"
    for relative in (
        "index.html",
        "app.js",
        "style.css",
        "ClassWizFontSet/ClassWizCWDisplay-Regular.woff2",
        "ClassWizFontSet/OFL-CWDisplay.txt",
    ):
        assert (ui / relative).is_file(), relative

    prototype = ROOT / "claude_webview" / "ui"
    assert (ROOT / "claude_webview" / "app.py").is_file()
    assert (ui / "style.css").read_bytes() == (prototype / "style.css").read_bytes()
    assert (ui / "ClassWizFontSet" / "ClassWizCWDisplay-Regular.woff2").read_bytes() == (
        prototype / "ClassWizFontSet" / "ClassWizCWDisplay-Regular.woff2"
    ).read_bytes()
    assert (ui / "ClassWizFontSet" / "OFL-CWDisplay.txt").read_bytes() == (
        prototype / "ClassWizFontSet" / "OFL-CWDisplay.txt"
    ).read_bytes()

    html = (ui / "index.html").read_text(encoding="utf-8")
    prototype_html = (prototype / "index.html").read_text(encoding="utf-8")
    expected_html = prototype_html.replace(
        'data-shift="SETUP" data-key="setup"',
        'data-shift="SETUP" data-key="menu"',
    )
    assert html == expected_html
    assert 'data-key="menu"' in html
    assert 'data-key="setup"' not in html
    assert 'data-shift="SETUP"' in html
    assert 'href="style.css"' in html
    assert 'src="app.js"' in html
    assert "http://" not in html
    assert "https://" not in html

    css = (ui / "style.css").read_text(encoding="utf-8")
    assert "url(http" not in css
    assert "@font-face" in css
    assert "ClassWizCWDisplay-Regular.woff2" in css


def test_bridge_initial_state_is_complete_and_deep_copied():
    api = load_app().Api()
    state = api.get_state()
    assert_complete_state(state)
    assert state["state"] == "INPUT"
    assert state["poweredOn"] is True
    assert state["modeName"] == "Calculate"
    assert state["display"] == ""
    assert state["expression"] == ""
    assert state["result"] is None
    assert state["cursorPosition"] == 0
    assert state["ans"] == "0"
    assert state["shift"] is False
    assert state["alpha"] is False

    state["settings"]["angleUnit"] = "Radian"
    state["variables"]["A"] = 99.0
    state["expression"] = "mutated"
    fresh = api.get_state()
    assert fresh["settings"]["angleUnit"] == "Degree"
    assert fresh["variables"]["A"] == 0.0
    assert fresh["expression"] == ""


def test_bridge_key_press_returns_complete_display_state():
    api = load_app().Api()

    one = api.press({"key": "1"})
    assert_complete_state(one)
    assert one["ok"] is True
    assert one["expression"] == "1"
    assert one["display"] == "1"
    assert one["cursorPosition"] == 1

    api.press({"key": "2"})
    api.press({"key": "plus"})
    api.press({"key": "3"})
    result = api.press({"key": "equals"})
    assert_complete_state(result)
    assert result["state"] == "RESULT"
    assert result["expression"] == "12+3"
    assert result["result"] == "15"
    assert result["display"] == "15"
    assert result["ans"] == "15"
    assert result["resultDisplayed"] is True

    cleared = api.press({"key": "ac"})
    assert_complete_state(cleared)
    assert cleared["state"] == "INPUT"
    assert cleared["expression"] == ""
    assert cleared["display"] == ""

    result["variables"]["A"] = 42.0
    result["settings"]["angleUnit"] = "Radian"
    assert api.get_state()["variables"]["A"] == 0.0
    assert api.get_state()["settings"]["angleUnit"] == "Degree"


def test_bridge_menu_key_opens_menu_and_navigates_modes():
    api = load_app().Api()
    menu = api.press({"key": "menu", "action": "menu"})
    assert_complete_state(menu)
    assert menu["state"] == "MENU"
    assert menu["selectedMode"] == "Calculate"
    assert menu["menuPage"] == 1
    assert menu["menuIndex"] == 0

    moved = api.press({"key": "dpad_right"})
    assert moved["state"] == "MENU"
    assert moved["selectedMode"] == "Complex"
    assert moved["menuIndex"] == 1

    entered = api.press({"key": "equals"})
    assert entered["state"] == "INPUT"
    assert entered["modeName"] == "Complex"
    assert entered["selectedMode"] == "Complex"

    second_api = load_app().Api()
    second_api.press({"key": "menu"})
    for _ in range(8):
        page_two = second_api.press({"key": "dpad_right"})
    assert page_two["menuPage"] == 2
    assert page_two["selectedMode"] == "Table"
    chosen = second_api.press({"key": "2", "menuPage": 2})
    assert chosen["modeName"] == "Equation/Func"


def test_bridge_reset_action_resets_all_state_and_modifiers():
    app = load_app()
    api = app.Api()
    for key in ("1", "plus", "2", "equals"):
        api.press({"key": key})
    api.press({"key": "shift"})
    api.press({"key": "del"})
    api.press({"key": "menu"})
    api.press({"key": "dpad_right"})
    api.press({"key": "equals"})
    api._calc.update_setup_setting("angle_unit", "Radian")
    api._calc.set_variable("A", 5)
    api.press({"key": "shift"})
    dirty = api.get_state()
    assert dirty["modeName"] == "Complex"
    assert dirty["insertMode"] is True
    assert dirty["shift"] is True

    reset = api.press({"key": "9", "action": "RESET"})
    assert_complete_state(reset)
    assert reset["ok"] is True
    assert reset["state"] == "INPUT"
    assert reset["poweredOn"] is True
    assert reset["display"] == ""
    assert reset["expression"] == ""
    assert reset["result"] is None
    assert reset["resultDisplayed"] is False
    assert reset["cursorPosition"] == 0
    assert reset["ans"] == "0"
    assert reset["mode"] == "CALC"
    assert reset["modeName"] == "Calculate"
    assert reset["modeNumber"] == "1"
    assert reset["shift"] is False
    assert reset["alpha"] is False
    assert reset["insertMode"] is False
    assert reset["menuPage"] == 1
    assert reset["menuIndex"] == 0
    assert reset["selectedMode"] == "Calculate"
    assert reset["base"] == 10
    assert reset["settings"]["angleUnit"] == "Degree"
    assert reset["variables"]["A"] == 0.0

    lower = api.press({"key": "9", "action": "reset"})
    assert lower["ok"] is True
    assert lower["expression"] == ""


def test_bridge_invalid_payloads_return_diagnostic_error_states():
    api = load_app().Api()
    for payload in (None, "1", [], {}, {"key": ""}, {"key": 123}):
        result = api.press(payload)
        assert_bridge_error_state(result)
        assert result["poweredOn"] is True
        assert result["expression"] == ""
        assert "key" in result["bridgeError"] or payload in (None, "1", [], {})

    after = api.press({"key": "5"})
    assert after["ok"] is True
    assert after["expression"] == "5"


def test_bridge_exception_on_press_reset_and_get_state_returns_diagnostics():
    app = load_app()
    api = app.Api()

    def broken_press(payload):
        raise RuntimeError("boom")

    api._calc.press_key = broken_press
    result = api.press({"key": "1"})
    assert_bridge_error_state(result)
    assert "RuntimeError" in result["error"]
    assert "boom" in result["error"]
    assert result["bridgeError"]["type"] == "RuntimeError"
    assert result["bridgeError"]["message"] == "boom"
    assert result["bridgeError"]["key"] == "1"
    assert result["modeName"] == "Calculate"
    assert result["ans"] == "0"

    def broken_reset(target):
        raise ValueError("cannot reset")

    api._calc.reset_calculator = broken_reset
    reset = api.press({"key": "9", "action": "RESET"})
    assert_bridge_error_state(reset)
    assert "ValueError" in reset["error"]
    assert "cannot reset" in reset["error"]
    assert reset["bridgeError"]["operation"] == "reset"

    def broken_state():
        raise OSError("state unavailable")

    api._calc.get_state = broken_state
    state = api.get_state()
    assert_bridge_error_state(state)
    assert "OSError" in state["error"]
    assert "state unavailable" in state["error"]


def test_bridge_returns_fallback_complete_state_when_controller_is_broken():
    app = load_app()

    class BrokenController:
        def press_key(self, payload):
            raise RuntimeError("engine crashed")

        def reset_calculator(self, target):
            raise RuntimeError("reset crashed")

        def get_state(self):
            raise RuntimeError("get_state crashed")

    api = app.Api(controller=BrokenController())
    result = api.press({"key": "1"})
    assert_bridge_error_state(result)
    assert "RuntimeError" in result["error"]
    assert "engine crashed" in result["error"]
    assert result["poweredOn"] is True
    assert result["modeName"] == "Calculate"

    state = api.get_state()
    assert_bridge_error_state(state)
    assert "get_state crashed" in state["error"]


def test_bridge_rapid_consecutive_key_presses_are_serialized_and_consistent():
    app = load_app()
    api = app.Api()

    def press_one(_):
        return api.press({"key": "1"})

    with ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(press_one, range(40)))

    assert len(results) == 40
    for result in results:
        assert_complete_state(result)
        assert result["ok"] is True
    final_state = api.get_state()
    assert final_state["expression"] == "1" * 40
    assert final_state["cursorPosition"] == 40
    assert final_state["state"] == "INPUT"


def test_bridge_lock_prevents_concurrent_controller_access():
    app = load_app()

    class ConcurrencyProbeController:
        def __init__(self):
            self.guard = threading.Lock()
            self.active = 0
            self.max_active = 0
            self.press_calls = 0
            self.state_calls = 0

        def _enter(self):
            with self.guard:
                self.active += 1
                self.max_active = max(self.max_active, self.active)

        def _leave(self):
            with self.guard:
                self.active -= 1

        def press_key(self, payload):
            self._enter()
            try:
                time.sleep(0.01)
                with self.guard:
                    self.press_calls += 1
                return copy.deepcopy(BASE_STATE)
            finally:
                self._leave()

        def get_state(self):
            self._enter()
            try:
                time.sleep(0.01)
                with self.guard:
                    self.state_calls += 1
                return copy.deepcopy(BASE_STATE)
            finally:
                self._leave()

    controller = ConcurrencyProbeController()
    api = app.Api(controller=controller)

    def call(index):
        if index % 2 == 0:
            return api.press({"key": "1"})
        return api.get_state()

    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(call, range(20)))

    assert len(results) == 20
    assert controller.max_active == 1
    assert controller.press_calls == 10
    assert controller.state_calls == 10


def test_main_creates_expected_window_and_starts(monkeypatch):
    app = load_app()
    calls = {}

    class FakeWebview:
        @staticmethod
        def create_window(**kwargs):
            calls["window"] = kwargs

        @staticmethod
        def start():
            calls["started"] = True

    monkeypatch.setitem(sys.modules, "webview", FakeWebview)
    app.main()

    assert calls.get("started") is True
    window = calls["window"]
    assert window["title"] == "Mentis MX-714"
    assert Path(window["url"]).resolve() == (ROOT / "ui" / "index.html").resolve()
    assert isinstance(window["js_api"], app.Api)
    assert window["width"] == 388
    assert window["height"] == 784
    assert window["resizable"] is False
    assert window["background_color"] == "#a7a7a7"


def test_main_reports_missing_pywebview_dependency(monkeypatch):
    app = load_app()
    monkeypatch.setitem(sys.modules, "webview", None)
    with pytest.raises(RuntimeError, match="pywebview"):
        app.main()


def test_entry_point_imports_controller_from_repository_root():
    app = load_app()
    assert (app.UI_DIR / "index.html").is_file()
    api = app.Api()
    assert api.press({"key": "7"})["expression"] == "7"
