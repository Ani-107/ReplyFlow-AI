create schema if not exists extensions;
create extension if not exists vector with schema extensions;
grant usage on schema extensions to replyflow_runtime;
grant insert on public.knowledge_documents to replyflow_runtime;
create policy create_doc on public.knowledge_documents for insert to replyflow_runtime
 with check (rf_private.my_role(org_id) in ('MANAGER','ADMIN'));
create policy publish on public.knowledge_document_versions for insert to replyflow_runtime
 with check (rf_private.my_role(org_id) in ('MANAGER','ADMIN') and state='Approved');

create table public.document_ingestion_jobs(
 org_id uuid not null, code text not null, version int not null, status text not null,
 expires text, indexed text, actor uuid not null, primary key(org_id,code,version),
 foreign key(org_id,code) references public.knowledge_documents(org_id,code));
create table public.knowledge_chunks(
 org_id uuid not null, code text not null, version int not null, chunk_id text not null,
 position int not null, heading text not null, content text not null, digest text not null,
 model text not null, dims int not null, embedding extensions.vector not null,
 created_at timestamptz default now(), primary key(org_id,chunk_id),
 foreign key(org_id,code,version) references public.document_ingestion_jobs,
 check(extensions.vector_dims(embedding)=dims),
 keywords tsvector generated always as (to_tsvector('english',heading||' '||content)) stored);
create index knowledge_fts on public.knowledge_chunks using gin(keywords);
create table public.retrieval_logs(
 org_id uuid references public.organizations not null, actor uuid not null,
 started double precision not null, latency real not null, hits int not null, tokens int not null);
alter table public.retrieval_logs enable row level security;
revoke all on public.retrieval_logs from public,anon,authenticated;
grant select,insert on public.retrieval_logs to replyflow_runtime;
create policy own on public.retrieval_logs to replyflow_runtime using
 (actor=(select auth.uid()) and rf_private.my_role(org_id) is not null);
do $$
declare t text;
begin
 foreach t in array array['document_ingestion_jobs','knowledge_chunks'] loop
 execute format('alter table public.%I enable row level security',t);
 execute format('revoke all on public.%I from public,anon,authenticated',t);
 execute format('grant select,insert,update,delete on public.%I to replyflow_runtime',t);
 execute format('create policy manage on public.%I to replyflow_runtime using (rf_private.my_role(org_id) in (''ADMIN'',''MANAGER''))',t);
 execute format('create policy read_index on public.%I for select to replyflow_runtime using (rf_private.my_role(org_id) is not null and exists(select 1 from public.knowledge_documents d join public.knowledge_document_versions v on d.id=v.document_id and d.org_id=v.org_id where d.org_id=%I.org_id and d.code=%I.code and v.version=%I.version and v.state=''Approved''))',t,t,t,t);
 end loop;
end $$;
