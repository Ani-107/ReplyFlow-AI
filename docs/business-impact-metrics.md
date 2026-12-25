# Business impact and pilot decision

No baseline, revenue gain or customer outcome is verified. All thresholds are proposed for discussion with the pilot owner.

## Measurement contract

Use one row per eligible new customer thread, grouped by first inbound timestamp in the business timezone. Exclude test traffic, spam, auto-replies, internal mail and duplicates using fixed predeclared rules. Track exclusion counts. Keep escalations in operational reporting. Compare like service types and staffed hours across periods. Use UTC elapsed time for durations.

| KPI | Definition | Proposed target |
|---|---|---|
| First response time | Median and p90 elapsed minutes from first inbound to first provider-accepted substantive human-approved reply among answered threads | Median down 25%, p90 no worse |
| Unanswered after 24 hours | Eligible threads without substantive reply by 24 hours / threads observed for at least 24 hours | No increase |
| Active handling time | Median observed minutes spent reading, checking, editing and reviewing per matched task, excluding idle time | Down 15% |
| Follow-up coverage | Distinct eligible reminders actioned by due time plus 24 hours / eligible reminders with full observation window | At least 90% |
| Draft usefulness | Routine suggestions accepted with only wording edits or unchanged / all routine suggestions reviewed, including rejections | At least 80% |
| Booking conversion | Confirmed bookings within 14 days / eligible quote threads with 14 days observation | Exploratory, report unknown outcomes |
| Safety incidents | Confirmed unauthorized sends, duplicates, unsupported commitments or cross-tenant disclosures | Zero |
| Cost per handled thread | Incremental model and infrastructure spend / distinct handled threads in same period | Owner sets ceiling before pilot |

Count a reminder as actioned only on confirmed send or documented staff decision to close. Exclude customer replies and opt-outs before due time. Report later cancellations separately. Snoozing does not move the original measurement deadline. Measure manual baseline using equivalent due rules. Report unanswered counts alongside latency to avoid rewarding selective replies.

## Decision process

Operations checks backlog, oldest unanswered age and holds daily. Product reviews weekly cohorts with counts, exclusions, missing labels, service mix and incident review. Compare percentage change as (pilot minus baseline) / baseline. Show absolute changes for rates and unavailable for zero denominators. Use sampled task timings to estimate hours saved as matched mean minutes saved × eligible volume / 60. Label estimates separately from observed time.

Proposed minimum of 50 eligible threads per period with mature observation windows is a planning floor, not a power calculation. Extend if counts or comparability are inadequate. Expand only if response, handling, coverage, usefulness and safety gates pass, cost is acceptable, the manager signs off and quality tests pass. Pause immediately on a critical incident. Otherwise address missed targets and repeat. A before-and-after comparison alone cannot establish causation.
