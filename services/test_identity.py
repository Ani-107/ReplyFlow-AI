from uuid import uuid4
import pytest
from fastapi import HTTPException
import httpx
import identity


@pytest.mark.parametrize("status,anonymous,expected",[(200,False,200),(200,True,401),(401,False,401),(503,False,503)])
def test_provider_verification(monkeypatch,status,anonymous,expected):
    user=str(uuid4())
    monkeypatch.setenv("SUPABASE_URL","https://example.invalid")
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY","test")
    def provider(url,headers,**kw):
        assert url.endswith("/auth/v1/user") and headers["Authorization"]=="Bearer fixture"
        return httpx.Response(status,json=dict(id=user,role="authenticated",is_anonymous=anonymous,user_metadata={"role":"ADMIN"}))
    monkeypatch.setattr(identity.httpx,"get",provider)
    if expected==200:
        assert identity.identity("Bearer fixture")==user
    else:
        with pytest.raises(HTTPException) as ex:
            identity.identity("Bearer fixture")
        assert ex.value.status_code==expected
