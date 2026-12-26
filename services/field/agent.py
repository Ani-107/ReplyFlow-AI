"""A bounded, deterministic MCP client. No LLM, live tool or auto-approval."""

import asyncio
import json
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def run(ticket="M0004"):
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "field.mcp_server"],
        env={
            key: os.environ[key]
            for key in ("FIELD_DB", "FIELD_DATABASE_URL", "PYTHONPATH")
            if key in os.environ
        },
    )
    async with stdio_client(params) as streams:
        async with ClientSession(*streams) as session:
            await session.initialize()
            tools = await session.list_tools()
            if {t.name for t in tools.tools} != {"read_ticket", "propose_status"}:
                raise RuntimeError("Unexpected tool exposure")

            async def invoke(name, **args):
                result = await asyncio.wait_for(session.call_tool(name, args), 10)
                if result.isError:
                    raise RuntimeError("Tool refused")
                return json.loads(result.content[0].text)

            row = await invoke("read_ticket", ticket=ticket)
            if row["result"] != "read":
                return row
            return await invoke(
                "propose_status",
                ticket=ticket,
                revision=row["revision"],
                target="Needs review",
            )


if __name__ == "__main__":
    print(asyncio.run(run()))
