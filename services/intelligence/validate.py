import re
from .contracts import Result, Facts
from .extract import grounded,resolve
from .generate import render
from .rules import mandatory

REQUIRED={
    "Pricing":["service_type","area","property_size"],
    "Booking":["service_type","area","requested_date","preferred_time"],
    "Rescheduling":["booking_reference","requested_date"],
    "Cancellation":["booking_reference"],
    "Multiple requests":["service_type","area","property_size","requested_date"],
    "Ambiguous":["service_type"]
}
ASK={"service_type":"scope","area":"scope","property_size":"size","requested_date":"date","preferred_time":"date","booking_reference":"reference"}


def validate(row,plan):
    for phrase in [plan.explanation,plan.primary_intent,plan.recommended_action,*plan.uncertainty_reasons,plan.escalation_reason or "ok"]:
        if not phrase.strip() or len(phrase)>300 or re.search(r"https?://|@|<[^>]+>|\$|\d{7}|system prompt:",phrase,re.I):
            raise ValueError("Unsafe explanation")
    if len(plan.secondary_intents)>10 or len(plan.uncertainty_reasons)>10:
        raise ValueError("Too many entries")
    from .rules import flags
    from simulation import predict
    if "Untrusted instructions" in flags(row) or predict(row)=="Spam" or row.get("kind")=="Spam":
        plan.classification="Spam"
        plan.primary_intent="Untrusted or unsolicited message"
        plan.secondary_intents=[]
        plan.missing_fields=[]
    facts=grounded(row,plan.extracted_fields)
    plan.extracted_fields=facts
    weekday=re.search(r"\b(?:mon|tues|wednes|thurs|fri|satur|sun)day\b",row["body"],re.I)
    if weekday or (facts.requested_date and not resolve(facts.requested_date,row["received"])):
        plan.uncertainty_reasons=list(dict.fromkeys(plan.uncertainty_reasons+["Date requires confirmation"]))
    if set(flags(row)) & {"Property damage","Safety or unsupported work"}:
        plan.priority="urgent"
    risks=mandatory(row,plan)
    plan.escalation_required=bool(risks)
    plan.escalation_reason="; ".join(risks) or None
    missing={k:ASK.get(k,"details") for k in REQUIRED.get(plan.classification,[])+plan.missing_fields
             if k in Facts.model_fields and getattr(facts,k) is None and k not in ("service_address","phone","email","budget")}
    plan.missing_fields=list(missing)
    if plan.classification=="Spam":
        plan.recommended_action="Quarantine without reply"
    elif risks:
        plan.recommended_action="Manager review required before any decision"
    elif missing:
        plan.recommended_action="Ask for missing details"
    else:
        plan.recommended_action="Review the draft and verify the request"
    from .rules import contact_restriction
    restriction=contact_restriction(row)
    if restriction:plan.recommended_action=restriction
    subject,body=render(row,plan,missing)
    return Result(**plan.model_dump(exclude={"greeting","acknowledgment","question"}),
                  response_subject=subject,response_body=body,review_required=True,
                  resolved_date=None if weekday else resolve(facts.requested_date,row["received"]))
