"""Only the synthetic event stream implements this port."""
from typing import Protocol
from uuid import uuid4

class EmailProvider(Protocol):
    def list_messages(self): ...
    def conversation(self, key): ...
    def new_reply(self, key): ...
    def last_outgoing(self, key): ...
    def simulate_reply(self, key, kind, text): ...
    def simulate_delivery(self, key, body, approval): ...
    def delivery_status(self, key): ...

class GmailEmailProvider:
    def __init__(self):
        raise RuntimeError("Gmail is deferred. No mailbox configured.")

class MockEmailProvider:
    def __init__(self, cases, now):
        self.cases, self.now = cases, now

    def list_messages(self):
        return [m for c in self.cases.values() for m in c["messages"]]

    def conversation(self, key):
        return self.cases[key]["messages"]

    def last_outgoing(self, key):
        return next((m for m in reversed(self.conversation(key)) if m["kind"]=="outgoing"), None)

    def new_reply(self, key):
        for m in reversed(self.conversation(key)):
            if m["kind"]=="outgoing": break
            if m["kind"]=="customer": return True
        return False

    def delivery_status(self, key):
        return (self.last_outgoing(key) or {}).get("status","unconfirmed")

    def simulate_reply(self,key,kind,text):
        self.conversation(key).append(dict(id=str(uuid4()),kind=kind,body=text,at=self.now,simulated=True))

    def simulate_delivery(self,key,body,approval):
        if not approval or any(m.get("approval")==approval for m in self.conversation(key)):
            raise ValueError("Missing or duplicate authorization")
        self.simulate_reply(key,"outgoing",body)
        message=self.conversation(key)[-1]
        message.update(status="simulated_success",approval=approval)
        return message
