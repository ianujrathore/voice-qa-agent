"""Health check endpoints."""

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from app.config import settings
from app.models.schemas import HealthResponse
from app.services.rag_engine import rag_engine

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("", response_model=HealthResponse)
@router.get("/", response_model=HealthResponse)
async def health_check():
    """
    Check the health of the application and its services.
    """
    services = {}

    # Check Qdrant
    try:
        info = await rag_engine.get_collection_info()
        services["qdrant"] = {
            "status": "healthy",
            "collection": info.get("name"),
            "vectors": info.get("vectors_count", 0),
        }
    except Exception as e:
        services["qdrant"] = {"status": "unhealthy", "error": str(e)}

    # Check Gemini (basic check via RAG engine)
    try:
        # If RAG engine initialized, Gemini is working
        if rag_engine._initialized:
            services["gemini"] = {"status": "healthy"}
        else:
            services["gemini"] = {"status": "not_initialized"}
    except Exception as e:
        services["gemini"] = {"status": "unhealthy", "error": str(e)}

    # Overall status
    all_healthy = all(
        s.get("status") == "healthy" for s in services.values()
    )

    return HealthResponse(
        status="healthy" if all_healthy else "degraded",
        version=settings.app_version,
        timestamp=datetime.now(timezone.utc),
        services=services,
    )


@router.get("/ready")
async def readiness_check():
    """
    Kubernetes-style readiness probe.
    """
    try:
        # Quick check that services are responsive
        await rag_engine.get_collection_info()
        return {"status": "ready"}
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))


@router.get("/live")
async def liveness_check():
    """
    Kubernetes-style liveness probe.
    """
    return {"status": "alive"}
