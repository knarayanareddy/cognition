"""CLB FastAPI Application — Cognitive Load Balancer MVP 1.0."""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import auth, config, consent, health, interventions, miro, scenarios, scores, signals, team, user_data

app = FastAPI(
    title="Cognitive Load Balancer",
    description="Your Miro board thinks. Your agent acts.",
    version="1.0.0",
    docs_url="/docs" if settings.app_env != "production" else None,
    redoc_url=None,
)

# CORS for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url.rstrip("/")],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    """Add baseline browser security headers to every response."""
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if settings.app_env.lower() == "production":
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


# Routers
app.include_router(health.router, prefix="/api/v1", tags=["system"])
app.include_router(auth.router, prefix="/api/v1/auth", tags=["authentication"])
app.include_router(consent.router, prefix="/api/v1/consent", tags=["consent"])
app.include_router(user_data.router, prefix="/api/v1/user", tags=["user-data"])
app.include_router(signals.router, prefix="/api/v1/signals", tags=["signals"])
app.include_router(scores.router, prefix="/api/v1/scores", tags=["scores"])
app.include_router(scenarios.router, prefix="/api/v1/scenarios", tags=["scenarios"])
app.include_router(miro.router, prefix="/api/v1/miro", tags=["miro"])
app.include_router(interventions.router, prefix="/api/v1/interventions", tags=["interventions"])
app.include_router(team.router, prefix="/api/v1/team", tags=["team"])
app.include_router(config.router, prefix="/api/v1/config", tags=["config"])


@app.get("/")
async def root():
    """Root endpoint — CLB system info and links."""
    return {
        "name": "Cognitive Load Balancer (CLB)",
        "tagline": "Your Miro board thinks. Your agent acts.",
        "version": "MVP 1.0",
        "status": "running",
        "links": {
            "health": "/api/v1/health",
            "scores": "/api/v1/scores/current",
            "signals": "/api/v1/signals/current",
            "scenarios": "/api/v1/scenarios",
            "interventions": "/api/v1/interventions/history",
            "team_heatmap": "/api/v1/team/heatmap",
            "api_docs": "/docs",
        },
        "miro_board": settings.miro_board_url,
        "github": "https://github.com/knarayanareddy/cognition",
    }
