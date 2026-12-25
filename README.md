# ReplyFlow AI

A local customer inquiry and follow-up workspace for **BrightNest Cleaning Services**, a fictional business. Explore 500 synthetic customer emails, check cited guidance and decide which drafts need a manager.

**Demo status** · AI, delivery and follow-up time are simulated by default. No API keys are required. This repository has no deployment workflow. Use fictional data only.

## Run locally

Use Python 3.12, Node.js 24 and npm. From the repository root, create a virtual environment with `python -m venv .venv`. Activate it with `.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on macOS and Linux.

**Terminal 1** — start FastAPI using the default mock settings.

```sh
python -m pip install -r services/requirements.txt
python -m uvicorn main:app --app-dir services --host 127.0.0.1 --port 8000
```

**Terminal 2** — start Next.js.

```sh
cd apps/web
npm ci
npm run build
npm start
```

Open [the workspace](http://127.0.0.1:3000). Check [API readiness](http://127.0.0.1:8000/health/ready) if the inbox does not load. No database migration is required for SQLite mode.

## Try a customer journey

1. Open Smart Inbox, search a customer or thread and read its history.
2. Review extracted details, missing information, policy citations and a proposed reply. Edit the draft and save it before approving or escalating.
3. Inspect the approval queue and experiment with the simulated follow-up clock. The quotation simulator has a separate timeline from inbox approvals.
4. Explore knowledge revisions and the evaluation summary. Re-running private benchmarks requires a separate validation environment.

## Architecture

```mermaid
flowchart LR
  UI[Next.js workspace] --> API[FastAPI]
  API --> Rules[Review and safety rules]
  API --> KB[Knowledge retrieval]
  API --> Local[(SQLite)]
  API -. Optional .-> PG[(PostgreSQL and pgvector)]
  Rules --> Human[Human review]
  Human --> Simulator[Simulated delivery]
```

| Directory | Contents |
| --- | --- |
| [apps/web](apps/web) | Next.js, TypeScript, Tailwind and Playwright |
| [services](services) | API, risk checks, mock analysis, optional provider adapters and pytest |
| [data](data) | Fictional inbox and business guidance |
| [supabase/migrations](supabase/migrations) | Optional tenant schema, access policies and history |
| [docs](docs) | Requirements, design, implementation history and runbooks |

## Verify the public build

With the virtual environment active, run `python -m pytest -q -rs` from the root. From `apps/web`, run `npm run lint` and `npx tsc --noEmit` after building. For `npm test`, keep the web server running on port 3000, activate the Python environment in the test terminal, install Chrome and leave port 8127 free for the isolated test backend.

Private answer keys, split assignments, benchmark reports and generators are excluded. Seven Python checks and one browser case require those files and skip in the public checkout. The bundled score snapshot describes synthetic offline rules. It provides no live model or customer performance guarantee.

## Scope and safeguards

- [Requirements](docs/product-requirements.md) · [Acceptance cases](docs/acceptance-criteria.md) · [Architecture](docs/system-architecture.md) · [Safety](docs/security-and-privacy.md)
- [Evaluation boundaries](docs/phase-9-remediation.md) · [Release status](docs/phase-10-verification.md) · [Manual CI](docs/github-actions.md)
- Keep Gmail, paid inference and real scheduling disabled. Never put credentials or real customer information in the repository.
- Phase documents preserve earlier plans and private validation instructions. Follow this README for the public checkout. No hosted deployment, live integration or customer pilot is certified.
