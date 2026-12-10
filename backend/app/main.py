import time
import uuid
import os
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.chemistry import router as chemistry_router
from app.api.v1.predictions import router as predictions_router
from app.api.v1.phase5 import router as phase5_router
from app.api.v1.phase6 import router as phase6_router
from app.api.v1.phase7 import router as phase7_router


app = FastAPI(title="AMR Sentinel AI API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173",
        ).split(",")
        if origin.strip()
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("x-request-id", str(uuid.uuid4()))
    started = time.perf_counter()
    response = await call_next(request)
    response.headers["x-request-id"] = request_id
    response.headers["x-response-time-ms"] = str(round((time.perf_counter() - started) * 1000, 2))
    return response


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    detail = exc.detail if isinstance(exc.detail, dict) else {"message": exc.detail}
    return JSONResponse(
        status_code=exc.status_code,
        content={"request_id": request.headers.get("x-request-id", ""), "error": detail},
    )


app.include_router(chemistry_router, prefix="/api/v1")
app.include_router(predictions_router, prefix="/api/v1")
app.include_router(phase5_router, prefix="/api/v1")
app.include_router(phase6_router, prefix="/api/v1")
app.include_router(phase7_router, prefix="/api/v1")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "amr-sentinel-api", "version": "0.1.0"}
