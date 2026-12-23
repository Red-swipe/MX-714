"""Headless browser tests for the root Mentis UI and JavaScript bridge integration.

These tests use Playwright with a mocked window.pywebview bridge. They verify
the UI loads, waits for pywebviewready, sends payloads, renders returned state,
serializes rapid presses, and shows bridge errors. They do not prove the real
pywebview GUI works; tests/test_gui_smoke.py covers that.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

UI_INDEX = ROOT / "ui" / "index.html"
UI_URL = UI_INDEX.as_uri()

sync_playwright = pytest.importorskip("playwright.sync_api").sync_playwright


def lcd_state(**overrides):
    state = {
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
        "settings": {},
        "menuPage": 1,
        "menuIndex": 0,
        "base": 10,
        "selectedMode": "Calculate",
        "matrices": {},
        "vectors": {},
        "statistics": {},
        "distribution": {},
        "spreadsheet": {},
        "ratio": {},
        "variables": {},
    }
    state.update(overrides)
    return state


@pytest.fixture(scope="module")
def browser():
    playwright = sync_playwright().start()
    browser_instance = playwright.chromium.launch(headless=True)
    try:
        yield browser_instance
    finally:
        browser_instance.close()
        playwright.stop()


@pytest.fixture
def ui_page(browser):
    context = browser.new_context()
    page = context.new_page()
    page_errors = []
    requests = []
    page.on("pageerror", lambda error: page_errors.append(str(error)))
    page.on("request", lambda request: requests.append(request.url))
    page.goto(UI_URL, wait_until="load")
    try:
        yield page, page_errors, requests
    finally:
        context.close()


def lcd_lines(page):
    return page.locator("#lcdDisplay > div").all_text_contents()


def wait_for_lcd_text(page, text, timeout=4000):
    page.wait_for_function(
        "(text) => document.getElementById('lcdDisplay').textContent.includes(text)",
        arg=text,
        timeout=timeout,
    )


def wait_for_press_calls(page, count, timeout=4000):
    page.wait_for_function(
        "(count) => (window.__calls || []).filter(c => c.method === 'press').length === count",
        arg=count,
        timeout=timeout,
    )


def install_standard_bridge(page, initial_state, press_states=None):
    page.evaluate(
        """({initial, pressStates}) => {
            window.__calls = [];
            window.__pressStates = (pressStates || []).map(s => JSON.parse(JSON.stringify(s)));
            window.pywebview = {
                api: {
                    get_state: function () {
                        window.__calls.push({method: 'get_state'});
                        return Promise.resolve(JSON.parse(JSON.stringify(initial)));
                    },
                    press: function (payload) {
                        window.__calls.push({
                            method: 'press',
                            payload: JSON.parse(JSON.stringify(payload))
                        });
                        const next = window.__pressStates.length
                            ? window.__pressStates.shift()
                            : JSON.parse(JSON.stringify(initial));
                        return Promise.resolve(next);
                    }
                }
            };
            window.dispatchEvent(new CustomEvent('pywebviewready'));
        }""",
        {"initial": initial_state, "pressStates": press_states or []},
    )


def click_key(page, key):
    page.locator(f'button[data-key="{key}"]').click()


def test_root_ui_loads_local_assets_without_errors_or_cdn_requests(ui_page):
    page, page_errors, requests = ui_page
    assert page_errors == []
    assert page.title() == "Mentis MX-714"
    assert page.locator("button[data-key]").count() == 51
    menu_button = page.locator('button[data-key="menu"]')
    assert menu_button.count() == 1
    assert menu_button.get_attribute("data-shift") == "SETUP"
    assert page.locator('button[data-key="setup"]').count() == 0

    assert requests, "expected local file requests"
    assert all(url.startswith("file:") for url in requests), requests
    assert page.evaluate("document.styleSheets.length") >= 1
    assert page.evaluate(
        "Array.from(document.styleSheets).some(s => s.href && s.href.endsWith('style.css'))"
    )
    font_family = page.evaluate(
        "getComputedStyle(document.getElementById('lcdDisplay')).fontFamily"
    )
    assert "CWDisplay" in font_family


def test_waits_for_pywebviewready_then_loads_initial_state_into_lcd(ui_page):
    page, page_errors, _ = ui_page
    click_key(page, "1")
    wait_for_lcd_text(page, "Bridge")
    assert "bridge" in page.locator("#lcdDisplay").text_content().lower()
    assert page.evaluate("typeof window.pywebview") == "undefined"

    initial = lcd_state()
    install_standard_bridge(
        page,
        initial,
        [lcd_state(expression="1", display="1", cursorPosition=1)],
    )
    wait_for_lcd_text(page, "Calculate")
    assert lcd_lines(page) == ["Calculate", "|", ""]
    assert page.evaluate("window.__calls.map(c => c.method)") == ["get_state"]
    assert not page.evaluate("document.body.classList.contains('shift-on')")
    assert not page.evaluate("document.body.classList.contains('alpha-on')")

    click_key(page, "1")
    wait_for_press_calls(page, 1)
    wait_for_lcd_text(page, "1|")
    assert lcd_lines(page) == ["Calculate", "1|", ""]
    calls = page.evaluate("window.__calls")
    assert calls[0]["method"] == "get_state"
    press_call = calls[1]
    assert press_call["method"] == "press"
    payload = press_call["payload"]
    assert payload["key"] == "1"
    assert payload["action"] == "1"
    assert payload["shift"] is None
    assert payload["alpha"] is None
    assert payload["shiftActive"] is False
    assert payload["alphaActive"] is False
    assert "expression" not in payload
    assert page_errors == []


def test_renderer_preserves_cursor_flags_pretty_result_error_menu_and_power_off(ui_page):
    page, page_errors, _ = ui_page
    install_standard_bridge(
        page,
        lcd_state(),
        [
            lcd_state(expression="12", cursorPosition=1),
            lcd_state(
                expression="12*3",
                cursorPosition=3,
                shift=True,
                alpha=True,
            ),
            lcd_state(
                state="RESULT",
                expression="12+3",
                result="15",
                resultDisplayed=True,
                cursorPosition=4,
            ),
            lcd_state(
                ok=False,
                state="ERROR",
                error="Math ERROR",
                display="Math ERROR",
            ),
            lcd_state(
                state="MENU",
                selectedMode="Complex",
                menuName=None,
            ),
            lcd_state(poweredOn=False, state="OFF", display=""),
        ],
    )
    wait_for_lcd_text(page, "Calculate")

    click_key(page, "1")
    wait_for_press_calls(page, 1)
    wait_for_lcd_text(page, "1|2")
    assert lcd_lines(page) == ["Calculate", "1|2", ""]

    click_key(page, "1")
    wait_for_press_calls(page, 2)
    wait_for_lcd_text(page, "12×|3")
    assert lcd_lines(page) == ["S A Calculate", "12×|3", ""]
    assert page.evaluate("document.body.classList.contains('shift-on')")
    assert page.evaluate("document.body.classList.contains('alpha-on')")

    click_key(page, "1")
    wait_for_press_calls(page, 3)
    wait_for_lcd_text(page, "12+3")
    assert lcd_lines(page) == ["Calculate", "12+3", "15"]
    assert "|" not in "".join(lcd_lines(page))

    click_key(page, "1")
    wait_for_press_calls(page, 4)
    wait_for_lcd_text(page, "Math ERROR")
    assert lcd_lines(page) == ["Calculate", "", "Math ERROR"]

    click_key(page, "1")
    wait_for_press_calls(page, 5)
    wait_for_lcd_text(page, "Complex")
    assert lcd_lines(page) == ["Calculate", "MENU", "Complex"]

    click_key(page, "1")
    wait_for_press_calls(page, 6)
    page.wait_for_function(
        "() => document.querySelectorAll('#lcdDisplay > div').length === 0"
    )
    assert lcd_lines(page) == []
    assert page_errors == []


def test_shift_and_alpha_sync_from_controller_state_and_build_action_labels(ui_page):
    page, page_errors, _ = ui_page
    install_standard_bridge(
        page,
        lcd_state(),
        [
            lcd_state(shift=True),
            lcd_state(expression="asin(", cursorPosition=5),
            lcd_state(alpha=True),
            lcd_state(expression="x", cursorPosition=1),
            lcd_state(shift=True),
            lcd_state(shift=True, expression="1", cursorPosition=1),
            lcd_state(),
        ],
    )
    wait_for_lcd_text(page, "Calculate")

    click_key(page, "shift")
    wait_for_press_calls(page, 1)
    wait_for_lcd_text(page, "S Calculate")
    assert page.evaluate("document.body.classList.contains('shift-on')")
    assert lcd_lines(page)[0] == "S Calculate"

    click_key(page, "sin")
    wait_for_press_calls(page, 2)
    wait_for_lcd_text(page, "asin(|")
    assert not page.evaluate("document.body.classList.contains('shift-on')")
    payload = page.evaluate("window.__calls[2].payload")
    assert payload["key"] == "sin"
    assert payload["action"] == "asin"
    assert payload["shiftActive"] is True
    assert payload["shift"] == "asin"

    click_key(page, "alpha")
    wait_for_press_calls(page, 3)
    wait_for_lcd_text(page, "A Calculate")
    assert page.evaluate("document.body.classList.contains('alpha-on')")
    assert lcd_lines(page)[0] == "A Calculate"

    click_key(page, "right_paren")
    wait_for_press_calls(page, 4)
    wait_for_lcd_text(page, "x|")
    assert not page.evaluate("document.body.classList.contains('alpha-on')")
    payload = page.evaluate("window.__calls[4].payload")
    assert payload["key"] == "right_paren"
    assert payload["action"] == "X"
    assert payload["alphaActive"] is True
    assert payload["alpha"] == "X"

    click_key(page, "shift")
    wait_for_press_calls(page, 5)
    wait_for_lcd_text(page, "S Calculate")
    click_key(page, "dpad_left")
    wait_for_press_calls(page, 6)
    wait_for_lcd_text(page, "1|")
    assert page.evaluate("document.body.classList.contains('shift-on')")
    assert page.evaluate("window.__calls[6].payload.shiftActive") is True

    click_key(page, "9")
    wait_for_press_calls(page, 7)
    page.wait_for_function(
        "() => !document.body.classList.contains('shift-on')"
    )
    payload = page.evaluate("window.__calls[7].payload")
    assert payload["key"] == "9"
    assert payload["action"] == "RESET"
    assert payload["shiftActive"] is True
    assert page_errors == []


def test_rapid_presses_are_queued_in_order_and_initial_state_cannot_overwrite_newer_state(
    ui_page,
):
    page, page_errors, _ = ui_page
    page.evaluate(
        """() => {
            window.__calls = [];
            window.__resolvers = [];
            window.pywebview = {
                api: {
                    get_state: function () {
                        window.__calls.push({method: 'get_state'});
                        return new Promise(function (resolve) {
                            window.__resolvers.push({kind: 'get_state', resolve: resolve});
                        });
                    },
                    press: function (payload) {
                        window.__calls.push({
                            method: 'press',
                            payload: JSON.parse(JSON.stringify(payload))
                        });
                        return new Promise(function (resolve) {
                            window.__resolvers.push({kind: 'press', resolve: resolve});
                        });
                    }
                }
            };
            window.dispatchEvent(new CustomEvent('pywebviewready'));
        }"""
    )
    page.wait_for_function("() => window.__calls.length === 1")
    click_key(page, "1")
    click_key(page, "2")
    page.wait_for_timeout(80)
    assert page.evaluate("window.__calls.length") == 1

    page.evaluate("(state) => window.__resolvers.shift().resolve(state)", lcd_state())
    page.wait_for_function("() => window.__calls.length === 2")
    assert page.evaluate("window.__calls[1].payload.key") == "1"
    assert page.evaluate("window.__calls[1].payload.action") == "1"

    page.evaluate(
        "(state) => window.__resolvers.shift().resolve(state)",
        lcd_state(expression="1", cursorPosition=1, display="1"),
    )
    page.wait_for_function("() => window.__calls.length === 3")
    assert page.evaluate("window.__calls[2].payload.key") == "2"

    page.evaluate(
        "(state) => window.__resolvers.shift().resolve(state)",
        lcd_state(expression="12", cursorPosition=2, display="12"),
    )
    wait_for_lcd_text(page, "12|")
    assert lcd_lines(page) == ["Calculate", "12|", ""]
    assert page.evaluate(
        "window.__calls.map(c => c.method === 'get_state' ? 'get_state' : c.payload.key)"
    ) == ["get_state", "1", "2"]
    assert page_errors == []


def test_rapid_clicks_reach_bridge_in_order_and_final_state_wins(ui_page):
    page, page_errors, _ = ui_page
    install_standard_bridge(
        page,
        lcd_state(),
        [
            lcd_state(expression="1", cursorPosition=1),
            lcd_state(expression="12", cursorPosition=2),
            lcd_state(expression="123", cursorPosition=3),
        ],
    )
    wait_for_lcd_text(page, "Calculate")
    for key in ("1", "2", "3"):
        click_key(page, key)
    wait_for_press_calls(page, 3)
    wait_for_lcd_text(page, "123|")
    assert lcd_lines(page) == ["Calculate", "123|", ""]
    keys = page.evaluate("window.__calls.slice(1).map(c => c.payload.key)")
    assert keys == ["1", "2", "3"]
    assert page_errors == []


def test_bridge_rejection_shows_visible_error_and_queue_recovers(ui_page):
    page, page_errors, _ = ui_page
    success = lcd_state(expression="5", cursorPosition=1)
    page.evaluate(
        """(success) => {
            window.__calls = [];
            window.__count = 0;
            window.pywebview = {
                api: {
                    get_state: function () {
                        window.__calls.push({method: 'get_state'});
                        return Promise.resolve({
                            ok: true, state: 'INPUT', poweredOn: true, display: '',
                            expression: '', result: null, resultDisplayed: false,
                            cursorPosition: 0, error: null, modeName: 'Calculate',
                            shift: false, alpha: false, selectedMode: 'Calculate',
                            menuPage: 1, menuIndex: 0
                        });
                    },
                    press: function (payload) {
                        window.__calls.push({
                            method: 'press',
                            payload: JSON.parse(JSON.stringify(payload))
                        });
                        window.__count += 1;
                        if (window.__count === 1) {
                            return Promise.reject(new Error('bridge offline'));
                        }
                        return Promise.resolve(JSON.parse(JSON.stringify(success)));
                    }
                }
            };
            window.dispatchEvent(new CustomEvent('pywebviewready'));
        }""",
        success,
    )
    wait_for_lcd_text(page, "Calculate")
    click_key(page, "1")
    wait_for_press_calls(page, 1)
    wait_for_lcd_text(page, "bridge offline")
    error_text = page.locator("#lcdDisplay").text_content()
    assert "bridge offline" in error_text
    assert "Bridge" in error_text or "Error" in error_text

    click_key(page, "2")
    wait_for_press_calls(page, 2)
    wait_for_lcd_text(page, "5|")
    assert lcd_lines(page) == ["Calculate", "5|", ""]
    assert page_errors == []


def test_bridge_initialization_failure_is_visible_and_clicks_are_not_silent(ui_page):
    page, page_errors, _ = ui_page
    page.evaluate("() => window.dispatchEvent(new CustomEvent('pywebviewready'))")
    wait_for_lcd_text(page, "unavailable")
    message = page.locator("#lcdDisplay").text_content()
    assert "bridge" in message.lower()
    assert "unavailable" in message.lower()

    click_key(page, "1")
    page.wait_for_timeout(80)
    after_click = page.locator("#lcdDisplay").text_content()
    assert "unavailable" in after_click.lower()
    assert page_errors == []


def test_menu_state_rendering_and_digit_payload_menu_page(ui_page):
    page, page_errors, _ = ui_page
    install_standard_bridge(
        page,
        lcd_state(
            state="MENU",
            selectedMode="Equation/Func",
            menuPage=2,
            menuIndex=1,
        ),
        [
            lcd_state(
                state="MENU",
                selectedMode="Inequality",
                menuPage=2,
                menuIndex=2,
            ),
            lcd_state(
                modeName="Table",
                mode="TABLE",
                selectedMode="Table",
                menuPage=2,
                menuIndex=0,
            ),
        ],
    )
    wait_for_lcd_text(page, "Equation/Func")
    assert lcd_lines(page) == ["Calculate", "MENU", "Equation/Func"]

    click_key(page, "dpad_right")
    wait_for_press_calls(page, 1)
    wait_for_lcd_text(page, "Inequality")
    dpad_payload = page.evaluate("window.__calls[1].payload")
    assert dpad_payload["key"] == "dpad_right"
    assert "menuPage" not in dpad_payload
    assert "menuIndex" not in dpad_payload

    click_key(page, "1")
    wait_for_press_calls(page, 2)
    wait_for_lcd_text(page, "Table")
    digit_payload = page.evaluate("window.__calls[2].payload")
    assert digit_payload["key"] == "1"
    assert digit_payload["action"] == "1"
    assert digit_payload["menuPage"] == 2
    assert digit_payload["menuIndex"] == 2
    assert lcd_lines(page) == ["Table", "|", ""]
    assert page_errors == []
