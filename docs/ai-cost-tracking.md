# Usage and cost controls

Defaults are five logical requests per UTC day, three per rolling minute and 1,800 maximum output tokens per provider call. AI_DAILY_LIMIT, AI_MINUTE_LIMIT and AI_MAX_OUTPUT_TOKENS configure these limits. Reserve before provider I/O. Pending, failed and completed jobs consume quota. Usage is scoped to one actor's currently visible records in a workspace. This is not a shared organization spending cap. Reassignment can change visible totals.

The SDK uses a 15-second network timeout, a 16-second outer bound per attempt and no automatic SDK retries. The adapter retries 429, 502 and 503 responses with 0.5 and 1 second backoff, at most three attempts. Ambiguous connection failures, incomplete output, schema errors and refusals stop. An individual confirmed job can therefore have multiple attempts. No external tools or batch requests are used.

GET /api/ai/usage returns logical requests, attempts, input, cached input, output and optional estimated USD. Per-run metadata also stores model, prompt version, source revision, start and finish time, validation state and latency. Unknown pricing is null. Provider failures without usage details cannot establish zero provider charges.

The [GPT-5.4 mini model page](https://developers.openai.com/api/docs/models/gpt-5.4-mini) listed USD 0.75 per million uncached input tokens, 0.075 per million cached input tokens and 4.50 per million output tokens when reviewed. Estimate = ((input − cached) × 0.75 + cached × 0.075 + output × 4.50) / 1,000,000. This is a standard text estimate for the configured gpt-5.4-mini model only. Recheck published pricing and project-specific tiers before billing decisions.

Phase 4 used zero paid inference calls and zero actual provider tokens. Synthetic SDK tests supplied invented counters to test arithmetic. No live per-inquiry cost, latency or quality result is available.
