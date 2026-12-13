"""FastAPI entrypoint for AVISHKAR 2026 AMR Prediction API."""

from contextlib import asynccontextmanager
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.health import router as health_router
from app.routes.predict import router as predict_router
from app.services.ml_service import ml_service


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ml_service.load()
    yield


app = FastAPI(
    title="AVISHKAR 2026 AMR Prediction API",
    description="Clinical research prototype API serving trained MDR and CLSI antibiotic resistance ML models.",
    version="1.0.0",
    lifespan=lifespan,
)

allowed_origins_env = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:3000,http://127.0.0.1:3000,https://avishkar-amr-frontend.onrender.com",
)
allowed_origins = [o.strip() for o in allowed_origins_env.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(predict_router)
