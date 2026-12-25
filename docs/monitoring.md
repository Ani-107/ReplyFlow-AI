# System Health
The runtime writes one JSON record per request to stderr with UTC time, request ID, environment, version, service, bounded operation, duration, status and error category. Logs omit request values, credentials, full paths and message bodies. Correlate with X-Request-ID. Keep access logs disabled. Review platform log access and retention separately.
Use GET /health/live, /health/ready and /version. Readiness checks local SQLite capability and seed presence, or database connectivity, evaluation table access and vector extension. It does not test hosted identity or provider availability. An operator can use a private terminal with injected environment variables:
~~~bash
curl -fsS -H "X-RF-Proxy: $PROXY_SECRET" -H "X-Operator: $OPERATOR_TOKEN" "$BACKEND_URL/api/system"
curl -fsS -H "X-RF-Proxy: $PROXY_SECRET" -H "X-Operator: $OPERATOR_TOKEN" "$BACKEND_URL/api/system/dashboard" -o health.html
~~~
Add IAM authorization for a private service. Do not publish health.html. Counters are per process and reset on restart. Track response p95 and 5xx ratio by operation. Proposed alert thresholds are 2% errors for five minutes, repeated failed readiness, or any unexpected provider calls. Track thread conflicts, review errors, simulation failures and evaluation failures separately. Inspect authenticated /api/ai/usage, /api/rag/metrics and run history for token usage, failures and latency. No background scheduler exists.
Optional Sentry plan: enable only after privacy approval, use a server-side DSN, disable default PII and request bodies, strip headers, cookies and query strings before send. Use only the allowlisted structured fields. No SDK or account configured.
