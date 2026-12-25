"""Build the demo transcript on an isolated clock and a throwaway database."""
import json,tempfile
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
import main,followups
from engagement import dt
from test_engagement import run,state

def report():
    with tempfile.TemporaryDirectory() as folder, patch.object(main,'DB',str(Path(folder)/'sample.sqlite')), patch.object(followups,'clock',lambda:dt('2027-01-04T18:00:00Z')):
        c=TestClient(main.app)
        c.get('/api/state')
        run(c,'schedule')
        run(c,'advance-time','48')
        first=run(c,'process-jobs')
        run(c,'process-jobs')
        approved=run(c,'approve')
        assert approved['draft']['body']==first['draft']['body']
        run(c,'deliver')
        run(c,'advance-time','24')
        final=run(c,'reply')
        return dict(simulated=True,example={k:v for k,v in first['draft'].items() if k not in ('options','fingerprint')},events=final['events'],metrics=state(c)['analytics'])

if __name__=='__main__':
    data=report()
    print(data['metrics'])
    (Path(__file__).resolve().parents[1]/'docs/follow-up-example.json').write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf8')
