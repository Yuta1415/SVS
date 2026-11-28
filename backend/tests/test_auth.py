import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.api.deps import require_auth
from app.core.config import settings


def call(credentials=None, x_api_token=None):
    return asyncio.run(require_auth(credentials, x_api_token))


def bearer(value: str):
    return SimpleNamespace(credentials=value)


def test_auth_disabled_allows_anonymous(monkeypatch):
    monkeypatch.setattr(settings, "API_TOKEN", "")
    assert call() is None


def test_bearer_token_is_accepted(monkeypatch):
    monkeypatch.setattr(settings, "API_TOKEN", "s3cret")
    assert call(bearer("s3cret")) is None


def test_x_api_token_header_is_accepted(monkeypatch):
    monkeypatch.setattr(settings, "API_TOKEN", "s3cret")
    assert call(None, "s3cret") is None


@pytest.mark.parametrize("credentials,header", [
    (None, None),
    (None, "wrong"),
    (bearer("wrong"), None),
])
def test_bad_or_missing_token_is_rejected(monkeypatch, credentials, header):
    monkeypatch.setattr(settings, "API_TOKEN", "s3cret")
    with pytest.raises(HTTPException) as exc:
        call(credentials, header)
    assert exc.value.status_code == 401
    assert exc.value.headers["WWW-Authenticate"] == "Bearer"
