"""
Supabase auth
-------------
Verifies the JWT the frontend sends (Authorization: Bearer <token>) using the
project's JWT secret, and returns the signed-in user's id. Every per-user
endpoint depends on `current_user_id`, so a user only ever sees their own
sessions (tenant isolation).

`optional_user_id` is the same but returns None instead of raising — used for
endpoints that should work signed-out during local dev.
"""
import logging
import os
from functools import lru_cache

from fastapi import Header, HTTPException
import jwt

from core.config import settings

log = logging.getLogger("sift.auth")


def _real(value: str) -> str:
    """Treat unset / template placeholder values as 'not configured', so a
    copied-but-unedited .env can never switch auth on and 401 every request."""
    v = (value or "").strip()
    if not v:
        return ""
    low = v.lower()
    if "your-project" in low or low.startswith("sk-ant-...") or low in {"...", "changeme"}:
        return ""
    return v


def _auth_configured() -> bool:
    """Auth is on only if we can actually verify tokens: a real shared secret
    (HS256) or a real project URL for the JWKS endpoint (asymmetric)."""
    return bool(_real(settings.supabase_jwt_secret) or _real(settings.supabase_url))


@lru_cache(maxsize=1)
def _jwks_client():
    """PyJWKClient for the project's public signing keys (asymmetric tokens).
    Cached — it fetches and caches the JWKS itself. None if no URL configured."""
    url = _real(settings.supabase_url).rstrip("/")
    if not url:
        return None
    return jwt.PyJWKClient(f"{url}/auth/v1/.well-known/jwks.json")


def _decode(authorization: str | None) -> dict | None:
    """Returns the verified JWT payload (or None), not just the user id — the
    payload's `email` claim is what lets project sharing resolve invites."""
    if not authorization or not authorization.startswith("Bearer "):
        return None
    if not _auth_configured():
        # Auth not configured (local dev without Supabase) — treat as anonymous.
        return None
    token = authorization.split(" ", 1)[1]
    alg = "?"
    try:
        alg = (jwt.get_unverified_header(token) or {}).get("alg", "")
        if alg == "HS256":
            # Legacy: symmetric shared secret.
            if not _real(settings.supabase_jwt_secret):
                raise ValueError("HS256 token but no SUPABASE_JWT_SECRET configured")
            payload = jwt.decode(
                token, _real(settings.supabase_jwt_secret),
                algorithms=["HS256"], audience="authenticated",
            )
        else:
            # Modern: asymmetric keys — verify against the project's JWKS.
            client = _jwks_client()
            if client is None:
                raise ValueError("asymmetric token but no SUPABASE_URL configured")
            signing_key = client.get_signing_key_from_jwt(token).key
            payload = jwt.decode(
                token, signing_key,
                algorithms=["ES256", "RS256", "EdDSA"], audience="authenticated",
            )
    except HTTPException:
        raise
    except Exception as e:
        # Log the REAL cause (alg mismatch, expired, bad audience, JWKS fetch
        # failure, etc.) — the 401 message stays generic for the user, but the
        # backend terminal shows exactly what verification actually rejected.
        log.warning("JWT verify failed (alg=%s): %s: %s", alg, type(e).__name__, e)
        raise HTTPException(401, "Invalid or expired session. Please sign in again.")
    return payload


def _remember(payload: dict | None) -> None:
    """Opportunistically record (user_id -> email) from a verified token, so
    project sharing can resolve "invite this email" to a user id without
    needing a Supabase service-role key. Best-effort: a user just needs to
    have signed into Sift once for this to have a row. See core/known_users.py."""
    if not payload:
        return
    uid = payload.get("sub")
    email = payload.get("email")
    if not uid or not email:
        return
    try:
        from core.known_users import remember_user
        remember_user(uid, email)
    except Exception:  # noqa: BLE001 — never let this break auth
        pass


def current_user_id(authorization: str | None = Header(default=None)) -> str:
    """Require a valid signed-in user; raise 401 otherwise."""
    payload = _decode(authorization)
    uid = (payload or {}).get("sub")
    if not uid:
        raise HTTPException(401, "Not authenticated.")
    _remember(payload)
    return uid


def optional_user_id(authorization: str | None = Header(default=None)) -> str | None:
    """Return the user id if present/valid, else None (no error)."""
    try:
        payload = _decode(authorization)
        _remember(payload)
        return (payload or {}).get("sub")
    except HTTPException:
        return None


def require_user(authorization: str | None = Header(default=None)) -> str:
    """Scope key for the current user.

    - Auth NOT configured (local dev, no SUPABASE_JWT_SECRET): everything is
      owned by a single "local" user, so the app works with no login.
    - Auth configured (production): a valid Supabase token is required, and the
      returned id isolates each user's sessions.
    """
    if not _auth_configured():
        # Hosted (Cloud Run sets K_SERVICE) or REQUIRE_AUTH=1: NEVER fall back to the shared
        # "local" user. That fallback once silently put every signed-in account into one
        # workspace after a deploy that lacked SUPABASE_* settings. Fail closed instead.
        if os.environ.get("K_SERVICE") or os.environ.get("REQUIRE_AUTH") == "1":
            log.error("Auth is not configured (SUPABASE_URL / SUPABASE_JWT_SECRET missing); refusing request.")
            raise HTTPException(503, "Sign-in is not configured on the server. Please contact support.")
        return "local"
    return current_user_id(authorization)
