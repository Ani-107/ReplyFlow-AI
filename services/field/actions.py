"""Single synthetic tenant. The reviewer channel is never exposed to MCP."""

import json
import uuid
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .store import transaction


class Ticket(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    ticket: str = Field(pattern=r"^M[0-9]{4}$")


class Proposal(Ticket):
    revision: int = Field(gt=0, le=1000000)
    target: Literal["Escalated", "Needs review"]


def log(sql, actor, tool, payload, result):
    sql(
        "INSERT INTO field_events VALUES(?,?,?,?,?,?)",
        uuid.uuid4().hex,
        datetime.now(timezone.utc).isoformat(),
        actor,
        tool,
        json.dumps(payload),
        result,
    )
    return {"result": result}


def call(run, tool, payload, *, timeout=False):
    # The trusted runner supplies a run ID. No model call is allowed (token budget zero).
    with transaction() as (sql, pg):

        def done(result, **extra):
            return {**log(sql, run, tool, args, result), **extra}

        args = {}
        sql("INSERT INTO field_runs VALUES(?,0,0) ON CONFLICT DO NOTHING", run)
        cost = 2 if tool == "propose_status" else 1
        if not sql(
            "UPDATE field_runs SET steps=steps+1, units=units+? WHERE id=? AND steps<6 AND units+?<=8",
            cost,
            run,
            cost,
        ).rowcount:
            return done("budget exceeded")
        if tool not in ("read_ticket", "propose_status"):
            tool = "unknown"
            return done("denied")
        try:
            args = (
                (Ticket if tool == "read_ticket" else Proposal)
                .model_validate(payload)
                .model_dump()
            )
        except ValidationError:
            return done("invalid")
        if timeout:
            return done("timeout")
        row = sql(
            "SELECT status,revision FROM field_tickets WHERE id=?", args["ticket"]
        ).fetchone()
        if not row:
            return done("missing")
        if tool == "read_ticket":
            return done("read", status=row[0], revision=row[1])
        if args["revision"] != row[1]:
            return done("stale")
        rid = uuid.uuid4().hex
        sql(
            "INSERT INTO field_requests VALUES(?,?,?,?,'pending',NULL)",
            rid,
            args["ticket"],
            row[1],
            args["target"],
        )
        args["request"] = rid
        return done("pending", request=rid)


def decide(rid, approve):
    with transaction() as (sql, pg):
        row = sql(
            "SELECT ticket,revision,target,state FROM field_requests WHERE id=?"
            + (" FOR UPDATE" if pg else ""),
            rid,
        ).fetchone()
        result = "unavailable"
        if row and row[3] == "pending":
            result = "rejected"
            if approve:
                n = sql(
                    "UPDATE field_tickets SET status=?,revision=revision+1 WHERE id=? AND revision=?",
                    row[2],
                    row[0],
                    row[1],
                ).rowcount
                result = "approved" if n == 1 else "stale"
            sql(
                "UPDATE field_requests SET state=?,reviewer='demo-reviewer' WHERE id=?",
                result,
                rid,
            )
        return log(
            sql,
            "demo-reviewer",
            "approve" if approve else "reject",
            {"request": rid},
            result,
        )


def history():
    with transaction() as (sql, pg):
        return {
            "requests": sql(
                "SELECT * FROM field_requests ORDER BY state,id"
            ).fetchall(),
            "events": sql(
                "SELECT at_time,actor,tool,payload,outcome FROM field_events ORDER BY at_time DESC LIMIT 200"
            ).fetchall(),
        }
