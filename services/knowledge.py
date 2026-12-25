import json
from datetime import datetime, timezone
from pydantic import BaseModel, Field
from fastapi import HTTPException
from simulation import read


class Revision(BaseModel):
    version: int = Field(ge=1)
    text: str = Field(min_length=1,max_length=12000)


def initialize(db,tenant):
    db.execute("""CREATE TABLE IF NOT EXISTS knowledge (
        tenant text, key text, version integer, doc text not null,
        primary key(tenant,key,version))""")
    if not db.execute("SELECT 1 FROM knowledge WHERE tenant=?",(tenant,)).fetchone():
        db.executemany("INSERT INTO knowledge VALUES (?,?,?,?)",
                       [(tenant,d["id"],d["version"],json.dumps(d)) for d in read("knowledge.json")])


def library(db,tenant):
    return [json.loads(x[0]) for x in db.execute(
        "SELECT doc FROM knowledge WHERE tenant=? ORDER BY key,version DESC",(tenant,))]


def revise(db,tenant,key,body):
    doc=next((d for d in library(db,tenant) if d["id"]==key),None)
    if not doc:
        raise HTTPException(404,"Unknown document")
    if doc["version"]!=body.version:
        raise HTTPException(409,"Another revision exists. Copy your changes and refresh.")
    if not body.text.strip() or body.text.strip()==doc["text"]:
        raise HTTPException(422,"Enter changed document text.")
    doc.update(text=body.text.strip(),state="Draft",effective=None,author="Alex Morgan",
               created=datetime.now(timezone.utc).isoformat(),version=body.version+1)
    db.execute("INSERT INTO knowledge VALUES (?,?,?,?)",(tenant,key,doc["version"],json.dumps(doc)))
    return doc
