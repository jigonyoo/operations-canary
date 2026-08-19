from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from collect import CollectedRun


@dataclass(frozen=True)
class NormalizedRun:
    run_id: str
    source_type: str
    metadata: dict[str, str]
    records: list[dict[str, object]]
    schema: dict[str, object]


def load_mapping(path: Path) -> dict[str, object]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _convert(value: object, kind: str) -> object:
    if value is None or value == "":
        return None if kind == "nullable_string" else value
    if kind in {"string", "datetime", "nullable_string"}:
        return str(value)
    if kind == "float":
        return round(float(value), 2)
    if kind == "float_list":
        values = value if isinstance(value, list) else str(value).split("|")
        return [round(float(item), 2) for item in values]
    raise ValueError(f"unsupported type: {kind}")


def normalize_run(collected: CollectedRun, mapping: dict[str, object]) -> NormalizedRun:
    format_map = mapping["formats"][collected.source_type]["fields"]
    active_aliases: dict[str, str | None] = {}
    known_aliases: set[str] = set()
    for canonical, aliases in format_map.items():
        known_aliases.update(aliases)
        active_aliases[canonical] = next((alias for alias in aliases if alias in collected.fields), None)

    records: list[dict[str, object]] = []
    for raw in collected.rows:
        record: dict[str, object] = {}
        for canonical in mapping["canonical_order"]:
            alias = active_aliases[canonical]
            value = raw.get(alias) if alias else mapping.get("defaults", {}).get(canonical)
            if (value is None or value == "") and canonical in mapping.get("defaults", {}):
                value = mapping["defaults"][canonical]
            record[canonical] = _convert(value, mapping["types"][canonical])
        records.append(record)

    schema = {
        "source_type": collected.source_type,
        "raw_fields": collected.fields,
        "active_aliases": active_aliases,
        "extras": sorted(set(collected.fields) - known_aliases),
    }
    return NormalizedRun(collected.run_id, collected.source_type, collected.metadata, records, schema)

