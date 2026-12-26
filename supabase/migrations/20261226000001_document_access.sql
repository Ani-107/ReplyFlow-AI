-- Existing guidance is shared with employees. Only a database administrator
-- can narrow the role list. This policy restricts even the manager read policy.
alter table public.knowledge_documents add column reader_roles text[] not null
    default array['EMPLOYEE','MANAGER','ADMIN']::text[]
    check (reader_roles <@ array['EMPLOYEE','MANAGER','ADMIN']::text[]
           and 'ADMIN'=any(reader_roles) and array_position(reader_roles,null) is null);

create policy document_scope on public.knowledge_documents as restrictive
    for select to authenticated,replyflow_runtime
    using (rf_private.my_role(org_id)=any(reader_roles));

create policy version_scope on public.knowledge_document_versions as restrictive
    for select to authenticated,replyflow_runtime
    using (exists(select 1 from public.knowledge_documents d
        where d.org_id=knowledge_document_versions.org_id and d.id=knowledge_document_versions.document_id));

create policy chunk_scope on public.knowledge_chunks as restrictive
    for select to replyflow_runtime
    using (exists(select 1 from public.knowledge_documents d
        where d.org_id=knowledge_chunks.org_id and d.code=knowledge_chunks.code));

create policy ingestion_scope on public.document_ingestion_jobs as restrictive
    for select to replyflow_runtime
    using (exists(select 1 from public.knowledge_documents d
        where d.org_id=document_ingestion_jobs.org_id and d.code=document_ingestion_jobs.code));
