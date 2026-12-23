"""Backend contract tests for the imported CalculatorController.

These tests exercise mvp_server directly, without pywebview or JavaScript.
"""

import json

import pytest

from mvp_server import CalculatorController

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


@pytest.fixture
def calc():
    return CalculatorController()


def press(calc, key, **extra):
    payload = {"key": key}
    payload.update(extra)
    return calc.press_key(payload)


def test_controller_initial_state_is_complete_and_serializable(calc):
    state = calc.get_state()
    assert REQUIRED_STATE_KEYS.issubset(state)
    assert json.dumps(state)
    assert state["ok"] is True
    assert state["state"] == "INPUT"
    assert state["poweredOn"] is True
    assert state["mode"] == "CALC"
    assert state["modeName"] == "Calculate"
    assert state["modeNumber"] == "1"
    assert state["display"] == ""
    assert state["expression"] == ""
    assert state["result"] is None
    assert state["resultDisplayed"] is False
    assert state["cursorPosition"] == 0
    assert state["ans"] == "0"
    assert state["error"] is None
    assert state["shift"] is False
    assert state["alpha"] is False
    assert state["insertMode"] is False
    assert state["menuPage"] == 1
    assert state["menuIndex"] == 0
    assert state["base"] == 10
    assert state["selectedMode"] == "Calculate"


def test_power_off_ignores_keys_until_on_resets_to_calculate(calc):
    assert calc.press_key({"key": "shift"})["shift"] is True
    off = calc.press_key({"key": "ac", "action": "OFF"})
    assert off["poweredOn"] is False
    assert off["state"] == "OFF"
    assert off["display"] == ""
    assert off["shift"] is False

    ignored = press(calc, "1")
    assert ignored["poweredOn"] is False
    assert ignored["state"] == "OFF"
    assert ignored["expression"] == ""

    on = press(calc, "on")
    assert on["poweredOn"] is True
    assert on["state"] == "INPUT"
    assert on["modeName"] == "Calculate"
    assert on["modeNumber"] == "1"
    assert on["expression"] == ""
    assert on["cursorPosition"] == 0
    assert on["display"] == ""


def test_expression_input_cursor_movement_and_insertion_at_cursor(calc):
    press(calc, "1")
    press(calc, "2")
    state = press(calc, "3")
    assert state["expression"] == "123"
    assert state["cursorPosition"] == 3
    assert state["display"] == "123"

    left = press(calc, "dpad_left")
    assert left["cursorPosition"] == 2
    inserted = press(calc, "9")
    assert inserted["expression"] == "1293"
    assert inserted["cursorPosition"] == 3

    right = press(calc, "dpad_right")
    assert right["cursorPosition"] == 4
    press(calc, "dpad_left")
    press(calc, "dpad_left")
    moved = press(calc, "dpad_right")
    assert moved["cursorPosition"] == 3


def test_backspace_shift_del_insert_mode_and_alpha_del_undo(calc):
    press(calc, "1")
    press(calc, "2")
    press(calc, "3")
    press(calc, "dpad_left")
    assert calc.get_state()["cursorPosition"] == 2

    deleted = press(calc, "del")
    assert deleted["expression"] == "13"
    assert deleted["cursorPosition"] == 1

    shift = press(calc, "shift")
    assert shift["shift"] is True
    insert = press(calc, "del")
    assert insert["insertMode"] is True
    assert insert["shift"] is False
    assert insert["expression"] == "13"

    alpha = press(calc, "alpha")
    assert alpha["alpha"] is True
    undone = press(calc, "del")
    assert undone["expression"] == "123"
    assert undone["cursorPosition"] == 2
    assert undone["alpha"] is False


def test_clear_keeps_mode_but_resets_expression_and_result(calc):
    press(calc, "1")
    press(calc, "plus")
    press(calc, "2")
    result = press(calc, "equals")
    assert result["state"] == "RESULT"
    assert result["display"] == "3"

    cleared = press(calc, "ac")
    assert cleared["state"] == "INPUT"
    assert cleared["expression"] == ""
    assert cleared["result"] is None
    assert cleared["resultDisplayed"] is False
    assert cleared["display"] == ""
    assert cleared["cursorPosition"] == 0
    assert cleared["modeName"] == "Calculate"


def test_reset_calculator_all_returns_state_and_clears_mode_memory(calc):
    calc.update_setup_setting("angle_unit", "Radian")
    calc.set_variable("A", 7)
    press(calc, "1")
    press(calc, "equals")
    assert calc.get_state()["ans"] == "1"

    response = calc.reset_calculator("all")
    assert response["ok"] is True
    state = response["state"]
    assert REQUIRED_STATE_KEYS.issubset(state)
    assert state["state"] == "INPUT"
    assert state["modeName"] == "Calculate"
    assert state["expression"] == ""
    assert state["result"] is None
    assert state["ans"] == "0"
    assert state["settings"]["angleUnit"] == "Degree"
    assert state["variables"]["A"] == 0.0


def test_evaluation_sets_result_ans_and_result_displayed(calc):
    press(calc, "1")
    press(calc, "2")
    press(calc, "plus")
    press(calc, "3")
    result = press(calc, "equals")
    assert result["ok"] is True
    assert result["state"] == "RESULT"
    assert result["expression"] == "12+3"
    assert result["result"] == "15"
    assert result["display"] == "15"
    assert result["ans"] == "15"
    assert result["resultDisplayed"] is True
    assert result["error"] is None


def test_divide_by_zero_reports_math_error(calc):
    press(calc, "1")
    press(calc, "divide")
    press(calc, "0")
    error = press(calc, "equals")
    assert error["ok"] is False
    assert error["state"] == "ERROR"
    assert error["error"] == "Math ERROR"
    assert error["display"] == "Math ERROR"
    assert error["poweredOn"] is True


def test_menu_navigation_and_mode_entry(calc):
    menu = press(calc, "menu")
    assert menu["state"] == "MENU"
    assert menu["selectedMode"] == "Calculate"
    assert menu["menuPage"] == 1
    assert menu["menuIndex"] == 0

    moved = press(calc, "dpad_right")
    assert moved["state"] == "MENU"
    assert moved["selectedMode"] == "Complex"
    assert moved["menuIndex"] == 1

    entered = press(calc, "equals")
    assert entered["state"] == "INPUT"
    assert entered["modeName"] == "Complex"
    assert entered["selectedMode"] == "Complex"

    page_two = press(calc, "menu")
    assert page_two["state"] == "MENU"
    assert page_two["menuPage"] == 1
    assert page_two["menuIndex"] == 1
    for _ in range(7):
        page_two = press(calc, "dpad_right")
    assert page_two["menuPage"] == 2
    assert page_two["menuIndex"] == 0
    assert page_two["selectedMode"] == "Table"
    entered_page_two = press(calc, "2", menuPage=2)
    assert entered_page_two["modeName"] == "Equation/Func"


def test_shift_and_alpha_modifier_behaviour(calc):
    shift = press(calc, "shift")
    assert shift["shift"] is True
    assert shift["alpha"] is False
    left = press(calc, "dpad_left")
    assert left["shift"] is True

    asin = press(calc, "sin")
    assert asin["expression"] == "asin("
    assert asin["shift"] is False

    alpha = press(calc, "alpha")
    assert alpha["alpha"] is True
    assert alpha["shift"] is False
    variable = press(calc, "sin")
    assert variable["expression"] == "asin(D"
    assert variable["alpha"] is False
