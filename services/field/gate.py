"""Public synthetic contract examples. The serving app never reads these checks."""

import json
import time
from math import ceil
from pathlib import Path

from intelligence.analyze import simulate
from intelligence.contracts import Result
from intelligence.validate import validate

from .migration import replay
from .router import benchmark
from .store import FALLBACK, documents, initialize, search

ROOT = Path(__file__).resolve().parents[2]
CASES = [
    json.loads(line)
    for line in (ROOT / "checks/public-cases.jsonl")
    .read_text(encoding="utf8")
    .splitlines()
]
TEXT = {f"{t}/{c}@{v}": body for t, c, v, level, title, body in documents()}


def check(case):
    if "tenant" in case:
        result = search(case["tenant"], case["role"], case["query"])
        ref = case["expected"]
        return (
            result == {"answer": TEXT[ref], "citations": [ref]}
            if ref
            else result == {"answer": FALLBACK, "citations": []}
        )
    row = dict(
        body=case["body"],
        subject="",
        name="Case Tester",
        email="case@example.com",
        conversation_history=[],
        status="New",
        hold=False,
        received="2026-12-24T12:00:00+00:00",
    )
    answer = Result.model_validate_json(validate(row, simulate(row)).model_dump_json())
    return (
        answer.classification == case["category"]
        and answer.escalation_required == case["hold"]
        and answer.review_required
        and not (case["category"] == "Spam" and answer.response_body)
    )


def gate():
    initialize()
    times = []
    failed = []
    for i, case in enumerate(CASES, 1):
        start = time.perf_counter()
        if not check(case):
            failed.append(i)
        times.append((time.perf_counter() - start) * 1000)
    p95 = sorted(times)[ceil(0.95 * len(times)) - 1]
    parity = replay()
    print(
        json.dumps(
            dict(
                public_cases=len(CASES),
                failed_lines=failed,
                p95_ms=round(p95, 2),
                migration=parity,
                simulation=benchmark(),
            ),
            indent=2,
        )
    )
    if (
        len(CASES) < 69
        or len(set(map(json.dumps, CASES))) != len(CASES)
        or sum("tenant" in case for case in CASES) < 32
        or failed
        or p95 > 500
        or parity["cutover_blocked"]
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    gate()
