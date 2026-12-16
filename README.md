# QRShield 2.0

**Scan Smart. Click Safe. Stay Protected.**

QRShield is a digital safety companion that checks suspicious QR codes and links, explains
potential threats in simple words, and helps people make safer decisions online. It is built
on the original QRShield research engine: a multi-strategy QR decoder, a calibrated LightGBM
URL model over 67 features, 16 transparent URL rules, rule checks for non-link QR content,
and an optional SSRF-safe redirect checker.

![Landing page](docs/screenshots/landing.png)

## What is in this version

| Part | Path | Description |
| --- | --- | --- |
| Detection engine | `qrshield/*.py`, `models/` | Preserved research code. Not modified. |
| HTTP API | `qrshield/api/` | FastAPI service with QR, URL, payload and redirect scans; optional accounts, history and settings |
| Web app | `web/` | Premium dark single-page app served by the API (landing, dashboard, QR scanner, URL scanner, history, settings) |
| QRShield Buddy | `web/buddy.js`, `extension/buddy.js` | Animated SVG character with 7 states, driven by real scan results, with voice output |
| Browser extension | `extension/` | Chrome Manifest V3: popup scan, right-click scan, automatic page check for links, text URLs and QR images, optional warning page before dangerous links |
| Research | `data/`, `scripts/`, `reports/`, `docs/PROJECT_REPORT.md` | Datasets, experiments, metrics and report, unchanged |
| Tests | `tests/` | Engine tests plus API tests |

Streamlit is removed. The old `app.py`, `qrshield/ui.py` and `qrshield/ui_style.css` were deleted.

## Run locally (Windows)

Requires Python 3.10 or later.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
uvicorn qrshield.api.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 for the web app and http://127.0.0.1:8000/docs for the API docs.

On macOS or Linux, activate with `source .venv/bin/activate`.

If `uvicorn` does not start from the command line, this always works:

```powershell
python -c "import uvicorn; uvicorn.run('qrshield.api.main:app', host='127.0.0.1', port=8000)"
```

## Browser extension

1. Start the API (above).
2. Open `chrome://extensions`, turn on **Developer mode**, click **Load unpacked**, and pick the `extension/` folder.
3. Click the QRShield icon, paste a link, and press **Check now**.
4. Optional: right-click any link on a page → **Scan link with QRShield**.
5. Optional: open the extension settings and turn on **Automatically check links, visible URLs and QR codes on web pages** and/or **Warn me before opening dangerous links in this browser**. Chrome asks for permission to read pages and images. With page checks on, QRShield checks links, text URLs and QR images on pages you visit, marks risky items, and lists them in a small panel. With link warnings on, it shows a warning page before high-risk links.

The extension needs the API address (default `http://127.0.0.1:8000`). It never opens links
for you. With page checks on, it reads link addresses, visible text URLs and image URLs on
pages you visit only to check them with your local API.

## Languages and accessibility

- English, Hindi and Marathi for the interface and the Buddy messages.
- Large text mode, high contrast mode, reduced-motion support, keyboard-friendly controls and skip link.
- Optional read-aloud using the device voice (browser SpeechSynthesis).
- Technical flag lines from the engine are currently shown in English in all languages.

## API overview

`POST /api/v1/scan/qr`, `/scan/url`, `/scan/urls`, `/scan/payload`, `/scan/redirect`; `GET /api/v1/health`;
accounts under `/api/v1/auth/*`; history and settings under `/api/v1/history` and `/api/v1/settings`.
See [docs/API.md](docs/API.md), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md),
[docs/DATABASE.md](docs/DATABASE.md) and [docs/SECURITY.md](docs/SECURITY.md).

## Tests

```powershell
pytest -q
```

`tests/test_core.py` checks the engine (features, model bounds, payload rules, QR decode, redirect refusals).
`tests/test_api.py` checks the API (scan categories, QR multiple codes, Buddy states and languages,
upload limits, auth, settings, history isolation, rate limits).

## Research results (from the included datasets only)

The final combined held-out test reported AUC 0.985 and F1 0.935. On a separate recent
phishing feed, 93.2% of links exceeded the suspicious threshold and 75.1% exceeded the
high-risk threshold; that feed has no benign links, so it cannot estimate false positives.
Cross-dataset AUC was 0.933 in one direction and 0.811 in the other. These numbers are
research results and do not guarantee real-world accuracy. See
[docs/PROJECT_REPORT.md](docs/PROJECT_REPORT.md) and `reports/metrics.json`.

## No automatic actions

QRShield never opens scanned links, sends messages, starts calls, initiates payments or installs apps.
A green result means "lower risk" and is never shown as a guarantee.

## Known limitations

- Mobile apps (Flutter for Android and iOS) are planned but not built in this version. The API is ready for them.
- The Buddy uses rule-based messages. There is no external AI model call; adding one must be opt-in and must not change scores.
- The extension covers Chrome and Chromium browsers. It warns on full-page navigations only and only when enabled.
- The redirect checker is optional and contacts public hosts only when you ask for it.
- Accounts use SQLite locally; move to PostgreSQL and HTTPS before hosting publicly (see `docs/SECURITY.md`).
- The web font falls back to system fonts when Geist is not installed or loaded.

## References

- Trad, F. and Chehab, A. (2025, revised 2026). *Detecting Quishing Attacks with Machine Learning Techniques Through QR Code Analysis*. [arXiv:2505.03451](https://arxiv.org/abs/2505.03451).
- Akram, M. W., Sood, K., and Ul Hassan, M. (2025). *QRïS: A Preemptive Novel Method for Quishing Detection Through Structural Features of QR*. [arXiv:2510.17175](https://arxiv.org/abs/2510.17175).
- Alsulami, A. et al. (2025). *Efficient Malicious QR Code Detection System Using an Advanced Deep Learning Approach*. [Computers, Materials & Continua](https://www.techscience.com/CMES/v145n1/64345/html).
