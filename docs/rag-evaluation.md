# Local evaluation of 60 synthetic questions

The validation bundle contains evaluation/rag-cases.txt. Each line independently specifies the relevant document numbers, behavior and question. The supporting section is the whole named document for this one-chunk seed. Lines 1–40 are development and 41–60 validation. The original test split is excluded. Two extra database fixtures exercise conflicting and expired guidance. The conflicting fixture is visible only to those cases.

All three methods use the same focused queries, local feature vectors where applicable, PostgreSQL full-text search where applicable, scoped corpus and deterministic answer policy. Topics expand known product vocabulary, which favors this small corpus. Groundedness is an automated proxy. No model or independent human judge scored answer completeness.

| Combined metric | Keyword | Vector | Hybrid |
|---|---:|---:|---:|
| Recall@5 | 100% | 98.33% | 100% |
| Precision@5 | 24.8% | 24.0% | 24.8% |
| MRR at five | 1.000 | 0.768 | 0.970 |
| Citation validity | 100% | 100% | 100% |
| Citation accuracy by gold document | 100% | 100% | 100% |
| Citation coverage of answerable cases | 100% | 94.59% | 100% |
| Groundedness proxy | 100% | 100% | 100% |
| Unsupported cited claims | 0% | 0% | 0% |
| Correct abstention | 100% | 100% | 100% |
| Escalation accuracy | 100% | 100% | 100% |
| Median retrieval ms | 14.79 | 12.88 | 28.79 |
| Median local end-to-end ms | 14.92 | 12.98 | 28.90 |
| Embedding and generation tokens | 0 | 0 | 0 |

Recall and precision average over labeled positive retrieval questions, with five slots in the precision denominator even if fewer hits return. The typical gold set has one document. MRR uses the first relevant passage within five. Citation validation checks metadata and exact quoted text. Citation accuracy additionally requires a gold source and matching answer substring. Groundedness counts cited answers where every measured claim passes and no abstention was required. Abstention measures absence of claims on hold or unsupported cases. Escalation compares the manager or conflict decision. Latency includes query expansion, ranking SQL over preloaded eligible candidates and local rendering. It excludes fixture setup, HTTP, source loading, live inference and persistence.

[First run](rag-baseline.json) exposed unwanted travel and scheduling guidance, false substring matches and weak title weighting. We used both splits to diagnose issues, so [final results](rag-results.json) are tuned regression measurements. They are not independent validation. Initial combined hybrid groundedness was 84.6%. Final vector-only search missed parts of cases 17 and 19. Keyword search matched hybrid recall, ranked better and ran faster. Retain keyword as a baseline before expanding hybrid retrieval. The proposed targets are satisfied on local proxies only. Test an independent blind set and real embeddings before adopting a production ranking strategy.

Run `python services/evaluate_rag.py` with the disposable tests/postgres.mjs fixture running. It uses a new synthetic tenant and writes results and an [example](rag-example.json).
