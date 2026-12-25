# Rollback
Record the known good frontend deployment, backend revision, schema version, proxy credential versions and smoke results before every change. Use maintenance mode and stop writes. After confirming the previous schema remains compatible, use Vercel's previous verified deployment and restore a single Cloud Run revision.
~~~bash
gcloud run services update-traffic replyflow-demo --region="$region" --to-revisions="$previous=100"
~~~
Recheck /version, readiness, session rotation and mock delivery. Visitor sessions will expire. Never automatically undo data migrations. Prefer an approved forward correction, or verify a separate restore before any cutover. Preserve incident evidence.
