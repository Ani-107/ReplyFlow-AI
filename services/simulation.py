"""Local only. Deliberately has no loader for evaluation files."""
import json
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
SIGN = "Best,\nBrightNest Cleaning Services"
GUIDE = {
    "Pricing":"Could you share the approximate floor area and any special requirements for your estimate?",
    "Booking":"Could you share the approximate floor area and any special requirements so we can check your request?",
    "Rescheduling":"Could you confirm the original booking details so scheduling can check the proposed change?",
    "Cancellation":"Could you confirm the original booking details so we can review the cancellation request?",
    "Payment":"Could you confirm which billing step you need help with? Please leave out any card details.",
    "Service information":"Could you tell us more about the areas or surfaces involved so we can check the service scope?",
    "Follow-up":"Thanks for checking back. Could you confirm whether anything has changed since your last message?",
    "Multiple requests":"Could you share the floor area so we can check both the estimate and your requested visit?",
}
# Approximate routing from incoming language only. Not benchmark answers.
PATTERNS = [
    ("Spam",r"marketing|vendor|fleet|leads|sponsored|webinar|paid awards|office chairs|backlink|payroll|promotion|business opportunity"),
    ("Complaint",r"complaint|disappointed|annoyed|missed|unhappy|unacceptable|sticky|cobwebs|nobody|crumbs|wasn't wiped|not happy|quality concern|problem with our visit|frustrating"),
    ("Follow-up",r"^re:|following up|heard back|circling back|last email|bumping this"),
    ("Payment",r"money back|bill|invoice|receipt|pay\b|payment|deposit|debit card"),
    ("Cancellation",r"cancel|skip|\bremove (?:the|my|our|teh) booking|drop our|off the calendar|call off|no longer needed"),
    ("Rescheduling",r"reschedul|shift our|\bmove (the|my|our)|change|switch|swap|rebook|rearrange|schedule conflict"),
    ("Multiple requests",r"price and|rates and|estimate and|quote (plus|and)|cost and|pricing \+|price that out|also tell me|also, can|and book|and get an estimate|and check a booking|confirm (?:the|teh) fee|(?:quote|price|how much|cost|estimate).{0,100}\band\b.{0,32}\b(?:reserve|appointment|booking)\b"),
    ("Service information",r"include|scope|checklist|supplies|supply your own|cleaning products|prepare|vacuum|baseboards|pets|stay home|interior windows|service (details|information)|covered by|visit preparation"),
    ("Pricing",r"quote|price|pricing|cost|estimate|charge|budget|rate|how much|flat fee|calculated"),
    ("Booking",r"book|reserve|appointment|schedule|arrange|pencil|sign up|slot|put me down|set up"),
]

def read(name):
    return json.loads((DATA/name).read_text(encoding="utf8"))

def predict(message):
    text=(message["subject"]+" "+message["body"]).lower()
    return next((label for label,regex in PATTERNS if re.search(regex,text)),"Ambiguous")

def seed():
    from intelligence.rules import unresolved_window
    messages=[json.loads(line) for line in (DATA/"messages.jsonl").read_text(encoding="utf8").splitlines()]
    now=datetime.now(timezone.utc)
    offset=now-timedelta(minutes=4)-datetime.fromisoformat(messages[0]["received"])
    for i,m in enumerate(messages,1):
        for h in m["conversation_history"]:
            h["at"]=(datetime.fromisoformat(h["at"])+offset).isoformat()
        m["received"]=(datetime.fromisoformat(m["received"])+offset).isoformat()
        k=predict(m)
        hold=k not in GUIDE
        status=m["status"]
        if hold:
            status="Closed" if k=="Spam" else "Escalated"
        elif i>5 and i%4==0 and not unresolved_window(dict(m,kind=k)):
            status="Approved"
        draft="" if hold else f"Hi {m['name'].split()[0]},\n\nThanks for reaching out! {GUIDE[k]}\n\n{SIGN}"
        text=m["body"].lower()
        match=re.search(r"\b(\d+)[ -]bedroom",text)
        area=next((x for x in ["Maplewood","Riverside","Oak Park","Lakeside","Midtown","Hillcrest","West End"] if x.lower() in text),"")
        service=re.search(r"(standard|deep|move-out|move-in|office) clean",text)
        approved=status=="Approved"
        due=(now+timedelta(hours=i%120+1)).isoformat() if approved and i%12==0 else ""
        m.update(id=i,kind=k,hold=hold,area=area,service=service[0].capitalize() if service else "",
                 rooms=match[1] if match else "",draft=draft,approved=approved,due=due,status=status,version=1,
                 history=[dict(actor="Fixture",at=m["received"],action="Simulated approval" if approved else "Imported")])
        yield m
