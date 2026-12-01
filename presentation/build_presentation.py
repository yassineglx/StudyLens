from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from backend.app.config import Settings

# Cohesive Academic Defense Palette (Inspired by EMSI Defense Reference Deck)
C_NAVY = RGBColor(15, 23, 42)        # #0F172A
C_NAVY_CARD = RGBColor(30, 41, 59)   # #1E293B
C_BG = RGBColor(248, 250, 252)       # #F8FAFC
C_WHITE = RGBColor(255, 255, 255)    # #FFFFFF
C_BORDER = RGBColor(203, 213, 225)   # #CBD5E1
C_PRIMARY = RGBColor(30, 64, 175)    # #1E40AF
C_BLUE = RGBColor(37, 99, 235)       # #2563EB
C_BLUE_SOFT = RGBColor(239, 246, 255)# #EFF6FF
C_INDIGO = RGBColor(79, 70, 229)     # #4F46E5
C_EMERALD = RGBColor(5, 150, 105)    # #059669
C_EMERALD_SOFT = RGBColor(236, 253, 245)
C_AMBER = RGBColor(217, 119, 6)      # #D97706
C_AMBER_SOFT = RGBColor(255, 251, 235)
C_ROSE = RGBColor(225, 29, 72)       # #E11D48
C_ROSE_SOFT = RGBColor(255, 241, 242)
C_TEXT = RGBColor(15, 23, 42)        # #0F172A
C_MUTED = RGBColor(71, 85, 105)      # #475569
C_CODE_BG = RGBColor(15, 23, 42)     # #0F172A
C_CODE_FG = RGBColor(226, 232, 240)  # #E2E8F0

FONT_SANS = "DejaVu Sans"
FONT_MONO = "DejaVu Sans Mono"

FR_CLASS_LABELS = {
    "Caption": "Légende",
    "Footnote": "Note de bas p.",
    "Formula": "Formule math.",
    "List-item": "Élément liste",
    "Page-footer": "Pied de page",
    "Page-header": "En-tête page",
    "Picture": "Figure / Image",
    "Section-header": "Sous-titre",
    "Table": "Tableau",
    "Text": "Paragraphe",
    "Title": "Titre principal",
}


def _set_bg(slide, color: RGBColor) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_textbox(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    size: float = 12,
    bold: bool = False,
    color: RGBColor = C_TEXT,
    font: str = FONT_SANS,
    align=PP_ALIGN.LEFT,
) -> None:
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.03)
    tf.margin_right = Inches(0.03)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color


def _add_card(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str | None = None,
    lines: list[str] | None = None,
    fill_color: RGBColor = C_WHITE,
    border_color: RGBColor = C_BORDER,
    accent_color: RGBColor | None = None,
    title_color: RGBColor = C_TEXT,
    body_color: RGBColor = C_MUTED,
    title_size: float = 13.5,
    body_size: float = 10.8,
    font: str = FONT_SANS,
) -> None:
    rect = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    rect.adjustments[0] = 0.04
    rect.fill.solid()
    rect.fill.fore_color.rgb = fill_color
    rect.line.color.rgb = border_color
    rect.line.width = Pt(1.0)

    if accent_color is not None:
        bar = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, Inches(x), Inches(y + 0.08), Inches(0.07), Inches(max(0.2, h - 0.16))
        )
        bar.fill.solid()
        bar.fill.fore_color.rgb = accent_color
        bar.line.fill.background()

    pad_x = 0.18 if accent_color else 0.14
    tb = slide.shapes.add_textbox(
        Inches(x + pad_x), Inches(y + 0.10), Inches(w - pad_x - 0.12), Inches(h - 0.18)
    )
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0

    first = True
    if title:
        p = tf.paragraphs[0]
        first = False
        p.space_after = Pt(5)
        r = p.add_run()
        r.text = title
        r.font.name = font
        r.font.size = Pt(title_size)
        r.font.bold = True
        r.font.color.rgb = title_color

    for ln in lines or []:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.space_after = Pt(4)
        r = p.add_run()
        r.text = ln
        r.font.name = font
        r.font.size = Pt(body_size)
        r.font.color.rgb = body_color


def _add_header_and_footer(
    slide, slide_num: int, section_tag: str, title: str
) -> None:
    _set_bg(slide, C_BG)
    _add_textbox(
        slide,
        0.60,
        0.30,
        10.5,
        0.30,
        f"{slide_num:02d}  ·  {section_tag.upper()}",
        size=10.5,
        bold=True,
        color=C_BLUE,
    )
    _add_textbox(
        slide,
        0.60,
        0.56,
        12.1,
        0.52,
        title,
        size=22,
        bold=True,
        color=C_TEXT,
    )
    rule = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.60), Inches(1.12), Inches(12.13), Inches(0.02)
    )
    rule.fill.solid()
    rule.fill.fore_color.rgb = C_BORDER
    rule.line.fill.background()

    _add_textbox(
        slide,
        0.60,
        7.08,
        8.5,
        0.28,
        "EMSI  ·  5IIR-DDSI  ·  Sujet 9 : Compréhension Visuelle & Indexation PDF par CNN (StudyLens)",
        size=8.8,
        color=C_MUTED,
    )
    _add_textbox(
        slide,
        11.8,
        7.08,
        0.93,
        0.28,
        f"{slide_num} / 19",
        size=9.2,
        bold=True,
        color=C_PRIMARY,
        align=PP_ALIGN.RIGHT,
    )


def _add_kpi_box(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    big_val: str,
    caption: str,
    val_color: RGBColor = C_BLUE,
    fill_color: RGBColor = C_WHITE,
) -> None:
    box = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    box.adjustments[0] = 0.06
    box.fill.solid()
    box.fill.fore_color.rgb = fill_color
    box.line.color.rgb = C_BORDER
    box.line.width = Pt(1.0)

    _add_textbox(
        slide, x + 0.10, y + 0.08, w - 0.20, h * 0.54, big_val, size=21, bold=True, color=val_color, align=PP_ALIGN.CENTER
    )
    _add_textbox(
        slide, x + 0.08, y + h * 0.56, w - 0.16, h * 0.40, caption, size=9.3, color=C_MUTED, align=PP_ALIGN.CENTER
    )


def _add_step_chain(
    slide,
    y: float,
    steps: list[tuple[str, str]],
    accent: RGBColor = C_BLUE,
    h: float = 1.15,
) -> None:
    n = len(steps)
    total_w = 12.13
    gap = 0.16
    box_w = (total_w - gap * (n - 1)) / n
    for i, (st_title, st_desc) in enumerate(steps):
        bx = 0.60 + i * (box_w + gap)
        card = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(bx), Inches(y), Inches(box_w), Inches(h)
        )
        card.adjustments[0] = 0.06
        card.fill.solid()
        card.fill.fore_color.rgb = C_WHITE
        card.line.color.rgb = accent
        card.line.width = Pt(1.3)

        badge = slide.shapes.add_shape(
            MSO_SHAPE.OVAL, Inches(bx + 0.10), Inches(y + 0.10), Inches(0.30), Inches(0.30)
        )
        badge.fill.solid()
        badge.fill.fore_color.rgb = accent
        badge.line.fill.background()
        tf_b = badge.text_frame
        tf_b.vertical_anchor = MSO_ANCHOR.MIDDLE
        p_b = tf_b.paragraphs[0]
        p_b.alignment = PP_ALIGN.CENTER
        r_b = p_b.add_run()
        r_b.text = str(i + 1)
        r_b.font.name = FONT_SANS
        r_b.font.size = Pt(9.5)
        r_b.font.bold = True
        r_b.font.color.rgb = C_WHITE

        _add_textbox(
            slide, bx + 0.45, y + 0.09, box_w - 0.52, 0.34, st_title, size=10.8, bold=True, color=C_TEXT
        )
        _add_textbox(
            slide, bx + 0.10, y + 0.45, box_w - 0.20, h - 0.50, st_desc, size=9.2, color=C_MUTED
        )


def _add_picture_fitted(
    slide, img_path: Path, x: float, y: float, w: float, h: float
) -> None:
    if not img_path.exists() or img_path.stat().st_size < 5_000:
        raise FileNotFoundError(f"Missing or empty presentation image: {img_path}")
    with Image.open(img_path) as im:
        iw, ih = im.size
    img_ratio = iw / float(ih)
    box_ratio = w / float(h)
    if img_ratio > box_ratio:
        draw_w = w
        draw_h = w / img_ratio
        draw_x = x
        draw_y = y + (h - draw_h) / 2.0
    else:
        draw_h = h
        draw_w = h * img_ratio
        draw_x = x + (w - draw_w) / 2.0
        draw_y = y
    slide.shapes.add_picture(
        str(img_path), Inches(draw_x), Inches(draw_y), Inches(draw_w), Inches(draw_h)
    )


def _add_styled_table(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    headers: list[str],
    rows: list[list[str]],
    col_Fractions: list[float],
    font_size: float = 9.2,
    highlight_row: int | None = None,
) -> None:
    n_rows = len(rows) + 1
    n_cols = len(headers)
    shape = slide.shapes.add_table(n_rows, n_cols, Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = shape.table
    for c_i, frac in enumerate(col_Fractions):
        tbl.columns[c_i].width = Inches(w * frac)

    for c_i, h_text in enumerate(headers):
        cell = tbl.cell(0, c_i)
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_PRIMARY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER if c_i > 0 else PP_ALIGN.LEFT
        r = p.add_run()
        r.text = h_text
        r.font.name = FONT_SANS
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = C_WHITE

    for r_i, row in enumerate(rows):
        is_hl = highlight_row is not None and r_i == highlight_row
        bg_c = C_EMERALD_SOFT if is_hl else (C_WHITE if r_i % 2 == 0 else C_BG)
        for c_i, val in enumerate(row):
            cell = tbl.cell(r_i + 1, c_i)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg_c
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if c_i > 0 else PP_ALIGN.LEFT
            r = p.add_run()
            r.text = val
            r.font.name = FONT_SANS
            r.font.size = Pt(font_size)
            r.font.bold = is_hl or c_i == 0
            r.font.color.rgb = C_EMERALD if is_hl else C_TEXT


def build_french_defense_pptx() -> Path:
    settings = Settings()
    root = settings.project_root
    artifacts = root / "ml" / "artifacts"
    figs = root / "presentation" / "assets" / "figures"
    assets = root / "presentation" / "assets"
    out_pptx = root / "presentation" / "StudyLens_Soutenance_EMSI.pptx"
    renders_dir = root / "presentation" / "slide_renders"

    ds = json.loads((artifacts / "dataset_summary.json").read_text(encoding="utf-8"))
    cnn_m = json.loads((artifacts / "custom_cnn_metrics.json").read_text(encoding="utf-8"))
    yolo_ft = json.loads((artifacts / "yolo_transfer_metrics.json").read_text(encoding="utf-8"))
    yolo_prod = json.loads((artifacts / "yolo_prod_eval.json").read_text(encoding="utf-8"))

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    cnn_acc_pct = f"{cnn_m['best_val_accuracy'] * 100:.1f}%"
    cnn_f1_pct = f"{cnn_m['macro_f1'] * 100:.1f}%"
    ft_map_pct = f"{yolo_ft['best_map50'] * 100:.1f}%"
    prod_map50_pct = f"{yolo_prod['map50'] * 100:.1f}%"
    prod_map95_pct = f"{yolo_prod['map50_95'] * 100:.1f}%"
    prod_f1_pct = f"{yolo_prod['macro_f1'] * 100:.1f}%"
    prod_ms = f"{yolo_prod['ms_per_page']:.1f} ms"
    total_test_inst = sum(ds["test_class_counts"].values())

    # ------------------------------------------------------------------
    # SLIDE 1: COVER SLIDE (DARK NAVY HERO)
    # ------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    _set_bg(s1, C_NAVY)
    _add_textbox(
        s1, 0.65, 0.55, 6.2, 0.35,
        "EMSI  ·  PROJET DEEP LEARNING  ·  5IIR-DDSI (SUJET 9)",
        size=11, bold=True, color=RGBColor(96, 165, 250),
    )
    _add_textbox(
        s1, 0.65, 1.00, 6.1, 1.85,
        "Application de compréhension visuelle et d'indexation automatique de documents PDF",
        size=25, bold=True, color=C_WHITE,
    )
    _add_textbox(
        s1, 0.65, 2.95, 6.0, 1.05,
        "StudyLens — Architecture double-CNN commutable (CNN 4-Blocs From Scratch + YOLOv8m-DocLayNet) pour la segmentation, la recherche par type et le saut direct aux pages.",
        size=12, color=RGBColor(203, 213, 225),
    )
    _add_card(
        s1, 0.65, 4.25, 5.9, 1.65,
        title="ÉQUIPE & ENCADREMENT ACADÉMIQUE",
        lines=[
            "Réalisé par :  [Nom & Prénom Étudiant 1]  ·  [Étudiant 2]",
            "Encadré par :  [Pr. Nom de l'Encadrant]",
            "Filière :  5ème Année Ingénierie Informatique & Réseaux (5IIR — DDSI)",
            "Année universitaire :  2026 – 2027",
        ],
        fill_color=C_NAVY_CARD,
        border_color=RGBColor(51, 65, 85),
        accent_color=C_BLUE,
        title_color=RGBColor(147, 197, 253),
        body_color=C_WHITE,
        title_size=11,
        body_size=10.5,
    )
    _add_kpi_box(s1, 0.65, 6.12, 1.88, 0.92, prod_map50_pct, "mAP@50 Validation", val_color=C_EMERALD, fill_color=C_NAVY_CARD)
    _add_kpi_box(s1, 2.66, 6.12, 1.88, 0.92, "2 Modèles", "CNN Commutables Live", val_color=RGBColor(96, 165, 250), fill_color=C_NAVY_CARD)
    _add_kpi_box(s1, 4.67, 6.12, 1.88, 0.92, prod_ms, "Latence RTX 3060", val_color=C_AMBER, fill_color=C_NAVY_CARD)

    frame1 = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.80), Inches(0.75), Inches(5.95), Inches(5.75))
    frame1.adjustments[0] = 0.03
    frame1.fill.solid()
    frame1.fill.fore_color.rgb = C_NAVY_CARD
    frame1.line.color.rgb = RGBColor(71, 85, 105)
    _add_picture_fitted(s1, assets / "ui_overview.png", 6.92, 0.88, 5.71, 5.10)
    _add_textbox(
        s1, 6.92, 6.05, 5.71, 0.35,
        "Interface réelle StudyLens en production : segmentation CNN multi-colonnes, sommaire visuel et sélecteur de modèle.",
        size=9.2, color=RGBColor(148, 163, 184), align=PP_ALIGN.CENTER,
    )

    # ------------------------------------------------------------------
    # SLIDE 2: INTRODUCTION
    # ------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    _add_header_and_footer(s2, 2, "Introduction", "Analyser visuellement les documents PDF comme des images")
    cards_s2 = [
        ("Vision spatiale vs Texte brut", [
            "Un PDF stocke des glyphes isolés sans structure explicite.",
            "Convertir chaque page en image RGB (150 DPI) préserve les colonnes, les grilles de tableaux, les figures et la hiérarchie visuelle."
        ], C_BLUE),
        ("Segmentation & Classification CNN", [
            "Les réseaux convolutifs détectent simultanément les coordonnées [x1, y1, x2, y2] et la classe sémantique.",
            "Identification fine : Titres, Paragraphes, Tableaux, Figures, Listes, Formules et Légendes."
        ], C_INDIGO),
        ("Double architecture commutable", [
            "Étude rigoureuse comparant un CNN 4-blocs conçu from scratch et un détecteur multi-échelle YOLOv8.",
            "L'utilisateur bascule en 1 clic dans l'interface vers le meilleur modèle (YOLOv8m-DocLayNet ★)."
        ], C_EMERALD),
        ("Indexation & Saut instantané", [
            "Chaque région détectée est découpée en vignette, extraite en texte (avec secours OCR Tesseract) et indexée sous SQLite FTS5.",
            "Filtrage immédiat par type de contenu et navigation directe vers la page exacte."
        ], C_AMBER),
    ]
    for i, (ct, cl, acc) in enumerate(cards_s2):
        cx = 0.60 + (i % 2) * 6.15
        cy = 1.35 + (i // 2) * 2.10
        _add_card(s2, cx, cy, 5.98, 1.92, title=ct, lines=cl, accent_color=acc)

    _add_kpi_box(s2, 0.60, 5.68, 2.90, 1.15, "11 → 7", "Classes DocLayNet → Filtres UI", C_INDIGO)
    _add_kpi_box(s2, 3.68, 5.68, 2.90, 1.15, f"{cnn_m['total_parameters']:,}".replace(",", " "), "Paramètres (CNN 4-Blocs Scratch)", C_BLUE)
    _add_kpi_box(s2, 6.76, 5.68, 2.90, 1.15, "25,9 M", "Paramètres (YOLOv8m-DocLayNet)", C_EMERALD)
    _add_kpi_box(s2, 9.83, 5.68, 2.90, 1.15, prod_map50_pct, "mAP@50 sur 200 pages Test", C_AMBER)

    # ------------------------------------------------------------------
    # SLIDE 3: PROBLÉMATIQUE ET OBJECTIFS
    # ------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank)
    _add_header_and_footer(s3, 3, "Problématique et Objectifs", "Défis scientifiques de l'analyse documentaire et objectifs du Sujet 9")
    _add_card(
        s3, 0.60, 1.38, 5.75, 5.42,
        title="La problématique technique",
        lines=[
            "• Perte de structure à l'extraction texte : dans les articles à 2 colonnes ou rapports financiers, les paragraphes s'entremêlent et les tableaux perdent leurs alignements.",
            "",
            "• Rapports d'aspect extrêmes : une formule ou une note de bas de page occupe < 2% de la hauteur, alors qu'un tableau ou schéma couvre 60% de la page.",
            "",
            "• Ambiguïté visuelle locale : isolée de son contexte de page, une courte ligne de texte peut être un titre, une légende ou un item de liste.",
            "",
            "• Exigence de réactivité : l'indexation visuelle, le filtrage par type et le changement de modèle doivent s'exécuter en quelques dizaines de millisecondes.",
        ],
        accent_color=C_ROSE,
        fill_color=C_WHITE,
        title_size=15,
        body_size=11,
    )
    objs = [
        ("1. Corpus officiel multi-domaine", "Constituer un pipeline reproductible sur IBM DocLayNet v1.1 (800 pages d'entraînement stratifiées et 200 pages de test inédites couvrant les 11 classes)."),
        ("2. Conception & comparaison de CNN", "Entraîner un CNN 4-blocs from scratch (avec Grad-CAM), réaliser un Transfer Learning YOLOv8s local, et évaluer le modèle complet YOLOv8m-DocLayNet."),
        ("3. Indexation visuelle hybride + OCR", "Extraire les vignettes visuelles des régions, le texte natif PyMuPDF avec bascule automatique vers Tesseract OCR pour les documents scannés."),
        ("4. Application web StudyLens prête pour la production", "Offrir l'exploration visuelle SVG, le filtrage par type, la recherche FTS5, le saut direct à la page et le choix interactif du modèle CNN."),
    ]
    for idx, (ot, od) in enumerate(objs):
        _add_card(
            s3, 6.58, 1.38 + idx * 1.38, 6.15, 1.26,
            title=ot, lines=[od], accent_color=C_BLUE if idx % 2 == 0 else C_EMERALD,
            title_size=12.5, body_size=10.2,
        )

    # ------------------------------------------------------------------
    # SLIDE 4: ARCHITECTURE DU SYSTÈME
    # ------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    _add_header_and_footer(s4, 4, "Architecture du Système", "Architecture globale : expérimentation Offline et moteur Online multi-CNN")
    _add_textbox(s4, 0.60, 1.28, 12.0, 0.32, "VOLET OFFLINE  ·  Pipeline Deep Learning PyTorch & Notebook (ml/ & notebooks/)", size=11.5, bold=True, color=C_INDIGO)
    _add_step_chain(
        s4, 1.65,
        [
            ("DocLayNet v1.1", "800 pages train + 200 pages test (Parquet IBM)"),
            ("Prétraitement", "Pages 1024×1024 & 3 336 crops 224×224"),
            ("CNN 4-Blocs Scratch", f"422k params · {cnn_acc_pct} Acc · Grad-CAM"),
            ("Transfer Learning", f"YOLOv8s (12 époques · {ft_map_pct} mAP@50)"),
            ("Benchmark Production", f"YOLOv8m 80k pages · {prod_map50_pct} mAP@50"),
        ],
        accent=C_INDIGO,
        h=1.42,
    )
    _add_card(
        s4, 0.60, 3.30, 12.13, 0.62,
        lines=["Export & Intégration Directe  →  models/yolov8m-doclaynet.pt (Recommandé ★)  +  models/custom_region_cnn.pt (CNN 4-Blocs) chargés dynamiquement par VisionEngine"],
        fill_color=C_BLUE_SOFT,
        border_color=C_BLUE,
        body_color=C_PRIMARY,
        body_size=10.8,
    )
    _add_textbox(s4, 0.60, 4.12, 12.0, 0.32, "VOLET ONLINE  ·  Application Web StudyLens en Production (FastAPI + SQLite FTS5 + React)", size=11.5, bold=True, color=C_EMERALD)
    _add_step_chain(
        s4, 4.48,
        [
            ("Upload / Sélection PDF", "Validation binaire & stockage canonique"),
            ("Rendu PyMuPDF", "Conversion 150 DPI en images RGB nettes"),
            ("Inférence Commutable", "YOLOv8m ★ | Custom CNN | Hybride"),
            ("Indexation & OCR", "Vignettes PNG + Texte/Tesseract + FTS5"),
            ("Explorateur React", "Filtres par type, Grad-CAM & Saut page"),
        ],
        accent=C_EMERALD,
        h=1.45,
    )
    _add_textbox(
        s4, 0.60, 6.18, 12.13, 0.65,
        "Point clé d'ingénierie : toutes les détections dès confiance ≥ 0.20 sont persistées dans SQLite, permettant à l'utilisateur de déplacer le curseur de confiance (20%–90%) instantanément côté navigateur sans ré-exécuter le GPU, ou de ré-analyser un PDF avec un autre modèle CNN en 1 clic.",
        size=10.2, color=C_MUTED,
    )

    # ------------------------------------------------------------------
    # SLIDE 5: STRUCTURE DU PROJET
    # ------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    _add_header_and_footer(s5, 5, "Structure du Projet", "Organisation modulaire et bonnes pratiques de production")
    tree_lines = [
        "StudyLens/",
        "├─ backend/app/",
        "│  ├─ main.py              # API FastAPI, CORS, santé, SPA",
        "│  ├─ vision_engine.py     # Rendu PDF, YOLOv8m, tri 2-col, OCR",
        "│  ├─ custom_cnn_model.py  # StudyLensRegionCNN + Grad-CAM",
        "│  ├─ database.py          # SQLite WAL + index virtuel FTS5",
        "│  └─ routes/              # upload, reanalyze, regions, export",
        "├─ frontend/src/           # React 19 + TypeScript + Tailwind",
        "│  ├─ components/          # TopNav, PageVisionStage, GradCAM...",
        "│  └─ __tests__/           # Tests composants Vitest",
        "├─ ml/                     # Pipeline DocLayNet, CNN, figures FR",
        "├─ notebooks/              # StudyLens_CNN_Experiments.ipynb",
        "├─ models/                 # custom_region_cnn.pt & yolov8m.pt",
        "├─ presentation/           # Générateur .pptx & captures live",
        "└─ Dockerfile · docker-compose.yml · Makefile · start.sh",
    ]
    _add_card(
        s5, 0.60, 1.38, 6.05, 5.42,
        title="Arborescence du dépôt GitHub",
        lines=tree_lines,
        fill_color=C_CODE_BG,
        border_color=C_NAVY_CARD,
        title_color=RGBColor(147, 197, 253),
        body_color=C_CODE_FG,
        title_size=12.5,
        body_size=9.5,
        font=FONT_MONO,
    )
    mod_cards = [
        ("backend/  ·  API & Moteur de Vision", "Architecture découplée sous Python 3.12 (uv), validation stricte des PDF, tri de lecture multi-colonnes, secours OCR Tesseract et tests d'intégration Pytest.", C_BLUE),
        ("frontend/  ·  Interface Explorateur Visuel", "SPA React 19 typée TypeScript : calque vectoriel SVG interactif, galerie de vignettes Tableaux/Figures, sélecteur de modèle CNN et modale Grad-CAM.", C_INDIGO),
        ("ml/ & notebooks/  ·  Traçabilité Scientifique", "Scripts déterministes (seed 42) téléchargeant les shards Parquet officiels DocLayNet v1.1, entraînant les réseaux et générant toutes les figures et le notebook exécuté.", C_EMERALD),
        ("Déploiement & Qualité Logicielle", "Conteneurisation multi-étapes (Dockerfile + docker-compose.yml), lanceur unifié ./start.sh, tests E2E navigateur Playwright et poids custom_region_cnn.pt versionnés.", C_AMBER),
    ]
    for i, (mt, md, mc) in enumerate(mod_cards):
        _add_card(s5, 6.85, 1.38 + i * 1.38, 5.88, 1.26, title=mt, lines=[md], accent_color=mc, title_size=12, body_size=9.8)

    # ------------------------------------------------------------------
    # SLIDE 6: DATASET ET CLASSES
    # ------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    _add_header_and_footer(s6, 6, "Dataset et Classes", "Jeu de données de référence : IBM DocLayNet v1.1 (Pfitzmann et al., KDD 2022)")
    _add_card(s6, 0.60, 1.35, 8.25, 5.45, fill_color=C_WHITE)
    _add_picture_fitted(s6, figs / "fig01_class_distribution_fr.png", 0.72, 1.45, 8.00, 5.25)

    _add_kpi_box(s6, 9.05, 1.35, 1.78, 1.05, "80 863", "Pages totales DocLayNet", C_PRIMARY)
    _add_kpi_box(s6, 10.95, 1.35, 1.78, 1.05, "800 / 200", "Split local Train / Test", C_EMERALD)
    _add_kpi_box(s6, 9.05, 2.52, 1.78, 1.05, "11", "Classes COCO natives", C_INDIGO)
    _add_kpi_box(s6, 10.95, 2.52, 1.78, 1.05, f"{total_test_inst}", "Régions évaluées (Test)", C_AMBER)

    _add_card(
        s6, 9.05, 3.72, 3.68, 3.08,
        title="Stratification multi-domaine",
        lines=[
            "Contrairement à PubLayNet (limité aux articles biomédicaux), DocLayNet couvre 6 domaines : rapports financiers, articles scientifiques, lois, manuels, brevets et appels d'offres.",
            "",
            "Notre échantillonnage combine rapports financiers et articles scientifiques pour garantir une forte représentation des Formules, Tableaux, Figures et Titres sans aucune fuite entre Train et Test.",
        ],
        accent_color=C_BLUE,
        title_size=12,
        body_size=9.7,
    )

    # ------------------------------------------------------------------
    # SLIDE 7: EXEMPLES VISUELS DU DATASET
    # ------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank)
    _add_header_and_footer(s7, 7, "Exemples Visuels du Dataset", "Pages réelles issues de DocLayNet v1.1 avec annotations Ground Truth")
    _add_card(s7, 0.60, 1.35, 8.75, 5.45, fill_color=C_WHITE)
    _add_picture_fitted(s7, figs / "fig02_ground_truth_grid_fr.png", 0.72, 1.45, 8.50, 5.25)

    _add_card(
        s7, 9.52, 1.35, 3.21, 5.45,
        title="Ce que le modèle doit apprendre",
        lines=[
            "• Images 1025×1025 RGB annotées manuellement par des experts.",
            "",
            "• Variété structurelle : mises en page à 1, 2 ou 3 colonnes, tableaux financiers sans bordures verticales, équations numérotées et graphiques.",
            "",
            "• Regroupement sémantique UI :",
            "  - Title + Section-header → Title",
            "  - Text → Paragraph",
            "  - Table → Table",
            "  - Picture → Figure",
            "  - List-item → List",
            "  - Formula → Formula",
            "  - Caption/Header/Footer → Caption",
        ],
        accent_color=C_INDIGO,
        title_size=12.5,
        body_size=9.8,
    )

    # ------------------------------------------------------------------
    # SLIDE 8: PIPELINE DE PRÉTRAITEMENT
    # ------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank)
    _add_header_and_footer(s8, 8, "Prétraitement Visuel", "Du document PDF brut aux tenseurs d'entrée des deux modèles CNN")
    _add_step_chain(
        s8, 1.35,
        [
            ("Rendu Matriciel", "PyMuPDF get_pixmap(dpi=150) en RGB sans canal alpha"),
            ("Letterbox 1024²", "Redimensionnement bilinéaire conservant le ratio d'aspect"),
            ("Normalisation", "Pixels convertis en float32 ∈ [0, 1] (YOLO) ou ImageNet (CNN)"),
            ("Tri de Lecture", "Détection des bandeaux larges puis tri Colonne Gauche → Droite"),
            ("Crops & Secours OCR", "Découpe PNG haute netteté + texte PyMuPDF ou Tesseract OCR"),
        ],
        accent=C_BLUE,
        h=1.25,
    )
    _add_card(s8, 0.60, 2.80, 7.15, 4.02, fill_color=C_WHITE)
    _add_picture_fitted(s8, figs / "fig03_preprocessing_pipeline_fr.png", 0.70, 2.90, 6.95, 3.82)

    code_s8 = [
        "# backend/app/vision_engine.py — Rendu & Extraction hybride",
        "pix = page.get_pixmap(dpi=150, alpha=False)",
        "preds = self.model.predict(page_img, imgsz=1024, conf=0.20, iou=0.45)",
        "ordered = self.sort_regions_reading_order(raw_regions, width)",
        "",
        "for reg in ordered:",
        "    x1, y1, x2, y2 = self.clamp_bbox(reg['bbox_px'], width, height)",
        "    crop_img = pil_page.crop((x1, y1, x2, y2))",
        "    text = page.get_text('text', clip=clip_rect).strip()",
        "    if len(text) < 3 and reg['label_raw'] in TEXT_BEARING_LABELS:",
        "        text = pytesseract.image_to_string(crop_img)  # Fallback OCR",
    ]
    _add_card(
        s8, 7.92, 2.80, 4.81, 4.02,
        title="Extrait du pipeline de production",
        lines=code_s8,
        fill_color=C_CODE_BG,
        border_color=C_NAVY_CARD,
        title_color=RGBColor(147, 197, 253),
        body_color=C_CODE_FG,
        title_size=11.5,
        body_size=8.6,
        font=FONT_MONO,
    )

    # ------------------------------------------------------------------
    # SLIDE 9: ARCHITECTURE CNN 1 (CUSTOM 4-BLOCK CNN + GRAD-CAM)
    # ------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank)
    _add_header_and_footer(s9, 9, "Architecture CNN 1 (From Scratch)", "Classifieur régional personnalisé StudyLensRegionCNN (4 blocs) et Grad-CAM")
    _add_step_chain(
        s9, 1.32,
        [
            ("Entrée Crop", "224×224×3 RGB normalisé"),
            ("Blocs Conv 1 & 2", "Conv 32 puis 64 · BN · ReLU · MaxPool → 56×56"),
            ("Blocs Conv 3 & 4", "Conv 128 puis 256 · BN · ReLU · MaxPool → 14×14"),
            ("Global AvgPool", " Agrégation spatiale 1×1×256"),
            ("Tête Dense", "Linear(256→128) · Dropout(0.3) · Softmax(7)"),
        ],
        accent=C_INDIGO,
        h=1.12,
    )
    _add_card(s9, 0.60, 2.62, 7.65, 4.22, fill_color=C_WHITE)
    _add_picture_fitted(s9, figs / "fig04_custom_cnn_gradcam_fr.png", 0.70, 2.70, 7.45, 4.06)

    _add_card(
        s9, 8.42, 2.62, 4.31, 4.22,
        title=f"Analyse du modèle ({cnn_m['total_parameters']:,} params)".replace(",", " "),
        lines=[
            f"• Exactitude validation : {cnn_acc_pct} (F1 Macro : {cnn_f1_pct}).",
            f"• Excellente reconnaissance visuelle sur Formules ({cnn_m['per_class']['Formula']['f1']*100:.1f}% F1), Tableaux ({cnn_m['per_class']['Table']['f1']*100:.1f}% F1) et Figures ({cnn_m['per_class']['Figure']['f1']*100:.1f}% F1).",
            "",
            "• Interprétabilité Grad-CAM (Bloc Conv 4) :",
            "  - Tableaux : activation sur les intersections de lignes/colonnes.",
            "  - Paragraphes : activation régulière sur les bandes horizontales.",
            "  - Titres : forte réponse sur les caractères gras et marges blanches.",
            "",
            "• Intégré dans StudyLens : bouton « CNN » sur chaque région pour visualiser Grad-CAM en direct !",
        ],
        accent_color=C_INDIGO,
        title_size=12.2,
        body_size=9.5,
    )

    # ------------------------------------------------------------------
    # SLIDE 10: ARCHITECTURE CNN 2 (YOLOV8M-DOCLAYNET MULTI-SCALE)
    # ------------------------------------------------------------------
    s10 = prs.slides.add_slide(blank)
    _add_header_and_footer(s10, 10, "Architecture CNN 2 (Multi-Échelle)", "Détection et segmentation de bout en bout par YOLOv8m-DocLayNet")
    _add_step_chain(
        s10, 1.38,
        [
            ("Page 1024×1024×3", "Vue globale complète de la page PDF"),
            ("Backbone CSPDarknet", "Convolutions stridées + blocs résiduels C2f + SiLU"),
            ("Neck PAN-FPN", "Fusion ascendante & descendante P3 (128²) · P4 (64²) · P5 (32²)"),
            ("Tête Découplée", "Branche Box (CIoU + DFL) séparée de la branche Classe (BCE)"),
            ("NMS (IoU 0.45)", "Filtrage des doublons → Boîtes + 11 Classes + Confiances"),
        ],
        accent=C_EMERALD,
        h=1.35,
    )
    why_cards = [
        ("1. Résolution de l'ambiguïté contextuelle", [
            "Sur un crop 224×224 isolé, le CNN from scratch confond parfois un paragraphe court et une légende.",
            "En observant la page entière 1024×1024, YOLOv8 voit qu'une légende est située juste sous une Figure ou un Tableau, faisant bondir l'AP@50 des Légendes à 97,1%."
        ], C_BLUE),
        ("2. Pyramide de caractéristiques PAN-FPN", [
            "La carte haute résolution P3 (128×128) localise avec précision les petites formules mathématiques et notes de bas de page.",
            "La carte profonde P5 (32×32) englobe d'un seul tenant les grands tableaux financiers et figures pleine largeur."
        ], C_EMERALD),
        ("3. Détection Anchor-Free en une passe", [
            "Contrairement à Faster R-CNN (2 étages, ~70 ms/page), la tête découplée Anchor-Free prédit directement les distances aux 4 bords.",
            f"Résultat : {prod_map50_pct} mAP@50 en seulement {prod_ms}/page sur GPU mobile RTX 3060."
        ], C_AMBER),
    ]
    for i, (wt, wl, wc) in enumerate(why_cards):
        _add_card(s10, 0.60 + i * 4.10, 3.00, 3.93, 3.80, title=wt, lines=wl, accent_color=wc, title_size=12.5, body_size=10.2)

    # ------------------------------------------------------------------
    # SLIDE 11: PROTOCOLE D'ENTRAÎNEMENT & TRANSFER LEARNING
    # ------------------------------------------------------------------
    s11 = prs.slides.add_slide(blank)
    _add_header_and_footer(s11, 11, "Protocole d'Entraînement", "Configuration expérimentale et stratégie de Transfer Learning sur RTX 3060")
    _add_step_chain(
        s11, 1.35,
        [
            ("Étape 1 : Données", "800 pages Train / 200 pages Test (DocLayNet v1.1)"),
            ("Étape 2 : Scratch CNN", "15 époques sur 2 616 crops · Cross-Entropy pondérée"),
            ("Étape 3 : Fine-Tuning", "YOLOv8s (COCO → DocLayNet 800p) · 12 époques AMP"),
            ("Étape 4 : Sélection", "Évaluation Held-Out de YOLOv8m (80k p) → Déploiement ★"),
        ],
        accent=C_BLUE,
        h=1.20,
    )
    _add_styled_table(
        s11, 0.60, 2.78, 12.13, 3.95,
        headers=["Paramètre Expérimental", "CNN 4-Blocs (From Scratch)", "YOLOv8s Fine-Tuning Local", "YOLOv8m-DocLayNet (Production ★)"],
        rows=[
            ["Données d'entraînement", "2 616 régions découpées (800p)", "800 pages complètes (multi-domaine)", "80 863 pages complètes DocLayNet"],
            ["Résolution d'entrée", "224 × 224 × 3 RGB", "896 × 896 × 3 Letterbox", "1024 × 1024 × 3 Letterbox"],
            ["Initialisation des poids", "Aléatoire Kaiming (From Scratch)", "Transfer Learning COCO (yolov8s.pt)", "Pré-entraîné DocLayNet complet"],
            ["Optimiseur & Learning Rate", "AdamW (lr = 9e-4, Cosine LR)", "AdamW (lr0 = 5e-4, Cosine LR)", "Évaluation pure sur 200p inédites"],
            ["Fonction de perte (Loss)", "Cross-Entropy pondérée par classe", "7.5·CIoU + 1.5·DFL + 0.5·BCE", "Validation IoU = 0.50 : 0.95"],
            ["Taille de batch & Précision", "Batch 32 · FP32 (RTX 3060 6 Go)", "Batch 4 · Mixed Precision AMP FP16", "Batch 4 · Inférence CUDA FP16/FP32"],
            ["Paramètres du modèle", f"{cnn_m['total_parameters']:,}".replace(",", " "), f"{yolo_ft['parameters']:,}".replace(",", " "), f"{yolo_prod['parameters']:,}".replace(",", " ")],
        ],
        col_Fractions=[0.24, 0.25, 0.25, 0.26],
        font_size=9.5,
        highlight_row=None,
    )

    # ------------------------------------------------------------------
    # SLIDE 12: RÉSULTATS D'ENTRAÎNEMENT & COMPARAISON 3 NIVEAUX
    # ------------------------------------------------------------------
    s12 = prs.slides.add_slide(blank)
    _add_header_and_footer(s12, 12, "Résultats d'Entraînement", "Courbes d'apprentissage réelles et progression des 3 modèles évalués")
    _add_card(s12, 0.60, 1.32, 12.13, 3.15, fill_color=C_WHITE)
    _add_picture_fitted(s12, figs / "fig05_training_curves_fr.png", 0.72, 1.38, 11.88, 3.02)

    _add_card(s12, 0.60, 4.60, 5.85, 2.28, fill_color=C_WHITE)
    _add_picture_fitted(s12, figs / "fig06_three_model_comparison_fr.png", 0.68, 4.65, 5.68, 2.18)

    _add_styled_table(
        s12, 6.62, 4.62, 6.11, 2.24,
        headers=["Modèle évalué", "Tâche", "Score Clé", "Statut dans StudyLens"],
        rows=[
            ["1. StudyLensRegionCNN", "Classif. Crops", f"{cnn_acc_pct} Acc", "Option Commutable + Grad-CAM"],
            ["2. YOLOv8s Fine-Tuné", "Détection 800p", f"{ft_map_pct} mAP@50", "Validation Transfer Learning"],
            ["3. YOLOv8m-DocLayNet ★", "Détection 80k p", f"{prod_map50_pct} mAP@50", "Moteur par Défaut Recommandé"],
        ],
        col_Fractions=[0.31, 0.20, 0.19, 0.30],
        font_size=9.0,
        highlight_row=2,
    )

    # ------------------------------------------------------------------
    # SLIDE 13: ÉVALUATION QUANTITATIVE (MATRICE DE CONFUSION & PAR CLASSE)
    # ------------------------------------------------------------------
    s13 = prs.slides.add_slide(blank)
    _add_header_and_footer(s13, 13, "Évaluation Quantitative", "Performance de YOLOv8m-DocLayNet sur 200 pages de test inédites")
    _add_card(s13, 0.60, 1.32, 5.85, 5.52, fill_color=C_WHITE)
    _add_picture_fitted(s13, figs / "fig07_confusion_matrix_fr.png", 0.68, 1.40, 5.68, 5.36)

    _add_kpi_box(s13, 6.62, 1.32, 1.95, 0.92, prod_map50_pct, "mAP@50 Global", C_EMERALD)
    _add_kpi_box(s13, 8.68, 1.32, 1.95, 0.92, prod_map95_pct, "mAP@50:95 Strict", C_BLUE)
    _add_kpi_box(s13, 10.74, 1.32, 1.99, 0.92, prod_f1_pct, "F1-Score Moyen", C_INDIGO)

    cls_rows = []
    for item in yolo_prod["per_class"]:
        cname = FR_CLASS_LABELS.get(item["class_name"], item["class_name"])
        cls_rows.append([
            cname,
            f"{item['precision']*100:.1f}%",
            f"{item['recall']*100:.1f}%",
            f"{item['map50']*100:.1f}%",
            str(item["support"]),
        ])
    _add_styled_table(
        s13, 6.62, 2.36, 6.11, 4.48,
        headers=["Classe DocLayNet", "Précision", "Rappel", "AP@50", "Support"],
        rows=cls_rows,
        col_Fractions=[0.32, 0.17, 0.17, 0.18, 0.16],
        font_size=8.5,
    )

    # ------------------------------------------------------------------
    # SLIDE 14: ANALYSE QUALITATIVE (GROUND TRUTH VS PREDICTIONS)
    # ------------------------------------------------------------------
    s14 = prs.slides.add_slide(blank)
    _add_header_and_footer(s14, 14, "Analyse Qualitative", "Comparaison directe : Vérité terrain vs Segmentation CNN sur pages complexes")
    _add_card(s14, 0.60, 1.34, 8.20, 5.48, fill_color=C_WHITE)
    _add_picture_fitted(s14, figs / "fig08_gt_vs_pred_comparison_fr.png", 0.70, 1.42, 8.00, 5.32)

    _add_card(
        s14, 8.98, 1.34, 3.75, 5.48,
        title="Observations visuelles clés",
        lines=[
            "• Fidélité géométrique élevée : les boîtes prédites épousent précisément les contours des tableaux financiers et des blocs multi-colonnes.",
            "",
            "• Séparation nette des structures : les en-têtes (Page-header), titres de section et paragraphes adjacents ne fusionnent pas.",
            "",
            "• Robustesse sur tableaux sans filets : grâce aux caractéristiques visuelles apprises sur 80 863 pages, le réseau détecte les tableaux alignés par espaces blancs aussi bien que les tableaux quadrillés.",
            "",
            "• Scores de confiance calibrés (> 85% sur les structures franches), idéaux pour le filtrage interactif dans StudyLens.",
        ],
        accent_color=C_EMERALD,
        title_size=12.8,
        body_size=9.9,
    )

    # ------------------------------------------------------------------
    # SLIDE 15: APPLICATION WEB STUDYLENS & CHANGEMENT DE MODÈLE
    # ------------------------------------------------------------------
    s15 = prs.slides.add_slide(blank)
    _add_header_and_footer(s15, 15, "Application Web StudyLens", "Explorateur visuel PDF et sélection interactive du meilleur modèle CNN")
    _add_card(s15, 0.60, 1.34, 7.95, 5.48, fill_color=C_WHITE)
    _add_picture_fitted(s15, assets / "ui_overview.png", 0.70, 1.44, 7.75, 5.28)

    _add_card(
        s15, 8.72, 1.34, 4.01, 5.48,
        title="Fonctionnalités en production",
        lines=[
            "1. Bascule de Modèle en 1 Clic :",
            "   • ★ YOLOv8m-DocLayNet (Recommandé · 94% mAP)",
            "   • Custom 4-Block CNN (Scratch · 75% Acc)",
            "   • Hybrid Dual-CNN Ensemble",
            "   Ré-analyse instantanée du PDF ouvert pour comparer les modèles en direct.",
            "",
            "2. Sommaire Visuel Auto-Généré :",
            "   Construit automatiquement à partir des régions Title et Section-header détectées par le CNN.",
            "",
            "3. Calque SVG & Curseur de Confiance :",
            "   Filtrage temps réel (20%–90%), zoom fluide et export structuré JSON / Markdown.",
        ],
        accent_color=C_BLUE,
        title_size=12.5,
        body_size=9.6,
    )

    # ------------------------------------------------------------------
    # SLIDE 16: RECHERCHE PAR TYPE, SAUT DIRECT & GRAD-CAM LIVE
    # ------------------------------------------------------------------
    s16 = prs.slides.add_slide(blank)
    _add_header_and_footer(s16, 16, "Indexation & Explicabilité", "Filtrage par type de contenu, saut direct à la page et Grad-CAM en direct")
    _add_card(s16, 0.60, 1.34, 7.55, 2.66, fill_color=C_WHITE)
    _add_picture_fitted(s16, assets / "ui_tables_figures.png", 0.68, 1.40, 7.39, 2.54)

    _add_card(s16, 0.60, 4.14, 7.55, 2.68, fill_color=C_WHITE)
    _add_picture_fitted(s16, assets / "ui_custom_cnn_gradcam.png", 0.68, 4.20, 7.39, 2.56)

    _add_card(
        s16, 8.32, 1.34, 4.41, 5.48,
        title="Du filtre visuel à l'explicabilité CNN",
        lines=[
            "• Galerie Visuelle par Catégorie (Haut) :",
            "  Un clic sur « Table » ou « Figure » isole tous les tableaux ou schémas du PDF sous forme de vignettes haute netteté.",
            "",
            "• Recherche Plein-Texte FTS5 & Saut Direct :",
            "  Recherche BM25 combinée au filtre de catégorie. Le bouton « Page N » navigue immédiatement vers la page cible et entoure la région d'un halo jaune animé.",
            "",
            "• Inspecteur Grad-CAM Intégré (Bas) :",
            "  Un clic sur le badge « CNN » exécute notre réseau 4-blocs StudyLensRegionCNN sur la vignette, affiche la carte thermique Grad-CAM et compare ses probabilités Softmax à YOLOv8m.",
        ],
        accent_color=C_AMBER,
        title_size=12.2,
        body_size=9.5,
    )

    # ------------------------------------------------------------------
    # SLIDE 17: LIMITES ET PERSPECTIVES
    # ------------------------------------------------------------------
    s17 = prs.slides.add_slide(blank)
    _add_header_and_footer(s17, 17, "Limites et Perspectives", "Analyse critique honnête et pistes d'évolution")
    _add_card(
        s17, 0.60, 1.38, 5.95, 5.42,
        title="Limites identifiées lors de nos expériences",
        lines=[
            f"• Limite du CNN sur crops isolés ({cnn_acc_pct}) : sans coordonnées globales dans la page, les paragraphes courts et les légendes restent visuellement proches (F1 Légende = {cnn_m['per_class']['Caption']['f1']*100:.1f}%).",
            "",
            "• Segmentation morphologique en mode Custom CNN pur : efficace sur mises en page aérées, mais peut fusionner deux colonnes très serrées (d'où la recommandation de YOLOv8m par défaut).",
            "",
            "• Formules mathématiques en ligne (inline) : DocLayNet annote principalement les équations hors-ligne centrées ; les symboles isolés au sein d'une phrase restent inclus dans Paragraph.",
            "",
            "• Scans très dégradés ou écriture manuscrite : la qualité de l'indexation texte dépend alors de Tesseract OCR.",
        ],
        accent_color=C_AMBER,
        fill_color=C_WHITE,
        title_size=13.5,
        body_size=10.3,
    )
    _add_card(
        s17, 6.78, 1.38, 5.95, 5.42,
        title="Améliorations & Perspectives futures",
        lines=[
            "• Injection multimodale de coordonnées dans StudyLensRegionCNN : concaténer le vecteur [x1/W, y1/H, w/W, h/H] aux 256 caractéristiques convolutives avant la couche Dense pour lever l'ambiguïté Titre / Légende.",
            "",
            "• Reconnaissance interne des tableaux (Table Structure Recognition) : convertir automatiquement chaque vignette Table détectée en tableau structuré HTML / Excel / LaTeX.",
            "",
            "• Extensions pédagogiques StudyLens :",
            "  - Assistant RAG multimodal ancré sur les régions visuelles avec citations cliquables [Page X · Tableau Y].",
            "  - Génération automatique de Flashcards et de Quiz QCM à partir des sections et figures clés du cours.",
        ],
        accent_color=C_EMERALD,
        fill_color=C_WHITE,
        title_size=13.5,
        body_size=10.3,
    )

    # ------------------------------------------------------------------
    # SLIDE 18: CONCLUSION
    # ------------------------------------------------------------------
    s18 = prs.slides.add_slide(blank)
    _add_header_and_footer(s18, 18, "Conclusion", "Synthèse des apports techniques et expérimentaux de StudyLens")
    conc_cards = [
        ("Ce que nous avons réalisé", [
            "Une plateforme complète, testée et conteneurisée répondant à 100% au cahier des charges du Sujet 9 EMSI.",
            "",
            "Intégration conjointe de notre CNN 4-blocs personnalisé (avec Grad-CAM live) et du détecteur multi-échelle YOLOv8m-DocLayNet, commutables en 1 clic dans l'interface."
        ], C_EMERALD),
        ("Ce que démontrent nos mesures", [
            f"Sur données officielles IBM DocLayNet v1.1 : passage de {cnn_acc_pct} d'exactitude sur crops isolés à {ft_map_pct} mAP@50 en Fine-Tuning local (800p), puis {prod_map50_pct} mAP@50 avec le modèle complet.",
            "",
            f"Inférence temps réel à {prod_ms}/page sur GPU mobile RTX 3060, validée par une suite automatisée Pytest, Vitest et Playwright."
        ], C_BLUE),
        ("Impact pratique & Réutilisabilité", [
            "Tout document PDF (article de recherche, polycopié de cours, rapport financier, document scanné) devient immédiatement explorable par Tableaux, Figures, Formules et Titres.",
            "",
            "Architecture modulaire open-source prête à accueillir des briques RAG multimodales."
        ], C_INDIGO),
    ]
    for i, (ct, cl, cc) in enumerate(conc_cards):
        _add_card(s18, 0.60 + i * 4.10, 1.45, 3.93, 4.45, title=ct, lines=cl, accent_color=cc, title_size=13.5, body_size=10.5)

    _add_card(
        s18, 0.60, 6.12, 12.13, 0.72,
        lines=["Code source, poids du CNN personnalisé, notebook exécuté et lancement en une commande (./start.sh) disponibles sur le dépôt GitHub du projet."],
        fill_color=C_BLUE_SOFT,
        border_color=C_BLUE,
        body_color=C_PRIMARY,
        body_size=11,
    )

    # ------------------------------------------------------------------
    # SLIDE 19: RÉFÉRENCES SCIENTIFIQUES
    # ------------------------------------------------------------------
    s19 = prs.slides.add_slide(blank)
    _add_header_and_footer(s19, 19, "Références Scientifiques", "Bibliographie académique et modèles de référence")
    refs = [
        "[1]  Pfitzmann, B., Auer, C., Dolfi, M., Nassar, A. S., & Staar, P. W. (2022). DocLayNet: A Large Human-Annotated Dataset for Document-Layout Segmentation. Proceedings of the 28th ACM SIGKDD Conference on Knowledge Discovery and Data Mining (KDD '22), pp. 3743–3751.",
        "[2]  Zhong, X., Tang, J., & Yepes, A. J. (2019). PubLayNet: Largest Dataset Ever for Document Layout Analysis. IEEE International Conference on Document Analysis and Recognition (ICDAR), pp. 1015–1022.",
        "[3]  Lin, T.-Y., Dollár, P., Girshick, R., He, K., Hariharan, B., & Belongie, S. (2017). Feature Pyramid Networks for Object Detection. IEEE Conference on Computer Vision and Pattern Recognition (CVPR), pp. 2117–2125.",
        "[4]  He, K., Zhang, X., Ren, S., & Sun, J. (2016). Deep Residual Learning for Image Recognition. IEEE Conference on Computer Vision and Pattern Recognition (CVPR), pp. 770–778.",
        "[5]  Selvaraju, R. R., Cogswell, M., Das, A., Vedantam, R., Parikh, D., & Batra, D. (2017). Grad-CAM: Visual Explanations from Deep Networks via Gradient-based Localization. IEEE International Conference on Computer Vision (ICCV), pp. 618–626.",
        "[6]  Jocher, G., Chaurasia, A., & Qiu, J. (2023). Ultralytics YOLOv8 Architecture & Anchor-Free Decoupled Detection; Han, T. (2024). YOLO-DocLayNet Pretrained Document Layout Checkpoints.",
    ]
    _add_card(
        s19, 0.60, 1.35, 12.13, 4.68,
        title="Publications scientifiques et ressources utilisées",
        lines=refs,
        accent_color=C_PRIMARY,
        title_size=13,
        body_size=10.0,
    )
    banner = s19.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.60), Inches(6.18), Inches(12.13), Inches(0.72))
    banner.adjustments[0] = 0.08
    banner.fill.solid()
    banner.fill.fore_color.rgb = C_NAVY
    banner.line.fill.background()
    _add_textbox(
        s19, 0.60, 6.32, 12.13, 0.44,
        "Merci de votre attention  ·  Place aux Questions & à la Démonstration Live de StudyLens",
        size=14, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER,
    )

    out_pptx.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_pptx))
    print(f"[presentation] Saved {out_pptx} ({out_pptx.stat().st_size / 1e6:.2f} MB)")

    # Render all 19 slides to PNG via LibreOffice + pdftoppm for visual QA
    shutil.rmtree(renders_dir, ignore_errors=True)
    renders_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "libreoffice",
            "--headless",
            "--convert-to",
            "pdf",
            "--outdir",
            str(renders_dir),
            str(out_pptx),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    pdf_out = renders_dir / "StudyLens_Soutenance_EMSI.pdf"
    subprocess.run(
        [
            "pdftoppm",
            "-png",
            "-r",
            "140",
            str(pdf_out),
            str(renders_dir / "slide"),
        ],
        check=True,
    )
    pngs = sorted(renders_dir.glob("slide*.png"))
    print(f"[presentation] Rendered {len(pngs)} slide PNGs in {renders_dir}")
    return out_pptx


if __name__ == "__main__":
    build_french_defense_pptx()
