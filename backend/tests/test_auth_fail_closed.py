import pytest
from fastapi import HTTPException

import core.auth as auth


def _unconfigured(monkeypatch):
    monkeypatch.setattr(auth.settings, "supabase_jwt_secret", "")
    monkeypatch.setattr(auth.settings, "supabase_url", "")


def test_local_dev_without_auth_uses_local_user(monkeypatch):
    _unconfigured(monkeypatch)
    monkeypatch.delenv("K_SERVICE", raising=False)
    monkeypatch.delenv("REQUIRE_AUTH", raising=False)
    assert auth.require_user(None) == "local"


@pytest.mark.parametrize("env", [("K_SERVICE", "samhita-api"), ("REQUIRE_AUTH", "1")])
def test_hosted_without_auth_refuses_instead_of_sharing_one_user(monkeypatch, env):
    _unconfigured(monkeypatch)
    monkeypatch.delenv("K_SERVICE", raising=False)
    monkeypatch.delenv("REQUIRE_AUTH", raising=False)
    monkeypatch.setenv(*env)
    with pytest.raises(HTTPException) as e:
        auth.require_user("Bearer whatever")
    assert e.value.status_code == 503
