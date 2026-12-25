create schema rf_private;
revoke all on schema rf_private from public;
create role replyflow_runtime nologin nosuperuser nobypassrls;
grant usage on schema public, auth, rf_private to replyflow_runtime;
grant usage on schema rf_private to authenticated;
grant execute on function auth.uid() to replyflow_runtime;

create function rf_private.stamp() returns trigger language plpgsql set search_path='' as $$
begin new.updated_at=clock_timestamp(); return new; end $$;
revoke all on function rf_private.stamp() from public;

create table public.organizations (
 id uuid primary key default gen_random_uuid(),
 created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
 slug text not null unique, name text not null check(length(trim(name)) between 1 and 100)
);
alter table public.organizations enable row level security;
revoke all on public.organizations from public, anon, authenticated;
grant select on public.organizations to authenticated,replyflow_runtime;
create trigger touch before update on public.organizations for each row execute function rf_private.stamp();

create table public.profiles (
 id uuid primary key references auth.users(id),
 created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
 display_name text not null check(length(trim(display_name)) between 1 and 80)
);
alter table public.profiles enable row level security;
revoke all on public.profiles from public, anon, authenticated;
grant select on public.profiles to authenticated,replyflow_runtime;
create trigger touch before update on public.profiles for each row execute function rf_private.stamp();

create table public.organization_members (
 id uuid primary key default gen_random_uuid(),
 created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
 org_id uuid not null references public.organizations(id), unique(org_id,id),
 user_id uuid not null references public.profiles(id),
 role text not null check(role in ('ADMIN','MANAGER','EMPLOYEE')), active boolean not null default true,
 unique(org_id,user_id)
);
alter table public.organization_members enable row level security;
revoke all on public.organization_members from public, anon, authenticated;
grant select on public.organization_members to authenticated,replyflow_runtime;
create trigger touch before update on public.organization_members for each row execute function rf_private.stamp();

create table public.customers (
 id uuid primary key default gen_random_uuid(),
 created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
 org_id uuid not null references public.organizations(id), unique(org_id,id),
 external_id text not null, name text not null, address text not null, unique(org_id,external_id), unique(org_id,address)
);
alter table public.customers enable row level security;
revoke all on public.customers from public, anon, authenticated;
grant select on public.customers to authenticated,replyflow_runtime;
create trigger touch before update on public.customers for each row execute function rf_private.stamp();

create table public.email_threads (
 id uuid primary key default gen_random_uuid(),
 created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
 org_id uuid not null references public.organizations(id), unique(org_id,id),
 customer_id uuid not null, external_id text not null, local_id int not null check(local_id>0),
 assigned_to uuid, sensitive boolean not null default false,
 status text not null check(status in ('New','In review','Escalated','Closed','Approved','Rejected')),
 revision integer not null check(revision>0), snapshot jsonb not null,
 unique(org_id,external_id), unique(org_id,local_id),
 foreign key(org_id,customer_id) references public.customers(org_id,id),
 foreign key(org_id,assigned_to) references public.organization_members(org_id,user_id)
);
alter table public.email_threads enable row level security;
revoke all on public.email_threads from public, anon, authenticated;
grant select on public.email_threads to authenticated,replyflow_runtime;
create trigger touch before update on public.email_threads for each row execute function rf_private.stamp();

create table public.emails (
 id uuid primary key default gen_random_uuid(),
 created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
 org_id uuid not null references public.organizations(id), unique(org_id,id),
 thread_id uuid not null, foreign key(org_id,thread_id) references public.email_threads(org_id,id),
 external_id text not null, subject text not null, body text not null,
 sender text not null check(sender in ('business','customer')), received_at timestamptz not null,
 is_primary boolean not null, unique(org_id,external_id)
);
alter table public.emails enable row level security;
revoke all on public.emails from public, anon, authenticated;
grant select on public.emails to authenticated,replyflow_runtime;
create trigger touch before update on public.emails for each row execute function rf_private.stamp();

create table public.inquiry_classifications (
 id uuid primary key default gen_random_uuid(),
 created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
 org_id uuid not null references public.organizations(id), unique(org_id,id),
 thread_id uuid not null, foreign key(org_id,thread_id) references public.email_threads(org_id,id),
 category text not null, simulated boolean not null default true check(simulated), unique(org_id,thread_id)
);
alter table public.inquiry_classifications enable row level security;
revoke all on public.inquiry_classifications from public, anon, authenticated;
grant select on public.inquiry_classifications to authenticated,replyflow_runtime;
create trigger touch before update on public.inquiry_classifications for each row execute function rf_private.stamp();

create table public.extracted_requirements (
 id uuid primary key default gen_random_uuid(),
 created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
 org_id uuid not null references public.organizations(id), unique(org_id,id),
 thread_id uuid not null, foreign key(org_id,thread_id) references public.email_threads(org_id,id),
 fields jsonb not null, unique(org_id,thread_id)
);
alter table public.extracted_requirements enable row level security;
revoke all on public.extracted_requirements from public, anon, authenticated;
grant select on public.extracted_requirements to authenticated,replyflow_runtime;
create trigger touch before update on public.extracted_requirements for each row execute function rf_private.stamp();

create table public.response_drafts (
 id uuid primary key default gen_random_uuid(),
 created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
 org_id uuid not null references public.organizations(id), unique(org_id,id),
 thread_id uuid not null, foreign key(org_id,thread_id) references public.email_threads(org_id,id),
 revision integer not null check(revision>0), body text not null, unique(org_id,thread_id,revision)
);
alter table public.response_drafts enable row level security;
revoke all on public.response_drafts from public, anon, authenticated;
grant select on public.response_drafts to authenticated,replyflow_runtime;
create trigger touch before update on public.response_drafts for each row execute function rf_private.stamp();

create table public.approval_history (
 id uuid primary key default gen_random_uuid(),
 created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
 org_id uuid not null references public.organizations(id), unique(org_id,id),
 thread_id uuid not null, foreign key(org_id,thread_id) references public.email_threads(org_id,id),
 revision integer not null, reviewer uuid not null, decision text not null check(decision in ('approve','reject')),
 simulated boolean not null default true check(simulated), unique(org_id,thread_id,revision),
 foreign key(org_id,thread_id,revision) references public.response_drafts(org_id,thread_id,revision),
 foreign key(org_id,reviewer) references public.organization_members(org_id,user_id)
);
alter table public.approval_history enable row level security;
revoke all on public.approval_history from public, anon, authenticated;
grant select on public.approval_history to authenticated,replyflow_runtime;
create trigger touch before update on public.approval_history for each row execute function rf_private.stamp();

create table public.follow_ups (
 id uuid primary key default gen_random_uuid(),
 created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
 org_id uuid not null references public.organizations(id), unique(org_id,id),
 thread_id uuid not null, foreign key(org_id,thread_id) references public.email_threads(org_id,id),
 due_at timestamptz not null, status text not null check(status in ('scheduled','cancelled')), unique(org_id,thread_id)
);
alter table public.follow_ups enable row level security;
revoke all on public.follow_ups from public, anon, authenticated;
grant select on public.follow_ups to authenticated,replyflow_runtime;
create trigger touch before update on public.follow_ups for each row execute function rf_private.stamp();

create table public.knowledge_documents (
 id uuid primary key default gen_random_uuid(),
 created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
 org_id uuid not null references public.organizations(id), unique(org_id,id),
 code text not null, title text not null, section text not null, unique(org_id,code)
);
alter table public.knowledge_documents enable row level security;
revoke all on public.knowledge_documents from public, anon, authenticated;
grant select on public.knowledge_documents to authenticated,replyflow_runtime;
create trigger touch before update on public.knowledge_documents for each row execute function rf_private.stamp();

create table public.knowledge_document_versions (
 id uuid primary key default gen_random_uuid(),
 created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
 org_id uuid not null references public.organizations(id), unique(org_id,id),
 document_id uuid not null, version integer not null check(version>0), body text not null check(length(trim(body))>0),
 author text not null, state text not null check(state in ('Approved','Draft')), effective date,
 check((state='Approved')=(effective is not null)), unique(org_id,document_id,version),
 foreign key(org_id,document_id) references public.knowledge_documents(org_id,id)
);
alter table public.knowledge_document_versions enable row level security;
revoke all on public.knowledge_document_versions from public, anon, authenticated;
grant select on public.knowledge_document_versions to authenticated,replyflow_runtime;
create trigger touch before update on public.knowledge_document_versions for each row execute function rf_private.stamp();

create table public.evaluation_runs (
 id uuid primary key default gen_random_uuid(),
 created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
 org_id uuid not null references public.organizations(id), unique(org_id,id),
 kind text not null check(kind='fixture_checks'), actor uuid not null,
 foreign key(org_id,actor) references public.organization_members(org_id,user_id)
);
alter table public.evaluation_runs enable row level security;
revoke all on public.evaluation_runs from public, anon, authenticated;
grant select on public.evaluation_runs to authenticated,replyflow_runtime;
create trigger touch before update on public.evaluation_runs for each row execute function rf_private.stamp();

create table public.evaluation_results (
 id uuid primary key default gen_random_uuid(),
 created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
 org_id uuid not null references public.organizations(id), unique(org_id,id),
 run_id uuid not null, metric text not null, passed integer not null check(passed>=0), total integer not null check(total>=passed),
 unique(org_id,run_id,metric), foreign key(org_id,run_id) references public.evaluation_runs(org_id,id)
);
alter table public.evaluation_results enable row level security;
revoke all on public.evaluation_results from public, anon, authenticated;
grant select on public.evaluation_results to authenticated,replyflow_runtime;
create trigger touch before update on public.evaluation_results for each row execute function rf_private.stamp();

create table public.audit_logs (
 id uuid primary key default gen_random_uuid(),
 created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
 org_id uuid not null references public.organizations(id), unique(org_id,id),
 actor uuid not null, action text not null, target text not null, revision integer,
 foreign key(org_id,actor) references public.organization_members(org_id,user_id)
);
alter table public.audit_logs enable row level security;
revoke all on public.audit_logs from public, anon, authenticated;
grant select on public.audit_logs to authenticated,replyflow_runtime;
create trigger touch before update on public.audit_logs for each row execute function rf_private.stamp();

create table public.integration_settings (
 id uuid primary key default gen_random_uuid(),
 created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
 org_id uuid not null references public.organizations(id), unique(org_id,id),
 provider text not null check(provider in ('Gmail','OpenAI','Supabase')), enabled boolean not null,
 check(provider='Supabase' or not enabled), unique(org_id,provider)
);
alter table public.integration_settings enable row level security;
revoke all on public.integration_settings from public, anon, authenticated;
grant select on public.integration_settings to authenticated,replyflow_runtime;
create trigger touch before update on public.integration_settings for each row execute function rf_private.stamp();

create index members_user on public.organization_members(user_id,org_id) where active;
create index inbox_owner on public.email_threads(org_id,assigned_to,status);
create index inbox_customer on public.email_threads(org_id,customer_id);
create index conversation_order on public.emails(org_id,thread_id,received_at);
create unique index latest_input on public.emails(org_id,thread_id) where is_primary;
create unique index one_approval on public.approval_history(org_id,thread_id) where decision='approve';
create index decision_actor on public.approval_history(org_id,reviewer);
create index pending_tasks on public.follow_ups(org_id,due_at) where status='scheduled';
create index activity on public.audit_logs(org_id,created_at desc);
create index activity_actor on public.audit_logs(org_id,actor);
create index checks_actor on public.evaluation_runs(org_id,actor);
