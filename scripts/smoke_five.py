"""Explicit operator-only smoke test. Never imported by ReplyFlow."""
import argparse
from getpass import getpass
import time
import httpx

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--confirm-paid",action="store_true")
    args=parser.parse_args()
    if not args.confirm_paid:
        raise SystemExit("No calls made. --confirm-paid is required.")
    token=getpass("Development Supabase user access token (hidden): ").strip()
    if not token:
        raise SystemExit("No token supplied.")
    with httpx.Client(base_url="http://127.0.0.1:8000/api/",headers={"Authorization":"Bearer "+token},
                      trust_env=False,follow_redirects=False,timeout=65) as client:
        status=client.get("ai/status")
        if status.status_code!=200:
            raise SystemExit("Authenticated development workspace required.")
        cfg=status.json()
        if cfg["mode"]!="live" or not cfg["ready"]:
            raise SystemExit("Live configuration is not ready.")
        if input("Authorize five paid synthetic analyses with "+cfg["model"]+"? Type RUN FIVE: ")!="RUN FIVE":
            raise SystemExit("Cancelled.")
        for i in range(1,6):
            key=f"M{i:04}"
            usage=client.get("ai/usage")
            usage.raise_for_status()
            if usage.json()["requests"]>=cfg["daily"]:
                raise SystemExit("Daily cap reached.")
            if usage.json()["last_minute"]>=cfg["minute"]:
                time.sleep(61)
            state=client.get("state")
            state.raise_for_status()
            row=next((r for r in state.json()["rows"] if r["email_id"]==key),None)
            if not row or row["approved"]:
                raise SystemExit(key+" is unavailable or locked.")
            result=client.post("ai/analyze",json={"email_id":key,"version":row["version"],"confirm_live":True})
            if result.status_code!=200:
                raise SystemExit(f"Stopped at {key} (HTTP {result.status_code}). Inspect history before retrying.")
            meta=result.json()["ai_meta"]
            print(key,meta["validation_status"],meta["latency_ms"],"ms",meta["input_tokens"],"input",meta["output_tokens"],"output",meta["estimated_usd"],"USD estimate")
        print("Stop here. Review all five outputs before widening the test.")
if __name__=="__main__":
    main()
