# StudyLens — Visual PDF Understanding & Automatic Indexing via CNNs

<p align="center">
  <img src="presentation/assets/ui_overview.png" alt="StudyLens Visual PDF Explorer" width="100%" />
</p>

**StudyLens** is a production-ready web platform and reproducible Deep Learning benchmark for **visual understanding, convolutional layout segmentation, and automatic indexing of PDF documents** (*EMSI 5IIR-DDSI — Deep Learning Topic 9: Application de compréhension visuelle et d'indexation automatique de documents PDF*).

Rather than relying on fragile raw PDF text streams—which scramble multi-column articles and lose tables, figures, and mathematical equations—StudyLens renders every PDF page as an RGB image, localizes and classifies structural layout regions with Convolutional Neural Networks (CNNs), indexes high-resolution visual crops alongside extracted text (with automatic **Tesseract OCR** fallback for scanned pages) inside **SQLite + FTS5**, and lets users **filter by content type** and **jump directly to any target page and bounding box**.

---

## Key Capabilities

- **PDF-as-Image Convolutional Analysis:** Renders PDF pages at `150 DPI` via `PyMuPDF` and detects 11 fine-grained **IBM DocLayNet** classes mapped into 7 semantic categories (`Title`, `Paragraph`, `Table`, `Figure`, `List`, `Formula`, `Caption`).
- **Live One-Click Model Switcher (Dual-CNN Engine):** Compare and switch seamlessly in the UI on *any* open document between:
  1. **★ `YOLOv8m-DocLayNet` (Recommended Best — `94.0% mAP@50`):** CSPDarknet-m + PAN-FPN multi-scale CNN trained on DocLayNet's `69,375`-page training split (`80,863` total benchmark pages).
  2. **`StudyLensRegionCNN` (`Custom 4-Block CNN` — `75.1% Val Acc`):** Custom 422K-parameter ConvNet trained from scratch (`models/custom_region_cnn.pt`, bundled in this repo) paired with OpenCV morphological block proposals.
  3. **`Hybrid Dual-CNN Ensemble`:** Fuses `YOLOv8m-DocLayNet` spatial localization with `StudyLensRegionCNN` softmax confidence calibration.
- **Interactive Grad-CAM Region Inspector:** Click the **`CNN`** button on any indexed region card to compute live **Grad-CAM** activations from Conv Block 4 of `StudyLensRegionCNN` alongside its 7-class probability distribution.
- **Visual Content Index & Search by Type:** Browse visual thumbnail galleries of all **Tables**, **Figures**, and **Formulas** across multi-page PDFs, combine category filters with **SQLite FTS5** BM25 keyword queries, and drag the live confidence slider (`20%–90%`) with zero re-inference lag.
- **Direct Page & Region Navigation:** Click any visual index card, search hit, or auto-generated visual outline heading to jump immediately to the target page with an animated spotlight overlay.
- **OCR Resilience & Structured Export:** Automatically falls back to `Tesseract OCR` on scanned/image-only regions and exports full document indices as **JSON** or **Markdown**.

<p align="center">
  <img src="presentation/assets/ui_tables_figures.png" alt="Visual Table Gallery & Direct Page Jump" width="49%" />
  <img src="presentation/assets/ui_custom_cnn_gradcam.png" alt="Live Custom 4-Block CNN Grad-CAM Inspector" width="49%" />
</p>

---

## Empirical Benchmark Results (IBM DocLayNet v1.1)

All experiments are reproducible via scripts in [`ml/`](ml/) and the executed notebook [`notebooks/StudyLens_CNN_Experiments.ipynb`](notebooks/StudyLens_CNN_Experiments.ipynb) on official **IBM DocLayNet v1.1** (`docling-project/DocLayNet-v1.1` Parquet splits: `800` multi-domain training pages / `200` unseen held-out test pages containing `3,319` annotated instances, evaluated on an NVIDIA GeForce RTX 3060 Laptop GPU):

| Model Tier | Architecture | Parameters | Training Data | Held-Out Score | Role in StudyLens |
| :--- | :--- | :---: | :--- | :---: | :--- |
| **1. Scratch Baseline** | `StudyLensRegionCNN` (4 Conv Blocks + BN + ReLU + AvgPool) | `422,695` | `2,616` crops (`800` pages) | **75.1% Acc** (`74.3%` Macro F1) | Selectable Engine + Live Grad-CAM Inspector |
| **2. Local Transfer Learning** | `YOLOv8s` (`yolov8s.pt` COCO → DocLayNet, 12 epochs AMP) | `11.14 M` | `800` full pages | **53.8% mAP@50** | Cross-domain Transfer Learning validation |
| **3. Production Engine ★** | `YOLOv8m-DocLayNet` (`CSPDarknet-m` + `PAN-FPN`) | `25.86 M` | `69,375` Train pages (`80,863` corpus) | **94.0% mAP@50** (`75.2%` mAP@50:95, `56.9 ms/p`) | **Default Recommended Engine** |

<p align="center">
  <img src="presentation/assets/figures/fig05_training_curves_fr.png" alt="Training Curves on RTX 3060" width="100%" />
</p>

---

## Quickstart

### Prerequisites
- **Linux / macOS / WSL2**
- [**uv**](https://docs.astral.sh/uv/) (automatically provisions Python 3.12 and PyTorch)
- **Node.js 20+** & `npm` (only needed if rebuilding the frontend; `./start.sh` builds automatically)
- **Tesseract OCR** (`sudo pacman -S tesseract tesseract-data-eng` or `sudo apt install tesseract-ocr`) for scanned PDF fallback

### 1. Clone & Launch in One Command

```bash
git clone https://github.com/yassineglx/StudyLens.git
cd StudyLens

# Installs Python 3.12 env via uv, builds React UI if needed,
# downloads yolov8m-doclaynet.pt (~52 MB) on first run, prepares sample PDFs, and starts the server:
uv sync --python 3.12
(cd frontend && npm install && npm run build)
./start.sh
```

Open **http://127.0.0.1:8000** in your browser. Pre-seeded multi-page academic PDFs load automatically on first visit, or click **Upload PDF** to analyze any document of your own.

### 2. Run with Docker Compose

```bash
docker compose up --build
```

Then visit **http://127.0.0.1:8000**.

---

## Project Architecture

```text
StudyLens/
├─ backend/
│  ├─ app/
│  │  ├─ main.py                 # FastAPI app, timing middleware, health & SPA static serving
│  │  ├─ config.py               # 11-to-7 DocLayNet taxonomy, colors, paths, CUDA auto-detection
│  │  ├─ vision_engine.py        # 150 DPI PyMuPDF render, YOLOv8m / Custom CNN / Hybrid inference, 2-col sort, OCR
│  │  ├─ custom_cnn_model.py     # 4-block StudyLensRegionCNN + morphological proposals + Grad-CAM
│  │  ├─ database.py             # SQLite WAL + FTS5 full-text index & query sanitizer
│  │  └─ routes/                 # /api/documents (upload, reanalyze, export) & /api/regions (search, custom-cnn)
│  └─ tests/                     # Pytest suite (unit, SQLite FTS5, GPU vision, OCR, E2E Playwright, slides)
├─ frontend/                     # React 19 + TypeScript + Vite + Tailwind CSS
│  └─ src/components/            # TopNav, OutlineSidebar, PageVisionStage, VisualIndexPane, CustomCnnModal
├─ ml/                           # Reproducible DocLayNet-v1.1 preparation, CNN training, YOLO benchmark & plots
├─ models/
│  └─ custom_region_cnn.pt       # Pre-trained 4-block Custom CNN checkpoint (1.7 MB, tracked in git)
├─ notebooks/
│  └─ StudyLens_CNN_Experiments.ipynb  # Executed notebook with inline tables and figures
├─ presentation/
│  ├─ build_presentation.py      # Programmatic 19-slide French EMSI defense generator
│  └─ StudyLens_Soutenance_EMSI.pptx
├─ Dockerfile & docker-compose.yml
├─ Makefile
└─ start.sh
```

---

## REST API Overview

| Method & Endpoint | Description |
| :--- | :--- |
| `GET /api/health` | Hardware device (`cuda`/`cpu`), available CNN engines (`yolov8m`, `custom_cnn`, `hybrid`), and taxonomy |
| `POST /api/documents/upload?engine=yolov8m` | Upload and visually index a PDF (`yolov8m`, `custom_cnn`, or `hybrid`) |
| `POST /api/documents/{doc_id}/reanalyze?engine=...` | Re-analyze an indexed PDF in place when switching CNN models |
| `GET /api/documents` | List indexed PDFs with per-category region counts and `ms/page` latency |
| `GET /api/documents/{doc_id}` | Full document metadata, auto-extracted visual outline, and page list |
| `GET /api/documents/{doc_id}/pages/{page_num}` | High-DPI page image URL and interactive bounding-box regions |
| `GET /api/documents/{doc_id}/regions` | Filter regions by `category`, `min_conf`, `page`, and FTS5 keyword query `q` |
| `GET /api/documents/{doc_id}/regions/{region_id}/custom-cnn` | Live `StudyLensRegionCNN` 7-class probabilities + base64 PNG Grad-CAM overlay |
| `GET /api/documents/{doc_id}/export?format=json\|markdown` | Export structured visual index as JSON or Markdown |

---

## Testing & Reproducing Experiments

```bash
# Run backend unit, integration, E2E browser, and presentation tests
uv run pytest -v

# Run frontend component tests
cd frontend && npm test -- --run

# Re-run the full DocLayNet-v1.1 training, evaluation, French figures, notebook, and .pptx slides
make train figures notebook slides
```

---

## Scientific References

1. **Pfitzmann, B., Auer, C., Dolfi, M., Nassar, A. S., & Staar, P. W.** (2022). *DocLayNet: A Large Human-Annotated Dataset for Document-Layout Segmentation*. ACM SIGKDD (KDD '22), 3743–3751.
2. **Zhong, X., Tang, J., & Yepes, A. J.** (2019). *PubLayNet: Largest Dataset Ever for Document Layout Analysis*. IEEE ICDAR, 1015–1022.
3. **Lin, T.-Y., Dollár, P., Girshick, R., He, K., Hariharan, B., & Belongie, S.** (2017). *Feature Pyramid Networks for Object Detection*. IEEE CVPR, 2117–2125.
4. **Selvaraju, R. R., et al.** (2017). *Grad-CAM: Visual Explanations from Deep Networks via Gradient-based Localization*. IEEE ICCV, 618–626.
5. **Jocher, G., Chaurasia, A., & Qiu, J.** (2023). *Ultralytics YOLOv8*; **Han, T.** (2024). *YOLO-DocLayNet Checkpoints*.

---

## License

Released under the [MIT License](LICENSE).
