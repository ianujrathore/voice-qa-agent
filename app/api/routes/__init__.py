"""API route modules."""

from app.api.routes.health import router as health_router
from app.api.routes.pdf import router as pdf_router
from app.api.routes.voice import router as voice_router

__all__ = ["health_router", "pdf_router", "voice_router"]
