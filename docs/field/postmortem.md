# Five failures from the synthetic inbox

**Scope.** An earlier independent review ran 13 additional probes against the local Python 3.10 application. Eight passed on the first run. The same 13 passed after correction, a change from 61.5% to 100% (+38.5 percentage points). These examples are now regression tests. They cannot estimate accuracy on unseen customer traffic.

| Observed failure | Cause | Change |
| --- | --- | --- |
| A quote for a two-bedroom house crashed analysis | A whole number reached a float-only method on Python 3.10 | Normalize the numeric value before deciding whether to return an integer |
| A request for money back was ambiguous | The payment vocabulary missed conversational refund language | Recognize the phrase and keep the dispute on the escalation path |
| A question about bringing cleaning products was ambiguous | The classifier recognized supplies but missed the customer's phrasing | Expand service-scope matching |
| A mailing-list removal request did not suppress contact | The rule missed possessive variants | Cover removal from “your” mailing list |
| A customer asking for no more emails could stay eligible | Contractions and “any more” were missing | Extend opt-out matching before reminder scheduling |

**Prevention.** Keep [the exact probes](../../services/test_independent.py) in regression testing. Run the [public checks](../../checks/public-cases.jsonl) on pull requests. A missed opt-out should block release even when aggregate accuracy improves.

**New finding.** The first field run passed 68/69 cases. “What about exterior windows?” was held for safety but received an ambiguous label. The correction narrows only the ambiguous classification to service information for that phrase. The safety hold still applies. The same 69 now pass. Future evidence should include independently written, unseen examples.
