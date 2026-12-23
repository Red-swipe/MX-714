"""Actual pywebview GUI smoke test.

Runs the real application entry point in a subprocess with Edge WebView2,
drives the physical-style buttons through JavaScript, and checks that the
real Python bridge returns controller state that updates the LCD.
"""

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

pytestmark = pytest.mark.skipif(
    sys.platform != "win32" or importlib.util.find_spec("webview") is None,
    reason="real pywebview GUI test requires Windows with pywebview installed",
)

GUI_PROBE = r'''
import json
import os
import sys
import threading
import time

sys.stdout.reconfigure(encoding="utf-8")

import webview
import app as app_module

report = {"steps": [], "window_args": {}, "error": None}
real_create_window = webview.create_window
real_start = webview.start
holder = {}


def watchdog():
    time.sleep(30)
    print("RESULT_JSON:" + json.dumps({"error": "watchdog timeout"}), flush=True)
    os._exit(2)


threading.Thread(target=watchdog, daemon=True).start()


def create_window(*args, **kwargs):
    report["window_args"] = {
        "title": kwargs.get("title"),
        "url": kwargs.get("url"),
        "width": kwargs.get("width"),
        "height": kwargs.get("height"),
        "resizable": kwargs.get("resizable"),
        "background_color": kwargs.get("background_color"),
        "js_api": type(kwargs.get("js_api")).__name__,
    }
    window = real_create_window(*args, **kwargs)
    holder["window"] = window
    return window


def lcd_expression():
    return (
        "JSON.stringify(Array.from("
        "document.querySelectorAll('#lcdDisplay > div')"
        ").map(e => e.textContent))"
    )


def wait_until(window, code, timeout=10):
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        try:
            last = window.evaluate_js(code)
            if last:
                return last
        except Exception as exc:
            last = "ERR:" + repr(exc)
        time.sleep(0.05)
    raise RuntimeError("timeout waiting for " + code + ", last=" + repr(last))


def click_key(window, key):
    script = (
        "(function(){var b=document.querySelector("
        "'button[data-key=\"" + key + "\"]');"
        "if(!b) return false; b.click(); return true;})()"
    )
    if not window.evaluate_js(script):
        raise RuntimeError("missing button data-key=" + key)


def automation():
    window = holder.get("window")
    if window is None:
        report["error"] = "window was not created"
        return
    try:
        report["bridge_available"] = bool(
            wait_until(
                window,
                "!!(window.pywebview && window.pywebview.api && "
                "window.pywebview.api.press && window.pywebview.api.get_state)",
            )
        )
        wait_until(
            window,
            "document.getElementById('lcdDisplay').textContent.includes('Calculate')",
        )
        report["title"] = window.evaluate_js("document.title")
        report["brand"] = window.evaluate_js(
            "document.querySelector('.brand-casio').textContent + ' ' + "
            "document.querySelector('.brand-cwiz').textContent"
        )
        report["buttons"] = window.evaluate_js(
            "document.querySelectorAll('button[data-key]').length"
        )
        report["menu_key"] = window.evaluate_js(
            "document.querySelector('button[data-shift=\"SETUP\"]').dataset.key"
        )
        report["stylesheet_loaded"] = window.evaluate_js(
            "Array.from(document.styleSheets).some("
            "s => s.href && s.href.endsWith('style.css'))"
        )
        report["font_family"] = window.evaluate_js(
            "getComputedStyle(document.getElementById('lcdDisplay')).fontFamily"
        )
        report["initial_lines"] = window.evaluate_js(lcd_expression())

        def step(name, key=None, expected=None):
            if key is not None:
                click_key(window, key)
            if expected is not None:
                expected_literal = json.dumps(
                    json.dumps(expected, ensure_ascii=False, separators=(",", ":"))
                )
                wait_until(
                    window,
                    lcd_expression() + " === " + expected_literal,
                    timeout=8,
                )
            lines = window.evaluate_js(lcd_expression())
            report["steps"].append({"name": name, "lines": json.loads(lines)})

        step("click 1", "1", ["Calculate", "1|", ""])
        step("click 2", "2", ["Calculate", "12|", ""])
        step("cursor left", "dpad_left", ["Calculate", "1|2", ""])
        step("insert 9 at cursor", "9", ["Calculate", "19|2", ""])
        step("cursor right", "dpad_right", ["Calculate", "192|", ""])
        step("backspace del", "del", ["Calculate", "19|", ""])
        step("clear ac", "ac", ["Calculate", "|", ""])
        step("click 1", "1", ["Calculate", "1|", ""])
        step("click plus", "plus", ["Calculate", "1+|", ""])
        step("click 2", "2", ["Calculate", "1+2|", ""])
        step("equals result", "equals", ["Calculate", "1+2", "3"])
        step("clear after result", "ac", ["Calculate", "|", ""])
        step("click 1 for error", "1", ["Calculate", "1|", ""])
        step("click divide", "divide", ["Calculate", "1÷|", ""])
        step("click 0", "0", ["Calculate", "1÷0|", ""])
        step("equals error", "equals", ["Calculate", "", "Math ERROR"])
        step("clear after error", "ac", ["Calculate", "|", ""])
        step("open menu", "menu", ["Calculate", "MENU", "Calculate"])
        step("menu right", "dpad_right", ["Calculate", "MENU", "Complex"])
        step("enter complex", "equals", ["Complex", "|", ""])
        step("shift on", "shift", ["S Complex", "|", ""])
        step("shift 9 reset", "9", ["Calculate", "|", ""])
        report["shift_class_after_reset"] = window.evaluate_js(
            "document.body.classList.contains('shift-on')"
        )
        step("shift on for off", "shift", ["S Calculate", "|", ""])
        step("shift ac power off", "ac", [])
        step("ignored key while off", "1", [])
        step("power on", "on", ["Calculate", "|", ""])
    except Exception as exc:
        report["error"] = repr(exc)
    finally:
        try:
            window.destroy()
        except Exception:
            pass


def start(*args, **kwargs):
    return real_start(automation)


webview.create_window = create_window
webview.start = start
app_module.main()
print("RESULT_JSON:" + json.dumps(report), flush=True)
if report.get("error"):
    sys.exit(3)
'''


def test_real_pywebview_gui_loads_root_ui_and_drives_lcd_through_bridge():
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    result = subprocess.run(
        [sys.executable, "-c", GUI_PROBE],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=45,
    )
    assert result.returncode == 0, (
        f"GUI probe failed with code {result.returncode}\n"
        f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    )
    lines = [
        line[len("RESULT_JSON:") :]
        for line in result.stdout.splitlines()
        if line.startswith("RESULT_JSON:")
    ]
    assert lines, result.stdout
    report = json.loads(lines[-1])
    assert report.get("error") is None, report
    assert report["bridge_available"] is True
    assert report["title"] == "Mentis MX-714"
    assert report["brand"] == "MENTIS MX-714"
    assert report["buttons"] == 51
    assert report["menu_key"] == "menu"
    assert report["stylesheet_loaded"] is True
    assert "CWDisplay" in report["font_family"]
    assert report["initial_lines"] == '["Calculate","|",""]'

    window_args = report["window_args"]
    assert window_args["title"] == "Mentis MX-714"
    assert Path(window_args["url"]).resolve() == (ROOT / "ui" / "index.html").resolve()
    assert window_args["js_api"] == "Api"
    assert window_args["width"] == 388
    assert window_args["height"] == 784
    assert window_args["resizable"] is False
    assert window_args["background_color"] == "#a7a7a7"

    expected_steps = [
        "click 1",
        "click 2",
        "cursor left",
        "insert 9 at cursor",
        "cursor right",
        "backspace del",
        "clear ac",
        "click 1",
        "click plus",
        "click 2",
        "equals result",
        "clear after result",
        "click 1 for error",
        "click divide",
        "click 0",
        "equals error",
        "clear after error",
        "open menu",
        "menu right",
        "enter complex",
        "shift on",
        "shift 9 reset",
        "shift on for off",
        "shift ac power off",
        "ignored key while off",
        "power on",
    ]
    assert [step["name"] for step in report["steps"]] == expected_steps
    assert report["shift_class_after_reset"] is False
