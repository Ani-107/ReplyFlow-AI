"""Supabase PostgreSQL adapter. Only called after provider verification."""
import os
from contextlib import closing,contextmanager
from datetime import datetime,timezone
from uuid import UUID
import psycopg2
from psycopg2.extras import Json, RealDictCursor
from fastapi import HTTPException
from simulation import GUIDE, read
from core import transition

HOLD_REPLY="Thank you for your message. We have flagged this for manager review. Please do not email card details or entry codes."

def require(ok, message="Not permitted.", code=403):
    if not ok:
        raise HTTPException(code,message)

def connect():
    return psycopg2.connect(os.environ["DATABASE_URL"],sslmode="verify-full",sslrootcert=os.environ["PGSSLROOTCERT"],connect_timeout=8)

@contextmanager
def workspace(user):
    org=str(UUID(os.environ["REPLYFLOW_ORG_ID"]))
    try:
        with closing(connect()) as db,db,db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SET LOCAL statement_timeout = 15000")
            cur.execute("SET LOCAL lock_timeout = 4000")
            cur.execute("SET LOCAL ROLE replyflow_runtime")
            cur.execute("select set_config('request.jwt.claim.sub',%s,true),set_config('request.jwt.claims',%s,true)",(user,Json({"sub":user,"role":"authenticated"})))
            cur.execute("insert into profiles(id,display_name) values(%s,'New user') on conflict do nothing",(user,))
            cur.execute("""select p.display_name as name,m.role,o.name as organization
                from organization_members m join profiles p on p.id=m.user_id join organizations o on o.id=m.org_id
                where m.org_id=%s and m.user_id=%s and m.active""",(org,user))
            account=cur.fetchone()
            if not account:
                db.commit()  # own profile only, never create a membership
                raise HTTPException(403,"Membership required. Give the workspace admin your user ID: "+user)
            yield Workspace(cur,org,user,account)
    except (psycopg2.errors.UniqueViolation,psycopg2.errors.SerializationFailure):
        raise HTTPException(409,"Concurrent change. Refresh and retry.") from None
    except psycopg2.errors.InsufficientPrivilege:
        raise HTTPException(403,"Database access denied.") from None
    except psycopg2.Error:
        raise HTTPException(503,"Database operation failed. Check connection and migrations.") from None


class Workspace:
    def __init__(self,c,org,user,account):
        self.c,self.org,self.user,self.account=c,org,user,account
        self.role=account["role"]
        self.manager=self.role in ("MANAGER","ADMIN")

    def query(self,sql,*params):
        self.c.execute(sql,params)
        return self.c

    def audit(self,action,target,version=None):
        self.query("insert into audit_logs(org_id,actor,action,target,revision) values(%s,%s,%s,%s,%s)",
                   self.org,self.user,action,str(target),version)

    def rows(self):
        return [r["snapshot"] for r in self.query("select snapshot from email_threads where org_id=%s order by local_id",self.org).fetchall()]

    def docs(self):
        return self.query("""select d.code as id,d.title,d.section,v.version,v.body as text,v.author,v.effective,
             v.created_at as created,v.state from knowledge_documents d join knowledge_document_versions v
             on (d.org_id,d.id)=(v.org_id,v.document_id) where d.org_id=%s order by d.code,v.version desc""",self.org).fetchall()

    def state(self):
        from intelligence.usage import config
        a=dict(self.account,ai_config=config(),user=self.user,members=[],events=[],runs=[],providers=[])
        a["providers"]=self.query("select provider,enabled from integration_settings where org_id=%s order by provider",self.org).fetchall()
        if self.manager:
            a["members"]=self.query("""select m.user_id,m.role,m.active,p.display_name as name from organization_members m
               join profiles p on p.id=m.user_id where m.org_id=%s order by p.display_name""",self.org).fetchall()
            a["events"]=self.query("select actor,action,target,created_at from audit_logs where org_id=%s order by created_at desc limit 30",self.org).fetchall()
            a["runs"]=self.query("""select r.created_at,x.metric,x.passed,x.total from evaluation_runs r join evaluation_results x
                on r.id=x.run_id and r.org_id=x.org_id where r.org_id=%s order by r.created_at desc limit 12""",self.org).fetchall()
        return dict(rows=self.rows(),documents=self.docs(),guide=GUIDE,account=a,
                    summary=read("summary.json") if self.manager else None,now=datetime.now(timezone.utc))

    def change(self,key,body):
        t=self.query("select * from email_threads where org_id=%s and local_id=%s for update",self.org,key).fetchone()
        require(t,"Unknown inquiry",404)
        require(self.manager or t["assigned_to"]==self.user)
        r=t["snapshot"]
        action,value=body.action,body.value
        if action=="open":
            self.audit("open",t["id"],r["version"])
            return r
        require(body.version==t["revision"],"Stale revision. Refresh first.",409)
        from rag import guard, Store
        guard(Store(self.c,self.org,self.user,self),r,action,value)
        sensitive=t["sensitive"]
        if action=="assign":
            require(self.role=="ADMIN")
            require(self.query("select 1 from organization_members where org_id=%s and user_id::text=%s and active",self.org,value).fetchone(),"Invalid assignee",422)
            r["version"]+=1
            r["assigned"]=value
            self.query("update email_threads set assigned_to=%s,snapshot=%s,revision=%s where id=%s",value,Json(r),r["version"],t["id"])
            self.audit(action,t["id"],r["version"])
            return r
        import reviews
        s=Store(self.c,self.org,self.user,self)
        s.tid=t['id']
        old,p,handled=reviews.prepare(s,r,body)
        if handled:pass
        elif sensitive and action in ("approve","reject"):
            require(self.role=="MANAGER")
            require(r["kind"]!="Spam" and r["status"]=="Escalated" and not r["approved"],"No pending manager decision",409)
            r.update(version=r["version"]+1,approved=action=="approve",status="Approved" if action=="approve" else "Rejected",draft=HOLD_REPLY if action=="approve" else r["draft"],due="")
            r["history"].append(dict(actor=self.account["name"],action=action,at=datetime.now(timezone.utc).isoformat(),revision=r["version"]))
        else:
            require(action!="escalate" or not r["approved"],"Already approved",409)
            try:
                transition(r,action,value)
            except ValueError as exc:
                raise HTTPException(422,str(exc)) from None
            r["history"][-1]["actor"]=self.account["name"]
        reviews.finish(s,r,body,old,p)
        v=r["version"]
        if action=="reply":
            r["cycle"]=r.get("cycle",1)+1
            self.query("""insert into emails(org_id,thread_id,external_id,subject,body,sender,received_at,is_primary)
                values(%s,%s,%s,%s,%s,'customer',%s,false)""",self.org,t["id"],r["email_id"]+"-reply-"+str(v),r["subject"],r["body"],r["received"])
        if action in ("save","approve","reject","escalate","restore"):
            self.query("insert into response_drafts(org_id,thread_id,revision,body) values(%s,%s,%s,%s)",self.org,t["id"],v,r["draft"])
        if action in ("approve","reject"):
            self.query("""insert into approval_history(org_id,thread_id,revision,reviewer,decision,cycle)
                values(%s,%s,%s,%s,%s,%s)""",self.org,t["id"],v,self.user,action,r.get("cycle",1))
        if r["due"]:
            self.query("""insert into follow_ups(org_id,thread_id,due_at,status) values(%s,%s,%s,'scheduled')
              on conflict(org_id,thread_id) do update set due_at=excluded.due_at,status='scheduled'""",self.org,t["id"],r["due"])
        else:
            self.query("update follow_ups set status='cancelled' where org_id=%s and thread_id=%s and status='scheduled'",self.org,t["id"])
        self.query("update email_threads set snapshot=%s,status=%s,revision=%s,sensitive=%s where id=%s",Json(r),r["status"],v,r["hold"],t["id"])
        require(self.c.rowcount==1)
        self.audit(action,t["id"],v)
        return r

    def revise(self,key,body):
        require(self.manager)
        d=self.query("""select d.id,v.version,v.body from knowledge_documents d join knowledge_document_versions v
            on d.id=v.document_id and d.org_id=v.org_id where d.org_id=%s and d.code=%s order by v.version desc limit 1""",self.org,key).fetchone()
        require(d,"Unknown document",404)
        require(body.version==d["version"],"Document changed. Refresh first.",409)
        require(body.text.strip() and body.text.strip()!=d["body"],"Enter changed text.",422)
        self.query("""insert into knowledge_document_versions(org_id,document_id,version,body,author,state)
            values(%s,%s,%s,%s,%s,'Draft')""",self.org,d["id"],body.version+1,body.text.strip(),self.account["name"])
        self.audit("knowledge",key,body.version+1)
        return next(x for x in self.docs() if x["id"]==key)

    def manage(self,b):
        val=b.value.strip()
        target=self.user
        if b.action=="profile":
            require(0<len(val)<=80,"Invalid display name",422)
            self.query("update profiles set display_name=%s where id=%s",val,self.user)
        elif b.action=="evaluate":
            require(self.manager)
            target=self.query("insert into evaluation_runs(org_id,actor,kind) values(%s,%s,'fixture_checks') returning id",self.org,self.user).fetchone()["id"]
            rows=self.rows()
            for metric,n in [("Unique messages",len({r["email_id"] for r in rows})),("Classified",sum(bool(r["kind"]) for r in rows))]:
                self.query("insert into evaluation_results(org_id,run_id,metric,passed,total) values(%s,%s,%s,%s,%s)",self.org,target,metric,n,len(rows))
        elif b.action=="organization":
            require(self.role=="ADMIN")
            require(0<len(val)<=100,"Invalid organization name",422)
            target=self.org
            self.query("update organizations set name=%s where id=%s",val,self.org)
        elif b.action=="member":
            require(self.role=="ADMIN" and b.target and str(b.target)!=self.user)
            require(val in ("MANAGER","ADMIN","EMPLOYEE","DISABLED"),"Invalid role",422)
            target=str(b.target)
            if val=="DISABLED":
                self.query("update organization_members set active=false where org_id=%s and user_id=%s",self.org,target)
                require(self.c.rowcount,"Unknown member",404)
            else:
                self.query("""insert into organization_members(org_id,user_id,role) values(%s,%s,%s)
                  on conflict(org_id,user_id) do update set role=excluded.role,active=true""",self.org,target,val)
        else:
            raise HTTPException(422,"Unknown action")
        self.audit(b.action,target)
        return {"ok":True}
