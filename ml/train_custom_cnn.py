from __future__ import annotations

import json
from pathlib import Path
import random
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms

from backend.app.config import UI_CATEGORIES, Settings
from backend.app.custom_cnn_model import StudyLensRegionCNN


FR_CATEGORY_LABELS: dict[str, str] = {
    "Title": "Titre / En-tête",
    "Paragraph": "Paragraphe",
    "Table": "Tableau",
    "Figure": "Figure / Image",
    "List": "Liste",
    "Formula": "Formule",
    "Caption": "Légende / Méta",
}


class RegionCropDataset(Dataset):
    def __init__(self, split_dir: Path, transform: transforms.Compose) -> None:
        self.samples: list[tuple[Path, int]] = []
        self.transform = transform
        for cls_idx, cat in enumerate(UI_CATEGORIES):
            cat_dir = split_dir / cat
            if not cat_dir.exists():
                continue
            for img_p in sorted(cat_dir.glob("*.jpg")):
                self.samples.append((img_p, cls_idx))

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int) -> tuple[torch.Tensor, int, str]:
        p, label = self.samples[idx]
        img = Image.open(p).convert("RGB")
        return self.transform(img), label, str(p)


def _generate_gradcam_figure_fr(
    model: StudyLensRegionCNN,
    val_dir: Path,
    device: torch.device,
    out_path: Path,
) -> None:
    model.eval()
    activations: list[torch.Tensor] = []
    gradients: list[torch.Tensor] = []

    target_layer = model.block4[0]  # Last Conv2d(128, 256)

    def fwd_hook(_m, _in, out):
        activations.append(out.detach())

    def bwd_hook(_m, _gin, gout):
        gradients.append(gout[0].detach())

    h1 = target_layer.register_forward_hook(fwd_hook)
    h2 = target_layer.register_full_backward_hook(bwd_hook)

    norm_tf = transforms.Compose(
        [
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ]
    )

    showcase_cats = ["Title", "Paragraph", "Table", "Figure"]
    fig, axes = plt.subplots(2, 4, figsize=(13.2, 6.2), dpi=200)

    try:
        for col, cat in enumerate(showcase_cats):
            candidates = sorted((val_dir / cat).glob("*.jpg"))
            img_path = candidates[min(2, len(candidates) - 1)]
            pil_img = Image.open(img_path).convert("RGB").resize((224, 224))
            inp = norm_tf(pil_img).unsqueeze(0).to(device)
            inp.requires_grad_(True)

            activations.clear()
            gradients.clear()
            model.zero_grad()
            logits = model(inp)
            probs = torch.softmax(logits, dim=1)[0]
            pred_idx = int(torch.argmax(probs).item())
            conf = float(probs[pred_idx].item())

            logits[0, pred_idx].backward()

            act = activations[0][0]  # (256, 28, 28)
            grad = gradients[0][0]   # (256, 28, 28)
            weights = grad.mean(dim=(1, 2), keepdim=True)
            cam = torch.relu((weights * act).sum(dim=0)).cpu().numpy()
            cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)

            cam_img = Image.fromarray(np.uint8(cam * 255)).resize(
                (224, 224), Image.Resampling.BILINEAR
            )
            cam_norm = np.asarray(cam_img, dtype=np.float32) / 255.0

            axes[0, col].imshow(pil_img)
            axes[0, col].set_title(
                f"Région : {FR_CATEGORY_LABELS[cat]}",
                fontsize=10.5,
                fontweight="bold",
                color="#0F172A",
            )
            axes[0, col].axis("off")

            axes[1, col].imshow(pil_img)
            axes[1, col].imshow(cam_norm, cmap="jet", alpha=0.46)
            pred_fr = FR_CATEGORY_LABELS[UI_CATEGORIES[pred_idx]]
            axes[1, col].set_title(
                f"Grad-CAM → {pred_fr} ({conf * 100:.0f}%)",
                fontsize=9.8,
                color="#1E3A8A",
                fontweight="bold",
            )
            axes[1, col].axis("off")

        fig.suptitle(
            "Interprétabilité Visuelle du CNN Personnalisé (Cartes d'Activation Grad-CAM — Bloc Conv 4)",
            fontsize=13,
            fontweight="bold",
            color="#0F172A",
            y=0.98,
        )
        fig.tight_layout(rect=[0, 0, 1, 0.94])
        out_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out_path, dpi=200)
    finally:
        h1.remove()
        h2.remove()
        plt.close(fig)


def train_and_evaluate_custom_cnn(epochs: int = 15) -> dict:
    random.seed(42)
    np.random.seed(42)
    torch.manual_seed(42)

    settings = Settings()
    crops_root = settings.project_root / "ml" / "datasets" / "doclaynet_crops"
    artifacts_dir = settings.project_root / "ml" / "artifacts"
    figures_dir = settings.project_root / "presentation" / "assets" / "figures"
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    train_tf = transforms.Compose(
        [
            transforms.Resize((224, 224)),
            transforms.ColorJitter(brightness=0.12, contrast=0.12),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ]
    )
    val_tf = transforms.Compose(
        [
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ]
    )

    train_ds = RegionCropDataset(crops_root / "train", train_tf)
    val_ds = RegionCropDataset(crops_root / "val", val_tf)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = StudyLensRegionCNN(num_classes=len(UI_CATEGORIES)).to(device)

    total_params = sum(p.numel() for p in model.parameters())
    trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)

    # Inverse-frequency class weights to handle class imbalance cleanly
    cls_counts = np.zeros(len(UI_CATEGORIES), dtype=np.float32)
    for _, lbl in train_ds.samples:
        cls_counts[lbl] += 1.0
    cls_weights = (cls_counts.sum() / (len(UI_CATEGORIES) * np.maximum(cls_counts, 1.0))) ** 0.5
    criterion = nn.CrossEntropyLoss(
        weight=torch.tensor(cls_weights, dtype=torch.float32, device=device)
    )

    optimizer = torch.optim.AdamW(model.parameters(), lr=9e-4, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs, eta_min=2e-5)

    train_loader = DataLoader(train_ds, batch_size=32, shuffle=True, num_workers=2, pin_memory=True)
    val_loader = DataLoader(val_ds, batch_size=32, shuffle=False, num_workers=2, pin_memory=True)

    history: list[dict] = []
    best_val_acc = 0.0
    best_state = None
    t0 = time.perf_counter()

    print(
        f"[custom_cnn] Training 4-block CNN ({total_params:,} params) on {len(train_ds)} train / {len(val_ds)} val crops ({device})..."
    )
    for epoch in range(1, epochs + 1):
        model.train()
        tr_loss_sum, tr_correct, tr_total = 0.0, 0, 0
        for xb, yb, _ in train_loader:
            xb = xb.to(device, non_blocking=True)
            yb = yb.to(device, non_blocking=True)
            optimizer.zero_grad()
            logits = model(xb)
            loss = criterion(logits, yb)
            loss.backward()
            optimizer.step()

            tr_loss_sum += float(loss.item()) * xb.size(0)
            preds = torch.argmax(logits, dim=1)
            tr_correct += int((preds == yb).sum().item())
            tr_total += xb.size(0)

        scheduler.step()

        model.eval()
        val_loss_sum, val_correct, val_total = 0.0, 0, 0
        with torch.no_grad():
            for xb, yb, _ in val_loader:
                xb = xb.to(device, non_blocking=True)
                yb = yb.to(device, non_blocking=True)
                logits = model(xb)
                loss = criterion(logits, yb)
                val_loss_sum += float(loss.item()) * xb.size(0)
                preds = torch.argmax(logits, dim=1)
                val_correct += int((preds == yb).sum().item())
                val_total += xb.size(0)

        tr_loss = tr_loss_sum / max(1, tr_total)
        tr_acc = tr_correct / max(1, tr_total)
        va_loss = val_loss_sum / max(1, val_total)
        va_acc = val_correct / max(1, val_total)

        if va_acc >= best_val_acc:
            best_val_acc = va_acc
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}

        history.append(
            {
                "epoch": epoch,
                "train_loss": round(tr_loss, 4),
                "train_acc": round(tr_acc, 4),
                "val_loss": round(va_loss, 4),
                "val_acc": round(va_acc, 4),
                "lr": round(float(optimizer.param_groups[0]["lr"]), 6),
            }
        )
        print(
            f"  Epoch {epoch:02d}/{epochs} | train_loss={tr_loss:.4f} acc={tr_acc*100:.1f}% | val_loss={va_loss:.4f} acc={va_acc*100:.1f}%"
        )

    elapsed_s = time.perf_counter() - t0
    assert best_state is not None
    model.load_state_dict(best_state)
    weights_out = settings.models_dir / "custom_region_cnn.pt"
    torch.save(best_state, weights_out)

    # Full validation evaluation
    model.eval()
    y_true: list[int] = []
    y_pred: list[int] = []
    t_inf0 = time.perf_counter()
    with torch.no_grad():
        for xb, yb, _ in val_loader:
            xb = xb.to(device)
            logits = model(xb)
            preds = torch.argmax(logits, dim=1).cpu().tolist()
            y_pred.extend(preds)
            y_true.extend(yb.tolist())
    ms_per_crop = ((time.perf_counter() - t_inf0) * 1000.0) / max(1, len(y_true))

    acc = float(accuracy_score(y_true, y_pred))
    macro_f1 = float(f1_score(y_true, y_pred, average="macro"))
    weighted_f1 = float(f1_score(y_true, y_pred, average="weighted"))
    cm = confusion_matrix(y_true, y_pred, labels=list(range(len(UI_CATEGORIES)))).tolist()
    report = classification_report(
        y_true,
        y_pred,
        labels=list(range(len(UI_CATEGORIES))),
        target_names=list(UI_CATEGORIES),
        output_dict=True,
        zero_division=0,
    )

    _generate_gradcam_figure_fr(
        model=model,
        val_dir=crops_root / "val",
        device=device,
        out_path=figures_dir / "fig04_custom_cnn_gradcam_fr.png",
    )

    metrics = {
        "model_name": "StudyLensRegionCNN (4-Block Custom ConvNet From Scratch)",
        "input_shape": [224, 224, 3],
        "num_classes": len(UI_CATEGORIES),
        "categories": list(UI_CATEGORIES),
        "total_parameters": int(total_params),
        "trainable_parameters": int(trainable_params),
        "layer_breakdown": [
            {"stage": "Block 1", "ops": "Conv2d(3→32, 3×3) + BN + ReLU + MaxPool(2×2)", "out_shape": "112×112×32", "params": 928},
            {"stage": "Block 2", "ops": "Conv2d(32→64, 3×3) + BN + ReLU + MaxPool(2×2)", "out_shape": "56×56×64", "params": 18560},
            {"stage": "Block 3", "ops": "Conv2d(64→128, 3×3) + BN + ReLU + MaxPool(2×2)", "out_shape": "28×28×128", "params": 73984},
            {"stage": "Block 4", "ops": "Conv2d(128→256, 3×3) + BN + ReLU + MaxPool(2×2)", "out_shape": "14×14×256", "params": 295424},
            {"stage": "Head", "ops": "AdaptiveAvgPool(1×1) + Dense(256→128) + Dropout(0.3) + Dense(7)", "out_shape": "7", "params": 33800 - 7 + 7},
        ],
        "train_samples": len(train_ds),
        "val_samples": len(val_ds),
        "training_seconds": round(elapsed_s, 2),
        "ms_per_crop": round(ms_per_crop, 3),
        "best_val_accuracy": round(acc, 4),
        "macro_f1": round(macro_f1, 4),
        "weighted_f1": round(weighted_f1, 4),
        "epochs": history,
        "per_class": {
            cat: {
                "precision": round(float(report[cat]["precision"]), 4),
                "recall": round(float(report[cat]["recall"]), 4),
                "f1": round(float(report[cat]["f1-score"]), 4),
                "support": int(report[cat]["support"]),
            }
            for cat in UI_CATEGORIES
        },
        "confusion_matrix": cm,
    }

    out_json = artifacts_dir / "custom_cnn_metrics.json"
    out_json.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(
        f"[custom_cnn] Saved {out_json} (best_val_acc={acc*100:.1f}%, macro_f1={macro_f1:.3f}, time={elapsed_s:.1f}s)"
    )
    return metrics


if __name__ == "__main__":
    train_and_evaluate_custom_cnn()
