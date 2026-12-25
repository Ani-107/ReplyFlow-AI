"""Deterministic transitions for isolated, synthetic follow-up sessions."""
import json
from datetime import datetime,timedelta,timezone
from uuid import uuid4
from zoneinfo import ZoneInfo,ZoneInfoNotFoundError
from pydantic import BaseModel,Field,ConfigDict,model_validator
from fastapi import HTTPException
from intelligence.rules import flags,contact_restriction,unresolved_window
from mail_provider import MockEmailProvider
from ingestion import digest

def require(test,msg="Action unavailable for this revision",code=409):
    if not test: raise HTTPException(code,msg)

def uid(): return str(uuid4())
def dt(t): return datetime.fromisoformat(t.replace("Z","+00:00")).astimezone(timezone.utc)

class Strict(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)

class Rule(Strict):
    enabled:bool=True
    first:int=Field(ge=1,le=720)
    next:int=Field(ge=1,le=720)
    maximum:int=Field(ge=1,le=5)

DEFAULT={'Pricing':(48,72,2),'Booking':(24,48,2),'Missing information':(48,48,2),
         'Rescheduling':(24,24,1),'Decision pending':(48,72,2)}
class Policy(Strict):
    version:int=1
    zone:str='America/Los_Angeles'
    weekdays:bool=True
    start:int=Field(default=9,ge=0,le=23)
    end:int=Field(default=17,ge=1,le=24)
    interval:int=Field(default=24,ge=1,le=720)
    deadline:int=Field(default=24,ge=1,le=720)
    assignee:str=Field(default="Session owner",min_length=1,max_length=60)
    rules:dict[str,Rule]=Field(default_factory=lambda:{k:Rule(first=a,next=b,maximum=c) for k,(a,b,c) in DEFAULT.items()})

    @model_validator(mode='after')
    def verify(self):
        try:ZoneInfo(self.zone)
        except (ZoneInfoNotFoundError,ValueError):raise ValueError("Invalid time zone")
        if self.start>=self.end or set(self.rules)!=set(DEFAULT):raise ValueError("Invalid contact window or rules")
        return self

class Command(Strict):
    revision:str
    id:str=Field(default='',pattern='^(M[0-9]{4})?$')
    value:str=Field(default='',max_length=1800)
    policy:Policy|None=None
    checks:list[str]=Field(default_factory=list,max_length=20)

def window(t,p):
    zone=ZoneInfo(p.zone)
    for _ in range(8*24*60):
        local=t.astimezone(zone)
        if (not p.weekdays or local.weekday()<5) and p.start<=local.hour<p.end:return t
        t=t.replace(second=0,microsecond=0)+timedelta(minutes=1)
    raise ValueError("No contact window")

def eligible(row):
    if contact_restriction(row):return contact_restriction(row)
    if row['status'] in ('Closed','Rejected','Cancelled','Completed','Escalated') or row.get('hold'):return 'Closed or unresolved case'
    if unresolved_window(row) or flags(row) or (row.get('ai') or {}).get('escalation_required') or row['kind'] not in ('Pricing','Booking','Rescheduling','Service information','Follow-up'):
        return 'Manual review only'
    return ''

def fresh(now):
    return dict(key=uid(),now=now.isoformat(),revision=uid(),cases={},runs=[],duplicates=0,simulated=True)

def event(state,c,action,actor,reason=''):
    c['events'].append(dict(id=uid(),at=state['now'],actor=actor,action=action,reason=reason,
                            status=c['status'],attempt=c['attempt'],simulated=True))

def stop(state,c,why,actor,status='Cancelled'):
    c.update(status=status,reason=why,approval=None,draft=None,priority='Normal')
    event(state,c,status,actor,why)

def schedule(state,c,p):
    rule=p.rules[c['rule']]
    if not rule.enabled or c['attempt']>rule.maximum:
        stop(state,c,'Rule disabled or limit reached','Scheduler','Suppressed')
        return
    delay=rule.first if c['attempt']==1 else rule.next
    earliest=dt(c['contact'])+timedelta(hours=max(delay,p.interval))
    due=window(max(earliest,dt(c.get('defer') or c['contact'])),p)
    c.update(status='Upcoming',due=due.isoformat(),earliest=earliest.isoformat(),policy=p.version,
        assigned=p.assignee,approval=None,draft=None,retries=0,reason='Awaiting customer response',priority='Normal')
    event(state,c,'Follow-up scheduled','Scheduler',c['rule'])

TERMINAL={'Cancelled','Completed','Suppressed'}
def reconcile(state,c,row,p,fingerprint):
    if c['status'] in TERMINAL:return
    mail=MockEmailProvider(state['cases'],state['now'])
    key=c['id']
    reason=eligible(row)
    if row['version']!=c['source']:reason='Inbox changed. Review conversation.'
    if mail.new_reply(key):reason='Customer responded'
    if c.get('blocked'):reason='Contact restricted'
    if mail.delivery_status(key)!='simulated_success' or (mail.last_outgoing(key) or {}).get('id')!=c.get('last'):
        reason='No confirmed simulated delivery'
    if reason:
        stop(state,c,reason,'Scheduler','Suppressed')
        return
    if c['policy']!=p.version:
        schedule(state,c,p)
        if c['status'] in TERMINAL:return
    if c['draft'] and c['draft']['fingerprint']!=fingerprint:
        c.update(draft=None,approval=None,status='Upcoming')
        event(state,c,'Draft invalidated','Scheduler','Knowledge changed')
    now,due=dt(state['now']),dt(c['due'])
    if c['status']!='Failed':
        c['priority']='High' if now>=due+timedelta(hours=p.deadline) else 'Normal'
        if not c['draft'] and now>=due:
            c['status']='Overdue' if c['priority']=='High' else 'Due Today'

def start(state,row,actor,p,rule):
    key=row['email_id']
    require(key not in state['cases'],'This conversation already has a simulation. Reset to start again.')
    rule=rule or {'Service information':'Missing information','Follow-up':'Decision pending'}.get(row['kind'],row['kind'])
    require(rule in DEFAULT or eligible(row),'Select a supported rule')
    require(rule in (row['kind'],'Missing information','Decision pending') or eligible(row),'Rule does not match inquiry')
    c=dict(id=key,source=row['version'],customer=row['customer_id'],name=row['name'],kind=row['kind'],rule=rule,
           status='New',events=[],messages=[],attempt=1,draft=None,approval=None,assigned=p.assignee,
           priority='Normal',due=None,contact=row['received'],policy=p.version,sent=0,revision=0,retries=0)
    state['cases'][key]=c
    c['events'].append(dict(id=uid(),action='Original inquiry',at=row['received'],actor=row['name'],reason=row['subject'],status='Received',simulated=True))
    event(state,c,'AI analysis','Simulated classifier',row['kind'])
    if eligible(row):
        stop(state,c,eligible(row),'Scheduler','Suppressed')
        return
    message={'Pricing':'Your requested estimate is ready for review. Do you have any questions?',
        'Booking':'Please share your preferred visit window for review.',
        'Missing information':'Could you share the remaining details about your service?',
        'Rescheduling':'Would you like us to review an alternative visit window?',
        'Decision pending':'Please let us know how you would like to proceed.'}[rule]
    event(state,c,'Employee response',actor,message)
    out=MockEmailProvider(state['cases'],state['now']).simulate_delivery(key,message,uid())
    c.update(last=out['id'],contact=state['now'])
    event(state,c,'Simulated delivery',actor,'Confirmed in mock provider only')
    schedule(state,c,p)

QUESTIONS={'Pricing':'Do you have any questions about the estimate?',
           'Booking':'Is there a preferred visit window you would like us to review?',
           'Missing information':'Could you share any remaining details about the cleaning you need?',
           'Rescheduling':'Would you still like help finding another visit window?',
           'Decision pending':'Would you like any help deciding how to proceed?'}

def draft(state,c,row,sources,actor):
    c['revision']+=1
    name=c['name'].split()[0]
    subject='Checking in about your cleaning inquiry'
    ai=row.get('ai') or {}
    extracted=ai.get('extracted_fields',{})
    service=row.get('service') or 'cleaning'
    if extracted.get('service_type') in ('standard cleaning','deep cleaning','office cleaning','move-out cleaning'):
        service=extracted['service_type']
    service=service if service.lower() in ('standard','deep','office','move-out','move-in','standard cleaning','deep cleaning','office cleaning','move-out cleaning') else 'cleaning'
    if service!='cleaning' and not service.endswith('cleaning'):service+=' cleaning'
    reason=c['rule']
    question=QUESTIONS[reason]
    outbound=MockEmailProvider(state['cases'],state['now']).last_outgoing(c['id'])
    if not outbound:raise ValueError('Missing outbound')
    if reason=='Booking' and (extracted.get('preferred_time') or 'preferred window' in row['body'].lower()):
        question='Would you like us to review your preferred visit window?'
    if c['sent'] and reason=='Pricing':
        question='Would any additional information help with your decision?'
    missing=(row.get('ai') or {}).get('missing_fields',[])
    if reason=='Missing information' and 'property_size' in missing:question='Could you share the approximate floor area?'
    opening=['I wanted to check in','Just following up','A quick note','Checking back','One more note'][c['attempt']-1]
    alternatives=[]
    for hi in ('Hi','Hello','Dear'):
        for close in ('Best','Thank you'):
            for tail in ('No rush.','Happy to help if needed.'):
                alternatives.append(f"{hi} {name},\n\n{opening} about your {service.lower()} request. {question} {tail}\n\n{close},\nBrightNest Cleaning Services")
    body=alternatives[(c['revision']-1)%len(alternatives)]
    context=dict(previous=outbound['id'],prior_messages=len(row.get('conversation_history',[])),
                 prior_followups=c['sent'],classification=ai.get('classification',row['kind']),missing=missing)

    c.update(draft=dict(context=context,subject=subject,body=body,options=alternatives,reason=reason,attempt=c['attempt'],
             checks=sources['checks'],next_action='Review and approve before simulated delivery',risk='Low',review_required=True,
             references=sources['references'],fingerprint=sources['fingerprint'],revision=c['revision'],simulated=True),
             approval=None,status='Awaiting Approval')
    event(state,c,'Follow-up generated',actor,f"Simulated draft v{c['revision']}")

def binding(c):
    return digest(json.dumps([c['draft'],c['policy'],c['last'],c['attempt'],c['source']],sort_keys=True))

def perform(state,c,row,action,value,actor,p,sources,checks,reviewer):
    now=dt(state['now'])
    key=c['id']
    mail=MockEmailProvider(state['cases'],state['now'])
    if action in ('reply','opt-out','booking','close','complaint','refund','automatic','ambiguous','failed','unknown','escalate','do-not-contact'):
        if action in ('failed','unknown'):
            if mail.last_outgoing(key):mail.last_outgoing(key)['status']=action
        if action in ('reply','automatic','ambiguous','complaint','refund','opt-out'):
            human=action not in ('automatic','ambiguous')
            text={'reply':'Thanks, I have an update.','automatic':'Automatic out-of-office message','ambiguous':'Unclear sender','complaint':'Complaint received','refund':'Refund dispute','opt-out':'Please stop contacting me.'}[action]
            mail.simulate_reply(key,'customer' if human else action,text)
            if human and not c.get('responded') and c.get('last'):
                c.update(responded=state['now'],hours=(now-dt(c['contact'])).total_seconds()/3600)
            event(state,c,'Customer reply' if human else 'Review incoming message',actor,text)
        if action in ('opt-out','do-not-contact'):c['blocked']=True
        if action=='booking':c['booked']=True
        c['inbox']='Inbox' if action=='reply' else 'Closed' if action in ('close','booking') else 'Manual review'
        stop(state,c,action,actor,'Cancelled' if action in ('reply','close','booking') else 'Suppressed')
        return
    require(c['status'] not in TERMINAL and c['status']!='Failed')
    if action in ('reject','cancel'):
        if action=='reject':require(c['draft'])
        stop(state,c,action,actor)
        return
    if action in ('snooze','reschedule'):
        try:
            if action=='reschedule':require(datetime.fromisoformat(value.replace('Z','+00:00')).tzinfo is not None)
            t=now+timedelta(hours=24) if action=='snooze' else dt(value)
        except ValueError:raise HTTPException(422,'Enter a time with UTC offset')
        require(t>now and (action=='snooze' or t>=dt(c['earliest'])),'Choose a later time within policy')
        c['defer']=t.isoformat()
        schedule(state,c,p)
        if action=='snooze':c['status']='Snoozed'
        event(state,c,action,actor,c['due'])
        return
    require(now>=dt(c['due']),'This follow-up is not due yet')
    if action in ('generate','regenerate'):
        require((action=='generate')== (c['draft'] is None))
        draft(state,c,row,sources,actor)
        return
    d=c['draft']
    require(d,'Generate a draft first')
    if action=='edit':
        require(value.strip() and value!=d['body'],'Enter a changed message')
        c['revision']+=1
        d.update(body=value,revision=c['revision'],risk='Low' if value in d['options'] else 'Manual review')
        c.update(approval=None,status='Awaiting Approval')
        event(state,c,'Draft edited',actor,'Approval cleared')
        return
    require(d['body'] in d['options'] and d['fingerprint']==sources['fingerprint'] and d['references']==sources['references'],
            'Use reviewed wording or escalate. Evidence must be current.')
    require(all(m['body']!=d['body'] for m in c['messages']),'Repeated message')
    if action=='approve':
        require(not c['approval'])
        require(set(checks)==set(d['checks']),'Review every required item')
        c.update(status='Approved',approval=dict(id=uid(),actor=actor,reviewer=reviewer,checks=checks,at=state['now'],binding=binding(c)))
        event(state,c,'Employee approval',actor,'Revision '+str(c['revision']))
        return
    require(action=='deliver' and c['approval'] and c['approval']['binding']==binding(c),'Explicit approval required')
    require(not mail.new_reply(key) and mail.delivery_status(key)=='simulated_success' and not c.get('blocked'))
    require(window(now,p)==now and now>=dt(c['earliest']),'Outside contact hours or minimum interval')
    require(p.rules[c['rule']].enabled and c['attempt']<=p.rules[c['rule']].maximum)
    out=mail.simulate_delivery(key,d['body'],c['approval']['id'])
    c.update(sent=c['sent']+1,last=out['id'],contact=state['now'],status='Completed',defer=None)
    event(state,c,'Follow-up delivered in simulation',actor,'Approved revision '+str(c['revision']))
    c.update(draft=None,approval=None)
    if c['attempt']<p.rules[c['rule']].maximum:
        c['attempt']+=1
        schedule(state,c,p)
