# Search and evidence sufficiency

The query builder expands service and policy concepts with the existing category, secondary intent and service field. It keeps multiple intents. Metadata selection precedes ranking. In PostgreSQL use the English full-text parser, heading-weighted ts_rank_cd, GIN filtering and exact cosine distance. Fetch up to RAG_CANDIDATES (10) from each list. Add 1/(60 + one-based rank) for each appearance. Return RAG_TOP_K (5) passages of up to 2,200 characters each. The UI shows document codes for each list, fused scores and section excerpts. The local preview substitutes word overlap and local normalized concept vectors. No approximate index or fixed similarity threshold.

Evidence sufficiency depends on matching topic, active reviewed wording, no detected conflict and mandatory holds. High rank cannot authorize a claim. The regression suite exposed overly broad substring matches and a weak title signal. Word boundaries and weighted headings improved the local comparison. Non-English inputs, paraphrases beyond the concept list and longer corpora need independent testing.

[Supabase hybrid search](https://supabase.com/docs/guides/ai/hybrid-search) and [pgvector exact search](https://github.com/pgvector/pgvector) describe the underlying operations.
