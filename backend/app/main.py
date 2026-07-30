from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.core.config import settings
from app.core.rate_limit import limiter
from app.database.connection import engine, Base
from app.routers import auth, scanner, training, dev_assistant, websites, team
from app.services.scheduler import ensure_started, rehydrate_jobs

# Import all models so SQLAlchemy creates the tables
import app.models.user      # noqa: F401
import app.models.website   # noqa: F401
import app.models.scan      # noqa: F401
import app.models.training  # noqa: F401
import app.models.schedule  # noqa: F401
import app.models.team      # noqa: F401

# Create all tables on startup
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.APP_NAME,
    description=settings.APP_DESCRIPTION,
    version=settings.APP_VERSION,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_origin_regex=settings.CORS_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(auth.router, prefix="/api")
app.include_router(scanner.router, prefix="/api")
app.include_router(training.router, prefix="/api")
app.include_router(dev_assistant.router, prefix="/api")
app.include_router(websites.router, prefix="/api")
app.include_router(team.router, prefix="/api")


@app.on_event("startup")
def _start_scheduler():
    ensure_started()
    rehydrate_jobs()


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }
