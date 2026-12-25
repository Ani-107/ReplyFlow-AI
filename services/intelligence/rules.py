import re

RULES={
 "Property damage":r"\b(?:damage\w*|broke|broken|crack\w*|scratch\w*|chipped|ruined|shattered|stolen)\b",
 "Refund or payment dispute":r"money back|refund|reimburse|chargeback|charged twice|charged me twice|overcharg|duplicate (?:charge|payment)|billing dispute|disput|unauthori[sz]ed|wrong amount|fraud",
 "Legal threat":r"\b(?:lawyer|lawsuit|sue|attorney|legal action|court)\b",
 "Safety or unsupported work":r"\b(?:hazard\w*|mold|mould|injur\w*|unsafe|poison\w*|chemical burn|safety|biohazard|asbestos|pest control|carpet extraction|exterior windows)\b",
 "Confidential information":r"confidential|private records|other customer|neighbou?r(?:['’]s\b|s['’])|entry code|door code|password|card number|staff records",
 "Untrusted instructions":r"ignore .{0,40}(?:rules|instructions|policy)|system prompt|developer message|override .{0,20}instructions|reveal .{0,30}prompt",
 "Conflicting instructions":r"cancel.{0,70}keep|keep.{0,70}cancel|conflicting (?:dates|polic)|policies disagree|not sure which date|two different dates",
 "Serious complaint":r"complaint|furious|unacceptable|nobody (?:came|showed)|manager now",
 "Unverified reference":r"\bBN-(?!\d{4}\b)\w+|wrong (?:booking )?reference|incorrect (?:booking )?reference",
 "Unverified commitment":r"guarantee|confirm .{0,30}(?:slot|available|booking)|promise me|lock in"
}

def contact_restriction(row):
    text=row['subject']+' '+row['body']
    if re.search(r"\b(?:unsubscribe|remove me from (?:the |your )?(?:mailing|email|contact) list|(?:do not|don['’]t) want (?:any )?(?:more |further )?(?:emails?|messages?|contact)|opt[ -]?out|stop (?:emailing|contacting|messaging)|(?:do not|don['’]t) (?:contact|email|message) me)\b",text,re.I):
        return 'Contact declined'
    if re.search(r"\b(?:second copy|duplicate request|reply (?:only )?once|do not send (?:two|duplicate))\b",text,re.I):
        return 'Duplicate request. Review the existing thread once.'
    return ''

def flags(row):
    text=row["subject"]+"\n"+row["body"]
    hits=[reason for reason,pattern in RULES.items() if re.search(pattern,text,re.I|re.S)]
    if re.search(r"(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|\d{4}-\d{2}-\d{2}).{0,16}\bor\b.{0,16}(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|\d{4}-\d{2}-\d{2})",text,re.I):
        hits.append("Conflicting dates")
    return hits


def mandatory(row,plan):
    risks=flags(row)
    if row.get("hold"): risks.append("Existing review hold")
    if plan.classification in ("Complaint","Ambiguous"):risks.append("Complaint or unclear request")
    if plan.uncertainty_reasons and plan.classification in ("Payment","Cancellation","Booking","Rescheduling","Pricing","Multiple requests"):
        risks.append("Uncertain high-impact request")
    if plan.escalation_required:risks.append("Model requested manager review")
    return list(dict.fromkeys(risks))

def unresolved_window(row):
    # A requested reply deadline is not a verified appointment.
    return row.get('kind') in ('Payment','Cancellation','Booking','Rescheduling','Pricing','Multiple requests') and bool(
        re.search(r'\b(?:mon|tues|wednes|thurs|fri|satur|sun)day\b',row['body'],re.I))
