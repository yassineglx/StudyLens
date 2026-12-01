from __future__ import annotations

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ASSETS_DIR = PROJECT_ROOT / "presentation" / "assets"


def test_live_browser_e2e_and_ui_screenshots(tmp_path: Path):
    from ml.capture_ui_screenshots import run_e2e_verification_and_screenshots

    # Run Playwright E2E against an isolated temporary workspace so pytest never mutates tracked assets
    (tmp_path / "models").mkdir(parents=True, exist_ok=True)
    for fname in ("yolov8m-doclaynet.pt", "custom_region_cnn.pt"):
        (tmp_path / "models" / fname).symlink_to(PROJECT_ROOT / "models" / fname)
    (tmp_path / "sample_pdfs").symlink_to(PROJECT_ROOT / "sample_pdfs")
    (tmp_path / "frontend").mkdir(parents=True, exist_ok=True)
    (tmp_path / "frontend" / "dist").symlink_to(PROJECT_ROOT / "frontend" / "dist")

    summary = run_e2e_verification_and_screenshots(
        project_root=tmp_path, save_screenshots=False
    )
    assert summary["console_errors"] == []
    assert summary["page_errors"] == []
    assert summary["svg_box_count"] >= 3
    assert summary["jumped_page_verified"] is True
    assert summary["custom_cnn_gradcam_verified"] is True

    for name in (
        "ui_overview.png",
        "ui_tables_figures.png",
        "ui_search_jump.png",
        "ui_custom_cnn_gradcam.png",
    ):
        shot = ASSETS_DIR / name
        assert shot.exists(), f"Missing screenshot: {shot}"
        assert shot.stat().st_size > 50_000, f"Screenshot too small: {shot}"
