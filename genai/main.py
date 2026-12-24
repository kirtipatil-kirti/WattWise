"""Standalone FastAPI application for local testing of the WattWise GenAI module."""

from fastapi import FastAPI

from genai.routes import router as ai_router

app = FastAPI(
    title="WattWise Generative AI API",
    description=(
        "Standalone FastAPI service for Member 3's Generative AI module. "
        "In production, Member 1 mounts `genai.routes.router` into the main backend "
        "behind JWT authentication and household-level authorization."
    ),
    version="0.1.0",
)

app.include_router(ai_router)


@app.get("/", tags=["Root"])
def root() -> dict[str, str]:
    """Provide quick navigation to Swagger documentation and health endpoint."""
    return {
        "service": "WattWise Generative AI Module",
        "docs": "/docs",
        "health": "/ai/health",
    }
