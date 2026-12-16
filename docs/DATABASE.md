# QRShield 2.0 — Data storage

Anonymous users keep history in browser local storage. Accounts are optional and use SQLite
by default (`data/qrshield.db`, override with `QRSHIELD_DB`). The schema is plain SQL and maps
directly to PostgreSQL tables for a hosted deployment.

## Tables

### users
| Column | Type | Notes |
| --- | --- | --- |
| id | INTEGER PK | |
| email | TEXT UNIQUE NOT NULL | stored lower-case |
| password_hash | TEXT NOT NULL | `pbkdf2_sha256$iterations$salt$hash` |
| display_name | TEXT NOT NULL DEFAULT '' | |
| created_at | TEXT NOT NULL | ISO-8601 UTC |

### sessions
| Column | Type | Notes |
| --- | --- | --- |
| token_hash | TEXT PK | SHA-256 of the bearer token; the token itself is never stored |
| user_id | INTEGER → users(id) ON DELETE CASCADE | |
| created_at | TEXT NOT NULL | |
| expires_at | TEXT NOT NULL | 14 days after creation |

### user_preferences
| Column | Type | Notes |
| --- | --- | --- |
| user_id | INTEGER PK → users(id) ON DELETE CASCADE | |
| language | TEXT | `en`, `hi` or `mr` |
| text_size | TEXT | `normal` or `large` |
| high_contrast | INTEGER (bool) | |
| buddy_animations | INTEGER (bool) | |
| voice | INTEGER (bool) | |
| notifications | INTEGER (bool) | |
| updated_at | TEXT NOT NULL | |

### scan_history
| Column | Type | Notes |
| --- | --- | --- |
| id | INTEGER PK AUTOINCREMENT | |
| user_id | INTEGER → users(id) ON DELETE CASCADE | |
| scan_type | TEXT | `url`, `qr` or `payload` |
| payload_type | TEXT | engine payload kind (url, upi, wifi, ...) |
| payload | TEXT | scanned content, max 500 characters |
| category | TEXT | `green`, `amber`, `red`, `gray` |
| label | TEXT | Lower risk / Suspicious / High risk / Unverified |
| score | REAL NULL | engine score for URL results |
| summary | TEXT | short English summary |
| created_at | TEXT NOT NULL | ISO-8601 UTC |

Index: `(user_id, id DESC)` for fast newest-first lists.

## What is not stored

- Uploaded QR images
- Screenshots
- Passwords in plain text
- Raw bearer tokens
- Any OTP, UPI PIN or banking data

## Retention and deletion

- Users can delete one item or all cloud history from the app (`DELETE /api/v1/history`).
- Deleting a user removes history, preferences and sessions through foreign-key cascades.
- Browser history can be cleared in settings; it is limited to 100 items.
- Sessions expire after 14 days and expired rows are removed when used.

## Planned additions (not in this version)

`devices`, `security_notifications` and `reported_urls` tables are planned for mobile push
notifications and a community report queue. They are not created yet.
