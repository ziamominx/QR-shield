"""Generate harmless, clearly labelled example QR codes."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from qrshield.qr_io import make_qr

OUT = ROOT / "demo_qr"
OUT.mkdir(exist_ok=True)
DEMOS = {
    "benign_example.png": ("https://example.org/", "Reserved example.org domain; benign demonstration only."),
    "suspicious_example.png": ("http://account-verify.example.test/login?brand=example", "Reserved .test domain; harmless suspicious-pattern demonstration."),
    "upi_example.png": ("upi://pay?pa=merchant@okaxis&pn=Example%20Shop&cu=INR", "Fake UPI payload; does not initiate a payment."),
    "wifi_example.png": ("WIFI:T:WPA;S:DemoNetwork;P:example-password;;", "Fake Wi-Fi network; do not connect based on this sample."),
}

index = []
for filename, (payload, note) in DEMOS.items():
    make_qr(payload).save(OUT / filename)
    index.append({"file": filename, "payload": payload, "note": note})
(OUT / "README.json").write_text(json.dumps(index, indent=2), encoding="utf-8")
print(f"Wrote {len(index)} safe demo QRs to {OUT}")
