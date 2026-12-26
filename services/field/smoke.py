"""Verify process boundaries using disposable PostgreSQL and Redis only."""

import asyncio
import os
import uuid

from . import actions, agent, store
from .router import Router


def main():
    if not os.environ.get("FIELD_DATABASE_URL") or not os.environ.get("FIELD_REDIS"):
        raise RuntimeError("Use the isolated CI services")
    store.initialize()
    result = asyncio.run(agent.run())
    if result["result"] != "pending":
        raise RuntimeError("Agent did not pause")
    if actions.decide(result["request"], False)["result"] != "rejected":
        raise RuntimeError("Rejection failed")
    if actions.decide(result["request"], True)["result"] != "unavailable":
        raise RuntimeError("Rejected decision replayed")
    query = "Deep clean quote " + uuid.uuid4().hex
    for expected in ["small", "hit"]:
        result = Router(shared=True).route(query, "hardened", "north", "employee")
        if result["source"] != expected:
            raise RuntimeError("Redis mismatch")
    print("Shared queue, rejection, replay denial and shared cache passed")


if __name__ == "__main__":
    main()
