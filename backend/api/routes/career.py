"""FastAPI routes for Career Intelligence."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from api.core.config import Settings
from api.schemas.career import (
    AssociationRulesResponseSchema,
    ExtractionResponseSchema,
    ExtractSkillsRequest,
    JobMatchingResponseSchema,
    JobMatchRequest,
    MarketSkillsResponseSchema,
    PredictiveResponseSchema,
    ProfileRequest,
    RecommendationResponseSchema,
)
from api.services.career_service import CareerService

router = APIRouter(prefix="/career", tags=["career"])


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


SettingsDep = Annotated[Settings, Depends(get_settings)]


@router.get(
    "/skills",
    response_model=MarketSkillsResponseSchema,
    summary="Get aggregated market skills intelligence",
    description="Returns top demanded technology skills, market breakdown (Pakistan vs Remote), and role/experience distributions.",
)
def get_market_skills(settings: SettingsDep) -> MarketSkillsResponseSchema:
    return CareerService.get_market_skills(settings.backend_root)


@router.get(
    "/rules",
    response_model=AssociationRulesResponseSchema,
    summary="Get mined technology skill association rules",
    description="Returns co-occurrence rules with Support, Confidence, Lift, and human-readable explanations.",
)
def get_association_rules(
    settings: SettingsDep,
    min_support: float = Query(default=0.02, ge=0.0, le=1.0),
    min_confidence: float = Query(default=0.15, ge=0.0, le=1.0),
    min_lift: float = Query(default=1.0, ge=0.0),
) -> AssociationRulesResponseSchema:
    return CareerService.get_association_rules(
        settings.backend_root,
        min_support=min_support,
        min_confidence=min_confidence,
        min_lift=min_lift,
    )


@router.post(
    "/recommend",
    response_model=RecommendationResponseSchema,
    summary="Generate personalized technology skill recommendations",
    description="Takes a career profile and computes transparently scored skill recommendations based on market demand, role fit, and skill synergy.",
)
def recommend_skills(
    request: ProfileRequest, settings: SettingsDep
) -> RecommendationResponseSchema:
    return CareerService.recommend(settings.backend_root, request)


@router.post(
    "/match-jobs",
    response_model=JobMatchingResponseSchema,
    summary="Match user profile against real vacancies",
    description="Scores and ranks canonical vacancies based on skill overlap, target role, and market preference with direct application links.",
)
def match_jobs(
    request: JobMatchRequest, settings: SettingsDep
) -> JobMatchingResponseSchema:
    return CareerService.match_jobs(settings.backend_root, request)


@router.get(
    "/trends",
    response_model=PredictiveResponseSchema,
    summary="Get predictive intelligence and trend forecasting report",
    description="Returns chronological research forecasting evaluations, cross-domain momentum, and job market forecast readiness documentation.",
)
def get_predictive_report(settings: SettingsDep) -> PredictiveResponseSchema:
    return CareerService.get_predictive_report(settings.backend_root)


@router.post(
    "/extract-skills",
    response_model=ExtractionResponseSchema,
    summary="Extract technical skills from text",
    description="Runs NLP pattern matching against maintained technology taxonomy and returns extracted skills with span evidence.",
)
def extract_skills_endpoint(request: ExtractSkillsRequest) -> ExtractionResponseSchema:
    return CareerService.extract_skills_from_text(
        text=request.text, source_field=request.source_field
    )
