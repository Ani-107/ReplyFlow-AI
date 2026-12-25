from datetime import datetime,timezone
import os

def limits():
    return {"daily":int(os.getenv("AI_DAILY_LIMIT","5")),"minute":int(os.getenv("AI_MINUTE_LIMIT","3")),
            "output_limit":int(os.getenv("AI_MAX_OUTPUT_TOKENS","1800"))}

def config():
    mode=os.getenv("AI_MODE","mock")
    model=os.getenv("OPENAI_MODEL") or "gpt-5-mini"
    return dict(mode=mode,model=model if mode=="live" else "local-rules",
        ready=mode=="mock" or (mode=="live" and not model.startswith("gpt-5-mini") and bool(os.getenv("OPENAI_API_KEY")) and os.getenv("REPLYFLOW_MODE")=="supabase"),
        **limits())

def totals(records):
    now=datetime.now(timezone.utc)
    day=[r for r in records if r["started"]>=now.replace(hour=0,minute=0,second=0,microsecond=0).timestamp()]
    return dict(requests=len(day),last_minute=sum(r["started"]>now.timestamp()-60 for r in records),
        estimated_usd=round(sum(r.get("estimated_usd") or 0 for r in day),9) if any(r.get("estimated_usd") is not None for r in day) else None,
        **{k:sum(r[k] for r in day) for k in ("input_tokens","output_tokens","cached_tokens","attempts")})

def estimate(model,meter):
    if model!="gpt-5.4-mini" or not meter["input_tokens"]:
        return None
    return round((.75*(meter["input_tokens"]-meter["cached_tokens"])+.075*meter["cached_tokens"]+4.50*meter["output_tokens"])/1_000_000,9)
