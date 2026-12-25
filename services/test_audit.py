import pytest
from intelligence.rules import flags
from intelligence.validate import validate
from intelligence.analyze import simulate
from engagement import eligible
from core import transition

def sample(body):
    return dict(name='Test Person',email='audit@example.com',body=body,subject='',received='2026-12-24T12:00:00+00:00',
        conversation_history=[],kind='Pricing',status='New',hold=False)
def analyze(body):
    x=sample(body)
    return validate(x,simulate(x))

def test_harmless_referral():
    assert 'Confidential information' not in flags(sample('My neighbor suggested a quote.'))
def test_privacy():
    result=analyze("Can I have my neighbor's booking notes?")
    assert result.escalation_required and 'cannot share' in result.response_body
def test_damage():
    result=analyze('Your crew broke my lamp.')
    assert result.priority=='urgent' and result.escalation_required
def test_conflict():
    result=analyze('Cancel and keep this booking.')
    assert 'clarify' in result.response_body and result.escalation_required
def test_empty_booking():
    text=analyze('Please book a cleaning.').response_body
    assert all(x in text for x in ('service','neighborhood','floor area','time window'))
@pytest.mark.parametrize('msg',['Please unsubscribe me','This is a duplicate request, reply only once.'])
def test_suppression(msg):
    row=sample(msg)
    assert eligible(row)
    with pytest.raises(ValueError,match='contact restricted'):
        transition(row,'schedule','2099-01-01T12:00:00Z')
def test_typo_cancellation():
    assert analyze('Remove teh booking, please.').classification=='Cancellation'
def test_two_goals():
    assert analyze('How much for a clean and can I reserve a visit?').classification=='Multiple requests'

def test_window_before_analysis():
    import reviews,simulation
    from intelligence.rules import unresolved_window
    examples=[r for r in simulation.seed() if unresolved_window(r)]
    assert examples
    for r in examples:
        assert not r['approved'] and not r['due'] and eligible(r)
        assert reviews.assessment(None,r,r['draft'],reviews.Settings())['blocked']
        with pytest.raises(ValueError):
            transition(r,'schedule','2099-01-01T12:00:00Z')
        with pytest.raises(ValueError):
            transition(r,'approve',r['draft'])
