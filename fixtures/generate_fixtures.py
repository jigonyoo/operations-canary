from __future__ import annotations

import csv
import html
import io
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path


FAULTS = {"invariant", "not_null", "band", "schema_lock", "freshness"}
RUNS = ["week01", "week02", "week03", "week04"]


def _base_records() -> list[dict[str, object]]:
    records: list[dict[str, object]] = []
    for index in range(1, 301):
        first = round(15 + (index % 19) * 1.25, 2)
        second = round(8 + (index % 11) * 0.75, 2)
        records.append(
            {
                "order_id": f"ORD-{index:04d}",
                "customer_code": f"CUS-{((index - 1) % 80) + 1:03d}",
                "created_at": f"2026-06-{((index - 1) % 28) + 1:02d}T09:00:00Z",
                "updated_at": f"2026-06-{((index - 1) % 28) + 1:02d}T10:00:00Z",
                "currency": "USD",
                "total": round(first + second, 2),
                "line_amounts": [first, second],
                "status": "confirmed",
            }
        )
    return records


def _metadata(run_index: int, stale: bool) -> dict[str, str]:
    observed = datetime(2026, 7, 1, 12, tzinfo=timezone.utc) + timedelta(days=7 * run_index)
    source_age = timedelta(hours=40 if stale else 4)
    return {
        "run_id": RUNS[run_index],
        "observed_at": observed.isoformat().replace("+00:00", "Z"),
        "source_updated_at": (observed - source_age).isoformat().replace("+00:00", "Z"),
    }


def build_week(run_index: int, omissions: set[str] | None = None) -> tuple[dict[str, str], list[dict[str, object]]]:
    omissions = omissions or set()
    records = _base_records()
    if run_index == 3:
        if "band" not in omissions:
            records = records[:165]
        if "invariant" not in omissions:
            for row in records[:7]:
                row["total"] = round(float(row["total"]) + 1.0, 2)
        if "not_null" not in omissions:
            for row in records[7:10]:
                row["customer_code"] = None
        if "schema_lock" not in omissions:
            for row in records:
                row["customer_ref"] = row.pop("customer_code")
                row["promo_code"] = "NONE"
    metadata = _metadata(run_index, run_index == 3 and "freshness" not in omissions)
    return metadata, records


def _format_fields(records: list[dict[str, object]], source_type: str) -> tuple[list[str], dict[str, str]]:
    json_names = {
        "order_id": "orderId", "customer_code": "customerCode", "customer_ref": "customerRef",
        "created_at": "createdAt", "updated_at": "updatedAt", "currency": "currency",
        "total": "total", "line_amounts": "lineAmounts", "status": "status", "promo_code": "promoCode",
    }
    csv_names = {
        "order_id": "Order ID", "customer_code": "Customer Code", "customer_ref": "Customer Ref",
        "created_at": "Created At", "updated_at": "Updated At", "currency": "Currency",
        "total": "Total", "line_amounts": "Line Amounts", "status": "Status", "promo_code": "Promo Code",
    }
    fields = list(records[0])
    names = {name: name for name in fields}
    if source_type == "json":
        names = {name: json_names[name] for name in fields}
    elif source_type == "csv":
        names = {name: csv_names[name] for name in fields}
    return fields, names


def _source_rows(records: list[dict[str, object]], source_type: str) -> tuple[list[str], list[dict[str, object]]]:
    fields, names = _format_fields(records, source_type)
    output: list[dict[str, object]] = []
    for record in records:
        row: dict[str, object] = {}
        for field in fields:
            value = record[field]
            if field == "line_amounts" and source_type in {"html", "csv"}:
                value = "|".join(f"{item:.2f}" for item in value)
            row[names[field]] = value
        output.append(row)
    return [names[field] for field in fields], output


def _write_json(path: Path, metadata: dict[str, str], records: list[dict[str, object]]) -> None:
    fields, rows = _source_rows(records, "json")
    path.write_text(json.dumps({"metadata": metadata, "fields": fields, "records": rows}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _write_csv(path: Path, metadata: dict[str, str], records: list[dict[str, object]]) -> None:
    fields, rows = _source_rows(records, "csv")
    buffer = io.StringIO()
    for key, value in metadata.items():
        buffer.write(f"# {key}={value}\n")
    writer = csv.DictWriter(buffer, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    path.write_text(buffer.getvalue(), encoding="utf-8")


def _write_html(path: Path, metadata: dict[str, str], records: list[dict[str, object]]) -> None:
    fields, rows = _source_rows(records, "html")
    meta = "".join(f'<meta name="canary-{html.escape(key)}" content="{html.escape(value)}">' for key, value in metadata.items())
    head = "".join(f"<th>{html.escape(field)}</th>" for field in fields)
    body = []
    for row in rows:
        body.append("<tr>" + "".join(f"<td>{html.escape('' if row[field] is None else str(row[field]))}</td>" for field in fields) + "</tr>")
    doc = f"<!doctype html><html><head><meta charset=\"utf-8\">{meta}<title>Fictional orders</title></head><body><table><thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table></body></html>\n"
    path.write_text(doc, encoding="utf-8")


def generate_fixtures(root: Path, omissions: set[str] | None = None) -> Path:
    root = Path(root)
    snapshots = root / "fixtures" / "snapshots"
    snapshots.mkdir(parents=True, exist_ok=True)
    for index, run_id in enumerate(RUNS):
        metadata, records = build_week(index, omissions)
        _write_html(snapshots / f"{run_id}.html", metadata, records)
        _write_csv(snapshots / f"{run_id}.csv", metadata, records)
        _write_json(snapshots / f"{run_id}.json", metadata, records)
    truth = {
        "synthetic_only": True,
        "week04": {
            "planted_kinds": sorted(FAULTS - (omissions or set())),
            "expected_counts": {"invariant_rows": 7 if "invariant" not in (omissions or set()) else 0, "not_null_rows": 3 if "not_null" not in (omissions or set()) else 0},
        },
    }
    (root / "fixtures" / "planted_controls.json").write_text(json.dumps(truth, indent=2) + "\n", encoding="utf-8")
    return snapshots


if __name__ == "__main__":
    generate_fixtures(Path(__file__).resolve().parents[1])

