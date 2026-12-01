from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request

from backend.app.schemas import RegionSearchResponse

router = APIRouter(prefix="/api", tags=["regions"])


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
