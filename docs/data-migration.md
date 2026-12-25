# Importing the synthetic workspace

The one-time Python importer reads only data/messages.jsonl and data/knowledge.json using the existing simulation adapter. Each organization uses deterministic UUIDs for customer, thread and document identity. Other rows have business-specific unique keys. Conflicts do nothing. Rerunning does not replace drafts, memberships, profile names or local user work. Run only on a dedicated development workspace. A conflicting legacy dataset can produce errors or skipped records and requires review.

Use a secure terminal with Python dependencies installed. Set MIGRATION_DATABASE_URL to the verified development administrative PostgreSQL DSN, PGSSLROOTCERT to the trusted CA path, REPLYFLOW_ORG_ID to a new UUID and CONFIRM_DEV_ORG to that same UUID. Set SEED_ADMIN_ID, SEED_MANAGER_ID and SEED_EMPLOYEE_ID to three different confirmed synthetic Auth user IDs. The latter two are optional but necessary for the full role matrix. Never use these credentials in the web app.

~~~powershell
python services/seed_postgres.py
python services/seed_postgres.py
~~~

Compare counts after each run. Substitute the organization UUID in the following read-only query.

~~~sql
select count(*) as messages,
       count(*) filter(where is_primary) as primary_inputs,
       count(distinct thread_id) as conversations
from public.emails where org_id = 'REPLACE_WITH_UUID';
~~~

Expect 640 initial message rows, 500 primary inputs, 500 customers, 500 threads, 500 classifications, 500 requirement rows and 16 documents with 16 approved versions. Original context includes 140 earlier items. Dates shift together on first seed to keep dashboard windows useful. The application also stores synthetic workflow snapshots, suggested drafts and scheduled reminders. Existing simulated approval fixtures are historical status indicators. They do not invent signed employee decisions. Subsequent decisions create approval history.

No local SQLite content is deleted or automatically copied. This imports the reproducible Phase 2 seed, not personal edits in the SQLite database. Keep an existing database intact when changing modes. Stop after any mismatch. Do not reset a hosted database, truncate tables, or overwrite an unrelated workspace.
