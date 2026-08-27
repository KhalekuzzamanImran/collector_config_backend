from .base import *  # noqa: F403
import os

DEBUG = False
if SECRET_KEY == "dev-only-change-me":  # noqa: F405
    raise RuntimeError("DJANGO_SECRET_KEY must be set in production")
if not os.getenv("DB_NAME"):
    raise RuntimeError("DB_NAME must be set in production")
