# Audit trail

PostgreSQL workflow_events and the matching SQLite ledger are append-only at the application boundary. Organization, thread and revision form a unique key. Each event carries a UUID, actor, role, timestamp, action, transition trace, assessment and decision context. Snapshot, feedback and approval changes commit in the same transaction. Database runtime grants forbid changing or deleting these events. Existing audit_logs preserve administrative activity and AI request metadata. The separate review policy ledger records version and actor.

The queue exposes a metadata-only activity feed. Internal notes, content and review feedback remain in the protected detail store. They are sensitive records, not telemetry. The simulation uses separate mock event and execution logs. Production retention, independent tamper detection and external audit export require additional design.
