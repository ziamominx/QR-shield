"""Train + evaluate QRShield. Run stages separately (each is cached):

    python scripts/run_experiments.py features
    python scripts/run_experiments.py e1        # in-distribution + baselines + pixel replication
    python scripts/run_experiments.py e2        # cross-dataset generalisation
    python scripts/run_experiments.py final     # train deployed model, calibrate, modern-phishing recall
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, f1_score, precision_score,
                             recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from qrshield.features import feature_names, vectorize  # noqa: E402

DATA, REP, MOD = ROOT / "data", ROOT / "reports", ROOT / "models"
REP.mkdir(exist_ok=True); MOD.mkdir(exist_ok=True)
SEED = 42
METRICS = REP / "metrics.json"
LGB_PARAMS = dict(objective="binary", learning_rate=0.05, num_leaves=63, min_child_samples=20,
                  feature_fraction=0.8, bagging_fraction=0.8, bagging_freq=1, lambda_l2=1.0,
                  verbose=-1, seed=SEED, num_threads=1)


def load_metrics():
    return json.loads(METRICS.read_text()) if METRICS.exists() else {}


def save_metrics(key, val):
    m = load_metrics(); m[key] = val
    METRICS.write_text(json.dumps(m, indent=2))


def score(y, p, thr=0.5):
    pred = (p >= thr).astype(int)
    out = dict(auc=roc_auc_score(y, p), ap=average_precision_score(y, p), acc=accuracy_score(y, pred),
               precision=precision_score(y, pred, zero_division=0), recall=recall_score(y, pred),
               f1=f1_score(y, pred), fpr=float(((pred == 1) & (y == 0)).sum() / max((y == 0).sum(), 1)))
    return {k: round(float(v), 4) for k, v in out.items()}


def fit_lgb(X, y, rounds=400, Xv=None, yv=None):
    ds = lgb.Dataset(X, y, feature_name=feature_names())
    return lgb.train(LGB_PARAMS, ds, num_boost_round=rounds)


def load_feats():
    d = {}
    for k in ("d1", "d2", "d3"):
        d[k] = np.load(DATA / f"feat_{k}.npy")
    return d


def stage_features():
    t = time.time()
    for k, f in (("d1", "d1_quishing_qr"), ("d2", "d2_url_corpus"), ("d3", "d3_modern_phishing")):
        df = pd.read_csv(DATA / f"{f}.csv")
        X = vectorize(df.url.tolist())
        np.save(DATA / f"feat_{k}.npy", X)
        print(k, X.shape, round(time.time() - t, 1), "s")


def splits():
    d1 = pd.read_csv(DATA / "d1_quishing_qr.csv"); d2 = pd.read_csv(DATA / "d2_url_corpus.csv")
    F = load_feats()
    i1 = np.arange(len(d1)); i2 = np.arange(len(d2))
    tr1, te1 = train_test_split(i1, test_size=0.2, stratify=d1.label, random_state=SEED)
    tr2, te2 = train_test_split(i2, test_size=0.2, stratify=d2.label, random_state=SEED)
    return d1, d2, F, (tr1, te1), (tr2, te2)


def stage_e1():
    d1, d2, F, (tr1, te1), _ = splits()
    X, y = F["d1"], d1.label.values
    res = {}
    models = {
        "Logistic Regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=1.0)),
        "Decision Tree": DecisionTreeClassifier(max_depth=14, random_state=SEED),
        "Random Forest": RandomForestClassifier(n_estimators=200, min_samples_leaf=2, n_jobs=1, random_state=SEED),
    }
    for name, m in models.items():
        t = time.time(); m.fit(X[tr1], y[tr1]); p = m.predict_proba(X[te1])[:, 1]
        res[name] = score(y[te1], p); res[name]["train_sec"] = round(time.time() - t, 1); print(name, res[name])
    t = time.time(); b = fit_lgb(X[tr1], y[tr1], 300); p = b.predict(X[te1])
    res["LightGBM (URL features)"] = score(y[te1], p); res["LightGBM (URL features)"]["train_sec"] = round(time.time() - t, 1)
    print("LightGBM", res["LightGBM (URL features)"])
    # ---- paper replication: pixel-only model on raw QR modules (no decoding)
    z = np.load(DATA / "d1_pixels.npz"); P = z["X"].reshape(len(z["X"]), -1).astype(np.float32)
    idx = d1.qr_index.values
    Xp = P[idx]
    t = time.time()
    bp = lgb.train({**LGB_PARAMS, "learning_rate": 0.08}, lgb.Dataset(Xp[tr1], y[tr1]), 250)
    pp = bp.predict(Xp[te1])
    res["LightGBM (QR pixels only, paper-style)"] = score(y[te1], pp)
    res["LightGBM (QR pixels only, paper-style)"]["train_sec"] = round(time.time() - t, 1)
    print("pixels", res["LightGBM (QR pixels only, paper-style)"])
    # ---- fusion: pixels + URL features
    t = time.time()
    Xf = np.hstack([X, Xp])
    bf = lgb.train({**LGB_PARAMS, "learning_rate": 0.08}, lgb.Dataset(Xf[tr1], y[tr1]), 250)
    pf = bf.predict(Xf[te1])
    res["LightGBM (URL + QR pixels fused)"] = score(y[te1], pf)
    res["LightGBM (URL + QR pixels fused)"]["train_sec"] = round(time.time() - t, 1)
    print("fused", res["LightGBM (URL + QR pixels fused)"])
    # how much of pixel signal is just payload length?
    from sklearn.metrics import roc_auc_score as auc
    res["_auc_url_length_only"] = round(float(auc(y[te1], F["d1"][te1][:, feature_names().index("url_len")])), 4)
    save_metrics("e1_d1_split", res)


def stage_e2():
    d1, d2, F, (tr1, te1), (tr2, te2) = splits()
    y1, y2 = d1.label.values, d2.label.values
    res = {}
    b = fit_lgb(F["d2"][tr2], y2[tr2], 300)
    res["train D2 -> test D2 (in-distribution)"] = score(y2[te2], b.predict(F["d2"][te2]))
    res["train D2 -> test D1 (QR dataset, unseen)"] = score(y1, b.predict(F["d1"]))
    b = fit_lgb(F["d1"][tr1], y1[tr1], 300)
    res["train D1 -> test D1 (in-distribution)"] = score(y1[te1], b.predict(F["d1"][te1]))
    res["train D1 -> test D2 (corpus, unseen)"] = score(y2, b.predict(F["d2"]))
    for k, v in res.items():
        print(k, v)
    save_metrics("e2_cross_dataset", res)


def stage_final():
    from sklearn.isotonic import IsotonicRegression
    d1, d2, F, (tr1, te1), (tr2, te2) = splits()
    y1, y2 = d1.label.values, d2.label.values
    X = np.vstack([F["d1"][tr1], F["d2"][tr2]]); y = np.concatenate([y1[tr1], y2[tr2]])
    # weight QR-native data x3 so deployment-like samples matter
    w = np.concatenate([np.full(len(tr1), 3.0), np.ones(len(tr2))])
    Xtr, Xcal, ytr, ycal, wtr, _ = train_test_split(X, y, w, test_size=0.15, stratify=y, random_state=SEED)
    ds = lgb.Dataset(Xtr, ytr, weight=wtr, feature_name=feature_names())
    dv = lgb.Dataset(Xcal, ycal, reference=ds)
    booster = lgb.train(LGB_PARAMS, ds, 1500, valid_sets=[dv],
                        callbacks=[lgb.early_stopping(60, verbose=False)])
    print("best iteration", booster.best_iteration)
    pcal = booster.predict(Xcal, num_iteration=booster.best_iteration)
    iso = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0).fit(pcal, ycal)
    cal = lambda p: iso.predict(p)  # noqa: E731
    booster.save_model(str(MOD / "model.txt"), num_iteration=booster.best_iteration)
    (MOD / "calibration.json").write_text(json.dumps(
        {"x": [round(float(v), 6) for v in iso.X_thresholds_], "y": [round(float(v), 6) for v in iso.y_thresholds_]}))
    res = {}
    p1 = cal(booster.predict(F["d1"][te1], num_iteration=booster.best_iteration))
    p2 = cal(booster.predict(F["d2"][te2], num_iteration=booster.best_iteration))
    res["D1 test (QR-decoded URLs)"] = score(y1[te1], p1)
    res["D2 test (URL corpus)"] = score(y2[te2], p2)
    pb = np.concatenate([p1, p2]); yb = np.concatenate([y1[te1], y2[te2]])
    res["Combined test"] = score(yb, pb)
    # thresholds: choose "high risk" cut at ~1% FPR on benign test, "suspicious" at 5% FPR-matching recall
    benign = pb[yb == 0]
    thr_high = float(np.quantile(benign, 0.99)); thr_susp = float(np.quantile(benign, 0.90))
    thr_high = float(np.clip(thr_high, 0.5, 0.9)); thr_susp = float(np.clip(thr_susp, 0.25, 0.5))
    res["thresholds"] = {"suspicious": round(thr_susp, 3), "high_risk": round(thr_high, 3)}
    for nm, thr in (("at_suspicious", thr_susp), ("at_high_risk", thr_high)):
        res[nm] = score(yb, pb, thr)
    # modern phishing recall (no benign available) at both thresholds
    p3 = cal(booster.predict(F["d3"], num_iteration=booster.best_iteration))
    res["D3 modern phishing recall"] = {"n": int(len(p3)), "recall_at_suspicious": round(float((p3 >= thr_susp).mean()), 4),
                                         "recall_at_high_risk": round(float((p3 >= thr_high).mean()), 4),
                                         "recall_at_0.5": round(float((p3 >= 0.5).mean()), 4)}
    print(json.dumps(res, indent=2))
    meta = {"features": feature_names(), "thresholds": res["thresholds"], "best_iteration": int(booster.best_iteration),
            "train_rows": int(len(Xtr)), "calibrated": True}
    (MOD / "meta.json").write_text(json.dumps(meta, indent=2))
    save_metrics("final_model", res)
    np.savez_compressed(REP / "final_preds.npz", p1=p1, y1=y1[te1], p2=p2, y2=y2[te2], p3=p3)


if __name__ == "__main__":
    {"features": stage_features, "e1": stage_e1, "e2": stage_e2, "final": stage_final}[sys.argv[1]]()
