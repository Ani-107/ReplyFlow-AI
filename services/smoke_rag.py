"""Five opt-in questions, three approved synthetic documents. Run against a disposable dev tenant only."""
import asyncio,getpass,os,sys
from identity import identity
from intelligence.store import session
from intelligence.client import request_plan
from intelligence.validate import validate
from intelligence.usage import config
from rag import ensure,manager,rows,publish,record,limit,retrieve,ground,SEED,settings

questions=['What is the cancellation policy?','Do you take cash?','What does deep cleaning include?',
           'How do I cancel and when is payment due?','Can you guarantee an opening tomorrow?']
async def run():
    if sys.argv[1:]!=['--confirm-paid'] or os.getenv('CONFIRM_DEV_ORG')!=os.getenv('REPLYFLOW_ORG_ID',''):
        raise SystemExit('Disabled. Confirm the synthetic development tenant and opt in explicitly.')
    cfg=config()
    if cfg['mode']!='live' or not cfg['ready'] or settings()[0].startswith('local') or cfg['daily']<5:
        raise SystemExit('Live configuration missing.')
    print('Paid test using',settings(),cfg['model'])
    user=identity('Bearer '+getpass.getpass('Development user access token: '))
    if input('Confirm paid index and five questions by typing RUN FIVE: ')!='RUN FIVE':return
    with session(user,None) as s:
        manager(s)
        ensure(s)
        limit(s)
        docs=rows(s)
        if len(docs)!=16 or any(d['state']!='Approved' or d['version']!=1 or d['text']!=SEED[d['id']]['text'] or
               d['title']!=SEED[d['id']]['title'] or d['expires'] or d['index_status']=='Archived' for d in docs):
            raise SystemExit('Use an untouched synthetic development workspace.')
        subset=[d for d in docs if d['id'] in ('BN-04','BN-08','BN-16')]
        if len(subset)!=3 or any(d['active'] and d not in subset for d in docs):raise SystemExit('Unexpected scope.')
        info=publish(s,subset,paid=True)
        record(s,0,info['chunks'],info['tokens'])
        print(info)
    for i,q in enumerate(questions):
        if i and i%cfg['minute']==0:await asyncio.sleep(61)
        with session(user,None) as s:
            manager(s)
            docs=[d for d in rows(s) if d['active']]
            if len(docs)!=3 or any(d['id'] not in ('BN-04','BN-08','BN-16') or d['text']!=SEED[d['id']]['text'] for d in docs):raise SystemExit('Index changed.')
            e=retrieve(s,q,paid=True)
        row=dict(subject='Cleaning question',body=q,name='Taylor Sample',email='taylor@example.com',
            received='2026-12-24T12:00:00+00:00',conversation_history=[],_rag=e,_requirements={})
        meter={'attempts':0}
        result=validate(row,await request_plan(row,cfg['model'],meter)).model_dump()
        ground(row,result)
        print(i+1,e['state'],[c['code'] for c in e['citations']],e['tokens'],meter)
        if i<4 and not e['citations'] or i==4 and e['citations']:raise SystemExit('Review evidence before proceeding.')
if __name__=='__main__':
    try:asyncio.run(run())
    except Exception as exc:raise SystemExit('Smoke stopped: '+type(exc).__name__) from None
