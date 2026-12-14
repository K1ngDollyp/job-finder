from fastapi import FastAPI, Request, Response

from app.core.config import settings as app_settings
from app.routers import (
    applications,
    auth,
    companies,
    health,
    jobs,
    ops,
    resumes,
    searches,
    settings,
)

is_prod = app_settings.environment == "production"
app = FastAPI(
    title="Remote Job Aggregator API",
    version="0.1.0",
    docs_url=None if is_prod else "/docs",
    redoc_url=None if is_prod else "/redoc",
    openapi_url=None if is_prod else "/openapi.json",
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next: object) -> Response:
    """Attach security headers to all responses."""
    response: Response = await call_next(request)  # type: ignore[operator]
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = "frame-ancestors 'none'"
    return response


app.include_router(health.router)
app.include_router(auth.router)
app.include_router(jobs.router)
app.include_router(settings.router)
app.include_router(companies.router)
app.include_router(applications.router)
app.include_router(ops.router)
app.include_router(searches.router)
app.include_router(resumes.router)
