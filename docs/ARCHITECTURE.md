# QRShield 2.0 — Architecture

QRShield is a digital safety companion. It checks QR codes and links with one shared Python
detection engine, explains the result in plain words through the QRShield Buddy, and serves
a web app and a browser extension from the same backend.

## Components

```
web/ (browser app)  ──┐
extension/ (Chrome) ──┼── FastAPI  ── qrshield engine (unchanged research code)
future mobile app  ───┘     │
                            ├── services.py   (adds category + Buddy message only)
                            ├── auth.py / db.py (optional accounts, SQLite)
                            └── buddy.py      (plain-language messages, en/hi/mr)
```

### Engine (preserved from the research prototype)

| Module | Job |
| --- | --- |
| `qrshield/qr_io.py` | Multi-strategy QR decoding (10 image variants, classic + Aruco detectors), QR generation |
| `qrshield/payload.py` | 12 payload types and type-specific rule checks |
| `qrshield/urlparse_lite.py` | Offline URL parser, suffix and shortener lists |
| `qrshield/features.py` | 67 URL features, keyword/brand/TLD lists |
| `qrshield/model.py` | LightGBM model, isotonic calibration, noisy-OR score, top-6 feature contributions |
| `qrshield/rules.py` | 16 URL flags with severity levels and rule weight |
| `qrshield/redirect.py` | Optional bounded redirect inspection with SSRF protections |
| `models/` | Trained model, calibration curve, feature metadata and thresholds |

These files were not changed in the 2.0 work. Scores, flags, thresholds and explanations
come from them directly.

### API layer (`qrshield/api/`)

| File | Job |
| --- | --- |
| `main.py` | FastAPI app, routes, error handlers, CORS, security headers, static web mount |
| `services.py` | Calls the engine. Adds a category (green/amber/red/gray) and a Buddy message. Never re-scores. |
| `buddy.py` | State mapping and plain-language messages in English, Hindi and Marathi |
| `auth.py` | PBKDF2 password hashing, bearer tokens, session checks |
| `db.py` | SQLite schema and queries (plain SQL, easy to move to PostgreSQL) |
| `schemas.py` | Pydantic request models and limits |
| `limiter.py` | In-memory rate limiter |
| `config.py` | Environment-driven settings |

### Web app (`web/`)

A single-page app with no build step: `index.html`, `styles.css`, `app.js`, `i18n.js`, `buddy.js`.
It is served by the API at `/`. Routes: `#/` landing, `#/app` dashboard, `#/scan/qr`,
`#/scan/url`, `#/history`, `#/settings`.

- History is stored in the browser by default. With an account it is stored on the server.
- Settings (language, large text, high contrast, Buddy animations, voice, alerts) are stored
  in the browser and also saved to the account when logged in.
- Every string that comes from a scanned QR code is escaped before it is put into the page.

### Browser extension (`extension/`)

Manifest V3. Popup scan, right-click "Scan link with QRShield", an optional page scanner and an
optional link warning page. Both options are off by default and need a host permission the user
grants in the popup. When page checks are on, `content.js` is registered for http(s) pages. It
checks visible links, plain-text URLs and QR images with the local API (through the service
worker), marks risky links and QR images, and shows a small summary panel. It does not read form
fields and never opens scanned links. Link warnings check top-level navigations and show a
warning page for high-risk results.

## Result categories

| Category | Meaning | Where it comes from |
| --- | --- | --- |
| green | Lower risk | URL label "Looks lower risk", or no high/medium payload flags |
| amber | Suspicious | URL label "Suspicious", or a medium payload flag |
| red | High risk | URL label "High risk", or a high payload flag |
| gray | Unverified | Scan could not be completed (decode failure, bad image, failed request) |

Green is never shown as "safe" or "guaranteed". The thresholds are unchanged from the
research model: suspicious 0.343, high risk 0.856.

## Buddy states

`idle`, `scanning`, `safe` (green), `suspicious` (amber), `danger` (red), `error` (gray),
`celebrate`. States are selected only from real results. The same SVG character is used on
the website and in the extension.

## Data flow: QR scan

1. Web app sends the image to `POST /api/v1/scan/qr`.
2. API checks size (5 MB), image type and that the file is a real image.
3. `decode_image` returns one or more payloads.
4. Each URL payload goes to `analyze_url`; other payloads go to `analyze`.
5. `services.py` maps the engine result to a category and picks the Buddy message.
6. If the user is logged in (and "save history" is on), the scan summary is stored.
7. The web app shows the result and keeps a local history entry when anonymous.

## Not built yet

- Native mobile apps (Flutter). The API and result shape are ready for them.
- AI-written explanations that call an external model. The rule-based Buddy is the fallback
  and the only explanation path today.
- PostgreSQL deployment. SQLite is used locally with the same table design.
