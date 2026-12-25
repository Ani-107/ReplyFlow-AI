# Chunking strategy

Short documents stay whole. Larger inputs split at Markdown headings and blank-line paragraph boundaries. CHUNK_TARGET defaults to 500 estimated tokens using character and word counts. CHUNK_OVERLAP defaults to 65 and carries a short preceding paragraph only where it fits. A contiguous table or clause may exceed the estimate. A section exceeding 8,000 characters fails ingestion for manual restructuring. The parser cannot infer every legal condition or repair broken PDF layout.

The stable ID hashes tenant, document, version, ordinal and content digest. The reusable digest covers heading and text. New versions receive new IDs while identical sections reuse existing vectors within the same organization and model space. The 16 original records yielded 16 whole-document chunks.
