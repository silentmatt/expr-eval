# pyexpr — a Python port of expr-eval's core (L4)

A from-scratch Python implementation of [expr-eval](https://github.com/silentmatt/expr-eval)'s expression parser and evaluator, validated by **differential testing** against the JavaScript original.

## Scope

Supported:

- numbers, variables and constants (`PI`, `E`, `true`, `false`)
- `+ - * / %`, exponentiation `^` (right-associative), postfix factorial `!`
- unary `-`, `+`, `not`
- comparisons `== != < <= > >=`, ternary `?:`
- functions: `abs`, `ceil`, `floor`, `round` (grade-school rounding), `sqrt`, `pow`, `min`, `max`, `exp`, `sin`, `cos`, `tan`, `ln`, `trunc`

Out of scope (documented): array/object literals, `||` list concatenation, `in`, assignment, property access, custom operators and the rest of the built-in function set.

## Why the port is non-obvious

expr-eval deliberately differs from JavaScript operator meanings: `^` is **exponentiation**, not xor; `!` is a **postfix factorial**, not logical not; `||` is **array concatenation**. A port written from JavaScript intuition gets all three wrong — the differential test caught exactly that on the first run.

## Usage

```python
from expr import evaluate

evaluate("1 + 2 * 3")                  # 7
evaluate("2 ^ 3 ^ 2")                  # 512
evaluate("5!")                         # 120
evaluate("round(2.5)")                 # 3
evaluate("x > 0 ? x : y", {"x": 3, "y": 4})  # 3
```

## Differential test

```bash
# from the expr-eval repository root, after `npm install && npm run build`
python extensions/pyexpr/diff_test.py
# corpus: 61 expressions
# OK: all 61 expressions agree with expr-eval
```

## Unit tests

```bash
python -m pytest extensions/pyexpr/tests -q    # 12 passed
```

## Files

`expr.py` (232 lines), `diff_test.py` + `diff/dump_expr.cjs`, `tests/test_expr.py`.

## License

MIT — same as expr-eval.
