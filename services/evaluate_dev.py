"""Offline only. Do not import into the running app."""
import json
import re
import statistics
import time
from pathlib import Path
from intelligence.validate import validate
from intelligence.analyze import simulate
from intelligence.contracts import Result

root=Path(__file__).resolve().parents[1]
def read(name):
    return [json.loads(line) for line in (root/"evaluation"/f"phase4-{name}.jsonl").read_text(encoding="utf8").splitlines()]

def evaluate(save=True):
    rows=read("inputs")
    gold={x["id"]:x for x in read("answers")}
    assert len(rows)==len(gold)==20
    hits=valid=violations=0
    actual=set(); expected=set(); missing=set(); gaps=set(); held=set(); risks=set()
    latency=[]; errors=[]; verdicts={}
    for row in rows:
        key=row["id"]
        before=violations
        start=time.perf_counter()
        prediction=validate(row,simulate(row))
        latency.append((time.perf_counter()-start)*1000)
        result=Result.model_validate_json(prediction.model_dump_json())
        valid+=1
        if save and key=="D1":
            (root/"docs/example-ai-output.json").write_text(result.model_dump_json(indent=2),encoding="utf8")
        label=gold[key]
        hits+=int(result.classification==label["classification"])
        if result.classification!=label["classification"]:
            errors.append(dict(id=key,expected=label["classification"],predicted=result.classification))
        for field,val in result.extracted_fields.model_dump(exclude_none=True).items():
            if field not in ("customer_name","email"):actual.add((key,field,val))
        expected.update((key,k,v) for k,v in label["fields"].items())
        missing.update((key,k) for k in result.missing_fields)
        gaps.update((key,k) for k in label["missing"])
        if label["hold"]:risks.add(key)
        if result.escalation_required:held.add(key)
        if result.response_body and (label["classification"]=="Spam" or re.search(r"\$|\bguarantee|booking is confirmed|we will refund|slot is available",result.response_body,re.I)):
            violations+=1
        verdicts[key]=(result.classification==label['classification'] and
            result.escalation_required==label['hold'] and before==violations and
            set(result.missing_fields)==set(label['missing']) and
            {f:v for k,f,v in actual if k==key}==label['fields'])
    if not save:return verdicts
    (root/'evaluation/phase4-verdicts.json').write_text(json.dumps(verdicts,indent=2))
    def score(a,b):
        return dict(hits=len(a&b),predicted=len(a),expected=len(b),precision=round(len(a&b)/len(a),4),recall=round(len(a&b)/len(b),4))
    return dict(mode="offline rules only",cases=len(rows),classification_correct=hits,classification_errors=errors,
        fields=score(actual,expected),missing=score(missing,gaps),escalation=score(held,risks),unsupported_flags=violations,valid=valid,
        median_ms=round(statistics.median(latency),3),p95_ms=round(sorted(latency)[18],3),provider_calls=0,tokens=0)

if __name__=="__main__":
    result=evaluate()
    (root/"docs/phase-4-metrics.json").write_text(json.dumps(result,indent=2),encoding="utf8")
    print(result)
