"""Check bounded parsing, exact forms, domain restrictions and all roots."""

import pytest
from app.verify import equal, parse_safe, solve_equation, step_equivalent, answers_match


@pytest.mark.parametrize(
    "a,b",
    [
        ("2x", "x+x"),
        ("3(x+1)", "3x+3"),
        ("(a+b)(a-b)", "a^2-b²"),
        ("√9 × ६ ÷ 2", "9"),
        (r"\frac{3}{6}", "0.5"),
        ("sin(30°)", "1/2"),
        ("25%", "1/4"),
        ("3−1", "2"),
    ],
)
def test_equal(a, b):
    assert equal(a, b) is True


@pytest.mark.parametrize(
    "s",
    [
        "",
        "__import__('os')",
        "10**10**10",
        "x.foo",
        "1e999",
        "(" * 40 + "2" + ")" * 40,
        "3**101",
        "(10**100)**99",
    ],
)
def test_reject(s):
    assert parse_safe(s) is None


def test_sets():
    assert solve_equation("x+1", "x") == []
    assert solve_equation("x", "x") == ["all real numbers"]
    assert answers_match(solve_equation("x^2", "2"), ["sqrt(2)", "-sqrt(2)"])
    assert step_equivalent("x=2", "x^2=4") is False
    assert step_equivalent("(x^2-1)/(x-1)=2", "x+1=2") is False
    assert answers_match("x=3 or x=1/2", [".5", "3"])
    assert not answers_match("3", [".5", "3"])


def test_quadratic_formula_branches_match_followthrough_roots():
    assert step_equivalent("x = (-7 +- 5)/4", "x = -1/2 or -3") is True
    assert step_equivalent("x = (+7 ± 5)/4", "x = -1/2 or -3") is False
