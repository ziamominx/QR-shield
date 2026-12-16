"""FastAPI application for QRShield 2.0.

Run locally:
    uvicorn qrshield.api.main:app --host 127.0.0.1 --port 8000
"""
from __future__ import annotations

import io
import zipfile
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, File, Query, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from PIL import Image, UnidentifiedImageError
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import auth, config, db, services
from .errors import AppError
from .limiter import auth_limiter, scan_limiter
from .schemas import (LoginRequest, PayloadScanRequest, Preferences, RedirectRequest,
                      RegisterRequest, UrlBatchRequest, UrlScanRequest)

Image.MAX_IMAGE_PIXELS = config.MAX_IMAGE_PIXELS


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init_db()
    yield


def _client(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _lang(lang: str = Query(default="en")) -> str:
    if lang not in config.LANGUAGES:
        raise AppError(422, "unsupported_language", "Language must be one of: en, hi, mr.")
    return lang


def _public_user(user: dict) -> dict:
    return {"id": user["id"], "email": user["email"], "display_name": user["display_name"]}


def _save_scan(request: Request, report: dict) -> bool:
    user = auth.user_from_auth(request.headers.get("authorization"))
    if user is None:
        return False
    db.add_history(user["id"], report, report.get("message", ""))
    return True


async def _optional_user(request: Request) -> dict | None:
    return auth.user_from_auth(request.headers.get("authorization"))


def create_app() -> FastAPI:
    app = FastAPI(
        title="QRShield API",
        version=config.API_VERSION,
        description="Explainable QR and URL safety checks, backed by the QRShield detection engine.",
        lifespan=lifespan,
    )
    origins = config.cors_origins()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "DENY"
        return response

    @app.exception_handler(AppError)
    async def app_error_handler(_: Request, exc: AppError):
        error = {"code": exc.code, "message": exc.message, **exc.extra}
        return JSONResponse(status_code=exc.status, content={"error": error})

    @app.exception_handler(RequestValidationError)
    async def validation_handler(_: Request, exc: RequestValidationError):
        fields = [{"field": ".".join(str(p) for p in e.get("loc", [])[1:]) or "body", "problem": e.get("msg", "")}
                  for e in exc.errors()][:10]
        return JSONResponse(status_code=422, content={"error": {
            "code": "validation_error", "message": "Some fields are missing or have a wrong format.", "fields": fields}})

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(_: Request, exc: StarletteHTTPException):
        code = {404: "not_found", 405: "method_not_allowed"}.get(exc.status_code, "http_error")
        return JSONResponse(status_code=exc.status_code, content={"error": {"code": code, "message": str(exc.detail)}})

    # ------------------------------------------------------------------ health
    @app.get("/api/v1/health")
    def health():
        return {"status": "ok", "service": "qrshield-api", "version": config.API_VERSION}

    # ------------------------------------------------------------------ scans
    @app.post("/api/v1/scan/qr")
    async def scan_qr(request: Request, file: UploadFile = File(...), lang: str = Depends(_lang),
                      check_redirects: bool = False, save_history: bool = True):
        scan_limiter.check(_client(request), config.RATE_SCAN_PER_MINUTE)
        limit = config.max_upload_bytes()
        data = await file.read(limit + 1)
        if len(data) > limit:
            raise AppError(413, "file_too_large", f"The image is too large. The limit is {limit // (1024 * 1024)} MB.")
        if not data:
            raise AppError(422, "empty_file", "The uploaded file is empty.")
        content_type = (file.content_type or "").lower()
        if content_type and content_type not in config.ALLOWED_IMAGE_TYPES and not content_type.startswith("image/"):
            raise AppError(415, "unsupported_media_type", "Upload a PNG, JPEG, WEBP or BMP image.")
        try:
            with Image.open(io.BytesIO(data)) as probe:
                probe.verify()
        except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError) as exc:
            raise AppError(422, "invalid_image", "Could not read this image. Use a PNG, JPEG, WEBP or BMP picture.") from exc
        report = services.qr_report(data, lang, check_redirects)
        saved = False
        if save_history:
            for code in report["codes"]:
                saved = _save_scan(request, code) or saved
        report["saved"] = saved
        return report

    @app.post("/api/v1/scan/url")
    async def scan_url(request: Request, body: UrlScanRequest, lang: str = Depends(_lang)):
        scan_limiter.check(_client(request), config.RATE_SCAN_PER_MINUTE)
        report = services.url_report(body.url, lang, body.check_redirects)
        report["saved"] = _save_scan(request, report) if body.save_history else False
        return report

    @app.post("/api/v1/scan/urls")
    async def scan_urls(request: Request, body: UrlBatchRequest, lang: str = Depends(_lang)):
        scan_limiter.check(_client(request), config.RATE_SCAN_PER_MINUTE)
        results = services.url_batch_report(body.urls, lang)
        return {"results": results, "count": len(results)}

    @app.post("/api/v1/scan/payload")
    async def scan_payload(request: Request, body: PayloadScanRequest, lang: str = Depends(_lang)):
        scan_limiter.check(_client(request), config.RATE_SCAN_PER_MINUTE)
        report = services.payload_report(body.payload, lang)
        report["saved"] = _save_scan(request, report) if body.save_history else False
        return report

    @app.post("/api/v1/scan/redirect")
    def scan_redirect(request: Request, body: RedirectRequest):
        scan_limiter.check(_client(request), config.RATE_SCAN_PER_MINUTE)
        return services.redirect_report(body.url)

    # ------------------------------------------------------------------- auth
    @app.post("/api/v1/auth/register", status_code=201)
    def register(request: Request, body: RegisterRequest):
        auth_limiter.check(_client(request), config.RATE_AUTH_PER_MINUTE)
        email = body.email.strip().lower()
        if not auth.valid_email(email):
            raise AppError(422, "invalid_email", "Enter a valid email address.")
        if db.get_user_by_email(email) is not None:
            raise AppError(409, "email_taken", "An account with this email already exists.")
        user_id = db.create_user(email, auth.hash_password(body.password), body.display_name.strip())
        token = auth.issue_token(user_id)
        return {"token": token, "user": {"id": user_id, "email": email, "display_name": body.display_name.strip()}}

    @app.post("/api/v1/auth/login")
    def login(request: Request, body: LoginRequest):
        auth_limiter.check(_client(request), config.RATE_AUTH_PER_MINUTE)
        row = db.get_user_by_email(body.email.strip().lower())
        if row is None or not auth.verify_password(body.password, row["password_hash"]):
            raise AppError(401, "invalid_credentials", "Email or password is incorrect.")
        token = auth.issue_token(int(row["id"]))
        return {"token": token, "user": {"id": int(row["id"]), "email": row["email"], "display_name": row["display_name"]}}

    @app.post("/api/v1/auth/logout")
    def logout(request: Request):
        user = auth.require_user(request.headers.get("authorization"))
        db.delete_session(auth.token_hash(user["token"]))
        return {"ok": True}

    @app.get("/api/v1/auth/me")
    def me(request: Request):
        return {"user": _public_user(auth.require_user(request.headers.get("authorization")))}

    # ---------------------------------------------------------------- history
    @app.get("/api/v1/history")
    def get_history(request: Request, limit: int = Query(default=50, ge=1, le=200), category: str | None = None):
        user = auth.require_user(request.headers.get("authorization"))
        if category is not None and category not in ("green", "amber", "red", "gray"):
            raise AppError(422, "invalid_category", "Category must be green, amber, red or gray.")
        items, total = db.list_history(user["id"], limit, category)
        return {"items": items, "total": total}

    @app.delete("/api/v1/history")
    def delete_history(request: Request, id: int | None = Query(default=None, ge=1)):
        user = auth.require_user(request.headers.get("authorization"))
        return {"deleted": db.delete_history(user["id"], id)}

    # --------------------------------------------------------------- settings
    @app.get("/api/v1/settings")
    def get_settings(request: Request):
        user = auth.require_user(request.headers.get("authorization"))
        return {"settings": db.get_preferences(user["id"])}

    @app.put("/api/v1/settings")
    def put_settings(request: Request, body: Preferences):
        user = auth.require_user(request.headers.get("authorization"))
        prefs = body.model_dump()
        db.save_preferences(user["id"], prefs)
        return {"settings": prefs}

    # -------------------------------------------------------- extension files
    @app.get("/downloads/qrshield-extension.zip")
    def download_extension():
        if not config.EXTENSION_DIR.is_dir():
            raise AppError(404, "not_found", "The extension package is not available.")
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for path in sorted(config.EXTENSION_DIR.rglob("*")):
                if path.is_file():
                    zf.write(path, path.relative_to(config.EXTENSION_DIR).as_posix())
        return Response(
            content=buf.getvalue(),
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="qrshield-extension.zip"'},
        )

    # ------------------------------------------------------------- static web
    if config.WEB_DIR.exists():
        app.mount("/", StaticFiles(directory=str(config.WEB_DIR), html=True), name="web")
    return app


app = create_app()
