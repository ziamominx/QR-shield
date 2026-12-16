# QRShield API (v1)

Base URL (local): `http://127.0.0.1:8000/api/v1`
Interactive docs: `http://127.0.0.1:8000/docs`

All responses are JSON. Errors always use this shape:

```json
{ "error": { "code": "qr_not_decoded", "message": "No QR code could be decoded.", "buddy": { "state": "error", "message": "..." } } }
```

Rate limits: 60 scan requests and 15 login/register requests per client per minute (in memory,
configurable with `QRSHIELD_RATE_SCAN` and `QRSHIELD_RATE_AUTH`).

## Health

`GET /api/v1/health` → `200 {"status": "ok", "service": "qrshield-api", "version": "1.0"}`

## Scans

Optional query parameter `lang=en|hi|mr` on `/scan/qr`, `/scan/url`, `/scan/payload` selects
the Buddy message language. Default is `en`.

Optional header `Authorization: Bearer <token>` saves the scan to the user's history
(unless `save_history` is false). Anonymous scans are never stored on the server.

### POST /api/v1/scan/url

Body:

```json
{ "url": "https://example.org/page", "check_redirects": false, "save_history": true }
```

Response fields:

| Field | Meaning |
| --- | --- |
| `scan_type` | `url` |
| `payload`, `payload_type` | The checked text and its type (`url`) |
| `category` | `green`, `amber`, `red` or `gray` |
| `label` | Lower risk / Suspicious / High risk / Unverified |
| `message` | English summary of the category |
| `score` | Combined score from the engine (unchanged formula) |
| `flags` | URL rule flags with `code`, `severity`, `title`, `detail` |
| `url_analysis` | Engine output: `model_probability`, `rule_probability`, `score`, `thresholds`, `flags`, top-6 `reasons` |
| `redirects` | `null`, or redirect result, or `{"error": "..."}` if the check stopped |
| `buddy` | `{"state", "message"}` — localized plain-language text |
| `saved` | `true` when saved to the user's history |
| `created_at` | UTC timestamp |

### POST /api/v1/scan/urls

Batch URL scan for the browser extension page scanner. Body: `{ "urls": ["https://a.example", "https://b.example"] }`
(1 to 40 URLs, each 1 to 4,096 characters). One request counts as one scan request for rate limits.
Nothing is saved to history. Returns `{ "count", "results": [...] }` in input order. Each result has
`url`, `category`, `label`, `message`, `score`, `flags` (high and medium only) and `buddy`. A URL
that cannot be analysed gets a `gray` result instead of failing the whole batch.

### POST /api/v1/scan/qr

`multipart/form-data` with field `file` (PNG, JPEG, WEBP or BMP, up to 5 MB).
Query: `lang`, `check_redirects` (default false), `save_history` (default true).

Response:

```json
{
  "count": 1, "strategy": "classic+original", "attempts": 1,
  "category": "red", "label": "High risk", "message": "...",
  "buddy": { "state": "danger", "message": "STOP! ..." },
  "codes": [ { "...": "one scan report per QR code" } ],
  "created_at": "2026-12-16T12:00:00+00:00"
}
```

The overall category is the worst category of all codes found.
Errors: `413 file_too_large`, `415 unsupported_media_type`, `422 invalid_image`,
`422 qr_not_decoded` (includes a gray-state Buddy message).

### POST /api/v1/scan/payload

Body: `{ "payload": "upi://pay?pa=merchant@okaxis&am=5", "save_history": true }`

URL payloads are routed to the URL analysis. Other payloads return `payload_analysis`
(`kind`, `fields`, `flags`), `fields` at top level and `score: null`.

### POST /api/v1/scan/redirect

Body: `{ "url": "https://example.org/" }` — follows at most 5 public HTTP/HTTPS redirects,
4 s timeout per hop, never reads response bodies, rejects non-public IP addresses.
Returns `{"chain", "final_url", "status", "hops"}`. `400 unsafe_target` for refused targets.

## Accounts

| Method | Path | Body | Notes |
| --- | --- | --- | --- |
| POST | `/auth/register` | `email`, `password` (8–128), `display_name` | `201 {token, user}`; `409 email_taken` |
| POST | `/auth/login` | `email`, `password` | `200 {token, user}`; `401 invalid_credentials` |
| POST | `/auth/logout` | — (Bearer) | Deletes the session |
| GET | `/auth/me` | — (Bearer) | `{user}` |

Tokens are random 32-byte values. Only their SHA-256 hashes are stored. Sessions last 14 days.
Passwords are hashed with PBKDF2-HMAC-SHA256 (390,000 iterations, random salt).

## History and settings (login required)

| Method | Path | Notes |
| --- | --- | --- |
| GET | `/history?limit=50&category=red` | `{items, total}`, newest first; limit 1–200 |
| DELETE | `/history` | Deletes all items; `?id=123` deletes one item; returns `{deleted}` |
| GET | `/settings` | `{settings}` with `language`, `text_size`, `high_contrast`, `buddy_animations`, `voice`, `notifications` |
| PUT | `/settings` | Same fields; returns saved settings |

## Configuration (environment variables)

| Variable | Default | Purpose |
| --- | --- | --- |
| `QRSHIELD_DB` | `data/qrshield.db` | SQLite file path |
| `QRSHIELD_MAX_UPLOAD_BYTES` | `5242880` | Maximum QR image size |
| `QRSHIELD_CORS_ORIGINS` | `*` | Comma-separated allowed origins |
| `QRSHIELD_RATE_SCAN` | `60` | Scan requests per minute per client |
| `QRSHIELD_RATE_AUTH` | `15` | Auth requests per minute per client |
