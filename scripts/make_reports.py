"""Build plots from the experiment metrics and saved final predictions."""
from __future__ import annotations
import json
import sys
import csv
from pathlib import Path
import lightgbm as lgb
import matplotlib.pyplot as plt
import numpy as np
from sklearn.calibration import calibration_curve
from sklearn.metrics import ConfusionMatrixDisplay, RocCurveDisplay

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from qrshield.features import feature_names

REP = ROOT / "reports"
REP.mkdir(exist_ok=True)
metrics = json.loads((REP / "metrics.json").read_text(encoding="utf-8"))
preds = np.load(REP / "final_preds.npz")

def save(name):
    plt.tight_layout(); plt.savefig(REP / name, dpi=160, bbox_inches="tight"); plt.close()

plt.figure(figsize=(7, 5))
for key, y, p in [("D1", preds["y1"], preds["p1"]), ("D2", preds["y2"], preds["p2"]),
                  ("Combined", np.r_[preds["y1"], preds["y2"]], np.r_[preds["p1"], preds["p2"]])]:
    result_key = {"D1": "D1 test (QR-decoded URLs)", "D2": "D2 test (URL corpus)", "Combined": "Combined test"}[key]
    RocCurveDisplay.from_predictions(y, p, name=f"{key} (AUC {metrics['final_model'][result_key]['auc']:.3f})", ax=plt.gca())
plt.title("ROC curves — held-out test sets"); save("roc_curves.png")

y = np.r_[preds["y1"], preds["y2"]]; p = np.r_[preds["p1"], preds["p2"]]
thr = metrics["final_model"]["thresholds"]["suspicious"]
fig, ax = plt.subplots(figsize=(5, 4)); ConfusionMatrixDisplay.from_predictions(y, p >= thr, display_labels=["Benign", "Phishing"], cmap="Blues", ax=ax)
ax.set_title(f"Combined test at suspicious threshold ({thr:.3f})"); save("confusion_matrix.png")

fig, ax = plt.subplots(figsize=(6, 5))
for label, yy, pp in [("D1", preds["y1"], preds["p1"]), ("D2", preds["y2"], preds["p2"]), ("Combined", y, p)]:
    frac, mean = calibration_curve(yy, pp, n_bins=10, strategy="quantile")
    ax.plot(mean, frac, marker="o", label=label)
ax.plot([0, 1], [0, 1], "--", color="grey"); ax.set(xlabel="Mean predicted probability", ylabel="Observed phishing fraction", title="Calibration on held-out data"); ax.legend(); save("calibration.png")

cross = metrics["e2_cross_dataset"]
labels = list(cross)
fig, ax = plt.subplots(figsize=(9, 4.5)); x = np.arange(len(labels)); width = .36
ax.bar(x-width/2, [cross[k]["auc"] for k in labels], width, label="AUC")
ax.bar(x+width/2, [cross[k]["fpr"] for k in labels], width, label="False-positive rate")
ax.set_xticks(x, [v.replace(" -> ", " → ").replace(" (", "\n(") for v in labels], rotation=0, fontsize=8); ax.set_ylim(0, 1); ax.legend(); ax.set_title("Cross-dataset generalisation at 0.5 threshold"); save("cross_dataset.png")

booster = lgb.Booster(model_file=str(ROOT / "models" / "model.txt"))
imp = booster.feature_importance(importance_type="gain"); names = feature_names(); top = np.argsort(imp)[-15:]
fig, ax = plt.subplots(figsize=(8, 6)); ax.barh([names[i].replace("_", " ") for i in top], imp[top]); ax.set_title("Top 15 LightGBM features by split gain"); ax.set_xlabel("Gain"); save("feature_importance.png")

robust_path = REP / "robustness.csv"
if robust_path.exists():
    with robust_path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    kinds = list(dict.fromkeys(row["degradation"] for row in rows))
    fig, axes = plt.subplots(1, len(kinds), figsize=(14, 3.8))
    for ax, kind in zip(axes, kinds):
        subset = [row for row in rows if row["degradation"] == kind]
        severities = sorted({float(row["severity"]) for row in subset})
        for metric, label, marker in (("naive_success", "Single pass", "o"), ("robust_success", "Preprocessing", "s")):
            rates = [np.mean([int(r[metric]) for r in subset if float(r["severity"]) == severity]) for severity in severities]
            ax.plot(severities, rates, marker=marker, label=label)
        ax.set_title(kind.replace("_", " ")); ax.set_ylim(-.05, 1.05); ax.set_ylabel("Decode success rate")
        ax.set_xlabel("Severity setting"); ax.grid(alpha=.2)
    axes[-1].legend(loc="lower left", fontsize=8); fig.suptitle("Synthetic QR image robustness (n=3 per setting)"); save("robustness.png")
print("Saved evaluation plots in reports/ (robustness plot is included when robustness.csv exists).")
