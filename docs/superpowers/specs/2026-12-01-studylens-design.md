# StudyLens — Design Specification

**Date:** 2026-12-01  
**Project Root:** `/home/yassineglx/Projects/StudyLens`  
**Official EMSI Topic (5IIR-DDSI — Sujet 9):** *Application de compréhension visuelle et d'indexation automatique de documents PDF*  

> [!IMPORTANT]
> **Scope & Deliverables**
> 1. **Production Web Application (`StudyLens` — English UI & codebase):** Upload any PDF, analyze pages as images via a multi-scale CNN detector (`YOLOv8m-DocLayNet`), visually index every structural region in SQLite + FTS5, filter/search by content type, and jump directly to the exact page and highlighted bounding box.
> 2. **Reproducible Deep Learning Pipeline & Notebook (`ml/` & `notebooks/`):** Real GPU runs on your RTX 3060 over official **IBM DocLayNet v1.1** data (custom CNN baseline from scratch + YOLOv8 Transfer Learning + held-out benchmark evaluation) generating genuine plots, Grad-CAM maps, and confusion matrices.
> 3. **Evidence-Backed Defense Presentation (`StudyLens_Soutenance_EMSI.pptx` — 100% French, 19 slides):** Modeled on your EMSI reference presentation, backed by empirical figures, real app screenshots, and peer-reviewed academic citations, visually verified slide-by-slide.
>
> *(The written academic report / rapport is deferred to a later phase per your request.)*

---

## 1. Intent and Why

Scientific articles, technical manuals, financial reports, and university lecture slides convey structure visually—through titles, multi-column paragraphs, data tables, figures, lists, and formulas. Plain PDF text extraction discards spatial layout, making it impossible to browse all figures, isolate data tables, or jump directly to visual sections.

**StudyLens** fulfills EMSI Topic 9 end-to-end by converting PDF pages into RGB images, running Convolutional Neural Networks (CNNs) to localize and classify layout regions, storing visual crops and extracted text in a searchable index, and providing instant content-type filtering with direct page navigation.

To give you **production-grade accuracy** in live demos *and* **authentic training/evaluation evidence** for the French defense slides without multi-day training:
- **Production Engine:** StudyLens deploys open-source **`yolov8m-doclaynet.pt`** (`hantian/yolo-doclaynet`, trained on all 80,863 pages of IBM's DocLayNet benchmark), achieving fast (~20–40 ms/page on RTX 3060) and highly accurate 11-class visual segmentation on arbitrary PDFs.
- **Authentic Experimental Pipeline:** Rather than fabricating fake curves, we stream a clean ~1,000-page subset (`800` train / `200` held-out validation/test pages) directly from official **`docling-project/DocLayNet-v1.1`** Parquet shards and run three fast, reproducible evaluations (~5–6 minutes total on RTX 3060):
  1. **Custom 4-Block CNN Classifier (From Scratch):** Trained on cropped regions from the 800-page train split to analyze convolutional blocks, parameter counts, Grad-CAM visual attention, and region-only classification limits.
  2. **Local YOLOv8s Transfer Learning (`yolov8s.pt` COCO → DocLayNet 800-page split):** Fine-tuned locally for 15 epochs on RTX 3060 with zero data leakage, generating genuine training loss (`box_loss`, `cls_loss`, `dfl_loss`) and `mAP@50` learning curves.
  3. **Production `YOLOv8m-DocLayNet` Benchmark (80,863-page model):** Evaluated on the 200 held-out validation/test pages (never seen during training) to generate the full 11-class production confusion matrix, PR curves, per-class Precision/Recall/F1, and inference latency (`ms/page`).

---

## 2. Goals, Non-Goals, and Anti-Goals

### Goals
- **Analyze PDF Pages as Images:** Render every PDF page at 150 DPI via `PyMuPDF` (`fitz`) into crisp RGB images.
- **CNN Classification & Segmentation:** Detect bounding boxes, class labels, and confidences across DocLayNet's 11 classes, grouped into 7 intuitive content filters in the English UI while preserving raw 11-class labels:
  - `Title` (`Title`, `Section-header`)
  - `Paragraph` (`Text`)
  - `Table` (`Table`)
  - `Figure` (`Picture`)
  - `List` (`List-item`)
  - `Formula` (`Formula`)
  - `Caption & Meta` (`Caption`, `Footnote`, `Page-header`, `Page-footer`)
- **Visual Indexing:** Save high-resolution cropped thumbnails for every detected region alongside spatial coordinates, confidence score, and region text (`PyMuPDF` spatial clip with automatic `Tesseract` OCR fallback for scanned/raster regions) inside SQLite + FTS5.
- **Search by Content Type:** Filter across a document (or library) by content type (`Tables`, `Figures`, `Titles`, `Formulas`, `Paragraphs`, `Lists`, `Captions`), combine with keyword queries and a live confidence slider (`0.20–0.90`), and browse visual galleries of tables and figures.
- **Direct Page Navigation:** Click any visual index card, search result, or auto-built visual outline entry to jump straight to that page and spotlight its bounding box on the canvas.
- **French Defense Presentation with Evidence & References:** Generate a polished 19-slide `.pptx` in French containing real repository plots, live UI screenshots, architecture diagrams, honest limitations, and IEEE/ACM-style citations.

### Non-Goals
- Written *rapport* (deferred to later).
- Secondary extensions (RAG chatbot, flashcards, quizzes — deprioritized so 100% of polish goes into a rock-solid Topic 9 application and defense deck).
- External databases or Docker requirements (runs locally with SQLite + single launch script).

### Anti-Goals
- **No fabricated metrics:** Every plot, confusion matrix, and metric on the slides comes from runnable scripts/notebooks in this repository.
- **No uninspected slides:** Every generated slide is converted via LibreOffice + `pdftoppm` to PNG and visually checked for layout, French accents, contrast, and zero text overlap.
- **No fragile demos:** Pre-seeded real multi-page PDFs (scientific paper with tables/figures/equations + structured course document) work out of the box on first launch, and live uploads handle multi-column and scanned pages cleanly.

---

## 3. Constraints

- **Hardware & Memory:** NVIDIA GeForce RTX 3060 Laptop GPU (6 GB VRAM, ~4 GB free alongside desktop). Training uses conservative batch sizes (`batch=4` at `imgsz=1024` for YOLOv8s; `batch=32` at `224×224` for Custom CNN) with automatic CPU fallback if GPU memory is contended.
- **Python Environment:** System Python is 3.15; StudyLens pins **Python 3.12** (`/home/yassineglx/.local/share/uv/python/cpython-3.12-linux-x86_64-gnu/bin/python3.12`) via `uv`.
- **Language Separation:**
  - **Web App & Code:** 100% **English**.
  - **Presentation & Embedded Slide Plots:** 100% **French**.
- **Workspace Isolation:** Standalone project at `/home/yassineglx/Projects/StudyLens`.

---

## 4. Approaches Considered

| Approach | Summary | Trade-off & Verdict |
|---|---|---|
| **1. Dual-Evidence CNN Pipeline: YOLOv8-DocLayNet + Custom CNN Baseline** *(Selected)* | Deploys `yolov8m-doclaynet.pt` (CSPDarknet + PAN-FPN CNN) in production while running local scratch-CNN + YOLOv8s Transfer Learning + held-out benchmark on `DocLayNet-v1.1` for the slides. | ~5–6 min GPU run for experiments; delivers both state-of-the-art live accuracy on arbitrary PDFs and complete, honest Deep Learning evidence. **Selected.** |
| **2. OpenCV Morphological Blocks + CNN Crop Classifier** | Classical dilation/thresholding proposes boxes; CNN classifies crops. | Fast (~2 min), but heuristic block-cutting merges columns and splits figures/tables on real PDFs. **Rejected.** |
| **3. Custom U-Net Pixel Segmentation from Scratch** | Encoder–decoder CNN predicts per-pixel class masks (`512×512`) followed by contour boxes. | Adjacent paragraphs bleed together and whitespace tables fragment in live demos. **Rejected.** |

---

## 5. System Architecture & Design

```mermaid
flowchart LR
  subgraph Offline["Pipeline Deep Learning (ml/ & notebooks/)"]
    D["DocLayNet-v1.1 Parquet\n(800 train / 200 test pages)"] --> C1["Baseline CNN Custom\n(4 blocs Conv · Grad-CAM)"]
    D --> C2["Transfer Learning YOLOv8s\n(COCO -> DocLayNet · RTX 3060)"]
    D --> E["Évaluation Held-Out\n(YOLOv8m-DocLayNet 80k · mAP & Confusion)"]
  end

  subgraph Online["Application Production StudyLens (backend/ & frontend/)"]
    PDF["Upload PDF"] --> R["PyMuPDF 150 DPI\nPages en Images RGB"]
    R --> Y["YOLOv8m-DocLayNet CNN\n(CSPDarknet + PAN-FPN)"]
    Y --> IDX["Extraction Crops + Texte/OCR\nSQLite + FTS5 Visual Index"]
    IDX --> UI["React Vision Explorer\nFiltres par Type · Galerie · Saut Direct"]
  end
```

### 5.1 Repository Layout *(Builder Call)*
```text
/home/yassineglx/Projects/StudyLens/
├─ backend/
│  ├─ app/
│  │  ├─ main.py                # FastAPI app, static mounts, lifespan model warmup
│  │  ├─ config.py              # Paths, thresholds, CUDA/CPU auto-detection
│  │  ├─ database.py            # SQLite tables + FTS5 full-text index on regions
│  │  ├─ vision_engine.py       # PyMuPDF render, YOLOv8m-DocLayNet inference, reading-order sort, OCR
│  │  ├─ seed.py                # Pre-indexes bundled sample PDFs if DB is empty
│  │  ├─ schemas.py             # Pydantic v2 API contracts
│  │  └─ routes/
│  │     ├─ documents.py        # Upload, list, detail, delete, re-index
│  │     └─ regions.py          # Content-type filter, FTS5 search, stats, JSON/CSV export
│  └─ tests/                    # Pytest unit & end-to-end API/vision tests
├─ frontend/
│  ├─ src/
│  │  ├─ components/
│  │  │  ├─ TopNav.tsx          # Upload PDF, document switcher, confidence slider, GPU latency badge
│  │  │  ├─ OutlineSidebar.tsx  # Auto-extracted Title/Section-header outline + page thumbnails
│  │  │  ├─ PageVisionStage.tsx # Zoomable page image + color-coded SVG CNN boxes + spotlight jump
│  │  │  ├─ VisualIndexPane.tsx # Type chips (Tables, Figures, Titles...), visual crop cards, search
│  │  │  └─ StatsDrawer.tsx     # Per-document class breakdown chart & JSON index export
│  │  ├─ api/client.ts
│  │  └─ types.ts
├─ ml/
│  ├─ prepare_doclaynet.py      # Downloads official DocLayNet-v1.1 Parquet subset (800 train / 200 test)
│  ├─ train_custom_cnn.py       # 4-block ConvNet from scratch on region crops + Grad-CAM
│  ├─ run_yolo_study.py         # Local YOLOv8s fine-tune (COCO -> DocLayNet) + YOLOv8m held-out eval
│  └─ generate_figures_fr.py    # Renders high-DPI French charts & visual grids for slides
├─ notebooks/
│  └─ StudyLens_CNN_Experiments.ipynb  # Executed notebook uniting EDA, models, metrics & visualizations
├─ models/                      # Cached weights (yolov8m-doclaynet.pt, custom_region_cnn.pt)
├─ sample_pdfs/                 # Curated multi-page PDFs (arXiv DL paper w/ tables & figures, course notes)
├─ presentation/
│  ├─ build_presentation.py     # Builds StudyLens_Soutenance_EMSI.pptx (19 slides in French)
│  ├─ StudyLens_Soutenance_EMSI.pptx
│  └─ slide_renders/            # PNG renders of all slides for visual verification
└─ start.sh                     # Single-command launcher with readiness checks
```

### 5.2 Key Builder Decisions Settled During Review *(Builder Calls)*
1. **Official `docling-project/DocLayNet-v1.1` Parquet Data Instead of `pierreguillou/DocLayNet-small`:**  
   Community `DocLayNet-small` stripped non-text `Picture` and `Formula` boxes during OCR preprocessing and uses a deprecated dataset script. Streaming 1 train shard + 1 test shard directly from official `docling-project/DocLayNet-v1.1` Parquet files preserves 100% of ground-truth COCO boxes across all 11 classes (`800` train / `200` held-out evaluation pages).
2. **Transparent 3-Model Attribution Across Slides 11–13 (Zero Leakage):**
   - Local fine-tuning starts from COCO-pretrained `yolov8s.pt` (true cross-domain transfer learning onto our 800-page DocLayNet split, producing clean learning curves on Slide 12).
   - Slide 12 compares all 3 tiers side-by-side: *(1) Custom 4-Block CNN (Scratch)* → *(2) Local Fine-Tuned YOLOv8s (800 pages, RTX 3060)* → *(3) Production YOLOv8m-DocLayNet (80,863 pages)*.
   - Slide 13 presents the full 11-class held-out evaluation (confusion matrix, Precision/Recall/F1, `ms/page`) explicitly attributed to the deployed `YOLOv8m-DocLayNet` model on the 200 unseen test pages.
3. **Client-Instant Confidence Filtering:** Backend stores CNN detections down to `conf >= 0.20` (default UI view `0.35`), allowing the user to drag the confidence threshold slider (`0.20–0.90`) in real time during the defense with zero GPU re-inference lag.
4. **Editable Slide 1 Metadata Placeholders:** Slide 1 uses clean, native PowerPoint text boxes with `[Nom & Prénom]`, `[Pr. Encadrant]`, and `EMSI · 5IIR-DDSI · 2026–2027` (matching your sample deck's convention and editable in 2 seconds in PowerPoint/LibreOffice—or tell me your exact names if you want them pre-filled).

### 5.3 French Presentation Structure (`StudyLens_Soutenance_EMSI.pptx` — 19 Slides)
1. **Page de Garde :** Titre officiel du Sujet 9, identité *StudyLens*, aperçu visuel d'une page PDF segmentée par CNN, encadrants/étudiants.
2. **Introduction & Contexte :** Limites de l'extraction texte classique face aux documents visuellement riches (articles, cours, rapports).
3. **Problématique & Objectifs :** Défis de la compréhension visuelle (multi-colonnes, échelles variées, temps réel) et les objectifs du Sujet 9.
4. **Architecture Globale du Système :** Vue d'ensemble *Offline* (Dataset & Expérimentations CNN) ↔ *Online* (Pipeline Web StudyLens).
5. **Structure Modulaire du Projet :** Organisation du dépôt (`backend/`, `frontend/`, `ml/`, `notebooks/`, `models/`).
6. **Dataset de Référence — DocLayNet (IBM Research, KDD 2022) :** Taxonomie des 11 classes visuelles, 6 domaines documentaires et distribution réelle sur notre split expérimental.
7. **Exemples Visuels du Dataset :** Planche de pages réelles annotées (*Ground Truth* : titres, paragraphes, tableaux, figures, formules).
8. **Pipeline de Prétraitement Visuel :** Rendu matriciel `PyMuPDF` (150 DPI), redimensionnement *Letterbox* `1024×1024`, normalisation RGB `[0, 1]`.
9. **Architecture CNN 1 — Baseline Classifieur Régional (From Scratch) :** Architecture 4 blocs convolutifs (`Conv2D · BN · ReLU · MaxPool`), décompte exact des paramètres et cartes d'attention **Grad-CAM** réelles.
10. **Architecture CNN 2 — Détection & Segmentation Multi-Échelle (YOLOv8-DocLayNet) :** Backbone convolutif **CSPDarknet (C2f)**, pyramide **PAN-FPN** multi-échelle et tête découplée *Anchor-Free*.
11. **Protocole Expérimental & Transfer Learning :** Environnement matériel (RTX 3060 6 Go, PyTorch, Python 3.12), optimiseur AdamW, pertes `CIoU + DFL + BCE`.
12. **Résultats d'Entraînement & Progression en 3 Niveaux :** Courbes d'apprentissage réelles (pertes & `mAP@50`) du fine-tuning local + tableau comparatif (*CNN Scratch* vs *YOLOv8s Local 800p* vs *YOLOv8m Production 80k*).
13. **Évaluation Quantitative du Modèle Déployé :** Matrice de confusion réelle sur les 200 pages de test, tableau complet par classe (*Précision, Rappel, F1, mAP@50*) et latence GPU (`ms/page`).
14. **Analyse Qualitative des Prédictions :** Comparaison visuelle *Vérité Terrain* vs *Prédictions CNN* sur pages académiques et techniques complexes.
15. **Application StudyLens — Explorateur Visuel PDF :** Capture réelle de l'application (rendu haute définition, boîtes CNN interactives, sommaire automatique extrait des titres).
16. **Indexation Visuelle, Recherche par Type & Navigation Directe :** Capture réelle de la galerie de **Tableaux** et **Figures**, recherche FTS5 filtrée par type et saut instantané vers la page cible.
17. **Limites Identifiées & Perspectives d'Amélioration :** Analyse critique honnête (frontières *Title* / *Section-header*, formules intégrées au texte, manuscrits) et ouverture vers le RAG multimodal et les quiz d'étude.
18. **Conclusion :** Bilan technique, apports des CNN multi-échelles pour l'indexation documentaire et démonstration de bout en bout.
19. **Références Scientifiques :** Bibliographie académique formelle (Pfitzmann et al., *KDD 2022* ; Zhong et al., *ICDAR 2019* ; He et al., *CVPR 2016* ; Lin et al., *CVPR 2017* ; Jocher et al., *Ultralytics YOLOv8, 2023*).
