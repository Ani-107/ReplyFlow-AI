"""Short transactions only. No DB session survives an await."""
import json
import sqlite3
import time
from contextlib import closing,contextmanager
from datetime import datetime,timezone
from uuid import uuid4
from fastapi import HTTPException
from .usage import config,totals
from .prompts import VERSION
from .generate import permitted

@contextmanager
def session(user,local):
    if local:
        with closing(local()) as db, db:
            db.row_factory=sqlite3.Row
            db.execute("""create table if not exists ai_runs(id text primary key,org_id text,thread_id text,
              actor text,request_key text,started real,status text,metadata text,result text)""")
            db.execute("""create unique index if not exists one_job on ai_runs(org_id,thread_id,request_key)
             where status in ('validated','pending')""")
            yield Store(db,"brightnest",user,None)
    else:
        from postgres import workspace
        with workspace(user) as repo:
            yield Store(repo.c,repo.org,user,repo)

def decode(value):
    return json.loads(value) if isinstance(value,str) else value

class Store:
    def __init__(self,c,org,user,repo):
        self.c,self.org,self.user,self.repo=c,org,user,repo

    def sql(self,query,*args):
        if self.repo:
            return self.repo.query(query.replace("?","%s"),*args)
        return self.c.execute(query,args)

    def get(self,email):
        if self.repo:
            record=self.sql("select id,snapshot,assigned_to from email_threads where org_id=? and local_id=? for update",self.org,int(email[1:])).fetchone()
            if record and not self.repo.manager and record["assigned_to"]!=self.user:
                raise HTTPException(403,"Assignment required.")
        else:
            record=self.sql("select id,data as snapshot from threads where tenant=? and id=?",self.org,int(email[1:])).fetchone()
        if not record or decode(record["snapshot"]).get("email_id")!=email:
            raise HTTPException(404,"Unknown email.")
        row=decode(record["snapshot"])
        if "sent" in row:
            row["approved"]=row.pop("sent")
        self.tid=record["id"]
        return row

    def history(self,email):
        self.get(email)
        return [{**decode(x["metadata"]),"status":x["status"],"result":decode(x["result"])} for x in self.sql(
            "select metadata,status,result from ai_runs where org_id=? and thread_id=? order by started desc limit 50",self.org,self.tid).fetchall()]

    def usage(self):
        return totals([decode(x["metadata"]) for x in self.sql(
            "select metadata from ai_runs where org_id=? and actor=? and started>?",self.org,self.user,time.time()-86400).fetchall()])

    def reserve(self,req,op):
        cfg=config()
        if self.repo:
            self.sql("select pg_advisory_xact_lock(hashtext(?))",self.org+self.user)
        row=self.get(req.email_id)
        if req.version!=row["version"]:
            raise HTTPException(409,"Email changed. Refresh first.")
        if op=="validate":
            from .rules import flags
            from rag import check
            state=check(self,row,row["draft"])
            return {"state":state,"valid":state not in ("Outdated","Validation failed","Policy conflict") and permitted(row,row["draft"]) and not flags(row),"review_required":True}
        if not cfg["ready"] or (cfg["mode"]=="live" and not self.repo):
            raise HTTPException(503,"AI configuration unavailable. No fallback.")
        if cfg["mode"]=="live":
            if not req.confirm_live:
                raise HTTPException(403,"Explicit live-test confirmation required.")
            from simulation import DATA
            with (DATA/"messages.jsonl").open(encoding="utf8") as f:
                sample=[json.loads(next(f)) for _ in range(5)]
            if not any(all(row[k]==x[k] for k in ("email_id","name","email","subject","body")) and
                [h["body"] for h in row["conversation_history"]]==[h["body"] for h in x["conversation_history"]] for x in sample):
                raise HTTPException(403,"Only the five original synthetic smoke messages are enabled.")
        if row["approved"]:
            raise HTTPException(409,"Approved reply is locked.")
        if op!="analyze" and (row.get("human_edit") or any(e["action"]=="save" for e in row["history"])) and not req.replace_draft:
            raise HTTPException(409,"Confirm replacing your saved draft.")
        key=f"{cfg['mode']}:{cfg['model']}:{VERSION}:{op}:{row['received']}"
        if op=="regenerate":
            key+=f":{row['version']}"
        now=time.time()
        self.sql("update ai_runs set status='failed' where org_id=? and actor=? and thread_id=? and status='pending' and started<?",self.org,self.user,self.tid,now-180)
        if self.sql("""select 1 from ai_runs where org_id=? and thread_id=? and
            (status='pending' or (request_key=? and status='validated'))""",self.org,self.tid,key).fetchone():
            raise HTTPException(409,"Already requested. Use the current result or regenerate.")
        usage=self.usage()
        if usage["last_minute"]>=cfg["minute"] or usage["requests"]>=cfg["daily"]:
            raise HTTPException(429,"Usage limit reached. Wait before retrying.")
        meta=dict(id=str(uuid4()),operation=op,mode=cfg["mode"],model=cfg["model"],prompt_version=VERSION,started=now,
                  input_tokens=0,output_tokens=0,cached_tokens=0,attempts=0,source_version=req.version)
        self.sql("""insert into ai_runs(id,org_id,thread_id,actor,request_key,started,status,metadata)
          values(?,?,?,?,?,?,'pending',?)""",meta["id"],self.org,self.tid,self.user,key,now,json.dumps(meta))
        if self.repo:
            self.repo.audit("ai_requested",self.tid,req.version)
        return row,meta

    def finish(self,req,meta,result):
        row=self.get(req.email_id)
        status="stale" if row["version"]!=req.version else "failed" if result is None else "validated"
        if status=="validated" and result.get("evidence"):
            from rag import rows,ensure,fingerprint
            ensure(self)
            if fingerprint(rows(self))!=result["evidence"]["fingerprint"]:status="stale"
        meta["validation_status"]=status
        meta["finished"]=datetime.now(timezone.utc).isoformat()
        self.sql("""update ai_runs set status=?,metadata=?,result=? where id=? and org_id=? and actor=? and status='pending'""",
                 status,json.dumps(meta),json.dumps(result) if status=="validated" else None,meta["id"],self.org,self.user)
        if self.repo and self.c.rowcount!=1:
            raise HTTPException(409,"Processing lease expired.")
        if self.repo:
            self.repo.audit("ai_"+status,self.tid,req.version)
        if status!="validated":
            return status,None
        import reviews
        old=reviews.state(row)
        v=req.version+1
        held=result["escalation_required"] or result["classification"]=="Spam"
        row.update(version=v,kind=result["classification"],ai=result,ai_meta=meta)
        if held:
            row.update(hold=True,due="",status="Closed" if row["kind"]=="Spam" else "Escalated")
        generate=meta["operation"]!="analyze"
        if generate:
            row.pop("workflow",None)
            row.update(evidence=result.get("evidence"),supported_body=result["response_body"] or "")
            row.update(draft=result["response_body"] or "",human_edit=False,draft_meta=meta,subject_draft=result["response_subject"])
        row["history"].append(dict(action="AI "+meta["operation"],actor=self.repo.account["name"] if self.repo else "Demo reviewer",at=meta["finished"],revision=v))
        reviews.snapshot(self,row,meta["operation"],old,reviews.policy(self))
        if self.repo:
            self.sql("update inquiry_classifications set category=?,simulated=? where org_id=? and thread_id=?",row["kind"],meta["mode"]=="mock",self.org,self.tid)
            self.sql("update extracted_requirements set fields=? where org_id=? and thread_id=?",json.dumps(result["extracted_fields"]),self.org,self.tid)
            if generate and row["draft"]:
                self.sql("insert into response_drafts(org_id,thread_id,revision,body) values(?,?,?,?)",self.org,self.tid,v,row["draft"])
            if held:
                self.sql("update follow_ups set status='cancelled' where org_id=? and thread_id=?",self.org,self.tid)
            self.sql("update email_threads set snapshot=?,revision=?,sensitive=?,status=? where id=? and org_id=?",json.dumps(row),v,row["hold"],row["status"],self.tid,self.org)
        else:
            self.sql("update threads set data=? where tenant=? and id=?",json.dumps(row),self.org,self.tid)
        return status,row
