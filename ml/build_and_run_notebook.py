from __future__ import annotations

from pathlib import Path
from nbclient import NotebookClient
import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

from backend.app.config import Settings


def build_and_execute_notebook() -> Path:
    settings = Settings()
    nb_dir = settings.project_root / "notebooks"
    nb_dir.mkdir(parents=True, exist_ok=True)
    nb_path = nb_dir / "StudyLens_CNN_Experiments.ipynb"

    nb = new_notebook()
    nb.metadata["kernelspec"] = {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3",
    }

    nb.cells = [
        new_markdown_cell(
            "# StudyLens — Deep Learning Experiments on IBM DocLayNet v1.1\n"
            "**EMSI 5IIR-DDSI · Topic 9:** *Application de compréhension visuelle et d'indexation automatique de documents PDF*\n\n"
            "This notebook documents and reproduces the three-stage Convolutional Neural Network study powering **StudyLens**:\n"
            "1. **Dataset Exploration:** Official `docling-project/DocLayNet-v1.1` subset (`800` train / `200` unseen test pages across 11 layout classes).\n"
            "2. **Baseline Custom 4-Block CNN (`StudyLensRegionCNN`):** Trained from scratch on `224×224` cropped document regions with Grad-CAM visual interpretability.\n"
            "3. **Multi-Scale CNN Layout Detection (`YOLOv8s` Transfer Learning & `YOLOv8m-DocLayNet` Held-Out Benchmark):** End-to-end bounding-box segmentation and 11-class evaluation."
        ),
        new_code_cell(
            "import json\n"
            "from pathlib import Path\n"
            "import pandas as pd\n"
            "import torch\n"
            "from IPython.display import Image as IPyImage, display\n\n"
            "ROOT = Path('..').resolve()\n"
            "ARTIFACTS = ROOT / 'ml' / 'artifacts'\n"
            "FIGURES = ROOT / 'presentation' / 'assets' / 'figures'\n"
            "print('PyTorch:', torch.__version__, '| CUDA available:', torch.cuda.is_available())\n"
            "if torch.cuda.is_available():\n"
            "    print('GPU:', torch.cuda.get_device_name(0))"
        ),
        new_markdown_cell("## 1. Official IBM DocLayNet v1.1 Dataset Distribution"),
        new_code_cell(
            "ds = json.loads((ARTIFACTS / 'dataset_summary.json').read_text())\n"
            "dist_df = pd.DataFrame({\n"
            "    'Class': ds['classes'],\n"
            "    'Train Regions (800p)': [ds['train_class_counts'][c] for c in ds['classes']],\n"
            "    'Test Regions (200p)': [ds['test_class_counts'][c] for c in ds['classes']],\n"
            "})\n"
            "print(f\"Train pages: {ds['train_pages']} | Held-out Test pages: {ds['test_pages']}\")\n"
            "display(dist_df)\n"
            "display(IPyImage(filename=str(FIGURES / 'fig01_class_distribution_fr.png'), width=850))"
        ),
        new_markdown_cell("## 2. Custom 4-Block CNN Classifier (From Scratch) & Grad-CAM"),
        new_code_cell(
            "import sys\n"
            "sys.path.insert(0, str(ROOT))\n"
            "from ml.train_custom_cnn import StudyLensRegionCNN\n\n"
            "cnn_metrics = json.loads((ARTIFACTS / 'custom_cnn_metrics.json').read_text())\n"
            "model_cnn = StudyLensRegionCNN(num_classes=cnn_metrics['num_classes'])\n"
            "print(model_cnn)\n"
            "print(f\"Total Parameters: {cnn_metrics['total_parameters']:,} | Best Val Accuracy: {cnn_metrics['best_val_accuracy']*100:.2f}% | Macro F1: {cnn_metrics['macro_f1']:.4f}\")\n"
            "display(pd.DataFrame(cnn_metrics['per_class']).T)\n"
            "display(IPyImage(filename=str(FIGURES / 'fig04_custom_cnn_gradcam_fr.png'), width=850))"
        ),
        new_markdown_cell("## 3. Local YOLOv8s Transfer Learning Curves (COCO → DocLayNet 800p)"),
        new_code_cell(
            "yolo_ft = json.loads((ARTIFACTS / 'yolo_transfer_metrics.json').read_text())\n"
            "print(f\"Model: {yolo_ft['model_name']} | Params: {yolo_ft['parameters']:,}\")\n"
            "print(f\"Best Val mAP@50: {yolo_ft['best_map50']*100:.2f}% | Best mAP@50:95: {yolo_ft['best_map50_95']*100:.2f}%\")\n"
            "display(pd.DataFrame(yolo_ft['epochs']).tail(6))\n"
            "display(IPyImage(filename=str(FIGURES / 'fig05_training_curves_fr.png'), width=880))"
        ),
        new_markdown_cell("## 4. Held-Out Benchmark of Production `YOLOv8m-DocLayNet` (200 Unseen Test Pages)"),
        new_code_cell(
            "yolo_prod = json.loads((ARTIFACTS / 'yolo_prod_eval.json').read_text())\n"
            "print(f\"Deployed Model: {yolo_prod['model_name']}\")\n"
            "print(f\"mAP@50: {yolo_prod['map50']*100:.2f}% | mAP@50:95: {yolo_prod['map50_95']*100:.2f}% | Precision: {yolo_prod['precision']*100:.2f}% | Recall: {yolo_prod['recall']*100:.2f}% | Speed: {yolo_prod['ms_per_page']:.1f} ms/page\")\n"
            "display(pd.DataFrame(yolo_prod['per_class']))\n"
            "display(IPyImage(filename=str(FIGURES / 'fig06_three_model_comparison_fr.png'), width=760))\n"
            "display(IPyImage(filename=str(FIGURES / 'fig07_confusion_matrix_fr.png'), width=720))\n"
            "display(IPyImage(filename=str(FIGURES / 'fig08_gt_vs_pred_comparison_fr.png'), width=760))"
        ),
    ]

    client = NotebookClient(
        nb,
        timeout=300,
        kernel_name="python3",
        resources={"metadata": {"path": str(nb_dir)}},
    )
    client.execute()
    nbformat.write(nb, nb_path)
    print(f"[notebook] Executed and saved {nb_path} ({nb_path.stat().st_size / 1024:.1f} KB)")
    return nb_path


if __name__ == "__main__":
    build_and_execute_notebook()
