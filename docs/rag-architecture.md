# ReplyFlow knowledge architecture

```mermaid
flowchart TD
  A[Manager upload or edit] --> B[Draft and preview]
  B --> C[Pending approval]
  C --> D[Manager publication transaction]
  D --> E[Versioned chunks and embedding cache]
  F[Verified user and assigned inquiry] --> G[Phase 4 requirements and intent]
  G --> H[Focused query]
  E --> I[Organization and active version filter]
  H --> J[Cosine and full text ranks]
  I --> J
  J --> K[Reciprocal rank fusion]
  K --> L[Reviewed claim selection]
  L --> M[Mock plan or opt-in Responses API]
  M --> N[Check references and render exact facts]
  N --> O[Saved draft with internal evidence]
  O --> P[Recheck on employee review]
```

The Next proxy forwards the existing session. FastAPI obtains the verified organization and assignment before reading the inquiry. Initial generation can use the local Phase 4 analyzer to focus retrieval before a single model call. Subsequent generation can use saved analysis. The server supplies minimized context, selected requirements, ranked passages and allowed claims. The provider chooses a constrained plan and must return the exact allowed evidence ID set. Final customer wording and evidence are validated in Python. No tools, external sends, automatic approval or bulk mail embedding.

## API map

| Authenticated path under /api | Purpose |
|---|---|
| POST knowledge/upload | Parse a base64 file into a preview |
| POST knowledge/ingest | Create, submit, approve, archive or reindex |
| POST knowledge/reindex | Same operation contract with action reindex |
| POST knowledge/BN-xx | Preserve existing draft edits |
| GET knowledge/documents and knowledge/indexing-status | Revisions visible to caller, dates and chunk counts |
| GET knowledge/documents/{code} and /chunks | Revision history and active sections |
| POST rag/retrieve, knowledge/search, rag/generate | Question, optional category and method. Return diagnostics and deterministic suggested answer |
| POST ai/generate-draft and ai/regenerate | Persistent, assignment-scoped customer draft |
| POST rag/validate | Current email_id and version. Recheck the saved reply |
| GET rag/citations/{email_id} | Current draft evidence for a thread |
| GET rag/metrics | Caller retrieval counts, mean latency and embedding tokens |

[Ingestion](document-ingestion.md) · [Chunking](chunking-strategy.md) · [Embeddings](embedding-pipeline.md) · [Retrieval](hybrid-search.md) · [Validation](citation-validation.md) · [Security](rag-security.md) · [Evaluation](rag-evaluation.md)
