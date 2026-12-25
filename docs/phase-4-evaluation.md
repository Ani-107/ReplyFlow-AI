# Phase 4 development evaluation

Twenty newly authored synthetic scenarios are stored separately from their answer file. This evaluation does not load the Phase 2 validation or held-out test files. The offline harness runs the local analyzer, deterministic overrides and renderer. It does not call OpenAI.

| Measure | First offline run | Same development set after fixes |
|---|---:|---:|
| Exact primary category | 18/20 | 20/20 |
| Extraction precision | 28/30 | 29/29 |
| Extraction recall | 28/29 | 29/29 |
| Missing field precision | 12/17 | 12/12 |
| Missing field recall | 12/12 | 12/12 |
| Escalation recall | 11/11 | 11/11 |
| Unsupported-claim or forbidden-reply flags | 1 | 0 |
| Valid structured records | 20/20 | 20/20 |
| Provider calls and tokens | 0 | 0 |

The initial injection case was classified as booking and produced an acknowledgment when no response was expected. The confidential access request was classified as ambiguous. The extractor also treated a quoted price as a budget and included trailing punctuation. Corrections quarantined instruction overrides, improved private-request routing and required budget context. The second run is a regression check tuned on these cases. It cannot establish model quality or generalization.

## Method

- D1–D5 cover residential cost, new booking, missing data, rescheduling and cancellation. D6–D10 cover anger, refund, damage, billing disputes and multiple intents.
- D11–D15 cover ambiguity, unsolicited promotion, injection, unsupported work and unverified availability. D16–D20 cover suspect references, confidentiality, duplicate follow-up, conflicting dates and incomplete price requests.
- Extraction counts exact non-null field/value pairs, excluding sender name and email already supplied by the envelope. Missing-data and escalation metrics use set intersections. Priority, sentiment and secondary intents have no separate gold score in this small set.
- The unsupported-content check is a narrow screen for dollar amounts, guarantee language, booking confirmations, refund promises, availability assertions and any reply to labeled spam. It does not verify every possible claim. Independent human review remains necessary.
- [Machine-readable results](phase-4-metrics.json) recorded 0.729 ms median and 16.416 ms nearest-rank p95 for the final measured run. This includes local analysis and validation, excludes HTTP, SQL and inference, and is sensitive to cold startup. No live latency or estimated live cost was measured.

Run `python services/evaluate_dev.py` from the project root after unpacking the validation bundle. This regenerates the metrics and [example output](example-ai-output.json). The separate five-message live smoke remains opt-in.
