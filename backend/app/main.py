import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.api import (
    admin,
    auth,
    dashboard,
    health,
    instructor,
    platform,
    roster,
    runtime_components,
    runtime_controls,
    runtime_coach,
    runtime_debrief,
    runtime_host_platform,
    runtime_learning,
    runtime_persona,
    runtime_platform,
    runtime_review,
    runtime_rollout,
    runtime_round_control,
    runtime_transformation,
)
from app.database import engine
from app.simulation.types import pack_view_scope

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Startup complete")
    yield
    await engine.dispose()


class PackViewScopeMiddleware:
    """Give each HTTP request one detached copy of each case pack it reads.

    RuntimePackV1 deep-copies its content on every attribute access so callers
    can never alias the bound pack.  Building one response can touch that
    content hundreds of times; sharing one detached copy per request keeps the
    same guarantee at a fraction of the cost.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        with pack_view_scope():
            await self.app(scope, receive, send)


def create_app() -> FastAPI:
    from app.config import settings
    docs = settings.API_DOCS
    app = FastAPI(
        docs_url="/docs" if docs else None, redoc_url="/redoc" if docs else None, openapi_url="/openapi.json" if docs else None,
        title="MIS Simulation",
        description="Management Information Systems simulation platform",
        version="0.2.0",
        lifespan=lifespan,
    )
    app.add_middleware(PackViewScopeMiddleware)

    app.include_router(health.router, prefix="/api")
    app.include_router(auth.router, prefix="/api")
    app.include_router(admin.router, prefix="/api")
    app.include_router(instructor.router, prefix="/api")
    app.include_router(platform.router, prefix="/api")
    app.include_router(roster.router, prefix="/api")
    app.include_router(dashboard.router, prefix="/api")
    app.include_router(runtime_platform.router, prefix="/api")
    app.include_router(runtime_components.router, prefix="/api")
    app.include_router(runtime_rollout.router, prefix="/api")
    app.include_router(runtime_review.router, prefix="/api")
    app.include_router(runtime_debrief.router, prefix="/api")
    app.include_router(runtime_coach.router, prefix="/api")
    app.include_router(runtime_controls.router, prefix="/api")
    app.include_router(runtime_round_control.router, prefix="/api")
    app.include_router(runtime_persona.router, prefix="/api")
    app.include_router(runtime_host_platform.router, prefix="/api")
    app.include_router(runtime_learning.router, prefix="/api")
    app.include_router(runtime_transformation.router, prefix="/api")

    @app.exception_handler(IntegrityError)
    async def integrity_error_handler(request, exc: IntegrityError):
        """Catch unhandled DB constraint violations and return a user-friendly 409."""
        detail = str(exc.orig) if exc.orig else str(exc)
        if "foreign key" in detail.lower() or "violates foreign key" in detail.lower():
            msg = "Cannot complete this action — other records still reference this item. Remove related data first."
        elif "unique" in detail.lower() or "duplicate" in detail.lower():
            msg = "A record with this value already exists."
        else:
            msg = "A database constraint prevented this action."
        logger.warning("IntegrityError on %s %s: %s", request.method, request.url.path, detail)
        return JSONResponse(status_code=409, content={"detail": msg})

    return app


app = create_app()
