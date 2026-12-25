"""Single-worker deployment boundary. Public demo state is intentionally ephemeral."""
import sys,asyncio,os,json,time,secrets,tempfile,logging,re,sqlite3
from pathlib import Path
from contextvars import ContextVar
from collections import Counter
from datetime import datetime,timezone
from fastapi.responses import JSONResponse
from starlette.middleware.gzip import GZipMiddleware

session_path=ContextVar('demo_path',default=None)
get=os.getenv

def configure():
    env=get('APP_ENV','local')
    demo=get('DEMO_MODE','false')=='true'
    hosted=env in ('demo','staging','production')
    if get('K_SERVICE') and not hosted:raise RuntimeError('Hosted profile required')
    if get('DEMO_MODE','false') not in ('true','false') or (env in ('staging','production') and demo):raise RuntimeError('Invalid demo profile')
    if hosted and (get('FRONTEND_URL')==get('BACKEND_URL') or not re.fullmatch('[a-zA-Z0-9_-]{32,128}',get('PROXY_SECRET','')) or get('PROXY_SECRET')==get('OPERATOR_TOKEN')):
        raise RuntimeError('Invalid service credentials or origin')
    if env not in ('local','test','staging','demo','production') or (env=='demo' and not demo):
        raise RuntimeError('Invalid application environment')
    if any(get(k,'false')!='false' for k in ('GMAIL_INTEGRATION_ENABLED','GMAIL_SEND_ENABLED','SEND_ENABLED','FOLLOW_UP_SCHEDULER_ENABLED','LIVE_AI_EVALUATION_ENABLED')):
        raise RuntimeError('Delivery, scheduler and live evaluation are locked')
    if hosted and (not re.fullmatch(r'https://[a-zA-Z0-9.-]+',get('FRONTEND_URL','')) or len(get('PROXY_SECRET',''))<32 or not re.fullmatch(r'https://[a-zA-Z0-9.-]+',get('BACKEND_URL',''))):
        raise RuntimeError('Configure HTTPS origins and proxy authentication')
    if demo and get('REPLYFLOW_MODE','mock')!='mock' or hosted and not demo and get('REPLYFLOW_MODE')!='supabase':
        raise RuntimeError('Storage mode forbidden')
    if demo or hosted:
        if any(get(k,'mock')!='mock' for k in ('AI_MODE','EMBEDDING_MODE')) or (demo and any(get(k) for k in ('OPENAI_API_KEY','DATABASE_URL','SUPABASE_PUBLISHABLE_KEY'))):
            raise RuntimeError('Remove provider credentials and use simulation')
    if any(get(k,'mock') not in ('mock','live') for k in ('AI_MODE','EMBEDDING_MODE')):raise RuntimeError('Invalid AI mode')
    if get('AI_MODE')=='live' and (not get('OPENAI_API_KEY') or get('OPENAI_MODEL')!='gpt-5.4-mini' or get('REPLYFLOW_MODE')!='supabase'):raise RuntimeError('Live model configuration invalid')
    if not re.fullmatch(r'[\w.-]{1,64}',get('APP_VERSION','10-local')):raise RuntimeError('Invalid version')
    return env,demo,hosted

def install(app,connect):
    env,demo,hosted=configure()
    version=get('APP_VERSION','10-local')
    root=Path(tempfile.mkdtemp(prefix='rf-')) if demo else None
    sessions={}
    counts=Counter()
    durations=Counter()
    quotas=Counter()
    buckets={}
    def number(k,v):
        n=int(get(k,str(v)))
        if n<1:raise RuntimeError('Invalid limit '+k)
        return n
    ttl=number('DEMO_TTL_SECONDS',1800)
    maximum=number('DEMO_MAX_SESSIONS',24)
    rpm=number('REQUESTS_PER_MINUTE',120)
    timeout=number('REQUEST_TIMEOUT_SECONDS',55)
    concurrency=asyncio.Semaphore(number('AI_CONCURRENCY',2))
    for name in ('DEMO_STARTS_PER_MINUTE','DEMO_AI_LIMIT','AI_ORG_LIMIT','AI_APP_LIMIT','AI_MAX_BYTES','EVALUATION_LIMIT','AI_MAX_OUTPUT_TOKENS','AI_MINUTE_LIMIT','AI_DAILY_LIMIT','EMBEDDING_BATCH_LIMIT'):
        number(name,1)
    if get('AI_DISABLED','false') not in ('true','false'):raise RuntimeError('Invalid AI disable switch')
    def exceeded(key,limit,period=60):
        slot=int(time.time()//period)
        last,n=buckets.get(key,(slot,0))
        n=n+1 if slot==last else 1
        buckets[key]=(slot,n)
        return n>limit
    def remove(token):
        entry=sessions.pop(token,None)
        if entry:
            for suffix in ('','-journal','-shm','-wal'):
                try:Path(str(entry[1])+suffix).unlink(missing_ok=True)
                except OSError:pass
            for k in ('api','ai'):buckets.pop((k,token),None)
    def fail(status,msg,**kw):return JSONResponse(dict(detail=msg,**kw),status)
    @app.get('/health/live')
    @app.get('/health')
    def live():return {'status':'ok'}
    @app.get('/version')
    def release():return {'service':'replyflow','version':version}
    @app.get('/health/ready')
    def ready():
        from contextlib import closing
        try:
            if get('REPLYFLOW_MODE')=='supabase':
                import postgres
                with closing(postgres.connect()) as db,db.cursor() as c:
                    c.execute('select id from evaluation_reports limit 0')
                    c.execute("select 1 from pg_extension where extname='vector'")
                    if not c.fetchone():raise ValueError()
            else:
                with closing(sqlite3.connect(':memory:')) as db:db.execute('select 1')
                data=Path(__file__).resolve().parents[1]/'data'
                if not all((data/name).is_file() for name in ('messages.jsonl','knowledge.json','summary.json')):raise ValueError()
                if demo and (not os.access(root,os.W_OK) or not Path(__file__).with_name('snapshot.json').is_file()):raise ValueError()
            return {'status':'ready'}
        except Exception:return fail(503,'Dependency unavailable')
    @app.get('/api/system')
    def system():
        return dict(version=version,environment=env,requests=dict(counts),duration_ms=dict(durations),sessions=len(sessions),scheduler='disabled',delivery='simulated',ai_requests=quotas['ai'])
    @app.get('/api/system/dashboard')
    def dashboard():
        from starlette.responses import HTMLResponse
        from html import escape
        rows=''.join(f'<tr><td>{escape(k)}</td><td>{v}</td></tr>' for k,v in sorted(counts.items()))
        return HTMLResponse(f'''<!doctype html><title>System Health</title><style>body{{font:17px system-ui;padding:5%;background:#f4f8ff;color:#162748}}td,th{{padding:12px;background:white;text-align:left}}</style>
        <h1>ReplyFlow · System Health</h1><p>{env} · {version} · Current process</p><p>AI requests {quotas["ai"]} · Active sessions {len(sessions)} · Scheduler disabled · Simulated mail</p>
        <table><tr><th>Operation and status</th><th>Count</th></tr>{rows}</table><h2>Cumulative duration (ms)</h2><pre>{escape(json.dumps(durations,indent=2))}</pre>''')
    @app.middleware('http')
    async def boundary(req,call_next):
        path=req.url.path
        start=time.monotonic()
        rid=secrets.token_hex(12)
        op=next((x for x in ('health','version','ai','knowledge','rag','state','threads','follow-ups','simulation','reviews','evaluations','demo','system','manage') if path.split('/')[2 if path.startswith('/api/') else 1]==x),'other')
        async def dispatch():
            if path=='/health/ready' and exceeded('readiness',60):return fail(429,'Readiness limit')
            if path in ('/health','/health/live','/health/ready','/version'):return await call_next(req)
            if hosted and not secrets.compare_digest(req.headers.get('x-rf-proxy','').encode(),get('PROXY_SECRET').encode()):return fail(403,'Private API')
            if req.method not in ('POST','GET'):return fail(405,'Method unavailable')
            if req.method=='POST':
                if hosted and req.headers.get('origin')!=get('FRONTEND_URL'):return fail(403,'Origin denied')
                if req.headers.get('content-type','').split(';')[0].strip().lower()!='application/json':return fail(415,'JSON required')
                limit=65536 if demo else 1500000
                if not re.fullmatch('[0-9]{1,9}',req.headers.get('content-length','')) or int(req.headers['content-length'])>limit:return fail(413,'Request too large')
                if len(await req.body())>limit:return fail(413,'Request too large')
            if op=='system':
                key=get('OPERATOR_TOKEN','')
                if len(key)<32 or not secrets.compare_digest(req.headers.get('x-operator','').encode(),key.encode()):return fail(403,'Operator access required')
                return await call_next(req)
            token=req.cookies.get('rf_visit','')
            if demo:
                if not re.fullmatch(r'[A-Za-z0-9_-]{43}',token):token=''
                for k,(ends,_) in list(sessions.items()):
                    if ends<=start:remove(k)
                if path in ('/api/demo/enter','/api/demo/reset') and req.method=='POST':
                    if path.endswith('reset') and token not in sessions:return fail(401,'Session expired',demo=True)
                    if exceeded('admission',number('DEMO_STARTS_PER_MINUTE',12)):return fail(429,'Please wait before starting a demo.')
                    if token in sessions:remove(token)
                    if len(sessions)>=maximum:return fail(429,'Demo is at capacity. Try again later.')
                    token=secrets.token_urlsafe(32)
                    sessions[token]=(start+ttl,root/(secrets.token_hex(16)+'.sqlite'))
                    res=JSONResponse({'entered':True})
                    res.set_cookie('rf_visit',token,httponly=True,samesite='strict',secure=hosted,max_age=ttl,path='/api')
                    return res
                if token not in sessions:return fail(401,'Enter a fresh demo session.',demo=True)
                if exceeded(('api',token),rpm):return fail(429,'Request limit reached. Wait one minute.')
                if path=='/api/demo/results' and req.method=='GET':
                    return JSONResponse(json.loads(Path(__file__).with_name('snapshot.json').read_text()))
                if op in ('manage','evaluations','other') or path.startswith('/api/reviews/settings') or (op=='knowledge' and req.method=='POST' and path!='/api/knowledge/search'):
                    return fail(403,'Unavailable in demo mode')
                session_path.set(sessions[token][1])
            if hosted and (op=='evaluations' or path=='/api/knowledge/upload'):return fail(403,'Restricted to offline validation')
            if op=='evaluations' and path=='/api/evaluations' and req.method=='POST' and exceeded('grade',number('EVALUATION_LIMIT',5),3600):return fail(429,'Hourly evaluation limit reached')
            if req.method=='POST' and (op in ('ai','rag') or path in ('/api/knowledge/search','/api/knowledge/reindex','/api/knowledge/ingest')):
                if get('AI_DISABLED')=='true':return fail(503,'AI disabled by operator')
                if len(await req.body())>number('AI_MAX_BYTES',16000):return fail(413,'AI input too large')
                if (demo and exceeded(('ai',token),number('DEMO_AI_LIMIT',30),86400)) or exceeded('org',number('AI_ORG_LIMIT',500),86400) or exceeded('application',number('AI_APP_LIMIT',500),86400):
                    return fail(429,'AI request budget reached. No request was sent.')
                if concurrency.locked():return fail(429,'AI busy. Try later.')
                quotas['ai']+=1
                async with concurrency:return await call_next(req)
            return await call_next(req)
        try:response=await asyncio.wait_for(dispatch(),timeout)
        except asyncio.TimeoutError:response=fail(504,'Timed out. Refresh before retrying a change.')
        except Exception:response=fail(503,'Service unavailable. Check current state before retrying.')
        elapsed=round((time.monotonic()-start)*1000,2)
        status=response.status_code
        counts[f'{op} {status}']+=1
        durations[op]+=elapsed
        response.headers.update({'X-Request-ID':rid,'Cache-Control':'private,no-store','X-Content-Type-Options':'nosniff'})
        if status>=400 or get('LOG_LEVEL','INFO')=='INFO':
            print(json.dumps(dict(timestamp=datetime.now(timezone.utc).isoformat(),request_id=rid,environment=env,version=version,service='api',operation=op,duration_ms=elapsed,status=status,error_category='server' if status>=500 else 'request' if status>=400 else None)),file=sys.stderr,flush=True)
        return response
    app.add_middleware(GZipMiddleware,minimum_size=1024)
