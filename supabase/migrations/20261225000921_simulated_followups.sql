create table public.follow_up_policies (
 org_id uuid not null references public.organizations(id),
 actor uuid not null, session_key text not null, item text not null, thread_id uuid,
 simulated boolean not null default true check(simulated),
 payload jsonb not null, recorded timestamptz not null default now(),
 primary key(org_id,session_key,item),
 foreign key(org_id,thread_id) references public.email_threads(org_id,id)
);
alter table public.follow_up_policies enable row level security;
revoke all on public.follow_up_policies from public,anon,authenticated;
grant select,insert,update on public.follow_up_policies to replyflow_runtime;
create policy scoped on public.follow_up_policies for select to replyflow_runtime using (rf_private.my_role(org_id) is not null);
create policy store on public.follow_up_policies for insert to replyflow_runtime with check (rf_private.my_role(org_id) in ('ADMIN','MANAGER') and actor=(select auth.uid()));
create policy revise on public.follow_up_policies for update to replyflow_runtime using (rf_private.my_role(org_id) in ('ADMIN','MANAGER')) with check (rf_private.my_role(org_id) in ('ADMIN','MANAGER') and actor=(select auth.uid()));
create table public.follow_up_rules (
 org_id uuid not null references public.organizations(id),
 actor uuid not null, session_key text not null, item text not null, thread_id uuid,
 simulated boolean not null default true check(simulated),
 payload jsonb not null, recorded timestamptz not null default now(),
 primary key(org_id,session_key,item),
 foreign key(org_id,thread_id) references public.email_threads(org_id,id)
);
alter table public.follow_up_rules enable row level security;
revoke all on public.follow_up_rules from public,anon,authenticated;
grant select,insert,update on public.follow_up_rules to replyflow_runtime;
create policy scoped on public.follow_up_rules for select to replyflow_runtime using (rf_private.my_role(org_id) is not null);
create policy store on public.follow_up_rules for insert to replyflow_runtime with check (rf_private.my_role(org_id) in ('ADMIN','MANAGER') and actor=(select auth.uid()));
create policy revise on public.follow_up_rules for update to replyflow_runtime using (rf_private.my_role(org_id) in ('ADMIN','MANAGER')) with check (rf_private.my_role(org_id) in ('ADMIN','MANAGER') and actor=(select auth.uid()));
create table public.simulation_sessions (
 org_id uuid not null references public.organizations(id),
 actor uuid not null, session_key text not null, item text not null, thread_id uuid,
 simulated boolean not null default true check(simulated),
 payload jsonb not null, recorded timestamptz not null default now(),
 primary key(org_id,session_key,item),
 foreign key(org_id,thread_id) references public.email_threads(org_id,id)
);
alter table public.simulation_sessions enable row level security;
revoke all on public.simulation_sessions from public,anon,authenticated;
grant select,insert,update on public.simulation_sessions to replyflow_runtime;
create policy scoped on public.simulation_sessions for select to replyflow_runtime using (actor=(select auth.uid()) and rf_private.my_role(org_id) is not null);
create policy store on public.simulation_sessions for insert to replyflow_runtime with check (actor=(select auth.uid()) and rf_private.my_role(org_id) is not null and actor=(select auth.uid()));
create policy revise on public.simulation_sessions for update to replyflow_runtime using (actor=(select auth.uid()) and rf_private.my_role(org_id) is not null) with check (actor=(select auth.uid()) and rf_private.my_role(org_id) is not null and actor=(select auth.uid()));
create table public.follow_up_schedules (
 org_id uuid not null references public.organizations(id),
 actor uuid not null, session_key text not null, item text not null, thread_id uuid,
 simulated boolean not null default true check(simulated),
 payload jsonb not null, recorded timestamptz not null default now(),
 primary key(org_id,session_key,item),
 foreign key(org_id,thread_id) references public.email_threads(org_id,id),
 attempt int generated always as ((payload->>'attempt')::int) stored check(attempt between 1 and 5),
 status text generated always as (payload->>'status') stored,
 approval_reference text generated always as (payload->'approval'->>'id') stored,
 cancellation_reason text generated always as (payload->>'reason') stored,
 policy_version int generated always as ((payload->>'policy')::int) stored,
 last_outgoing text generated always as (payload->>'last') stored
);
alter table public.follow_up_schedules enable row level security;
revoke all on public.follow_up_schedules from public,anon,authenticated;
grant select,insert,update on public.follow_up_schedules to replyflow_runtime;
create policy scoped on public.follow_up_schedules for select to replyflow_runtime using (actor=(select auth.uid()) and rf_private.my_role(org_id) is not null);
create policy store on public.follow_up_schedules for insert to replyflow_runtime with check (actor=(select auth.uid()) and rf_private.my_role(org_id) is not null and actor=(select auth.uid()));
create policy revise on public.follow_up_schedules for update to replyflow_runtime using (actor=(select auth.uid()) and rf_private.my_role(org_id) is not null) with check (actor=(select auth.uid()) and rf_private.my_role(org_id) is not null and actor=(select auth.uid()));
create table public.follow_up_attempts (
 org_id uuid not null references public.organizations(id),
 actor uuid not null, session_key text not null, item text not null, thread_id uuid,
 simulated boolean not null default true check(simulated),
 payload jsonb not null, recorded timestamptz not null default now(),
 primary key(org_id,session_key,item),
 foreign key(org_id,thread_id) references public.email_threads(org_id,id)
);
alter table public.follow_up_attempts enable row level security;
revoke all on public.follow_up_attempts from public,anon,authenticated;
grant select,insert on public.follow_up_attempts to replyflow_runtime;
create policy scoped on public.follow_up_attempts for select to replyflow_runtime using (actor=(select auth.uid()) and rf_private.my_role(org_id) is not null);
create policy store on public.follow_up_attempts for insert to replyflow_runtime with check (actor=(select auth.uid()) and rf_private.my_role(org_id) is not null and actor=(select auth.uid()));

create table public.follow_up_drafts (
 org_id uuid not null references public.organizations(id),
 actor uuid not null, session_key text not null, item text not null, thread_id uuid,
 simulated boolean not null default true check(simulated),
 payload jsonb not null, recorded timestamptz not null default now(),
 primary key(org_id,session_key,item),
 foreign key(org_id,thread_id) references public.email_threads(org_id,id)
);
alter table public.follow_up_drafts enable row level security;
revoke all on public.follow_up_drafts from public,anon,authenticated;
grant select,insert on public.follow_up_drafts to replyflow_runtime;
create policy scoped on public.follow_up_drafts for select to replyflow_runtime using (actor=(select auth.uid()) and rf_private.my_role(org_id) is not null);
create policy store on public.follow_up_drafts for insert to replyflow_runtime with check (actor=(select auth.uid()) and rf_private.my_role(org_id) is not null and actor=(select auth.uid()));

create table public.follow_up_events (
 org_id uuid not null references public.organizations(id),
 actor uuid not null, session_key text not null, item text not null, thread_id uuid,
 simulated boolean not null default true check(simulated),
 payload jsonb not null, recorded timestamptz not null default now(),
 primary key(org_id,session_key,item),
 foreign key(org_id,thread_id) references public.email_threads(org_id,id)
);
alter table public.follow_up_events enable row level security;
revoke all on public.follow_up_events from public,anon,authenticated;
grant select,insert on public.follow_up_events to replyflow_runtime;
create policy scoped on public.follow_up_events for select to replyflow_runtime using (actor=(select auth.uid()) and rf_private.my_role(org_id) is not null);
create policy store on public.follow_up_events for insert to replyflow_runtime with check (actor=(select auth.uid()) and rf_private.my_role(org_id) is not null and actor=(select auth.uid()));

create table public.scheduler_jobs (
 org_id uuid not null references public.organizations(id),
 actor uuid not null, session_key text not null, item text not null, thread_id uuid,
 simulated boolean not null default true check(simulated),
 payload jsonb not null, recorded timestamptz not null default now(),
 primary key(org_id,session_key,item),
 foreign key(org_id,thread_id) references public.email_threads(org_id,id), due_at timestamptz, retries integer not null default 0 check(retries between 0 and 3)
);
alter table public.scheduler_jobs enable row level security;
revoke all on public.scheduler_jobs from public,anon,authenticated;
grant select,insert,update on public.scheduler_jobs to replyflow_runtime;
create policy scoped on public.scheduler_jobs for select to replyflow_runtime using (actor=(select auth.uid()) and rf_private.my_role(org_id) is not null);
create policy store on public.scheduler_jobs for insert to replyflow_runtime with check (actor=(select auth.uid()) and rf_private.my_role(org_id) is not null and actor=(select auth.uid()));
create policy revise on public.scheduler_jobs for update to replyflow_runtime using (actor=(select auth.uid()) and rf_private.my_role(org_id) is not null) with check (actor=(select auth.uid()) and rf_private.my_role(org_id) is not null and actor=(select auth.uid()));
create table public.scheduler_execution_logs (
 org_id uuid not null references public.organizations(id),
 actor uuid not null, session_key text not null, item text not null, thread_id uuid,
 simulated boolean not null default true check(simulated),
 payload jsonb not null, recorded timestamptz not null default now(),
 primary key(org_id,session_key,item),
 foreign key(org_id,thread_id) references public.email_threads(org_id,id)
);
alter table public.scheduler_execution_logs enable row level security;
revoke all on public.scheduler_execution_logs from public,anon,authenticated;
grant select,insert on public.scheduler_execution_logs to replyflow_runtime;
create policy scoped on public.scheduler_execution_logs for select to replyflow_runtime using (actor=(select auth.uid()) and rf_private.my_role(org_id) is not null);
create policy store on public.scheduler_execution_logs for insert to replyflow_runtime with check (actor=(select auth.uid()) and rf_private.my_role(org_id) is not null and actor=(select auth.uid()));

create table public.customer_contact_preferences (
 org_id uuid not null references public.organizations(id),
 actor uuid not null, session_key text not null, item text not null, thread_id uuid,
 simulated boolean not null default true check(simulated),
 payload jsonb not null, recorded timestamptz not null default now(),
 primary key(org_id,session_key,item),
 foreign key(org_id,thread_id) references public.email_threads(org_id,id)
);
alter table public.customer_contact_preferences enable row level security;
revoke all on public.customer_contact_preferences from public,anon,authenticated;
grant select,insert,update on public.customer_contact_preferences to replyflow_runtime;
create policy scoped on public.customer_contact_preferences for select to replyflow_runtime using (actor=(select auth.uid()) and rf_private.my_role(org_id) is not null);
create policy store on public.customer_contact_preferences for insert to replyflow_runtime with check (actor=(select auth.uid()) and rf_private.my_role(org_id) is not null and actor=(select auth.uid()));
create policy revise on public.customer_contact_preferences for update to replyflow_runtime using (actor=(select auth.uid()) and rf_private.my_role(org_id) is not null) with check (actor=(select auth.uid()) and rf_private.my_role(org_id) is not null and actor=(select auth.uid()));
create index due_simulations on public.scheduler_jobs(org_id,actor,session_key,due_at);
