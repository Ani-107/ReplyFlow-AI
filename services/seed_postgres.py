"""Explicit development import. Never runs on web startup."""
import os
from uuid import UUID, uuid5
from collections import defaultdict
from contextlib import closing
import psycopg2
from psycopg2.extras import execute_values, Json
from simulation import seed, read


def load(cur, org, admin, employee=None, manager=None, slug="brightnest", limit=500):
    org=str(UUID(org))
    uid=lambda key:str(uuid5(UUID(org),key))
    people=[(admin,"ADMIN"),(manager,"MANAGER"),(employee,"EMPLOYEE")]
    cur.execute("insert into organizations(id,name,slug) values(%s,%s,%s) on conflict(id) do nothing",
                (org,"BrightNest Cleaning Services" if slug=="brightnest" else "Synthetic B",slug))
    cur.execute("select 1 from organizations where id=%s and slug=%s",(org,slug))
    if not cur.fetchone():
        raise ValueError("Organization mismatch")
    for person,role in people:
        if not person:
            continue
        cur.execute("insert into profiles(id,display_name) values(%s,%s) on conflict do nothing",(person,role.title()))
        cur.execute("insert into organization_members(org_id,user_id,role) values(%s,%s,%s) on conflict do nothing",(org,person,role))
    batch=defaultdict(list)
    def add(table,columns,*values):
        batch[(table,columns)].append((org,*values))
    for r in list(seed())[:limit]:
        cid=uid(r["customer_id"])
        tid=uid(r["thread_id"])
        # No transport state or actual send record exists.
        r["assigned"]=employee or admin
        add("customers","id,external_id,name,address",cid,r["customer_id"],r["name"],r["email"])
        add("email_threads","id,external_id,customer_id,local_id,assigned_to,status,sensitive,revision,snapshot",
            tid,r["thread_id"],cid,r["id"],employee or admin,r["status"],r["hold"],1,Json(r))
        add("emails","thread_id,external_id,subject,body,sender,received_at,is_primary",
            tid,r["email_id"],r["subject"],r["body"],"customer",r["received"],True)
        for h in r["conversation_history"]:
            add("emails","thread_id,external_id,subject,body,sender,received_at,is_primary",
                tid,h["message_id"],r["subject"],h["body"],h["sender"],h["at"],False)
        add("inquiry_classifications","thread_id,category",tid,r["kind"])
        add("extracted_requirements","thread_id,fields",tid,Json({k:r[k] for k in ("rooms","area","service")}))
        if r["draft"]:
            add("response_drafts","thread_id,revision,body",tid,1,r["draft"])
        if r["due"]:
            add("follow_ups","thread_id,due_at,status",tid,r["due"],"scheduled")
    for d in read("knowledge.json"):
        add("knowledge_documents","id,code,title,section",uid(d["id"]),d["id"],d["title"],d["section"])
        add("knowledge_document_versions","document_id,version,body,author,state,effective",
            uid(d["id"]),1,d["text"],d["author"],"Approved",d["effective"])
    for provider in ("Gmail","OpenAI","Supabase"):
        add("integration_settings","provider,enabled",provider,provider=="Supabase")
    for (table,cols),rows in batch.items():
        execute_values(cur,f"insert into {table}(org_id,{cols}) values %s on conflict do nothing",rows,page_size=100)


if __name__=="__main__":
    e=os.environ
    if e.get("CONFIRM_DEV_ORG")!=e["REPLYFLOW_ORG_ID"]:
        raise SystemExit("Set CONFIRM_DEV_ORG to the verified synthetic organization UUID.")
    try:
        with closing(psycopg2.connect(e["MIGRATION_DATABASE_URL"],sslmode="verify-full",sslrootcert=e["PGSSLROOTCERT"])) as db, db, db.cursor() as cur:
            load(cur,e["REPLYFLOW_ORG_ID"],e["SEED_ADMIN_ID"],e.get("SEED_EMPLOYEE_ID"),e.get("SEED_MANAGER_ID"))
            cur.execute("select count(*) from emails where org_id=%s and is_primary",(e["REPLYFLOW_ORG_ID"],))
            print("Primary synthetic workspace messages:",cur.fetchone()[0])
    except psycopg2.Error as exc:
        raise SystemExit("Import rolled back. Check target, migrations and Auth users. SQLSTATE "+str(exc.pgcode)) from None
