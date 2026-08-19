from __future__ import annotations


def schema_changes(previous: dict[str, object] | None, current: dict[str, object]) -> list[dict[str, str]]:
    if previous is None:
        return []
    changes: list[dict[str, str]] = []
    prev_aliases = previous.get("active_aliases", {})
    curr_aliases = current.get("active_aliases", {})
    for canonical in sorted(set(prev_aliases) | set(curr_aliases)):
        before, after = prev_aliases.get(canonical), curr_aliases.get(canonical)
        if before != after:
            if before and after:
                changes.append({"kind": "renamed", "field": canonical, "before": str(before), "after": str(after)})
            elif before:
                changes.append({"kind": "deleted", "field": canonical, "before": str(before), "after": ""})
            else:
                changes.append({"kind": "added", "field": canonical, "before": "", "after": str(after)})
    previous_extras = set(previous.get("extras", []))
    current_extras = set(current.get("extras", []))
    for name in sorted(current_extras - previous_extras):
        changes.append({"kind": "added", "field": name, "before": "", "after": name})
    for name in sorted(previous_extras - current_extras):
        changes.append({"kind": "deleted", "field": name, "before": name, "after": ""})
    return changes


def compare_runs(
    previous_records: list[dict[str, object]] | None,
    current_records: list[dict[str, object]],
    previous_schema: dict[str, object] | None,
    current_schema: dict[str, object],
) -> dict[str, object]:
    if previous_records is None:
        return {"new": [], "removed": [], "changed": [], "schema": [], "counts": {"new": 0, "removed": 0, "changed_rows": 0, "changed_fields": 0, "schema": 0}}
    previous = {str(row["order_id"]): row for row in previous_records}
    current = {str(row["order_id"]): row for row in current_records}
    new_ids = sorted(set(current) - set(previous))
    removed_ids = sorted(set(previous) - set(current))
    changed: list[dict[str, object]] = []
    changed_rows: set[str] = set()
    for order_id in sorted(set(previous) & set(current)):
        for field in current[order_id]:
            if previous[order_id].get(field) != current[order_id].get(field):
                changed.append({"order_id": order_id, "field": field, "before": previous[order_id].get(field), "after": current[order_id].get(field)})
                changed_rows.add(order_id)
    schemas = schema_changes(previous_schema, current_schema)
    return {
        "new": new_ids,
        "removed": removed_ids,
        "changed": changed,
        "schema": schemas,
        "counts": {
            "new": len(new_ids),
            "removed": len(removed_ids),
            "changed_rows": len(changed_rows),
            "changed_fields": len(changed),
            "schema": len(schemas),
        },
    }

