# Approval state and integrity

```mermaid
stateDiagram-v2
 [*] --> RECEIVED
 RECEIVED --> ANALYZING
 ANALYZING --> DRAFT_GENERATED
 DRAFT_GENERATED --> VALIDATION_PENDING
 VALIDATION_PENDING --> VALIDATION_FAILED
 VALIDATION_PENDING --> AWAITING_EMPLOYEE_REVIEW
 VALIDATION_PENDING --> AWAITING_MANAGER_REVIEW
 VALIDATION_FAILED --> EDIT_REQUESTED
 AWAITING_EMPLOYEE_REVIEW --> AWAITING_MANAGER_REVIEW
 AWAITING_MANAGER_REVIEW --> EDIT_REQUESTED
 EDIT_REQUESTED --> VALIDATION_PENDING
 AWAITING_EMPLOYEE_REVIEW --> APPROVED
 AWAITING_MANAGER_REVIEW --> APPROVED
 AWAITING_EMPLOYEE_REVIEW --> REJECTED
 AWAITING_MANAGER_REVIEW --> REJECTED
 REJECTED --> AWAITING_EMPLOYEE_REVIEW
 APPROVED --> READY_TO_SEND
 APPROVED --> APPROVAL_INVALIDATED
 READY_TO_SEND --> APPROVAL_INVALIDATED
 APPROVAL_INVALIDATED --> VALIDATION_PENDING
 AWAITING_EMPLOYEE_REVIEW --> CLOSED
```

The diagram shows the review path. AI processing and validation stages are recorded inside the transition trace. They are transient. The current queue shows the final review disposition. Analysis without a generated draft preserves existing wording. Staff reminders, notes and assignments are orthogonal to review. Close and reopen use existing thread actions. Reopening cannot lift a permanent safety hold.

The server locks the thread, verifies its revision and checks exact saved wording, actor, current knowledge, role and policy. Approve on a manager hold selects a fixed acknowledgment. It cannot approve the original sensitive content. The ready API transition requires the original approver and a fresh bound decision. It is inert. SENT and SEND_FAILED are absent.

Save, restore or inbound reply revoke an existing decision. Expiration and policy changes are evaluated lazily at review or use. The queue shows invalidation, readiness and scheduling fail closed, and the reviewer records the explicit invalidate action to reopen. The historical snapshot may still display Approved before that action. Preexisting synthetic approvals lack a new decision and cannot transition to ready.

Example: open M0001, inspect requirements, complete the checklist, save any wording changes, then check the saved revision and approve. If the version changed, refresh and compare. Approval sends nothing.
