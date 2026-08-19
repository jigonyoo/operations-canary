PASS 0 / REVIEW 0 / FAIL 5 · compared with week03

Control: planted 5 kinds / caught 5 / missed 0 / false alarms 0

## Changed or failed first

| Name | Expected | This run | Previous | Verdict | What to look at |
|---|---|---|---|---|---|
| Order total equals its line sum | 0 mismatched orders | 7 mismatched orders | — | FAIL | Open the listed order IDs and compare total with line_amounts. |
| Required fields are not null | 0 rows with required nulls | 3 rows with required nulls | — | FAIL | Check the listed rows and the upstream customer identifier mapping. |
| Row count stays inside its history band | 299–301 (median 300, MAD 0) | 165 | 300 | FAIL | Compare the current count with accepted prior runs before accepting a partial feed. |
| Source schema has not changed | 0 schema changes | 2 schema changes | ["orderId", "customerCode", "createdAt", "updatedAt", "currency", "total", "lineAmounts", "status"] | FAIL | Review added fields and alias changes before updating mapping.yaml. |
| Source response is fresh | ≤ 26 hours | 40 hours | 2026-07-15T08:00:00Z | FAIL | Check source_updated_at and the capture schedule. |

### Run-to-run diff

- New rows: 0
- Removed rows: 135
- Value-changed rows: 10 (10 field changes)
- Schema changes: 2
- `ORD-0001` · `total`: `25.0` → `26.0`
- `ORD-0002` · `total`: `27.0` → `28.0`
- `ORD-0003` · `total`: `29.0` → `30.0`
- `ORD-0004` · `total`: `31.0` → `32.0`
- `ORD-0005` · `total`: `33.0` → `34.0`
- `ORD-0006` · `total`: `35.0` → `36.0`
- `ORD-0007` · `total`: `37.0` → `38.0`
- `ORD-0008` · `customer_id`: `CUS-008` → `—`
- `ORD-0009` · `customer_id`: `CUS-009` → `—`
- `ORD-0010` · `customer_id`: `CUS-010` → `—`
- schema renamed · `customerCode` → `customerRef`
- schema added · `` → `promoCode`

<details>
<summary>Unchanged checks</summary>

| Name | Expected | This run | Previous | Verdict | What to look at |
|---|---|---|---|---|---|

</details>

## What this canary does not see / 이 감시가 보지 않는 것

- A source that disappears before a snapshot is saved.
- A value whose format is valid but whose business meaning is wrong.
- Fields not declared in mapping.yaml or checks.yaml.
- A snapshot that was already corrupted before replay.
- Live permissions, scheduler health, and network behavior.

A green run means only that the declared checks passed on the saved snapshot. It is evidence for a person to review, not a decision.
