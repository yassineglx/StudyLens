from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageOps
import seaborn as sns
from ultralytics import YOLO

from backend.app.config import CATEGORY_COLORS, DOCLAYNET_CLASSES, RAW_TO_CATEGORY, Settings

FR_CLASS_NAMES: dict[str, str] = {
    "Caption": "Légende (Caption)",
    "Footnote": "Note bas de page",
    "Formula": "Formule math.",
    "List-item": "Élément de liste",
    "Page-footer": "Pied de page",
    "Page-header": "En-tête de page",
    "Picture": "Figure / Image",
    "Section-header": "Titre de section",
    "Table": "Tableau",
    "Text": "Paragraphe (Text)",
    "Title": "Titre principal",
}

FR_SHORT_NAMES: list[str] = [
    "Légende",
    "Note",
    "Formule",
    "Liste",
    "Pied p.",
    "En-tête",
    "Figure",
    "Sous-titre",
    "Tableau",
    "Texte",
    "Titre",
]

FR_UI_CAT_NAMES: dict[str, str] = {
    "Title": "Titre",
    "Paragraph": "Paragraphe",
    "Table": "Tableau",
    "Figure": "Figure",
    "List": "Liste",
    "Formula": "Formule",
    "Caption": "Légende",
}


def _load_gt_boxes(lbl_path: Path, w: int, h: int) -> list[tuple[int, float, float, float, float]]:
    boxes = []
    if not lbl_path.exists():
        return boxes
    for line in lbl_path.read_text(encoding="utf-8").splitlines():
        parts = line.strip().split()
        if len(parts) != 5:
            continue
        cls_id = int(parts[0])
        xc, yc, bw, bh = [float(x) for x in parts[1:]]
        x1 = (xc - bw / 2.0) * w
        y1 = (yc - bh / 2.0) * h
        boxes.append((cls_id, x1, y1, bw * w, bh * h))
    return boxes


def make_fig01_class_distribution(ds: dict, out_path: Path) -> None:
    classes = ds["classes"]
    fr_labels = [FR_CLASS_NAMES[c] for c in classes]
    tr = [ds["train_class_counts"][c] for c in classes]
    te = [ds["test_class_counts"][c] for c in classes]

    order = np.argsort(tr)
    fr_labels = [fr_labels[i] for i in order]
    tr = [tr[i] for i in order]
    te = [te[i] for i in order]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.4), dpi=200, sharey=True)
    y = np.arange(len(classes))

    bars1 = ax1.barh(y, tr, color="#2563EB", height=0.68)
    ax1.set_yticks(y)
    ax1.set_yticklabels(fr_labels, fontsize=10)
    ax1.set_xlabel("Nombre d'annotations (régions)", fontsize=10.5)
    ax1.set_title("Split Entraînement (800 pages — DocLayNet v1.1)", fontsize=11.5, fontweight="bold")
    ax1.grid(axis="x", linestyle="--", alpha=0.35)
    for b in bars1:
        ax1.text(b.get_width() + max(tr) * 0.012, b.get_y() + b.get_height() / 2, f"{int(b.get_width())}", va="center", fontsize=8.5)
    ax1.set_xlim(0, max(tr) * 1.15)

    bars2 = ax2.barh(y, te, color="#059669", height=0.68)
    ax2.set_xlabel("Nombre d'annotations (régions)", fontsize=10.5)
    ax2.set_title("Split Test Indépendant (200 pages — Held-Out)", fontsize=11.5, fontweight="bold")
    ax2.grid(axis="x", linestyle="--", alpha=0.35)
    for b in bars2:
        ax2.text(b.get_width() + max(te) * 0.012, b.get_y() + b.get_height() / 2, f"{int(b.get_width())}", va="center", fontsize=8.5)
    ax2.set_xlim(0, max(te) * 1.15)

    fig.suptitle(
        "Distribution des 11 Classes Structurelles dans notre Sous-Ensemble Officiel IBM DocLayNet v1.1",
        fontsize=13,
        fontweight="bold",
        color="#0F172A",
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def make_fig02_ground_truth_grid(yolo_root: Path, out_path: Path) -> None:
    val_img_dir = yolo_root / "images" / "val"
    val_lbl_dir = yolo_root / "labels" / "val"
    all_imgs = sorted(val_img_dir.glob("*.jpg"))

    # Select 4 visually rich pages containing Tables, Pictures, Formulas, and Section-headers
    scored: list[tuple[int, Path]] = []
    for p in all_imgs:
        boxes = _load_gt_boxes(val_lbl_dir / f"{p.stem}.txt", 1025, 1025)
        unique_interesting = len({b[0] for b in boxes if b[0] in {2, 3, 6, 7, 8, 10}})
        if 5 <= len(boxes) <= 35:
            scored.append((unique_interesting * 10 + min(len(boxes), 20), p))
    scored.sort(key=lambda x: x[0], reverse=True)
    chosen = [p for _, p in scored[:4]]

    fig, axes = plt.subplots(1, 4, figsize=(14.0, 4.6), dpi=200)
    for ax, img_p in zip(axes, chosen):
        im = Image.open(img_p).convert("RGB")
        w, h = im.size
        ax.imshow(im)
        boxes = _load_gt_boxes(val_lbl_dir / f"{img_p.stem}.txt", w, h)
        for cls_id, x1, y1, bw, bh in boxes:
            raw_name = DOCLAYNET_CLASSES[cls_id]
            cat = RAW_TO_CATEGORY[raw_name]
            color = CATEGORY_COLORS[cat]
            rect = patches.Rectangle(
                (x1, y1), bw, bh, linewidth=1.6, edgecolor=color, facecolor=color + "22"
            )
            ax.add_patch(rect)
        ax.set_title(f"{img_p.stem} ({len(boxes)} régions)", fontsize=9.5, fontweight="bold")
        ax.axis("off")

    legend_handles = [
        patches.Patch(color=c, label=FR_UI_CAT_NAMES.get(cat, cat))
        for cat, c in CATEGORY_COLORS.items()
    ]
    fig.legend(
        handles=legend_handles,
        loc="lower center",
        ncol=7,
        frameon=False,
        fontsize=9.5,
    )
    fig.suptitle(
        "Exemples de Pages Annotées (Vérité Terrain COCO — IBM DocLayNet v1.1)",
        fontsize=13,
        fontweight="bold",
        y=0.98,
    )
    fig.tight_layout(rect=[0, 0.07, 1, 0.93])
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def make_fig03_preprocessing_pipeline(yolo_root: Path, out_path: Path) -> None:
    sample_img = sorted((yolo_root / "images" / "val").glob("*.jpg"))[0]
    orig = Image.open(sample_img).convert("RGB")
    # Simulate rectangular A4 aspect ratio -> 1024x1024 letterbox
    rect_page = orig.resize((724, 1024), Image.Resampling.BILINEAR)
    letterboxed = ImageOps.pad(rect_page, (1024, 1024), color=(114, 114, 114))

    boxes = _load_gt_boxes(yolo_root / "labels" / "val" / f"{sample_img.stem}.txt", orig.width, orig.height)
    crop_box = next((b for b in boxes if b[3] > 120 and b[4] > 60), boxes[0])
    _, x1, y1, bw, bh = crop_box
    crop_224 = orig.crop((int(x1), int(y1), int(x1 + bw), int(y1 + bh))).resize((224, 224))

    fig, axes = plt.subplots(1, 3, figsize=(13.2, 4.4), dpi=200)
    axes[0].imshow(rect_page)
    axes[0].set_title("1. Rendu PDF PyMuPDF (150 DPI)\nImage RGB haute définition", fontsize=10.5, fontweight="bold")
    axes[0].axis("off")

    axes[1].imshow(letterboxed)
    axes[1].set_title("2. Redimensionnement Letterbox 1024×1024\nRatio préservé + normalisation [0, 1]", fontsize=10.5, fontweight="bold")
    axes[1].axis("off")

    axes[2].imshow(crop_224)
    axes[2].set_title("3. Découpage Régional 224×224\nEntrée du CNN Baseline & vignettes UI", fontsize=10.5, fontweight="bold")
    axes[2].axis("off")

    fig.suptitle(
        "Pipeline de Prétraitement Visuel des Pages PDF avant Inférence Convolutive",
        fontsize=13,
        fontweight="bold",
        y=0.98,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def make_fig05_training_curves(cnn_m: dict, yolo_ft: dict, out_path: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(14.0, 4.4), dpi=200)

    # Panel 1: Custom 4-Block CNN Loss & Accuracy
    ep_c = [e["epoch"] for e in cnn_m["epochs"]]
    axes[0].plot(ep_c, [e["train_acc"] * 100 for e in cnn_m["epochs"]], "o-", color="#64748B", label="Exactitude Train (%)")
    axes[0].plot(ep_c, [e["val_acc"] * 100 for e in cnn_m["epochs"]], "s-", color="#4F46E5", linewidth=2.2, label="Exactitude Val (%)")
    axes[0].set_title("CNN Personnalisé (4 Blocs — Scratch)\nExactitude sur Régions Découpées", fontsize=10.5, fontweight="bold")
    axes[0].set_xlabel("Époque")
    axes[0].set_ylabel("Exactitude (%)")
    axes[0].grid(True, linestyle="--", alpha=0.35)
    axes[0].legend(frameon=False)

    # Panel 2: Local YOLOv8s Transfer Learning Losses
    ep_y = [e["epoch"] for e in yolo_ft["epochs"]]
    axes[1].plot(ep_y, [e["train_box_loss"] for e in yolo_ft["epochs"]], "o-", color="#2563EB", label="Perte Boîte (CIoU)")
    axes[1].plot(ep_y, [e["train_cls_loss"] for e in yolo_ft["epochs"]], "s-", color="#E11D48", label="Perte Classe (BCE)")
    axes[1].plot(ep_y, [e["train_dfl_loss"] for e in yolo_ft["epochs"]], "^-", color="#D97706", label="Perte Bords (DFL)")
    axes[1].set_title("Transfer Learning YOLOv8s (RTX 3060)\nConvergence des Pertes d'Entraînement", fontsize=10.5, fontweight="bold")
    axes[1].set_xlabel("Époque")
    axes[1].set_ylabel("Valeur de perte")
    axes[1].grid(True, linestyle="--", alpha=0.35)
    axes[1].legend(frameon=False)

    # Panel 3: Local YOLOv8s Validation mAP@50 & mAP@50:95
    axes[2].plot(ep_y, [e["map50"] * 100 for e in yolo_ft["epochs"]], "o-", color="#059669", linewidth=2.3, label="mAP@50 Val (%)")
    axes[2].plot(ep_y, [e["map50_95"] * 100 for e in yolo_ft["epochs"]], "s--", color="#0891B2", linewidth=2.0, label="mAP@50:95 Val (%)")
    axes[2].set_title("Transfer Learning YOLOv8s (800 pages)\nProgression mAP sur Jeu de Validation", fontsize=10.5, fontweight="bold")
    axes[2].set_xlabel("Époque")
    axes[2].set_ylabel("mAP (%)")
    axes[2].grid(True, linestyle="--", alpha=0.35)
    axes[2].legend(frameon=False)

    fig.suptitle(
        "Courbes d'Apprentissage Réelles Exécutées sur GPU NVIDIA RTX 3060 (6 Go VRAM)",
        fontsize=13,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def make_fig06_three_model_comparison(cnn_m: dict, yolo_ft: dict, yolo_prod: dict, out_path: Path) -> None:
    models = [
        "1. CNN 4-Blocs\n(Scratch · Crops 800p)",
        "2. YOLOv8s Fine-Tuné\n(COCO→DocLayNet 800p)",
        "3. YOLOv8m-DocLayNet\n(Train 69 375p · Benchmark)",
    ]
    primary_metric = [
        cnn_m["best_val_accuracy"] * 100,
        yolo_ft["best_map50"] * 100,
        yolo_prod["map50"] * 100,
    ]
    f1_metric = [
        cnn_m["macro_f1"] * 100,
        max(e["precision"] * 2 * e["recall"] / max(1e-6, e["precision"] + e["recall"]) for e in yolo_ft["epochs"]) * 100,
        yolo_prod["macro_f1"] * 100,
    ]

    fig, ax = plt.subplots(figsize=(10.5, 4.8), dpi=200)
    x = np.arange(len(models))
    w = 0.34
    b1 = ax.bar(x - w / 2, primary_metric, w, label="Exactitude (CNN) / mAP@50 (YOLO) [%]", color=["#64748B", "#2563EB", "#059669"])
    b2 = ax.bar(x + w / 2, f1_metric, w, label="F1-Score Macro [%]", color=["#94A3B8", "#60A5FA", "#34D399"])

    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                h + 1.2,
                f"{h:.1f}%",
                ha="center",
                va="bottom",
                fontsize=9.5,
                fontweight="bold",
            )

    ax.set_ylim(0, 105)
    ax.set_xticks(x)
    ax.set_xticklabels(models, fontsize=10.5, fontweight="bold")
    ax.set_ylabel("Performance (%)", fontsize=11)
    ax.set_title(
        "Progression Expérimentale en 3 Niveaux : du CNN From Scratch au Modèle Déployé en Production",
        fontsize=12.2,
        fontweight="bold",
    )
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=False, loc="upper left", fontsize=10)
    fig.tight_layout()
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def make_fig07_confusion_matrix(yolo_prod: dict, out_path: Path) -> None:
    full_cm = np.array(yolo_prod["full_confusion_matrix_12x12"], dtype=np.float64)
    # Ultralytics raw matrix is [pred_0..10 + pred_bg, true_0..10 + true_bg]; transpose to [true_0..10, pred_0..10 + Non dét.]
    cm_true_vs_pred_incl_fn = full_cm[:, :11].T
    row_sums = cm_true_vs_pred_incl_fn.sum(axis=1, keepdims=True)
    cm_norm = np.divide(cm_true_vs_pred_incl_fn, np.maximum(row_sums, 1.0))

    x_labels = FR_SHORT_NAMES + ["Non dét."]
    fig, ax = plt.subplots(figsize=(10.2, 7.6), dpi=200)
    sns.heatmap(
        cm_norm,
        annot=True,
        fmt=".2f",
        cmap="Blues",
        xticklabels=x_labels,
        yticklabels=FR_SHORT_NAMES,
        cbar_kws={"label": "Proportion normalisée par support réel"},
        ax=ax,
        annot_kws={"size": 8.4},
    )
    ax.set_xlabel("Classe Prédite (conf = 0,001 ; tableau droite au seuil F1 optimal)", fontsize=10.3, fontweight="bold")
    ax.set_ylabel("Classe Réelle (Ground Truth — 200 pages Test)", fontsize=11, fontweight="bold")
    ax.set_title(
        "Matrice de Confusion Normalisée sur les 200 Pages de Test (11 Classes + Non Détectés)",
        fontsize=11.8,
        fontweight="bold",
        pad=12,
    )
    plt.xticks(rotation=35, ha="right")
    plt.yticks(rotation=0)
    fig.tight_layout()
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def make_fig08_gt_vs_pred(yolo_root: Path, weights_path: Path, out_path: Path) -> None:
    val_img_dir = yolo_root / "images" / "val"
    val_lbl_dir = yolo_root / "labels" / "val"
    all_imgs = sorted(val_img_dir.glob("*.jpg"))

    # Pick 2 complex pages (table + figure + multi-block)
    candidates: list[tuple[int, Path]] = []
    for p in all_imgs:
        boxes = _load_gt_boxes(val_lbl_dir / f"{p.stem}.txt", 1025, 1025)
        has_tbl_or_pic = any(b[0] in {6, 8} for b in boxes)
        if has_tbl_or_pic and 8 <= len(boxes) <= 28:
            candidates.append((len({b[0] for b in boxes}), p))
    candidates.sort(key=lambda x: x[0], reverse=True)
    chosen = [candidates[0][1], candidates[min(3, len(candidates) - 1)][1]]

    model = YOLO(str(weights_path))
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 9.2), dpi=200)

    for row_i, img_p in enumerate(chosen):
        im = Image.open(img_p).convert("RGB")
        w, h = im.size
        gt_boxes = _load_gt_boxes(val_lbl_dir / f"{img_p.stem}.txt", w, h)

        axes[row_i, 0].imshow(im)
        for cls_id, x1, y1, bw, bh in gt_boxes:
            cat = RAW_TO_CATEGORY[DOCLAYNET_CLASSES[cls_id]]
            col = CATEGORY_COLORS[cat]
            axes[row_i, 0].add_patch(
                patches.Rectangle((x1, y1), bw, bh, linewidth=1.8, edgecolor=col, facecolor=col + "22")
            )
        axes[row_i, 0].set_title(
            f"Vérité Terrain ({img_p.stem} — {len(gt_boxes)} régions)",
            fontsize=10.5,
            fontweight="bold",
        )
        axes[row_i, 0].axis("off")

        pred = model.predict(source=str(img_p), imgsz=1024, conf=0.30, iou=0.45, verbose=False)[0]
        axes[row_i, 1].imshow(im)
        n_pred = 0
        if pred.boxes is not None:
            for xyxy, conf, cls_t in zip(
                pred.boxes.xyxy.cpu().tolist(),
                pred.boxes.conf.cpu().tolist(),
                pred.boxes.cls.cpu().tolist(),
            ):
                n_pred += 1
                raw_lbl = pred.names[int(cls_t)]
                cat = RAW_TO_CATEGORY[raw_lbl]
                fr_cat = FR_UI_CAT_NAMES.get(cat, cat)
                col = CATEGORY_COLORS[cat]
                x1, y1, x2, y2 = xyxy
                axes[row_i, 1].add_patch(
                    patches.Rectangle((x1, y1), x2 - x1, y2 - y1, linewidth=1.8, edgecolor=col, facecolor=col + "22")
                )
                axes[row_i, 1].text(
                    x1,
                    max(14, y1 - 4),
                    f"{fr_cat} {conf*100:.0f}%",
                    fontsize=6.8,
                    color="white",
                    fontweight="bold",
                    bbox={"facecolor": col, "edgecolor": "none", "pad": 1.2},
                )
        axes[row_i, 1].set_title(
            f"Prédictions CNN YOLOv8m-DocLayNet ({n_pred} régions détectées)",
            fontsize=10.5,
            fontweight="bold",
            color="#1E3A8A",
        )
        axes[row_i, 1].axis("off")

    fig.suptitle(
        "Comparaison Qualitative : Vérité Terrain vs Segmentation CNN sur Pages Complexes",
        fontsize=13,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def make_fig00_cover_showcase(
    yolo_root: Path, weights_path: Path, assets_dir: Path, out_path: Path
) -> None:
    val_imgs = sorted((yolo_root / "images" / "val").glob("*.jpg"))
    val_lbl_dir = yolo_root / "labels" / "val"
    chosen = val_imgs[0]
    for p in val_imgs:
        bxs = _load_gt_boxes(val_lbl_dir / f"{p.stem}.txt", 1025, 1025)
        if any(b[0] == 8 for b in bxs) and any(b[0] == 6 for b in bxs):
            chosen = p
            break

    raw_im = Image.open(chosen).convert("RGB")
    model = YOLO(str(weights_path))
    pred = model.predict(source=str(chosen), imgsz=1024, conf=0.30, iou=0.45, verbose=False)[0]

    ui_shot = Image.open(assets_dir / "ui_overview.png").convert("RGB")
    gradcam_full = Image.open(assets_dir / "ui_custom_cnn_gradcam.png").convert("RGB")
    # Crop tightly around the bright Grad-CAM modal card so Panel 3 matches the clarity of Panels 1, 2, and 4
    gw, gh = gradcam_full.size
    gradcam_shot = gradcam_full.crop((int(gw * 0.28), int(gh * 0.19), int(gw * 0.72), int(gh * 0.81)))

    fig, axes = plt.subplots(
        1, 4, figsize=(14.4, 3.35), dpi=220, gridspec_kw={"width_ratios": [1.0, 1.0, 1.35, 1.55]}
    )
    fig.patch.set_facecolor("#F8FAFC")

    axes[0].imshow(raw_im)
    axes[0].set_title("1. Page PDF rendue en image", fontsize=9.8, fontweight="bold", color="#0F172A", pad=6)
    axes[0].set_xticks([])
    axes[0].set_yticks([])

    axes[1].imshow(raw_im)
    if pred.boxes is not None:
        for xyxy, cls_t in zip(pred.boxes.xyxy.cpu().tolist(), pred.boxes.cls.cpu().tolist()):
            cat = RAW_TO_CATEGORY[pred.names[int(cls_t)]]
            col = CATEGORY_COLORS[cat]
            x1, y1, x2, y2 = xyxy
            axes[1].add_patch(
                patches.Rectangle((x1, y1), x2 - x1, y2 - y1, linewidth=1.8, edgecolor=col, facecolor=col + "26")
            )
    axes[1].set_title("2. Segmentation CNN (YOLOv8m)", fontsize=9.8, fontweight="bold", color="#1E40AF", pad=6)
    axes[1].set_xticks([])
    axes[1].set_yticks([])

    axes[2].imshow(gradcam_shot)
    axes[2].set_title("3. Explicabilité Grad-CAM (CNN 4-Blocs)", fontsize=9.8, fontweight="bold", color="#4F46E5", pad=6)
    axes[2].set_xticks([])
    axes[2].set_yticks([])

    axes[3].imshow(ui_shot)
    axes[3].set_title("4. Explorateur Visuel StudyLens", fontsize=9.8, fontweight="bold", color="#059669", pad=6)
    axes[3].set_xticks([])
    axes[3].set_yticks([])

    for ax in axes:
        for spine in ax.spines.values():
            spine.set_edgecolor("#CBD5E1")
            spine.set_linewidth(1.1)

    fig.tight_layout(pad=0.6)
    fig.savefig(out_path, dpi=220, facecolor=fig.get_facecolor())
    plt.close(fig)


def generate_all_french_figures() -> None:
    settings = Settings()
    artifacts_dir = settings.project_root / "ml" / "artifacts"
    yolo_root = settings.project_root / "ml" / "datasets" / "doclaynet_yolo"
    figures_dir = settings.project_root / "presentation" / "assets" / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)

    ds = json.loads((artifacts_dir / "dataset_summary.json").read_text(encoding="utf-8"))
    cnn_m = json.loads((artifacts_dir / "custom_cnn_metrics.json").read_text(encoding="utf-8"))
    yolo_ft = json.loads((artifacts_dir / "yolo_transfer_metrics.json").read_text(encoding="utf-8"))
    yolo_prod = json.loads((artifacts_dir / "yolo_prod_eval.json").read_text(encoding="utf-8"))

    make_fig01_class_distribution(ds, figures_dir / "fig01_class_distribution_fr.png")
    make_fig02_ground_truth_grid(yolo_root, figures_dir / "fig02_ground_truth_grid_fr.png")
    make_fig03_preprocessing_pipeline(yolo_root, figures_dir / "fig03_preprocessing_pipeline_fr.png")
    make_fig05_training_curves(cnn_m, yolo_ft, figures_dir / "fig05_training_curves_fr.png")
    make_fig06_three_model_comparison(cnn_m, yolo_ft, yolo_prod, figures_dir / "fig06_three_model_comparison_fr.png")
    make_fig07_confusion_matrix(yolo_prod, figures_dir / "fig07_confusion_matrix_fr.png")
    make_fig08_gt_vs_pred(yolo_root, settings.yolo_weights_path, figures_dir / "fig08_gt_vs_pred_comparison_fr.png")
    ui_assets = settings.project_root / "presentation" / "assets"
    if (ui_assets / "ui_overview.png").exists() and (ui_assets / "ui_custom_cnn_gradcam.png").exists():
        make_fig00_cover_showcase(
            yolo_root,
            settings.yolo_weights_path,
            ui_assets,
            figures_dir / "fig00_cover_showcase.png",
        )
    print(f"[generate_figures_fr] Rendered all French presentation figures in {figures_dir}")


if __name__ == "__main__":
    generate_all_french_figures()
