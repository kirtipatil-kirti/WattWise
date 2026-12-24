"""FastAPI APIRouter for WattWise Generative AI endpoints (Member 3)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from genai.chatbot import answer_energy_question
from genai.config import Settings, get_settings
from genai.data_summary import (
    DatasetNotFoundError,
    HouseholdNotFoundError,
    check_datasets_available,
)
from genai.recommendations import generate_recommendations
from genai.report_generator import generate_monthly_report
from genai.schemas import (
    ChatRequest,
    ChatResponse,
    HealthResponse,
    MonthlyReportRequest,
    MonthlyReportResponse,
    RecommendationRequest,
    RecommendationResponse,
)

router = APIRouter(prefix="/ai", tags=["Generative AI"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Check Generative AI module health",
)
def ai_health(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Return operational status, mode (live/mock), and dataset availability without exposing secrets."""
    datasets = check_datasets_available(settings=settings)
    any_dataset = any(datasets.values())
    return HealthResponse(
        status="ok" if any_dataset else "degraded",
        provider="google-gemini",
        mode="mock" if settings.use_mock_mode else "live",
        gemini_configured=settings.is_gemini_configured,
        model=settings.gemini_model,
        datasets_available=datasets,
    )


@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Ask the WattWise AI Energy Assistant",
)
def ai_chat(
    payload: ChatRequest,
    settings: Settings = Depends(get_settings),
) -> ChatResponse:
    """Answer a household electricity question grounded in deterministic consumption metrics."""
    try:
        return answer_energy_question(payload, settings=settings)
    except HouseholdNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except DatasetNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post(
    "/recommendations",
    response_model=RecommendationResponse,
    summary="Generate personalized energy-saving recommendations",
)
def ai_recommendations(
    payload: RecommendationRequest,
    settings: Settings = Depends(get_settings),
) -> RecommendationResponse:
    """Generate structured, evidence-backed energy-saving recommendations."""
    try:
        return generate_recommendations(payload, settings=settings)
    except HouseholdNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except DatasetNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post(
    "/monthly-report",
    response_model=MonthlyReportResponse,
    summary="Generate an automated monthly energy report",
)
def ai_monthly_report(
    payload: MonthlyReportRequest,
    settings: Settings = Depends(get_settings),
) -> MonthlyReportResponse:
    """Generate a structured JSON (and optional Markdown) monthly electricity report."""
    try:
        return generate_monthly_report(payload, settings=settings)
    except HouseholdNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except DatasetNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
