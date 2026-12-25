create table public.workflow_events(
 org_id uuid not null, thread_id uuid not null, revision int not null check(revision>0),
 actor uuid not null, recorded timestamptz not null default now(), payload jsonb not null,
 primary key(org_id,thread_id,revision),
 foreign key(org_id,thread_id) references public.email_threads(org_id,id),
 check(payload->>'state' in ('RECEIVED','ANALYZING','DRAFT_GENERATED','VALIDATION_PENDING','VALIDATION_FAILED','AWAITING_EMPLOYEE_REVIEW','AWAITING_MANAGER_REVIEW','EDIT_REQUESTED','REJECTED','APPROVED','READY_TO_SEND','APPROVAL_INVALIDATED','CLOSED')),
 check(payload->>'action'<>'approve' or (payload->>'state'='APPROVED' and payload->'assessment'->>'blocked'='false' and payload->'checks' @> (payload->'assessment'->'checks'))));
create index review_time on public.workflow_events(org_id,recorded);
alter table public.workflow_events enable row level security;
revoke all on public.workflow_events from public,authenticated,anon;
grant select,insert on public.workflow_events to replyflow_runtime;
create policy review_read on public.workflow_events for select to replyflow_runtime using
 (exists(select 1 from public.email_threads t where t.id=thread_id));
create policy review_record on public.workflow_events for insert to replyflow_runtime with check
 (actor=(select auth.uid()) and exists(select 1 from public.email_threads t where t.id=thread_id and
 (rf_private.my_role(t.org_id) in ('ADMIN','MANAGER') or t.assigned_to=auth.uid())) and
 (payload->>'action'<>'approve' or payload->'assessment'->>'reviewer'='EMPLOYEE' or rf_private.my_role(org_id)='MANAGER'));
create table public.organization_approval_policies(org_id uuid references public.organizations, version int, actor uuid not null,
 payload jsonb not null, recorded timestamptz default now(),primary key(org_id,version));
alter table public.organization_approval_policies enable row level security;
revoke all on public.organization_approval_policies from public,anon,authenticated;
grant select,insert on public.organization_approval_policies to replyflow_runtime;
create policy member on public.organization_approval_policies for select to replyflow_runtime using (rf_private.my_role(org_id) is not null);
create policy configure on public.organization_approval_policies for insert to replyflow_runtime with check
 (actor=auth.uid() and rf_private.my_role(org_id)='ADMIN');
