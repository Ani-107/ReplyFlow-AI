# Reply and interruption handling

MockEmailProvider stores ordered simulated messages. It scans backward to the last outbound reference, so an inbound event at the same virtual instant still wins. Verified customer replies cancel pending work, clear draft and approval, record a reason and mark the simulated inbox. Duplicate replies retain the first response interval. Opt-out and do-not-contact set persistent simulation preferences. Completion or closure ends work. Refunds, complaints, ambiguous senders, failed receipts and out-of-office events suppress outreach. Out-of-office does not count as a genuine reply.

The original mailbox is never changed by the playground. A real change to an underlying synthetic thread revision disables stale simulations. The existing review workspace also has a separate mock inbound action which invalidates its own review. Event types are selected by the operator. No live automatic-reply classifier exists.
