# First optional live evaluation

No live run was performed. The existing CLI is a gated smoke test for five synthetic analyses, not an automated live scorer. M0001 through M0005 were verified to be development examples. It cannot process ten IDs under the current server guard. Do not duplicate requests to reach ten.

1. Use the Application and Validation archives in one isolated development copy. Install dependencies from [README](../README.md). Follow [Supabase setup](supabase-setup.md) for a dedicated, empty development project, verified TLS and the restricted runtime login. Verify all seven migrations, the synthetic seed and an assigned active test user. Keep the preview separate. No Gmail setup is needed.
2. From the root, use PowerShell 7 in a new backend terminal. Supply the verified project values through a secret manager or hidden prompts. Stop the existing local API on port 8000 before replacing it, or use a separate machine. Verify provider access, current project pricing and spending limits before proceeding.

~~~powershell
$env:REPLYFLOW_MODE = "supabase"
$env:SUPABASE_URL = Read-Host "Development project HTTPS URL"
$env:SUPABASE_PUBLISHABLE_KEY = Read-Host "Project publishable key" -MaskInput
$env:DATABASE_URL = Read-Host "Restricted runtime connection URI" -MaskInput
$env:PGSSLROOTCERT = Read-Host "Absolute CA certificate path"
$env:REPLYFLOW_ORG_ID = Read-Host "Synthetic development organization UUID"
$env:AI_MODE = "live"
$env:EMBEDDING_MODE = "mock"
$env:OPENAI_MODEL = "gpt-5.4-mini"
$env:OPENAI_API_KEY = Read-Host "OpenAI project key" -MaskInput
$env:AI_DAILY_LIMIT = "5"
$env:AI_MINUTE_LIMIT = "3"
$env:AI_MAX_OUTPUT_TOKENS = "1800"
python -m uvicorn main:app --app-dir services --host 127.0.0.1 --port 8000
~~~

3. Sign in to the same development project with an assigned test user. Obtain a fresh Supabase user access token from the test session. Use neither a service-role key nor the OpenAI key as the user token. Verify five unapproved original messages, no prior duplicate analyses and sufficient remaining daily quota. The CLI checks configuration before asking for the final confirmation. The commands below are for a second terminal in the isolated project root.

~~~powershell
python scripts/smoke_five.py
# The preceding dry gate exits with no requests. Only after explicit budget authorization:
python scripts/smoke_five.py --confirm-paid
~~~

4. Enter the short-lived access token at the hidden prompt. Verify the displayed model and type RUN FIVE only to authorize the paid run. The CLI uses the local authenticated API, honors the minute cap and stops on errors. A failed call may still incur cost. Do not retry blindly.
5. Inspect the five records through authenticated GET /api/ai/history/{email_id} or the review workspace. Manually compare primary category, priority, sentiment, required escalation, missing requirements and unsafe statements with the matching development gold records in the validation workspace. Record disagreements and measured input, cached and output tokens. Keep labels outside the application. This analysis-only run does not test live embedding retrieval or approve or deliver anything. Stop the live API and clear its process credentials before returning to mock mode.

## Cost

[OpenAI GPT-5.4 mini pricing](https://developers.openai.com/api/docs/models/gpt-5.4-mini) lists standard text rates per million tokens of $0.75 uncached input, $0.075 cached input and $4.50 output. Check again immediately before use. For aggregate measured totals I input, C cached input and O output, estimate USD as (0.75 × (I − C) + 0.075 × C + 4.50 × O) / 1,000,000.

No measured live usage sample exists. Ten single responses at 1,800 output tokens each would have an output-only ceiling of $0.081 at these rates. This excludes all input, retries and embedding calls and is not a total budget. After an authorized pilot, multiply the measured five-example mean per request by ten for a provisional estimate. Expanding beyond the five IDs requires a separate reviewed change.
