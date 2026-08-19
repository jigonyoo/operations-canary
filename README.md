# operations-canary

Scheduled, offline evidence for a data operation that may drift after delivery.

The demo replays four committed weeks of a fictional order feed. It collects three
saved representations, normalizes them to one table, runs declared checks, records
changes, writes alert payloads without sending them, and exports files a client can
open without this codebase.

> This badge has not run in a public repository yet. It becomes evidence only after
> the repository is published and the scheduled workflow completes.

![canary workflow](https://github.com/jigonyoo/operations-canary/actions/workflows/canary.yml/badge.svg)

## Run it

```bash
python3 run_checks.py --generate-fixtures
python3 -m unittest discover -s tests -v
```

Python's standard library is sufficient. The run does not call a network, send an
alert, persist credentials, or touch a real site.

## The six-stage path

1. `collect/` reads committed HTML, CSV, and JSON snapshots through
   `fetch(run_id) -> bytes` replay adapters.
2. `normalize/` applies `mapping.yaml` and writes UTF-8 NDJSON plus CSV.
3. `checks.yaml` and `run_checks.py` evaluate invariants, nulls, a median+MAD row
   band, schema lock, and freshness.
4. `diff/` records row, field, and schema changes in append-only run documents.
5. `alert/` creates Telegram and generic webhook payloads only when a run fails or
   changes. It never transmits them.
6. `export/` writes plain Markdown, CSV, JSON, and NDJSON evidence.

## Where a live adapter would go

Replace `collect.adapters.ReplayAdapter` with an adapter whose same
`fetch(run_id) -> bytes` method calls requests or Selenium. That is the only slot
where a live acquisition mechanism belongs; it is intentionally absent here.

## Synthetic boundary

All orders, customers, timestamps, snapshots, and breakages are invented. The
fixture generator creates three clean weeks and one damaged week. No third-party
system is named or contacted.

## What this canary does not see

- A source that disappears before a snapshot is saved.
- A value whose format is valid but whose business meaning is wrong.
- Fields not declared in the mapping or checks.
- A snapshot that was already corrupted before replay.
- Credentials, permissions, scheduler health, or live network behavior.

Green means only that these declared checks passed on these saved inputs. It is not
an availability, performance, ranking, or production-quality promise.

