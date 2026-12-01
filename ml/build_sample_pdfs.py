from __future__ import annotations

import io
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pymupdf


def _render_benchmark_chart_png() -> bytes:
    fig, ax = plt.subplots(figsize=(5.6, 3.1), dpi=160)
    classes = ["Title", "Paragraph", "Table", "Figure", "List", "Formula"]
    yolov8m = [0.89, 0.96, 0.92, 0.89, 0.94, 0.95]
    scratch_cnn = [0.66, 0.59, 0.94, 0.90, 0.82, 0.95]
    x = np.arange(len(classes))
    w = 0.36
    ax.bar(x - w / 2, scratch_cnn, w, label="4-Block Scratch CNN", color="#94A3B8")
    ax.bar(x + w / 2, yolov8m, w, label="YOLOv8m-DocLayNet", color="#2563EB")
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("F1 / mAP@50 Score")
    ax.set_title("Multi-Scale CNN Layout Performance Across Document Classes")
    ax.set_xticks(x)
    ax.set_xticklabels(classes)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=False, loc="upper right")
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    return buf.getvalue()


def _render_latency_curve_png() -> bytes:
    fig, ax = plt.subplots(figsize=(5.4, 2.9), dpi=160)
    resolutions = [512, 640, 768, 896, 1024, 1280]
    latency_ms = [9.4, 12.1, 15.8, 19.3, 23.6, 34.8]
    map50 = [0.71, 0.77, 0.81, 0.84, 0.86, 0.865]

    ax2 = ax.twinx()
    ax.plot(resolutions, latency_ms, "o-", color="#059669", linewidth=2.2, label="Latency (ms/page)")
    ax2.plot(resolutions, map50, "s--", color="#4F46E5", linewidth=2.2, label="mAP@50")
    ax.set_xlabel("Input Resolution (px)")
    ax.set_ylabel("RTX 3060 Latency (ms/page)", color="#059669")
    ax2.set_ylabel("Validation mAP@50", color="#4F46E5")
    ax.set_title("Resolution vs. Accuracy & Throughput Trade-off")
    ax.grid(True, linestyle=":", alpha=0.4)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    return buf.getvalue()


def _draw_table(
    page: pymupdf.Page,
    top_left: tuple[float, float],
    col_widths: list[float],
    rows: list[list[str]],
    row_h: float = 24.0,
) -> float:
    x0, y0 = top_left
    for r_idx, row in enumerate(rows):
        yc = y0 + r_idx * row_h
        xc = x0
        for c_idx, cell in enumerate(row):
            w = col_widths[c_idx]
            rect = pymupdf.Rect(xc, yc, xc + w, yc + row_h)
            fill = (0.90, 0.94, 0.99) if r_idx == 0 else (0.98, 0.99, 1.0) if r_idx % 2 == 1 else None
            page.draw_rect(rect, color=(0.25, 0.30, 0.40), fill=fill, width=0.8)
            font = "helv"
            fsize = 9.5 if r_idx == 0 else 9.0
            page.insert_text((xc + 6, yc + 16), cell, fontsize=fsize, fontname=font)
            xc += w
    return y0 + len(rows) * row_h


def build_research_paper_pdf(path: Path) -> Path:
    doc = pymupdf.open()
    chart1 = _render_benchmark_chart_png()
    chart2 = _render_latency_curve_png()

    # Page 1: Two-column scientific paper layout with Title, Abstract, Columns, Figure
    p1 = doc.new_page(width=595, height=842)
    p1.insert_text(
        (78, 62),
        "Multi-Scale Convolutional Layout Analysis on DocLayNet",
        fontsize=16.0,
        fontname="helv",
    )
    p1.insert_text(
        (145, 84),
        "EMSI Deep Learning Research Note  ·  Document Vision & Automatic Indexing",
        fontsize=9.5,
        fontname="helv",
    )
    p1.insert_textbox(
        pymupdf.Rect(52, 104, 543, 174),
        (
            "Abstract - Automatic understanding of visually rich PDF documents requires identifying "
            "structural layout regions before downstream retrieval or indexing. By rendering pages as RGB "
            "images and applying CSPDarknet feature pyramids (PAN-FPN), we localize titles, paragraphs, "
            "tables, figures, lists, and mathematical equations across heterogeneous layouts in real time."
        ),
        fontsize=9.8,
        fontname="helv",
    )

    p1.insert_text((52, 196), "1. Introduction", fontsize=13.5, fontname="helv")
    p1.insert_textbox(
        pymupdf.Rect(52, 208, 285, 430),
        (
            "Digital PDF files store low-level glyph coordinates without explicit semantic hierarchy. "
            "When extracting raw text streams from scientific articles, financial reports, or technical "
            "manuals, multi-column paragraphs interleave erroneously and tabular cells lose alignment.\n\n"
            "Treating each page as a 150 DPI raster image allows Convolutional Neural Networks (CNNs) to "
            "exploit visual cues (whitespace margins, bold typography, grid borders, and graphic density) "
            "exactly as human readers perceive document structure."
        ),
        fontsize=9.8,
        fontname="helv",
    )

    p1.insert_text((310, 196), "2. Feature Pyramid Design", fontsize=13.5, fontname="helv")
    p1.insert_textbox(
        pymupdf.Rect(310, 208, 543, 430),
        (
            "Document elements span extreme aspect ratios: a section heading or inline formula may occupy "
            "less than 2% of page height, whereas a full-page data table or architecture diagram covers "
            "60% of the canvas.\n\n"
            "Combining C2f residual convolutional stages with Path Aggregation Network (PAN-FPN) fusion "
            "combines high-resolution P3 edge maps with deep semantic P5 receptive fields for accurate "
            "anchor-free bounding-box regression."
        ),
        fontsize=9.8,
        fontname="helv",
    )

    p1.insert_image(pymupdf.Rect(68, 448, 527, 705), stream=chart1)
    p1.insert_text(
        (98, 724),
        "Figure 1: Per-class F1 and mAP@50 comparison between Scratch 4-Block CNN and YOLOv8m-DocLayNet.",
        fontsize=9.2,
        fontname="helv",
    )
    p1.insert_text((280, 815), "Page 1 of 3", fontsize=8.5, fontname="helv")

    # Page 2: Quantitative Tables + Formula + Paragraph
    p2 = doc.new_page(width=595, height=842)
    p2.insert_text((52, 64), "3. Quantitative Benchmark on DocLayNet v1.1", fontsize=15, fontname="helv")
    p2.insert_textbox(
        pymupdf.Rect(52, 82, 543, 152),
        (
            "We evaluate three convolutional tiers on official IBM DocLayNet v1.1 annotations spanning "
            "scientific articles, patents, manuals, laws, tenders, and financial statements. Table 1 "
            "summarizes parameter complexity, validation accuracy, and GPU inference latency on RTX 3060."
        ),
        fontsize=10.2,
        fontname="helv",
    )

    p2.insert_text(
        (52, 168),
        "Table 1: Comparative evaluation of CNN architectures for PDF visual layout indexing.",
        fontsize=9.5,
        fontname="helv",
    )
    _draw_table(
        p2,
        (52, 180),
        [155, 115, 72, 72, 77],
        [
            ["Architecture", "Training Scope", "Params", "Score", "RTX 3060"],
            ["Custom 4-Block CNN", "2,616 Crops (800p)", "0.42 M", "75.1% Acc", "1.4 ms/crop"],
            ["YOLOv8s Local FT", "800p COCO->DocLayNet", "11.1 M", "53.8% mAP", "19.5 ms"],
            ["YOLOv8m-DocLayNet", "69,375p Train Split", "25.9 M", "94.0% mAP", "56.9 ms"],
            ["Faster R-CNN R50-FPN", "69,375p Baseline", "41.5 M", "81.0% mAP", "69.5 ms"],
        ],
        row_h=26.0,
    )

    p2.insert_text((52, 345), "4. Optimization Objective", fontsize=14.5, fontname="helv")
    p2.insert_textbox(
        pymupdf.Rect(52, 362, 543, 425),
        (
            "Anchor-free detection decouples classification probabilities from bounding-box distribution "
            "focal regression, minimizing a weighted combination of Complete IoU, DFL, and Binary Cross-Entropy:"
        ),
        fontsize=10.2,
        fontname="helv",
    )
    p2.insert_text(
        (115, 452),
        "L_total = lambda_box * L_CIoU(b, b_hat) + lambda_dfl * L_DFL + lambda_cls * L_BCE(p, y)",
        fontsize=11.5,
        fontname="cour",
    )

    p2.insert_image(pymupdf.Rect(72, 485, 523, 735), stream=chart2)
    p2.insert_text(
        (95, 754),
        "Figure 2: Input letterbox resolution trade-off between RTX 3060 latency and mAP@50 accuracy.",
        fontsize=9.2,
        fontname="helv",
    )
    p2.insert_text((280, 815), "Page 2 of 3", fontsize=8.5, fontname="helv")

    # Page 3: Indexing Architecture, Bullet List, and Domain Breakdown Table
    p3 = doc.new_page(width=595, height=842)
    p3.insert_text((52, 64), "5. Visual Indexing & Direct Page Navigation", fontsize=15, fontname="helv")
    p3.insert_textbox(
        pymupdf.Rect(52, 84, 543, 160),
        (
            "Once YOLOv8m-DocLayNet predicts bounding boxes on a rendered PDF page, StudyLens executes "
            "column-aware reading-order sorting, crops high-resolution region thumbnails, extracts spatial "
            "PDF text with automatic Tesseract OCR fallback, and indexes records into SQLite FTS5."
        ),
        fontsize=10.2,
        fontname="helv",
    )

    bullets = [
        "• Real-time Content-Type Filtering: Isolate all Tables, Figures, Formulas, or Titles in one click.",
        "• Hybrid Full-Text Search: Combine FTS5 BM25 keyword queries with structural region filters.",
        "• Instant Page Spotlight: Navigate straight to the target page with animated SVG box highlighting.",
        "• OCR Resilience: Automatically recognize text inside scanned pages and rasterized table crops.",
    ]
    for idx, item in enumerate(bullets):
        p3.insert_text((64, 188 + idx * 26), item, fontsize=10.2, fontname="helv")

    p3.insert_text((52, 318), "6. Domain Coverage Across DocLayNet Categories", fontsize=14.5, fontname="helv")
    _draw_table(
        p3,
        (52, 342),
        [155, 95, 115, 126],
        [
            ["Document Domain", "Share (%)", "Dominant Classes", "Primary Indexing Use"],
            ["Financial Reports", "32.0%", "Table, Text, Title", "Balance sheet extraction"],
            ["Scientific Articles", "17.0%", "Formula, Picture, Text", "Equation & figure lookup"],
            ["Technical Manuals", "17.0%", "List-item, Section-header", "Step-by-step navigation"],
            ["Laws & Regulations", "16.0%", "Section-header, Footnote", "Clause & article search"],
            ["Patents & Tenders", "18.0%", "Picture, Claim Text", "Diagram & prior-art review"],
        ],
        row_h=25.0,
    )
    p3.insert_textbox(
        pymupdf.Rect(52, 520, 543, 640),
        (
            "Conclusion - Combining multi-scale CNN visual segmentation with FTS5 indexing transforms "
            "static PDF files into structured, navigable visual knowledge bases suitable for academic "
            "research, engineering documentation, and enterprise compliance workflows."
        ),
        fontsize=10.2,
        fontname="helv",
    )
    p3.insert_text((280, 815), "Page 3 of 3", fontsize=8.5, fontname="helv")

    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(path)
    doc.close()
    return path


def build_course_handbook_pdf(path: Path) -> Path:
    doc = pymupdf.open()

    p1 = doc.new_page(width=595, height=842)
    p1.insert_text(
        (52, 68),
        "EMSI 5IIR - Deep Learning for Computer Vision Handbook",
        fontsize=17.5,
        fontname="helv",
    )
    p1.insert_textbox(
        pymupdf.Rect(52, 102, 543, 200),
        (
            "Module Overview: This technical guide summarizes Convolutional Neural Network building blocks "
            "(2D convolutions, Batch Normalization, ReLU/SiLU activations, spatial pooling, and residual "
            "feature pyramids) applied to visual document segmentation and region classification."
        ),
        fontsize=10.5,
        fontname="helv",
    )

    p1.insert_text((52, 224), "1. Core Convolutional Layer Summary", fontsize=14.5, fontname="helv")
    _draw_table(
        p1,
        (52, 244),
        [135, 145, 211],
        [
            ["Layer Type", "Output Tensor Shape", "Visual Role in Document Analysis"],
            ["Conv2d (3x3, s=1)", "(B, C_out, H, W)", "Detects text strokes, borders, rules"],
            ["BatchNorm2d", "(B, C_out, H, W)", "Stabilizes gradient flow across batches"],
            ["MaxPool2d (2x2)", "(B, C_out, H/2, W/2)", "Expands spatial receptive field"],
            ["PAN-FPN Neck", "Multi-scale P3/P4/P5", "Balances tiny formulas & large tables"],
        ],
        row_h=26.0,
    )

    # Vector CNN Pipeline Figure
    fig_box = pymupdf.Rect(60, 415, 535, 625)
    p1.draw_rect(fig_box, color=(0.2, 0.3, 0.5), fill=(0.96, 0.98, 1.0), width=1.5)
    stages = [
        ("PDF Image\n1024x1024", 82, (0.85, 0.91, 0.99)),
        ("CSPDarknet\nBackbone", 195, (0.80, 0.93, 0.88)),
        ("PAN-FPN\nFusion", 308, (0.98, 0.91, 0.80)),
        ("11-Class\nBoxes + Conf", 421, (0.93, 0.85, 0.98)),
    ]
    for label, sx, fill_c in stages:
        r = pymupdf.Rect(sx, 475, sx + 92, 560)
        p1.draw_rect(r, color=(0.15, 0.2, 0.35), fill=fill_c, width=1.2)
        p1.insert_textbox(r, label, fontsize=9.5, fontname="helv", align=1)
    p1.insert_text(
        (115, 646),
        "Figure 1: End-to-end convolutional feature extraction and layout detection pipeline.",
        fontsize=9.2,
        fontname="helv",
    )

    p2 = doc.new_page(width=595, height=842)
    p2.insert_text((52, 68), "2. Evaluation Metrics & Practical Checklist", fontsize=15, fontname="helv")
    p2.insert_textbox(
        pymupdf.Rect(52, 92, 543, 175),
        (
            "Object detection models for document layout are evaluated using Intersection over Union (IoU) "
            "between predicted and ground-truth bounding boxes, summarized via mean Average Precision at "
            "IoU=0.50 (mAP@50) and across IoU thresholds 0.50:0.05:0.95."
        ),
        fontsize=10.5,
        fontname="helv",
    )
    p2.insert_text(
        (145, 205),
        "IoU(A, B) = Area(A intersect B) / Area(A union B)",
        fontsize=12.0,
        fontname="cour",
    )
    checklist = [
        "• Render PDF pages at 150 DPI to preserve fine table gridlines and superscripts.",
        "• Store detections down to confidence >= 0.20 for interactive threshold exploration.",
        "• Apply Non-Maximum Suppression (IoU = 0.45) to eliminate duplicate overlapping boxes.",
        "• Trigger Tesseract OCR automatically whenever clipped PDF text is empty.",
    ]
    for idx, line in enumerate(checklist):
        p2.insert_text((64, 255 + idx * 28), line, fontsize=10.2, fontname="helv")

    # Embed an activation functions plot (ReLU vs SiLU) as Figure 2
    fig, ax = plt.subplots(figsize=(5.2, 2.7), dpi=160)
    z = np.linspace(-4, 4, 200)
    relu = np.maximum(0, z)
    silu = z / (1.0 + np.exp(-z))
    ax.plot(z, relu, "--", color="#64748B", linewidth=2.0, label="ReLU(z) = max(0, z)")
    ax.plot(z, silu, "-", color="#4F46E5", linewidth=2.3, label="SiLU(z) = z · sigmoid(z)")
    ax.axhline(0, color="#CBD5E1", linewidth=0.8)
    ax.axvline(0, color="#CBD5E1", linewidth=0.8)
    ax.set_title("Activation Functions in Modern CNN Backbones (ReLU vs. SiLU)")
    ax.set_xlabel("Pre-activation z")
    ax.set_ylabel("Output activation")
    ax.legend(frameon=False)
    ax.grid(True, linestyle=":", alpha=0.4)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)

    p2.insert_image(pymupdf.Rect(75, 390, 520, 630), stream=buf.getvalue())
    p2.insert_text(
        (115, 650),
        "Figure 2: Comparison of ReLU (Baseline CNN) and SiLU (YOLOv8 CSPDarknet C2f blocks).",
        fontsize=9.2,
        fontname="helv",
    )

    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(path)
    doc.close()
    return path


def ensure_sample_pdfs(sample_dir: Path) -> list[Path]:
    sample_dir.mkdir(parents=True, exist_ok=True)
    p1 = sample_dir / "DocLayNet_Benchmark_Overview.pdf"
    p2 = sample_dir / "CNN_Visual_Document_Indexing_Course.pdf"
    if not p1.exists() or p1.stat().st_size < 10_000:
        build_research_paper_pdf(p1)
    if not p2.exists() or p2.stat().st_size < 10_000:
        build_course_handbook_pdf(p2)
    return [p1, p2]


if __name__ == "__main__":
    from backend.app.config import Settings

    files = ensure_sample_pdfs(Settings().sample_pdfs_dir)
    for f in files:
        print(f"Generated {f} ({f.stat().st_size / 1024:.1f} KB)")
