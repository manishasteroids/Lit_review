import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api import hook_routes
from core.config import settings

app = FastAPI()
app.include_router(hook_routes.router)
client = TestClient(app)

PAYLOAD = {"type": "INSERT", "table": "users", "schema": "auth",
           "record": {"email": "a@b.com", "created_at": "2026-12-30T10:00:00Z",
                      "raw_app_meta_data": {"provider": "google"},
                      "raw_user_meta_data": {"full_name": "<b>Ada</b>"}}}


def test_fails_closed_without_secret(monkeypatch):
    monkeypatch.setattr(settings, "signup_hook_secret", "")
    assert client.post("/api/hooks/signup", json=PAYLOAD).status_code == 503


def test_rejects_wrong_secret(monkeypatch):
    monkeypatch.setattr(settings, "signup_hook_secret", "s3cret")
    r = client.post("/api/hooks/signup", json=PAYLOAD, headers={"X-Hook-Secret": "nope"})
    assert r.status_code == 403


def test_sends_escaped_email(monkeypatch):
    monkeypatch.setattr(settings, "signup_hook_secret", "s3cret")
    monkeypatch.setattr(settings, "resend_api_key", "re_test")
    sent = {}

    class FakeClient:
        def __init__(self, *a, **k): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *a): return False
        async def post(self, url, headers=None, json=None):
            sent.update(url=url, json=json)
            return httpx.Response(200, json={"id": "x"})

    monkeypatch.setattr(hook_routes.httpx, "AsyncClient", FakeClient)
    r = client.post("/api/hooks/signup", json=PAYLOAD, headers={"X-Hook-Secret": "s3cret"})
    assert r.status_code == 200
    assert sent["json"]["to"] == [settings.contact_to_email]
    assert "a@b.com" in sent["json"]["subject"]
    assert "&lt;b&gt;Ada" in sent["json"]["html"]


def test_ignores_non_insert(monkeypatch):
    monkeypatch.setattr(settings, "signup_hook_secret", "s3cret")
    r = client.post("/api/hooks/signup", json={"type": "UPDATE"}, headers={"X-Hook-Secret": "s3cret"})
    assert r.status_code == 200 and r.json().get("skipped")
