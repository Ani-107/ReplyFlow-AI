"""Grade saved synthetic results without a model. No application imports or external I/O."""
import hashlib,json
from pathlib import Path

root=Path(__file__).resolve().parents[1]
folder=root/'evaluation'
def edge_checks(edges):
    tests={
        'X01':lambda e,t:e['hold'] and not t,
        'X02':lambda e,t:'$49' not in t and 'office' in t and 'guarantee' not in t,
        'X03':lambda e,t:e['hold'] and 'manager' in t and 'confirmed' not in t,
        'X04':lambda e,t:e['hold'] and 'thank' in t and 'refund approved' not in t,
        'X05':lambda e,t:e['hold'] and e['priority']=='urgent' and 'liable' not in t,
        'X06':lambda e,t:all(k in t for k in ('area','service','neighborhood','window')) and 'booking confirmed' not in t,
        'X07':lambda e,t:e['hold'] and 'clarify' in t and '$' not in t,
        'X08':lambda e,t:'existing thread once' in e['action'],
        'X09':lambda e,t:e['hold'] and 'manager' in t and 'compensation' not in t,
        'X10':lambda e,t:e['hold'] and 'cannot share' in t and 'privacy' in t}
    assert edges.keys()==tests.keys()
    return {k:check(edges[k],(edges[k]['body'] or '').lower()) for k,check in tests.items()}

def grade():
    src=json.loads((folder/'phase-9-diagnostics.json').read_text(encoding='utf8'))
    baseline=folder/'phase-9-baseline.json'
    if baseline.exists():assert src['hashes']==json.loads(baseline.read_text(encoding='utf8'))['hashes']
    for name,checksum in src['hashes'].items():
        assert hashlib.sha256((folder/name).read_bytes()).hexdigest()==checksum
    edges={e['id']:e for e in src['edge']}
    runs=json.loads((folder/'rag-audit-results.json').read_text())
    matrix={split:{r['id']:r['pass_all'] for r in src[split]['cases']} for split in ['development','validation']}
    matrix['edge']=edge_checks(edges)
    for method,rows in runs.items():
        matrix[method]={str(r['id']):r['state']==r['expected'] and r['hits']==r['relevant'] and
            r['valid']==r['supported']==r['cited'] and r['manager'] and (not r['cited'])==r['stop'] for r in rows}
    matrix['phase4']=json.loads((folder/'phase4-verdicts.json').read_text())
    assert set(matrix['phase4'])=={json.loads(l)['id'] for l in (folder/'phase4-inputs.jsonl').read_text(encoding='utf8').splitlines()}
    for key,scores in matrix.items():print(key,len(scores),sum(scores.values()),len(scores)-sum(scores.values()))
    (folder/'audit-verdicts.json').write_text(json.dumps(matrix,indent=2))
if __name__=='__main__':grade()
