from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict


@dataclass(frozen=True)
class AllureSummary:
    total: int
    passed: int
    failed: int
    broken: int
    skipped: int
    unknown: int

    @property
    def pass_rate(self) -> float:
        if self.total <= 0:
            return 0.0
        return self.passed / self.total


def load_allure_summary(results_dir: Path) -> AllureSummary:
    counts: Dict[str, int] = {
        "passed": 0,
        "failed": 0,
        "broken": 0,
        "skipped": 0,
        "unknown": 0,
    }

    if not results_dir.exists():
        return AllureSummary(total=0, **counts)

    for result_file in results_dir.glob("*-result.json"):
        try:
            payload = json.loads(result_file.read_text(encoding="utf-8"))
        except Exception:
            counts["unknown"] += 1
            continue

        status = str(payload.get("status", "unknown")).lower()
        if status in counts:
            counts[status] += 1
        else:
            counts["unknown"] += 1

    total = sum(counts.values())
    return AllureSummary(total=total, **counts)
