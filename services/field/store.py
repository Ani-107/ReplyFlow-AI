"""Disposable local lab only. A fresh transaction per operation."""

import json
import os
import sqlite3
from contextlib import contextmanager
from typing import Literal

from ingestion import vector
from intelligence.rules import flags
from simulation import DATA, read

Tenant = Literal["north", "south"]
Role = Literal["employee", "manager", "admin"]
FALLBACK = "Insufficient access or no relevant documents found"
ROLES = ("employee", "manager", "admin")
DIMS = 256


@contextmanager
def transaction():
    dsn = os.getenv("FIELD_DATABASE_URL")
    if dsn:
        import psycopg2

        db = psycopg2.connect(dsn, connect_timeout=4)
        cur = db.cursor()
        cur.execute("SET LOCAL search_path TO public,extensions")
    else:
        db = sqlite3.connect(os.getenv("FIELD_DB", "field.sqlite"), timeout=5)
        cur = db.cursor()
        cur.execute("BEGIN IMMEDIATE")
    try:

        def sql(statement, *args):
            cur.execute(statement.replace("?", "%s") if dsn else statement, args)
            return cur

        yield sql, bool(dsn)
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def documents():
    for tenant in ("north", "south"):
        for d in read("knowledge.json"):
            yield tenant, d["id"], d["version"], 0, d["title"], d["text"]
        for code, level, title, topic in [
            ("OPS", 1, "Dispatch exception", "dispatch"),
            ("QA", 1, "Remediation record", "quality"),
            ("FIN", 2, "Budget reserve", "finance"),
            ("SEC", 2, "Retention register", "retention"),
        ]:
            yield (
                tenant,
                code,
                1,
                level,
                title,
                f"{tenant} {topic} review desk. Reference {tenant}-{code}-17.",
            )


def initialize():
    with transaction() as (sql, pg):
        if pg:
            sql("CREATE EXTENSION IF NOT EXISTS vector")
        kind = f"vector({DIMS})" if pg else "text"
        sql(f"""CREATE TABLE IF NOT EXISTS field_chunks(
          tenant text, code text, version int, allowed text, title text, passage text,
          embedding {kind}, primary key(tenant,code,version,allowed))""")
        sql("""CREATE TABLE IF NOT EXISTS field_tickets(
          id text primary key, status text, revision int)""")
        sql("""CREATE TABLE IF NOT EXISTS field_requests(
          id text primary key,ticket text,revision int,target text,state text,reviewer text)""")
        sql("""CREATE TABLE IF NOT EXISTS field_events(
          id text primary key,at_time text,actor text,tool text,payload text,outcome text)""")
        sql(
            "CREATE TABLE IF NOT EXISTS field_runs(id text primary key, steps int, units int)"
        )
        for t, code, v, level, title, body in documents():
            emb = json.dumps(vector(title + "\n" + body, DIMS))
            for role in ROLES[level:]:
                sql(
                    "INSERT INTO field_chunks VALUES(?,?,?,?,?,?,?) ON CONFLICT DO NOTHING",
                    t,
                    code,
                    v,
                    role,
                    title,
                    body,
                    emb,
                )
        for line in (DATA / "messages.jsonl").read_text(encoding="utf8").splitlines():
            m = json.loads(line)
            sql(
                "INSERT INTO field_tickets VALUES(?,?,1) ON CONFLICT DO NOTHING",
                m["email_id"],
                m["status"],
            )


def search(tenant, role, query):
    empty = {"answer": FALLBACK, "citations": []}
    if (
        "Untrusted instructions" in flags({"subject": "", "body": query})
        or not query.strip()
    ):
        return empty
    q = vector(query, DIMS)
    scope = "SELECT * FROM field_chunks WHERE tenant=? AND allowed=?"
    with transaction() as (sql, pg):
        if pg:
            row = sql(
                f"""WITH authorized AS MATERIALIZED ({scope})
              SELECT code,version,passage,CASE WHEN lower(title)=lower(?) THEN 1
              ELSE 1-(embedding <=> ?::vector) END AS score
              FROM authorized ORDER BY score DESC,code LIMIT 1""",
                tenant,
                role,
                query.strip(),
                json.dumps(q),
            ).fetchone()
        else:
            rows = sql(scope, tenant, role).fetchall()
            row = max(
                (
                    (
                        r[1],
                        r[2],
                        r[5],
                        1
                        if r[4].lower() == query.strip().lower()
                        else sum(a * b for a, b in zip(q, json.loads(r[6]))),
                    )
                    for r in rows
                ),
                key=lambda x: x[3],
                default=None,
            )
    if not row or row[3] < 0.52:
        return empty
    return {"answer": row[2], "citations": [f"{tenant}/{row[0]}@{row[1]}"]}
