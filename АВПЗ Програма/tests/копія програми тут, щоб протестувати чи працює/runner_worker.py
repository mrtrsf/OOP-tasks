"""Isolated worker for the local teaching prototype.

This is a conservative educational runner, NOT a production security sandbox.
"""
from __future__ import annotations

import ast
import io
import json
import sys
import traceback
from typing import Any

MAX_OUTPUT = 12_000
ALLOWED_NODES = (
    ast.Module, ast.Expr, ast.Assign, ast.AnnAssign, ast.AugAssign,
    ast.Name, ast.Constant, ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare,
    ast.If, ast.For, ast.While, ast.Break, ast.Continue, ast.Pass,
    ast.FunctionDef, ast.Return, ast.arguments, ast.arg, ast.Call,
    ast.List, ast.Tuple, ast.Dict, ast.Set, ast.Subscript, ast.Slice,
    ast.IfExp, ast.JoinedStr, ast.FormattedValue,
    ast.Load, ast.Store,
    ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow,
    ast.UAdd, ast.USub, ast.Not, ast.And, ast.Or,
    ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Is, ast.IsNot,
    ast.In, ast.NotIn,
)
SAFE_BUILTINS: dict[str, Any] = {
    "print": print,
    "input": input,
    "len": len,
    "range": range,
    "int": int,
    "float": float,
    "str": str,
    "bool": bool,
    "list": list,
    "tuple": tuple,
    "dict": dict,
    "set": set,
    "sorted": sorted,
    "sum": sum,
    "min": min,
    "max": max,
    "abs": abs,
    "round": round,
    "enumerate": enumerate,
    "zip": zip,
    "all": all,
    "any": any,
    "ValueError": ValueError,
    "TypeError": TypeError,
    "IndexError": IndexError,
    "ZeroDivisionError": ZeroDivisionError,
}


class LimitedOutput(io.StringIO):
    """Capture stdout without allowing unbounded text output."""

    def write(self, text: str) -> int:
        current = self.tell()
        remaining = MAX_OUTPUT - current
        if remaining <= 0:
            return len(text)
        super().write(text[:remaining])
        return len(text)


def validate_source(source: str) -> ast.Module:
    """Parse source and allow only a small Python teaching subset."""
    try:
        tree = ast.parse(source, mode="exec")
    except SyntaxError:
        raise
    for node in ast.walk(tree):
        if not isinstance(node, ALLOWED_NODES):
            raise PermissionError(f"Конструкція «{type(node).__name__}» не дозволена в локальному режимі перевірки.")
        if isinstance(node, ast.Name) and node.id.startswith("__"):
            raise PermissionError("Імена з подвійним підкресленням не дозволені.")
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name):
                raise PermissionError("Дозволені лише прямі виклики функцій без доступу до атрибутів.")
            if node.keywords:
                raise PermissionError("Іменовані аргументи в локальному режимі перевірки не підтримуються.")
    return tree


def main() -> int:
    request_path = sys.argv[1]
    with open(request_path, "r", encoding="utf-8") as handle:
        payload = json.load(handle)
    source = str(payload.get("source", ""))
    input_text = str(payload.get("input", ""))
    result: dict[str, Any]
    try:
        tree = validate_source(source)
        code = compile(tree, "<student-submission>", "exec")
        output = LimitedOutput()
        original_stdout, original_stdin = sys.stdout, sys.stdin
        sys.stdout, sys.stdin = output, io.StringIO(input_text)
        try:
            namespace: dict[str, Any] = {"__builtins__": SAFE_BUILTINS, "__name__": "__student_program__"}
            exec(code, namespace, namespace)
        finally:
            sys.stdout, sys.stdin = original_stdout, original_stdin
        result = {"status": "ok", "output": output.getvalue(), "diagnostics": ""}
    except PermissionError as exc:
        result = {"status": "security_error", "output": "", "diagnostics": str(exc)}
    except SyntaxError as exc:
        result = {
            "status": "compile_error", "output": "",
            "diagnostics": f"Синтаксична помилка, рядок {exc.lineno}: {exc.msg}",
        }
    except BaseException as exc:  # catch program errors including SystemExit
        message = str(exc).strip() or type(exc).__name__
        result = {"status": "runtime_error", "output": "", "diagnostics": f"{type(exc).__name__}: {message}"}
    sys.stdout.write(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
