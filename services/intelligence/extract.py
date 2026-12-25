import re
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo
from .contracts import Facts

def match(pattern,text):
    m=re.search(pattern,text,re.I)
    return m[0] if m else None


def resolve(raw,received):
    if not raw:
        return None
    day=datetime.fromisoformat(received).astimezone(ZoneInfo("America/Los_Angeles")).date()
    value=raw.lower().strip()
    if value in ("today","tomorrow"):
        return (day+timedelta(days=int(value=="tomorrow"))).isoformat()
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        return None


def local_fields(r):
    text=r["body"]
    facts=dict.fromkeys(Facts.model_fields)
    facts.update(customer_name=r["name"],email=r["email"])
    patterns={
        "phone":r"\b\d{3}[-. ]\d{3}[-. ]\d{4}\b",
        "service_type":r"\b(?:deep|standard|move[- ]in|move[- ]out|office|commercial|carpet|weekly|regular) clean(?:ing)?\b",
        "property_type":r"\b(?:house|apartment|flat|condo|office|studio|townhouse|home)\b",
        "property_size":r"\b[\d,]+ *(?:sq\.? ?ft|square feet|sqft|m²)\b",
        "requested_date":r"\b(?:\d{4}-\d\d-\d\d|tomorrow|today|(?:(?:next|this|coming) )?(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day)\b",
        "preferred_time":r"\b(?:morning|evening|afternoon|noon|\d{1,2}(?::\d\d)? ?(?:am|pm))\b",
        "zip_code":r"\b\d{5}(?:-\d{4})?\b",
        "service_address":r"\b\d{1,5} [A-Za-z ]{2,42} (?:St|Street|Road|Rd|Ave|Avenue|Way|Lane|Drive)\b",
        "booking_reference":r"\b(?:BN|INV|Q)-[A-Z0-9]+\b",
        "additional_requirements":r"\b(?:inside (?:the )?oven|pet[- ]friendly|fragrance[- ]free|interior windows)\b",
        "budget":r"\$[0-9][0-9,]*(?:\.[0-9]{1,2})?",
        "area":r"\b(?:Maplewood|Riverside|Oak Park|Lakeside|Midtown|Hillcrest|West End|North Hill)\b"}
    for key,pattern in patterns.items():
        facts[key]=match(pattern,text)
    if not re.search(r"budget|afford|spend|limit|up to|no more than",text,re.I):
        facts["budget"]=None
    for key,word in [("bedrooms","bed"),("bathrooms","bath")]:
        amount=re.search(r"\b(\d{1,2}(?:\.5)?|one|two|three|four|five)[ -]*"+word+r"(?:room)?s?\b",text,re.I)
        if amount:
            token=amount[1].lower()
            n=float(token) if token[0].isdigit() else 1+["one","two","three","four","five"].index(token)
            if key=="bathrooms" or float(n).is_integer():
                facts[key]=n if key=="bathrooms" else int(n)
    return Facts.model_validate(facts)


def grounded(r,model):
    facts=local_fields(r)
    for key,val in model.model_dump().items():
        if key in ("bedrooms","bathrooms","customer_name","email","phone","service_address","zip_code","booking_reference","budget"):
            continue
        if val and len(val)<=100 and val.casefold() in r["body"].casefold():
            setattr(facts,key,val)
    return facts


def minimize(row):
    fields=local_fields(row)
    def clean(s):
        for x in [row["name"],*row["name"].split(),fields.phone,fields.service_address,fields.booking_reference,fields.zip_code]:
            if x:
                s=re.sub(re.escape(x),"[private]",s,flags=re.I)
        return re.sub(r"\S+@\S+|https?://\S+|\b(?:\d[ -]?){9,16}\b|\b(?:BN|INV|Q)-\w+","[private]",s,flags=re.I)
    return {"subject":clean(row["subject"])[:200],"body":clean(row["body"])[:3000],
            "prior":[clean(x["body"])[:350] for x in row["conversation_history"][-2:]]}
