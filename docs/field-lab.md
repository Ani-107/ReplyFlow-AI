# ReplyFlow field lab

## Scope and contract

Local demonstration only. This service reuses the public BrightNest messages, policy text, classification, safety flags and embedding code. Its database and credentials are separate from the inbox and Supabase. It must never use live customer data, send mail, issue a refund, or change a production ticket.

1. Search returns only a versioned passage authorized by both tenant and role, or one neutral fallback. The demonstration identities are fixtures, never a public authorization scheme.
2. The MCP worker can read an imported ticket and propose an internal status change. A reviewer must accept the exact proposal through a separate channel. Rejection and stale decisions make no ticket change. Record sanitized arguments, actor, outcome and time.
3. Replay the existing reminder eligibility rules over 500 synthetic inbox records. Any mismatch blocks migration. No automatic cutover.
4. Compare reference and routed offline providers on the same 1,000 requests. Latency and cost units in the comparison are simulated. No provider credentials or network inference.
5. Fail verification on unauthorized content, incorrect or unsupported citations, incorrect intent, missed safety flags, invalid schema, unexpected fallback, or a latency budget breach. The public regression examples are purpose-written and separate from the private evaluation data.

## Run the lab

Set a new local-only reviewer key. Keep the terminal private. Use the same value in the browser's password field. The database and cache are disposable containers with no host port. The only published port binds to loopback.

```powershell
$env:FIELD_REVIEWER_KEY = [guid]::NewGuid().ToString("N")
docker compose up --build -d
```

For Bash use `export FIELD_REVIEWER_KEY=$(python -c 'import secrets; print(secrets.token_hex(24))')` before the Compose command. Open [the lab](http://127.0.0.1:8100). To create a proposal, run `docker compose exec -e FIELD_REVIEWER_KEY= field python -m field.agent`. Retrieve the key privately from your shell, then load the reviewer queue. Stop with `docker compose down`. Add `-v` only if you intend to erase disposable volumes.

Without Docker, install `python -m pip install -r field-requirements.txt` in a clean Python 3.12 environment. Set the reviewer key as above. From `services`, run `python -m uvicorn field.api:app --host 127.0.0.1 --port 8100`. Run `python -m field.agent` from a second terminal in the same environment and directory. Both processes default to the same local SQLite file. The fallback cache lives in memory.

Do not point this demonstration at a Supabase project or an existing business database. Its PostgreSQL setup creates tables, a vector extension and synthetic records. Set FIELD_DATABASE_URL and FIELD_REDIS only for disposable tests. The production API does not mount this console.

## 1. Filter access before similarity search

```mermaid
flowchart LR
    Role[Fixture business and role] --> SQL[SQL authorization]
    SQL --> Scope[Authorized passages only]
    Scope --> Similarity[Vector rank]
    Similarity --> Match{Score meets threshold?}
    Match -->|Yes| Cite[Passage and versioned citation]
    Match -->|No| Refuse[Neutral fallback]
```

Try **Budget reserve** under the employee, manager and admin roles. Only the admin should receive a passage. Switching businesses changes the citation and the content. The lab creates 20 documents per business, including 16 BrightNest policies and four synthetic internal records. It uses 256-dimensional local concept vectors with exact-title priority and a 0.52 minimum score. The role switch is for demonstration only.

The separate [application migration](../supabase/migrations/20261226000001_document_access.sql) uses authenticated membership via restrictive PostgreSQL row policies on documents, versions, ingestion jobs and chunks. Existing documents remain visible to allowed business members. A database administrator can narrow reader_roles. Never treat this as retroactive redaction of previously written drafts or history. Keep customer-facing guidance free of confidential material.

## 2. Gate MCP writes

A deterministic client reads M0004 then proposes a ticket status change. Only two MCP tools exist. The client cannot approve. A separate reviewer endpoint accepts a proposal ID and approve or reject decision. Ticket revision checks and the audit write share one transaction. Rejection, stale approvals and replay leave the ticket untouched.

Each server process allows six steps and eight action units. Reads cost one unit, proposals two. The model token and dollar budgets are zero. The client applies a ten-second timeout per tool and never retries an uncertain write. Fixture audit events contain timestamps, run identifiers, normalized arguments and outcomes. Invalid payloads are discarded. Transport failures before the handler may not reach the audit log. The reviewer represents a single local identity. This is not enterprise identity management.

## 3. Review the migration safely

[Existing implementation](../services/engagement.py) · [Extracted decision rules](field/eligibility.md) · [Typed candidate](../services/field/migration.py)

From services, run `python -m field.migration` to print a specification and compare the result for every ticket. The extractor uses the Python syntax tree with human-written explanations. This is a deterministic comparison of decision logic using shared risk primitives, not an independent model rewrite. The source records are synthetic. In [the negative control](../services/test_field.py), a deliberately changed first result produces 499/500 and blocks parity. Removing the injected mismatch restores 500/500. Stakeholder approval and actual cutover remain pending.

## 4. Measure routing and privacy

Use GET /benchmark or POST /route/baseline and /route/hardened with the same JSON fields as /search. For example, `{"tenant":"north","role":"employee","query":"Could I get a quote?"}`. The isolated lab uses local classifiers. The reference assigns every call 220 virtual milliseconds and ten units. The small tier uses 40 ms and one unit. Cache hits take three virtual milliseconds. The fallback uses 60 ms and two units. The fixture injects a timeout, 429 and 503 in each group of 50 requests. The hardened path limits timeouts to 250 virtual milliseconds, backs off for 10 then 20 ms for retryable errors, and bypasses a failing route for five requests after three failures. No live inference or backoff sleeps occur in the benchmark.

Cache keys include business, role, redacted input and version. Only routine labels are cached. The HTTP route can share Redis with a five-minute expiry. The benchmark starts with a fresh memory cache each run. Actual outbound model and embedding adapters mask common email, phone and payment patterns. Example input `me@example.com, +1 (202) 555-0143 and 4111 1111 1111 1111` becomes three private markers. The pattern matcher can miss sensitive data. It does not certify compliance.

## 5. Verify before merging

Run `python -m pytest -q -rs` from the root and `python -m field.gate` from services. The [69 public cases](../checks/public-cases.jsonl) are newly written contract examples, independent of private benchmark files. They require exact authorized passages and references or an exact fallback, valid structured output, the expected category and escalation, and review before action. The p95 ceiling of 500 ms covers single-process local case execution after initialization, not concurrent production traffic. The gate also requires all 500 replay results to match.

The [PR job](../.github/workflows/quality.yml) runs offline checks, database isolation, an MCP rejection with replay denial, Redis sharing and a Compose build without deployment. Repository rules must separately require the check to prevent merging. [Failure notes](field/postmortem.md) and [local measurements](field/results.json) document observed changes.
