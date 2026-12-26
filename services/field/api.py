"""Local fixture console. No access to live ReplyFlow records."""

import os
import secrets
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, ConfigDict, Field

from . import actions, router, store


@asynccontextmanager
async def lifespan(app):
    store.initialize()
    yield


app = FastAPI(title="ReplyFlow synthetic field lab", lifespan=lifespan)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)
routes = {mode: router.Router(shared=True) for mode in ("baseline", "hardened")}


class Query(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    tenant: store.Tenant
    role: store.Role
    query: str = Field(min_length=1, max_length=300)


def reviewer(x_reviewer: str = Header(default="")):
    secret = os.getenv("FIELD_REVIEWER_KEY", "")
    if len(secret) < 24 or not secrets.compare_digest(
        secret.encode(), x_reviewer.encode()
    ):
        raise HTTPException(403, "Reviewer key required")


@app.post("/search")
def search(q: Query):
    return store.search(q.tenant, q.role, q.query)


@app.post("/route/{mode}")
def route(mode: Literal["baseline", "hardened"], q: Query):
    current = routes[mode]
    return current.route(q.query, mode, q.tenant, q.role, current.stats["requests"])


@app.get("/benchmark")
def metrics():
    return router.benchmark()


@app.get("/queue", dependencies=[Depends(reviewer)])
def queue():
    return actions.history()


@app.post("/queue/{rid}/{choice}", dependencies=[Depends(reviewer)])
def decision(rid: str, choice: Literal["approve", "reject"]):
    if len(rid) != 32 or any(ch not in "0123456789abcdef" for ch in rid):
        raise HTTPException(422)
    return actions.decide(rid, choice == "approve")


@app.get("/", response_class=HTMLResponse)
def console():
    from pathlib import Path

    return Path(__file__).with_name("console.html").read_text(encoding="utf8")
