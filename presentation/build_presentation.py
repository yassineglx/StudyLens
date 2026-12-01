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

# Executive Academic Defense Palette
C_NAVY = RGBColor(15, 23, 42)         # #0F172A
C_NAVY_CARD = RGBColor(30, 41, 59)    # #1E293B
C_BG = RGBColor(248, 250, 252)        # #F8FAFC
C_WHITE = RGBColor(255, 255, 255)     # #FFFFFF
C_BORDER = RGBColor(203, 213, 225)    # #CBD5E1
C_PRIMARY = RGBColor(30, 64, 175)     # #1E40AF
C_BLUE = RGBColor(37, 99, 235)        # #2563EB
C_BLUE_SOFT = RGBColor(239, 246, 255) # #EFF6FF
C_INDIGO = RGBColor(79, 70, 229)      # #4F46E5
C_EMERALD = RGBColor(5, 150, 105)     # #059669
C_EMERALD_SOFT = RGBColor(236, 253, 245)
C_AMBER = RGBColor(217, 119, 6)       # #D97706
C_ROSE = RGBColor(225, 29, 72)        # #E11D48
C_TEXT = RGBColor(15, 23, 42)         # #0F172A
C_BODY = RGBColor(51, 65, 85)         # #334155
C_MUTED = RGBColor(100, 116, 139)     # #64748B
C_CODE_BG = RGBColor(15, 23, 42)      # #0F172A
C_CODE_FG = RGBColor(226, 232, 240)   # #E2E8F0

FONT_SANS = "DejaVu Sans"
FONT_MONO = "DejaVu Sans Mono"
TOTAL_SLIDES = 20

FR_CLASS_LABELS = {
    "Caption": "Légende",
    "Footnote": "Note de bas p.",
    "Formula": "Formule math.",
    "List-item": "Élément de liste",
    "Page-footer": "Pied de page",
    "Page-header": "En-tête de page",
    "Picture": "Figure / Image",
    "Section-header": "Titre de section",
    "Table": "Tableau",
    "Text": "Paragraphe",
    "Title": "Titre principal",
}


def _fmt_fr(val: float, decimals: int = 1) -> str:
    return f"{val:.{decimals}f}".replace(".", ",")


def _set_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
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
    tf.margin_left = Inches(0.02)
    tf.margin_right = Inches(0.02)
    tf.margin_top = Inches(0.01)
    tf.margin_bottom = Inches(0.01)
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = font
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color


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
    body_color: RGBColor = C_BODY,
    title_size: float = 14.0,
    body_size: float = 11.4,
    para_space: float = 5.0,
    font: str = FONT_SANS,
) -> None:
    rect = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    rect.adjustments[0] = 0.04
    rect.fill.solid()
    rect.fill.fore_color.rgb = fill_color
    rect.line.color.rgb = border_color
    rect.line.width = Pt(1.1)

    if accent_color is not None:
        bar = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE,
            Inches(x),
            Inches(y + 0.08),
            Inches(0.075),
            Inches(max(0.18, h - 0.16)),
        )
        bar.fill.solid()
        bar.fill.fore_color.rgb = accent_color
        bar.line.fill.background()

    pad_x = 0.20 if accent_color else 0.15
    tb = slide.shapes.add_textbox(
        Inches(x + pad_x),
        Inches(y + 0.12),
        Inches(w - pad_x - 0.14),
        Inches(h - 0.22),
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
        p.space_after = Pt(6)
        r = p.add_run()
        r.text = title
        r.font.name = font
        r.font.size = Pt(title_size)
        r.font.bold = True
        r.font.color.rgb = title_color

    for ln in lines or []:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.space_after = Pt(para_space)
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
        0.28,
        10.5,
        0.28,
        f"{slide_num:02d}  ·  {section_tag.upper()}",
        size=10.5,
        bold=True,
        color=C_BLUE,
    )
    _add_textbox(
        slide,
        0.60,
        0.54,
        12.13,
        0.50,
        title,
        size=21.5,
        bold=True,
        color=C_TEXT,
    )
    rule = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.60), Inches(1.10), Inches(12.13), Inches(0.025)
    )
    rule.fill.solid()
    rule.fill.fore_color.rgb = C_BORDER
    rule.line.fill.background()

    _add_textbox(
        slide,
        0.60,
        7.08,
        9.5,
        0.28,
        "EMSI  ·  5IIR-DDSI  ·  Sujet 9 : Compréhension Visuelle & Indexation Automatique de Documents PDF (StudyLens)",
        size=9.0,
        color=C_MUTED,
    )
    _add_textbox(
        slide,
        11.6,
        7.08,
        1.13,
        0.28,
        f"{slide_num} / {TOTAL_SLIDES}",
        size=9.5,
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
    border_color: RGBColor = C_BORDER,
    caption_color: RGBColor = C_BODY,
) -> None:
    box = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    box.adjustments[0] = 0.06
    box.fill.solid()
    box.fill.fore_color.rgb = fill_color
    box.line.color.rgb = border_color
    box.line.width = Pt(1.1)

    _add_textbox(
        slide,
        x + 0.08,
        y + 0.08,
        w - 0.16,
        h * 0.52,
        big_val,
        size=20.5,
        bold=True,
        color=val_color,
        align=PP_ALIGN.CENTER,
    )
    _add_textbox(
        slide,
        x + 0.06,
        y + h * 0.55,
        w - 0.12,
        h * 0.40,
        caption,
        size=9.6,
        bold=True,
        color=caption_color,
        align=PP_ALIGN.CENTER,
    )


def _add_step_chain(
    slide,
    y: float,
    steps: list[tuple[str, str]],
    accent: RGBColor = C_BLUE,
    h: float = 1.25,
) -> None:
    n = len(steps)
    total_w = 12.13
    gap = 0.24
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
        card.line.width = Pt(1.4)

        badge = slide.shapes.add_shape(
            MSO_SHAPE.OVAL,
            Inches(bx + 0.10),
            Inches(y + 0.10),
            Inches(0.30),
            Inches(0.30),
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
        r_b.font.size = Pt(9.8)
        r_b.font.bold = True
        r_b.font.color.rgb = C_WHITE

        _add_textbox(
            slide,
            bx + 0.45,
            y + 0.09,
            box_w - 0.52,
            0.34,
            st_title,
            size=11.0,
            bold=True,
            color=C_TEXT,
        )
        _add_textbox(
            slide,
            bx + 0.11,
            y + 0.46,
            box_w - 0.22,
            h - 0.52,
            st_desc,
            size=9.8,
            color=C_BODY,
        )

        if i < n - 1:
            arrow = slide.shapes.add_shape(
                MSO_SHAPE.RIGHT_ARROW,
                Inches(bx + box_w + 0.04),
                Inches(y + h / 2.0 - 0.09),
                Inches(gap - 0.08),
                Inches(0.18),
            )
            arrow.fill.solid()
            arrow.fill.fore_color.rgb = accent
            arrow.line.fill.background()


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
    col_fractions: list[float],
    font_size: float = 9.8,
    highlight_row: int | None = None,
) -> None:
    n_rows = len(rows) + 1
    n_cols = len(headers)
    shape = slide.shapes.add_table(
        n_rows, n_cols, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    tbl = shape.table
    for c_i, frac in enumerate(col_fractions):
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

    cnn_acc_fr = f"{_fmt_fr(cnn_m['best_val_accuracy'] * 100)} %"
    cnn_f1_fr = f"{_fmt_fr(cnn_m['macro_f1'] * 100)} %"
    ft_map_fr = f"{_fmt_fr(yolo_ft['best_map50'] * 100)} %"
    prod_map50_fr = f"{_fmt_fr(yolo_prod['map50'] * 100)} %"
    prod_map95_fr = f"{_fmt_fr(yolo_prod['map50_95'] * 100)} %"
    prod_f1_fr = f"{_fmt_fr(yolo_prod['macro_f1'] * 100)} %"
    prod_ms_fr = f"{_fmt_fr(yolo_prod['ms_per_page'])} ms"
    total_test_inst = sum(ds["test_class_counts"].values())

    # ==================================================================
    # SLIDE 1: EXECUTIVE INSTITUTIONAL COVER SLIDE
    # ==================================================================
    s1 = prs.slides.add_slide(blank)
    _set_bg(s1, C_BG)

    # Top Institutional Navy Header Banner
    top_bar = s1.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.74)
    )
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = C_NAVY
    top_bar.line.fill.background()

    accent_strip = s1.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0), Inches(0.74), Inches(13.333), Inches(0.05)
    )
    accent_strip.fill.solid()
    accent_strip.fill.fore_color.rgb = C_BLUE
    accent_strip.line.fill.background()

    _add_textbox(
        s1,
        0.60,
        0.19,
        7.8,
        0.36,
        "ÉCOLE MAROCAINE DES SCIENCES DE L'INGÉNIEUR (EMSI)  ·  DÉPARTEMENT IIR",
        size=11.0,
        bold=True,
        color=C_WHITE,
    )
    _add_textbox(
        s1,
        8.50,
        0.19,
        4.23,
        0.36,
        "5IIR — FILIÈRE DDSI  |  2026 – 2027",
        size=10.5,
        bold=True,
        color=RGBColor(147, 197, 253),
        align=PP_ALIGN.RIGHT,
    )

    # Subject Pill Badge
    pill = s1.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.60), Inches(0.98), Inches(4.45), Inches(0.36)
    )
    pill.adjustments[0] = 0.5
    pill.fill.solid()
    pill.fill.fore_color.rgb = C_BLUE_SOFT
    pill.line.color.rgb = C_BLUE
    pill.line.width = Pt(1.0)
    _add_textbox(
        s1,
        0.72,
        1.03,
        4.20,
        0.28,
        "PROJET DE DEEP LEARNING  ·  SUJET OFFICIEL N° 9",
        size=9.8,
        bold=True,
        color=C_PRIMARY,
    )

    # Main Title & StudyLens Subtitle
    _add_textbox(
        s1,
        0.60,
        1.42,
        12.13,
        1.05,
        "Application de compréhension visuelle et d'indexation automatique de documents PDF",
        size=25.5,
        bold=True,
        color=C_NAVY,
    )
    _add_textbox(
        s1,
        0.60,
        2.50,
        12.13,
        0.55,
        "StudyLens — Architecture convolutive hybride (CNN 4-blocs personnalisé & YOLOv8m-DocLayNet) pour la segmentation structurelle, la recherche par type de contenu et la navigation directe aux pages.",
        size=12.0,
        color=C_BODY,
    )

    # 4-Stage Real Visual Showcase Strip (inspired by EMSI Reference Cover)
    showcase_card = s1.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.60), Inches(3.15), Inches(12.13), Inches(2.68)
    )
    showcase_card.adjustments[0] = 0.03
    showcase_card.fill.solid()
    showcase_card.fill.fore_color.rgb = C_WHITE
    showcase_card.line.color.rgb = C_BORDER
    showcase_card.line.width = Pt(1.2)
    _add_picture_fitted(
        s1, figs / "fig00_cover_showcase.png", 0.72, 3.23, 11.89, 2.52
    )

    # Bottom Presenter Metadata Card + 3 Headline KPI Cards
    _add_card(
        s1,
        0.60,
        6.00,
        6.15,
        1.20,
        title="PRÉSENTÉ PAR & ENCADREMENT PÉDAGOGIQUE",
        lines=[
            "Réalisé par :  [Nom & Prénom Étudiant 1]  ·  [Nom & Prénom Étudiant 2]",
            "Encadré par :  [Pr. Nom de l'Encadrant]  —  Module Deep Learning (5IIR-DDSI)",
        ],
        fill_color=C_WHITE,
        border_color=C_BORDER,
        accent_color=C_PRIMARY,
        title_color=C_PRIMARY,
        body_color=C_TEXT,
        title_size=10.5,
        body_size=10.8,
        para_space=3.0,
    )
    _add_kpi_box(
        s1, 6.95, 6.00, 1.85, 1.20, prod_map50_fr, "mAP@50 Validation", val_color=C_EMERALD
    )
    _add_kpi_box(
        s1, 8.92, 6.00, 1.85, 1.20, "2 Modèles", "CNN Commutables", val_color=C_BLUE
    )
    _add_kpi_box(
        s1, 10.88, 6.00, 1.85, 1.20, prod_ms_fr, "Inférence RTX 3060", val_color=C_AMBER
    )

    # ==================================================================
    # SLIDE 2: INTRODUCTION & CONTEXTE
    # ==================================================================
    s2 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s2, 2, "Introduction", "Analyser visuellement les documents PDF comme des images"
    )
    cards_s2 = [
        (
            "Vision spatiale vs Extraction textuelle brute",
            [
                "Un document PDF stocke des coordonnées de caractères isolés sans balisage structurel explicite.",
                "Convertir chaque page en image RGB (150 DPI) préserve les colonnes, l'alignement des tableaux, les figures scientifiques et la hiérarchie typographique.",
            ],
            C_BLUE,
        ),
        (
            "Segmentation et classification par CNN",
            [
                "Les réseaux de neurones convolutifs prédisent simultanément les boîtes englobantes [x1, y1, x2, y2] et la classe sémantique.",
                "Identification automatique des Titres, Paragraphes, Tableaux, Figures, Listes, Formules mathématiques et Légendes.",
            ],
            C_INDIGO,
        ),
        (
            "Double moteur CNN interactif et commutable",
            [
                "Démarche comparative combinant un classifieur CNN à 4 blocs conçu de zéro et un détecteur multi-échelle YOLOv8.",
                "L'utilisateur sélectionne et compare en un clic le modèle optimal (YOLOv8m-DocLayNet ★) directement dans l'interface.",
            ],
            C_EMERALD,
        ),
        (
            "Indexation visuelle et navigation directe",
            [
                "Chaque région localisée est découpée en vignette haute résolution, extraite en texte (avec secours OCR Tesseract) et indexée sous SQLite FTS5.",
                "Filtrage instantané par catégorie et saut direct vers la page et la zone exactes.",
            ],
            C_AMBER,
        ),
    ]
    for i, (ct, cl, acc) in enumerate(cards_s2):
        cx = 0.60 + (i % 2) * 6.15
        cy = 1.32 + (i // 2) * 2.12
        _add_card(
            s2, cx, cy, 5.98, 1.96, title=ct, lines=cl, accent_color=acc, title_size=14.2, body_size=11.4
        )

    _add_kpi_box(s2, 0.60, 5.66, 2.90, 1.18, "11 → 7", "Classes DocLayNet → Catégories UI", C_INDIGO)
    _add_kpi_box(s2, 3.68, 5.66, 2.90, 1.18, f"{cnn_m['total_parameters']:,}".replace(",", " "), "Paramètres (CNN 4-Blocs)", C_BLUE)
    _add_kpi_box(s2, 6.76, 5.66, 2.90, 1.18, "25,9 M", "Paramètres (YOLOv8m)", C_EMERALD)
    _add_kpi_box(s2, 9.83, 5.66, 2.90, 1.18, prod_map50_fr, "Précision mAP@50 (Test)", C_AMBER)

    # ==================================================================
    # SLIDE 3: PLAN DE LA PRÉSENTATION (SOMMAIRE STRUCTURÉ)
    # ==================================================================
    s3 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s3, 3, "Plan de la Présentation", "Articulation scientifique et technique de la soutenance"
    )
    plan_sections = [
        (
            "01  ·  Problématique & Objectifs",
            "Diapositives 02 – 04",
            "Limites du traitement textuel linéaire, défis visuels des documents hétérogènes et cahier des charges du Sujet 9.",
            C_BLUE,
        ),
        (
            "02  ·  Architecture & Ingénierie Logicielle",
            "Diapositives 05 – 06",
            "Conception globale Offline / Online, architecture modulaire (FastAPI, SQLite FTS5, React 19) et conteneurisation Docker.",
            C_INDIGO,
        ),
        (
            "03  ·  Données DocLayNet & Prétraitement",
            "Diapositives 07 – 09",
            "Corpus officiel IBM DocLayNet v1.1 (80 863 pages), stratification multi-domaine (800 / 200 pages) et rendu matriciel PyMuPDF + OCR.",
            C_EMERALD,
        ),
        (
            "04  ·  Modélisation Convolutive (Double CNN)",
            "Diapositives 10 – 12",
            "Classifieur StudyLensRegionCNN entraîné de zéro (Grad-CAM), détection multi-échelle YOLOv8m (PAN-FPN) et protocole Transfer Learning.",
            C_PRIMARY,
        ),
        (
            "05  ·  Résultats & Évaluation Quantitative",
            "Diapositives 13 – 15",
            "Courbes d'apprentissage sur GPU RTX 3060, progression des trois modèles, matrice de confusion normalisée et analyse qualitative.",
            C_AMBER,
        ),
        (
            "06  ·  Application StudyLens, Limites & Bilan",
            "Diapositives 16 – 20",
            "Sélection interactive du modèle en direct, recherche visuelle par type, limites critiques, perspectives RAG et bibliographie.",
            C_ROSE,
        ),
    ]
    for idx, (pt, prange, pdesc, pcol) in enumerate(plan_sections):
        col = idx % 2
        row = idx // 2
        px = 0.60 + col * 6.15
        py = 1.35 + row * 1.84
        _add_card(
            s3,
            px,
            py,
            5.98,
            1.66,
            title=f"{pt}   [{prange}]",
            lines=[pdesc],
            accent_color=pcol,
            title_color=pcol,
            body_color=C_BODY,
            title_size=13.2,
            body_size=11.2,
        )

    # ==================================================================
    # SLIDE 4: PROBLÉMATIQUE ET OBJECTIFS
    # ==================================================================
    s4 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s4, 4, "Problématique et Objectifs", "Défis de la compréhension visuelle et objectifs du Sujet 9"
    )
    _add_card(
        s4,
        0.60,
        1.35,
        5.80,
        5.48,
        title="Verrous scientifiques et techniques",
        lines=[
            "1. Destruction de la mise en page lors de l'extraction texte :",
            "   Les articles à double colonne entremêlent leurs lignes et les tableaux perdent leur structure matricielle.",
            "",
            "2. Forte disparité d'échelle géométrique :",
            "   Une équation ou note de bas de page occupe moins de 2 % de la page contre 60 % pour un tableau complet.",
            "",
            "3. Ambiguïté locale hors contexte :",
            "   Observée isolément, une courte ligne de texte peut correspondre à un titre, une légende ou un élément de liste.",
            "",
            "4. Latence et résilience en production :",
            "   Supporter aussi bien les PDF natifs que les pages scannées tout en garantissant une réponse fluide sur GPU personnel.",
        ],
        accent_color=C_ROSE,
        title_size=15.0,
        body_size=11.0,
        para_space=3.5,
    )
    objs = [
        (
            "Objectif 1 — Pipeline de données officiel sans fuite",
            "Extraire un sous-ensemble stratifié multi-domaine depuis IBM DocLayNet v1.1 (800 pages d'entraînement, 200 pages de test indépendantes).",
        ),
        (
            "Objectif 2 — Conception et étude comparative de CNN",
            "Entraîner un CNN 4-blocs de zéro avec explicabilité Grad-CAM, valider le Transfer Learning YOLOv8s et déployer YOLOv8m-DocLayNet.",
        ),
        (
            "Objectif 3 — Indexation visuelle SQLite FTS5 & secours OCR",
            "Sauvegarder les vignettes découpées, ordonner la lecture multi-colonnes et activer automatiquement Tesseract OCR sur les zones scannées.",
        ),
        (
            "Objectif 4 — Plateforme web interactive avec choix du modèle",
            "Permettre le filtrage par type, la recherche plein-texte, le saut direct à la page et la bascule en un clic entre modèles CNN.",
        ),
    ]
    for idx, (ot, od) in enumerate(objs):
        _add_card(
            s4,
            6.60,
            1.35 + idx * 1.39,
            6.13,
            1.28,
            title=ot,
            lines=[od],
            accent_color=C_BLUE if idx % 2 == 0 else C_EMERALD,
            title_size=12.8,
            body_size=10.6,
        )

    # ==================================================================
    # SLIDE 5: ARCHITECTURE GLOBALE DU SYSTÈME
    # ==================================================================
    s5 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s5, 5, "Architecture du Système", "Pipeline global : expérimentation Offline et moteur Online multi-CNN"
    )
    _add_textbox(
        s5, 0.60, 1.25, 12.13, 0.30,
        "VOLET OFFLINE  ·  Entraînement, Transfer Learning et Évaluation Reproductible (ml/ & notebooks/)",
        size=11.5, bold=True, color=C_INDIGO,
    )
    _add_step_chain(
        s5,
        1.60,
        [
            ("DocLayNet v1.1", "800p Train + 200p Test multi-domaine"),
            ("Prétraitement", "Pages 1024² & 3 336 vignettes 224²"),
            ("CNN 4-Blocs", f"422k params · {cnn_acc_fr} Acc · Grad-CAM"),
            ("Transfer Learning", f"YOLOv8s (12 époques · {ft_map_fr} mAP)"),
            ("Modèle Production", f"YOLOv8m 69k train · {prod_map50_fr} mAP@50"),
        ],
        accent=C_INDIGO,
        h=1.32,
    )

    _add_card(
        s5,
        0.60,
        3.08,
        12.13,
        0.66,
        lines=[
            "Pont d'intégration directe  →  Les deux checkpoints (models/yolov8m-doclaynet.pt ★ et models/custom_region_cnn.pt) sont chargés par VisionEngine et commutables à chaud via l'API."
        ],
        fill_color=C_BLUE_SOFT,
        border_color=C_BLUE,
        body_color=C_PRIMARY,
        body_size=11.0,
    )

    _add_textbox(
        s5, 0.60, 3.90, 12.13, 0.30,
        "VOLET ONLINE  ·  Application Web StudyLens en Production (FastAPI + SQLite FTS5 + React 19)",
        size=11.5, bold=True, color=C_EMERALD,
    )
    _add_step_chain(
        s5,
        4.25,
        [
            ("Réception PDF", "Validation %PDF, ouverture PyMuPDF"),
            ("Rendu Image", "Pixmap 150 DPI RGB haute netteté"),
            ("Moteur CNN", "YOLOv8m ★ | Custom CNN | Hybride"),
            ("Index & OCR", "Crops PNG + Texte/Tesseract + FTS5"),
            ("Interface React", "Filtres par type, Grad-CAM & Saut"),
        ],
        accent=C_EMERALD,
        h=1.32,
    )

    _add_card(
        s5,
        0.60,
        5.75,
        5.98,
        1.12,
        title="Filtrage dynamique sans latence GPU",
        lines=[
            "Les régions détectées dès confiance ≥ 0,20 sont indexées en base, autorisant un ajustement instantané du curseur (20 %–90 %) côté client."
        ],
        accent_color=C_BLUE,
        title_size=12.0,
        body_size=10.2,
    )
    _add_card(
        s5,
        6.75,
        5.75,
        5.98,
        1.12,
        title="Ré-analyse comparative en un clic",
        lines=[
            "L'endpoint POST /api/documents/{id}/reanalyze permet de basculer un document ouvert entre le CNN 4-blocs, le mode Hybride et YOLOv8m."
        ],
        accent_color=C_EMERALD,
        title_size=12.0,
        body_size=10.2,
    )

    # ==================================================================
    # SLIDE 6: STRUCTURE DU PROJET
    # ==================================================================
    s6 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s6, 6, "Structure du Projet", "Architecture logicielle modulaire et industrialisation"
    )
    tree_lines = [
        "StudyLens/",
        "├─ backend/app/",
        "│  ├─ main.py              # FastAPI, middleware temps, santé",
        "│  ├─ vision_engine.py     # Rendu 150 DPI, YOLO/CNN, OCR",
        "│  ├─ custom_cnn_model.py  # StudyLensRegionCNN & Grad-CAM",
        "│  ├─ database.py          # SQLite WAL + recherche FTS5",
        "│  └─ routes/              # upload, reanalyze, regions, export",
        "├─ frontend/src/           # React 19 + TypeScript + Tailwind",
        "│  ├─ components/          # TopNav, PageVisionStage, GradCAM",
        "│  └─ __tests__/           # Tests unitaires Vitest",
        "├─ ml/                     # Scripts DocLayNet, CNN, figures FR",
        "├─ notebooks/              # StudyLens_CNN_Experiments.ipynb",
        "├─ models/                 # custom_region_cnn.pt & yolov8m.pt",
        "├─ presentation/           # Générateur PPTX & captures E2E",
        "└─ Dockerfile · docker-compose.yml · Makefile · start.sh",
    ]
    _add_card(
        s6,
        0.60,
        1.35,
        6.05,
        5.48,
        title="Organisation du dépôt GitHub",
        lines=tree_lines,
        fill_color=C_CODE_BG,
        border_color=C_NAVY_CARD,
        title_color=RGBColor(147, 197, 253),
        body_color=C_CODE_FG,
        title_size=13.0,
        body_size=9.8,
        para_space=3.5,
        font=FONT_MONO,
    )
    mod_cards = [
        (
            "backend/  ·  API REST & Moteur de Vision",
            "Environnement Python 3.12 isolé via uv, validation stricte des fichiers PDF, tri de lecture multi-colonnes, secours OCR automatique et suite Pytest.",
            C_BLUE,
        ),
        (
            "frontend/  ·  Explorateur Visuel Interactif",
            "Application React 19 typée : superposition vectorielle SVG des boîtes CNN, galeries visuelles de tableaux/figures, sélecteur de modèle et modale Grad-CAM.",
            C_INDIGO,
        ),
        (
            "ml/ & notebooks/  ·  Reproductibilité Expérimentale",
            "Pipeline déterministe (graine 42) sur les fichiers Parquet officiels DocLayNet v1.1, générant les métriques JSON, les graphiques français et le notebook exécuté.",
            C_EMERALD,
        ),
        (
            "Industrialisation & Accessibilité Open-Source",
            "Conteneurisation multi-étapes Docker, lanceur ./start.sh, tests navigateur Playwright et inclusion directe des poids custom_region_cnn.pt (1,7 Mo).",
            C_AMBER,
        ),
    ]
    for i, (mt, md, mc) in enumerate(mod_cards):
        _add_card(
            s6, 6.85, 1.35 + i * 1.39, 5.88, 1.28, title=mt, lines=[md], accent_color=mc, title_size=12.5, body_size=10.3
        )

    # ==================================================================
    # SLIDE 7: JEU DE DONNÉES DOCLAYNET V1.1
    # ==================================================================
    s7 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s7, 7, "Jeu de Données", "Benchmark officiel IBM DocLayNet v1.1 (Pfitzmann et al., KDD 2022)"
    )
    _add_card(s7, 0.60, 1.35, 8.20, 5.48, fill_color=C_WHITE)
    _add_picture_fitted(s7, figs / "fig01_class_distribution_fr.png", 0.70, 1.44, 8.00, 5.30)

    _add_kpi_box(s7, 8.98, 1.35, 1.82, 1.08, "80 863", "Pages DocLayNet total", C_PRIMARY)
    _add_kpi_box(s7, 10.91, 1.35, 1.82, 1.08, "800 / 200", "Split local Train / Test", C_EMERALD)
    _add_kpi_box(s7, 8.98, 2.55, 1.82, 1.08, "11", "Classes structurelles", C_INDIGO)
    _add_kpi_box(s7, 10.91, 2.55, 1.82, 1.08, f"{total_test_inst}", "Instances Test évaluées", C_AMBER)

    _add_card(
        s7,
        8.98,
        3.76,
        3.75,
        3.07,
        title="Stratification multi-domaine",
        lines=[
            "À la différence de PubLayNet (articles médicaux uniquement), DocLayNet couvre 6 domaines : finance, science, manuels, lois, brevets et appels d'offres.",
            "",
            "Notre split d'entraînement combine rapports financiers et articles scientifiques afin de garantir une représentation équilibrée des Formules (779), Tableaux (271) et Figures (370).",
        ],
        accent_color=C_BLUE,
        title_size=12.8,
        body_size=10.2,
    )

    # ==================================================================
    # SLIDE 8: EXEMPLES VISUELS ANNOTÉS
    # ==================================================================
    s8 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s8, 8, "Exemples du Dataset", "Pages réelles annotées issues de DocLayNet v1.1 (Vérité Terrain)"
    )
    _add_card(s8, 0.60, 1.35, 8.65, 5.48, fill_color=C_WHITE)
    _add_picture_fitted(s8, figs / "fig02_ground_truth_grid_fr.png", 0.70, 1.44, 8.45, 5.30)

    _add_card(
        s8,
        9.42,
        1.35,
        3.31,
        5.48,
        title="Taxonomie et correspondance UI",
        lines=[
            "Pages haute définition 1025×1025 RGB annotées au format COCO :",
            "",
            "• Title & Section-header → Title",
            "• Text → Paragraph",
            "• Table → Table",
            "• Picture → Figure",
            "• List-item → List",
            "• Formula → Formula",
            "• Caption, Footnote, Headers → Caption",
            "",
            "StudyLens conserve en base à la fois la classe fine (11 labels) et la catégorie fonctionnelle (7 filtres).",
        ],
        accent_color=C_INDIGO,
        title_size=12.8,
        body_size=10.3,
        para_space=3.5,
    )

    # ==================================================================
    # SLIDE 9: PIPELINE DE PRÉTRAITEMENT VISUEL
    # ==================================================================
    s9 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s9, 9, "Prétraitement Visuel", "Transformation d'un fichier PDF en tenseurs d'entrée convolutifs"
    )
    _add_step_chain(
        s9,
        1.34,
        [
            ("Rendu 150 DPI", "Conversion PyMuPDF en image RGB"),
            ("Letterbox 1024²", "Redimensionnement sans distorsion"),
            ("Normalisation", "Mise à l'échelle float32 ∈ [0, 1]"),
            ("Tri Multi-Colonnes", "Ordonnancement gauche → droite"),
            ("Extraction & OCR", "Texte natif ou secours Tesseract"),
        ],
        accent=C_BLUE,
        h=1.22,
    )
    _add_card(s9, 0.60, 2.74, 7.05, 4.10, fill_color=C_WHITE)
    _add_picture_fitted(s9, figs / "fig03_preprocessing_pipeline_fr.png", 0.70, 2.84, 6.85, 3.90)

    code_s9 = [
        "# backend/app/vision_engine.py",
        "pix = page.get_pixmap(dpi=150, alpha=False)",
        "preds = self.model.predict(",
        "    page_img, imgsz=1024, conf=0.20, iou=0.45",
        ")",
        "ordered = self.sort_regions_reading_order(raw, width)",
        "",
        "for reg in ordered:",
        "    x1, y1, x2, y2 = self.clamp_bbox(reg['bbox_px'], w, h)",
        "    crop = pil_page.crop((x1, y1, x2, y2))",
        "    text = page.get_text('text', clip=rect).strip()",
        "    if len(text) < 3 and is_text_region(reg):",
        "        text = pytesseract.image_to_string(crop)",
    ]
    _add_card(
        s9,
        7.82,
        2.74,
        4.91,
        4.10,
        title="Implémentation dans VisionEngine",
        lines=code_s9,
        fill_color=C_CODE_BG,
        border_color=C_NAVY_CARD,
        title_color=RGBColor(147, 197, 253),
        body_color=C_CODE_FG,
        title_size=12.0,
        body_size=9.2,
        para_space=3.0,
        font=FONT_MONO,
    )

    # ==================================================================
    # SLIDE 10: ARCHITECTURE CNN 1 (STUDYLENSREGIONCNN + GRAD-CAM)
    # ==================================================================
    s10 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s10, 10, "Architecture CNN 1 (From Scratch)", "Classifieur régional personnalisé StudyLensRegionCNN (4 blocs) et Grad-CAM"
    )
    _add_step_chain(
        s10,
        1.32,
        [
            ("Entrée Vignette", "Tenseur RGB 224×224×3"),
            ("Blocs Conv 1–2", "Conv 32/64 · BN · ReLU · Pool → 56²"),
            ("Blocs Conv 3–4", "Conv 128/256 · BN · ReLU · Pool → 14²"),
            ("Global AvgPool", " Agrégation spatiale 1×1×256"),
            ("Classifieur", "Dense(256→128) · Dropout · Softmax(7)"),
        ],
        accent=C_INDIGO,
        h=1.16,
    )
    _add_card(s10, 0.60, 2.64, 7.55, 4.20, fill_color=C_WHITE)
    _add_picture_fitted(s10, figs / "fig04_custom_cnn_gradcam_fr.png", 0.70, 2.72, 7.35, 4.04)

    _add_card(
        s10,
        8.32,
        2.64,
        4.41,
        4.20,
        title=f"Bilan architectural ({cnn_m['total_parameters']:,} paramètres)".replace(",", " "),
        lines=[
            f"• Exactitude sur jeu de validation : {cnn_acc_fr} (F1 Macro : {cnn_f1_fr}).",
            f"• Performances élevées sur les structures visuelles marquées : Formules ({_fmt_fr(cnn_m['per_class']['Formula']['f1']*100)} %), Tableaux ({_fmt_fr(cnn_m['per_class']['Table']['f1']*100)} %) et Figures ({_fmt_fr(cnn_m['per_class']['Figure']['f1']*100)} %).",
            "",
            "• Analyse Grad-CAM sur le Bloc Convolutif 4 :",
            "  - Tableaux : réponse ciblée sur les intersections de colonnes.",
            "  - Paragraphes : activation homogène sur les lignes typographiques.",
            "  - Figures : focalisation sur les contours graphiques et visuels.",
            "",
            "• Déployé en production dans StudyLens comme moteur sélectionnable et inspecteur d'explicabilité en direct.",
        ],
        accent_color=C_INDIGO,
        title_size=12.5,
        body_size=9.9,
        para_space=3.5,
    )

    # ==================================================================
    # SLIDE 11: ARCHITECTURE CNN 2 (YOLOV8M-DOCLAYNET MULTI-ÉCHELLE)
    # ==================================================================
    s11 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s11, 11, "Architecture CNN 2 (Multi-Échelle)", "Détection et segmentation pleine page par YOLOv8m-DocLayNet"
    )
    _add_step_chain(
        s11,
        1.34,
        [
            ("Page 1024×1024", "Contexte spatial global de la page"),
            ("CSPDarknet-m", "Extraction profonde par blocs C2f + SiLU"),
            ("Pyramide PAN-FPN", "Fusion multi-échelle P3 (128²) · P4 · P5 (32²)"),
            ("Tête Découplée", "Régression boîte (CIoU+DFL) & Classe (BCE)"),
            ("Filtrage NMS", "Suppression des doublons (IoU = 0,45)"),
        ],
        accent=C_EMERALD,
        h=1.28,
    )
    why_cards = [
        (
            "1. Apport du contexte spatial global",
            [
                "Un classifieur sur vignettes 224×224 ne connaît pas la position de la région dans la page, générant une confusion entre paragraphe court et légende.",
                "",
                "En traitant la page complète 1024×1024, YOLOv8 exploite le voisinage immédiat des figures et tableaux, portant l'AP@50 des Légendes à 97,1 %.",
            ],
            C_BLUE,
        ),
        (
            "2. Fusion multi-échelle PAN-FPN",
            [
                "Le niveau haute résolution P3 (128×128) préserve les détails fins nécessaires aux petites équations mathématiques et notes de bas de page.",
                "",
                "Le niveau profond P5 (32×32) dispose d'un large champ récepteur capable d'englober un tableau financier ou un graphique sur toute la largeur.",
            ],
            C_EMERALD,
        ),
        (
            "3. Efficacité de la tête Anchor-Free",
            [
                "À la différence des détecteurs à deux étages (Faster R-CNN, ~70 ms/page), l'architecture découplée prédit directement les distances aux bords.",
                "",
                f"Elle atteint {prod_map50_fr} de mAP@50 avec une latence mesurée de {prod_ms_fr}/page sur GPU mobile NVIDIA RTX 3060.",
            ],
            C_AMBER,
        ),
    ]
    for i, (wt, wl, wc) in enumerate(why_cards):
        _add_card(
            s11, 0.60 + i * 4.10, 2.82, 3.93, 3.22, title=wt, lines=wl, accent_color=wc, title_size=13.0, body_size=10.5, para_space=3.5
        )

    _add_card(
        s11,
        0.60,
        6.18,
        12.13,
        0.68,
        lines=[
            "Fonction de perte globale optimisée :   L_totale  =  7,5 · L_CIoU (géométrie boîte)  +  1,5 · L_DFL (distribution des bords)  +  0,5 · L_BCE (classification 11 classes)"
        ],
        fill_color=C_EMERALD_SOFT,
        border_color=C_EMERALD,
        body_color=C_TEXT,
        body_size=10.8,
    )

    # ==================================================================
    # SLIDE 12: PROTOCOLE D'ENTRAÎNEMENT & TRANSFER LEARNING
    # ==================================================================
    s12 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s12, 12, "Protocole Expérimental", "Environnement matériel, hyperparamètres et stratégie de Transfer Learning"
    )
    _add_step_chain(
        s12,
        1.34,
        [
            ("Split Stratifié", "800p Train / 200p Test (DocLayNet v1.1)"),
            ("CNN de Zéro", "15 époques sur 2 616 crops · AdamW"),
            ("Transfer Learning", "YOLOv8s (COCO → DocLayNet) · 12 époques"),
            ("Validation Finale", "YOLOv8m (80k p) sur les 200p inédites"),
        ],
        accent=C_BLUE,
        h=1.18,
    )
    _add_styled_table(
        s12,
        0.60,
        2.72,
        12.13,
        4.10,
        headers=[
            "Paramètre du Protocole",
            "1. CNN 4-Blocs (From Scratch)",
            "2. YOLOv8s (Transfer Learning Local)",
            "3. YOLOv8m-DocLayNet (Production ★)",
        ],
        rows=[
            ["Périmètre d'entraînement", "2 616 vignettes extraites (800 pages)", "800 pages complètes multi-domaines", "69 375 pages Train (DocLayNet 80 863 p)"],
            ["Dimensions d'entrée", "224 × 224 × 3 RGB", "896 × 896 × 3 Letterbox", "1024 × 1024 × 3 Letterbox"],
            ["Initialisation des poids", "Kaiming He (entraînement de zéro)", "Pré-entraînement COCO (yolov8s.pt)", "Checkpoint DocLayNet complet"],
            ["Optimiseur & Planification LR", "AdamW (lr = 9e-4, Cosine Annealing)", "AdamW (lr0 = 5e-4, Cosine Annealing)", "Inférence sur split Test indépendant"],
            ["Fonction objectif", "Cross-Entropy pondérée par classe", "Combinaison CIoU + DFL + BCE", "Protocole COCO IoU = 0,50 : 0,95"],
            ["Exécution matérielle", "Batch 32 · FP32 (RTX 3060 6 Go)", "Batch 4 · Précision mixte AMP FP16", f"CUDA FP16/FP32 · {prod_ms_fr}/page"],
            ["Nombre de paramètres", f"{cnn_m['total_parameters']:,}".replace(",", " "), f"{yolo_ft['parameters']:,}".replace(",", " "), f"{yolo_prod['parameters']:,}".replace(",", " ")],
        ],
        col_fractions=[0.24, 0.25, 0.25, 0.26],
        font_size=9.8,
    )

    # ==================================================================
    # SLIDE 13: RÉSULTATS D'ENTRAÎNEMENT & PROGRESSION
    # ==================================================================
    s13 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s13, 13, "Résultats d'Entraînement", "Courbes d'apprentissage sur RTX 3060 et progression des trois modèles"
    )
    _add_card(s13, 0.60, 1.32, 12.13, 3.12, fill_color=C_WHITE)
    _add_picture_fitted(s13, figs / "fig05_training_curves_fr.png", 0.72, 1.38, 11.88, 3.00)

    _add_card(s13, 0.60, 4.56, 5.75, 2.32, fill_color=C_WHITE)
    _add_picture_fitted(s13, figs / "fig06_three_model_comparison_fr.png", 0.68, 4.62, 5.58, 2.20)

    _add_styled_table(
        s13,
        6.52,
        4.58,
        6.21,
        2.28,
        headers=["Modèle Convolutif", "Tâche Visuelle", "Score Test", "Intégration StudyLens"],
        rows=[
            ["1. StudyLensRegionCNN", "Classification vignettes", f"{cnn_acc_fr} Acc", "Moteur commutable + Grad-CAM"],
            ["2. YOLOv8s Fine-Tuné", "Détection locale (800p)", f"{ft_map_fr} mAP@50", "Preuve Transfer Learning GPU"],
            ["3. YOLOv8m-DocLayNet ★", "Détection globale (69k p)", f"{prod_map50_fr} mAP@50", "Modèle par défaut recommandé"],
        ],
        col_fractions=[0.30, 0.23, 0.18, 0.29],
        font_size=9.2,
        highlight_row=2,
    )

    # ==================================================================
    # SLIDE 14: ÉVALUATION QUANTITATIVE SUR LES 200 PAGES TEST
    # ==================================================================
    s14 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s14, 14, "Évaluation Quantitative", "Performance de YOLOv8m-DocLayNet sur 200 pages de test inédites"
    )
    _add_card(s14, 0.60, 1.32, 5.85, 5.52, fill_color=C_WHITE)
    _add_picture_fitted(s14, figs / "fig07_confusion_matrix_fr.png", 0.68, 1.40, 5.68, 5.36)

    _add_kpi_box(s14, 6.62, 1.32, 1.95, 0.94, prod_map50_fr, "mAP@50 Global", C_EMERALD)
    _add_kpi_box(s14, 8.68, 1.32, 1.95, 0.94, prod_map95_fr, "mAP@50:95 Strict", C_BLUE)
    _add_kpi_box(s14, 10.74, 1.32, 1.99, 0.94, prod_f1_fr, "F1-Score Moyen", C_INDIGO)

    cls_rows = []
    for item in yolo_prod["per_class"]:
        cname = FR_CLASS_LABELS.get(item["class_name"], item["class_name"])
        cls_rows.append(
            [
                cname,
                f"{_fmt_fr(item['precision'] * 100)} %",
                f"{_fmt_fr(item['recall'] * 100)} %",
                f"{_fmt_fr(item['map50'] * 100)} %",
                str(item["support"]),
            ]
        )
    _add_styled_table(
        s14,
        6.62,
        2.38,
        6.11,
        4.46,
        headers=["Classe DocLayNet", "Précision", "Rappel", "AP@50", "Support"],
        rows=cls_rows,
        col_fractions=[0.32, 0.17, 0.17, 0.18, 0.16],
        font_size=8.8,
    )

    # ==================================================================
    # SLIDE 15: ANALYSE QUALITATIVE DES PRÉDICTIONS
    # ==================================================================
    s15 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s15, 15, "Analyse Qualitative", "Comparaison visuelle : Vérité terrain face aux prédictions CNN"
    )
    _add_card(s15, 0.60, 1.34, 8.15, 5.48, fill_color=C_WHITE)
    _add_picture_fitted(s15, figs / "fig08_gt_vs_pred_comparison_fr.png", 0.70, 1.42, 7.95, 5.32)

    _add_card(
        s15,
        8.92,
        1.34,
        3.81,
        5.48,
        title="Enseignements de l'inspection visuelle",
        lines=[
            "• Précision de délimitation : les boîtes englobantes épousent fidèlement les tableaux financiers, figures et équations hors-ligne.",
            "",
            "• Respect des gouttières multi-colonnes : aucune fusion parasite entre colonnes adjacentes sur les articles scientifiques.",
            "",
            "• Détection sans filets graphiques : le réseau identifie les tableaux structurés uniquement par alignement spatial.",
            "",
            "• Calibration des scores (> 85 % sur les structures principales), garantissant la pertinence du curseur de filtrage dans l'application.",
        ],
        accent_color=C_EMERALD,
        title_size=13.0,
        body_size=10.4,
        para_space=4.0,
    )

    # ==================================================================
    # SLIDE 16: APPLICATION WEB STUDYLENS & SÉLECTION DE MODÈLE
    # ==================================================================
    s16 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s16, 16, "Application StudyLens", "Explorateur visuel PDF et sélection interactive du meilleur modèle CNN"
    )
    _add_card(s16, 0.60, 1.34, 7.90, 5.48, fill_color=C_WHITE)
    _add_picture_fitted(s16, assets / "ui_overview.png", 0.70, 1.44, 7.70, 5.28)

    _add_card(
        s16,
        8.68,
        1.34,
        4.05,
        5.48,
        title="Architecture fonctionnelle de l'interface",
        lines=[
            "1. Sélecteur de Modèle CNN en Direct :",
            "   • ★ YOLOv8m-DocLayNet (Recommandé · 94 % mAP)",
            "   • Custom 4-Block CNN (Scratch · 75 % Acc)",
            "   • Hybrid Dual-CNN Ensemble",
            "   Ré-analyse immédiate du PDF actif afin de comparer concrètement les deux architectures.",
            "",
            "2. Sommaire Hiérarchique Automatique :",
            "   Construit dynamiquement à partir des régions Title et Section-header localisées.",
            "",
            "3. Calque Vectoriel SVG & Export :",
            "   Curseur de confiance temps réel (20 %–90 %), zoom continu et export JSON / Markdown.",
        ],
        accent_color=C_BLUE,
        title_size=12.8,
        body_size=10.0,
        para_space=3.5,
    )

    # ==================================================================
    # SLIDE 17: INDEXATION VISUELLE, RECHERCHE PAR TYPE & GRAD-CAM
    # ==================================================================
    s17 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s17, 17, "Indexation & Explicabilité", "Filtrage par type de contenu, saut direct aux pages et Grad-CAM intégré"
    )
    _add_card(s17, 0.60, 1.34, 7.50, 2.66, fill_color=C_WHITE)
    _add_picture_fitted(s17, assets / "ui_tables_figures.png", 0.68, 1.40, 7.34, 2.54)

    _add_card(s17, 0.60, 4.14, 7.50, 2.68, fill_color=C_WHITE)
    _add_picture_fitted(s17, assets / "ui_custom_cnn_gradcam.png", 0.68, 4.20, 7.34, 2.56)

    _add_card(
        s17,
        8.28,
        1.34,
        4.45,
        5.48,
        title="Exploitation de l'index visuel",
        lines=[
            "• Galerie Visuelle par Type (Haut) :",
            "  Un filtre (« Table », « Figure », « Formula ») affiche instantanément toutes les vignettes correspondantes extraites à travers le document.",
            "",
            "• Recherche Hybride FTS5 & Saut Direct :",
            "  Requête plein-texte BM25 couplée au filtre structurel. L'action « Page N » positionne le lecteur sur la page cible avec mise en évidence animée.",
            "",
            "• Inspecteur Grad-CAM Temps Réel (Bas) :",
            "  Sur chaque région, le bouton « CNN » calcule la carte d'attention du Bloc Conv 4 de StudyLensRegionCNN et confronte ses probabilités à YOLOv8m.",
        ],
        accent_color=C_AMBER,
        title_size=12.8,
        body_size=10.0,
        para_space=3.5,
    )

    # ==================================================================
    # SLIDE 18: LIMITES IDENTIFIÉES ET PERSPECTIVES
    # ==================================================================
    s18 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s18, 18, "Limites et Perspectives", "Analyse critique des résultats et feuille de route R&D"
    )
    _add_card(
        s18,
        0.60,
        1.36,
        5.95,
        5.46,
        title="Limites observées expérimentalement",
        lines=[
            f"1. Absence de contexte global sur vignettes isolées ({cnn_acc_fr}) :",
            f"   Sans coordonnées spatiales dans la page, StudyLensRegionCNN distingue plus difficilement une légende d'un paragraphe court (F1 Légende = {_fmt_fr(cnn_m['per_class']['Caption']['f1']*100)} %).",
            "",
            "2. Proximité hiérarchique Titre / Sous-titre :",
            "   La matrice de confusion montre que 10 % des Titres principaux sont classés en Titres de section (et 10 % en Paragraphes).",
            "",
            "3. Équations mathématiques intégrées au fil du texte :",
            "   Seules les formules centrées hors-ligne constituent des régions distinctes dans la norme DocLayNet.",
            "",
            "4. Documents manuscrits ou scans très bruités :",
            "   La qualité du texte indexé reste liée aux capacités optiques de Tesseract OCR.",
        ],
        accent_color=C_AMBER,
        title_size=13.8,
        body_size=10.4,
        para_space=3.2,
    )
    _add_card(
        s18,
        6.78,
        1.36,
        5.95,
        5.46,
        title="Perspectives d'évolution du projet",
        lines=[
            "1. Fusion multimodale de coordonnées dans StudyLensRegionCNN :",
            "   Concaténer le vecteur géométrique normalisé [x1/W, y1/H, w/W, h/H] aux 256 activations convolutives avant classification.",
            "",
            "2. Reconnaissance structurelle interne des tableaux :",
            "   Coupler les vignettes Table détectées à un décodeur de structure matricielle vers HTML, CSV et LaTeX.",
            "",
            "3. Extensions d'apprentissage assisté StudyLens :",
            "   • Assistant conversationnel RAG multimodal ancré sur les régions visuelles avec renvoi cliquable vers la boîte source.",
            "   • Génération automatique de fiches de révision (Flashcards) et de questionnaires d'auto-évaluation (QCM).",
        ],
        accent_color=C_EMERALD,
        title_size=13.8,
        body_size=10.4,
        para_space=3.2,
    )

    # ==================================================================
    # SLIDE 19: CONCLUSION
    # ==================================================================
    s19 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s19, 19, "Conclusion", "Bilan technique et validation expérimentale du projet StudyLens"
    )
    conc_cards = [
        (
            "1. Réalisation logicielle complète",
            [
                "Livraison d'une application web industrielle (FastAPI, SQLite FTS5, React 19, Docker) couvrant l'intégralité des exigences du Sujet 9.",
                "",
                "Intégration native des deux architectures CNN étudiées, offrant à l'utilisateur le choix interactif du meilleur modèle et l'explicabilité Grad-CAM.",
            ],
            C_EMERALD,
        ),
        (
            "2. Rigueur de la démarche Deep Learning",
            [
                f"Évaluation objective sur IBM DocLayNet v1.1 démontrant le gain apporté par la détection multi-échelle : de {cnn_acc_fr} sur vignettes isolées à {prod_map50_fr} de mAP@50 pleine page.",
                "",
                f"Exécution temps réel mesurée à {prod_ms_fr}/page sur GPU RTX 3060, validée par tests automatisés Pytest, Vitest et Playwright.",
            ],
            C_BLUE,
        ),
        (
            "3. Valeur d'usage et extensibilité",
            [
                "Transformation immédiate de documents PDF complexes ou scannés en bases de connaissances visuelles indexées par Tableaux, Figures, Formules et Titres.",
                "",
                "Socle modulaire open-source prêt pour l'intégration de briques RAG multimodales en enseignement et recherche.",
            ],
            C_INDIGO,
        ),
    ]
    for i, (ct, cl, cc) in enumerate(conc_cards):
        _add_card(
            s19, 0.60 + i * 4.10, 1.38, 3.93, 4.25, title=ct, lines=cl, accent_color=cc, title_size=13.5, body_size=10.8, para_space=4.0
        )

    _add_kpi_box(s19, 0.60, 5.82, 2.90, 1.05, f"{cnn_acc_fr} → {prod_map50_fr}", "Gain CNN Crops → Pleine Page", C_EMERALD)
    _add_kpi_box(s19, 3.68, 5.82, 2.90, 1.05, prod_ms_fr, "Temps d'inférence / page", C_BLUE)
    _add_kpi_box(s19, 6.76, 5.82, 2.90, 1.05, "3 Modes", "YOLOv8m · Custom CNN · Hybride", C_INDIGO)
    _add_kpi_box(s19, 9.83, 5.82, 2.90, 1.05, "Open-Source", "GitHub + Docker + Notebook", C_PRIMARY)

    # ==================================================================
    # SLIDE 20: RÉFÉRENCES SCIENTIFIQUES
    # ==================================================================
    s20 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s20, 20, "Références Scientifiques", "Bibliographie académique et travaux de référence"
    )
    bib_items = [
        (
            "[1] Pfitzmann, B., Auer, C., Dolfi, M., Nassar, A. S., & Staar, P. W. (2022)  —  ACM SIGKDD '22",
            "DocLayNet: A Large Human-Annotated Dataset for Document-Layout Segmentation, pp. 3743–3751.",
            C_PRIMARY,
        ),
        (
            "[2] Zhong, X., Tang, J., & Yepes, A. J. (2019)  —  IEEE ICDAR",
            "PubLayNet: Largest Dataset Ever for Document Layout Analysis, pp. 1015–1022.",
            C_BLUE,
        ),
        (
            "[3] Lin, T.-Y., Dollár, P., Girshick, R., He, K., Hariharan, B., & Belongie, S. (2017)  —  IEEE CVPR",
            "Feature Pyramid Networks for Object Detection, pp. 2117–2125.",
            C_INDIGO,
        ),
        (
            "[4] He, K., Zhang, X., Ren, S., & Sun, J. (2016)  —  IEEE CVPR",
            "Deep Residual Learning for Image Recognition, pp. 770–778.",
            C_EMERALD,
        ),
        (
            "[5] Selvaraju, R. R., Cogswell, M., Das, A., Vedantam, R., Parikh, D., & Batra, D. (2017)  —  IEEE ICCV",
            "Grad-CAM: Visual Explanations from Deep Networks via Gradient-based Localization, pp. 618–626.",
            C_AMBER,
        ),
        (
            "[6] Jocher, G., Chaurasia, A., & Qiu, J. (2023) ; Han, T. (2024)  —  Framework & Checkpoints",
            "Ultralytics YOLOv8 Anchor-Free Decoupled Architecture & YOLO-DocLayNet Document Layout Models.",
            C_ROSE,
        ),
    ]
    for idx, (b_auth, b_title, b_col) in enumerate(bib_items):
        col = idx % 2
        row = idx // 2
        bx = 0.60 + col * 6.15
        by = 1.32 + row * 1.56
        _add_card(
            s20,
            bx,
            by,
            5.98,
            1.40,
            title=b_auth,
            lines=[b_title],
            accent_color=b_col,
            title_color=C_TEXT,
            body_color=C_BODY,
            title_size=10.6,
            body_size=10.2,
            para_space=2.0,
        )

    banner = s20.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.60), Inches(6.14), Inches(12.13), Inches(0.74)
    )
    banner.adjustments[0] = 0.08
    banner.fill.solid()
    banner.fill.fore_color.rgb = C_NAVY
    banner.line.fill.background()
    _add_textbox(
        s20,
        0.60,
        6.29,
        12.13,
        0.44,
        "Merci de votre attention  ·  Place aux Questions du Jury et à la Démonstration Live de StudyLens",
        size=13.8,
        bold=True,
        color=C_WHITE,
        align=PP_ALIGN.CENTER,
    )

    out_pptx.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_pptx))
    print(f"[presentation] Saved {out_pptx} ({out_pptx.stat().st_size / 1e6:.2f} MB)")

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
