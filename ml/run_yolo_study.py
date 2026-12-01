from __future__ import annotations

import json
from pathlib import Path
import time

import pandas as pd
import torch
from ultralytics import YOLO

from backend.app.config import DOCLAYNET_CLASSES, Settings
from ml.download_weights import ensure_yolo_weights


def run_yolo_experiments(ft_epochs: int = 12, skip_ft_if_exists: bool = False) -> tuple[dict, dict]:
    settings = Settings()
    ml_dir = settings.project_root / "ml"
    yolo_yaml = ml_dir / "datasets" / "doclaynet_yolo" / "doclaynet.yaml"
    runs_dir = ml_dir / "runs"
    artifacts_dir = ml_dir / "artifacts"
    artifacts_dir.mkdir(parents=True, exist_ok=True)

    ds_summary = json.loads(
        (artifacts_dir / "dataset_summary.json").read_text(encoding="utf-8")
    )
    device = 0 if torch.cuda.is_available() else "cpu"

    # 1. Local Transfer Learning: COCO-pretrained yolov8s.pt -> 800-page DocLayNet-v1.1 train split
    ft_json_path = artifacts_dir / "yolo_transfer_metrics.json"
    if skip_ft_if_exists and ft_json_path.exists():
        ft_metrics = json.loads(ft_json_path.read_text(encoding="utf-8"))
        print("[yolo_study] Reusing existing local YOLOv8s Transfer Learning metrics.")
    else:
        print(
            f"[yolo_study] Starting {ft_epochs}-epoch Transfer Learning (yolov8s.pt COCO -> DocLayNet 800p) on device={device}..."
        )
        t_ft0 = time.perf_counter()
        base_weights = settings.models_dir / "yolov8s.pt"
        ft_model = YOLO(str(base_weights) if base_weights.exists() else "yolov8s.pt")
        ft_model.train(
            data=str(yolo_yaml),
            epochs=ft_epochs,
            imgsz=896,
            batch=4,
            workers=2,
            device=device,
            project=str(runs_dir),
            name="yolov8s_doclaynet_ft",
            exist_ok=True,
            pretrained=True,
            optimizer="AdamW",
            lr0=5e-4,
            cos_lr=True,
            seed=42,
            plots=False,
            verbose=True,
        )
        ft_seconds = time.perf_counter() - t_ft0

        csv_path = runs_dir / "yolov8s_doclaynet_ft" / "results.csv"
        df = pd.read_csv(csv_path)
        df.columns = [c.strip() for c in df.columns]

        ft_history: list[dict] = []
        for _, row in df.iterrows():
            ft_history.append(
                {
                    "epoch": int(row["epoch"]),
                    "train_box_loss": round(float(row["train/box_loss"]), 4),
                    "train_cls_loss": round(float(row["train/cls_loss"]), 4),
                    "train_dfl_loss": round(float(row["train/dfl_loss"]), 4),
                    "val_box_loss": round(float(row["val/box_loss"]), 4),
                    "val_cls_loss": round(float(row["val/cls_loss"]), 4),
                    "precision": round(float(row["metrics/precision(B)"]), 4),
                    "recall": round(float(row["metrics/recall(B)"]), 4),
                    "map50": round(float(row["metrics/mAP50(B)"]), 4),
                    "map50_95": round(float(row["metrics/mAP50-95(B)"]), 4),
                }
            )

        best_map50 = max(item["map50"] for item in ft_history)
        best_map50_95 = max(item["map50_95"] for item in ft_history)
        ft_params = sum(p.numel() for p in ft_model.model.parameters())

        ft_metrics = {
            "model_name": "YOLOv8s Fine-Tuned Locally (COCO → DocLayNet-v1.1 800 pages)",
            "base_checkpoint": "yolov8s.pt (COCO Pretrained)",
            "train_pages": ds_summary["train_pages"],
            "val_pages": ds_summary["test_pages"],
            "imgsz": 896,
            "batch_size": 4,
            "parameters": int(ft_params),
            "training_seconds": round(ft_seconds, 2),
            "best_map50": round(best_map50, 4),
            "best_map50_95": round(best_map50_95, 4),
            "epochs": ft_history,
        }
        ft_json_path.write_text(json.dumps(ft_metrics, indent=2), encoding="utf-8")
        print(
            f"[yolo_study] Local YOLOv8s FT complete in {ft_seconds:.1f}s: best mAP@50={best_map50:.4f}"
        )

    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    # 2. Held-out Benchmark Evaluation of Deployed Production Model (yolov8m-doclaynet.pt)
    prod_weights = ensure_yolo_weights(settings.models_dir, "yolov8m-doclaynet.pt")
    prod_model = YOLO(str(prod_weights))
    prod_params = sum(p.numel() for p in prod_model.model.parameters())

    print(
        "[yolo_study] Evaluating production yolov8m-doclaynet.pt on 200 unseen DocLayNet-v1.1 test pages..."
    )
    val_res = prod_model.val(
        data=str(yolo_yaml),
        split="val",
        imgsz=1024,
        batch=4,
        conf=0.001,
        iou=0.50,
        device=device,
        project=str(runs_dir),
        name="yolov8m_prod_eval",
        exist_ok=True,
        plots=True,
        verbose=True,
    )

    ap_cls_map = {int(cid): i for i, cid in enumerate(val_res.box.ap_class_index)}
    per_class: list[dict] = []
    for cls_id, cls_name in enumerate(DOCLAYNET_CLASSES):
        support = int(ds_summary["test_class_counts"].get(cls_name, 0))
        if cls_id in ap_cls_map:
            idx = ap_cls_map[cls_id]
            p_val = float(val_res.box.p[idx])
            r_val = float(val_res.box.r[idx])
            f1_val = float(val_res.box.f1[idx])
            ap50_val = float(val_res.box.ap50[idx])
            ap_val = float(val_res.box.ap[idx])
        else:
            p_val = r_val = f1_val = ap50_val = ap_val = 0.0
        per_class.append(
            {
                "class_id": cls_id,
                "class_name": cls_name,
                "precision": round(p_val, 4),
                "recall": round(r_val, 4),
                "f1": round(f1_val, 4),
                "map50": round(ap50_val, 4),
                "map50_95": round(ap_val, 4),
                "support": support,
            }
        )

    # Ultralytics ConfusionMatrix has shape (nc+1, nc+1) with [predicted, true]; transpose [:11, :11] -> [true, predicted]
    raw_cm = val_res.confusion_matrix.matrix
    cm_11_true_pred = raw_cm[:11, :11].T.astype(float).tolist()

    # Measure real single-page inference latency on RTX 3060 (after 3 warmup pages)
    val_images = sorted((ml_dir / "datasets" / "doclaynet_yolo" / "images" / "val").glob("*.jpg"))
    for w_img in val_images[:3]:
        prod_model.predict(source=str(w_img), imgsz=1024, conf=0.25, device=device, verbose=False)
    if torch.cuda.is_available():
        torch.cuda.synchronize()
    t_lat0 = time.perf_counter()
    measured_pages = val_images[:30]
    for m_img in measured_pages:
        prod_model.predict(source=str(m_img), imgsz=1024, conf=0.25, device=device, verbose=False)
    if torch.cuda.is_available():
        torch.cuda.synchronize()
    ms_per_page = ((time.perf_counter() - t_lat0) * 1000.0) / max(1, len(measured_pages))

    mean_p = float(val_res.box.mp)
    mean_r = float(val_res.box.mr)
    macro_f1 = (
        2 * mean_p * mean_r / (mean_p + mean_r) if (mean_p + mean_r) > 0 else 0.0
    )

    prod_eval = {
        "model_name": "YOLOv8m-DocLayNet (CSPDarknet-m + PAN-FPN, 80,863 pages)",
        "weights_file": "yolov8m-doclaynet.pt",
        "parameters": int(prod_params),
        "test_pages": ds_summary["test_pages"],
        "imgsz": 1024,
        "device": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU",
        "ms_per_page": round(ms_per_page, 2),
        "precision": round(mean_p, 4),
        "recall": round(mean_r, 4),
        "macro_f1": round(macro_f1, 4),
        "map50": round(float(val_res.box.map50), 4),
        "map50_95": round(float(val_res.box.map), 4),
        "per_class": per_class,
        "confusion_matrix_11x11": cm_11_true_pred,
        "full_confusion_matrix_12x12": raw_cm.tolist(),
    }

    prod_json_path = artifacts_dir / "yolo_prod_eval.json"
    prod_json_path.write_text(json.dumps(prod_eval, indent=2), encoding="utf-8")
    print(
        f"[yolo_study] Production YOLOv8m eval: mAP@50={prod_eval['map50']:.4f}, mAP@50:95={prod_eval['map50_95']:.4f}, latency={ms_per_page:.1f} ms/page"
    )
    return ft_metrics, prod_eval


if __name__ == "__main__":
    import sys

    run_yolo_experiments(skip_ft_if_exists="--eval-only" in sys.argv)
