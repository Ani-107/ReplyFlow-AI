import asyncio
import time
import secrets
from fastapi import Depends,HTTPException,Cookie
from .contracts import Request
from .client import request_plan, Failure
from .analyze import simulate
from .validate import validate
from .usage import config, estimate
from .store import session

DEMO=secrets.token_urlsafe(32)

def demo_user(rf_demo:str=Cookie(default="")):
    from runtime import session_path
    if session_path.get():return "demo-visitor"
    if not secrets.compare_digest(rf_demo,DEMO):
        raise HTTPException(401,"Open the local workspace first.")
    return "local-reviewer"

def install(app,auth,local=None):
    from rag import install_rag,retrieve
    install_rag(app,auth,local)
    import reviews,followups
    import evaluation_center
    evaluation_center.install(app,auth,local)
    reviews.install(app,auth,local)
    followups.install(app,auth,local)
    app.router.routes.sort(key=lambda route:route.path=="/api/knowledge/{key}")
    @app.get("/api/ai/status")
    def status(user=Depends(auth)):
        with session(user,local):
            return config()

    @app.get("/api/ai/usage")
    def usage(user=Depends(auth)):
        with session(user,local) as s:
            return s.usage()

    @app.get("/api/ai/history/{email_id}")
    def history(email_id:str,user=Depends(auth)):
        import re
        if not re.fullmatch(r"M[0-9]{4}",email_id):
            raise HTTPException(404,"Unknown email")
        with session(user,local) as s:
            return s.history(email_id)

    def endpoint(op):
        async def process(req:Request,user=Depends(auth)):
            def reserve():
                with session(user,local) as s:
                    job=s.reserve(req,op)
                    if op not in ('analyze','validate'):
                        row,meta=job
                        preliminary=row.get("ai") or validate(row,simulate(row)).model_dump()
                        from .extract import minimize
                        row["_rag"]=retrieve(s,minimize(row)["body"],preliminary,meta["mode"]=="live" and req.confirm_live)
                        row["_requirements"]={k:preliminary["extracted_fields"].get(k) for k in ("service_type","property_type","bedrooms","bathrooms")}
                    return job
            job=await asyncio.to_thread(reserve)
            if op=="validate":
                return job
            row,meta=job
            start=time.monotonic()
            result=None
            try:
                plan=await request_plan(row,meta["model"],meta) if meta["mode"]=="live" else simulate(row,op=="regenerate" and not row["draft"].startswith("Hello "))
                result=validate(row,plan).model_dump()
                if "_rag" in row:
                    from rag import ground
                    ground(row,result)
            except Failure as e:
                meta["error"]=str(e)
            except ValueError:
                meta["error"]="invalid_output"
            except Exception:
                meta["error"]="processing_failure"
            meta.update(latency_ms=round((time.monotonic()-start)*1000,2),estimated_usd=estimate(meta["model"],meta))
            def finish():
                with session(user,local) as s:
                    return s.finish(req,meta,result)
            status,updated=await asyncio.to_thread(finish)
            if status=="stale":
                raise HTTPException(409,"A newer edit was preserved. Refresh before retrying.")
            if status=="failed":
                raise HTTPException(502,"AI request failed: "+meta["error"]+". No result applied.")
            return updated
        return process

    app.add_api_route("/api/rag/validate",endpoint("validate"),methods=["POST"])
    for action in ("analyze","generate-draft","regenerate","validate"):
        app.add_api_route("/api/ai/"+action,endpoint(action),methods=["POST"],name=action)
