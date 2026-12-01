from __future__ import annotations

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.app.config import CATEGORY_COLORS, UI_CATEGORIES, Settings
from backend.app.database import IndexDatabase
from backend.app.routes.documents import router as documents_router
from backend.app.routes.regions import router as regions_router
from backend.app.vision_engine import VisionEngine


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or Settings()
    cfg.ensure_dirs()

    db = IndexDatabase(cfg.db_path)
    db.init_schema()
    vision_engine = VisionEngine(cfg)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield

    app = FastAPI(
        title="StudyLens — Visual PDF Understanding & Indexing API",
        version="1.0.0",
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

    @app.get("/api/health")
    def health() -> dict:
        return {
            "status": "ok",
            "device": vision_engine.device,
            "model": cfg.yolo_weights_filename,
            "categories": list(UI_CATEGORIES),
            "category_colors": CATEGORY_COLORS,
        }

    app.include_router(documents_router)
    app.include_router(regions_router)
    app.mount("/static", StaticFiles(directory=str(cfg.data_dir)), name="static")

    frontend_dist = cfg.project_root / "frontend" / "dist"
    if frontend_dist.exists():
        app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="spa")

    return app


app = create_app()
