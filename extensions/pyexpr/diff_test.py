"""Differential test: Python expr port vs expr-eval (JavaScript).

Usage (from the expr-eval repository root, after `npm run build`):
    python extensions/pyexpr/diff_test.py
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from expr import ParseError, evaluate  # noqa: E402

ROOT = HERE.parents[1]
DUMPER = HERE / "diff" / "dump_expr.cjs"

VARS = {"x": 3, "y": 4, "a": 2, "b": 5, "z": 0}

EXPRESSIONS = [
    "1 + 2 * 3",
    "(1 + 2) * 3",
    "2 ^ 3",
    "2 ^ 3 ^ 2",
    "-2 ^ 2",
    "5!",
    "3! + 2",
    "10 % 3",
    "7 / 2",
    "1 + 2 - 3 + 4",
    "x + y * a",
    "(x + y) * a",
    "x / y",
    "x > y",
    "x < y",
    "x >= 3",
    "x <= 2",
    "x == 3",
    "x != 3",
    "x > 0 ? x : y",
    "x > 10 ? x : y",
    "x > 0 ? y > 0 ? 1 : 2 : 3",
    "abs(-5)",
    "ceil(2.1)",
    "floor(2.9)",
    "round(2.5)",
    "round(-1.5)",
    "sqrt(16)",
    "pow(2, 10)",
    "min(x, y)",
    "max(x, y)",
    "ln(1)",
    "exp(0)",
    "sin(0)",
    "cos(0)",
    "PI",
    "E",
    "true",
    "false",
    "not true",
    "not false",
    "2 + 3 * 4 - 5 / 5",
    "(2 + 3) * (4 - 1)",
    "y ^ 2 - x ^ 2",
    "-x + y",
    "+x",
    "1 < 2 == true",
    "max(1, 2, 3) + min(4, 5)",
    "abs(x - y) + sqrt(9)",
    "x % 2 == 1",
    "(x + 1) * (y - 1) / 2",
    "pow(x, 2) + pow(y, 2)",
    "round(3.14159 * 100) / 100",
    "ceil(x / 2) * 2",
    "floor(-1.5)",
    "abs(x - 10) ^ 2",
]

BAD_EXPRESSIONS = [
    "1 +",
    "(1 + 2",
    "unknown_func(1)",
    "missing_var + 1",
    "1 ? 2",
]


def close(a, b) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(float(a), float(b), rel_tol=1e-9, abs_tol=1e-9)
    return a == b


def main() -> int:
    if not DUMPER.exists():
        print(f"missing {DUMPER}", file=sys.stderr)
        return 2

    pairs = [[expr, VARS] for expr in EXPRESSIONS + BAD_EXPRESSIONS]
    print(f"corpus: {len(pairs)} expressions")

    with tempfile.TemporaryDirectory() as tmp:
        pairs_path = Path(tmp) / "pairs.json"
        pairs_path.write_text(json.dumps(pairs), encoding="utf-8")
        proc = subprocess.run(
            ["node", str(DUMPER), str(pairs_path)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        if proc.returncode != 0:
            print("expr-eval dump failed:\n" + proc.stderr, file=sys.stderr)
            return 2
        reference = json.loads(proc.stdout)

    mismatches = []
    for item in reference:
        expr = item["expr"]
        try:
            actual_ok, actual = True, evaluate(expr, VARS)
        except (ParseError, ZeroDivisionError, ValueError) as exc:
            actual_ok, actual = False, str(exc)

        if actual_ok != item["ok"]:
            mismatches.append((expr, "accept/reject", item, actual_ok))
        elif actual_ok and not close(actual, item["value"]):
            mismatches.append((expr, "value", item["value"], actual))

    if mismatches:
        print(f"\n{len(mismatches)} mismatch(es):")
        for expr, field, expected, actual in mismatches[:20]:
            print(f"  {expr!r}: {field} expected={expected!r} actual={actual!r}")
        return 1

    print(f"OK: all {len(pairs)} expressions agree with expr-eval")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
