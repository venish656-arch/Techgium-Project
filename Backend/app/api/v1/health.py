from datetime import datetime, timezone
from fastapi import APIRouter
from core.config import settings
from schemas.health import HealthResponse

router = APIRouter(tags=["Health"])

@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    return HealthResponse(status="ok", service=settings.PROJECT_NAME, version="1.0.0", timestamp=datetime.now(timezone.utc))
