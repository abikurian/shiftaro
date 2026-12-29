from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .core.firebase import validate_firebase_environment
from .database import engine
from .routers.admin import router as admin_router
from .routers.auth import router as auth_router
from .routers.employers import router as employers_router
from .routers.jobs import router as jobs_router
from .routers.workers import router as workers_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    validate_firebase_environment()
    yield


app = FastAPI(title="Shiftaro API", lifespan=lifespan)
app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(workers_router)
app.include_router(employers_router)
app.include_router(jobs_router)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    sensitive_keys = {
        "password",
        "authorization",
        "token",
        "access_token",
        "refresh_token",
    }
    sanitized_errors = []
    for error in exc.errors():
        cleaned = dict(error)
        loc = cleaned.get("loc", ())
        input_val = cleaned.get("input")
        if (
            cleaned.get("type") == "json_invalid"
            or any(part in sensitive_keys for part in loc)
            or (isinstance(input_val, dict) and sensitive_keys.intersection(input_val))
        ):
            cleaned["input"] = "[redacted]"
        sanitized_errors.append(cleaned)

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={"detail": jsonable_encoder(sanitized_errors)},
    )


@app.get("/")
def root():
    return {"message": "Welcome to Shiftaro"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/health/database")
def database_health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {"database": "connected"}

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Database connection unavailable"
        )
