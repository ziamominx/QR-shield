"""QR image decoding (multi-strategy), generation and degradation helpers."""
from __future__ import annotations

import io
from dataclasses import dataclass, field

import cv2
import numpy as np
from PIL import Image


@dataclass
class DecodeResult:
    payloads: list[str] = field(default_factory=list)
    strategy: str = ""
    attempts: int = 0

    @property
    def ok(self) -> bool:
        return bool(self.payloads)


def to_bgr(img) -> np.ndarray:
    """Accept bytes / PIL image / ndarray and return a BGR uint8 array."""
    if isinstance(img, (bytes, bytearray)):
        img = Image.open(io.BytesIO(img))
    if isinstance(img, Image.Image):
        img = np.array(img.convert("RGB"))[:, :, ::-1]
    arr = np.asarray(img)
    if arr.ndim == 2:
        arr = cv2.cvtColor(arr, cv2.COLOR_GRAY2BGR)
    if arr.shape[2] == 4:
        arr = cv2.cvtColor(arr, cv2.COLOR_BGRA2BGR)
    return arr.astype(np.uint8)


def _try(det, img) -> list[str]:
    out: list[str] = []
    try:
        val, _pts = det.detectAndDecode(img)[:2] if False else (None, None)
    except Exception:
        pass
    try:
        ok, infos, _pts, _ = det.detectAndDecodeMulti(img)
        if ok:
            out = [s for s in infos if s]
    except Exception:
        pass
    if not out:
        try:
            s, _p, _ = det.detectAndDecode(img)
            if s:
                out = [s]
        except Exception:
            pass
    return out


def _variants(bgr: np.ndarray):
    """Yield (name, image) preprocessing variants, cheapest first."""
    yield "original", bgr
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    yield "gray", gray
    if max(h, w) < 900:
        up = cv2.resize(gray, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
        yield "upscale_x3", up
    elif max(h, w) > 2200:
        k = 1600 / max(h, w)
        yield "downscale", cv2.resize(gray, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8)).apply(gray)
    yield "clahe", clahe
    blur = cv2.GaussianBlur(gray, (0, 0), 1.2)
    sharp = cv2.addWeighted(gray, 1.8, blur, -0.8, 0)
    yield "sharpen", sharp
    yield "otsu", cv2.threshold(cv2.GaussianBlur(gray, (3, 3), 0), 0, 255,
                                cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    yield "adaptive", cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                            cv2.THRESH_BINARY, 41, 8)
    yield "inverted", 255 - gray
    padded = cv2.copyMakeBorder(gray, 40, 40, 40, 40, cv2.BORDER_CONSTANT, value=255)
    yield "padded", padded
    yield "padded_upscale", cv2.resize(padded, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)


def decode_naive(img) -> DecodeResult:
    """Single-pass OpenCV decode (baseline used in the robustness experiment)."""
    bgr = to_bgr(img)
    det = cv2.QRCodeDetector()
    s, _p, _ = det.detectAndDecode(bgr)
    return DecodeResult([s] if s else [], "naive", 1)


def decode_image(img) -> DecodeResult:
    """Robust decoder: tries several preprocessing variants and two detectors."""
    bgr = to_bgr(img)
    detectors = [("classic", cv2.QRCodeDetector())]
    if hasattr(cv2, "QRCodeDetectorAruco"):
        detectors.append(("aruco", cv2.QRCodeDetectorAruco()))
    attempts = 0
    for vname, var in _variants(bgr):
        for dname, det in detectors:
            attempts += 1
            found = _try(det, var)
            if found:
                seen, uniq = set(), []
                for s in found:
                    if s not in seen:
                        seen.add(s)
                        uniq.append(s)
                return DecodeResult(uniq, f"{dname}+{vname}", attempts)
    return DecodeResult([], "", attempts)


# ---------------------------------------------------------------- generation
def make_qr(data: str, box_size: int = 10, border: int = 4, ec: str = "M",
            fill="black", back="white") -> Image.Image:
    import qrcode
    lvl = {"L": qrcode.constants.ERROR_CORRECT_L, "M": qrcode.constants.ERROR_CORRECT_M,
           "Q": qrcode.constants.ERROR_CORRECT_Q, "H": qrcode.constants.ERROR_CORRECT_H}[ec]
    q = qrcode.QRCode(version=None, error_correction=lvl, box_size=box_size, border=border)
    q.add_data(data)
    q.make(fit=True)
    return q.make_image(fill_color=fill, back_color=back).convert("RGB")


# --------------------------------------------------------------- degradation
def degrade(pil: Image.Image, kind: str, rng: np.random.Generator | None = None) -> np.ndarray:
    """Simulate real-world capture problems; returns a BGR image."""
    rng = rng or np.random.default_rng(0)
    img = to_bgr(pil)
    h, w = img.shape[:2]
    if kind == "clean":
        return img
    if kind == "blur":
        return cv2.GaussianBlur(img, (0, 0), 2.2)
    if kind == "heavy_blur":
        return cv2.GaussianBlur(img, (0, 0), 4.0)
    if kind == "noise":
        n = rng.normal(0, 28, img.shape)
        return np.clip(img.astype(np.float32) + n, 0, 255).astype(np.uint8)
    if kind == "jpeg_low":
        ok, enc = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 12])
        return cv2.imdecode(enc, cv2.IMREAD_COLOR)
    if kind == "low_res":
        s = cv2.resize(img, (max(int(w * 0.18), 40), max(int(h * 0.18), 40)), interpolation=cv2.INTER_AREA)
        return cv2.resize(s, (w, h), interpolation=cv2.INTER_NEAREST)
    if kind == "rotate":
        M = cv2.getRotationMatrix2D((w / 2, h / 2), float(rng.uniform(15, 40)), 0.8)
        return cv2.warpAffine(img, M, (w, h), borderValue=(255, 255, 255))
    if kind == "perspective":
        d = 0.14
        src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
        dst = np.float32([[w * d, h * d * 0.6], [w * (1 - d * 0.3), 0],
                          [w * (1 - d), h * (1 - d * 0.5)], [w * d * 0.3, h]])
        M = cv2.getPerspectiveTransform(src, dst)
        return cv2.warpPerspective(img, M, (w, h), borderValue=(255, 255, 255))
    if kind == "low_light":
        return np.clip(img.astype(np.float32) * 0.35 + 10, 0, 255).astype(np.uint8)
    if kind == "logo_overlay":
        out = img.copy()
        s = int(min(h, w) * 0.17)
        cx, cy = w // 2, h // 2
        out[cy - s // 2: cy + s // 2, cx - s // 2: cx + s // 2] = (40, 40, 200)
        return out
    if kind == "sticker_damage":
        out = img.copy()
        s = int(min(h, w) * 0.10)
        x, y = int(w * 0.62), int(h * 0.30)
        out[y: y + s, x: x + s] = (180, 180, 180)
        return out
    raise ValueError(kind)


DEGRADATIONS = ["clean", "blur", "heavy_blur", "noise", "jpeg_low", "low_res", "rotate",
                "perspective", "low_light", "logo_overlay", "sticker_damage"]
