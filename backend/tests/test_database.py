from pathlib import Path
import pytest


def _sample_bundle(doc_id: str = "doc-001") -> tuple[dict, list[dict], list[dict]]:
    doc_meta = {
        "id": doc_id,
        "filename": "paper.pdf",
        "title": "Deep CNN Layout Analysis",
        "page_count": 2,
        "processing_ms": 84.5,
        "ms_per_page": 42.25,
        "device": "cuda",
        "created_at": "2026-12-01T00:00:00Z",
    }
    pages = [
        {
            "doc_id": doc_id,
            "page_number": 1,
            "width": 1240,
            "height": 1754,
            "image_rel_path": f"pages/{doc_id}/page_1.png",
        },
        {
            "doc_id": doc_id,
            "page_number": 2,
            "width": 1240,
            "height": 1754,
            "image_rel_path": f"pages/{doc_id}/page_2.png",
        },
    ]
    regions = [
        {
            "id": f"{doc_id}-p1-r0",
            "doc_id": doc_id,
            "page_number": 1,
            "reading_order": 0,
            "label_raw": "Title",
            "category": "Title",
            "confidence": 0.94,
            "bbox_px": [100, 80, 1100, 190],
            "bbox_norm": [100 / 1240, 80 / 1754, 1100 / 1240, 190 / 1754],
            "text_content": "Convolutional Neural Networks for Document Understanding",
            "crop_rel_path": f"crops/{doc_id}/p1_r0.png",
            "ocr_used": False,
        },
        {
            "id": f"{doc_id}-p1-r1",
            "doc_id": doc_id,
            "page_number": 1,
            "reading_order": 1,
            "label_raw": "Text",
            "category": "Paragraph",
            "confidence": 0.88,
            "bbox_px": [100, 220, 600, 520],
            "bbox_norm": [100 / 1240, 220 / 1754, 600 / 1240, 520 / 1754],
            "text_content": "CNN-LSTM and ResNet architectures achieve 82.4% mAP@50 in C++ & Python.",
            "crop_rel_path": f"crops/{doc_id}/p1_r1.png",
            "ocr_used": False,
        },
        {
            "id": f"{doc_id}-p2-r0",
            "doc_id": doc_id,
            "page_number": 2,
            "reading_order": 0,
            "label_raw": "Section-header",
            "category": "Title",
            "confidence": 0.79,
            "bbox_px": [100, 90, 550, 140],
            "bbox_norm": [100 / 1240, 90 / 1754, 550 / 1240, 140 / 1754],
            "text_content": "3. Quantitative Benchmark Results",
            "crop_rel_path": f"crops/{doc_id}/p2_r0.png",
            "ocr_used": False,
        },
        {
            "id": f"{doc_id}-p2-r1",
            "doc_id": doc_id,
            "page_number": 2,
            "reading_order": 1,
            "label_raw": "Table",
            "category": "Table",
            "confidence": 0.91,
            "bbox_px": [120, 180, 1120, 680],
            "bbox_norm": [120 / 1240, 180 / 1754, 1120 / 1240, 680 / 1754],
            "text_content": "Model Precision Recall F1 YOLOv8m 0.86 0.83 100% reproducible",
            "crop_rel_path": f"crops/{doc_id}/p2_r1.png",
            "ocr_used": True,
        },
        {
            "id": f"{doc_id}-p2-r2",
            "doc_id": doc_id,
            "page_number": 2,
            "reading_order": 2,
            "label_raw": "Picture",
            "category": "Figure",
            "confidence": 0.24,
            "bbox_px": [120, 720, 900, 1200],
            "bbox_norm": [120 / 1240, 720 / 1754, 900 / 1240, 1200 / 1754],
            "text_content": "",
            "crop_rel_path": f"crops/{doc_id}/p2_r2.png",
            "ocr_used": False,
        },
    ]
    return doc_meta, pages, regions


def test_insert_get_document_outline_and_page(tmp_path: Path):
    from backend.app.database import IndexDatabase

    db = IndexDatabase(tmp_path / "studylens.db")
    db.init_schema()

    doc_meta, pages, regions = _sample_bundle()
    inserted_id = db.insert_document_bundle(doc_meta, pages, regions)
    assert inserted_id == "doc-001"

    docs = db.list_documents()
    assert len(docs) == 1
    assert docs[0]["region_count"] == 5
    assert docs[0]["category_counts"]["Table"] == 1
    assert docs[0]["category_counts"]["Title"] == 2

    detail = db.get_document("doc-001")
    assert detail is not None
    assert len(detail["outline"]) == 2
    assert detail["outline"][0]["text"].startswith("Convolutional Neural Networks")
    assert detail["outline"][1]["page_number"] == 2

    page2_high = db.get_page("doc-001", 2, min_conf=0.35)
    assert page2_high is not None
    assert len(page2_high["regions"]) == 2  # Figure (0.24) filtered out

    page2_low = db.get_page("doc-001", 2, min_conf=0.20)
    assert len(page2_low["regions"]) == 3


@pytest.mark.parametrize(
    "tricky_query,expected_id",
    [
        ("CNN-LSTM", "doc-001-p1-r1"),
        ("mAP@50", "doc-001-p1-r1"),
        ("C++", "doc-001-p1-r1"),
        ("100%", "doc-001-p2-r1"),
        ('Model "YOLOv8m', "doc-001-p2-r1"),
    ],
)
def test_fts5_special_characters_and_category_filtering(
    tmp_path: Path, tricky_query: str, expected_id: str
):
    from backend.app.database import IndexDatabase

    db = IndexDatabase(tmp_path / "studylens.db")
    db.init_schema()
    db.insert_document_bundle(*_sample_bundle())

    hits = db.search_regions(doc_id="doc-001", query=tricky_query, min_conf=0.20)
    hit_ids = [r["id"] for r in hits]
    assert expected_id in hit_ids

    tables_only = db.search_regions(doc_id="doc-001", category="Table", min_conf=0.35)
    assert [r["id"] for r in tables_only] == ["doc-001-p2-r1"]


def test_delete_document_cleans_fts_and_tables(tmp_path: Path):
    from backend.app.database import IndexDatabase

    db = IndexDatabase(tmp_path / "studylens.db")
    db.init_schema()
    db.insert_document_bundle(*_sample_bundle())

    reg = db.get_region("doc-001", "doc-001-p2-r1")
    assert reg is not None
    assert reg["category"] == "Table"
    assert reg["doc_engine_used"] == "yolov8m"
    assert db.get_region("doc-001", "missing-id") is None

    assert db.delete_document("doc-001") is True
    assert db.get_document("doc-001") is None
    assert db.search_regions(query="YOLOv8m", min_conf=0.20) == []
    assert db.delete_document("doc-001") is False


def test_atomic_replace_document_bundle_rolls_back_on_error(tmp_path: Path):
    import sqlite3
    from backend.app.database import IndexDatabase

    db = IndexDatabase(tmp_path / "studylens.db")
    db.init_schema()
    doc_meta, pages, regions = _sample_bundle()
    db.insert_document_bundle(doc_meta, pages, regions)

    # Attempt atomic replacement with invalid region (missing required 'id' -> raises KeyError/sqlite3.Error)
    bad_regions = [{"doc_id": "doc-001"}]
    with pytest.raises((KeyError, sqlite3.Error)):
        db.insert_document_bundle(doc_meta, pages, bad_regions, replace=True)

    # Original document and regions must remain intact after rollback
    kept = db.get_document("doc-001", min_conf=0.0)
    assert kept is not None
    assert kept["region_count"] == 5
