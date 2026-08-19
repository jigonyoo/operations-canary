from __future__ import annotations

import argparse
import json
import shutil
import statistics
from datetime import datetime
from pathlib import Path

from alert import write_alert_file
from collect import collect_run
from diff import compare_runs, schema_changes
from export import export_run
from fixtures.generate_fixtures import FAULTS, RUNS, generate_fixtures
from normalize import load_mapping, normalize_run


ROOT = Path(__file__).resolve().parent
SOURCE_TYPES = ("html", "csv", "json")


def load_checks(path: Path) -> list[dict[str, object]]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _band(counts: list[int]) -> tuple[float, float, float, float]:
    median = float(statistics.median(counts))
    mad = float(statistics.median(abs(item - median) for item in counts))
    radius = max(1.0, 3.0 * mad)
    return median - radius, median + radius, median, mad


def evaluate_checks(
    records: list[dict[str, object]],
    metadata: dict[str, str],
    schema: dict[str, object],
    history: list[dict[str, object]],
    definitions: list[dict[str, object]],
) -> list[dict[str, object]]:
    results: list[dict[str, object]] = []
    previous = history[-1] if history else None
    for definition in definitions:
        kind = definition["kind"]
        evidence: list[object] = []
        affected = 0
        previous_value: object = None
        if kind == "invariant":
            evidence = [row["order_id"] for row in records if abs(sum(row["line_amounts"]) - float(row["total"])) > 0.001]
            affected = len(evidence)
            expected, current = "0 mismatched orders", f"{affected} mismatched orders"
        elif kind == "not_null":
            for row in records:
                missing = [field for field in definition["fields"] if row.get(field) in {None, ""}]
                if missing:
                    evidence.append({"order_id": row["order_id"], "fields": missing})
            affected = len(evidence)
            expected, current = "0 rows with required nulls", f"{affected} rows with required nulls"
        elif kind == "band":
            counts = [int(item["row_count"]) for item in history[-int(definition["window"]):] if item["status_counts"]["FAIL"] == 0]
            current_count = len(records)
            if not counts:
                expected, current = "baseline building", current_count
            else:
                low, high, median, mad = _band(counts)
                expected, current = f"{low:.0f}–{high:.0f} (median {median:.0f}, MAD {mad:.0f})", current_count
                if not low <= current_count <= high:
                    evidence = [{"row_count": current_count, "low": low, "high": high}]
            affected = len(evidence)
            previous_value = counts[-1] if counts else None
        elif kind == "schema_lock":
            changes = schema_changes(previous["schema"] if previous else None, schema)
            evidence = changes
            affected = len(changes)
            expected, current = "0 schema changes", f"{affected} schema changes"
            previous_value = previous["schema"]["raw_fields"] if previous else None
        elif kind == "freshness":
            age = (_parse_time(metadata["observed_at"]) - _parse_time(metadata["source_updated_at"])).total_seconds() / 3600
            max_age = float(definition["max_age_hours"])
            expected, current = f"≤ {max_age:g} hours", f"{age:g} hours"
            if age > max_age:
                evidence = [{"source_updated_at": metadata["source_updated_at"], "observed_at": metadata["observed_at"], "age_hours": age}]
            affected = len(evidence)
            previous_value = previous["metadata"]["source_updated_at"] if previous else None
        else:
            raise ValueError(f"unsupported check kind: {kind}")
        results.append(
            {
                "name": definition["name"], "kind": kind, "expected": expected, "current": current,
                "previous": previous_value, "status": "FAIL" if evidence else "PASS",
                "what_to_review": definition["what_to_review"], "affected_count": affected, "evidence": evidence,
            }
        )
    return results


def _status_counts(checks: list[dict[str, object]]) -> dict[str, int]:
    return {status: sum(item["status"] == status for item in checks) for status in ("PASS", "REVIEW", "FAIL")}


def _control_score(run_id: str, checks: list[dict[str, object]], omissions: set[str] | None) -> dict[str, int]:
    planted = len(FAULTS - (omissions or set())) if run_id == "week04" else 0
    caught = sum(item["status"] == "FAIL" for item in checks)
    return {"planted": planted, "caught": caught, "missed": max(0, planted - caught), "false_alarms": caught if planted == 0 else max(0, caught - planted)}


def _portable_history(run: dict[str, object]) -> dict[str, object]:
    return run


def run_pipeline(root: Path = ROOT, generate: bool = False, omissions: set[str] | None = None, clean: bool = False) -> list[dict[str, object]]:
    root = Path(root)
    if generate:
        generate_fixtures(root, omissions)
    if clean:
        for name in ("history", "exports", "alerts"):
            target = root / name
            if target.exists():
                shutil.rmtree(target)
    mapping = load_mapping(root / "mapping.yaml")
    definitions = load_checks(root / "checks.yaml")
    history: list[dict[str, object]] = []
    previous_records: list[dict[str, object]] | None = None
    previous_schema: dict[str, object] | None = None
    history_root = root / "history"
    history_root.mkdir(parents=True, exist_ok=True)
    for run_id in RUNS:
        normalized = []
        for source_type in SOURCE_TYPES:
            collected = collect_run(root / "fixtures" / "snapshots", run_id, source_type)
            normalized.append(normalize_run(collected, mapping))
        if not (normalized[0].records == normalized[1].records == normalized[2].records):
            raise AssertionError(f"source normalization mismatch: {run_id}")
        primary = normalized[2]
        checks = evaluate_checks(primary.records, primary.metadata, primary.schema, history, definitions)
        changes = compare_runs(previous_records, primary.records, previous_schema, primary.schema)
        run = {
            "run_id": run_id,
            "comparison_run": history[-1]["run_id"] if history else None,
            "metadata": primary.metadata,
            "row_count": len(primary.records),
            "source_equivalence": True,
            "schema": primary.schema,
            "checks": checks,
            "status_counts": _status_counts(checks),
            "diff": changes,
            "control": _control_score(run_id, checks, omissions),
            "records": primary.records,
        }
        history.append(run)
        (history_root / f"{run_id}.json").write_text(json.dumps(_portable_history(run), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        export_run(root / "exports", run, primary.records)
        write_alert_file(root / "alerts", run_id, checks, changes)
        previous_records, previous_schema = primary.records, primary.schema
    viewer = [{key: value for key, value in run.items() if key not in {"records", "schema"}} for run in history]
    (root / "viewer-data.js").write_text("window.CANARY_DATA = " + json.dumps(viewer, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    return history


def main() -> int:
    parser = argparse.ArgumentParser(description="Replay synthetic operations canary snapshots.")
    parser.add_argument("--generate-fixtures", action="store_true")
    parser.add_argument("--clean", action="store_true")
    parser.add_argument("--omit-fault", action="append", choices=sorted(FAULTS), default=[])
    args = parser.parse_args()
    history = run_pipeline(ROOT, generate=args.generate_fixtures, omissions=set(args.omit_fault), clean=args.clean)
    final = history[-1]
    print("OPERATIONS CANARY")
    print(f"runs: {len(history)} · sources: HTML/CSV/JSON · network: 0")
    print(f"week04: planted {final['control']['planted']} kinds / caught {final['control']['caught']} / missed {final['control']['missed']} / false alarms {final['control']['false_alarms']}")
    print(f"diff: new {final['diff']['counts']['new']} · removed {final['diff']['counts']['removed']} · changed rows {final['diff']['counts']['changed_rows']} · schema {final['diff']['counts']['schema']}")
    print("alerts: file only · sent 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

