from __future__ import annotations

from pathlib import Path
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw


def _make_synthetic_page_image() -> Image.Image:
    img = Image.new("RGB", (800, 1000), "white")
    draw = ImageDraw.Draw(img)
    # Simulated Title block
    draw.rectangle([80, 60, 720, 115], fill=(25, 25, 40))
    # Simulated Paragraph lines
    for y in range(170, 330, 22):
        draw.rectangle([80, y, 700, y + 10], fill=(40, 40, 40))
    # Simulated Table grid
    draw.rectangle([80, 400, 720, 640], outline=(20, 20, 20), width=3)
    for y in range(448, 640, 48):
        draw.line([80, y, 720, y], fill=(20, 20, 20), width=2)
    for x in range(240, 720, 160):
        draw.line([x, 400, x, 640], fill=(20, 20, 20), width=2)
    return img


def test_custom_cnn_engine_crops_proposals_and_gradcam():
    from backend.app.config import Settings, UI_CATEGORIES
    from backend.app.custom_cnn_model import CustomCNNEngine

    settings = Settings()
    engine = CustomCNNEngine(
        weights_path=settings.models_dir / "custom_region_cnn.pt",
        device=settings.get_device(),
    )
    assert engine.is_ready() is True

    page_img = _make_synthetic_page_image()
    boxes = engine.segment_page_proposals(page_img)
    assert len(boxes) >= 2

    crops = [page_img.crop(b) for b in boxes[:3]]
    preds = engine.classify_crops(crops)
    assert len(preds) == len(crops)
    for p in preds:
        assert p["category"] in UI_CATEGORIES
        assert 0.0 < p["confidence"] <= 1.0
        assert abs(sum(p["probabilities"].values()) - 1.0) < 1e-3

    gradcam = engine.explain_crop_gradcam(crops[0])
    assert gradcam["predicted_category"] in UI_CATEGORIES
    assert gradcam["gradcam_data_url"].startswith("data:image/png;base64,")
    assert len(gradcam["gradcam_data_url"]) > 500


def test_api_supports_custom_cnn_upload_mode_and_region_gradcam(tmp_path: Path):
    import pymupdf
    from backend.app.config import Settings
    from backend.app.main import create_app

    settings = Settings(project_root=tmp_path)
    settings.ensure_dirs()
    real_models = Path(__file__).resolve().parents[2] / "models"
    for fname in ("yolov8m-doclaynet.pt", "custom_region_cnn.pt"):
        (settings.models_dir / fname).symlink_to(real_models / fname)

    pdf_path = tmp_path / "mini.pdf"
    doc = pymupdf.open()
    p = doc.new_page(width=595, height=842)
    p.insert_text((60, 80), "Custom CNN End-to-End Integration Test", fontsize=20)
    p.insert_textbox(
        pymupdf.Rect(60, 130, 535, 290),
        "Convolutional blocks classify segmented document regions into semantic categories "
        "and provide Grad-CAM heatmaps directly inside the StudyLens web application.",
        fontsize=12,
    )
    doc.save(pdf_path)
    doc.close()

    app = create_app(settings)
    with TestClient(app) as client:
        health = client.get("/api/health").json()
        assert health["custom_cnn_ready"] is True
        assert "custom_cnn" in health["engines"]
        assert "hybrid" in health["engines"]

        with pdf_path.open("rb") as fh:
            up = client.post(
                "/api/documents/upload?engine=custom_cnn",
                files={"file": ("mini.pdf", fh, "application/pdf")},
            )
        assert up.status_code == 200, up.text
        uploaded = up.json()
        assert uploaded["region_count"] >= 1

        doc_id = uploaded["id"]
        regions = client.get(f"/api/documents/{doc_id}/regions?min_conf=0.10").json()["regions"]
        assert len(regions) >= 1

        reg_id = regions[0]["id"]
        old_crop_url = regions[0]["crop_url"]
        inspect = client.get(f"/api/documents/{doc_id}/regions/{reg_id}/custom-cnn")
        assert inspect.status_code == 200, inspect.text
        payload = inspect.json()
        assert payload["gradcam_data_url"].startswith("data:image/png;base64,")
        assert payload["stored_engine"] == "custom_cnn"
        assert "probabilities" in payload

        # Verify live model switching on an already-indexed document busts cached crop URLs
        assert uploaded["engine_used"] == "custom_cnn"
        switched = client.post(f"/api/documents/{doc_id}/reanalyze?engine=yolov8m")
        assert switched.status_code == 200, switched.text
        switched_doc = switched.json()
        assert switched_doc["id"] == doc_id
        assert switched_doc["engine_used"] == "yolov8m"
        assert switched_doc["region_count"] >= 1
        new_regions = client.get(f"/api/documents/{doc_id}/regions?min_conf=0.10").json()["regions"]
        assert new_regions[0]["crop_url"] != old_crop_url
        assert "yolov8m" in new_regions[0]["crop_url"]
