# How I built ReplyFlow AI

**[Mekala Anirudh Yadav](https://github.com/Ani-107)** · [Read the case study (PDF)](ReplyFlow-AI-Case-Study.pdf) · [Project overview](../../README.md)

I started with a question about responsibility. When a customer asks for a quote, which facts can software establish, which details need clarification, and who can make a commitment? I used those decisions to define the product, its data model and its tests.

## 1. Translate a business problem into acceptance criteria

I modeled two roles for a fictional cleaning company. A coordinator needs an accurate first reply. A manager handles complaints and exceptions. I wrote acceptance cases around the points where a handoff could fail, such as two employees approving the same draft or a customer changing a request after review.

I treated missed follow-ups and time spent searching for policies as hypotheses. I had no customer interviews or measured baseline. I defined a proposed pilot comparing response time, handling time and safety across similar service types and staffed hours.

[Working assumptions](../problem-and-assumptions.md) · [Acceptance cases](../acceptance-criteria.md) · [Pilot design](../business-impact-metrics.md)

## 2. Build a dataset before choosing the automation

I used 500 synthetic customer inquiries across 11 categories and 16 versioned business documents. I separated the inbox data from evaluation answers so the application could operate without access to expected labels. I reserved 100 messages for held-out testing and used the other 400 for development and validation.

A useful example was a request for a deep clean in a three-bedroom home. The published starting rate covers homes with up to two bedrooms. The customer’s location and room count alone cannot justify a final quote. That example shaped the requirement to show missing information alongside the draft.

[Source inquiry](../../data/messages.jsonl#L1) · [Pricing conditions](../../data/knowledge.json) · [Dataset checks](../../services/test_data.py)

## 3. Connect the interface to the business rules

I built the inbox and review workspace in Next.js and TypeScript. FastAPI handles state changes, authorization and policy checks. SQLite keeps the local demo repeatable. I also built a PostgreSQL path and tested tenant isolation with a second fictional business, including attempts to access another organization’s evaluation records.

![Dashboard from the local synthetic workspace](dashboard.png)

[Dashboard](../../apps/web/app/dashboard.tsx) · [Backend](../../services/main.py) · [Database harness](../../services/check_database.py)

## 4. Decide what a draft can safely say

I implemented keyword, local vector and hybrid retrieval. For a move-in customer asking about interior windows, policy BN-07 limits the service to reachable panes with advance approval. BN-02 supplies pricing conditions. I kept the permission to approve a response in the backend, separate from the suggestion itself.

The local version uses rules and templates. I implemented provider adapters and exercised them with test doubles. Live model quality and hosted authentication still need verification.

[Retrieval](../../services/rag.py) · [Draft generation](../../services/intelligence/generate.py) · [Review checks](../../services/reviews.py)

## 5. Fix an approval gap

I found that an ambiguous appointment date could require escalation even before the employee requested analysis. I added an earlier check and changed how sample records were initialized. The regression test now attempts both approval and scheduling before analysis and expects both to be blocked for unresolved dates.

I separately tested two simultaneous approval requests for the same revision. One succeeded and the other returned a conflict. Editing an approved draft or receiving a customer reply invalidates the earlier approval.

[Date regression](../../services/test_audit.py) · [Concurrency and revision tests](../../services/test_reviews.py)

## 6. Test the limits of the prototype

The [updated case study](ReplyFlow-AI-Case-Study.pdf#page=2) links each product decision to the implementation. After I added the [five reliability improvements](../../README.md#five-reliability-improvements), the public checkout passed 244 Python and 12 browser tests locally. Seven Python checks and one browser check require private evaluation files. The 69 public contract checks are included in the Python count.

The evaluation also exposed a measurement problem. Strict agreement changed from 248/400 to 400/400 when the scoring policy was revised after error review. That comparison cannot establish a model improvement. Fourteen response checks still flagged wording. I would have independent reviewers adjudicate those cases before evaluating unseen examples.

The follow-up simulator can suppress reminders after a reply. It starts a separate quotation timeline. My next engineering priority would be to connect an approved inbox revision to its delivery record and cancellation event, then test a worker restart after an uncertain delivery.

[Recorded scores](../../services/snapshot.json) · [Follow-up implementation](../../services/engagement.py) · [Browser tests](../../apps/web/tests/demo.spec.ts)
