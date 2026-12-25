**[Current verification and URL checklist](phase-10-verification.md)** · Historical baseline below. The latest audit supersedes earlier counts and dependency findings.

# Security review
Verified locally: session isolation, reset and expiry, request caps, simulated AI quotas, restricted document changes, evaluations and management, synthetic Auth and RLS tests, server membership checks, approval revisions, blocked external mail. Browser outputs are React text. Frame embedding and object loading are restricted. The proxy drops incoming authorization and obtains a session independently for staff. No permissive CORS. Hosted writes require exact configured origin at the proxy, JSON and the server credential at the backend.
Before publication:
- [ ] Review staged files, browser assets, source maps, CI artifacts and server logs for secrets. Keep operator and proxy credentials separate, out of URLs and out of NEXT_PUBLIC. Rotate after exposure.
- [ ] Run npm audit, pip-audit and an image scan on the reviewed build. Check [pypdf advisories](https://github.com/py-pdf/pypdf/security/advisories) and [Starlette advisories](https://github.com/encode/starlette/security/advisories). Do not enable hosted uploads. The pinned local PDF parser has not been cleared for untrusted files.
- [ ] Prove IAM, proxy origin and host restrictions, TLS, Secure cookies and custom domain routing in staging. Test a stale cookie after deploy and verify no cached responses.
- [ ] Add edge request limits and capacity alerts. Test concurrency and resource exhaustion against an authorized staging environment.
- [ ] Verify hosted policies with employees and two tenants, audit retention and recovery. Complete accessibility and additional browser checks.
No assurance of vulnerability-free dependencies. Automatic approval rejected the external advisory retry and temporary scanner installation. No override or substitute package download was attempted.
