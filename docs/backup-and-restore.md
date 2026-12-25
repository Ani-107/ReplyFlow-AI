# Recovery
Ephemeral visitor state is disposable. Do not back it up. Before a staff migration verify managed backup availability and perform a separate encrypted logical backup using a restricted operator, configured pg_service aliases and an encrypted destination.
~~~bash
pg_dump -Fc --no-owner -d service=rf_source -f "$SECURE_DIR/prechange.dump"
pg_restore --list "$SECURE_DIR/prechange.dump"
pg_restore --exit-on-error --no-owner -d service=rf_empty_restore "$SECURE_DIR/prechange.dump"
~~~
Only target a separately provisioned empty recovery database with compatible roles and extensions. Inventory Auth, storage, keys and provider settings separately. Recheck constraints, RLS, document revisions, audit counts and outbound locks before cutover. Keep restoration offline. No reset, drop or automatic failover. Set recovery objectives and retention with the data owner. Proposed synthetic staging retention is seven days for disposable logs and 30 days for backups pending approval. Validate provider configuration and restore drill before pilot.
