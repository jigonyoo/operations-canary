PASS 5 / REVIEW 0 / FAIL 0 · compared with week02

Control: planted 0 kinds / caught 0 / missed 0 / false alarms 0

## Changed or failed first

No declared check failed and no run-to-run data change was recorded.

### Run-to-run diff

- New rows: 0
- Removed rows: 0
- Value-changed rows: 0 (0 field changes)
- Schema changes: 0

<details>
<summary>Unchanged checks</summary>

| Name | Expected | This run | Previous | Verdict | What to look at |
|---|---|---|---|---|---|
| Order total equals its line sum | 0 mismatched orders | 0 mismatched orders | — | PASS | Open the listed order IDs and compare total with line_amounts. |
| Required fields are not null | 0 rows with required nulls | 0 rows with required nulls | — | PASS | Check the listed rows and the upstream customer identifier mapping. |
| Row count stays inside its history band | 299–301 (median 300, MAD 0) | 300 | 300 | PASS | Compare the current count with accepted prior runs before accepting a partial feed. |
| Source schema has not changed | 0 schema changes | 0 schema changes | ["orderId", "customerCode", "createdAt", "updatedAt", "currency", "total", "lineAmounts", "status"] | PASS | Review added fields and alias changes before updating mapping.yaml. |
| Source response is fresh | ≤ 26 hours | 4 hours | 2026-07-08T08:00:00Z | PASS | Check source_updated_at and the capture schedule. |

</details>

## What this canary does not see / 이 감시가 보지 않는 것

- A source that disappears before a snapshot is saved.
- A value whose format is valid but whose business meaning is wrong.
- Fields not declared in mapping.yaml or checks.yaml.
- A snapshot that was already corrupted before replay.
- Live permissions, scheduler health, and network behavior.

A green run means only that the declared checks passed on the saved snapshot. It is evidence for a person to review, not a decision.
