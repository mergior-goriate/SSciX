import hmac

import pytest
from starlette.requests import Request



SECRET = b"local-test-secret-not-for-deployment"
TIMESTAMP = "1800000000"


@pytest.mark.parametrize(("address", "signed", "age", "expected"), [
    ("192.0.2.10", True, 0, "192.0.2.10"),
    ("192.0.2.11", True, 0, "192.0.2.11"),
    ("::ffff:192.0.2.10", True, 0, "192.0.2.10"),
    ("2001:0db8::1", True, 0, "2001:db8::1"),
    ("192.0.2.10", False, 0, "127.0.0.1"),
    ("192.0.2.10", True, 61, "127.0.0.1"),
    ("192.0.2.10, 192.0.2.11", True, 0, "127.0.0.1"),
    ("", False, 0, "127.0.0.1"),
])
def test_client_ip(monkeypatch, address, signed, age, expected):
    from app import security

    monkeypatch.setattr(security, "PROXY_SECRET", SECRET)
    monkeypatch.setattr(security.time, "time", lambda: int(TIMESTAMP) + age)
    headers = [(b"x-forwarded-for", b"192.0.2.99"), (b"x-real-ip", b"192.0.2.99")]
    if address:
        headers.append((b"x-sscix-client-ip", address.encode()))
    if signed:
        signature = hmac.digest(SECRET, f"{TIMESTAMP}.{address}".encode(), "sha256").hex()
        headers.append((b"x-sscix-proxy-proof", f"{TIMESTAMP}.{signature}".encode()))
    request = Request({"type": "http", "client": ("127.0.0.1", 1234), "headers": headers})
    assert security.client_ip(request) == expected


def test_rate_limit_separates_signed_client_addresses(app_config, monkeypatch):
    from uuid import uuid4

    from fastapi import HTTPException

    from app import security

    monkeypatch.setattr(security, "PROXY_SECRET", SECRET)
    monkeypatch.setattr(security.time, "time", lambda: int(TIMESTAMP))
    action = f"test-proxy-{uuid4()}"

    def request_for(address):
        signature = hmac.digest(SECRET, f"{TIMESTAMP}.{address}".encode(), "sha256").hex()
        return Request({
            "type": "http",
            "client": ("127.0.0.1", 1234),
            "headers": [
                (b"x-sscix-client-ip", address.encode()),
                (b"x-sscix-proxy-proof", f"{TIMESTAMP}.{signature}".encode()),
            ],
        })

    first = request_for("192.0.2.10")
    security.limit(first, action, 1)
    security.limit(request_for("192.0.2.11"), action, 1)
    with pytest.raises(HTTPException) as error:
        security.limit(first, action, 1)
    assert error.value.status_code == 429
    assert error.value.headers["Retry-After"] == "600"
