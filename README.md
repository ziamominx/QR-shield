# QRShield

QRShield is a Streamlit prototype for inspecting QR codes before a person opens their contents. It decodes QR images locally, classifies common payload types, applies a calibrated LightGBM URL model plus transparent URL rules, and explains the leading model features.

## Run locally

Requires Python 3.10 or later.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

On macOS/Linux activate with `source .venv/bin/activate`. Streamlit Community Cloud can use `app.py` as the main file; deploy the project folder to a GitHub repository and keep `models/` and the installed package files in that repository. The raw source downloads are not needed to run the app.

## What it does

- Reads an uploaded QR image or a camera capture; decoding and scoring run locally in the app process.
- Handles URLs, UPI, Wi-Fi, SMS, phone, email, crypto, geo, contact, calendar and unusual URI schemes.
- URL scans show calibrated model probability, a combined score, red flags, and top LightGBM contributions.
- Redirect inspection is optional and off by default. If enabled, it follows at most five HTTP(S) hops, checks and pins public destination IPs, uses a four second per-request timeout, and does not read the response body.

No scan automatically opens a link or sends a message/payment. Risk labels are estimates; a low score does not establish that a site is safe. The trained model handles URL-like payloads. Other types are rule-based. This project is a research prototype, not a security guarantee.

## Included evaluation

`reports/metrics.json` contains experiment results from the included datasets. The final combined held-out test reported AUC 0.985 and F1 0.935. On the separate recent phishing list, 93.2% exceeded the suspicious threshold and 75.1% exceeded the high-risk threshold; that feed contains phishing URLs only and cannot estimate false-positive rate. Cross-source tests were weaker (AUC 0.933 in one direction and 0.811 in the other), which is a central limitation. See [the project report](docs/PROJECT_REPORT.md).

## Datasets and reproducibility

The ZIP includes processed datasets and a trained model. Raw downloads are omitted. `python scripts/prepare_data.py` fetches dataset sources; review source terms and the script before rerunning. Then run:

```powershell
python scripts/run_experiments.py features
python scripts/run_experiments.py e1
python scripts/run_experiments.py e2
python scripts/run_experiments.py final
python scripts/robustness.py
python scripts/make_reports.py
python scripts/make_demo_qr.py
pytest -q
```

Demo QR codes use reserved `example.org` and `.test` names and fake payment/Wi-Fi values. They are not real threat samples. `reports/robustness.csv` compares naive and multi-strategy decoding across blur, noise, JPEG quality and downscaling. Run `python scripts/make_reports.py` after model evaluation to regenerate metric plots.

## Project contents

- `app.py`: Streamlit interface
- `qrshield/`: decoder, URL features, payload checks, rules, model wrapper and optional redirect checker
- `models/`: LightGBM model, calibration mapping and thresholds
- `data/`: processed research data (not needed for serving)
- `scripts/`: dataset preparation, experiments, robustness study and report generation
- `reports/`: experiment metrics, predictions, generated plots and robustness table
- `demo_qr/`: harmless sample QR images

## Known limitations

- Dataset source bias causes substantial cross-dataset degradation; results should not be read as universal accuracy.
- The high-risk and suspicious thresholds were selected on the included evaluation splits, which are not a substitute for a prospective deployment study.
- Lexical URL analysis cannot inspect page content, account for user context, or reliably assess benign-looking compromised links.
- Redirect checks can contact external public hosts when explicitly enabled; they are optional and disabled by default.
- The app has no reputation feed, authentication, persistence, or production monitoring.

## References

- Trad, F. and Chehab, A. (2025, revised 2026). *Detecting Quishing Attacks with Machine Learning Techniques Through QR Code Analysis*. [arXiv:2505.03451](https://arxiv.org/abs/2505.03451). Reports a QR-pixel baseline AUC around 0.91, used as a replication target here.
- Akram, M. W., Sood, K., and Ul Hassan, M. (2025). *QRïS: A Preemptive Novel Method for Quishing Detection Through Structural Features of QR*. [arXiv:2510.17175](https://arxiv.org/abs/2510.17175). Studies transparent structural QR features and reports accuracy up to 83.18% on its generated dataset.
- Alsulami, A. et al. (2025). *Efficient Malicious QR Code Detection System Using an Advanced Deep Learning Approach*. [Computers, Materials & Continua](https://www.techscience.com/CMES/v145n1/64345/html).
