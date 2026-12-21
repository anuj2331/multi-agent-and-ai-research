import ast
import math
import operator
import re
from typing import Callable


_BINARY_OPERATORS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPERATORS: dict[type[ast.unaryop], Callable[[float], float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def safe_calculate(expression: str) -> float:
    if len(expression) > 200:
        raise ValueError("Calculation is too long.")
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise ValueError("Calculation is not a valid arithmetic expression.") from exc

    def evaluate(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return evaluate(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            result = float(node.value)
        elif isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
            result = _UNARY_OPERATORS[type(node.op)](evaluate(node.operand))
        elif isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
            left = evaluate(node.left)
            right = evaluate(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 100:
                raise ValueError("Exponent is outside the supported range.")
            result = _BINARY_OPERATORS[type(node.op)](left, right)
        else:
            raise ValueError("Only basic arithmetic expressions are supported.")

        if isinstance(result, complex) or not math.isfinite(result) or abs(result) > 1e100:
            raise ValueError("Calculation result is outside the supported range.")
        return result

    try:
        return evaluate(tree)
    except (ArithmeticError, OverflowError) as exc:
        raise ValueError(f"Calculation failed: {exc}") from exc


def calculate_from_question(question: str) -> tuple[str | None, str | None]:
    match = re.match(r"^\s*(?:calculate|compute|what is)\s+(.+?)\s*\??\s*$", question, re.IGNORECASE)
    if not match:
        return None, None
    expression = match.group(1).rstrip(".")
    if not re.fullmatch(r"[\d\s()+\-*/%.]+", expression):
        return None, None
    try:
        result = safe_calculate(expression)
    except ValueError as exc:
        return expression, str(exc)
    return expression, f"{result:g}"
