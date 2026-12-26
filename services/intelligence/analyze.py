import re
from simulation import predict
from .contracts import Plan
from .extract import local_fields


def simulate(row,alternate=False):
    text=(row["subject"]+" "+row["body"]).lower()
    kind=predict(row)
    if kind=="Ambiguous" and "exterior windows" in text:
        kind="Service information"
    if re.search(r"entry code|private records|confidential information",text):kind="Service information"
    if re.search(r"money back|refund|charged twice|dispute|invoice|chargeback",text):kind="Payment"
    if re.search(r"broke|cracked|damage|furious|complaint",text):kind="Complaint"
    if re.search(r"following up|second copy|follow.up",text):kind="Follow-up"
    if re.search(r"quote.*book|price.*appointment",text):kind="Multiple requests"
    if re.search(r"marketing|backlink|sales demo|wholesale",text):kind="Spam"
    sentiment="angry" if re.search(r"furious|angry|unacceptable",text) else "frustrated" if "frustrat" in text else "negative" if kind=="Complaint" else "positive" if re.search(r"brilliant|really happy|speaks so highly",text) else "neutral"
    urgency="urgent" if re.search(r"asap|urgent|immediately|emergency",text) else "high" if kind=="Complaint" or re.search(r"reply today|time sensitive|answer by noon|damage",text) else "low" if kind=="Spam" else "normal"
    return Plan(classification=kind,primary_intent=kind+" inquiry",secondary_intents=["Pricing","Booking"] if kind=="Multiple requests" else ["Pricing"] if kind=="Follow-up" and any(re.search("estimate|quote|price",m["body"],re.I) for m in row.get("conversation_history",[])) else [],
        sentiment=sentiment,priority=urgency,explanation="Local keyword match for "+kind.lower()+". Priority uses timing cues separately.",
        extracted_fields=local_fields(row),missing_fields=[],uncertainty_reasons=["No clear request"] if kind=="Ambiguous" else [],
        escalation_required=False,escalation_reason=None,recommended_action="Review request",greeting="Hello" if alternate else "Hi",
        acknowledgment="Thanks for your message!" if alternate else "Thanks for reaching out!",question="none")
