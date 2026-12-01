from __future__ import annotations

import base64
import io
from pathlib import Path
import threading
from typing import Any

import cv2
import numpy as np
from PIL import Image
import torch
import torch.nn as nn
from torchvision import transforms

from backend.app.config import UI_CATEGORIES


class StudyLensRegionCNN(nn.Module):
    """4-Block Custom Convolutional Neural Network trained from scratch on document regions."""

    def __init__(self, num_classes: int = 7) -> None:
        super().__init__()
        self.block1 = nn.Sequential(
            nn.Conv2d(3, 32, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),
        )
        self.block2 = nn.Sequential(
            nn.Conv2d(32, 64, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),
        )
        self.block3 = nn.Sequential(
            nn.Conv2d(64, 128, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(128),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),
        )
        self.block4 = nn.Sequential(
            nn.Conv2d(128, 256, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),
        )
        self.pool = nn.AdaptiveAvgPool2d((1, 1))
        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Linear(256, 128),
            nn.ReLU(inplace=True),
            nn.Dropout(p=0.30),
            nn.Linear(128, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.block1(x)
        x = self.block2(x)
        x = self.block3(x)
        x = self.block4(x)
        x = self.pool(x)
        return self.classifier(x)


_INFER_TRANSFORM = transforms.Compose(
    [
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ]
)


def _merge_overlapping_boxes(
    boxes: list[tuple[int, int, int, int]], iou_thresh: float = 0.25
) -> list[tuple[int, int, int, int]]:
    if not boxes:
        return []
    rects = [list(b) for b in boxes]
    merged = True
    while merged:
        merged = False
        out: list[list[int]] = []
        used = [False] * len(rects)
        for i in range(len(rects)):
            if used[i]:
                continue
            cur = rects[i]
            for j in range(i + 1, len(rects)):
                if used[j]:
                    continue
                other = rects[j]
                ix1 = max(cur[0], other[0])
                iy1 = max(cur[1], other[1])
                ix2 = min(cur[2], other[2])
                iy2 = min(cur[3], other[3])
                iw = max(0, ix2 - ix1)
                ih = max(0, iy2 - iy1)
                inter = iw * ih
                if inter > 0:
                    a1 = max(1, (cur[2] - cur[0]) * (cur[3] - cur[1]))
                    a2 = max(1, (other[2] - other[0]) * (other[3] - other[1]))
                    overlap_min = inter / float(min(a1, a2))
                    union = a1 + a2 - inter
                    iou = inter / float(max(1, union))
                    if iou >= iou_thresh or overlap_min >= 0.65:
                        cur = [
                            min(cur[0], other[0]),
                            min(cur[1], other[1]),
                            max(cur[2], other[2]),
                            max(cur[3], other[3]),
                        ]
                        used[j] = True
                        merged = True
            out.append(cur)
        rects = out
    return [(r[0], r[1], r[2], r[3]) for r in rects]


class CustomCNNEngine:
    """Production runtime wrapper for StudyLensRegionCNN (crop classification, page segmentation & Grad-CAM)."""

    def __init__(self, weights_path: Path, device: str = "cpu") -> None:
        self.weights_path = Path(weights_path)
        self.device = torch.device(
            device if (device == "cuda" and torch.cuda.is_available()) else "cpu"
        )
        self._model: StudyLensRegionCNN | None = None
        self._loaded_mtime: float | None = None
        self._gradcam_lock = threading.Lock()

    def is_ready(self) -> bool:
        return self.weights_path.exists() and self.weights_path.stat().st_size > 100_000

    @property
    def model(self) -> StudyLensRegionCNN:
        if not self.is_ready():
            raise FileNotFoundError(
                f"Custom CNN weights not found at {self.weights_path}"
            )
        cur_mtime = self.weights_path.stat().st_mtime
        if self._model is None or self._loaded_mtime != cur_mtime:
            net = StudyLensRegionCNN(num_classes=len(UI_CATEGORIES))
            state = torch.load(
                self.weights_path, map_location=self.device, weights_only=True
            )
            net.load_state_dict(state)
            net.to(self.device)
            net.eval()
            self._model = net
            self._loaded_mtime = cur_mtime
        return self._model

    def classify_crops(self, crops: list[Image.Image]) -> list[dict[str, Any]]:
        if not crops:
            return []
        tensors = torch.stack(
            [_INFER_TRANSFORM(c.convert("RGB")) for c in crops]
        ).to(self.device)
        with torch.no_grad():
            logits = self.model(tensors)
            probs = torch.softmax(logits, dim=1).cpu().numpy()

        results: list[dict[str, Any]] = []
        for row in probs:
            best_idx = int(np.argmax(row))
            results.append(
                {
                    "category": UI_CATEGORIES[best_idx],
                    "confidence": round(float(row[best_idx]), 4),
                    "probabilities": {
                        UI_CATEGORIES[i]: round(float(row[i]), 4)
                        for i in range(len(UI_CATEGORIES))
                    },
                }
            )
        return results

    def explain_crop_gradcam(self, crop: Image.Image) -> dict[str, Any]:
        with self._gradcam_lock:
            net = self.model
            rgb = crop.convert("RGB")
            orig_w, orig_h = rgb.size

            activations: list[torch.Tensor] = []
            gradients: list[torch.Tensor] = []
            target_layer = net.block4[0]

            h1 = target_layer.register_forward_hook(
                lambda _m, _i, out: activations.append(out.detach())
            )
            h2 = target_layer.register_full_backward_hook(
                lambda _m, _gi, gout: gradients.append(gout[0].detach())
            )

            try:
                inp = _INFER_TRANSFORM(rgb).unsqueeze(0).to(self.device)
                inp.requires_grad_(True)
                net.zero_grad()
                logits = net(inp)
                probs = torch.softmax(logits, dim=1)[0]
                pred_idx = int(torch.argmax(probs).item())
                logits[0, pred_idx].backward()

                act = activations[0][0]
                grad = gradients[0][0]
                weights = grad.mean(dim=(1, 2), keepdim=True)
                cam = torch.relu((weights * act).sum(dim=0)).cpu().numpy()
                cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)

                cam_resized = np.asarray(
                    Image.fromarray(np.uint8(cam * 255)).resize(
                        (max(64, orig_w), max(64, orig_h)), Image.Resampling.BILINEAR
                    ),
                    dtype=np.float32,
                ) / 255.0
                base_resized = np.asarray(
                    rgb.resize(
                        (max(64, orig_w), max(64, orig_h)), Image.Resampling.BILINEAR
                    ),
                    dtype=np.float32,
                ) / 255.0
                jet_bgr = cv2.applyColorMap(
                    np.uint8(cam_resized * 255), cv2.COLORMAP_JET
                )
                jet_rgb = cv2.cvtColor(jet_bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
                blended = np.clip(0.56 * base_resized + 0.44 * jet_rgb, 0.0, 1.0)
                out_pil = Image.fromarray(np.uint8(blended * 255))

                buf = io.BytesIO()
                out_pil.save(buf, format="PNG")
                b64 = base64.b64encode(buf.getvalue()).decode("ascii")

                prob_vec = probs.detach().cpu().numpy()
                return {
                    "model": "StudyLensRegionCNN (4-Block Custom ConvNet)",
                    "predicted_category": UI_CATEGORIES[pred_idx],
                    "confidence": round(float(prob_vec[pred_idx]), 4),
                    "probabilities": {
                        UI_CATEGORIES[i]: round(float(prob_vec[i]), 4)
                        for i in range(len(UI_CATEGORIES))
                    },
                    "gradcam_data_url": f"data:image/png;base64,{b64}",
                }
            finally:
                h1.remove()
                h2.remove()

    @staticmethod
    def segment_page_proposals(pil_page: Image.Image) -> list[tuple[int, int, int, int]]:
        """Morphological document block proposal generator for pure Custom CNN mode."""
        arr = np.asarray(pil_page.convert("L"))
        h, w = arr.shape
        _, binary = cv2.threshold(arr, 235, 255, cv2.THRESH_BINARY_INV)

        kw = max(15, int(round(w * 0.045)))
        kh = max(9, int(round(h * 0.016)))
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (kw, kh))
        dilated = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel, iterations=2)

        contours, _ = cv2.findContours(
            dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        raw_boxes: list[tuple[int, int, int, int]] = []
        min_area = max(400, int(w * h * 0.0008))
        for cnt in contours:
            x, y, bw, bh = cv2.boundingRect(cnt)
            if bw < 28 or bh < 14 or (bw * bh) < min_area:
                continue
            if bw > 0.98 * w and bh > 0.98 * h:
                continue
            pad = 4
            raw_boxes.append(
                (
                    max(0, x - pad),
                    max(0, y - pad),
                    min(w, x + bw + pad),
                    min(h, y + bh + pad),
                )
            )
        return _merge_overlapping_boxes(raw_boxes)
