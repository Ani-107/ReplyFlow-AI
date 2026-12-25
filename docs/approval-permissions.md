# Permission matrix

| Action | Employee | Manager | Admin |
|---|---|---|---|
| Inspect and edit ordinary drafts | Assigned | Organization | Organization |
| Approve routine responses | Assigned with checks | With checks | With checks |
| Review a sensitive case | Escalate | Yes | Triage |
| Approve sensitive acknowledgment | No | With checks | No |
| Assign manager or resolve | No | Yes | Yes |
| Change review policy or membership | No | No | Yes |
| Publish guidance and configure follow-ups | No | Yes | Yes |

The original PostgreSQL safety policy reserves sensitive approval for MANAGER. ADMIN does not implicitly acquire that authority. A separate manager is required. Hosted data uses the verified provider account and active organization role. Employee access inherits assigned thread visibility. The mock reviewer combines local manager review and policy configuration for synthetic testing. Its cookie provides no production identity assurance.
