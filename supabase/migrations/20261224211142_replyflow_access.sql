-- Private helper prevents recursive membership policy evaluation. No arbitrary user argument.
create function rf_private.my_role(o uuid) returns text
language sql stable security definer set search_path='' as $$
 select role from public.organization_members
 where org_id=o and user_id=(select auth.uid()) and active
 and (select auth.uid()) is not null
 and coalesce((nullif(current_setting('request.jwt.claims',true),'')::jsonb->>'is_anonymous')::boolean,false)=false
$$;
revoke all on function rf_private.my_role(uuid) from public;
grant execute on function rf_private.my_role(uuid) to authenticated,replyflow_runtime;

create policy visible on public.organizations for select to authenticated,replyflow_runtime using (rf_private.my_role(id) is not null);
create policy visible on public.profiles for select to authenticated,replyflow_runtime using (id=(select auth.uid()) or exists(select 1 from public.organization_members m where m.user_id=profiles.id and rf_private.my_role(m.org_id) in ('ADMIN','MANAGER')));
create policy visible on public.organization_members for select to authenticated,replyflow_runtime using (rf_private.my_role(org_id) in ('ADMIN','MANAGER') or (user_id=(select auth.uid()) and rf_private.my_role(org_id) is not null));
create policy visible on public.customers for select to authenticated,replyflow_runtime using (exists(select 1 from public.email_threads t where t.customer_id=customers.id));
create policy visible on public.email_threads for select to authenticated,replyflow_runtime using (rf_private.my_role(org_id) in ('ADMIN','MANAGER') or (rf_private.my_role(org_id)='EMPLOYEE' and assigned_to=(select auth.uid())));
create policy visible on public.emails for select to authenticated,replyflow_runtime using (exists(select 1 from public.email_threads t where t.id=thread_id));
create policy visible on public.inquiry_classifications for select to authenticated,replyflow_runtime using (exists(select 1 from public.email_threads t where t.id=thread_id));
create policy visible on public.extracted_requirements for select to authenticated,replyflow_runtime using (exists(select 1 from public.email_threads t where t.id=thread_id));
create policy visible on public.response_drafts for select to authenticated,replyflow_runtime using (exists(select 1 from public.email_threads t where t.id=thread_id));
create policy visible on public.approval_history for select to authenticated,replyflow_runtime using (exists(select 1 from public.email_threads t where t.id=thread_id));
create policy visible on public.follow_ups for select to authenticated,replyflow_runtime using (exists(select 1 from public.email_threads t where t.id=thread_id));
create policy visible on public.knowledge_documents for select to authenticated,replyflow_runtime using (rf_private.my_role(org_id) is not null);
create policy visible on public.knowledge_document_versions for select to authenticated,replyflow_runtime using (rf_private.my_role(org_id) in ('ADMIN','MANAGER') or (rf_private.my_role(org_id) is not null and state='Approved'));
create policy visible on public.evaluation_runs for select to authenticated,replyflow_runtime using (rf_private.my_role(org_id) in ('ADMIN','MANAGER'));
create policy visible on public.evaluation_results for select to authenticated,replyflow_runtime using (rf_private.my_role(org_id) in ('ADMIN','MANAGER'));
create policy visible on public.audit_logs for select to authenticated,replyflow_runtime using (rf_private.my_role(org_id) in ('ADMIN','MANAGER'));
create policy visible on public.integration_settings for select to authenticated,replyflow_runtime using (rf_private.my_role(org_id) is not null);

grant update(name) on public.organizations to replyflow_runtime;
create policy backend_update on public.organizations for update to replyflow_runtime
 using (rf_private.my_role(id)='ADMIN') with check (rf_private.my_role(id)='ADMIN');

grant insert on public.profiles to replyflow_runtime;
create policy backend_insert on public.profiles for insert to replyflow_runtime
 with check (id=(select auth.uid()));

grant update(display_name) on public.profiles to replyflow_runtime;
create policy backend_update on public.profiles for update to replyflow_runtime
 using (id=(select auth.uid())) with check (id=(select auth.uid()));

grant insert on public.organization_members to replyflow_runtime;
create policy backend_insert on public.organization_members for insert to replyflow_runtime
 with check (rf_private.my_role(org_id)='ADMIN' and user_id<>(select auth.uid()));

grant update(role,active) on public.organization_members to replyflow_runtime;
create policy backend_update on public.organization_members for update to replyflow_runtime
 using (rf_private.my_role(org_id)='ADMIN' and user_id<>(select auth.uid())) with check (rf_private.my_role(org_id)='ADMIN' and user_id<>(select auth.uid()));

grant update(snapshot,status,revision,sensitive) on public.email_threads to replyflow_runtime;
create policy backend_update on public.email_threads for update to replyflow_runtime
 using (rf_private.my_role(org_id) in ('ADMIN','MANAGER') or (rf_private.my_role(org_id)='EMPLOYEE' and assigned_to=(select auth.uid()))) with check (rf_private.my_role(org_id) in ('ADMIN','MANAGER') or (rf_private.my_role(org_id)='EMPLOYEE' and assigned_to=(select auth.uid())) and (status<>'Approved' or not sensitive or rf_private.my_role(org_id)='MANAGER'));

create function rf_private.protect_thread() returns trigger language plpgsql set search_path='' as $$
begin
 if old.sensitive and not new.sensitive then raise exception 'Sensitivity is permanent'; end if;
 if new.snapshot->>'status' is distinct from new.status or (new.snapshot->>'version')::int is distinct from new.revision
 or new.revision<>old.revision+1 then raise exception 'Invalid snapshot revision'; end if;
 if new.status='Approved' and old.status<>'Approved' and not exists(
 select 1 from public.approval_history a where a.thread_id=old.id and a.revision=new.revision and a.decision='approve' and a.reviewer=auth.uid()
 ) then raise exception 'Approval required'; end if;
 return new;
end $$;
revoke all on function rf_private.protect_thread() from public;
create trigger validate_transition before update on public.email_threads for each row execute function rf_private.protect_thread();

grant insert on public.response_drafts to replyflow_runtime;
create policy backend_insert on public.response_drafts for insert to replyflow_runtime
 with check (exists(select 1 from public.email_threads t where t.id=thread_id));

grant insert on public.approval_history to replyflow_runtime;
create policy backend_insert on public.approval_history for insert to replyflow_runtime
 with check (reviewer=(select auth.uid()) and exists(select 1 from public.email_threads t where t.id=thread_id and t.revision+1=approval_history.revision and (not t.sensitive or rf_private.my_role(t.org_id)='MANAGER')));

grant insert on public.follow_ups to replyflow_runtime;
create policy backend_insert on public.follow_ups for insert to replyflow_runtime
 with check (exists(select 1 from public.email_threads t where t.id=thread_id));

grant update(status,due_at) on public.follow_ups to replyflow_runtime;
create policy backend_update on public.follow_ups for update to replyflow_runtime
 using (exists(select 1 from public.email_threads t where t.id=thread_id)) with check (exists(select 1 from public.email_threads t where t.id=thread_id));

grant insert on public.knowledge_document_versions to replyflow_runtime;
create policy backend_insert on public.knowledge_document_versions for insert to replyflow_runtime
 with check (rf_private.my_role(org_id) in ('ADMIN','MANAGER') and state='Draft');

grant insert on public.evaluation_runs to replyflow_runtime;
create policy backend_insert on public.evaluation_runs for insert to replyflow_runtime
 with check (rf_private.my_role(org_id) in ('ADMIN','MANAGER') and actor=(select auth.uid()));

grant insert on public.evaluation_results to replyflow_runtime;
create policy backend_insert on public.evaluation_results for insert to replyflow_runtime
 with check (rf_private.my_role(org_id) in ('ADMIN','MANAGER'));

grant insert on public.audit_logs to replyflow_runtime;
create policy backend_insert on public.audit_logs for insert to replyflow_runtime
 with check (rf_private.my_role(org_id) is not null and actor=(select auth.uid()));
