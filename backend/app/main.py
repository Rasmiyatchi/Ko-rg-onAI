from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import __version__
from app.config import get_settings
from app.routers import admin, agronomist, auth, chat, diagnoses, encyclopedia, map, meta, superadmin


def create_app() -> FastAPI:
    s = get_settings()
    s.validate_for_runtime()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    startup_log = logging.getLogger("korgon")
    if s.email_provider == "smtp" and s.smtp_host not in ("mailpit", "localhost", "127.0.0.1") and not (
        s.smtp_user and s.smtp_password
    ):
        startup_log.error("SMTP_USER / SMTP_PASSWORD are empty: login codes cannot be e-mailed (see README, Gmail App password)")
    if not s.gemini_keys:
        if s.diagnosis_engine == "hybrid" and s.local_model_path:
            startup_log.warning("No GEMINI_API_KEY: diagnosis uses the local model only (uncertain cases go to agronomist "
                                "review); AI Agronom chat is unavailable")
        elif s.diagnosis_engine in ("gemini", "hybrid"):
            startup_log.error("No GEMINI_API_KEY configured: diagnosis and chat are unavailable")

    app = FastAPI(
        title="Ko'rg'on AI API",
        version=__version__,
        docs_url="/api/docs" if s.env != "prod" else None,
        redoc_url=None,
        openapi_url="/api/openapi.json" if s.env != "prod" else None,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=s.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    for r in (meta, auth, diagnoses, encyclopedia, agronomist, admin, superadmin, map, chat):
        app.include_router(r.router)
    if s.pharmacy_enabled:  # MVP-2 behind a feature flag (TZ 7)
        from app.routers import admin_pharmacy, pharmacy

        app.include_router(pharmacy.router)
        app.include_router(admin_pharmacy.router)

    @app.exception_handler(Exception)
    async def unhandled(_: Request, exc: Exception):  # never show stack traces to users (TZ 4.3)
        logging.getLogger("korgon").exception("unhandled error", exc_info=exc)
        return JSONResponse(status_code=500, content={"detail": {"error": "internal"}})

    return app


app = create_app()
