"""Local code-checking adapter used by the Tkinter learning-system prototype.

It starts a short-lived isolated Python interpreter for each test case. The
worker applies an AST allow-list, restricted builtins and a parent-side timeout.
This is intentionally a teaching/demo mechanism, not a hardened sandbox.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

WORKER = Path(__file__).with_name("runner_worker.py")
MAX_CODE_CHARS = 20_000
MAX_INPUT_CHARS = 4_000
MAX_RESPONSE_CHARS = 20_000


class CodeRunnerError(RuntimeError):
    """Raised when the local runner itself cannot be started."""


class CodeRunner:
    """Run code against a task's test cases with a strict wall-clock timeout."""

    def __init__(self, timeout_seconds: float = 2.0) -> None:
        self.timeout_seconds = timeout_seconds

    @staticmethod
    def _normalize(text: str) -> str:
        return text.replace("\r\n", "\n").replace("\r", "\n").strip()

    def run_one(self, source: str, input_data: str) -> dict[str, Any]:
        if not source.strip():
            return {"status": "compile_error", "actual": "", "diagnostics": "Код не може бути порожнім.", "duration_ms": 0}
        if len(source) > MAX_CODE_CHARS:
            return {"status": "security_error", "actual": "", "diagnostics": f"Код перевищує {MAX_CODE_CHARS} символів.", "duration_ms": 0}
        if len(input_data) > MAX_INPUT_CHARS:
            return {"status": "security_error", "actual": "", "diagnostics": "Тестові вхідні дані завеликі.", "duration_ms": 0}
        if not WORKER.is_file():
            raise CodeRunnerError(f"Файл локального виконавця не знайдено: {WORKER}")

        started = time.perf_counter()
        with tempfile.TemporaryDirectory(prefix="avpz-check-") as temp_dir:
            request_file = Path(temp_dir) / "request.json"
            request_file.write_text(
                json.dumps({"source": source, "input": input_data}, ensure_ascii=False),
                encoding="utf-8",
            )
            env = os.environ.copy()
            env["PYTHONIOENCODING"] = "utf-8"
            command = [sys.executable, "-I", "-S", str(WORKER), str(request_file)]
            try:
                completed = subprocess.run(
                    command,
                    cwd=temp_dir,
                    env=env,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=self.timeout_seconds,
                    check=False,
                )
            except subprocess.TimeoutExpired:
                elapsed = int((time.perf_counter() - started) * 1000)
                return {
                    "status": "time_limit", "actual": "",
                    "diagnostics": f"Перевищено ліміт часу ({self.timeout_seconds:.1f} с).",
                    "duration_ms": elapsed,
                }
        elapsed = int((time.perf_counter() - started) * 1000)
        response = completed.stdout[:MAX_RESPONSE_CHARS]
        try:
            payload = json.loads(response)
        except json.JSONDecodeError as exc:
            diagnostic = completed.stderr[:1500] or f"Локальний виконавець повернув некоректну відповідь: {exc}"
            return {"status": "runner_error", "actual": "", "diagnostics": diagnostic, "duration_ms": elapsed}
        return {
            "status": payload.get("status", "runner_error"),
            "actual": str(payload.get("output", ""))[:MAX_RESPONSE_CHARS],
            "diagnostics": str(payload.get("diagnostics", ""))[:1500],
            "duration_ms": elapsed,
        }

    def check(self, source: str, test_cases: list[dict[str, Any]]) -> dict[str, Any]:
        results: list[dict[str, Any]] = []
        for case in test_cases:
            run = self.run_one(source, str(case.get("input_data", "")))
            expected = str(case.get("expected_output", ""))
            if run["status"] == "ok":
                status = "passed" if self._normalize(run["actual"]) == self._normalize(expected) else "wrong_answer"
            else:
                status = run["status"]
            results.append({
                "test_case_id": case.get("test_case_id"),
                "status": status,
                "expected": expected,
                "actual": run["actual"],
                "diagnostics": run["diagnostics"],
                "duration_ms": run["duration_ms"],
            })
        passed = sum(1 for item in results if item["status"] == "passed")
        total = len(results)
        if total and passed == total:
            overall = "accepted"
            summary = f"Зараховано: пройдено всі тести ({passed}/{total})."
        elif any(item["status"] == "time_limit" for item in results):
            overall = "time_limit"
            summary = f"Перевищено ліміт часу. Пройдено {passed}/{total} тестів."
        elif any(item["status"] == "security_error" for item in results):
            overall = "security_error"
            summary = f"Код містить недозволену конструкцію. Пройдено {passed}/{total} тестів."
        elif any(item["status"] == "compile_error" for item in results):
            overall = "compile_error"
            summary = f"Синтаксична помилка в програмі. Пройдено {passed}/{total} тестів."
        elif any(item["status"] in ("runtime_error", "runner_error") for item in results):
            overall = "runtime_error"
            summary = f"Помилка під час виконання або перевірки. Пройдено {passed}/{total} тестів."
        else:
            overall = "wrong_answer"
            summary = f"Не зараховано: пройдено {passed}/{total} тестів. Перевірте результати нижче."
        return {
            "status": overall,
            "summary": summary,
            "passed_count": passed,
            "total_count": total,
            "duration_ms": sum(int(item["duration_ms"]) for item in results),
            "results": results,
        }
