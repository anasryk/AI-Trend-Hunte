"""Read-only research dataset endpoints."""

from fastapi import APIRouter, Depends, Query

from api.schemas.research import (
    ClusterListResponse,
    OpportunityListResponse,
    OverviewResponse,
    PaperPage,
    TopicListResponse,
    TrendListResponse,
)
from api.services.research_service import (
    LIMITATIONS,
    OPPORTUNITY_INTERPRETATION,
    ResearchService,
    get_research_service,
)

router = APIRouter(prefix="/research", tags=["research"])


@router.get("/overview", response_model=OverviewResponse)
def overview(
    service: ResearchService = Depends(get_research_service),
) -> OverviewResponse:
    return OverviewResponse.model_validate(service.overview())


@router.get("/topics", response_model=TopicListResponse)
def topics(
    service: ResearchService = Depends(get_research_service),
) -> TopicListResponse:
    records = service.topic_records()
    return TopicListResponse.model_validate({"topics": records, "total": len(records)})


@router.get("/trends", response_model=TrendListResponse)
def trends(
    service: ResearchService = Depends(get_research_service),
) -> TrendListResponse:
    return TrendListResponse.model_validate(service.trends())


@router.get("/opportunities", response_model=OpportunityListResponse)
def opportunities(
    service: ResearchService = Depends(get_research_service),
) -> OpportunityListResponse:
    records = service.opportunities_ranked()
    return OpportunityListResponse.model_validate(
        {
            "opportunities": records,
            "total": len(records),
            "interpretation": OPPORTUNITY_INTERPRETATION,
            "limitations": LIMITATIONS,
        }
    )


@router.get("/papers", response_model=PaperPage)
def papers(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None, min_length=1, max_length=200),
    year: int | None = Query(default=None, ge=2022, le=2026),
    category: str | None = Query(default=None, min_length=1, max_length=32),
    cluster_id: int | None = Query(default=None, ge=0, le=11),
    service: ResearchService = Depends(get_research_service),
) -> PaperPage:
    result = service.papers_page(
        page=page,
        page_size=page_size,
        search=search,
        year=year,
        category=category,
        cluster_id=cluster_id,
    )
    return PaperPage.model_validate(result)


@router.get("/clusters", response_model=ClusterListResponse)
def clusters(
    service: ResearchService = Depends(get_research_service),
) -> ClusterListResponse:
    return ClusterListResponse.model_validate(service.clusters())
