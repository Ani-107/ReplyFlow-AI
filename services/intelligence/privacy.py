"""Limit contact and payment data in outgoing model inputs. Not a general PII detector."""

import re

CONTACT = re.compile(r"\S+@\S+|(?<!\d)(?:\+?\d[\s().-]*){9,19}(?!\d)")


def redact(text):
    return CONTACT.sub("[private]", text)


def sanitize(value):
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, list):
        return [sanitize(v) for v in value]
    if isinstance(value, dict):
        return {k: sanitize(v) for k, v in value.items()}
    return value
