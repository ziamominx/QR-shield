"""API tests. They use harmless example domains and synthetic QR codes only."""
from __future__ import annotations

import io
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from qrshield.api.limiter import auth_limiter, scan_limiter  # noqa: E402
from qrshield.api.main import create_app  # noqa: E402
from qrshield.qr_io import make_qr  # noqa: E402

BAD_URL = "http://paypal-secure.example.test/login"
SAFE_URL = "https://example.org/"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("QRSHIELD_DB", str(tmp_path / "test.db"))
    scan_limiter.reset()
    auth_limiter.reset()
    with TestClient(create_app()) as c:
        yield c


def png_bytes(image: Image.Image) -> bytes:
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def upload(client, image: Image.Image, **params):
    return client.post(
        "/api/v1/scan/qr",
        files={"file": ("qr.png", png_bytes(image), "image/png")},
        params=params,
    )


def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_health(client):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_url_scan_categories_and_schema(client):
    bad = client.post("/api/v1/scan/url", json={"url": BAD_URL}).json()
    assert bad["category"] == "red"
    assert bad["label"] == "High risk"
    assert bad["buddy"]["state"] == "danger"
    assert bad["payload_type"] == "url"
    assert 0 <= bad["score"] <= 1
    assert bad["flags"] and bad["url_analysis"]["reasons"]
    assert set(bad["url_analysis"]["thresholds"]) == {"suspicious", "high_risk"}
    assert "http" in bad["buddy"]["message"].lower() or "STOP" in bad["buddy"]["message"]

    safe = client.post("/api/v1/scan/url", json={"url": SAFE_URL}).json()
    assert safe["category"] == "green"
    assert safe["buddy"]["state"] == "safe"
    assert "not a guarantee" in safe["message"]

    suspicious = client.post("/api/v1/scan/url", json={"url": "http://login.example.test/verify"}).json()
    assert suspicious["category"] in ("amber", "red")
    assert suspicious["buddy"]["state"] in ("suspicious", "danger")


def test_extension_download(client):
    import zipfile
    res = client.get("/downloads/qrshield-extension.zip")
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/zip"
    assert "qrshield-extension.zip" in res.headers["content-disposition"]
    with zipfile.ZipFile(io.BytesIO(res.content)) as zf:
        names = set(zf.namelist())
        assert {"manifest.json", "background.js", "content.js", "popup.html", "warning.html"} <= names
        assert not any(n.startswith("/") or ".." in n for n in names)


def test_url_scan_does_not_save_for_anonymous(client):
    res = client.post("/api/v1/scan/url", json={"url": SAFE_URL})
    assert res.json()["saved"] is False


def test_url_batch_scan(client):
    res = client.post("/api/v1/scan/urls", json={"urls": [SAFE_URL, BAD_URL, SAFE_URL]})
    assert res.status_code == 200
    body = res.json()
    assert body["count"] == 3
    assert [r["category"] for r in body["results"]] == ["green", "red", "green"]
    bad = body["results"][1]
    assert bad["url"] == BAD_URL and bad["label"] == "High risk"
    assert bad["buddy"]["state"] == "danger" and bad["flags"]
    assert all(f["severity"] in ("high", "medium") for f in bad["flags"])
    assert all(r["category"] == "gray" for r in client.post("/api/v1/scan/urls", json={"urls": ["   "]}).json()["results"])
    assert client.post("/api/v1/scan/urls", json={"urls": []}).status_code == 422
    assert client.post("/api/v1/scan/urls", json={"urls": [SAFE_URL] * 41}).status_code == 422
    assert client.post("/api/v1/scan/urls", json={"urls": [""]}).status_code == 422
    assert client.post("/api/v1/scan/urls", json={}).status_code == 422
    assert client.post("/api/v1/scan/urls?lang=xx", json={"urls": [SAFE_URL]}).status_code == 422


def test_buddy_language(client):
    res = client.post(f"/api/v1/scan/url?lang=hi", json={"url": BAD_URL})
    assert res.status_code == 200
    assert "रुकिए" in res.json()["buddy"]["message"]
    res = client.post("/api/v1/scan/url?lang=mr", json={"url": SAFE_URL})
    assert "नमस्कार" in res.json()["buddy"]["message"]
    assert client.post("/api/v1/scan/url?lang=xx", json={"url": SAFE_URL}).status_code == 422


def test_qr_scan_matches_url_scan_for_same_content(client):
    qr = client.post("/api/v1/scan/qr", files={"file": ("qr.png", png_bytes(make_qr(BAD_URL)), "image/png")}).json()
    direct = client.post("/api/v1/scan/url", json={"url": BAD_URL}).json()
    assert qr["count"] == 1
    code = qr["codes"][0]
    assert qr["category"] == code["category"] == direct["category"] == "red"
    assert code["score"] == direct["score"]
    assert code["flags"] == direct["flags"]
    assert qr["buddy"]["state"] == "danger"


def test_qr_scan_reads_two_codes_and_reports_worst(client):
    a, b = make_qr(SAFE_URL), make_qr(BAD_URL)
    canvas = Image.new("RGB", (a.width + b.width + 40, max(a.height, b.height)), "white")
    canvas.paste(a, (0, 0))
    canvas.paste(b, (a.width + 20, 0))
    res = upload(client, canvas).json()
    assert res["count"] == 2
    assert res["category"] == "red"


def test_qr_scan_errors_are_not_safe(client):
    blank = upload(client, Image.new("RGB", (200, 200), "white"))
    assert blank.status_code == 422
    err = blank.json()["error"]
    assert err["code"] == "qr_not_decoded"
    assert err["buddy"]["state"] == "error"
    assert "doesn't mean it is safe" in err["buddy"]["message"]

    junk = client.post("/api/v1/scan/qr", files={"file": ("x.png", b"not an image", "image/png")})
    assert junk.status_code == 422
    assert junk.json()["error"]["code"] == "invalid_image"


def test_qr_upload_limits(client, monkeypatch):
    monkeypatch.setenv("QRSHIELD_MAX_UPLOAD_BYTES", "100")
    res = upload(client, make_qr(SAFE_URL))
    assert res.status_code == 413
    assert res.json()["error"]["code"] == "file_too_large"
    res = client.post("/api/v1/scan/qr", files={"file": ("x.txt", b"hello", "text/plain")})
    assert res.status_code == 415


def test_payload_scans(client):
    upi = client.post("/api/v1/scan/payload", json={"payload": "upi://pay?pa=merchant@okaxis&am=500"}).json()
    assert upi["payload_type"] == "upi"
    assert upi["category"] == "amber"
    assert upi["score"] is None
    assert any(f["code"] == "upi_prefilled_amount" for f in upi["flags"])
    assert upi["fields"]["Amount"] == "500"

    scheme = client.post("/api/v1/scan/payload", json={"payload": "javascript:alert(1)"}).json()
    assert scheme["payload_type"] == "risky_scheme"
    assert scheme["category"] == "red"

    wifi = client.post("/api/v1/scan/payload", json={"payload": "WIFI:T:nopass;S:Demo;;"}).json()
    assert wifi["payload_type"] == "wifi" and wifi["category"] == "amber"
    assert wifi["fields"]["Password"] == "(none)"

    text = client.post("/api/v1/scan/payload", json={"payload": "hello there"}).json()
    assert text["payload_type"] == "text" and text["category"] == "green"


def test_redirect_endpoint_refuses_unsafe_targets(client):
    for url in ("file:///etc/passwd", "http://127.0.0.1/", "http://10.0.0.1/"):
        res = client.post("/api/v1/scan/redirect", json={"url": url})
        assert res.status_code == 400
        assert res.json()["error"]["code"] == "unsafe_target"


def test_url_validation(client):
    assert client.post("/api/v1/scan/url", json={"url": ""}).status_code == 422
    res = client.post("/api/v1/scan/url", json={"url": "   "})
    assert res.status_code == 422 and res.json()["error"]["code"] == "empty_input"
    res = client.post("/api/v1/scan/url", json={"url": "https://example.org/" + "a" * 5000})
    assert res.status_code == 422


def test_account_flow_settings_history(client):
    assert client.get("/api/v1/history").status_code == 401
    assert client.get("/api/v1/settings").status_code == 401

    reg = client.post("/api/v1/auth/register", json={"email": "Test@Example.org", "password": "s3cure-pass!", "display_name": "Test"})
    assert reg.status_code == 201
    token = reg.json()["token"]
    headers = auth_header(token)
    assert reg.json()["user"]["email"] == "test@example.org"
    assert client.post("/api/v1/auth/register", json={"email": "test@example.org", "password": "another-pass"}).status_code == 409
    bad_login = client.post("/api/v1/auth/login", json={"email": "test@example.org", "password": "wrong-password"})
    assert bad_login.status_code == 401
    assert bad_login.json()["error"]["code"] == "invalid_credentials"
    assert "pbkdf2" not in bad_login.text and "token" not in bad_login.json()

    assert client.get("/api/v1/auth/me", headers=headers).json()["user"]["email"] == "test@example.org"
    assert client.get("/api/v1/settings", headers=headers).json()["settings"]["language"] == "en"
    prefs = {"language": "mr", "text_size": "large", "high_contrast": True, "buddy_animations": False, "voice": True, "notifications": False}
    assert client.put("/api/v1/settings", headers=headers, json=prefs).json()["settings"] == prefs
    assert client.get("/api/v1/settings", headers=headers).json()["settings"]["language"] == "mr"

    saved = client.post("/api/v1/scan/url", headers=headers, json={"url": BAD_URL}).json()
    assert saved["saved"] is True
    client.post("/api/v1/scan/url", headers=headers, json={"url": SAFE_URL})
    hist = client.get("/api/v1/history", headers=headers).json()
    assert hist["total"] == 2 and len(hist["items"]) == 2
    assert hist["items"][0]["payload"] == SAFE_URL
    reds = client.get("/api/v1/history?category=red", headers=headers).json()
    assert reds["total"] == 1 and reds["items"][0]["category"] == "red"

    first_id = hist["items"][0]["id"]
    assert client.delete(f"/api/v1/history?id={first_id}", headers=headers).json()["deleted"] == 1
    assert client.get("/api/v1/history", headers=headers).json()["total"] == 1
    assert client.delete("/api/v1/history", headers=headers).json()["deleted"] == 1
    assert client.get("/api/v1/history", headers=headers).json()["items"] == []

    other = client.post("/api/v1/auth/register", json={"email": "other@example.org", "password": "s3cure-pass!"}).json()["token"]
    client.post("/api/v1/scan/url", headers=auth_header(other), json={"url": SAFE_URL})
    assert client.get("/api/v1/history", headers=headers).json()["total"] == 0

    assert client.post("/api/v1/auth/logout", headers=headers).json() == {"ok": True}
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401


def test_scan_rate_limit(client, monkeypatch):
    from qrshield.api import config
    monkeypatch.setattr(config, "RATE_SCAN_PER_MINUTE", 3)
    for _ in range(3):
        assert client.post("/api/v1/scan/url", json={"url": SAFE_URL}).status_code == 200
    res = client.post("/api/v1/scan/url", json={"url": SAFE_URL})
    assert res.status_code == 429 and res.json()["error"]["code"] == "rate_limited"
