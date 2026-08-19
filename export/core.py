from __future__ import annotations

import csv
import json
from pathlib import Path


BOUNDARIES = [
    "A source that disappears before a snapshot is saved.",
    "A value whose format is valid but whose business meaning is wrong.",
    "Fields not declared in mapping.yaml or checks.yaml.",
    "A snapshot that was already corrupted before replay.",
    "Live permissions, scheduler health, and network behavior.",
]


def _display(value: object) -> str:
    if value is None:
        return "—"
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value)


def render_report(run: dict[str, object]) -> str:
    counts = run["status_counts"]
    lines = [
        f"PASS {counts['PASS']} / REVIEW {counts['REVIEW']} / FAIL {counts['FAIL']} · compared with {run['comparison_run'] or 'no prior run'}",
        "",
        f"Control: planted {run['control']['planted']} kinds / caught {run['control']['caught']} / missed {run['control']['missed']} / false alarms {run['control']['false_alarms']}",
        "",
        "## Changed or failed first",
        "",
    ]
    changed_checks = [item for item in run["checks"] if item["status"] != "PASS"]
    if changed_checks:
        lines.extend(["| Name | Expected | This run | Previous | Verdict | What to look at |", "|---|---|---|---|---|---|"])
        for item in changed_checks:
            lines.append(f"| {item['name']} | {_display(item['expected'])} | {_display(item['current'])} | {_display(item['previous'])} | {item['status']} | {item['what_to_review']} |")
    else:
        lines.append("No declared check failed and no run-to-run data change was recorded.")
    lines.extend(["", "### Run-to-run diff", "", f"- New rows: {run['diff']['counts']['new']}", f"- Removed rows: {run['diff']['counts']['removed']}", f"- Value-changed rows: {run['diff']['counts']['changed_rows']} ({run['diff']['counts']['changed_fields']} field changes)", f"- Schema changes: {run['diff']['counts']['schema']}"])
    for item in run["diff"]["changed"]:
        lines.append(f"- `{item['order_id']}` · `{item['field']}`: `{_display(item['before'])}` → `{_display(item['after'])}`")
    for item in run["diff"]["schema"]:
        lines.append(f"- schema {item['kind']} · `{item['before']}` → `{item['after']}`")
    lines.extend(["", "<details>", "<summary>Unchanged checks</summary>", "", "| Name | Expected | This run | Previous | Verdict | What to look at |", "|---|---|---|---|---|---|"])
    for item in run["checks"]:
        if item["status"] == "PASS":
            lines.append(f"| {item['name']} | {_display(item['expected'])} | {_display(item['current'])} | {_display(item['previous'])} | PASS | {item['what_to_review']} |")
    lines.extend(["", "</details>", "", "## What this canary does not see / 이 감시가 보지 않는 것", ""])
    lines.extend(f"- {item}" for item in BOUNDARIES)
    lines.extend(["", "A green run means only that the declared checks passed on the saved snapshot. It is evidence for a person to review, not a decision.", ""])
    return "\n".join(lines)


def export_run(root: Path, run: dict[str, object], records: list[dict[str, object]]) -> Path:
    target = Path(root) / run["run_id"]
    target.mkdir(parents=True, exist_ok=True)
    (target / "report.md").write_text(render_report(run), encoding="utf-8")
    with (target / "findings.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["kind", "name", "status", "affected_count", "evidence"], lineterminator="\n")
        writer.writeheader()
        for item in run["checks"]:
            if item["status"] != "PASS":
                writer.writerow({"kind": item["kind"], "name": item["name"], "status": item["status"], "affected_count": item["affected_count"], "evidence": json.dumps(item["evidence"], ensure_ascii=False)})
    portable = dict(run)
    portable.pop("records", None)
    (target / "run.json").write_text(json.dumps(portable, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (target / "normalized.ndjson").open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
    return target
