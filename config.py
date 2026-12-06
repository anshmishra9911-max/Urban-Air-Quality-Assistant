
import os
from datetime import timedelta
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

BASE_DIR = Path(__file__).resolve().parent.parent


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise RuntimeError(
            f"Environment variable {name} must be an integer."
        ) from exc


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "sqlite:///app.db"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = _env_bool(
        "SESSION_COOKIE_SECURE", False
    )
    SESSION_COOKIE_SAMESITE = "Lax"

    PERMANENT_SESSION_LIFETIME = timedelta(
        seconds=_env_int(
            "PERMANENT_SESSION_LIFETIME_SECONDS", 1800
        )
    )
    SESSION_REFRESH_EACH_REQUEST = True

    RATELIMIT_DEFAULT = os.getenv(
        "RATELIMIT_DEFAULT", "100 per hour"
    )
    RATELIMIT_STORAGE_URI = os.getenv(
        "RATELIMIT_STORAGE_URI", "memory://"
    )
    RATELIMIT_HEADERS_ENABLED = True

    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    GEMINI_MODEL = os.getenv(
        "GEMINI_MODEL", "gemini-2.5-flash"
    )
    WAQI_API_TOKEN = os.getenv("WAQI_API_TOKEN")
    DEFAULT_CITY = os.getenv("DEFAULT_CITY", "Prayagraj")

    ADMIN_EMAIL = os.getenv("ADMIN_EMAIL")
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD")
    ADMIN_TOTP_SECRET = os.getenv("ADMIN_TOTP_SECRET")
    ADMIN_TOTP_REQUIRED = _env_bool(
        "ADMIN_TOTP_REQUIRED", True
    )

    MAX_CONTENT_LENGTH = 1024 * 1024

    ARGON2_TIME_COST = 3
    ARGON2_MEMORY_COST = 65536
    ARGON2_PARALLELISM = 2

    LOGIN_MAX_FAILURES = 5
    LOGIN_LOCKOUT_SECONDS = 900

    TRUST_PROXY = _env_bool("TRUST_PROXY", False)
    AUTO_CREATE_DB = _env_bool("AUTO_CREATE_DB", True)

    @staticmethod
    def validate():
        environment = os.getenv(
            "FLASK_ENV",
            os.getenv("APP_ENV", "development")
        ).lower()

        production = (
            environment == "production"
            or _env_bool("PRODUCTION", False)
        )

        secret = Config.SECRET_KEY

        if production and (not secret or len(secret) < 32):
            raise RuntimeError(
                "Production startup refused: SECRET_KEY must be "
                "set to a random value of at least 32 characters."
            )

        if not secret:
            Config.SECRET_KEY = (
                "development-only-change-this-secret"
            )

        if production:
            Config.SESSION_COOKIE_SECURE = True

        if not Config.SQLALCHEMY_DATABASE_URI:
            raise RuntimeError(
                "DATABASE_URL must not be empty."
            )

        if Config.ADMIN_TOTP_REQUIRED:
            if not Config.ADMIN_TOTP_SECRET:
                raise RuntimeError(
                    "ADMIN_TOTP_SECRET is required when "
                    "ADMIN_TOTP_REQUIRED=true."
                )

            try:
                import pyotp
                pyotp.TOTP(Config.ADMIN_TOTP_SECRET).now()
            except Exception as exc:
                raise RuntimeError(
                    "ADMIN_TOTP_SECRET is invalid."
                ) from exc

        if bool(Config.ADMIN_EMAIL) != bool(Config.ADMIN_PASSWORD):
            raise RuntimeError(
                "ADMIN_EMAIL and ADMIN_PASSWORD must "
                "be configured together."
            )

        if Config.ADMIN_PASSWORD and len(
            Config.ADMIN_PASSWORD
        ) < 10:
            raise RuntimeError(
                "ADMIN_PASSWORD must contain at least "
                "10 characters."
            )

        if production and Config.SECRET_KEY.startswith(
            "development-only"
        ):
            raise RuntimeError(
                "Development SECRET_KEY cannot be used in production."
            )
