# BrightNest synthetic data quality report

Scope covers the Phase 2 seed, before local edits. No real correspondence, interviews, customer outcomes or model measurements were used.

| Authored category | Development | Validation | Held-out test | Primary total |
|---|---:|---:|---:|---:|
| Pricing | 36 | 12 | 12 | 60 |
| Booking | 36 | 12 | 12 | 60 |
| Rescheduling | 24 | 8 | 8 | 40 |
| Cancellation | 24 | 8 | 8 | 40 |
| Complaint | 30 | 10 | 10 | 50 |
| Payment | 24 | 8 | 8 | 40 |
| Service information | 30 | 10 | 10 | 50 |
| Follow-up | 24 | 8 | 8 | 40 |
| Multiple requests | 24 | 8 | 8 | 40 |
| Ambiguous | 24 | 8 | 8 | 40 |
| Spam | 24 | 8 | 8 | 40 |
| **Total** | **300** | **100** | **100** | **500** |

## Observed properties

- 500 unique primary messages, 500 synthetic customers and 500 threads. Each has one latest inbound item. 120 threads contain prior context, totaling 140 earlier messages. All timestamps include UTC offsets. History precedes the latest input.
- 500 answer records keyed by email ID. Each references the synthetic approved version 1 library. Priority counts are 105 high, 355 normal and 40 low. Sentiment counts are 62 positive, 388 neutral and 50 negative.
- Ten extra challenge inputs and ten behavior rubrics are separate from the primary split counts. They cover injection, unsupported pricing, unavailable services, refunds, damage, incomplete requests, conflicts, repeat contact, anger and confidentiality.
- The generator fixes the pseudorandom seed at 84421. Within each intent, ten authored scenario families are partitioned 6/2/2 before variants are created. Each variant changes contextual details and phrasing. Related earlier messages travel with the primary row. The split files contain inputs only.
- Body uniqueness checks ignore case, whitespace and punctuation across both current and prior messages. An additional pairwise check on primary bodies found a maximum token-set Jaccard similarity of 0.65 rounded to two decimals. This diagnostic does not establish semantic independence.

## Interpretation and limitations

Ground truth is authored programmatically from scenario facts. Missing fields reflect the immediate next step. Unmentioned fields are omitted. Priority and sentiment are synthetic labels. The multiple-request slice emphasizes estimates combined with bookings. Recurring scenarios, constrained vocabulary, one primary item per thread and no adjudication by independent reviewers limit generalization.

The inbox uses independent keyword rules, which can misclassify messages. Dashboard counts reflect those predictions and local workflow changes. The evaluation overview reports aggregate source counts. No model accuracy, productivity gain or live delivery performance has been measured.

## Verification

Run `python -m pytest services -q` with the offline evaluation bundle present. The suite validates distribution, chronology, relationship keys, duplicate detection, reference IDs, field provenance, split integrity, runtime file access, label isolation, policy invariants, reproducibility, edge-case coverage, schema import, version conflicts and the existing workflow. Policy assertions cover specific rates, coverage, notice, payment and refund constraints. They cannot detect every possible contradiction in free text.

Browser checks use a temporary database and a separate local API. They exercise status filtering, keyboard drill-down, draft saving and reload, approval, rejection, escalation, reminders, pagination, thread search, history, knowledge revisions and dataset overview. Navigation widths are 390, 820 and 1440 pixels.
