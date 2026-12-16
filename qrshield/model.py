"""Load the bundled URL model and combine it with transparent rule evidence."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import lightgbm as lgb
import numpy as np

from .features import vectorize
from .rules import rule_weight, url_flags

ROOT = Path(__file__).resolve().parents[1]


@lru_cache(maxsize=1)
def _assets():
    with (ROOT / "models" / "meta.json").open(encoding="utf-8") as f:
        meta = json.load(f)
    with (ROOT / "models" / "calibration.json").open(encoding="utf-8") as f:
        calibration = json.load(f)
    booster = lgb.Booster(model_file=str(ROOT / "models" / "model.txt"))
    return booster, meta, calibration


def risk_label(score: float, thresholds: dict) -> str:
    if score >= thresholds["high_risk"]:
        return "High risk"
    if score >= thresholds["suspicious"]:
        return "Suspicious"
    return "Looks lower risk"


def analyze_url(url: str, top_n: int = 6) -> dict:
    """Score a URL without making any network requests."""
    booster, meta, calibration = _assets()
    x = vectorize([url])
    raw_prob = float(booster.predict(x, num_iteration=meta.get("best_iteration"))[0])
    model_prob = float(np.interp(raw_prob, calibration["x"], calibration["y"]))
    flags = url_flags(url)
    rules_prob = rule_weight(flags)
    score = 1.0 - (1.0 - model_prob) * (1.0 - rules_prob)
    contrib = booster.predict(x, pred_contrib=True, num_iteration=meta.get("best_iteration"))[0]
    features = meta["features"]
    reasons = sorted(
        ({"feature": name, "contribution": float(value), "direction": "raises" if value > 0 else "lowers"}
         for name, value in zip(features, contrib[:-1]) if abs(float(value)) > 1e-8),
        key=lambda item: abs(item["contribution"]), reverse=True,
    )[:top_n]
    thresholds = meta["thresholds"]
    return {"url": url, "kind": "url", "score": score, "model_probability": model_prob,
            "rule_probability": rules_prob, "label": risk_label(score, thresholds),
            "thresholds": thresholds, "flags": flags, "reasons": reasons}
