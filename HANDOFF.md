# QRShield — Handoff notes (v2.0)

## State

- Streamlit interface removed. New FastAPI backend + static web app + Chrome extension.
- Research engine (`qrshield/*.py`, `models/`, `data/`, `reports/`, `scripts/`, `docs/PROJECT_REPORT.md`) preserved and unchanged.
- Tests: `tests/test_core.py` (5) and `tests/test_api.py` (13). Run `pytest -q`.

## Run

```
.venv/Scripts/python.exe -c "import uvicorn; uvicorn.run('qrshield.api.main:app', host='127.0.0.1', port=8000, log_level='info')"
```

Web app: http://127.0.0.1:8000 — API docs: http://127.0.0.1:8000/docs

## Notes

- `.gitattributes` sets `* -text`; keep it. Git autocrlf corrupted `models/model.txt` once.
- Extension icons are generated PNGs in `extension/icons/`; loader uses `extension/` folder directly.
- Anonymous history lives in browser localStorage (`qs_history`); accounts use SQLite `data/qrshield.db`.
- Buddy messages: `qrshield/api/buddy.py` (server side, en/hi/mr) and `web/i18n.js` (interface text).
- Scan pipeline: `qrshield/api/services.py` wraps the engine; never duplicate scoring elsewhere.
- Not built yet: Flutter mobile apps, external AI explanations, PostgreSQL migration, extension store packaging.
