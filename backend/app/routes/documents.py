from __future__ import annotations

from pathlib import Path
import shutil
import uuid
from fastapi import APIRouter, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import PlainTextResponse
import pymupdf

from backend.app.schemas import (
    DocumentDetailOut,
    DocumentSummaryOut,
    PageDetailOut,
)
from backend.app.seed import seed_sample_documents

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.post("/seed-samples", response_model=list[DocumentSummaryOut])
def seed_samples(request: Request) -> list[dict]:
    settings = request.app.state.settings
    db = request.app.state.db
    engine = request.app.state.vision_engine
    seed_sample_documents(settings=settings, db=db, engine=engine)
    return db.list_documents(min_conf=settings.default_ui_conf)


@router.get("", response_model=list[DocumentSummaryOut])
def list_documents(
    request: Request,
    min_conf: float = Query(default=0.35, ge=0.0, le=1.0),
) -> list[dict]:
    db = request.app.state.db
    return db.list_documents(min_conf=min_conf)


@router.post("/upload", response_model=DocumentDetailOut)
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    engine: str | None = Query(default=None, pattern="^(yolov8m|custom_cnn|hybrid)$"),
) -> dict:
    settings = request.app.state.settings
    selected_engine = engine or settings.default_engine

    raw = await file.read(settings.max_upload_bytes + 1)
    if len(raw) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"PDF upload exceeds the maximum allowed size ({settings.max_upload_bytes // (1024 * 1024)} MB).",
        )
    if len(raw) < 8 or not raw.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty or is not a valid PDF document.",
        )

    try:
        probe = pymupdf.open(stream=raw, filetype="pdf")
        if probe.needs_pass or probe.page_count < 1:
            probe.close()
            raise HTTPException(
                status_code=400,
                detail="Encrypted or zero-page PDF documents are not supported.",
            )
        probe.close()
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Could not parse PDF document: {exc}",
        ) from exc

    db = request.app.state.db
    vision_engine = request.app.state.vision_engine

    doc_id = uuid.uuid4().hex[:12]
    safe_name = Path(file.filename or "uploaded.pdf").name or "uploaded.pdf"
    saved_pdf = settings.uploads_dir / f"{doc_id}.pdf"
    saved_pdf.write_bytes(raw)

    try:
        return vision_engine.process_pdf(
            pdf_path=saved_pdf,
            original_filename=safe_name,
            db=db,
            doc_id=doc_id,
            engine_mode=selected_engine,
        )
    except Exception as exc:
        saved_pdf.unlink(missing_ok=True)
        shutil.rmtree(settings.pages_dir / doc_id, ignore_errors=True)
        shutil.rmtree(settings.crops_dir / doc_id, ignore_errors=True)
        db.delete_document(doc_id)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to index PDF document: {exc}",
        ) from exc


@router.post("/{doc_id}/reanalyze", response_model=DocumentDetailOut)
def reanalyze_document_with_engine(
    doc_id: str,
    request: Request,
    engine: str = Query(default="yolov8m", pattern="^(yolov8m|custom_cnn|hybrid)$"),
) -> dict:
    settings = request.app.state.settings
    db = request.app.state.db
    vision_engine = request.app.state.vision_engine

    source = db.get_document_source_info(doc_id)
    if source is None:
        raise HTTPException(status_code=404, detail="Document not found.")

    filename, stored_path = source
    candidates = [
        Path(stored_path) if stored_path else None,
        settings.uploads_dir / f"{doc_id}.pdf",
        settings.sample_pdfs_dir / filename,
    ]
    pdf_file = next((p for p in candidates if p is not None and p.exists()), None)
    if pdf_file is None:
        raise HTTPException(status_code=404, detail="Original PDF source file not found.")

    return vision_engine.process_pdf(
        pdf_path=pdf_file,
        original_filename=filename,
        db=db,
        doc_id=doc_id,
        engine_mode=engine,
    )


@router.get("/{doc_id}", response_model=DocumentDetailOut)
def get_document(
    doc_id: str,
    request: Request,
    min_conf: float = Query(default=0.35, ge=0.0, le=1.0),
) -> dict:
    doc = request.app.state.db.get_document(doc_id, min_conf=min_conf)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    return doc


@router.get("/{doc_id}/pages/{page_num}", response_model=PageDetailOut)
def get_document_page(
    doc_id: str,
    page_num: int,
    request: Request,
    min_conf: float = Query(default=0.20, ge=0.0, le=1.0),
) -> dict:
    page = request.app.state.db.get_page(doc_id, page_num, min_conf=min_conf)
    if page is None:
        raise HTTPException(status_code=404, detail="Page not found.")
    return page


@router.get("/{doc_id}/export")
def export_document_index(
    doc_id: str,
    request: Request,
    format: str = Query(default="json", pattern="^(json|markdown)$"),
    min_conf: float = Query(default=0.35, ge=0.0, le=1.0),
):
    db = request.app.state.db
    doc = db.get_document(doc_id, min_conf=min_conf)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    regions = db.search_regions(doc_id=doc_id, min_conf=min_conf, limit=5000)

    if format == "json":
        return {"document": doc, "regions": regions}

    md_lines = [
        f"# Visual Index — {doc['title']}",
        "",
        f"- **File:** `{doc['filename']}`",
        f"- **Pages:** {doc['page_count']}",
        f"- **Indexed Regions (>= {min_conf:.2f}):** {len(regions)}",
        f"- **Inference Speed:** {doc['ms_per_page']:.1f} ms/page ({doc['device']})",
        "",
        "## Indexed Regions",
        "",
    ]
    for r in regions:
        snippet = r["text_content"].strip() or "_[Visual / Non-textual region]_"
        md_lines.append(
            f"### Page {r['page_number']} · {r['category']} (`{r['label_raw']}`, conf {r['confidence']:.2f})"
        )
        md_lines.append(snippet)
        md_lines.append("")

    return PlainTextResponse("\n".join(md_lines), media_type="text/markdown")


@router.delete("/{doc_id}")
def delete_document(doc_id: str, request: Request) -> dict:
    settings = request.app.state.settings
    deleted = request.app.state.db.delete_document(doc_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found.")
    shutil.rmtree(settings.pages_dir / doc_id, ignore_errors=True)
    shutil.rmtree(settings.crops_dir / doc_id, ignore_errors=True)
    (settings.uploads_dir / f"{doc_id}.pdf").unlink(missing_ok=True)
    for f in settings.uploads_dir.glob(f"{doc_id}_*"):
        f.unlink(missing_ok=True)
    return {"deleted": True, "id": doc_id}
