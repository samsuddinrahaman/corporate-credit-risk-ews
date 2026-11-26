"""FastAPI application entrypoint for CreditWatch EWS."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routers import admin, alerts, auth, borrowers, portfolio
from src.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "Enterprise-style Corporate Credit Risk & Early Warning System (CreditWatch EWS). "
        "Independent Portfolio Case Study — Simulated Banking Environment."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(borrowers.router)
app.include_router(alerts.router)
app.include_router(portfolio.router)
app.include_router(admin.router)


@app.get("/api/v1/health", tags=["System"])
def health_check():
    """Service health endpoint."""
    return {"status": "healthy", "service": settings.APP_SHORT_NAME, "version": "1.0.0"}
