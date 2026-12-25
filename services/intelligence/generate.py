from simulation import SIGN
QUESTIONS={
"scope":"Which service do you need and in which neighborhood?",
"size":"Could you share the floor area and any special requirements?",
"date":"Which date and time window would work for you?",
"reference":"Could you share the visit or invoice reference without payment details?",
"details":"Could you tell us a little more about what you need?",
"none":""}
TOPICS={"Pricing":"cleaning estimate","Booking":"visit request","Cancellation":"cancellation request","Rescheduling":"schedule change","Payment":"billing question","Follow-up":"previous inquiry","Service information":"service question","Multiple requests":"cleaning and scheduling questions"}
NEXT="Our team can review the details before confirming anything."

def render(row,plan,missing):
    if plan.classification=="Spam":
        return None,None
    subject="Re: Your "+TOPICS.get(plan.classification,"cleaning inquiry")
    name=row["name"].split()[0]
    if plan.escalation_required:
        from .rules import flags
        triggers=flags(row)
        if "Confidential information" in triggers:
            return subject,f"Hello {name},\n\nWe cannot share private customer information. This request needs review by our privacy lead. Please do not send any access details.\n\n{SIGN}"
        if "Conflicting instructions" in triggers:
            return subject,f"Hello {name},\n\nCould you clarify which request you want us to review? A manager must check the details before any change.\n\n{SIGN}"
        if "Unverified commitment" in triggers and plan.classification=="Pricing":
            return subject,f"Hello {name},\n\nWe cannot confirm a price for this request. A manager must first review whether the site is eligible.\n\n{SIGN}"
        if plan.classification=="Complaint":
            return subject,f"Hello {name},\n\nThank you for contacting us. We are sorry for the inconvenience. A manager must review your concern. Please leave private details out of email.\n\n{SIGN}"
        return subject,f"Hello {name},\n\nThank you for reaching out. Your message needs a manager’s review. Please leave any private access or payment details out of email.\n\n{SIGN}"
    question=plan.question
    if question not in missing.values():
        question=next(iter(missing.values()),"none")
    clarifier=QUESTIONS[question]
    if plan.classification=="Booking" and {"area","service_type","requested_date","preferred_time"}<=missing.keys():
        clarifier="Which service and neighborhood should we review? Please share the approximate floor area and your preferred date and time window."
    middle=" ".join(filter(None,[plan.acknowledgment,clarifier,NEXT]))
    return subject,f"{plan.greeting} {name},\n\n{middle}\n\n{SIGN}"

def permitted(row,body):
    from core import safe
    if not body.strip() or row.get("hold") or row["kind"] in ("Spam","Complaint","Ambiguous"):
        return False
    if safe(dict(row,draft=body)):
        return True
    generated=(row.get("ai") or {}).get("response_body")
    if not generated or NEXT not in generated:
        return False
    name=row["name"].split()[0]
    original=generated.split("\n\n",1)[-1]
    for intro in ("Thanks for reaching out!","Thank you for contacting us.","Thanks for your message!"):
        if original.startswith(intro):
            suffix=original[len(intro):]
            return any(body.strip()==f"{greeting} {name},\n\n{ack}{suffix}"
                       for greeting in ("Hi","Hello","Dear")
                       for ack in ("Thanks for reaching out!","Thank you for contacting us.","Thanks for your message!"))
    return False
