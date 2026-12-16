"""Compare clean decode and robust decode across increasing image damage."""
from __future__ import annotations
import csv
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from qrshield.qr_io import decode_image, decode_naive, make_qr

OUT = ROOT / "reports" / "robustness.csv"
PAYLOADS = ["https://example.org/a", "https://example.org/contact", "https://example.test/account/verify"]
SWEEPS = [("blur_sigma", x) for x in (0, 1.0, 2.0, 3.5)] + [("noise_sigma", x) for x in (0, 10, 25, 40)] + [("jpeg_quality", x) for x in (95, 55, 25, 10)] + [("scale", x) for x in (1.0, .55, .3, .18)]

def damage(image: Image.Image, kind: str, severity: float, rng: np.random.Generator):
    arr = np.asarray(image.convert("RGB"))[:, :, ::-1].copy()
    h, w = arr.shape[:2]
    if kind == "blur_sigma":
        return cv2.GaussianBlur(arr, (0, 0), severity) if severity else arr
    if kind == "noise_sigma":
        return np.clip(arr.astype(np.float32) + rng.normal(0, severity, arr.shape), 0, 255).astype(np.uint8)
    if kind == "jpeg_quality":
        ok, enc = cv2.imencode(".jpg", arr, [cv2.IMWRITE_JPEG_QUALITY, int(severity)])
        return cv2.imdecode(enc, cv2.IMREAD_COLOR)
    if kind == "scale":
        small = cv2.resize(arr, (max(24, int(w * severity)), max(24, int(h * severity))), interpolation=cv2.INTER_AREA)
        return cv2.resize(small, (w, h), interpolation=cv2.INTER_NEAREST)
    raise ValueError(kind)

def main():
    rows = []
    rng = np.random.default_rng(2026)
    base = [make_qr(p, box_size=8) for p in PAYLOADS]
    for kind, severity in SWEEPS:
        for payload, qr in zip(PAYLOADS, base):
            img = damage(qr, kind, severity, rng)
            naive, robust = decode_naive(img), decode_image(img)
            rows.append({"degradation": kind, "severity": severity, "payload": payload,
                         "naive_success": int(payload in naive.payloads), "robust_success": int(payload in robust.payloads),
                         "robust_strategy": robust.strategy, "attempts": robust.attempts})
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys()); writer.writeheader(); writer.writerows(rows)
    print(f"Wrote {len(rows)} cases to {OUT}")

if __name__ == "__main__": main()
