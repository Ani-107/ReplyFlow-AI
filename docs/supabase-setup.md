# Supabase development setup

No hosted project was selected. MCP project discovery succeeded, but none of the visible inactive projects was identified as ReplyFlow development. No credentials, linked project, Docker installation or usable local Supabase stack were found. The workspace includes Supabase CLI 3.8.0 as a pinned npm development dependency. All commands below run from the project root in PowerShell.

## Local preview

Use Node 24, Python 3.10 and Chrome. Run in an isolated Python environment. Use separate terminals for the API and UI.

~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r services/requirements.txt
npm.cmd --prefix apps/web ci
npm.cmd --prefix apps/web run build
python -m uvicorn main:app --app-dir services --host 127.0.0.1 --port 8000
~~~

~~~powershell
npm.cmd --prefix apps/web start
~~~

Open [the local preview](http://127.0.0.1:3000). Both processes default to mock mode. Next.js reads its server environment at runtime. FastAPI reads process variables, not the template file. Do not point REPLYFLOW_DB at Phase 1 storage. Mock mode has no authentication and is for loopback only.

## Hosted development only

1. Obtain the exact dedicated development project reference and verify its owner, region, status and URL. Inspect public tables, migration history, roles, triggers and extensions for collisions before proceeding. Use an empty development project. Do not repurpose another project or accept destructive resets.
2. Reproduce the [isolated checks](phase-3-test-report.md) first. Authenticate the local CLI using its interactive prompt. Replace the example reference below. These instructions are for the pinned CLI only.

~~~powershell
$cli = ".\apps\web\node_modules\.bin\supabase.cmd"
$ref = "REPLACE_WITH_DEVELOPMENT_REF"
& $cli login
& $cli migration list "--remote=$ref"
& $cli db push "--remote=$ref" --dry-run
~~~

Review the dry run for the eight supplied migrations in order on a new target or only pending migrations on an existing target. Stop on unknown history, name collisions or a production target. Once the development target and changes are approved, run these commands interactively.

~~~powershell
& $cli db push "--remote=$ref"
& $cli migration list "--remote=$ref"
& $cli db advisors "--remote=$ref" --level warn
~~~

3. Provision a dedicated login using an administrator connection to the development database. The migration creates the restricted group. Run the following in psql, with the password supplied only at its concealed prompt.

~~~sql
create role replyflow_login login noinherit;
grant replyflow_runtime to replyflow_login;
\password replyflow_login
~~~

Never grant this group to anon, authenticated, or authenticator. Verify that the login cannot access data before SET ROLE and cannot SET ROLE postgres. Confirm the SQL role can use auth.uid() in this project. Keep rf_private off the list of exposed schemas. Use the direct or session connection details from the project's Connect dialog, substituting the login and URL-encoded password. Use the matching CA bundle for hostname verification. No service-role key is needed.

4. Configure [Auth redirects and users](authentication.md). Run the [idempotent import](data-migration.md) from a one-time privileged terminal. Close it before starting the application.
5. Set REPLYFLOW_MODE=supabase, SUPABASE_URL=https://PROJECT_REF.supabase.co and SUPABASE_PUBLISHABLE_KEY to the same project's modern publishable key in both processes. The backend also needs DATABASE_URL for replyflow_login, PGSSLROOTCERT pointing to the CA file and REPLYFLOW_ORG_ID matching the seed. INTERNAL_API_URL defaults to http://127.0.0.1:8000 on Next.js. Keep database credentials out of the web process. Restart both terminals. No database writes occur from the migration or seed automatically at startup.
6. Sign in as the development users, verify real session renewal and revocation, repeat the matrix in the test report and inspect advisor findings. Keep mail and model integrations off.

## Troubleshooting

- **401 or repeated login** — verify the exact origin including port, URL, matching publishable key and browser cookies. Use 127.0.0.1 consistently. Clear stale local cookies after switching projects.
- **403** — membership may be missing, disabled or scoped to a different organization. The user must sign in once before the administrator enrolls them.
- **409** — another revision exists. Copy edits, reload and compare against the last saved version.
- **503 or missing database state** — check mode agreement, network and CA verification, the runtime role grant, migration history and tenant UUID. Never downgrade to a privileged runtime connection.
- **CLI or Docker unavailable** — npm ci installs the project CLI. The isolated PGlite tests do not require Docker. They do not validate Supabase-managed services.

Implementation references include [Supabase SSR clients](https://supabase.com/docs/guides/auth/server-side/creating-a-client), [password authentication](https://supabase.com/docs/guides/auth/passwords), [RLS](https://supabase.com/docs/guides/database/postgres/row-level-security), [securing the Data API](https://supabase.com/docs/guides/api/securing-your-api) and the [Supabase changelog](https://supabase.com/changelog).
