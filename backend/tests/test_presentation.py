from __future__ import annotations

import json
from pathlib import Path
from pptx import Presentation


PROJECT_ROOT = Path(__file__).resolve().parents[2]
PPTX_PATH = PROJECT_ROOT / "presentation" / "StudyLens_Soutenance_EMSI.pptx"
SLIDE_RENDERS_DIR = PROJECT_ROOT / "presentation" / "slide_renders"
ARTIFACTS_DIR = PROJECT_ROOT / "ml" / "artifacts"


def _extract_all_slide_text(prs: Presentation) -> str:
    chunks: list[str] = []
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.has_text_frame:
                chunks.append(shape.text_frame.text)
            if shape.has_table:
                for row in shape.table.rows:
                    for cell in row.cells:
                        chunks.append(cell.text)
    return "\n".join(chunks)


def test_french_defense_presentation_structure_bounds_and_renders():
    assert PPTX_PATH.exists(), f"Missing presentation file: {PPTX_PATH}"
    assert PPTX_PATH.stat().st_size > 1_500_000

    prs = Presentation(str(PPTX_PATH))
    assert len(prs.slides) == 20

    tol = 91440  # 0.1 inch tolerance in EMUs
    sw = prs.slide_width
    sh = prs.slide_height

    for s_idx, slide in enumerate(prs.slides, start=1):
        for shape in slide.shapes:
            assert shape.left >= -tol, f"Slide {s_idx} shape left out of bounds: {shape.left}"
            assert shape.top >= -tol, f"Slide {s_idx} shape top out of bounds: {shape.top}"
            assert shape.left + shape.width <= sw + tol, (
                f"Slide {s_idx} shape right overflow: {shape.left + shape.width} > {sw}"
            )
            assert shape.top + shape.height <= sh + tol, (
                f"Slide {s_idx} shape bottom overflow: {shape.top + shape.height} > {sh}"
            )

    # Verify Slide 3 is the dedicated Plan de la Présentation slide after Introduction
    slide3_text = "\n".join(
        sh.text_frame.text for sh in prs.slides[2].shapes if sh.has_text_frame
    )
    assert "PLAN DE LA PRÉSENTATION" in slide3_text.upper()

    full_text = _extract_all_slide_text(prs)
    assert "Application de compréhension visuelle" in full_text
    assert "DocLayNet" in full_text
    assert "422" in full_text  # 422,695 or 422 695 params
    assert "Pfitzmann" in full_text  # Academic citation

    yolo_prod = json.loads((ARTIFACTS_DIR / "yolo_prod_eval.json").read_text())
    expected_map_pct = f"{yolo_prod['map50'] * 100:.1f}"
    assert expected_map_pct in full_text or expected_map_pct.replace(".", ",") in full_text

    rendered_pngs = sorted(SLIDE_RENDERS_DIR.glob("slide*.png"))
    assert len(rendered_pngs) == 20, f"Expected 20 slide PNG renders, got {len(rendered_pngs)}"
