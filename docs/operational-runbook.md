# Release checklist
1. Confirm private GitHub access and review staged files. Protect main and environment approvals.
2. Configure dedicated Vercel project and reserve the final frontend origin.
3. Configure scoped Cloud Run identity and deploy privately using cloud-run-deployment.md only after authorization.
4. For a staff target verify a dedicated Supabase reference. Use ephemeral storage for the public demo.
5. Omit OpenAI keys from the demo. Require separate provider review and budget before allowing any future live use.
6. Set exact frontend, backend URLs and matching proxy secret. Verify Cloud Run's reported URL.
7. For staff verify Auth callback, logout, password recovery and expired session handling.
8. Verify eight migrations on disposable PostgreSQL. Review any authorized remote dry run.
9. Confirm demo isolation, reset, expiration, read-only evaluation, mock AI and no email delivery.
10. Complete package and image scanning, review public ingress and obtain explicit approval. Deploy frontend, allow only the approved backend access path, check HTTPS from two independent browsers, run the tour, simulate a reply and test mobile. Only then share the verified URL.
11. Verify operator counters and redacted logs. Check platform budget alerts and denied operations.
12. Record and rehearse rollback. Suspend release if the previous version or restore procedure is unavailable.

## Follow-up scheduling
Keep virtual time and explicit Process jobs for visitors. The existing scheduler stores state in the session database or organization-scoped PostgreSQL. Preserve revision and duplicate checks when resuming. Never run a timer inside an autoscaling API.
For future authenticated scheduling use a single Cloud Run Job triggered by Cloud Scheduler using a restricted service account. Claim eligible records in a short PostgreSQL transaction, bind an idempotency key to tenant, thread and attempt, and record a lease. Recover expired leases only after reconciling the attempt. Recheck replies, opt-outs, approval and version immediately before any simulated dispatch. Unknown outcomes require manual reconciliation. No job, trigger or multi-instance worker is provisioned. This design requires implementation and a concurrency test.
