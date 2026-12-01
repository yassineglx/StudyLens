# StudyLens Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the complete, production-ready StudyLens PDF visual understanding and indexing web application (English), execute genuine CNN baseline + YOLOv8 Transfer Learning & benchmark experiments on IBM DocLayNet v1.1 (RTX 3060), and generate a visually verified 19-slide defense presentation in French (`StudyLens_Soutenance_EMSI.pptx`).

**Architecture:** FastAPI + SQLite (with FTS5) backend renders PDF pages at 150 DPI via PyMuPDF, detects and classifies 11 visual layout classes with `yolov8m-doclaynet.pt` (CSPDarknet + PAN-FPN CNN), crops visual regions, extracts spatial text with Tesseract OCR fallback, and serves a React 19 + TypeScript + Tailwind interactive explorer. Offline ML scripts (`ml/` + executed Jupyter notebook) run a from-scratch 4-block CNN, a 15-epoch local YOLOv8s Transfer Learning study, and a 200-page held-out `YOLOv8m-DocLayNet` evaluation on official `docling-project/DocLayNet-v1.1` Parquet data to generate authentic French charts embedded alongside real UI screenshots into `StudyLens_Soutenance_EMSI.pptx`.

**Tech Stack:** Python 3.12 (`uv`), PyTorch + CUDA, Ultralytics YOLOv8, Torchvision, PyMuPDF (`fitz`), Pytesseract, FastAPI, SQLite3 + FTS5, React 19, TypeScript, Vite, Tailwind CSS, Matplotlib/Seaborn, `python-pptx`, Playwright, LibreOffice + `pdftoppm`.

**Spec:** `/home/yassineglx/Projects/StudyLens/docs/superpowers/specs/2026-12-01-studylens-design.md`

## Global Constraints

- Pin **Python 3.12** (`/home/yassineglx/.local/share/uv/python/cpython-3.12-linux-x86_64-gnu/bin/python3.12`) via `uv`.
- Standalone repository at `/home/yassineglx/Projects/StudyLens` (never touch `/home/yassineglx/Projects/ai-marketing`).
- Application UI, API responses, and code comments: **100% English**.
- Presentation slides (`StudyLens_Soutenance_EMSI.pptx`) and presentation figure labels: **100% French** (keeping standard acronyms: `CNN`, `BatchNorm`, `FPN`, `NMS`, `mAP@50`, `IoU`).
- Stay within **3.5 GB GPU VRAM** on RTX 3060 (`batch=4` at `imgsz=1024` for YOLOv8s training; `batch=32` at `224x224` for Custom CNN) with automatic CPU fallback if CUDA is unavailable.
- Zero fabricated numbers: every chart, confusion matrix, and metric on the slides must be produced by runnable scripts in `ml/` and `notebooks/` over real `docling-project/DocLayNet-v1.1` data.
- Visually render and inspect all 19 slides via LibreOffice + `pdftoppm` before completion.

## Review Focus

1. **Invalid, empty, or corrupt PDF uploads** (`.txt` bytes renamed to `.pdf` or 0-byte upload): `POST /api/documents/upload` returns HTTP `400` with JSON `detail` and leaves zero orphan rows in SQLite (pinned in Task 3).
2. **FTS5 special characters in user search queries** (`"CNN-LSTM"`, `"mAP@50"`, `"C++"`, `"100%"`, unmatched `"`): `sanitize_fts_query` converts arbitrary user strings into safe quoted token prefix queries without raising `sqlite3.OperationalError` (pinned in Task 2).
3. **Raster/scanned PDF pages with no native text layer & boundary boxes**: `vision_engine` clamps floating-point CNN boxes strictly inside image bounds before cropping and triggers `pytesseract` OCR fallback when `PyMuPDF` clip text is empty on text-bearing regions (pinned in Task 3).
4. **Two-column academic page reading order**: `sort_regions_reading_order` orders full-width titles/headers before column blocks and reads left column top-to-bottom before right column top-to-bottom rather than zig-zagging across columns (pinned in Task 3).
5. **Broken slide assets or missing slides in `.pptx` generation**: `build_presentation.py` validates every required chart/screenshot exists and is non-empty (`> 5 KB`), enforces exact 19-slide count and non-overlapping bounds, and renders PNGs for visual inspection (pinned in Task 8).

---

### Task 1: Python 3.12 Environment, Taxonomy Config & Model Weight Provisioning

**Files:**
- Create: `pyproject.toml`
- Create: `.python-version`
- Create: `backend/app/__init__.py`
- Create: `backend/app/config.py`
- Create: `ml/download_weights.py`
- Test: `backend/tests/test_config.py`

**Interfaces:**
- Produces:
  - `backend.app.config.DOCLAYNET_CLASSES: tuple[str, ...]` (11 canonical DocLayNet labels)
  - `backend.app.config.RAW_TO_CATEGORY: dict[str, str]` mapping 11 raw labels to `Title | Paragraph | Table | Figure | List | Formula | Caption`
  - `backend.app.config.CATEGORY_COLORS: dict[str, str]`
  - `backend.app.config.Settings` (`project_root`, `data_dir`, `models_dir`, `db_path`, `yolo_weights_path`, `render_dpi=150`, `min_store_conf=0.20`, `default_ui_conf=0.35`, `get_device() -> str`)
  - `ml.download_weights.ensure_yolo_weights(models_dir: Path) -> Path` downloading `yolov8m-doclaynet.pt` from `hantian/yolo-doclaynet`

- [ ] **Step 1: Create `pyproject.toml`, `.python-version`, and install dependencies with `uv`**
  Configure `requires-python = ">=3.12,<3.13"` with dependencies: `fastapi`, `uvicorn[standard]`, `python-multipart`, `pydantic`, `pymupdf`, `pytesseract`, `pillow`, `torch`, `torchvision`, `ultralytics`, `huggingface-hub`, `pyarrow`, `pandas`, `scikit-learn`, `matplotlib`, `seaborn`, `python-pptx`, `nbformat`, `nbclient`, `ipykernel`, and dev dependencies `pytest`, `httpx`, `playwright`. Run `uv sync --python 3.12`.
  Expected: `.venv/bin/python --version` prints `Python 3.12.x` and `torch.cuda.is_available()` evaluates cleanly.

- [ ] **Step 2: Write failing test `backend/tests/test_config.py`**
  Assert all 11 DocLayNet labels (`Caption`, `Footnote`, `Formula`, `List-item`, `Page-footer`, `Page-header`, `Picture`, `Section-header`, `Table`, `Text`, `Title`) map into the 7 UI categories (`Title`, `Paragraph`, `Table`, `Figure`, `List`, `Formula`, `Caption`), `Settings.get_device()` returns `"cuda"` or `"cpu"`, and `ensure_yolo_weights()` resolves a valid `.pt` file `> 10 MB`.

- [ ] **Step 3: Run pytest to verify RED**
  Run: `uv run pytest backend/tests/test_config.py -v`
  Expected: FAIL (`ModuleNotFoundError: No module named 'backend.app.config'`).

- [ ] **Step 4: Implement `backend/app/config.py` and `ml/download_weights.py`**
  Implement `Settings`, taxonomy constants, and `hf_hub_download(repo_id="hantian/yolo-doclaynet", filename="yolov8m-doclaynet.pt")`.

- [ ] **Step 5: Run pytest to verify GREEN and commit**
  Run: `uv run pytest backend/tests/test_config.py -v`
  Expected: PASS (weights downloaded to `models/yolov8m-doclaynet.pt` and verified).
  Commit: `feat: initialize python 3.12 environment, taxonomy config, and doclaynet weights`

---

### Task 2: SQLite + FTS5 Visual Index Database Layer

**Files:**
- Create: `backend/app/schemas.py`
- Create: `backend/app/database.py`
- Test: `backend/tests/test_database.py`

**Interfaces:**
- Consumes: `backend.app.config.Settings`
- Produces:
  - Pydantic models in `backend/app/schemas.py`: `RegionOut`, `PageDetailOut`, `OutlineItemOut`, `DocumentSummaryOut`, `DocumentDetailOut`, `RegionSearchResponse`
  - `backend.app.database.IndexDatabase(db_path: Path)`:
    - `init_schema() -> None`
    - `sanitize_fts_query(raw_query: str) -> str`
    - `insert_document_bundle(doc_meta: dict, pages: list[dict], regions: list[dict]) -> str` (atomic transaction)
    - `list_documents() -> list[dict]`
    - `get_document(doc_id: str) -> dict | None`
    - `get_page(doc_id: str, page_number: int, min_conf: float = 0.20) -> dict | None`
    - `search_regions(doc_id: str | None = None, category: str | None = None, query: str | None = None, min_conf: float = 0.35, page_number: int | None = None, limit: int = 200) -> list[dict]`
    - `delete_document(doc_id: str) -> bool`

- [ ] **Step 1: Write failing tests in `backend/tests/test_database.py`**
  Test atomic document+pages+regions insertion, filtering by `category="Table"` and `min_conf`, FTS5 search with tricky inputs (`"CNN-LSTM"`, `"mAP@50"`, `"C++"`, `"100%"`, `'unclosed "quote'`), visual outline extraction (`Title` + `Section-header` ordered by page & `reading_order`), and cascade cleanup (including FTS5 rows) on `delete_document`.

- [ ] **Step 2: Run pytest to verify RED**
  Run: `uv run pytest backend/tests/test_database.py -v`
  Expected: FAIL (`ModuleNotFoundError`).

- [ ] **Step 3: Implement `backend/app/schemas.py` and `backend/app/database.py`**
  Use `sqlite3` with WAL mode, foreign keys ON, and an FTS5 external-content / trigger-synced table `regions_fts(text_content, label_raw, category)`. Implement `sanitize_fts_query` by extracting alphanumeric tokens (`re.findall(r"\w+", raw_query, flags=re.UNICODE)`) and formatting each token as `"token"*` joined with `AND` so hyphens, `@`, `+`, `%`, and stray quotes never trigger FTS5 syntax errors.

- [ ] **Step 4: Run full pytest suite and commit**
  Run: `uv run pytest -v`
  Expected: PASS.
  Commit: `feat: add sqlite and fts5 visual indexing database layer`

---

### Task 3: CNN PDF Vision Engine & FastAPI Backend Endpoints

**Files:**
- Create: `backend/app/vision_engine.py`
- Create: `backend/app/routes/__init__.py`
- Create: `backend/app/routes/documents.py`
- Create: `backend/app/routes/regions.py`
- Create: `backend/app/main.py`
- Test: `backend/tests/test_vision_and_api.py`

**Interfaces:**
- Consumes: `Settings`, `RAW_TO_CATEGORY`, `IndexDatabase`, `models/yolov8m-doclaynet.pt`
- Produces:
  - `VisionEngine`:
    - `clamp_bbox(bbox: tuple[float, float, float, float], width: int, height: int) -> tuple[int, int, int, int]`
    - `sort_regions_reading_order(regions: list[dict], page_width: int) -> list[dict]`
    - `process_pdf(pdf_path: Path, original_filename: str, db: IndexDatabase) -> dict`
  - FastAPI `app` (`create_app(settings: Settings | None = None) -> FastAPI`):
    - `GET /api/health`
    - `POST /api/documents/upload` (validates PDF magic header & PyMuPDF open; returns HTTP `400` on invalid/empty/encrypted PDF)
    - `GET /api/documents`
    - `GET /api/documents/{doc_id}`
    - `GET /api/documents/{doc_id}/pages/{page_num}`
    - `GET /api/documents/{doc_id}/regions`
    - `GET /api/documents/{doc_id}/export` (`format=json|markdown`)
    - `DELETE /api/documents/{doc_id}`
    - Static mounts `/static/pages` and `/static/crops`

- [ ] **Step 1: Write failing tests in `backend/tests/test_vision_and_api.py`**
  Programmatically construct real multi-element test PDFs with `PyMuPDF` (1: native text PDF with large title, two-column paragraphs, bordered table, and drawn figure; 2: rasterized image-only PDF with zero native text layer to exercise `pytesseract` OCR fallback; 3: corrupt non-PDF bytes & 0-byte upload). Test `clamp_bbox`, `sort_regions_reading_order` on two-column geometry, real `YOLOv8m-DocLayNet` inference + upload + category search + page retrieval + export + `400` error handling via FastAPI `TestClient`.

- [ ] **Step 2: Run pytest to verify RED**
  Run: `uv run pytest backend/tests/test_vision_and_api.py -v`
  Expected: FAIL (`ModuleNotFoundError`).

- [ ] **Step 3: Implement `vision_engine.py`, FastAPI routes, and `main.py`**
  Implement two-column-aware reading-order sorting (detecting wide spanning blocks `w > 0.55 * page_width` as section dividers, sorting left/right column groups within each vertical band), bbox clamping, crop PNG saving, `page.get_text("text", clip=rect)` with `pytesseract` fallback on text-bearing labels when stripped native text has `< 3` chars, and all REST routes.

- [ ] **Step 4: Run full pytest suite and commit**
  Run: `uv run pytest -v`
  Expected: PASS (all config, DB, vision engine, OCR fallback, and API tests green).
  Commit: `feat: implement yolov8m-doclaynet pdf vision engine and fastapi endpoints`

---

### Task 4: Curated Real Multi-Page Sample PDFs & Automatic Demo Seeding

**Files:**
- Create: `ml/build_sample_pdfs.py`
- Create: `backend/app/seed.py`
- Modify: `backend/app/main.py` (wire `POST /api/documents/seed-samples` and optional startup auto-seed)
- Test: `backend/tests/test_seed.py`

**Interfaces:**
- Consumes: `VisionEngine`, `IndexDatabase`
- Produces:
  - `sample_pdfs/DocLayNet_Benchmark_Overview.pdf` and `sample_pdfs/CNN_Visual_Document_Indexing_Course.pdf` (plus downloads a real open-access arXiv paper PDF if reachable, with deterministic rich multi-page scientific PDF generator so offline execution always succeeds)
  - `seed_sample_documents(settings: Settings, db: IndexDatabase, engine: VisionEngine) -> list[str]`

- [ ] **Step 1: Write failing test `backend/tests/test_seed.py`**
  Assert `seed_sample_documents` populates the database idempotently (running twice does not duplicate documents) and produces indexed regions covering at least `Title`, `Paragraph`, `Table`, and `Figure`.

- [ ] **Step 2: Run pytest to verify RED**
  Run: `uv run pytest backend/tests/test_seed.py -v`
  Expected: FAIL.

- [ ] **Step 3: Implement `ml/build_sample_pdfs.py`, `backend/app/seed.py`, and route wiring**
  Include downloading a real compact multi-page arXiv CS/CV paper (e.g., DocLayNet / ResNet excerpt or open paper) AND generating a crisp 5-page illustrated Deep Learning & CNN Document Analysis reference PDF containing multi-column paragraphs, data tables, matplotlib charts/diagrams, bulleted lists, and mathematical formulas.

- [ ] **Step 4: Run full pytest suite and commit**
  Run: `uv run pytest -v`
  Expected: PASS.
  Commit: `feat: add curated multi-page sample pdfs and idempotent demo seeding`

---

### Task 5: React + TypeScript + Tailwind Interactive Vision Explorer Frontend & Launcher

**Files:**
- Create: `frontend/package.json`, `frontend/tsconfig.json`, `frontend/vite.config.ts`, `frontend/index.html`
- Create: `frontend/src/types.ts`, `frontend/src/api/client.ts`, `frontend/src/index.css`, `frontend/src/App.tsx`, `frontend/src/main.tsx`
- Create: `frontend/src/components/TopNav.tsx`
- Create: `frontend/src/components/OutlineSidebar.tsx`
- Create: `frontend/src/components/PageVisionStage.tsx`
- Create: `frontend/src/components/VisualIndexPane.tsx`
- Create: `frontend/src/components/StatsModal.tsx`
- Create: `start.sh`
- Test: `frontend/src/__tests__/App.test.tsx`

**Interfaces:**
- Consumes: Backend REST API (`/api/documents`, `/api/documents/{id}`, `/api/documents/{id}/pages/{n}`, `/api/documents/{id}/regions`, `/api/documents/{id}/export`)
- Produces:
  - Production-built SPA in `frontend/dist` (also served directly by FastAPI if `frontend/dist` exists, plus Vite dev proxy `/api` & `/static` → `http://127.0.0.1:8000`)
  - Interactive features: PDF Upload with status, Document Selector, Live Confidence Slider (`0.20–0.90`), Overlay Toggle, Visual Outline & Page Filmstrip, SVG Bounding-Box Canvas with Zoom & Spotlight Animation, Content-Type Filter Chips (`All`, `Title`, `Table`, `Figure`, `Formula`, `Paragraph`, `List`, `Caption`), FTS5 Search Input, Visual Crop Gallery Cards with one-click `"Jump to Page N"`, Analytics Modal, and JSON/Markdown Export.

- [ ] **Step 1: Scaffold Vite + React 19 + TypeScript + Tailwind + Vitest in `frontend/` and write failing UI tests in `frontend/src/__tests__/App.test.tsx`**
  Test rendering document regions, filtering regions live when adjusting the confidence slider or clicking the `Table` / `Figure` content-type chip, and triggering direct page navigation + active region spotlight when clicking `"Jump to Page"` on an indexed card.

- [ ] **Step 2: Run Vitest to verify RED**
  Run: `cd frontend && npm test -- --run`
  Expected: FAIL.

- [ ] **Step 3: Implement all React components, API client, FastAPI SPA fallback, and `start.sh`**
  Craft a clean, high-contrast academic research workspace UI in English with color-coded region badges, keyboard shortcuts (`ArrowLeft`/`ArrowRight` for page navigation), crisp table/figure visual crop thumbnails, and animated SVG spotlight ring on page jump.

- [ ] **Step 4: Run Vitest + TypeScript production build (`npm run build`) + backend pytest and commit**
  Run: `cd frontend && npm test -- --run && npm run build && cd .. && uv run pytest -v`
  Expected: PASS with zero TypeScript errors and clean `frontend/dist` bundle.
  Commit: `feat: build react vision explorer ui, content-type index, and unified launcher`

---

### Task 6: Reproducible Deep Learning Experiments on `DocLayNet-v1.1` & Executed Notebook

**Files:**
- Create: `ml/prepare_doclaynet.py`
- Create: `ml/train_custom_cnn.py`
- Create: `ml/run_yolo_study.py`
- Create: `ml/generate_figures_fr.py`
- Create: `ml/build_and_run_notebook.py`
- Test: `backend/tests/test_ml_artifacts.py`

**Interfaces:**
- Produces in `ml/artifacts/`:
  - `dataset_summary.json` (`train_pages=800`, `test_pages=200`, per-class box counts across all 11 DocLayNet classes)
  - `custom_cnn_metrics.json` (architecture layer table, exact parameter count, 15-epoch train/val loss & accuracy, per-class precision/recall/F1, confusion matrix)
  - `yolo_transfer_metrics.json` (15-epoch RTX 3060 fine-tuning curves starting from `yolov8s.pt` COCO → 800-page `DocLayNet-v1.1` train split)
  - `yolo_prod_eval.json` (`yolov8m-doclaynet.pt` evaluated on the 200 unseen `DocLayNet-v1.1` test pages: `mAP50`, `mAP50_95`, per-class precision/recall/F1/mAP50/support, confusion matrix, RTX 3060 `ms_per_page`)
  - High-DPI French PNG figures in `presentation/assets/figures/`:
    1. `fig01_class_distribution_fr.png` (DocLayNet 11-class distribution train vs test)
    2. `fig02_ground_truth_grid_fr.png` (4 diverse DocLayNet pages with color-coded GT boxes)
    3. `fig03_preprocessing_pipeline_fr.png` (visual illustration of 150 DPI render → `1024x1024` letterbox & `224x224` crops)
    4. `fig04_custom_cnn_gradcam_fr.png` (real Grad-CAM heatmaps from our trained 4-block CNN on Title, Paragraph, Table, Figure crops)
    5. `fig05_training_curves_fr.png` (real loss & `mAP@50` / accuracy curves across epochs for Custom CNN & local YOLOv8s fine-tuning)
    6. `fig06_three_model_comparison_fr.png` (3-model progression bar chart: Scratch CNN vs Local YOLOv8s 800p vs Production YOLOv8m 80k)
    7. `fig07_confusion_matrix_fr.png` (real normalized confusion matrix on the 200 held-out test pages)
    8. `fig08_gt_vs_pred_comparison_fr.png` (side-by-side Ground Truth vs CNN Predictions on complex multi-column/table test pages)
  - Executed notebook `notebooks/StudyLens_CNN_Experiments.ipynb` with embedded cell outputs.

- [ ] **Step 1: Write failing artifact contract test `backend/tests/test_ml_artifacts.py`**
  Assert that all 4 JSON metric summaries exist with finite, non-NaN metrics (`0.0 < mAP50 <= 1.0`, `train_pages == 800`, `test_pages == 200`, all 11 classes represented including `Picture`, `Table`, and `Formula`), all 8 French PNG figures exist and are `> 20 KB`, and `notebooks/StudyLens_CNN_Experiments.ipynb` contains executed output cells.

- [ ] **Step 2: Run pytest to verify RED**
  Run: `uv run pytest backend/tests/test_ml_artifacts.py -v`
  Expected: FAIL.

- [ ] **Step 3: Implement and run `prepare_doclaynet.py`, `train_custom_cnn.py`, `run_yolo_study.py`, `generate_figures_fr.py`, and `build_and_run_notebook.py` on RTX 3060**
  Stream 1 train Parquet shard + 1 test Parquet shard from `docling-project/DocLayNet-v1.1`, verify non-text `Picture` and `Formula` boxes are intact, train the 4-block CNN (`Conv2d(3->32->64->128->256)` + `BatchNorm2d` + `ReLU` + `MaxPool2d` + `AdaptiveAvgPool2d` + `Dropout(0.3)` + `Linear`), fine-tune `yolov8s.pt` for 15 epochs (`batch=4`, `imgsz=1024`, `workers=2`), evaluate `yolov8m-doclaynet.pt` on the 200 test pages, render French figures, and execute `notebooks/StudyLens_CNN_Experiments.ipynb`.

- [ ] **Step 4: Run `test_ml_artifacts.py` and full pytest suite, then commit**
  Run: `uv run pytest -v`
  Expected: PASS.
  Commit: `feat: execute doclaynet-v1.1 cnn experiments, french figures, and notebook`

---

### Task 7: Live End-to-End Browser Verification & Real UI Screenshot Capture

**Files:**
- Create: `ml/capture_ui_screenshots.py`
- Test: `backend/tests/test_e2e_ui.py`

**Interfaces:**
- Consumes: Running FastAPI + built React SPA (`http://127.0.0.1:8000`) with seeded real sample PDFs
- Produces:
  - `presentation/assets/ui_overview.png` (full StudyLens workspace showing multi-column PDF page with CNN bounding boxes, visual outline, and region counts)
  - `presentation/assets/ui_tables_figures.png` (Visual Index filtered to `Table` / `Figure` showing cropped visual cards and confidence badges)
  - `presentation/assets/ui_search_jump.png` (FTS5 content-type search + direct page jump spotlighting a target region on page)

- [ ] **Step 1: Write failing E2E test `backend/tests/test_e2e_ui.py`**
  Assert Playwright headless Chromium loads StudyLens, sees seeded PDF pages and SVG bounding boxes, filters by `Table` and `Figure`, executes a search + `"Jump to Page"` click that updates the current page & active spotlight box, uploads a fresh PDF via file input without console/page errors, and saves the 3 `1920x1080` PNG screenshots (`> 50 KB` each).

- [ ] **Step 2: Run pytest to verify RED**
  Run: `uv run pytest backend/tests/test_e2e_ui.py -v`
  Expected: FAIL.

- [ ] **Step 3: Implement `ml/capture_ui_screenshots.py` (ensuring Chromium is installed via `playwright install chromium` if needed) and run E2E capture**

- [ ] **Step 4: Run full pytest suite and commit**
  Run: `uv run pytest -v`
  Expected: PASS.
  Commit: `test: add playwright end-to-end verification and capture live ui screenshots`

---

### Task 8: 19-Slide French Defense Presentation (`StudyLens_Soutenance_EMSI.pptx`) & Visual Slide QA

**Files:**
- Create: `presentation/build_presentation.py`
- Test: `backend/tests/test_presentation.py`

**Interfaces:**
- Consumes: `ml/artifacts/*.json`, `presentation/assets/figures/*.png`, `presentation/assets/ui_*.png`
- Produces:
  - `presentation/StudyLens_Soutenance_EMSI.pptx` (19 widescreen `13.333" x 7.5"` slides in 100% French, populated dynamically from `ml/artifacts/*.json` so zero numbers are hand-typed or out of sync with the model runs!)
  - `presentation/slide_renders/slide-01.png` ... `slide-19.png` rendered via LibreOffice + `pdftoppm`

- [ ] **Step 1: Write failing presentation test `backend/tests/test_presentation.py`**
  Assert `StudyLens_Soutenance_EMSI.pptx` exists, has `len(prs.slides) == 19`, every slide lies strictly within slide canvas coordinates (`0 <= left`, `0 <= top`, `left + width <= slide_width`, `top + height <= slide_height`), key French section headers & real metric values from `yolo_prod_eval.json` and `custom_cnn_metrics.json` appear in slide text, and all 19 PNG slide renders exist.

- [ ] **Step 2: Run pytest to verify RED**
  Run: `uv run pytest backend/tests/test_presentation.py -v`
  Expected: FAIL.

- [ ] **Step 3: Implement `presentation/build_presentation.py`, generate `.pptx`, and render slides to PNG via `libreoffice --headless --convert-to pdf` + `pdftoppm -png -r 150`**
  Build all 19 slides matching the approved blueprint:
  1. Page de Garde (Sujet 9 EMSI, StudyLens, aperçu visuel réel, placeholders éditables)
  2. Introduction & Contexte
  3. Problématique & Objectifs du Sujet 9
  4. Architecture Globale du Système (Offline Deep Learning ↔ Online StudyLens)
  5. Structure Modulaire du Projet
  6. Dataset de Référence : IBM DocLayNet v1.1 (KDD 2022) & Distribution Réelle
  7. Exemples Visuels du Dataset (Vérité Terrain)
  8. Pipeline de Prétraitement d'Images PDF
  9. Architecture CNN 1 : Classifieur Régional Personnalisé (4 Blocs + Grad-CAM)
  10. Architecture CNN 2 : Détection & Segmentation Multi-Échelle YOLOv8-DocLayNet (CSPDarknet + PAN-FPN)
  11. Protocole d'Entraînement & Transfer Learning (RTX 3060)
  12. Résultats d'Entraînement & Progression en 3 Niveaux
  13. Évaluation Quantitative sur les 200 Pages de Test (Matrice de Confusion & Métriques par Classe)
  14. Analyse Qualitative : Vérité Terrain vs Prédictions CNN
  15. Application Web StudyLens : Explorateur Visuel & Sommaire Automatique
  16. Indexation Visuelle, Recherche par Type & Navigation Directe
  17. Limites Identifiées & Perspectives d'Amélioration
  18. Conclusion
  19. Références Scientifiques (Pfitzmann et al. KDD 2022, Zhong et al. ICDAR 2019, He et al. CVPR 2016, Lin et al. CVPR 2017, Jocher et al. 2023)

- [ ] **Step 4: Visually inspect ALL 19 rendered slide PNGs with `read_file`, fix any text clipping, overlap, contrast, or spacing defects, re-run `pytest`, and commit**
  Run: `uv run pytest -v`
  Expected: PASS and all 19 slides visually verified clean.
  Commit: `feat: generate and visually verify 19-slide french defense presentation`
