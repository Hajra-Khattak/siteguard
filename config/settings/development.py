"""
SiteGuard – Development settings.
Uses SQLite so no database server is needed.
"""
from .base import *  # noqa: F401,F403

DEBUG = True
SECRET_KEY = "dev-only-secret-key-do-not-use-in-production"
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "0.0.0.0", "testserver"]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",  # noqa: F405
    }
}

# Show emails in console during development
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
