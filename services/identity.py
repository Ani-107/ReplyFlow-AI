"""Supabase Auth is authoritative. Never infer permissions from user metadata."""
import os
from uuid import UUID
import httpx
from fastapi import HTTPException, Header


def identity(authorization: str = Header(default="")):
    scheme,_,token=authorization.partition(" ")
    if scheme.lower()!="bearer" or not token.strip():
        raise HTTPException(401,"Sign in to continue.")
    try:
        res=httpx.get(os.environ["SUPABASE_URL"].rstrip("/")+"/auth/v1/user",
            headers={"apikey":os.environ["SUPABASE_PUBLISHABLE_KEY"],"Authorization":"Bearer "+token},
            timeout=8,follow_redirects=False)
    except httpx.HTTPError:
        raise HTTPException(503,"Authentication unavailable.") from None
    if res.status_code>=500:
        raise HTTPException(503,"Authentication unavailable.")
    if res.status_code!=200:
        raise HTTPException(401,"Session invalid. Please sign in again.")
    try:
        user=res.json()
        if user.get("is_anonymous") or user.get("role")!="authenticated":
            raise ValueError
        return str(UUID(user["id"]))
    except (ValueError,TypeError,KeyError,AttributeError):
        raise HTTPException(401,"Invalid account.") from None
