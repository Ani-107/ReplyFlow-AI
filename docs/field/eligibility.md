# Reminder eligibility rules for review

Source: [engagement.eligible](../../services/engagement.py). First match wins.
Review status: proposed. Production cutover is disabled.

1. Respect a contact restriction first and return its specific reason.
   - Condition: contact_restriction(row)
   - Outcome: return contact_restriction(row)
2. Exclude closed, rejected, cancelled, completed, escalated or held tickets.
   - Condition: row['status'] in ('Closed', 'Rejected', 'Cancelled', 'Completed', 'Escalated') or row.get('hold')
   - Outcome: return 'Closed or unresolved case'
3. Require manual review for unresolved dates, risk flags, AI escalations or unsupported categories.
   - Condition: unresolved_window(row) or flags(row) or (row.get('ai') or {}).get('escalation_required') or (row['kind'] not in ('Pricing', 'Booking', 'Rescheduling', 'Service information', 'Follow-up'))
   - Outcome: return 'Manual review only'
4. Otherwise, allow reminder preparation. Delivery still needs approval.
