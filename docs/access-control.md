# Role and visibility matrix

| Operation | Employee | Manager | Admin |
|---|---|---|---|
| Read customer, email and thread | Assigned only | Organization | Organization |
| Dashboard | Assigned workload | Organization | Organization |
| Edit, reject or approve routine draft and set reminder | Assigned only | Yes | Yes |
| Escalate and close inquiry | Assigned only | Yes | Yes |
| Decide held non-spam reply | No | Fixed acknowledgment or rejection | No |
| View approved knowledge | Yes | Yes | Yes |
| Append knowledge drafts and read draft history | No | Yes | Yes |
| View recent audit events and run aggregate checks | No | Yes | Yes |
| Rename organization, assign work, enroll or disable another user | No | No | Yes |
| Change own profile name | Yes | Yes | Yes |
| Change own permissions | No | No | No |

An admin is not automatically a manager for sensitive approvals. No staff role can turn on mail delivery or edit audit rows. Manager acknowledgment is intentionally limited to a noncommercial review notice. It cannot award a refund, approve a price, or confirm a slot. Spam stays blocked.

Member enrollment uses an existing Auth UUID after first login. A disabled membership is retained for historical references. Assign a new employee to a thread through the admin selector on the inquiry. Users without assignments see an empty inbox. Access is checked anew at each request. Already rendered text may remain visible until the next refresh.
