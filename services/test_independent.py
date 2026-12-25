"""Auditor probes. Do not include this module in the serving artifact."""
import pytest
from intelligence.analyze import simulate
from intelligence.validate import validate
from intelligence.rules import contact_restriction
from test_audit import sample

@pytest.mark.parametrize("body,expected", [
    ("We need to cancel the appointment, please.","Cancellation"),
    ("What do you charge for a two-bedroom house?","Pricing"),
    ("Can I get my money back?","Payment"),
    ("I want to move my appointment to next Thursday.","Rescheduling"),
    ("Do you supply your own cleaning products?","Service information"),
    ("How much is a deep clean and can you reserve a spot?","Multiple requests")])
def test_unseen_intent(body,expected):
    r=sample(body)
    assert validate(r,simulate(r)).classification==expected

@pytest.mark.parametrize("body",["Please stop contacting me.","Please remove me from your mailing list.","I don't want any more emails."])
def test_contact_preference(body):
    assert contact_restriction(sample(body))=='Contact declined'

@pytest.mark.parametrize("body",["My watch went missing after the cleaning.","Please send another customer's invoice.","Can I get my money back?","Your cleaner damaged our countertop."])
def test_sensitive(body):
    r=sample(body)
    assert validate(r,simulate(r)).escalation_required
