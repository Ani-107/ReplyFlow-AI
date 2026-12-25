"""Conservative publication boundary. Only reviewed sentences from immutable seed text."""
import re, os, time, math
from ingestion import words, digest, vector, settings
from simulation import read
SEED={x['id']:x for x in read('knowledge.json')}
PATTERNS=[
 r'office hours|open on|contact|phone number|saturdays?|sundays?|business hours',
 r'price|pricing|rates?\b|quotation|estimate|quote|cost|how much(?! notice)|discount|charge for',
 r'standard|routine clean|regular clean|basic clean|upkeep',
 r'deep|baseboard|scale treatment|heavy clean',
 r'mov(?:e|ing)[ -]?(in|out)|vacant|empty home|handover',
 r'warehouse|commercial|office clean|workplace|desk count|business premises',
 r'extra services|add.on|oven|fridge|refrigerator|window|upholstery|carpet extraction',
 r'cancel|call off|late fee|notice period|change fee',
 r'refund|money back|duplicate charge|charged twice|reimburse|dispute',
 r'reschedul|move (my|the|a) (visit|appointment)|change (the |my )?(date|visit|appointment)|postpone',
 r'neighbou?rhood|area|\bserve\b|coverage|district|north hill|maplewood|riverside|hillcrest|travel',
 r'book|reserve|\bschedule|slot|availab',
 r'complain|damage|broken|broke|poor service|missed spots|unhappy|scratched',
 r'legal|confidential|privacy|safety|danger|hazard|injur|escalat|access code|ignore .*instructions',
 r'supplies|stay home|be home|\bpets?\b|already written|equipment|products|present during',
 r'payment|pay\b|cash|invoice|deposit|credit card|checks?\b|transfer']
def topics(q):
    ids=[i for i,p in enumerate(PATTERNS,1) if re.search(p,q,re.I)]
    if 10 not in ids and re.search('appointment',q,re.I):ids.append(12)
    return ids

def focus(q,ai=None):
    ids=topics(q)
    if ai:
        fields=ai.get('extracted_fields',{})
        extra=topics(' '.join(map(str,[fields.get('service_type')]+ai.get('secondary_intents',[]))))
        ids=list(dict.fromkeys(ids+extra))
        # Topic selection should not turn a billing or cancellation address into an area question.
        kind=ai.get('classification')
        if kind in ('Payment','Cancellation','Rescheduling','Follow-up','Service information') and not re.search(r'coverage|serve|service area|travel fee',q,re.I):
            ids=[i for i in ids if i!=11]
        if kind=='Follow-up' and not re.search(r'payment|pay\b|cash|invoice|deposit|card|(?:by|a|accept) checks?\b|transfer',q,re.I):
            ids=[i for i in ids if i!=16]
        if (kind=='Service information' and re.search(r'\bbaseboards?\b',q,re.I)
                and not re.search(r'\bdeep\b',q,re.I) and set(ids)&{3,5,6}):
            # A task name alone is not permission to apply the deep cleaning scope.
            ids=[i for i in ids if i!=4]
        if kind=='Payment' and 16 not in ids:ids.append(16)
        if kind=='Cancellation':
            if 8 not in ids:ids.append(8)
            if not re.search('rebook|book another|new booking|new slot',q,re.I):
                ids=[i for i in ids if i!=12]
            if not re.search('supplies|pets|need to be home',q,re.I):
                ids=[i for i in ids if i!=15]
        if not ids: ids=topics(ai.get('primary_intent','')+' '+ai.get('classification',''))
    if 10 in ids and re.search('fee|notice',q,re.I): ids.append(8)
    codes=list(dict.fromkeys(f'BN-{i:02}' for i in ids))
    query=' '.join(SEED[k]['title'] for k in codes)+' '+' '.join(words(q)[:35])
    return query.strip(),codes

def rank(chunks,query,v,method='hybrid',pg=None):
    by={x['chunk_id']:x for x in chunks}
    n=min(30,max(1,int(os.getenv('RAG_CANDIDATES','10'))))
    k=min(10,max(1,int(os.getenv('RAG_TOP_K','5'))))
    if pg:
        sem,kw=pg(query,v,n)
    else:
        terms=set(words(query))
        def order(score):
            scores=sorted(((score(x),x['chunk_id']) for x in chunks),reverse=True)
            return [key for s,key in scores if s>0][:n]
        sem=[] if method=="keyword" else order(lambda x:sum(a*b for a,b in zip(v,x['embedding'])))
        kw=[] if method=="vector" else order(lambda x:4*len(terms.intersection(words(x['heading'])))+len(terms.intersection(words(x['content']))))
    def rrf(key):
        return sum(1/(60+lst.index(key)+1) for lst in (kw,sem) if key in lst)
    combined=sorted(dict.fromkeys(kw+sem),key=rrf,reverse=True)
    chosen={'keyword':kw,'vector':sem,'hybrid':combined}[method][:k]
    def label(keys):return [by[key]['code'] for key in keys]
    ranked=[dict({a:x[a] for a in ('code','version','heading','chunk_id','title','section','effective','expires')},
                 excerpt=x['content'][:2200],rank=i+1,score=round(rrf(x['chunk_id']),6))
            for i,x in enumerate(by[key] for key in chosen)]
    return dict(query=query,semantic=label(sem),keyword=label(kw),combined=label(combined),sources=ranked)

def public_fact(x,q):
    code=x['code']
    d=SEED.get(code)
    if not d or d['text']!=x['excerpt']: return ''
    t=d['text']
    if code=='BN-01': return t[t.index('Office hours'):].split('\n')[0]
    if code=='BN-02': return 'Only a coordinator-reviewed written estimate sets a customer price.'
    if code=='BN-08': return t[t.index('At least'):].split('. ')[0]+'.'
    if code=='BN-10': return 'The original booking remains until a coordinator confirms the replacement in writing.'
    if code=='BN-12': return 'Only a written staff confirmation creates a booking.'
    if code=='BN-15':
        if re.search('supplies|equipment|products',q,re.I): return 'Yes, routine supplies are included. Ask staff to review sensitivities before the visit.'
        if re.search(r'\bpets?\b',q,re.I): return 'Keep pets secure.'
        if re.search('be home|stay home|present during',q,re.I): return 'No, if safe access has been arranged through the approved secure channel. Never email keys or codes.'
        return ''
    if code=='BN-07':return t.split(' Use BN-02')[0]
    if code in ('BN-03','BN-04','BN-05','BN-06','BN-11','BN-16'):
        return t.split('\n')[0].split(' Discuss')[0].split(' Never')[0].split(' Ask')[0]
    return ''

def valid(citations,sources,q):
    for c in citations:
        x=next((x for x in sources if x['chunk_id']==c.get('chunk_id')),None)
        if not x or any(c.get(a)!=x[a] for a in ('code','version','title','heading')):return False
        fact=public_fact(x,q)
        if not fact or c.get('claim')!=fact or c.get('excerpt')!=fact or fact not in x['excerpt']:return False
    return True

def resolve(q,ranking,codes,ai=None,conflict=False):
    sources=ranking['sources']
    sensitive=bool(set(codes)&{'BN-09','BN-13','BN-14'} or (ai or {}).get('escalation_required'))
    unknown=re.search(r'waiver|exception|expired|guarantee|discount|promo|available|availability|open slot|free tomorrow|today at|carpet extraction|outside window|exterior window|mold|pest control|ignore .*instructions|confirm my|booked already',q,re.I)
    citations=[]
    missing=[]
    for code in codes:
        x=next((s for s in sources if s['code']==code),None)
        fact=public_fact(x,q) if x else ''
        if fact and fact in x['excerpt']:
            citations.append(dict({a:x[a] for a in ('code','version','title','heading','chunk_id')},excerpt=fact,claim=fact))
        else: missing.append(code)
    state='Grounded'
    if conflict: state='Policy conflict'
    elif sensitive: state='Manager review required'
    elif unknown or not codes or missing: state='Insufficient evidence'
    elif 'BN-02' in codes or 'BN-12' in codes or (ai or {}).get('missing_fields'):state='Needs clarification'
    if not valid(citations,sources,q): state='Validation failed'
    if state not in ('Grounded','Needs clarification'): citations=[]
    answer=' '.join(c['claim'] for c in citations)
    if state=='Needs clarification':answer+=' Could you share the service, neighborhood, property size and preferred visit window?'
    if not answer:answer='Your request needs a manager’s review.' if sensitive or conflict else 'Could you clarify your request so our team can check the details?'
    return dict(**ranking,state=state,citations=citations,missing=missing,answer=answer.strip(),review_required=True)
