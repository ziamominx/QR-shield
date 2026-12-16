# QRShield — current project handoff

The project is now a runnable Streamlit prototype. Start with `README.md`.

## Complete

- URL parser, 67 URL features, robust multi-strategy QR decoder, and non-URL payload analyzers.
- Explainable URL rules and calibrated LightGBM wrapper with native feature contribution explanations.
- Optional redirect inspection, disabled by default, limited to public HTTP(S) targets and five hops.
- Streamlit upload/camera interface, scan history, payload views, risk labels, flags, and opt-in redirects.
- Four harmless demo QR images using `example.org` / `.test` and fake payment/Wi-Fi values.
- Synthetic robustness sweep (48 cases), metric/robustness plots, pytest coverage, README, and project report.
- Included model, calibration metadata, processed datasets, metrics and final predictions.

## Run the app

```powershell
python -m pip install -r requirements.txt
streamlit run app.py
```

## Reproduce generated artifacts

```powershell
python scripts/make_demo_qr.py
python scripts/robustness.py
python scripts/make_reports.py
python -m pytest -q
```

To retrain, run the data preparation script (it downloads omitted raw inputs), then use the stages documented in README.md. The included `reports/metrics.json` results are preserved from the prior experiment and are not recomputed by the app.

## Evaluation notes

The final held-out combined D1+D2 AUC/F1 are 0.9846/0.9353. D3 contains only recent phishing URLs, so its recall does not estimate false-positive rate. Cross-dataset AUC fell to 0.9325 and 0.8109 in the two directions. `https://google.com` was lower risk in the sanity check; bare `https://www.wikipedia.org` was just over the suspicious cutoff (0.34337 vs 0.343). That boundary case is documented and the evaluation threshold remains unchanged.

The robustness study uses three generated reserved-domain QR payloads and synthetic blur/noise/JPEG/scale damage. It is not a field camera study. URL scores are risk estimates rather than a guarantee of safety. Redirect inspection contacts a public host only when the user enables it.
