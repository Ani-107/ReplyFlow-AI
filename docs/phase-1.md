# Phase 1 local contract

This slice implements stories 01–07 with local views of 08–11. SQLite replaces the planned in-memory repository for durable refreshes. One fixed BrightNest reviewer, no authentication. Localhost only. GET /api/state returns synthetic threads, guidance and a server timestamp. POST /api/threads/{id} takes action, version and optional value. A stale version returns 409 without side effects. Each transaction records actor and revision. The local approval action immediately records simulated delivery in the same transaction. No external transport exists. Editing saves a new revision. Only reviewed template sentences and safe greeting variations can be approved. Escalated risks require future manager resolution.

Exercise duplicate approval, stale revisions, review holds, reminder replacement, inbound cancellation and foreign identifiers before release. These routes are temporary and do not implement the proposed production API.
