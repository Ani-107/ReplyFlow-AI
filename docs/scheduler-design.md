# Durable simulated scheduler

```mermaid
stateDiagram-v2
 [*] --> Upcoming
 Upcoming --> Due
 Due --> Overdue
 Due --> AwaitingApproval
 Overdue --> AwaitingApproval
 Due --> Failed
 Failed --> AwaitingApproval
 AwaitingApproval --> Approved
 Approved --> AwaitingApproval: Edit or expiry
 Approved --> Completed: Explicit simulated delivery
 Completed --> Upcoming: Another attempt allowed
 Upcoming --> Snoozed
 Snoozed --> Due
 AwaitingApproval --> Cancelled
 Approved --> Cancelled: Reply
 Upcoming --> Suppressed
```

Each session stores a virtual UTC instant and mutable revision. UTC elapsed durations are compared with local business rules via ZoneInfo. The next open minute is found on the UTC timeline, avoiding nonexistent local timestamps at daylight-saving changes. Stored snoozes and reschedules cannot override the interval. Delivery rechecks the window even for a previously approved job.

An explicit Process jobs tick claims the organization transaction using a PostgreSQL advisory lock or SQLite BEGIN IMMEDIATE. It checks the session revision, locks relevant authorized threads in order, reconciles policy and customer state and generates only due drafts. Execution summaries, durable snapshot and job projections commit together. There is no external network action during a claim. A competing stale revision gets 409. Existing drafts are skipped. A failed transaction rolls back. Recoverable generation errors record Failed and allow up to three total attempts on subsequent ticks. Unknown delivery status suppresses retries. The simulator has no unattended wall-clock daemon. Production worker leases and multi-host load testing remain pending.

A delivery requires the original approval binding and unchanged draft, role policy, outgoing ID, customer state, knowledge fingerprint and attempt. It writes only a mock receipt. An atomic unique attempt key and the locked state prevent replay. Reset archives the old session and rotates its key.
