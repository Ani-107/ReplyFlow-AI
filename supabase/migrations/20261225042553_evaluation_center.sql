create table public.evaluation_reports(
 org_id uuid not null, id uuid not null, actor uuid not null, created text not null,
 summary jsonb not null, payload jsonb not null, primary key(org_id,id),
 foreign key(org_id,actor) references public.organization_members(org_id,user_id)
);
create table public.evaluation_reviews(
 org_id uuid not null, report_id uuid not null, actor uuid not null, created text not null,
 item text not null, revision integer not null check(revision>0), decision text not null,
 primary key(org_id,report_id,item,revision),
 foreign key(org_id,actor) references public.organization_members(org_id,user_id),
 foreign key(org_id,report_id) references public.evaluation_reports(org_id,id)
);

alter table public.evaluation_reports enable row level security;
revoke all on public.evaluation_reports from public, anon, authenticated;
grant select,insert on public.evaluation_reports to replyflow_runtime;
create policy read_managers on public.evaluation_reports for select to replyflow_runtime using (rf_private.my_role(org_id) in ('ADMIN','MANAGER'));
create policy write_managers on public.evaluation_reports for insert to replyflow_runtime with check(actor=(select auth.uid()) and rf_private.my_role(org_id) in ('ADMIN','MANAGER'));

alter table public.evaluation_reviews enable row level security;
revoke all on public.evaluation_reviews from public, anon, authenticated;
grant select,insert on public.evaluation_reviews to replyflow_runtime;
create policy read_managers on public.evaluation_reviews for select to replyflow_runtime using (rf_private.my_role(org_id) in ('ADMIN','MANAGER'));
create policy write_managers on public.evaluation_reviews for insert to replyflow_runtime with check(actor=(select auth.uid()) and rf_private.my_role(org_id) in ('ADMIN','MANAGER'));
