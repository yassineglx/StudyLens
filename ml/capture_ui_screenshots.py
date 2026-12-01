from __future__ import annotations

import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright

from backend.app.config import Settings


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _wait_for_health(base_url: str, timeout_s: float = 30.0) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{base_url}/api/health", timeout=2.0) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.3)
    raise RuntimeError(f"StudyLens server did not become ready at {base_url}")


def run_e2e_verification_and_screenshots(
    project_root: Path | None = None,
    save_screenshots: bool = True,
) -> dict:
    settings = Settings(project_root=project_root) if project_root else Settings()
    assets_dir = Settings().project_root / "presentation" / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    port = _find_free_port()
    base_url = f"http://127.0.0.1:{port}"

    env = dict(os.environ)
    env["STUDYLENS_PROJECT_ROOT"] = str(settings.project_root)
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "backend.app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=str(Settings().project_root),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    console_errors: list[str] = []
    page_errors: list[str] = []

    try:
        _wait_for_health(base_url)

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                viewport={"width": 1760, "height": 980},
                device_scale_factor=1.5,
            )
            page = context.new_page()
            page.on(
                "console",
                lambda msg: console_errors.append(msg.text)
                if msg.type == "error"
                else None,
            )
            page.on("pageerror", lambda err: page_errors.append(str(err)))

            page.goto(base_url, wait_until="networkidle", timeout=60_000)

            # Select DocLayNet_Benchmark_Overview.pdf explicitly so Page 1 shows multi-column layout + chart
            doc_select = page.get_by_role("combobox", name="Select indexed PDF document")
            doc_select.wait_for(timeout=45_000)
            options = doc_select.locator("option").all_inner_texts()
            target_idx = next(
                (i for i, txt in enumerate(options) if "Layout Analysis" in txt),
                0,
            )
            val = doc_select.locator("option").nth(target_idx).get_attribute("value")
            if val:
                doc_select.select_option(val)
                page.wait_for_load_state("networkidle")

            page.locator("[data-testid='cnn-svg-overlay'] g").first.wait_for(timeout=20_000)
            page.wait_for_timeout(500)
            svg_box_count = page.locator("[data-testid='cnn-svg-overlay'] g").count()

            # 1. Full Workspace Overview Screenshot
            if save_screenshots:
                page.screenshot(path=str(assets_dir / "ui_overview.png"))

            # 2. Filter by Table & Jump to Page 2
            page.get_by_role("button", name="Filter Table").click()
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(400)
            jump_btn = page.get_by_role("button", name="Jump to Page 2").first
            jump_btn.click()
            page.get_by_text("Page 2 / 3").wait_for(timeout=10_000)
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(500)
            jumped_page_verified = page.get_by_text("Page 2 / 3").is_visible()
            if save_screenshots:
                page.screenshot(path=str(assets_dir / "ui_tables_figures.png"))

            # 3. Search across all regions with FTS5 keyword & jump
            page.get_by_role("button", name="Filter All").click()
            search_box = page.get_by_role("textbox", name="Search indexed document regions")
            search_box.fill("Optimization Objective")
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(500)
            if save_screenshots:
                page.screenshot(path=str(assets_dir / "ui_search_jump.png"))
            search_box.fill("")
            page.wait_for_load_state("networkidle")

            # 4. Open Live Custom 4-Block CNN Grad-CAM Inspector Modal
            cnn_btn = page.locator("button[title*='Custom 4-Block CNN']").first
            cnn_btn.click()
            page.get_by_alt_text("Custom CNN Grad-CAM heatmap").wait_for(timeout=15_000)
            page.wait_for_timeout(350)
            custom_cnn_gradcam_verified = page.get_by_alt_text(
                "Custom CNN Grad-CAM heatmap"
            ).is_visible()
            if save_screenshots:
                page.screenshot(path=str(assets_dir / "ui_custom_cnn_gradcam.png"))
            page.get_by_role("button", name="Close Custom CNN Inspector").click()

            # 5. Exercise live Model Switcher (YOLOv8m -> Custom 4-Block CNN -> YOLOv8m)
            engine_select = page.get_by_role("combobox", name="Select CNN Vision Engine")
            engine_select.select_option("custom_cnn")
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(400)
            engine_select.select_option("yolov8m")
            page.wait_for_load_state("networkidle")

            browser.close()

        return {
            "console_errors": console_errors,
            "page_errors": page_errors,
            "svg_box_count": svg_box_count,
            "jumped_page_verified": jumped_page_verified,
            "custom_cnn_gradcam_verified": custom_cnn_gradcam_verified,
        }
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    res = run_e2e_verification_and_screenshots()
    print("[e2e_screenshots]", res)
