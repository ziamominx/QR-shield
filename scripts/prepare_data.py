"""Build the three datasets used by QRShield.

D1  Quishing QR dataset (Trad & Chehab, 2025): 9,987 QR matrices (69x69) with
    labels. We render each matrix back into an image and DECODE it, which gives
    a labelled set of URLs that really were carried by QR codes.
D2  Large URL corpus (420k labelled URLs from a public GitHub repo).
D3  Modern phishing feed (Phishing.Database 'ACTIVE' list) - used only to test
    detection of recent phishing (no benign counterpart is available).

Raw files are downloaded into data/raw/ if missing.
"""
from __future__ import annotations

import os
import pickle
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from qrshield.urlparse_lite import normalize  # noqa: E402

RAW = ROOT / "data" / "raw"
OUT = ROOT / "data"
RAW.mkdir(parents=True, exist_ok=True)
SEED = 42

SOURCES = {
    "urls_corpus_raw.csv": "https://raw.githubusercontent.com/faizann24/Using-machine-learning-to-detect-malicious-URLs/master/data/data.csv",
    "phishing_database_active.txt": "https://raw.githubusercontent.com/mitchellkrogza/Phishing.Database/master/phishing-links-ACTIVE.txt",
    "QuishingDataset.zip": "https://github.com/fouadtrad/Detecting-Quishing-Attacks-with-Machine-Learning-Techniques-Through-QR-Code-Analysis/raw/main/QuishingDataset.zip",
}


def download(name: str):
    dest = RAW / name
    if not dest.exists():
        print("downloading", name)
        urllib.request.urlretrieve(SOURCES[name], dest)
    return dest


# Restricted unpickler: only numpy array reconstruction is allowed, so a
# tampered pickle cannot execute arbitrary code.
_ALLOWED = {("numpy", "ndarray"), ("numpy", "dtype"),
            ("numpy._core.multiarray", "_reconstruct"), ("numpy.core.multiarray", "_reconstruct"),
            ("numpy._core.multiarray", "scalar"), ("numpy.core.multiarray", "scalar")}


class _SafeUnpickler(pickle.Unpickler):
    def find_class(self, module, name):
        if (module, name) in _ALLOWED:
            return super().find_class(module, name)
        raise pickle.UnpicklingError(f"blocked global {module}.{name}")


def safe_load(path: Path):
    with open(path, "rb") as f:
        return _SafeUnpickler(f).load()


def render(matrix, scale=8, quiet=4):
    a = (np.asarray(matrix) > 0).astype(np.uint8)
    img = np.where(a == 1, 255, 0).astype(np.uint8)  # dataset stores modules inverted
    img = np.pad(img, quiet, constant_values=255)
    return cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_NEAREST)


def build_d1():
    if not (RAW / "qr_codes_29.pickle").exists():
        z = download("QuishingDataset.zip")
        with zipfile.ZipFile(z) as zf:
            zf.extractall(RAW)
    X = safe_load(RAW / "qr_codes_29.pickle")
    y = np.asarray(safe_load(RAW / "qr_codes_29_labels.pickle")).astype(int)
    det = cv2.QRCodeDetector()
    cache = RAW / "d1_decoded_cache.csv"
    done = {}
    if cache.exists():
        c = pd.read_csv(cache, keep_default_na=False)
        done = {int(r.qr_index): (r.text, int(r.label)) for r in c.itertuples()}
    t0 = time.time()
    budget = float(os.environ.get("D1_BUDGET_SEC", "1e9"))
    for i, (m, lab) in enumerate(zip(X, y)):
        if i in done:
            continue
        if time.time() - t0 > budget:
            break
        text, _, _ = det.detectAndDecode(render(m, scale=6))  # inverted rendering decodes first try
        if not text:
            text, _, _ = det.detectAndDecode(255 - render(m, scale=6))
        done[i] = (text.strip(), int(lab))
    pd.DataFrame([(i, t, l) for i, (t, l) in sorted(done.items())],
                 columns=["qr_index", "text", "label"]).to_csv(cache, index=False)
    if len(done) < len(X):
        print(f"D1 partial: {len(done)}/{len(X)} decoded so far; rerun to continue")
        sys.exit(3)
    rows = [(i, t, l) for i, (t, l) in sorted(done.items()) if t]
    fail = len(X) - len(rows)
    df = pd.DataFrame(rows, columns=["qr_index", "url_raw", "label"])
    df["url"] = df.url_raw.map(normalize)
    df = df[df.url.str.len() > 0].drop_duplicates("url")
    print(f"D1: decoded {len(rows)}/{len(X)} (failed {fail}); unique {len(df)}; phishing share {df.label.mean():.3f}")
    # keep flat pixel matrices for the paper-replication baseline (compressed)
    np.savez_compressed(OUT / "d1_pixels.npz", X=X.astype(np.uint8), y=y)
    return df


def build_d2(d1_urls: set):
    raw = pd.read_csv(download("urls_corpus_raw.csv"), on_bad_lines="skip")
    raw["url"] = raw.url.astype(str).map(normalize)
    raw["label"] = (raw.label == "bad").astype(int)
    raw = raw[raw.url.str.len() > 0]
    conflict = raw.groupby("url").label.nunique()
    raw = raw[~raw.url.isin(conflict[conflict > 1].index)].drop_duplicates("url")
    n0 = len(raw)
    raw = raw[~raw.url.isin(d1_urls)]
    print(f"D2: {n0} unique urls, removed {n0 - len(raw)} that also appear in D1")
    bad = raw[raw.label == 1]
    good = raw[raw.label == 0]
    k = min(len(bad), 60000)
    out = pd.concat([bad.sample(k, random_state=SEED), good.sample(k, random_state=SEED)])
    return out.sample(frac=1, random_state=SEED).reset_index(drop=True)[["url", "label"]]


def build_d3(known: set, n=20000):
    lines = download("phishing_database_active.txt").read_text(errors="ignore").splitlines()
    urls = []
    for l in lines:
        l = l.strip()
        if l.lower().startswith(("http://", "https://")) and 8 < len(l) < 600:
            urls.append(l)
    s = pd.Series(urls).drop_duplicates()
    df = pd.DataFrame({"url": s.map(normalize)})
    df = df[~df.url.isin(known)].drop_duplicates("url")
    df = df.sample(min(n, len(df)), random_state=SEED).reset_index(drop=True)
    df["label"] = 1
    print(f"D3: {len(df)} modern phishing URLs sampled from {len(s)}")
    return df


if __name__ == "__main__":
    d1 = build_d1()
    d1[["url", "label", "qr_index"]].to_csv(OUT / "d1_quishing_qr.csv", index=False)
    d2 = build_d2(set(d1.url))
    d2.to_csv(OUT / "d2_url_corpus.csv", index=False)
    d3 = build_d3(set(d1.url) | set(d2.url))
    d3.to_csv(OUT / "d3_modern_phishing.csv", index=False)
    print("saved datasets to", OUT)
