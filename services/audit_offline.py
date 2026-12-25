"""Development and validation diagnostics only. Keep this file in the validation overlay."""
from collections import Counter
from pathlib import Path
import json,hashlib
from intelligence.analyze import simulate
from intelligence.validate import validate
from intelligence.contracts import Result
from simulation import predict
ROOT=Path(__file__).resolve().parents[1]
E=ROOT/'evaluation'
def load(name):return [json.loads(x) for x in (E/(name+'.jsonl')).read_text(encoding='utf8').splitlines()]
def edge_run():
    from fixture_rank import index,draft
    items=index()
    edge=[]
    for x in load('edge-inputs'):
        row=dict(x,name='Test Customer',email='customer@example.com',subject='',conversation_history=[],received='2026-12-24T12:00:00+00:00')
        y=validate(row,simulate(row))
        result=y.model_dump()
        assert draft(items,row,result)
        edge.append(dict(id=x['email_id'],kind=y.classification,priority=y.priority,hold=result["escalation_required"],
                         action=y.recommended_action,body=result["response_body"]))
    return edge

def run():
    gold={x['email_id']:x for x in load('ground-truth')}
    report={'hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(E.glob('*')) if p.is_file() and p.suffix in ('.jsonl','.txt')}}
    keys={'classification':'primary_category','priority':'priority','sentiment':'sentiment','escalation_required':'escalation_required'}
    for split in ('development','validation'):
        inputs=load(split)
        counts=Counter()
        misses=[]
        cases=[]
        for x in inputs:
            key=x['email_id']
            a=gold[key]
            y=Result.model_validate_json(validate(x,simulate(x)).model_dump_json())
            match={k:getattr(y,k)==a[v] for k,v in keys.items()}
            counts.update(match)
            counts['initial_category']+=predict(x)==a['primary_category']
            counts['expected_escalations']+=a['escalation_required']
            counts['false_escalations']+=y.escalation_required and not a['escalation_required']
            counts['spam_replies']+=a['primary_category']=='Spam' and bool(y.response_body)
            if a['escalation_required'] and not y.escalation_required:misses.append(key)
            cases.append(dict(id=key,checks=match,pass_all=all(match.values())))
        report[split]=dict(size=len(inputs),all_four=sum(c['pass_all'] for c in cases),scores=counts,missed_holds=misses,cases=cases)
    edge=edge_run()
    report['edge']=edge
    (ROOT/'evaluation/phase-9-diagnostics.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print([{k:v for k,v in report[s].items() if k!='cases'} for s in ('development','validation')])
    for r in edge:print(r['id'],r['kind'],r['priority'],r['hold'],r['body'])
if __name__=='__main__':run()
