"""Compatibility shim so `uvicorn main:app` keeps working. The application lives in app/main.py."""

from app.main import app

__all__ = ["app"]
