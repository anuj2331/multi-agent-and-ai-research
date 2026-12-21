from fastapi import APIRouter

from app.config import get_settings
from app.llm import get_model_name
from app.schemas.responses import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(status="ok", model=get_model_name(settings))
