import pytest

from app.tools.calculator import calculate_from_question, safe_calculate


def test_safe_calculate_supports_basic_arithmetic() -> None:
    assert safe_calculate("(12 + 8) * 2") == 40


@pytest.mark.parametrize(
    "expression",
    ["__import__('os').system('whoami')", "2 ** 101", "1 / 0", "(-2) ** 0.5"],
)
def test_safe_calculate_rejects_unsafe_or_invalid_expressions(expression: str) -> None:
    with pytest.raises(ValueError):
        safe_calculate(expression)


def test_calculate_from_question_only_extracts_explicit_math() -> None:
    assert calculate_from_question("What is 12 * 4?") == ("12 * 4", "48")
    assert calculate_from_question("What is the best option?") == (None, None)
