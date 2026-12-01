from __future__ import annotations

import io
from pathlib import Path
import pymupdf as fitz
import pytest
from fastapi.testclient import TestClient


def _build_two_page_test_pdf(pdf_path: Path) -> Path:
    doc = fitz.open()

    # Page 1: Large Title, two paragraphs, and a vector diagram figure
    p1 = doc.new_page(width=595, height=842)
    p1.insert_text(
        (55, 75),
        "Deep Convolutional Document Layout Indexing",
        fontsize=21,
        fontname="helv",
    )
    p1.insert_textbox(
        fitz.Rect(55, 120, 540, 250),
        (
            "Visual document understanding treats every rendered PDF page as a structured image. "
            "Convolutional Neural Networks extract spatial features across multiple scales to "
            "localize titles, paragraphs, tables, formulas, and scientific figures accurately. "
            "This enables direct content-type filtering and instant page navigation."
        ),
        fontsize=11,
        fontname="helv",
    )
    # Draw a clear colored chart/diagram box (Figure)
    fig_rect = fitz.Rect(90, 290, 505, 540)
    p1.draw_rect(fig_rect, color=(0.15, 0.25, 0.55), fill=(0.93, 0.96, 1.0), width=2)
    for idx, bar_h in enumerate([80, 140, 110, 175, 130]):
        bx = 135 + idx * 68
        p1.draw_rect(
            fitz.Rect(bx, 500 - bar_h, bx + 42, 500),
            color=(0.1, 0.3, 0.7),
            fill=(0.25, 0.50, 0.88),
        )
    p1.insert_text((185, 562), "Figure 1: Multi-scale CNN benchmark mAP across classes.", fontsize=10)

    # Page 2: Section header + clear grid Table
    p2 = doc.new_page(width=595, height=842)
    p2.insert_text((55, 70), "2. Quantitative Evaluation Table", fontsize=17, fontname="helv")

    rows = [
        ["Model Architecture", "Backbone", "Params", "mAP@50", "Latency"],
        ["Custom 4-Block CNN", "ConvNet-4", "0.42M", "0.74", "8.2 ms"],
        ["YOLOv8s Local FT", "CSPDarknet-s", "11.1M", "0.68", "14.5 ms"],
        ["YOLOv8m DocLayNet", "CSPDarknet-m", "25.9M", "0.85", "22.1 ms"],
        ["Faster R-CNN FPN", "ResNet-50", "41.5M", "0.81", "68.4 ms"],
    ]
    top_y, left_x, row_h = 115, 55, 32
    col_ws = [145, 110, 75, 75, 80]
    for r_idx, row in enumerate(rows):
        y0 = top_y + r_idx * row_h
        x_cur = left_x
        for c_idx, cell in enumerate(row):
            w = col_ws[c_idx]
            rect = fitz.Rect(x_cur, y0, x_cur + w, y0 + row_h)
            fill = (0.88, 0.92, 0.98) if r_idx == 0 else None
            p2.draw_rect(rect, color=(0.2, 0.2, 0.2), fill=fill, width=1)
            p2.insert_text((x_cur + 6, y0 + 20), cell, fontsize=10, fontname="helv")
            x_cur += w

    doc.save(pdf_path)
    doc.close()
    return pdf_path


def _build_scanned_image_only_pdf(pdf_path: Path) -> Path:
    src = fitz.open()
    p = src.new_page(width=595, height=842)
    p.insert_text((60, 90), "Scanned Optical Character Title", fontsize=24, fontname="helv")
    p.insert_textbox(
        fitz.Rect(60, 140, 535, 320),
        (
            "This rasterized document page contains zero embedded PDF text primitives. "
            "StudyLens uses Tesseract OCR fallback to index visual paragraphs reliably."
        ),
        fontsize=13,
        fontname="helv",
    )
    pix = p.get_pixmap(dpi=150)
    png_bytes = pix.tobytes("png")
    src.close()

    scanned = fitz.open()
    sp = scanned.new_page(width=595, height=842)
    sp.insert_image(fitz.Rect(0, 0, 595, 842), stream=png_bytes)
    scanned.save(pdf_path)
    scanned.close()
    return pdf_path


def test_clamp_bbox_and_two_column_reading_order():
    from backend.app.vision_engine import VisionEngine

    assert VisionEngine.clamp_bbox((-12.4, -5.0, 1300.8, 1800.2), 1240, 1754) == (0, 0, 1240, 1754)
    x1, y1, x2, y2 = VisionEngine.clamp_bbox((500.0, 500.0, 500.1, 500.1), 1240, 1754)
    assert x2 > x1 and y2 > y1

    raw_regions = [
        {"id": "right1", "bbox_px": [660, 260, 1160, 500]},
        {"id": "left2", "bbox_px": [80, 540, 580, 780]},
        {"id": "title", "bbox_px": [80, 70, 1160, 170]},
        {"id": "centered_formula", "bbox_px": [430, 810, 810, 870]},  # width=380 (<0.55*1240), spans center
        {"id": "right2", "bbox_px": [660, 550, 1160, 790]},
        {"id": "left1", "bbox_px": [80, 250, 580, 490]},
    ]
    ordered = VisionEngine.sort_regions_reading_order(raw_regions, page_width=1240)
    assert [r["id"] for r in ordered] == [
        "title",
        "left1",
        "left2",
        "right1",
        "right2",
        "centered_formula",
    ]
    assert [r["reading_order"] for r in ordered] == [0, 1, 2, 3, 4, 5]


def test_invalid_and_empty_uploads_return_400(tmp_path: Path):
    from backend.app.config import Settings
    from backend.app.main import create_app

    settings = Settings(
        project_root=tmp_path,
        yolo_weights_filename="yolov8m-doclaynet.pt",
    )
    # Symlink shared models dir so we reuse downloaded weights
    settings.models_dir.mkdir(parents=True, exist_ok=True)
    real_weights = Path(__file__).resolve().parents[2] / "models" / "yolov8m-doclaynet.pt"
    (settings.models_dir / "yolov8m-doclaynet.pt").symlink_to(real_weights)

    app = create_app(settings)
    with TestClient(app) as client:
        r_empty = client.post(
            "/api/documents/upload",
            files={"file": ("empty.pdf", io.BytesIO(b""), "application/pdf")},
        )
        assert r_empty.status_code == 400

        r_bad = client.post(
            "/api/documents/upload",
            files={"file": ("fake.pdf", io.BytesIO(b"hello world not a pdf"), "application/pdf")},
        )
        assert r_bad.status_code == 400
        assert client.get("/api/documents").json() == []


def test_end_to_end_upload_search_ocr_and_export(tmp_path: Path):
    from backend.app.config import Settings
    from backend.app.main import create_app

    settings = Settings(project_root=tmp_path)
    settings.models_dir.mkdir(parents=True, exist_ok=True)
    real_weights = Path(__file__).resolve().parents[2] / "models" / "yolov8m-doclaynet.pt"
    (settings.models_dir / "yolov8m-doclaynet.pt").symlink_to(real_weights)

    pdf_file = _build_two_page_test_pdf(tmp_path / "sample.pdf")
    scanned_file = _build_scanned_image_only_pdf(tmp_path / "scanned.pdf")

    app = create_app(settings)
    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        with pdf_file.open("rb") as fh:
            up = client.post(
                "/api/documents/upload",
                files={"file": ("sample.pdf", fh, "application/pdf")},
            )
        assert up.status_code == 200, up.text
        doc = up.json()
        doc_id = doc["id"]
        assert doc["page_count"] == 2
        assert doc["region_count"] >= 4

        page1 = client.get(f"/api/documents/{doc_id}/pages/1?min_conf=0.20")
        assert page1.status_code == 200
        assert len(page1.json()["regions"]) >= 2

        # Verify static page & crop serving
        img_resp = client.get(page1.json()["image_url"])
        assert img_resp.status_code == 200
        crop_resp = client.get(page1.json()["regions"][0]["crop_url"])
        assert crop_resp.status_code == 200

        # Search regions by keyword
        search = client.get(f"/api/documents/{doc_id}/regions", params={"q": "YOLOv8m", "min_conf": 0.20})
        assert search.status_code == 200
        assert search.json()["total"] >= 1

        # Export JSON and Markdown
        exp_json = client.get(f"/api/documents/{doc_id}/export?format=json")
        assert exp_json.status_code == 200
        assert exp_json.json()["document"]["id"] == doc_id

        exp_md = client.get(f"/api/documents/{doc_id}/export?format=markdown")
        assert exp_md.status_code == 200
        assert "Deep Convolutional" in exp_md.text

        # Static mount must NOT expose studylens.db or uploads directory
        assert client.get("/static/studylens.db").status_code == 404
        assert client.get(f"/static/uploads/{doc_id}.pdf").status_code == 404

        # Oversized upload rejected cleanly
        settings.max_upload_bytes = 512
        with pdf_file.open("rb") as fh:
            r_big = client.post(
                "/api/documents/upload",
                files={"file": ("big.pdf", fh, "application/pdf")},
            )
        assert r_big.status_code == 413

        # Delete removes all PDF uploads & disk artifacts cleanly
        del_resp = client.delete(f"/api/documents/{doc_id}")
        assert del_resp.status_code == 200
        assert not (settings.uploads_dir / f"{doc_id}.pdf").exists()
        assert list(settings.uploads_dir.glob(f"{doc_id}*")) == []

        # Upload scanned image-only PDF to verify OCR fallback
        settings.max_upload_bytes = 100 * 1024 * 1024
        with scanned_file.open("rb") as sfh:
            up_scan = client.post(
                "/api/documents/upload",
                files={"file": ("../../etc/passwd_scanned.pdf", sfh, "application/pdf")},
            )
        assert up_scan.status_code == 200
        assert up_scan.json()["filename"] == "passwd_scanned.pdf"

        # Blank page PDF (0 detections) across all 3 engines should never fail
        blank_pdf = tmp_path / "blank.pdf"
        bdoc = fitz.open()
        bdoc.new_page(width=595, height=842)
        bdoc.save(blank_pdf)
        bdoc.close()

        (settings.models_dir / "custom_region_cnn.pt").symlink_to(
            Path(__file__).resolve().parents[2] / "models" / "custom_region_cnn.pt"
        )
        with blank_pdf.open("rb") as bfh:
            r_blank = client.post(
                "/api/documents/upload?engine=yolov8m",
                files={"file": ("blank.pdf", bfh, "application/pdf")},
            )
        assert r_blank.status_code == 200, r_blank.text
        blank_id = r_blank.json()["id"]
        assert r_blank.json()["page_count"] == 1
        for eng in ("custom_cnn", "hybrid", "yolov8m"):
            r_sw = client.post(f"/api/documents/{blank_id}/reanalyze?engine={eng}")
            assert r_sw.status_code == 200, r_sw.text
        scan_id = up_scan.json()["id"]
        ocr_hits = client.get(
            f"/api/documents/{scan_id}/regions",
            params={"q": "Tesseract", "min_conf": 0.20},
        ).json()
        assert ocr_hits["total"] >= 1
        assert any(r["ocr_used"] for r in ocr_hits["regions"])
