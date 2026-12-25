from datetime import datetime, timezone
from simulation import GUIDE, SIGN


def safe(row):
    first = row["name"].split()[0]
    return row["draft"].strip() in {
        f"{hello} {first},\n\n{thanks} {GUIDE.get(row['kind'],'')}\n\n{SIGN}"
        for hello in ("Hi","Hello","Dear")
        for thanks in ("Thanks for reaching out!","Thank you for contacting us.","Thanks for your message!")
    }


def transition(row, action, value):
    now = datetime.now(timezone.utc)
    if row["hold"] and action not in ("close","escalate","cancel"):
        raise ValueError("Manager review required.")
    if action=="schedule":
        from intelligence.rules import contact_restriction,unresolved_window
        if unresolved_window(row):raise ValueError("Escalate the unresolved visit date before scheduling.")
        if contact_restriction(row):raise ValueError("Customer contact restricted. Check the existing thread.")
        due = datetime.fromisoformat(value.replace("Z","+00:00"))
        if not due.tzinfo or due<=now or row["status"]=="Closed":
            raise ValueError("Choose a future time on an open inquiry.")
        row["due"]=due.isoformat()
    elif action=="cancel":
        row["due"]=""
    elif action=="reply":
        if not row["due"] and not row["approved"]:
            raise ValueError("No active reminder.")
        row["conversation_history"].append(dict(message_id=row["email_id"]+"-prev-"+str(row["version"]),
            thread_id=row["thread_id"],customer_id=row["customer_id"],sender="customer",body=row["body"],at=row["received"]))
        row.update(due="",approved=False,received=now.isoformat(),draft="",hold=True)
        row["body"]="I have an update to my request. Please check with me before proceeding."
        row["status"]="Escalated"
        for key in ("ai","ai_meta","subject_draft","draft_meta","human_edit","evidence","supported_body"):
            row.pop(key,None)
    elif action in ("close","escalate"):
        row.update(status="Closed" if action=="close" else "Escalated",due="")
        if action=="escalate":
            row["hold"]=True
            if value.strip() and not row["approved"]:
                row["draft"]=value.strip()
    elif row["approved"]:
        raise ValueError("This reply has already been approved.")
    elif action=="review":
        row["status"]="In review"
    elif row["status"] in ("Closed","Rejected"):
        raise ValueError("Reopen this inquiry before reviewing a draft.")
    elif action=="reject":
        row.update(status="Rejected",due="")
    elif action in ("save","approve") and value.strip():
        row["draft"]=value.strip()
        if action=="save":
            row["human_edit"]=True
        row["status"]="In review"
        if action=="approve":
            from intelligence.generate import permitted
            from intelligence.rules import flags,unresolved_window
            if unresolved_window(row):raise ValueError("Escalate the unresolved visit date before approval.")
            if flags(row) or row["kind"] in ("Complaint","Spam","Ambiguous"):
                raise ValueError("Manager review required. Escalate before continuing.")
            if not permitted(row,value):
                raise ValueError("Use a listed greeting and approved guidance, or escalate your edited draft.")
            row.update(status="Approved",approved=True)
    else:
        raise ValueError("A valid action and draft are required.")
    row["version"]+=1
    event=dict(actor="Alex Morgan",action=action,at=now.isoformat(),revision=row["version"])
    if action in ("save","approve"):
        event["snapshot"]=row["draft"]
    row["history"].append(event)
    return row
