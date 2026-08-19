# Operations Canary

## The problem

A delivered pipeline can keep finishing while its input quietly changes. A renamed
field, partial export, stale timestamp, or total that no longer reconciles can turn a
one-time handoff into repeated manual checking.

## What the canary does

1. **Collect** — replays a saved HTML table, CSV export, and JSON response through one adapter contract.
2. **Normalize** — maps the three sources to one declared table and writes UTF-8 NDJSON and CSV evidence.
3. **Check** — evaluates totals, required fields, a history-derived row band, schema, and freshness.
4. **Diff** — records new, removed, field-changed, and schema-changed evidence between runs.
5. **Alert** — creates Telegram and generic webhook payloads only for failed or changed runs; the demo sends nothing.
6. **Export** — leaves Markdown, CSV, JSON, and NDJSON that a client can open without this tool.

## Report example

The damaged fourth week reports 165 rows against a 299–301 history band, seven total
mismatches, three required-field nulls, a renamed customer field, one added field, and
a 40-hour-old source timestamp. The synthetic control reads: `planted 5 kinds / caught
5 / missed 0 / false alarms 0`. The first three weeks remain green and create no alert
file.

## What this canary does not see / 이 감시가 보지 않는 것

- A source that disappears before a snapshot is saved.
- A value whose format is valid but whose business meaning is wrong.
- Fields not declared in the mapping or checks.
- A snapshot that was already corrupted before replay.
- Live permissions, scheduler health, or network behavior.

## Monthly operation

A scheduled run acquires the next saved input, applies the same contract, compares it
with accepted history, and leaves a portable evidence folder. A person reviews failed
checks and declared changes before any mapping or acceptance decision is updated.
Green means only that these checks passed on that input; it is not a production promise.

