from __future__ import annotations

import json
import math
from pathlib import Path
import nbformat


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS_DIR = PROJECT_ROOT / "ml" / "artifacts"
FIGURES_DIR = PROJECT_ROOT / "presentation" / "assets" / "figures"
NOTEBOOK_PATH = PROJECT_ROOT / "notebooks" / "StudyLens_CNN_Experiments.ipynb"

REQUIRED_FIGURES = (
    "fig01_class_distribution_fr.png",
    "fig02_ground_truth_grid_fr.png",
    "fig03_preprocessing_pipeline_fr.png",
    "fig04_custom_cnn_gradcam_fr.png",
    "fig05_training_curves_fr.png",
    "fig06_three_model_comparison_fr.png",
    "fig07_confusion_matrix_fr.png",
    "fig08_gt_vs_pred_comparison_fr.png",
)


def test_ml_json_metrics_and_french_figures_contract():
    ds_file = ARTIFACTS_DIR / "dataset_summary.json"
    cnn_file = ARTIFACTS_DIR / "custom_cnn_metrics.json"
    yolo_ft_file = ARTIFACTS_DIR / "yolo_transfer_metrics.json"
    yolo_prod_file = ARTIFACTS_DIR / "yolo_prod_eval.json"

    for f in (ds_file, cnn_file, yolo_ft_file, yolo_prod_file):
        assert f.exists(), f"Missing artifact JSON: {f}"

    ds = json.loads(ds_file.read_text(encoding="utf-8"))
    assert ds["train_pages"] == 800
    assert ds["test_pages"] == 200
    for cls_name in ("Picture", "Table", "Formula", "Title", "Text"):
        assert ds["train_class_counts"].get(cls_name, 0) > 0
        assert ds["test_class_counts"].get(cls_name, 0) > 0

    cnn = json.loads(cnn_file.read_text(encoding="utf-8"))
    assert cnn["total_parameters"] > 100_000
    assert len(cnn["epochs"]) >= 10
    assert 0.30 < cnn["best_val_accuracy"] <= 1.0
    assert not math.isnan(cnn["macro_f1"])

    yolo_ft = json.loads(yolo_ft_file.read_text(encoding="utf-8"))
    assert len(yolo_ft["epochs"]) >= 10
    assert 0.25 < yolo_ft["best_map50"] <= 1.0

    yolo_prod = json.loads(yolo_prod_file.read_text(encoding="utf-8"))
    assert 0.50 < yolo_prod["map50"] <= 1.0
    assert 0.35 < yolo_prod["map50_95"] <= 1.0
    assert yolo_prod["ms_per_page"] > 0.0
    assert len(yolo_prod["per_class"]) == 11
    diag_sum = sum(yolo_prod["confusion_matrix_11x11"][i][i] for i in range(11))
    assert diag_sum > 500, f"Confusion matrix diagonal unexpectedly empty: {diag_sum}"

    for fig_name in REQUIRED_FIGURES:
        fig_path = FIGURES_DIR / fig_name
        assert fig_path.exists(), f"Missing French figure: {fig_path}"
        assert fig_path.stat().st_size > 20_000, f"Figure suspiciously small: {fig_path}"

    assert NOTEBOOK_PATH.exists(), f"Missing executed notebook: {NOTEBOOK_PATH}"
    nb = nbformat.read(NOTEBOOK_PATH, as_version=4)
    code_cells = [c for c in nb.cells if c.cell_type == "code"]
    assert len(code_cells) >= 4
    assert any(len(c.get("outputs", [])) > 0 for c in code_cells)
