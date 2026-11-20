"""Health and readiness endpoint."""

from fastapi import APIRouter, Depends

from api.schemas.research import HealthResponse
from api.services.research_service import ResearchService, get_research_service

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, summary="Check API readiness")
def health(
    service: ResearchService = Depends(get_research_service),
) -> HealthResponse:
    return HealthResponse.model_validate(service.health())
