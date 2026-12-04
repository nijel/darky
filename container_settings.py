"""Django settings for the published container."""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

from settings import *  # noqa: F403

DEBUG = False
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "").strip()
if not SECRET_KEY:
    raise ImproperlyConfigured("Set DJANGO_SECRET_KEY.")

ALLOWED_HOSTS = [
    "localhost",
    "127.0.0.1",
    *os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(),
]
CSRF_TRUSTED_ORIGINS = os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split()
CSRF_COOKIE_SECURE = SESSION_COOKIE_SECURE = os.environ.get("DARKY_HTTPS") == "1"
if SESSION_COOKIE_SECURE:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

STATIC_ROOT = Path("/app/staticfiles")
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.ManifestStaticFilesStorage",
    },
}
DEFAULT_AUTO_FIELD = "django.db.models.AutoField"

database_engine = os.environ.get("DARKY_DB_ENGINE", "sqlite3")
if database_engine == "sqlite3":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": os.environ.get("DARKY_DB_NAME", "/data/darky.db"),
        },
    }
elif database_engine == "postgresql":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ["DARKY_DB_NAME"],
            "USER": os.environ["DARKY_DB_USER"],
            "PASSWORD": os.environ["DARKY_DB_PASSWORD"],
            "HOST": os.environ["DARKY_DB_HOST"],
            "PORT": os.environ.get("DARKY_DB_PORT", "5432"),
        },
    }
else:
    msg = f"Unsupported DARKY_DB_ENGINE: {database_engine}"
    raise ImproperlyConfigured(msg)
