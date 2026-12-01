from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from fastapi.testclient import TestClient


def test_seed_sample_documents_idempotent_and_rich(tmp_path: Path):
    from backend.app.config import Settings
    from backend.app.main import create_app
    from backend.app.seed import seed_sample_documents
    from ml.build_sample_pdfs import ensure_sample_pdfs

    settings = Settings(project_root=tmp_path)
    settings.ensure_dirs()
    real_weights = Path(__file__).resolve().parents[2] / "models" / "yolov8m-doclaynet.pt"
    (settings.models_dir / "yolov8m-doclaynet.pt").symlink_to(real_weights)

    generated = ensure_sample_pdfs(settings.sample_pdfs_dir)
    assert len(generated) >= 2
    for pdf in generated:
        assert pdf.exists() and pdf.stat().st_size > 10_000

    app = create_app(settings)
    with TestClient(app) as client:
        resp1 = client.post("/api/documents/seed-samples")
        assert resp1.status_code == 200, resp1.text
        docs1 = client.get("/api/documents?min_conf=0.25").json()
        assert len(docs1) >= 2

        all_cats: set[str] = set()
        for d in docs1:
            all_cats.update(d["category_counts"].keys())
        for required_cat in ("Title", "Paragraph", "Table", "Figure"):
            assert required_cat in all_cats, f"Missing {required_cat} in {all_cats}"

        # Running seed a second time must be idempotent (no duplicates)
        resp2 = client.post("/api/documents/seed-samples")
        assert resp2.status_code == 200
        docs2 = client.get("/api/documents?min_conf=0.25").json()
        assert len(docs2) == len(docs1)

        # Concurrent seed calls (e.g., React StrictMode double mount) must not fail or duplicate
        db_fresh = app.state.db
        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(client.post, "/api/documents/seed-samples")
            f2 = pool.submit(client.post, "/api/documents/seed-samples")
            assert f1.result().status_code == 200
            assert f2.result().status_code == 200
        assert len(db_fresh.list_documents(0.0)) == len(docs1)

        # Direct helper call also stays idempotent
        seeded_ids = seed_sample_documents(
            settings=settings,
            db=app.state.db,
            engine=app.state.vision_engine,
        )
        assert len(seeded_ids) == 0
