"""Inbound webhooks. Currently: new-user sign-up alert.

Supabase Database Webhook (table auth.users, event INSERT) -> POST /api/hooks/signup
with header `X-Hook-Secret: <SIGNUP_HOOK_SECRET>`. We then email
CONTACT_TO_EMAIL (contact@orcusintelligencelab.com) through Resend.
The endpoint is unauthenticated by design (Supabase calls it), so it fails closed
unless the shared secret is configured and matches.
"""
from __future__ import annotations

import hmac
import html
import logging

import httpx
from fastapi import APIRouter, HTTPException, Request

from core.config import settings

router = APIRouter(prefix="/api/hooks")
log = logging.getLogger("sift.hooks")


def _e(s) -> str:
    return html.escape(str(s or ""))


@router.post("/signup")
async def signup_alert(request: Request):
    secret = settings.signup_hook_secret
    if not secret:
        raise HTTPException(503, "Sign-up alerts are not configured.")
    given = request.headers.get("x-hook-secret", "")
    if not hmac.compare_digest(given.encode(), secret.encode()):
        raise HTTPException(403, "Forbidden")

    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(400, "Invalid JSON")
    if payload.get("type") != "INSERT":
        return {"ok": True, "skipped": "not an insert"}
    rec = payload.get("record") or {}
    email = rec.get("email") or "(no email)"
    app_meta = rec.get("raw_app_meta_data") or {}
    user_meta = rec.get("raw_user_meta_data") or {}
    provider = app_meta.get("provider") or "email"
    name = user_meta.get("full_name") or user_meta.get("name") or ""

    if not settings.resend_api_key:
        log.error("Sign-up alert for %s dropped: RESEND_API_KEY not configured", email)
        raise HTTPException(503, "Email is not configured.")

    body = (
        "<p><b>New Sift sign-up</b></p>"
        f"<p><b>Email:</b> {_e(email)}</p>"
        + (f"<p><b>Name:</b> {_e(name)}</p>" if name else "")
        + f"<p><b>Provider:</b> {_e(provider)}</p>"
        f"<p><b>Signed up (UTC):</b> {_e(rec.get('created_at'))}</p>"
    )
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                "https://api.resend.com/emails",
                headers={"Authorization": f"Bearer {settings.resend_api_key}"},
                json={
                    "from": f"Sift alerts <{settings.contact_from_email}>",
                    "to": [settings.contact_to_email],
                    "subject": f"New Sift sign-up: {email}",
                    "html": body,
                },
            )
    except httpx.HTTPError as e:
        log.error("Sign-up alert send error: %s", e)
        raise HTTPException(502, "Could not send alert")
    if resp.status_code >= 300:
        log.error("Sign-up alert Resend failed (%s): %s", resp.status_code, resp.text)
        raise HTTPException(502, "Could not send alert")
    return {"ok": True}
