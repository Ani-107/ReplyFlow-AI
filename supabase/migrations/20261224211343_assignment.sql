grant update(assigned_to) on public.email_threads to replyflow_runtime;
create function rf_private.check_assignment() returns trigger language plpgsql set search_path='' as $$
begin
 if new.assigned_to is distinct from old.assigned_to and
 (rf_private.my_role(old.org_id) is distinct from 'ADMIN' or not exists(
 select 1 from public.organization_members m where m.org_id=old.org_id and m.user_id=new.assigned_to and m.active))
 then raise exception 'Invalid assignment'; end if;
 return new;
end $$;
revoke all on function rf_private.check_assignment() from public;
create trigger guard_assignment before update of assigned_to on public.email_threads for each row execute function rf_private.check_assignment();

-- An approved reply is unique per inbound cycle. Simulated inbound replies advance the cycle.
alter table public.approval_history add column cycle int not null default 1 check(cycle>0);
drop index public.one_approval;
create unique index one_approval_per_cycle on public.approval_history(org_id,thread_id,cycle) where decision='approve';
grant insert on public.emails to replyflow_runtime;
create policy simulated_reply on public.emails for insert to replyflow_runtime
with check (sender='customer' and not is_primary and exists(select 1 from public.email_threads t where t.id=thread_id));
