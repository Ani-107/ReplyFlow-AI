create table public.ai_runs (
 id uuid primary key default gen_random_uuid(), org_id uuid not null references public.organizations,
 thread_id uuid not null, actor uuid not null, request_key text not null,
 started double precision not null, status text not null check(status in ('pending','validated','failed','stale')),
 metadata jsonb not null, result jsonb,
 created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
 foreign key(org_id,thread_id) references public.email_threads(org_id,id),
 foreign key(org_id,actor) references public.organization_members(org_id,user_id),
 check ((status='validated')=(result is not null))
);
create unique index ai_unique_job on public.ai_runs(org_id,thread_id,request_key) where status in ('pending','validated');
create index ai_actor_time on public.ai_runs(org_id,actor,started);
create index ai_thread_time on public.ai_runs(org_id,thread_id,started);
create trigger touch before update on public.ai_runs for each row execute function rf_private.stamp();
alter table public.ai_runs enable row level security;
revoke all on public.ai_runs from public,anon,authenticated;
grant select,insert,update(status,metadata,result) on public.ai_runs to replyflow_runtime;
create policy visible on public.ai_runs for select to replyflow_runtime using
 (exists(select 1 from public.email_threads t where t.id=thread_id));
create policy reserve on public.ai_runs for insert to replyflow_runtime with check
 (actor=(select auth.uid()) and status='pending' and exists(select 1 from public.email_threads t where t.id=thread_id));
create policy complete on public.ai_runs for update to replyflow_runtime using
 (actor=(select auth.uid()) and status='pending' and exists(select 1 from public.email_threads t where t.id=thread_id))
 with check(actor=(select auth.uid()) and status in ('validated','failed','stale'));
grant update(category,simulated) on public.inquiry_classifications to replyflow_runtime;
grant update(fields) on public.extracted_requirements to replyflow_runtime;
create policy save_classification on public.inquiry_classifications for update to replyflow_runtime
 using(exists(select 1 from public.email_threads t where t.id=thread_id))
 with check(exists(select 1 from public.email_threads t where t.id=thread_id));
create policy save_requirements on public.extracted_requirements for update to replyflow_runtime
 using(exists(select 1 from public.email_threads t where t.id=thread_id))
 with check(exists(select 1 from public.email_threads t where t.id=thread_id));
alter table public.inquiry_classifications drop constraint inquiry_classifications_simulated_check;
