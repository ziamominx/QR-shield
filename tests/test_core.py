from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from qrshield.features import feature_names, vectorize
from qrshield.model import analyze_url
from qrshield.payload import analyze, classify
from qrshield.qr_io import decode_image, make_qr
from qrshield.redirect import UnsafeTarget, expand_redirects
from qrshield.rules import rule_weight, url_flags


def test_feature_vector_matches_bundled_metadata():
    import json
    meta = json.loads((ROOT / "models" / "meta.json").read_text(encoding="utf-8"))
    assert feature_names() == meta["features"]
    assert vectorize(["https://example.org"])[0].shape == (67,)


def test_payload_classification_and_payment_warning():
    assert classify("upi://pay?pa=merchant@okaxis") == "upi"
    assert classify("WIFI:T:WPA;S:Demo;P:secret;;") == "wifi"
    assert any(f["code"] == "upi_prefilled_amount" for f in analyze("upi://pay?pa=x@okaxis&am=5")["flags"])


def test_rules_and_model_return_bounded_explanations():
    flags = url_flags("http://paypal-secure.example.test/login")
    assert flags
    assert 0 <= rule_weight(flags) <= .9
    result = analyze_url("https://example.org/")
    assert result["label"] in {"Looks lower risk", "Suspicious", "High risk"}
    assert 0 <= result["score"] <= 1
    assert result["reasons"]


def test_generated_qr_decodes_without_network():
    payload = "https://example.org/demo"
    assert payload in decode_image(make_qr(payload)).payloads


def test_redirect_refuses_non_http_and_loopback_without_request():
    try:
        expand_redirects("file:///etc/passwd")
    except UnsafeTarget:
        pass
    else:
        raise AssertionError("file scheme should be rejected")
    try:
        expand_redirects("http://127.0.0.1/")
    except UnsafeTarget:
        pass
    else:
        raise AssertionError("loopback should be rejected")
