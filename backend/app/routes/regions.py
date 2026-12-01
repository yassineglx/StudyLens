from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request
from PIL import Image

from backend.app.schemas import RegionSearchResponse

router = APIRouter(prefix="/api", tags=["regions"])


@router.get("/documents/{doc_id}/regions/{region_id}/custom-cnn")
def inspect_region_with_custom_cnn(
    doc_id: str,
    region_id: str,
    request: Request,
) -> dict:
    db = request.app.state.db
    settings = request.app.state.settings
    vision_engine = request.app.state.vision_engine

    if not vision_engine.custom_cnn.is_ready():
        raise HTTPException(
            status_code=503,
            detail="Custom 4-Block CNN checkpoint is not available.",
        )

    target = db.get_region(doc_id, region_id)
    if target is None:
        raise HTTPException(status_code=404, detail="Region not found.")

    crop_path = settings.data_dir / target["crop_rel_path"]
    if not crop_path.exists():
        raise HTTPException(status_code=404, detail="Region crop image not found.")

    pil_crop = Image.open(crop_path).convert("RGB")
    explanation = vision_engine.custom_cnn.explain_crop_gradcam(pil_crop)
    stored_engine = target.get("doc_engine_used", "yolov8m")
    return {
        "region_id": region_id,
        "doc_id": doc_id,
        "page_number": target["page_number"],
        "stored_engine": stored_engine,
        "stored_category": target["category"],
        "stored_confidence": target["confidence"],
        "yolo_category": target["category"],
        "yolo_confidence": target["confidence"],
        **explanation,
    }


@router.get("/documents/{doc_id}/regions", response_model=RegionSearchResponse)
def search_document_regions(
    doc_id: str,
    request: Request,
    category: str | None = Query(default=None),
    q: str | None = Query(default=None),
    min_conf: float = Query(default=0.35, ge=0.0, le=1.0),
    page: int | None = Query(default=None, ge=1),
    limit: int = Query(default=300, ge=1, le=2000),
) -> dict:
    db = request.app.state.db
    if db.get_document(doc_id) is None:
        raise HTTPException(status_code=404, detail="Document not found.")

    regions = db.search_regions(
        doc_id=doc_id,
        category=category,
        query=q,
        min_conf=min_conf,
        page_number=page,
        limit=limit,
    )
    return {"total": len(regions), "regions": regions}


@router.get("/regions", response_model=RegionSearchResponse)
def search_all_regions(
    request: Request,
    category: str | None = Query(default=None),
    q: str | None = Query(default=None),
    min_conf: float = Query(default=0.35, ge=0.0, le=1.0),
    limit: int = Query(default=300, ge=1, le=2000),
) -> dict:
    regions = request.app.state.db.search_regions(
        doc_id=None,
        category=category,
        query=q,
        min_conf=min_conf,
        limit=limit,
    )
    return {"total": len(regions), "regions": regions}
