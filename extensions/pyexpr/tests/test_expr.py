"""Unit tests for the Python expr-eval port."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from expr import ParseError, evaluate  # noqa: E402


def test_arithmetic_precedence():
    assert evaluate("1 + 2 * 3") == 7
    assert evaluate("(1 + 2) * 3") == 9
    assert evaluate("2 + 3 * 4 - 5 / 5") == 13


def test_power_is_right_associative():
    assert evaluate("2 ^ 3") == 8
    assert evaluate("2 ^ 3 ^ 2") == 512


def test_unary_minus_below_power():
    assert evaluate("-2 ^ 2") == -4
    assert evaluate("(-2) ^ 2") == 4


def test_factorial():
    assert evaluate("5!") == 120
    assert evaluate("3! + 2") == 8


def test_rounding_is_half_up():
    assert evaluate("round(2.5)") == 3
    assert evaluate("round(-1.5)") == -1


def test_ternary():
    assert evaluate("1 ? 2 : 3") == 2
    assert evaluate("0 ? 2 : 3") == 3
    assert evaluate("1 ? 0 ? 4 : 5 : 6") == 5


def test_functions_and_constants():
    assert evaluate("abs(-5)") == 5
    assert evaluate("sqrt(16)") == 4
    assert evaluate("pow(2, 10)") == 1024
    assert evaluate("max(1, 2, 3)") == 3
    assert evaluate("PI") == pytest.approx(3.141592653589793)


def test_variables():
    assert evaluate("x + y * a", {"x": 3, "y": 4, "a": 2}) == 11


def test_comparisons():
    assert evaluate("1 < 2") is True
    assert evaluate("1 == 2") is False
    assert evaluate("1 != 2") is True


def test_unary_not():
    assert evaluate("not true") is False
    assert evaluate("not 0") is True


def test_parse_errors():
    for bad in ["1 +", "(1 + 2", "1 ? 2"]:
        with pytest.raises(ParseError):
            evaluate(bad)


def test_unknown_function_and_variable():
    with pytest.raises(ParseError):
        evaluate("nope(1)")
    with pytest.raises(ParseError):
        evaluate("missing + 1")
