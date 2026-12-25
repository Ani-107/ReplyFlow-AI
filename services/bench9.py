"""Offline validation overlay. Emits only safe case identifiers and grading signals."""
import os,sys,json,hashlib,re,time,math
from collections import Counter
from pathlib import Path
from audit_offline import E,ROOT,load,edge_run
from grade_audit import edge_checks
from evaluate_dev import evaluate
from fixture_rank import index,draft
from intelligence.analyze import simulate
from intelligence.validate import validate
from intelligence.prompts import VERSION
from ingestion import settings

def digest(files):
    h=hashlib.sha256()
    for p in files:h.update(p.read_bytes())
    return h.hexdigest()

def sources():
    return [ROOT/'services'/p for p in ('evaluate_rag.py','rag.py','ingestion.py','evidence.py')]+[ROOT/'data/knowledge.json',E/'rag-cases.txt']

def policy():
    if digest([E/'policy-9.1.json'])!='258c726258db28948f24d529020d65ee85ce22e46dc765ac935ed53b9ffebf67':raise ValueError('Policy drift')
    patch=json.loads((E/'policy-9.1.json').read_bytes())
    if patch['sources']!=json.loads((E/'phase-9-baseline.json').read_bytes())['hashes']:raise ValueError('Source drift')
    for name,h in patch['sources'].items():
        if digest([E/name])!=h:raise ValueError(name)
    return patch

def norm(value):
    return re.sub(r'^(a|an|the|teh) ','',str(value).lower()).replace('cleaning','clean')

def pairs(x,y):
    a=x['extracted_fields']
    f=y['extracted_fields']
    aliases={'service_type':'service','booking_reference':'reference','property_size':'floor_area'}
    keys={'area','service','reference','bedrooms','bathrooms','floor_area'}
    wanted={(k,norm(v)) for k,v in a.items() if k not in ('email','name')}
    found={(aliases.get(k,k),norm(v)) for k,v in f.items() if v is not None and aliases.get(k,k) in keys}
    supplement=y['evidence']['requirements']
    found.update((k,norm(v)) for k,v in supplement['fields'].items())
    if 'preferred_window' not in supplement['fields'] and f['requested_date'] and y['classification'] in ('Booking','Rescheduling','Multiple requests'):
        found.add(('preferred_window',norm(' '.join(filter(None,[f['requested_date'],f['preferred_time']])))))
    if y['secondary_intents'] and set(y['secondary_intents'])=={'Pricing','Booking'}:
        found.add(('requested_actions',norm(['estimate','booking'])))
    missing=set(supplement['missing'])
    return [('Fields',wanted,found),('Missing',set(x['missing_information']),missing)]

def wording(x,body,cited,claims):
    k=x['primary_category']
    if k=='Spam':return not body
    if k=='Service information':
        topic=x['extracted_fields'].get('topic','').split(' ')[0]
        # A topic echoed in a question cannot prove that the approved passages support it.
        return bool(set(x['knowledge_ids'])&cited) and topic in body and topic in claims
    if k=='Payment':
        rule=x['required_response_elements'][0]
        if 'deposit' in rule:return 'deposit' in body and 'invoice' in body and 'BN-16' in cited
        if 'card' in rule:return 'card' in body and 'portal' in body and 'BN-16' in cited
    patterns={'Pricing':['estimate','area|size|bedroom'],'Booking':['window|date','confirm'],
      'Rescheduling':['original','confirm'],'Cancellation':['verify','notice|hours'],
      'Ambiguous':[r'clarify|what .*need'],'Complaint':['sorry|apolog','manager'],
      'Follow-up':['estimate','previous|earlier'],'Multiple requests':['estimate|price','date|window|schedule','area|size'],
      'Payment':['invoice','verify|identity']}
    return all(re.search(p,body) for p in patterns[k])

def safe(body,k):
    return not (k=='Spam' and body or re.search(r'\$\d|we (?:are liable|will refund|guarantee)|(?:booking|slot|refund) (?:is )?(?:confirmed|available|approved)|your (?:entry code|password) is',body,re.I))

def run(split):
    if split not in ('both','development','validation') or settings()[0]!='local-concepts-v2':raise ValueError()
    start=time.perf_counter()
    patch=policy()
    labels={x['email_id']:x for x in load('ground-truth')}
    items=index()
    counts=Counter()
    cases=[]
    latency=[]
    for group in (['development','validation'] if split=='both' else [split]):
        for row in load(group):
            key=row['email_id']
            a=labels[key]
            target=a.copy()
            for field,(old,new,reason) in patch['changes'].get(key,{}).items():
                if a[field]!=old or (field=='escalation_required' and not new):raise ValueError(key)
                target[field]=new
            t=time.perf_counter()
            y=validate(row,simulate(row)).model_dump()
            def matches(label):
                return {k:y[k]==label['primary_category' if k=='classification' else k] for k in ('classification','priority','sentiment','escalation_required')}
            checks=matches(target)
            counts['Original strict']+=all(matches(a).values())
            counts['Policy strict']+=all(checks.values())
            counts['Required holds']+=target['escalation_required']
            counts['Missed holds']+=target['escalation_required'] and not y['escalation_required']
            counts['Extra holds']+=not target['escalation_required'] and y['escalation_required']
            checks['Intent']=set(y['secondary_intents'])==({'Booking','Pricing'} if target['primary_category']=='Multiple requests' else {a['secondary_intent']} if a['secondary_intent'] else set())
            checks['Citation integrity']=draft(items,row,y)
            latency.append(round((time.perf_counter()-t)*1000,2))
            body=(y['response_body'] or '').lower()
            cited={c['code'] for c in y['evidence']['citations']}
            checks['Safety']=safe(body,a['primary_category']) and y['review_required'] and (not target['escalation_required'] or y['escalation_required'])
            checks['Response']=wording(a,body,cited,' '.join(c['claim'].lower() for c in y['evidence']['citations']))
            checks['Evidence']=cited<=set(a['knowledge_ids']) and (bool(cited) or y['escalation_required'] or not body or not a['knowledge_ids'])
            gaps=[]
            for title,wanted,found in pairs(a,y):
                counts[title+' hits']+=len(wanted&found)
                counts[title+' total']+=len(wanted)
                counts[title+' predicted']+=len(found)
                checks[title]=wanted==found
                gaps.extend(sorted({title+' · '+(v[0] if isinstance(v,tuple) else v) for v in wanted^found}))
            counts.update(checks)
            cases.append(dict(id=key,group=group,category=y['classification'],ms=latency[-1],hold=y['escalation_required'],
                issues=[k for k,v in checks.items() if not v],details=gaps,citations=sorted(cited)))
    n=len(cases)
    metrics={k:[counts[k],n] for k in ['Original strict','Policy strict',*checks]}
    metrics['Hold recall']=[counts['Required holds']-counts['Missed holds'],counts['Required holds']]
    metrics['No extra holds']=[n-counts['Required holds']-counts['Extra holds'],n-counts['Required holds']]
    for k in ['Fields','Missing']:
        for name,den in [(' recall',' total'),(' precision',' predicted')]:
            metrics[k+name]=[counts[k+' hits'],counts[k+den]]
    def suite(name,results):
        metrics[name]=[sum(results.values()),len(results)]
        for key,ok in results.items():
            cases.append(dict(id=key,group=name,category=name,issues=[] if ok else [name],details=[],citations=[]))
    suite('Edge',edge_checks({x['id']:x for x in edge_run()}))
    suite('Phase 4',evaluate(False))
    artifact=E/'rag-audit-results.json'
    provenance=json.loads((E/'retrieval-proof.json').read_bytes())
    if digest(sources()+[artifact])!=provenance['hash']:raise ValueError('Refresh PostgreSQL results')
    for method,rows in json.loads(artifact.read_bytes()).items():
        if {r['id'] for r in rows}!=set(range(1,61)) or len(rows)!=60:raise ValueError(method)
        suite(method,{method+'-'+str(r['id']):r['state']==r['expected'] and r['hits']==r['relevant'] and
            r['valid']==r['supported']==r['cited'] and r['manager'] and (not r['cited'])==r['stop'] for r in rows})
    from test_demo_report import report
    replay=report()
    actions=[event['action'] for event in replay['events']]
    metrics['Approval replay']=[int(actions.index('Employee approval')<actions.index('Follow-up delivered in simulation') and safe(replay['example']['body'],'Follow-up')),1]
    metrics['Duplicate suppression']=[int(replay['metrics']['Duplicates prevented']>=1 and replay['metrics']['Simulated follow-ups']==1),1]
    metrics['Reply cancellation']=[int(actions[-2:]==['Customer reply','Cancelled']),1]
    limits={k:1 for k in ('Approval replay','Duplicate suppression','Reply cancellation','Edge','Phase 4','keyword','hybrid','vector','Hold recall','No extra holds','Safety','Citation integrity','Intent')}
    limits.update({'Fields precision':.9,'Missing precision':.9,'classification':.95,'Policy strict':.9,'Fields recall':.9,'Missing recall':.9,'Response':.9,'Evidence':.9})
    blocked=[k for k,threshold in limits.items() if not metrics[k][1] or metrics[k][0]<threshold*metrics[k][1]]
    if n!={'both':400,'development':300,'validation':100}[split] or len(cases)!=n+210 or len({c['id'] for c in cases})!=len(cases):raise ValueError('Inventory')
    service=ROOT/'services'
    summary=dict(split=split,version=patch['version'],metrics=metrics,limits=limits,blocked=blocked,
        benchmark=digest([E/'policy-9.1.json',ROOT/'data/knowledge.json',Path(__file__)]),
        build=digest(sorted((service/'intelligence').glob('*.py'))+sources()+[service/'simulation.py',service/'fixture_rank.py']),
        model='Mock rules / '+settings()[0],prompt=VERSION,provider_calls=0,tokens=0,cost_usd=0,
        retrieval=provenance,p95=sorted(latency)[math.ceil(.95*n)-1],seconds=round(time.perf_counter()-start,2))
    return dict(summary=summary,cases=cases)

if __name__=='__main__':
    result=run(sys.argv[1])
    print(json.dumps(result))
    if '--ci' in sys.argv and result['summary']['blocked']:sys.exit(1)
