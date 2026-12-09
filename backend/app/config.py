"""Application settings. Every tunable value lives here and can be overridden from `.env`.

TZ 4.5: confidence thresholds are configured here, never hard-coded in engine code.
TZ 4.3: Gemini model name comes from env only (`GEMINI_MODEL`), there is no default in code.
"""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_JWT_SECRET = "dev-only-change-me"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    env: Literal["dev", "test", "prod"] = "dev"
    database_url: str = "sqlite:///./korgon.db"
    redis_url: str = ""  # empty -> in-process fallbacks (tests / quick local runs)
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # --- auth ---
    jwt_secret: str = DEFAULT_JWT_SECRET
    jwt_expires_min: int = 60 * 24 * 7
    otp_ttl_sec: int = 600  # e-mail can be slow: 10 minutes
    otp_max_attempts: int = 5
    otp_dev_echo: bool = False  # dev only: return OTP in API response so the UI can show it
    consent_version: str = "2026-12-01"

    # --- e-mail (login codes). Owner decision 2026-12-01: login by e-mail only, phone is a contact field ---
    email_provider: Literal["console", "smtp"] = "console"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""  # empty -> "Ko'rg'on AI <SMTP_USER>" (Gmail only sends From the authenticated address)
    smtp_security: Literal["starttls", "ssl", "none"] = "starttls"
    smtp_timeout_sec: int = 15
    dev_mailbox_url: str = ""  # dev only: link to the Mailpit inbox shown on the login page

    # --- rate limits (TZ 9) ---
    rate_otp_per_min: int = 1  # per e-mail address
    rate_otp_per_ip_hour: int = 20  # protects against sending mail to many addresses from one client
    rate_diagnosis_per_min: int = 10
    rate_chat_per_min: int = 20

    # --- diagnosis / AI (TZ 4) ---
    diagnosis_engine: Literal["gemini", "local", "hybrid", "mock"] = "gemini"
    diagnosis_queue: Literal["rq", "sync"] = "sync"
    conf_high: float = 0.85
    conf_low: float = 0.60
    gemini_api_key: str = ""  # primary key (normally from a billing-enabled project)
    gemini_api_keys: str = ""  # backup keys, comma separated, each from a DIFFERENT Google Cloud project
    gemini_model: str = ""
    gemini_rpm: int = 8  # global requests/minute towards Gemini (free tier is low and changes)
    gemini_max_retries: int = 3
    gemini_backoff_base_sec: float = 2.0
    gemini_timeout_sec: int = 60
    prompt_version: str = "diagnose_v1"
    gemini_enum_max: int = 100  # larger closed lists are enforced by prompt + server-side validation
    local_model_path: str = ""  # path to model_vX.onnx; its labels/card json must sit next to it
    chat_enabled: bool = True
    chat_model: str = ""  # falls back to gemini_model

    # --- images (TZ M2) ---
    max_image_mb: float = 10.0
    min_image_side: int = 224
    max_images: int = 5
    max_stored_side: int = 1600
    quality_min_brightness: float = 30.0
    # Laplacian variance on a 512px copy. Calibrated on sample photos: sharp leaves 400–1700,
    # Gaussian blur r=4 gives 1–9. Raise carefully after collecting real field photos.
    quality_min_sharpness: float = 12.0

    # --- storage ---
    storage_backend: Literal["local", "s3"] = "local"
    storage_dir: str = "./storage"
    s3_endpoint_url: str = ""
    s3_bucket: str = ""
    s3_access_key: str = ""
    s3_secret_key: str = ""

    # --- agro-pharmacy (TZ 7, MVP-2) ---
    pharmacy_enabled: bool = False
    commission_rate: float = 0.0
    commission_overrides: str = "{}"  # JSON: {"category": rate}
    order_accept_timeout_min: int = 15

    # --- public contacts / links (shown in UI; empty = hidden) ---
    contact_telegram: str = ""
    contact_phone: str = ""
    contact_email: str = ""
    payment_url: str = ""

    # --- telegram bot (M8, optional) ---
    telegram_bot_token: str = ""
    public_app_url: str = "http://localhost:3000"

    seed_demo: bool = False

    @field_validator("conf_low", "conf_high")
    @classmethod
    def _unit_interval(cls, v: float) -> float:
        if not 0.0 <= v <= 1.0:
            raise ValueError("confidence threshold must be within [0, 1]")
        return v

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def commission_override_map(self) -> dict[str, float]:
        try:
            data = json.loads(self.commission_overrides or "{}")
            return {str(k): float(v) for k, v in data.items()}
        except (ValueError, AttributeError):
            return {}

    @property
    def gemini_keys(self) -> list[str]:
        """Primary key first, then backups; duplicates removed. Order = failover priority."""
        raw = [self.gemini_api_key] + self.gemini_api_keys.replace("\n", ",").replace(";", ",").split(",")
        return list(dict.fromkeys(k.strip() for k in raw if k and k.strip()))

    @property
    def effective_smtp_from(self) -> str:
        if self.smtp_from.strip():
            return self.smtp_from.strip()
        return f"Ko'rg'on AI <{self.smtp_user}>" if self.smtp_user else "Ko'rg'on AI <no-reply@korgon.local>"

    @property
    def effective_smtp_password(self) -> str:
        # Google shows app passwords as "abcd efgh ijkl mnop"; the real password has no spaces.
        if self.smtp_host.strip().lower().endswith("gmail.com"):
            return "".join(self.smtp_password.split())
        return self.smtp_password

    @property
    def effective_chat_model(self) -> str:
        return self.chat_model or self.gemini_model

    def validate_for_runtime(self) -> None:
        """Fail fast on dangerous production configuration."""
        if self.conf_low > self.conf_high:
            raise RuntimeError("CONF_LOW must not exceed CONF_HIGH")
        if self.env == "prod":
            if self.jwt_secret == DEFAULT_JWT_SECRET or len(self.jwt_secret) < 32:
                raise RuntimeError("JWT_SECRET must be set to a random value of 32+ chars in prod")
            if self.diagnosis_engine == "mock":
                raise RuntimeError("DIAGNOSIS_ENGINE=mock is not allowed in prod")
            if self.otp_dev_echo:
                raise RuntimeError("OTP_DEV_ECHO must be false in prod")
            if self.email_provider == "console":
                raise RuntimeError("EMAIL_PROVIDER=console is not allowed in prod (login codes would not be delivered)")
            if self.email_provider == "smtp" and not self.smtp_host:
                raise RuntimeError("SMTP_HOST is required when EMAIL_PROVIDER=smtp")


@lru_cache
def get_settings() -> Settings:
    return Settings()
