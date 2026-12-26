"""Run with python -m field.mcp_server from services/. No reviewer tool."""

import uuid

from mcp.server.fastmcp import FastMCP

from .actions import call
from .store import initialize

mcp = FastMCP("BrightNest sandbox")
run = "worker-" + uuid.uuid4().hex


@mcp.tool()
def read_ticket(ticket: str) -> dict:
    """Read synthetic ticket status and revision."""
    return call(run, "read_ticket", {"ticket": ticket})


@mcp.tool()
def propose_status(ticket: str, revision: int, target: str) -> dict:
    """Queue Escalated or Needs review. A human decides in the separate local console."""
    return call(
        run, "propose_status", dict(ticket=ticket, revision=revision, target=target)
    )


if __name__ == "__main__":
    initialize()
    mcp.run(transport="stdio")
