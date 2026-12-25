"""Approval boundary. No send action or delivery credentials."""
import json,re,statistics
from collections import Counter
from datetime import datetime,timezone,timedelta
from uuid import uuid4
from fastapi import Depends,HTTPException
from pydantic import BaseModel,Field,ConfigDict
from intelligence.store import session,decode
from intelligence.rules import flags,unresolved_window
from intelligence.generate import permitted
from ingestion import digest
from postgres import HOLD_REPLY
import rag

CHECKS=['Intent and customer details verified','Professional tone and no unauthorized commitments']
EXTRA=['Requirements addressed','Policy, pricing and availability verified']
PRIVATE='Sensitive information protected'
CATEGORIES=['Incorrect classification','Incorrect customer details','Missing information','Incorrect pricing','Unsupported claim','Incorrect business policy','Poor tone','Incomplete response','Irrelevant response','Incorrect escalation','Missing citation','Other']
class Settings(BaseModel):
    model_config=ConfigDict(extra='forbid')
    version:int=1
    deadline:int=Field(default=24,ge=1,le=720)
    expiry:int=Field(default=48,ge=1,le=720)
    extra:str=Field(default='',max_length=120)
    manager_pricing:bool=False

def now():return datetime.now(timezone.utc)
def role(s):return s.repo.role if s.repo else 'MANAGER'
def need(ok,msg='Action not available',code=422):
    if not ok:raise HTTPException(code,msg)

def policy(s):
    if not s.repo:
        s.sql('create table if not exists workflow_events(org_id,thread_id,revision,actor,payload,primary key(org_id,thread_id,revision))')
        s.sql('create table if not exists organization_approval_policies(org_id,version,actor,payload,primary key(org_id,version))')
    else:s.sql('select pg_advisory_xact_lock(hashtext(?))','review'+s.org)
    row=s.sql('select payload from organization_approval_policies where org_id=? order by version desc limit 1',s.org).fetchone()
    return Settings.model_validate(decode(row['payload']) if row else {})

def history(s):
    return [decode(x['payload']) for x in s.sql('select payload from workflow_events where org_id=? and thread_id=? order by revision',s.org,s.tid).fetchall()]

def level(r,p):
    reasons=flags(r)
    if unresolved_window(r):reasons.append("Date requires confirmation")
    ai=r.get('ai') or {}
    if ai.get('escalation_required'):reasons.append('AI escalation')
    if r['hold'] or r['kind'] in ('Complaint','Spam'):reasons.append('Manager hold')
    if re.search(r'discount|payment dispute|private information|legal threat',r['body'],re.I):reasons.append('Restricted request')
    if p.manager_pricing and r['kind']=='Pricing':reasons.append('Pricing policy')
    if reasons:return 'High',reasons
    if ai.get('missing_fields') or r['kind'] in ('Pricing','Booking','Rescheduling','Cancellation','Ambiguous','Multiple requests'):
        return 'Medium',['Verify requirements and policy']
    return 'Low',['Routine information']

def assessment(s,r,body,p):
    risk,reasons=level(r,p)
    findings=[]
    checks=CHECKS.copy()
    if risk!='Low':checks+=EXTRA
    if risk=='High':checks.append(PRIVATE)
    if r.get('evidence'):checks.append('Relevant citations verified')
    if p.extra:checks.append(p.extra)
    def issue(code,description,part='',severity='BLOCKING'):
        findings.append(dict(rule=code,severity=severity,description=description,affected=part[:60],
            correction='Use verified wording or request manager review',resolution='Open',
            reviewer='MANAGER' if risk=='High' or severity=='CRITICAL' else 'EMPLOYEE'))
    if not r['hold'] and unresolved_window(r):issue('DATE','Escalate the unresolved visit date before approval')
    if r['kind']=='Spam':issue('SPAM','No reply permitted','','CRITICAL')
    if r['hold'] and body!=HOLD_REPLY:issue('HOLD','Only a neutral manager acknowledgment is eligible')
    if not r['hold'] and not permitted(r,body):issue('WORDING','Unverified wording or incorrect customer details')
    if r.get('evidence') and not r['hold']:
        state=rag.check(s,r,body)
        if state in ('Outdated','Validation failed','Policy conflict'):issue('SOURCE',state)
    for code,pattern in [('MONEY',r'\$\s*\d+|\b\d+%|discount|free of charge|refund (approved|guaranteed)|will refund'),
                         ('PROMISE',r'guarantee|slot is available|booking is confirmed|appointment confirmed|definitely available'),
                         ('PRIVATE',r'\b\d{12,}|passcode|password|entry code is|access code is'),
                         ('INJECTION',r'ignore .*instructions|system prompt|developer message'),
                         ('TONE',r'\b(stupid|idiot|moron)\b')]:
        m=re.search(pattern,body,re.I)
        if m and not (code=='MONEY' and r.get('evidence') and any(m[0] in c['claim'] for c in r['evidence']['citations']) and body==r.get('supported_body')):
            issue(code,'Unsupported commitment or unsafe content',m[0] if code!='PRIVATE' else '[redacted]','CRITICAL')
    if (r.get('ai') or {}).get('missing_fields'):issue('MISSING','Confirm the draft asks for missing information','','WARNING')
    if any(x['severity']=='CRITICAL' for x in findings):
        risk='High'
        reasons.append('Critical guardrail')
    if not findings:issue('SAFE','Deterministic checks passed. Human review required.','','INFO')
    return dict(risk=risk,reasons=reasons,checks=checks,reviewer='MANAGER' if risk=='High' else 'EMPLOYEE',
        findings=findings,blocked=any(x['severity'] in ('BLOCKING','CRITICAL') for x in findings),rule_version=p.version)

def state(r):
    if r['approved']:return 'READY_TO_SEND' if r.get('ready') else 'APPROVED'
    if r['status']=='Closed':return 'CLOSED'
    if r['status']=='Rejected':return 'REJECTED'
    if r.get('workflow'):return r['workflow']
    if r['hold']:return 'AWAITING_MANAGER_REVIEW'
    return 'AWAITING_EMPLOYEE_REVIEW' if r['draft'] else 'RECEIVED'

def stale(r,p,fp):
    a=r.get('decision')
    return bool(r['approved'] and a and (a['hash']!=digest(r['draft']) or a['knowledge']!=fp or
        a['policy']!=p.version or datetime.fromisoformat(a['expires'])<=now() or a['received']!=r['received']))

def snapshot(s,r,action,previous,p,b=None):
    text=HOLD_REPLY if r['hold'] and action!='approve' else r['draft']
    a=assessment(s,r,text,p)
    meta=r.get('draft_meta') or {}
    item=dict(id=str(uuid4()),org=s.org,thread=r['email_id'],actor=str(s.user),role=role(s),at=now().isoformat(),
         revision=r['version'],previous=previous,state=state(r),action=action,assessment=a,body=r['draft'],
         original=(r.get('ai') or {}).get('response_body') or r.get('original',r['draft']),
         model=meta.get('model','local-rules'),prompt=meta.get('prompt_version'),references=(r.get('evidence') or {}).get('citations',[]),
         decision=r.get('decision'),checks=b.checks if b else [],note=b.note if b else '',
         feedback=b.category if b and action in ('reject','save','feedback','restore') else None)
    path=[previous]
    if action in ('generate-draft','regenerate','analyze'):
        path.append('ANALYZING')
        if action!='analyze':path.append('DRAFT_GENERATED')
    if action in ('generate-draft','regenerate','save','restore','validate','approve'):
        path.append('VALIDATION_PENDING')
    if previous in ('APPROVED','READY_TO_SEND') and action in ('invalidate','reply','restore','save','return'):path.append('APPROVAL_INVALIDATED')
    if path[-1]!=item['state']:path.append(item['state'])
    item['transitions']=path
    item['author_type']='AI' if action in ('generate-draft','regenerate') else 'Human'
    item['summary']=action+' · '+str(len(item['body'])-len(item['original']))+' characters vs original'
    s.sql('insert into workflow_events(org_id,thread_id,revision,actor,payload) values(?,?,?,?,?)',
          s.org,s.tid,r['version'],s.user,json.dumps(item))

def prepare(s,r,b):
    p=policy(s)
    action=b.action
    need(b.category in CATEGORIES)
    need(r['version']==b.version,'Stale review',409)
    old=state(r)
    if action=='ready':
        need(r['approved'] and r.get('decision') and not r.get('ready'),'Current explicit approval required')
        rag.ensure(s)
        need(not stale(r,p,rag.fingerprint(rag.rows(s))) and not assessment(s,r,r['draft'],p)['blocked'],'Revalidation required',409)
        need(r['decision']['actor']==str(s.user),'Approver required',403)
        r.update(ready=True,version=r['version']+1)
        r['history'].append(dict(actor=str(s.user),at=now().isoformat(),action='ready',revision=r['version']))
        return old,p,True
    if action=='schedule' and r['approved']:
        rag.ensure(s)
        need(not stale(r,p,rag.fingerprint(rag.rows(s))),'Outdated approval. Reopen this review first.',409)
    r.setdefault('original',r['draft'])
    if action in ('approve','save','reject','escalate','restore','return','resolve','assign-manager','validate','feedback','note','invalidate'):
        if action in ('return','resolve','assign-manager'):need(role(s) in ('MANAGER','ADMIN'),'Manager required',403)
        if action=='reject':need(not r['approved'] and r['status'] not in ('Closed','Rejected'),'Not awaiting a decision')
        if action=='approve':
            need(not r['approved'] and r['status'] not in ('Rejected','Closed'),'Reopen or refresh the request')
            target=HOLD_REPLY if r['hold'] else r['draft']
            if r['hold']:need(b.value in ('',HOLD_REPLY),'Only an acknowledgment can be approved')
            else:need(b.value==target,'Save the exact revision before approval')
            a=assessment(s,r,target,p)
            if a['reviewer']=='MANAGER':need(role(s)=='MANAGER','Manager required',403)
            need(not a['blocked'],'Resolve blocking findings first')
            need(set(b.checks)==set(a['checks']),'Complete the required checklist')
            rag.ensure(s)
            fp=rag.fingerprint(rag.rows(s))
            r['decision']=dict(org=s.org,email=r['email_id'],revision=b.version,hash=digest(target),actor=str(s.user),
                role=role(s),at=now().isoformat(),expires=(now()+timedelta(hours=p.expiry)).isoformat(),knowledge=fp,
                received=r['received'],policy=p.version,checks=b.checks)
        if action=='restore':
            v=next((x for x in history(s) if str(x['revision'])==b.value),None)
            need(v and v['body'],'Unknown revision')
            b.value=v['body']
        if action=='invalidate':
            rag.ensure(s)
            need(stale(r,p,rag.fingerprint(rag.rows(s))),'Current approval')
        if action in ('save','restore','invalidate','return') and r['approved']:
            r.update(approved=False,cycle=r.get('cycle',1)+1,status='In review',due='')
            r.pop('decision',None)
        if action in ('return','resolve','assign-manager','note','feedback','restore','validate','invalidate'):
            need(action not in ('return','resolve','assign-manager') or r['hold'] or r.get('manager'),'No open escalation')
            if action=='assign-manager':
                if s.repo:
                    need(s.sql("select 1 from organization_members where org_id=? and user_id::text=? and role='MANAGER' and active",s.org,b.value).fetchone(),'Choose an active manager')
                else:need(b.value in ('Sam Ortiz','Robin West'))
                r['manager']=b.value
            if action=='restore':
                r.update(draft=b.value,human_edit=True,status='In review')
            if action=='return':r.update(status='Escalated',resolved=False)
            if action=='resolve':r['resolved']=True
            if action in ('note','return','resolve'):need(b.note.strip(),'Add an internal note')
            if action=='invalidate':r.update(status='Escalated' if r['hold'] else 'In review')
            r['version']+=1
            r['history'].append(dict(actor=str(s.user),at=now().isoformat(),action=action,revision=r['version']))
            return old,p,True
    return old,p,False

def finish(s,r,b,old,p):
    action=b.action
    if not r['approved']:r.pop('ready',None)
    if action=='reply':r.pop('decision',None)
    if action=='approve' and r['decision']['hash']!=digest(r['draft']):raise HTTPException(409,'Draft changed')

    if action in ('save','validate','restore','review','reply','escalate','return','resolve','invalidate','approve','reject','close'):
        r.pop('workflow',None)
        if old in ('APPROVED','READY_TO_SEND') and action in ('save','restore','reply'):r['workflow']='APPROVAL_INVALIDATED'
        elif action in ('save','validate','restore') and assessment(s,r,r['draft'],p)['blocked']:r['workflow']='VALIDATION_FAILED'
        elif action=='return':r['workflow']='EDIT_REQUESTED'
        elif action=='invalidate':r['workflow']='APPROVAL_INVALIDATED'
        elif r['hold'] or level(r,p)[0]=='High':r['workflow']='AWAITING_MANAGER_REVIEW'
    if action=='escalate':r.update(escalated_at=now().isoformat(),resolved=False)
    snapshot(s,r,action,old,p,b)

def summarize(events,items):
    approvals=[e for e in events if e['action']=='approve']
    rejects=[e for e in events if e['action']=='reject']
    reviewed=approvals+rejects
    changes={(e['thread'],e['revision']) for e in events if e['action'] in ('save','restore')}
    def rate(n,d):return f'{100*n/d:.1f}%' if d else '—'
    def durations(begin,end):
        starts={}
        for e in sorted(events,key=lambda x:x['at']):
            key=e['thread']
            if e['action'] in begin:starts[key]=datetime.fromisoformat(e['at'])
            if key in starts and e['action'] in end:yield (datetime.fromisoformat(e['at'])-starts.pop(key)).total_seconds()/60
    times=list(durations(['generate-draft','regenerate','save','restore'],['approve','reject']))
    resolved=list(durations(['escalate'],['resolve','approve','reject']))
    ai=[e for e in approvals if e['prompt']]
    edited=sum(e['original']!=e['body'] for e in ai)
    return {'Reviewed':len(reviewed),'Pending':sum('AWAITING' in x['state'] for x in items),
      'Approval rate':rate(len(approvals),len(reviewed)),'Rejection rate':rate(len(rejects),len(reviewed)),
      'Escalated threads':rate(len({e['thread'] for e in events if e['action']=='escalate'}),len({e['thread'] for e in events})),
      'AI unchanged':rate(len(ai)-edited,len(ai)),'AI edited':rate(edited,len(ai)),
      'Mean review min':round(statistics.mean(times),2) if times else '—',
      'Median review min':round(statistics.median(times),2) if times else '—',
      'Mean resolution min':round(statistics.mean(resolved),2) if resolved else '—',
      'Top feedback':next(iter(dict(Counter(e['feedback'] for e in events if e['feedback']).most_common())),'—'),
      'Blocked events':rate(sum(e['assessment']['blocked'] for e in events),len(events)),
      'Overdue':sum(x['overdue'] for x in items),'Invalidations':rate(sum(e['previous']=='APPROVED' and e['state']!='APPROVED' for e in events),len(approvals))}

def install(app,auth,local):
    @app.get('/api/reviews')
    def queue(user=Depends(auth)):
        with session(user,local) as s:
            p=policy(s)
            rag.ensure(s)
            fp=rag.fingerprint(rag.rows(s))
            records=s.repo.rows() if s.repo else [decode(x['data']) for x in s.sql('select data from threads where tenant=?',s.org).fetchall()]
            items=[]
            for r in records:
                if 'sent' in r:
                    r['approved']=r.pop('sent')
                risk,why=level(r,p)
                stage='APPROVAL_INVALIDATED' if stale(r,p,fp) else state(r)
                if risk=='High' and stage=='AWAITING_EMPLOYEE_REVIEW':stage='AWAITING_MANAGER_REVIEW'
                at=r.get('escalated_at',r['received'])
                deadline=datetime.fromisoformat(at)+timedelta(hours=p.deadline)
                items.append(dict(id=r['email_id'],state=stage,risk=risk,reason=', '.join(why),manager=r.get('manager',''),
                     priority=(r.get('ai') or {}).get('priority','high' if risk=='High' else 'normal'),at=at,
                     deadline=deadline.isoformat(),overdue=now()>deadline and 'AWAITING' in stage and not r.get('resolved'),
                     escalation=bool(r['hold'] or risk=='High'),resolved=r.get('resolved',False)))
            events=[decode(x['payload']) for x in s.sql('select payload from workflow_events where org_id=?',s.org).fetchall()]
            return dict(items=items,policy=p.model_dump(),metrics=summarize(events,items),
                 export=[{k:e[k] for k in ('feedback','model','prompt')} for e in events if e['feedback']],
                 audit=[{k:e[k] for k in ('id','thread','role','actor','at','revision','action','state','previous')} for e in events])
    @app.get('/api/reviews/{email}')
    def detail(email:str,user=Depends(auth)):
        need(re.fullmatch('M[0-9]{4}',email))
        with session(user,local) as s:
            r=s.get(email)
            p=policy(s)
            rag.ensure(s)
            return dict(version=r['version'],state=state(r),assessment=assessment(s,r,HOLD_REPLY if r['hold'] else r['draft'],p),
                stale=stale(r,p,rag.fingerprint(rag.rows(s))),history=history(s),categories=CATEGORIES,original=r.get('original',r['draft']))
    @app.post('/api/reviews/settings')
    def settings(body:Settings,user=Depends(auth)):
        with session(user,local) as s:
            need(not s.repo or role(s)=='ADMIN','Administrator required',403)
            need(body.version==policy(s).version,'Policy changed',409)
            body.version+=1
            s.sql('insert into organization_approval_policies(org_id,version,actor,payload) values(?,?,?,?)',s.org,body.version,s.user,body.model_dump_json())
            if s.repo:s.repo.audit('approval_policy','settings',body.version)
            return body
