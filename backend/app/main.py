from __future__ import annotations

from contextlib import asynccontextmanager
import logging
import os
import time
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.app.config import CATEGORY_COLORS, UI_CATEGORIES, Settings
from backend.app.database import IndexDatabase
from backend.app.routes.documents import router as documents_router
from backend.app.routes.regions import router as regions_router
from backend.app.vision_engine import VisionEngine

logging.basicConfig(
    level=getattr(logging, os.getenv("STUDYLENS_LOG_LEVEL", "INFO").upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("studylens")


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or Settings()
    cfg.ensure_dirs()

    db = IndexDatabase(cfg.db_path)
    db.init_schema()
    vision_engine = VisionEngine(cfg)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        logger.info(
            "StudyLens API ready on device=%s (custom_cnn_ready=%s)",
            vision_engine.device,
            vision_engine.custom_cnn.is_ready(),
        )
        yield

    app = FastAPI(
        title="StudyLens — Visual PDF Understanding & Indexing API",
        version="1.1.0",
        lifespan=lifespan,
    )
    app.state.settings = cfg
    app.state.db = db
    app.state.vision_engine = vision_engine

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def timing_header_middleware(request: Request, call_next):
        t0 = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.2f}"
        return response

    @app.get("/api/health")
    def health() -> dict:
        custom_ready = vision_engine.custom_cnn.is_ready()
        engines = ["yolov8m"]
        if custom_ready:
            engines.extend(["custom_cnn", "hybrid"])
        return {
            "status": "ok",
            "device": vision_engine.device,
            "model": cfg.yolo_weights_filename,
            "default_engine": cfg.default_engine,
            "default_ui_conf": cfg.default_ui_conf,
            "custom_cnn_model": "custom_region_cnn.pt",
            "custom_cnn_ready": custom_ready,
            "engines": engines,
            "categories": list(UI_CATEGORIES),
            "category_colors": CATEGORY_COLORS,
        }

    app.include_router(documents_router)
    app.include_router(regions_router)
    app.mount("/static/pages", StaticFiles(directory=str(cfg.pages_dir)), name="static-pages")
    app.mount("/static/crops", StaticFiles(directory=str(cfg.crops_dir)), name="static-crops")

    frontend_dist = cfg.project_root / "frontend" / "dist"
    if frontend_dist.exists():
        app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="spa")

    return app


app = create_app()
