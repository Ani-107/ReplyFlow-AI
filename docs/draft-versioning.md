# Draft history

Each review action receives the next thread revision in a single transaction. The workflow record contains the original and current text, actor, author type, timestamp, action summary, reviewer note, feedback, model and prompt identifiers where available, validation and cited versions. Earlier Phase 4 AI records remain separately accessible.

Use Compare changes for side-by-side text and word-position highlights. Restore copies the selected saved body as a new revision. It never replaces an old entry. Recheck current evidence after restoration. The comparison is a simple word-position comparison, so inserted words can highlight following text too. A submitted approval binds the source revision, normalized saved body hash, actor, role, policy, received timestamp, knowledge fingerprint, checks and expiration.
