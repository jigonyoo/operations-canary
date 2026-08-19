from __future__ import annotations

import json
from pathlib import Path


UNSET_WEBHOOK = "⚠️미설정 — 지곤님 확인 필요"


def should_alert(checks: list[dict[str, object]], diff: dict[str, object]) -> bool:
    failed = any(item["status"] == "FAIL" for item in checks)
    changed = any(value > 0 for value in diff["counts"].values())
    return failed or changed


def build_payloads(run_id: str, checks: list[dict[str, object]], diff: dict[str, object]) -> dict[str, object]:
    failed = [item["name"] for item in checks if item["status"] == "FAIL"]
    summary = f"{run_id}: {len(failed)} failed checks; diff={diff['counts']}"
    return {
        "run_id": run_id,
        "sent": False,
        "destination": UNSET_WEBHOOK,
        "telegram": {"chat_id": UNSET_WEBHOOK, "text": summary, "parse_mode": "HTML"},
        "webhook": {"url": UNSET_WEBHOOK, "method": "POST", "json": {"event": "operations_canary", "run_id": run_id, "failed_checks": failed, "diff": diff["counts"]}},
    }


def write_alert_file(path: Path, run_id: str, checks: list[dict[str, object]], diff: dict[str, object]) -> Path | None:
    if not should_alert(checks, diff):
        return None
    path.mkdir(parents=True, exist_ok=True)
    target = path / f"{run_id}.json"
    target.write_text(json.dumps(build_payloads(run_id, checks, diff), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return target

