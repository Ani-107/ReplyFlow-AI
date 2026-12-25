# Phase 4 · enabling OpenAI

The app starts entirely offline in mock mode. Live processing is gated by Supabase authentication, server configuration, the first five original synthetic messages and an explicit confirmation. Nothing runs on inbox load. No email transport is installed.

## Compatibility decision

OpenAI lists [GPT-5 mini](https://developers.openai.com/api/docs/models/gpt-5-mini) as shut down. Its [deprecation history](https://developers.openai.com/api/docs/deprecations) records December 11, 2026. The requested configuration default remains gpt-5-mini. The server flags this family as unavailable rather than selecting a different model automatically. The example below uses [GPT-5.4 mini](https://developers.openai.com/api/docs/models/gpt-5.4-mini) only when the operator explicitly sets it. Availability in a particular API project still needs verification.

The pinned official Python SDK uses AsyncOpenAI and the Responses API with a strict schema supplied through text.format. See the [quickstart](https://developers.openai.com/api/docs/quickstart) and [Structured Outputs guide](https://developers.openai.com/api/docs/guides/structured-outputs). The credentials are server-side only. No Agents SDK, retrieval service or external tools are needed here.

## Local preview

Follow the Python and web installation steps in [Supabase setup](supabase-setup.md). Keep REPLYFLOW_MODE=mock in both processes and AI_MODE=mock in FastAPI. Open http://127.0.0.1:3000, search M0001, open the message and select Generate Draft. The first run produces a simulated analysis and a draft together. The database file survives restarts. Start a new preview with a separate REPLYFLOW_DB file to avoid changing existing records.

## Live development prerequisites

1. Verify a dedicated Supabase development project. Complete [Phase 3 setup](supabase-setup.md) and configure the restricted runtime account. On a fresh workspace review **seven** migrations. On existing development workspaces review all pending migrations in order, including simulated_followups and review_integrity. Check the CLI dry run and advisors before and after applying. Do not reset or reimport unrelated data.
2. Use the synthetic BrightNest seed only and an active, assigned test member. Confirm that M0001 through M0005 retain their original subjects, identities, bodies and earlier messages. Keep AI_MODE=mock while checking login, the new table and assignment policies. Use a fresh test account or allow the daily limit to reset before the paid check.
3. In the FastAPI terminal, use the project's secret manager to supply OPENAI_API_KEY. Alternatively in PowerShell 7, use the concealed prompt below. Never put a key into browser variables, chat, a committed file or a command argument. Preserve the Phase 3 server environment, including verified TLS.

~~~powershell
$env:REPLYFLOW_MODE = "supabase"
$env:AI_MODE = "live"
$env:OPENAI_MODEL = "gpt-5.4-mini"
$env:AI_DAILY_LIMIT = "5"
$env:AI_MINUTE_LIMIT = "3"
$env:AI_MAX_OUTPUT_TOKENS = "1800"
$env:OPENAI_API_KEY = Read-Host "Project API key" -MaskInput
python -m uvicorn main:app --app-dir services --host 127.0.0.1 --port 8000
~~~

4. In a separate terminal configure only the Phase 3 web variables, including REPLYFLOW_MODE=supabase, and start Next.js. Sign in. The status route checks configuration without contacting OpenAI. Ready means locally configured, not verified API entitlement.
5. Choose **one** of the smoke procedures below. Both spend money. Stop at the first unexpected refusal, unsafe result, leakage or quota error. Review before expanding access.

### Five-case smoke test

The case-specific reviewer notes are kept in the private validation environment.

In the UI select Analyze Email once on each of those IDs and accept each live prompt. Wait over a minute after the third. Alternatively run `python scripts/smoke_five.py --confirm-paid` on the API host and supply a short-lived development user access token at the hidden prompt. Type RUN FIVE only after checking the model. The CLI uses the local authenticated API, waits for the minute window and stops on an error. It never approves or sends. Calling the command without the flag exits before any network request.

Review the AI history, usage totals and all five records. The five-ID gate is enforced by the backend. Expanding it is a future code change. To disable live calls stop FastAPI, clear the key from the process environment, set AI_MODE=mock and restart. The mode switch does not erase history.

### Troubleshooting

401 means reauthenticate. 403 can mean a missing live opt-in, an out-of-scope message or a membership problem. 409 means locked, duplicate or stale work. Check the latest revision before retrying. 429 means wait for quota. 502 reports a safe provider failure code. 503 means check the model, server credentials and migration state. No live failure triggers a mock response.
