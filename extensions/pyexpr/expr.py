"""A Python port of expr-eval's expression parser and evaluator (subset).

Implements the arithmetic core of `silentmatt/expr-eval` with its actual
operator semantics: ``^`` is exponentiation (not xor), ``!`` is a postfix
factorial, unary ``not`` is a word operator, and ``round`` uses grade-school
rounding. Used as the subject of a differential test against the JavaScript
original.

Out of scope: array/object literals, ``||`` list concatenation, ``in``,
assignment, property access, custom operators and most built-in functions.
"""
from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Tuple

Token = Tuple[str, Any]

_TOKEN_RE = re.compile(
    r"""
    (?P<number>\d+\.\d*|\.\d+|\d+)
  | (?P<ident>[A-Za-z_$][A-Za-z0-9_$]*)
  | (?P<op>[-+*/%^!(),?:<>]=?|==|!=)
  | (?P<space>\s+)
""",
    re.VERBOSE,
)


class ParseError(ValueError):
    pass


def tokenize(source: str) -> List[Token]:
    tokens: List[Token] = []
    pos = 0
    while pos < len(source):
        match = _TOKEN_RE.match(source, pos)
        if not match:
            raise ParseError(f"unexpected character at {pos}: {source[pos]!r}")
        pos = match.end()
        if match.lastgroup == "space":
            continue
        text = match.group()
        if match.lastgroup == "number":
            tokens.append(("number", float(text) if "." in text else int(text)))
        elif match.lastgroup == "ident":
            tokens.append(("ident", text))
        else:
            tokens.append(("op", text))
    tokens.append(("eof", None))
    return tokens


def _round_half_up(value: float) -> int:
    return math.floor(value + 0.5)


def _factorial(value: float) -> float:
    if value < 0 and value == int(value):
        raise ValueError("factorial of a negative integer")
    return math.gamma(value + 1)


FUNCTIONS = {
    "abs": abs,
    "ceil": math.ceil,
    "floor": math.floor,
    "round": _round_half_up,
    "sqrt": math.sqrt,
    "pow": pow,
    "min": min,
    "max": max,
    "exp": math.exp,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "ln": math.log,
    "trunc": math.trunc,
}

CONSTANTS = {"PI": math.pi, "E": math.e, "true": True, "false": False}


class Parser:
    def __init__(self, source: str) -> None:
        self.tokens = tokenize(source)
        self.index = 0

    def peek(self) -> Token:
        return self.tokens[self.index]

    def next(self) -> Token:
        token = self.tokens[self.index]
        self.index += 1
        return token

    def accept(self, op: str) -> bool:
        kind, value = self.peek()
        if kind == "op" and value == op:
            self.index += 1
            return True
        if kind == "ident" and value == op:
            self.index += 1
            return True
        return False

    def expect(self, op: str) -> None:
        if not self.accept(op):
            raise ParseError(f"expected {op!r}, got {self.peek()!r}")

    def parse(self) -> Any:
        node = self.ternary()
        if self.peek()[0] != "eof":
            raise ParseError(f"unexpected token {self.peek()!r}")
        return node

    def ternary(self) -> Any:
        cond = self.comparison()
        if self.accept("?"):
            when_true = self.ternary()
            self.expect(":")
            when_false = self.ternary()
            return ("ternary", cond, when_true, when_false)
        return cond

    def comparison(self) -> Any:
        node = self.additive()
        while True:
            kind, value = self.peek()
            if kind == "op" and value in ("<", "<=", ">", ">=", "==", "!="):
                self.next()
                node = ("binary", value, node, self.additive())
            else:
                return node

    def additive(self) -> Any:
        node = self.multiplicative()
        while True:
            if self.accept("+"):
                node = ("binary", "+", node, self.multiplicative())
            elif self.accept("-"):
                node = ("binary", "-", node, self.multiplicative())
            else:
                return node

    def multiplicative(self) -> Any:
        node = self.unary()
        while True:
            if self.accept("*"):
                node = ("binary", "*", node, self.unary())
            elif self.accept("/"):
                node = ("binary", "/", node, self.unary())
            elif self.accept("%"):
                node = ("binary", "%", node, self.unary())
            else:
                return node

    def unary(self) -> Any:
        if self.accept("-"):
            return ("unary", "-", self.unary())
        if self.accept("+"):
            return ("unary", "+", self.unary())
        if self.accept("not"):
            return ("unary", "not", self.unary())
        return self.power()

    def power(self) -> Any:
        node = self.primary()
        if self.accept("^"):
            node = ("binary", "^", node, self.unary())  # right-associative
        return self.factorial(node)

    def factorial(self, node: Any) -> Any:
        while self.accept("!"):
            node = ("factorial", node)
        return node

    def primary(self) -> Any:
        kind, value = self.next()
        if kind == "number":
            return ("number", value)
        if kind == "ident":
            if self.accept("("):
                args = []
                if not self.accept(")"):
                    args.append(self.ternary())
                    while self.accept(","):
                        args.append(self.ternary())
                    self.expect(")")
                return ("call", value, args)
            return ("variable", value)
        if kind == "op" and value == "(":
            node = self.ternary()
            self.expect(")")
            return self.factorial(node)
        raise ParseError(f"unexpected token {value!r}")


def _truthy(value: Any) -> bool:
    return bool(value)


def evaluate_node(node: Any, variables: Dict[str, Any]) -> Any:
    kind = node[0]
    if kind == "number":
        return node[1]
    if kind == "variable":
        name = node[1]
        if name in variables:
            return variables[name]
        if name in CONSTANTS:
            return CONSTANTS[name]
        raise ParseError(f"undefined variable {name!r}")
    if kind == "unary":
        op, operand = node[1], evaluate_node(node[2], variables)
        if op == "-":
            return -operand
        if op == "+":
            return +operand
        return not _truthy(operand)
    if kind == "factorial":
        return _factorial(evaluate_node(node[1], variables))
    if kind == "binary":
        op = node[1]
        if op == "^":
            return evaluate_node(node[2], variables) ** evaluate_node(node[3], variables)
        left = evaluate_node(node[2], variables)
        right = evaluate_node(node[3], variables)
        return _apply(op, left, right)
    if kind == "ternary":
        cond = evaluate_node(node[1], variables)
        return evaluate_node(node[2] if _truthy(cond) else node[3], variables)
    if kind == "call":
        name = node[1]
        args = [evaluate_node(arg, variables) for arg in node[2]]
        if name not in FUNCTIONS:
            raise ParseError(f"unknown function {name!r}")
        return FUNCTIONS[name](*args)
    raise ParseError(f"bad node {node!r}")


def _apply(op: str, left: Any, right: Any) -> Any:
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    if op == "*":
        return left * right
    if op == "/":
        return left / right
    if op == "%":
        return left % right
    if op == "<":
        return left < right
    if op == "<=":
        return left <= right
    if op == ">":
        return left > right
    if op == ">=":
        return left >= right
    if op == "==":
        return left == right
    if op == "!=":
        return left != right
    raise ParseError(f"unknown operator {op!r}")


def evaluate(source: str, variables: Dict[str, Any] | None = None) -> Any:
    return evaluate_node(Parser(source).parse(), variables or {})
