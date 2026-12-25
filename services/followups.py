"""Serialized, tenant-scoped simulation aggregate plus queryable job and audit projections."""
from datetime import datetime,timezone,timedelta
from zoneinfo import ZoneInfo
import json
from fastapi import Depends,HTTPException
from intelligence.store import session,decode
from engagement import (Command,Policy,uid,dt,require,window,fresh,start,reconcile,perform,
                        event,draft,TERMINAL)
import rag,reviews

TABLES="follow_up_policies follow_up_rules simulation_sessions follow_up_schedules follow_up_attempts follow_up_drafts follow_up_events scheduler_jobs scheduler_execution_logs customer_contact_preferences".split()

def clock():return datetime.now(timezone.utc).replace(microsecond=0)

def init(s):
    if s.repo:
        s.sql('select pg_advisory_xact_lock(hashtext(?))','follow'+s.org)
    else:
        for t in TABLES:
            s.sql(f"""create table if not exists {t}(org_id text,actor text,session_key text,item text,thread_id integer,
             payload text,recorded text,simulated integer default 1 check(simulated=1),due_at text,retries integer,
             primary key(org_id,session_key,item))""")

def put(s,table,scope,item,obj,thread=None,immutable=False):
    fields='org_id,actor,session_key,item,thread_id,payload,recorded'
    args=[s.org,s.user,scope,item,thread,json.dumps(obj),clock().isoformat()]
    if table=='scheduler_jobs':
        fields+=',due_at,retries'
        args.extend([obj['due'],obj['retries']])
    clause='nothing' if immutable else 'update set actor=excluded.actor,payload=excluded.payload,recorded=excluded.recorded'
    if table=='scheduler_jobs':clause+=',due_at=excluded.due_at,retries=excluded.retries'
    s.sql(f"insert into {table}({fields}) values({','.join('?' for _ in args)}) on conflict(org_id,session_key,item) do {clause}",*args)

def read(s,table,scope):
    row=s.sql(f"select payload from {table} where org_id=? and session_key=? and item='current'",s.org,scope).fetchone()
    return decode(row['payload']) if row else None

def persist(s,state,c,tid,prior):
    scope=state['key']
    key=c['id']
    item=key+':'+str(c['attempt'])
    put(s,'follow_up_schedules',scope,item,{k:v for k,v in c.items() if k not in ('messages','events','draft')},tid)
    put(s,'scheduler_jobs',scope,item,{k:c[k] for k in ('status','due','retries','attempt','policy')},tid)
    if c['draft']:
        put(s,'follow_up_drafts',scope,key+':'+str(c['revision']),c['draft'],tid,True)
    if c.get('blocked'):
        put(s,'customer_contact_preferences',scope,c['customer'],{'blocked':True},tid)
    for e in c['events'][len(prior.get('events',[])):]:
        if e['action']=='Employee approval':e['approval']=c['approval']
        put(s,'follow_up_events',scope,e['id'],e,tid,True)
    for m in c['messages'][len(prior.get('messages',[])):]:
        if m['kind']=='outgoing':
            put(s,'follow_up_attempts',scope,m['approval'],dict(**m,attempt=c['sent']),tid,True)
    if c['attempt']>prior.get('attempt',c['attempt']):
        old=key+':'+str(prior['attempt'])
        put(s,'follow_up_schedules',scope,old,dict(prior,status='Completed'),tid)
        put(s,'scheduler_jobs',scope,old,dict(status='Completed',due=prior['due'],retries=0),tid)

def metrics(state,p):
    cases=list(state['cases'].values())
    events=[e for c in cases for e in c['events']]
    count=lambda status:sum(c['status']==status for c in cases)
    active=[c for c in cases if c['status'] not in TERMINAL and c['status']!='Failed']
    zone=ZoneInfo(p.zone)
    today=dt(state['now']).astimezone(zone).date()
    times=[c['hours'] for c in cases if 'hours' in c]
    decisions=sum(e['action']=='Employee approval' for e in events)
    rejected=sum(e['reason']=='reject' for e in events)
    def rate(n,d):return f'{100*n/d:.1f}%' if d else '—'
    return {'Eligible':len(active),'Scheduled':count('Upcoming')+count('Snoozed'),
        'Due today':sum(dt(c['due']).astimezone(zone).date()==today for c in active),
        'Overdue':sum(c['priority']=='High' for c in active),'Approved':count('Approved'),
        'Cancelled':count('Cancelled'),'Suppressed':count('Suppressed'),
        'Response rate':rate(len(times),sum('last' in c for c in cases)),
        'Avg response':f'{sum(times)/len(times):.1f} h' if times else '—',
        'Acceptance':rate(decisions,decisions+rejected),
        'Booking rate':rate(sum(bool(c.get('booked')) and 'last' in c for c in cases),sum('last' in c for c in cases)),
        'Duplicates prevented':state['duplicates'],'Simulated follow-ups':sum(c['sent'] for c in cases),
        'Time saved':'Unmeasured'}

def refs(docs,c,p):
    keys={'Pricing':['BN-02'],'Booking':['BN-12'],'Rescheduling':['BN-10'],'Missing information':['BN-12'],'Decision pending':['BN-15']}
    return dict(fingerprint=rag.fingerprint(docs)+str(p.version),checks=reviews.CHECKS+reviews.EXTRA+([p.extra] if p.extra else []),references=[dict(id=d['id'],title=d['title'],version=d['version'])
        for d in docs if d['active'] and d['id'] in keys[c['rule']]])

def process(state,rows,docs,p,approval):
    run=dict(id=uid(),at=state['now'],created=0,failed=0,skipped=0)
    for key,c in state['cases'].items():
        if c['status'] in TERMINAL or dt(c['due'])>dt(state['now']):continue
        if c['draft'] or c['retries']>=3:
            run['skipped']+=1
            if c['draft']:state['duplicates']+=1
            continue
        try:
            draft(state,c,rows[key],refs(docs,c,approval),'Scheduler')
            run['created']+=1
        except (ValueError,KeyError,RuntimeError):
            c.update(status='Failed',draft=None,approval=None,retries=c['retries']+1)
            event(state,c,'Job failed','Scheduler','Review configuration' if c['retries']==3 else 'Retry on next run')
            run['failed']+=1
    state['runs'].append(run)
    return run

def execute(s,action='',b=None):
    init(s)
    owner=str(s.user)
    actor=s.repo.account['name'] if s.repo else 'Demo reviewer'
    manager=not s.repo or s.repo.manager
    p=Policy.model_validate(read(s,'follow_up_policies','org') or {})
    state=read(s,'simulation_sessions',owner)
    if not state:
        state=fresh(window(clock(),p))
        put(s,'simulation_sessions',owner,'current',state)
    before=json.loads(json.dumps(state))
    if b:require(b.revision==state['revision'],'Session changed. Refresh before continuing.')
    if action=='reset':
        put(s,'simulation_sessions',owner,state['key'],state,immutable=True)
        state=fresh(window(clock(),p))
    if action=='policies':
        require(manager,'Manager required',403)
        require(b.policy and b.policy.version==p.version)
        p=b.policy
        p.version+=1
        put(s,'follow_up_policies','org','current',p.model_dump())
        put(s,'follow_up_policies','org',str(p.version),p.model_dump(),immutable=True)
        for name,rule in p.rules.items():put(s,'follow_up_rules','org',name,rule.model_dump())
        if s.repo:s.repo.audit('follow_up_policy','simulation',p.version)
    if action=='advance-time':
        require(b.value in ('24','48','168','1','8'),'Invalid hour increment',422)
        state['now']=(dt(state['now'])+timedelta(hours=int(b.value))).isoformat()
    if action=='next-window':
        state['now']=window(dt(state['now']),p).isoformat()
    if action=='schedule':
        require(b.id,'Choose an inquiry',422)
        row=s.get(b.id)
        require(row['email'].endswith('.example') or row['email'].endswith('@example.com'),'Synthetic only',403)
        start(state,row,actor,p,b.value)
        if row.get('evidence') and rag.check(s,row,row['draft']) in ('Policy conflict','Validation failed','Outdated'):
            from engagement import stop
            stop(state,state['cases'][b.id],'Source evidence needs review',actor,'Suppressed')
    records,ids={},{}
    for key in sorted(state['cases']):
        records[key]=s.get(key)
        ids[key]=s.tid
    approval=reviews.policy(s)
    rag.ensure(s)
    docs=rag.rows(s)
    fingerprint=rag.fingerprint(docs)+str(approval.version)
    for key,c in state['cases'].items():
        if c['approval'] and dt(c['approval']['at'])+timedelta(hours=approval.expiry)<=dt(state['now']):
            c.update(approval=None,status='Awaiting Approval')
            event(state,c,'Approval expired','Scheduler','Repeat review')
        reconcile(state,c,records[key],p,fingerprint)
        if action in ('advance-time','next-window'):event(state,c,'Simulation clock advanced',actor,b.value+' hours' if b.value else 'Contact window')
    if action=='process-jobs':
        run=process(state,records,docs,p,approval)
        put(s,'scheduler_execution_logs',state['key'],run['id'],run,immutable=True)
    elif action not in ('','policies','advance-time','next-window','schedule','reset'):
        require(b.id in records,'Unknown simulation',404)
        c=state['cases'][b.id]
        if action in ('approve','deliver') and approval.manager_pricing and c['kind']=='Pricing':
            require(reviews.role(s)=='MANAGER','Manager pricing review required',403)
        perform(state,c,records[b.id],action,b.value,actor,p,refs(docs,c,approval),b.checks,dict(id=owner,role=reviews.role(s),organization=s.org))
    if before!=state:
        state['revision']=uid()
        for key,c in state['cases'].items():
            prior=before['cases'].get(key,{})
            if prior!=c:persist(s,state,c,ids[key],prior)
        put(s,'simulation_sessions',owner,'current',state)
    return dict(**state,policy=p.model_dump(),manager=manager,analytics=metrics(state,p))

def install(app,auth,local):
    @app.get('/api/follow-ups')
    def dashboard(user=Depends(auth)):
        with session(user,local) as s:return execute(s)
    @app.get('/api/follow-ups/{key}')
    def detail(key:str,user=Depends(auth)):
        data=dashboard(user)
        if key=='analytics':return data['analytics']
        if key=='policies':return data['policy']
        require(key in data['cases'],'Unknown conversation',404)
        return data['cases'][key]
    @app.post('/api/simulation/{action}')
    @app.post('/api/follow-ups/{action}')
    def command(action:str,b:Command,user=Depends(auth)):
        if action=='customer-reply':action='reply'
        with session(user,local) as s:return execute(s,action,b)
    @app.post('/api/follow-ups/{key}/{action}')
    def scoped(key:str,action:str,b:Command,user=Depends(auth)):
        require(not b.id or b.id==key)
        return command(action,b.model_copy(update={'id':key}),user)
