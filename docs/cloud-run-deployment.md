# Cloud Run preparation
Commands are a plan only. Require explicit billing and publishing approval first. Use a dedicated project, existing Artifact Registry repository, least-privilege runtime account, approved secrets and a reserved frontend origin. Build from the application archive only. Do not upload this workspace. Set project, region, image, runtime, revision (Git SHA) and web in a POSIX shell. Image includes a reviewed unique tag. Replace secret references with approved numbered versions.
~~~bash
gcloud config set project "$project"
docker build --platform linux/amd64 --pull -t "$image" .
docker run --rm -p 8080:8080 -e APP_ENV=test -e DEMO_MODE=true "$image"
# Second terminal
curl -fsS http://127.0.0.1:8080/health/ready
gcloud auth configure-docker "$region-docker.pkg.dev"
docker push "$image"
gcloud run deploy replyflow-demo --image="$image" --region="$region" --service-account="$runtime" --no-allow-unauthenticated --min-instances=0 --max-instances=1 --concurrency=8 --memory=1Gi --timeout=70 --set-env-vars="APP_ENV=demo,DEMO_MODE=true,FRONTEND_URL=$web,BACKEND_URL=https://bootstrap.invalid,AI_MODE=mock,EMBEDDING_MODE=mock" --set-secrets="PROXY_SECRET=rf-proxy:1,OPERATOR_TOKEN=rf-operator:1"
api=$(gcloud run services describe replyflow-demo --region="$region" --format='value(status.url)')
gcloud run services update replyflow-demo --region="$region" --update-env-vars="BACKEND_URL=$api,APP_VERSION=$revision"
curl -fsS -H "Authorization: Bearer $(gcloud auth print-identity-token)" "$api/health/ready"
~~~
The bootstrap origin permits container startup only. Verify the actual URL after updating. Vercel currently forwards a server secret, not a Google identity token. Keep IAM private during preparation. For an explicitly authorized public demo, review org policy and perimeter rate limiting first. Only then permit public invocation at the infrastructure layer with the app secret check retained, or implement federated invocation instead. Never expose a shared local backend. Prevent request logs with credentials or personal data in URLs. Review [Cloud Run deployment](https://cloud.google.com/run/docs/deploying-source-code).
