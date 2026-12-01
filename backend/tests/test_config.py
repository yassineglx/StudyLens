from pathlib import Path
import pytest


def test_doclaynet_taxonomy_mapping():
    from backend.app.config import CATEGORY_COLORS, DOCLAYNET_CLASSES, RAW_TO_CATEGORY

    expected_raw = {
        "Caption",
        "Footnote",
        "Formula",
        "List-item",
        "Page-footer",
        "Page-header",
        "Picture",
        "Section-header",
        "Table",
        "Text",
        "Title",
    }
    assert set(DOCLAYNET_CLASSES) == expected_raw
    assert set(RAW_TO_CATEGORY.keys()) == expected_raw

    expected_categories = {
        "Title",
        "Paragraph",
        "Table",
        "Figure",
        "List",
        "Formula",
        "Caption",
    }
    assert set(RAW_TO_CATEGORY.values()) == expected_categories
    assert RAW_TO_CATEGORY["Title"] == "Title"
    assert RAW_TO_CATEGORY["Section-header"] == "Title"
    assert RAW_TO_CATEGORY["Text"] == "Paragraph"
    assert RAW_TO_CATEGORY["Table"] == "Table"
    assert RAW_TO_CATEGORY["Picture"] == "Figure"
    assert RAW_TO_CATEGORY["List-item"] == "List"
    assert RAW_TO_CATEGORY["Formula"] == "Formula"
    assert RAW_TO_CATEGORY["Caption"] == "Caption"

    for cat in expected_categories:
        assert cat in CATEGORY_COLORS
        assert CATEGORY_COLORS[cat].startswith("#")


def test_settings_and_device_resolution(tmp_path: Path, monkeypatch):
    from backend.app.config import Settings

    monkeypatch.setenv("STUDYLENS_RENDER_DPI", "180")
    monkeypatch.setenv("STUDYLENS_DEFAULT_ENGINE", "hybrid")
    monkeypatch.setenv("STUDYLENS_MIN_STORE_CONF", "0.25")
    monkeypatch.setenv("STUDYLENS_DEFAULT_UI_CONF", "0.40")

    settings = Settings(project_root=tmp_path)
    assert settings.render_dpi == 180
    assert settings.default_engine == "hybrid"
    assert settings.min_store_conf == pytest.approx(0.25)
    assert settings.default_ui_conf == pytest.approx(0.40)
    assert settings.get_device() in {"cuda", "cpu"}
    assert settings.db_path == tmp_path / "data" / "studylens.db"


def test_ensure_yolo_weights_downloads_valid_checkpoint():
    from backend.app.config import Settings
    from ml.download_weights import ensure_yolo_weights

    settings = Settings()
    weights_path = ensure_yolo_weights(settings.models_dir)
    assert weights_path.exists()
    assert weights_path.name == "yolov8m-doclaynet.pt"
    assert weights_path.stat().st_size > 10_000_000
