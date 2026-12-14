from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.astronomy import ephemeris_status
from app.config import settings
from app.database import init_db, engine
from app.routes import router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.validate()
    init_db()
    ephemeris_status()
    yield


app = FastAPI(
    title="AstroVerse API",
    description="Astrology studio site: accounts, bookings, and calculations that stay blank when data is unavailable.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)


@app.exception_handler(RequestValidationError)
async def validation_handler(_request: Request, exc: RequestValidationError):
    parts = []
    for error in exc.errors():
        location = " ".join(str(item) for item in error["loc"] if item != "body")
        message = error["msg"].removeprefix("Value error, ")
        parts.append(f"{location}: {message}" if location else message)
    return JSONResponse(status_code=422, content={"detail": "; ".join(parts) or "Check the form and try again."})


@app.get("/")
def home():
    return {
        "message": "Welcome to AstroVerse API",
        "project": "AstroVerse",
        "status": "running",
    }


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "project": "AstroVerse",
        "backend": "FastAPI",
        "database": engine.dialect.name,
        "ephemeris": ephemeris_status(),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

