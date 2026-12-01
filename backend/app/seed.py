from __future__ import annotations

import hashlib
import threading
from backend.app.config import Settings
from backend.app.database import IndexDatabase
from backend.app.vision_engine import VisionEngine
from ml.build_sample_pdfs import ensure_sample_pdfs

_SEED_LOCK = threading.Lock()


def seed_sample_documents(
    settings: Settings,
    db: IndexDatabase,
    engine: VisionEngine,
) -> list[str]:
    with _SEED_LOCK:
        sample_files = ensure_sample_pdfs(settings.sample_pdfs_dir)
        existing_filenames = {d["filename"] for d in db.list_documents(min_conf=0.0)}

        newly_seeded: list[str] = []
        for pdf_path in sample_files:
            if pdf_path.name in existing_filenames:
                continue
            stable_id = "sample-" + hashlib.sha1(pdf_path.name.encode("utf-8")).hexdigest()[:8]
            if db.get_document(stable_id) is not None:
                continue
            detail = engine.process_pdf(
                pdf_path=pdf_path,
                original_filename=pdf_path.name,
                db=db,
                doc_id=stable_id,
            )
            newly_seeded.append(detail["id"])
        return newly_seeded
