from __future__ import annotations

from datetime import datetime, timezone
import logging
from pathlib import Path
import re
import shutil
import time
from typing import Any
import uuid

from PIL import Image
import pymupdf
import pytesseract
from ultralytics import YOLO

from backend.app.config import RAW_TO_CATEGORY, Settings
from backend.app.custom_cnn_model import CustomCNNEngine
from backend.app.database import IndexDatabase
from ml.download_weights import ensure_yolo_weights

logger = logging.getLogger("studylens.vision")

CATEGORY_TO_REPRESENTATIVE_RAW: dict[str, str] = {
    "Title": "Title",
    "Paragraph": "Text",
    "Table": "Table",
    "Figure": "Picture",
    "List": "List-item",
    "Formula": "Formula",
    "Caption": "Caption",
}

TEXT_BEARING_LABELS = frozenset(
    {
        "Title",
        "Section-header",
        "Text",
        "Table",
        "List-item",
        "Caption",
        "Footnote",
        "Page-header",
        "Page-footer",
    }
)


def _clean_extracted_text(raw: str) -> str:
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in raw.splitlines()]
    non_empty = [ln for ln in lines if ln]
    return "\n".join(non_empty)


class VisionEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.settings.ensure_dirs()
        self.device = settings.get_device()
        self._model: YOLO | None = None
        self.custom_cnn = CustomCNNEngine(
            weights_path=self.settings.models_dir / "custom_region_cnn.pt",
            device=self.device,
        )

    @property
    def model(self) -> YOLO:
        if self._model is None:
            weights = ensure_yolo_weights(
                self.settings.models_dir, self.settings.yolo_weights_filename
            )
            self._model = YOLO(str(weights))
        return self._model

    @staticmethod
    def clamp_bbox(
        bbox: tuple[float, float, float, float] | list[float],
        width: int,
        height: int,
    ) -> tuple[int, int, int, int]:
        x1 = max(0, min(width - 1, int(round(bbox[0]))))
        y1 = max(0, min(height - 1, int(round(bbox[1]))))
        x2 = max(x1 + 1, min(width, int(round(bbox[2]))))
        y2 = max(y1 + 1, min(height, int(round(bbox[3]))))
        return x1, y1, x2, y2

    @staticmethod
    def sort_regions_reading_order(
        regions: list[dict[str, Any]], page_width: int
    ) -> list[dict[str, Any]]:
        if not regions:
            return []

        wide_thresh = 0.55 * page_width
        mid_x = 0.50 * page_width

        by_y = sorted(regions, key=lambda r: (r["bbox_px"][1], r["bbox_px"][0]))

        ordered: list[dict[str, Any]] = []
        band: list[dict[str, Any]] = []

        def flush_band(items: list[dict[str, Any]]) -> None:
            if not items:
                return
            left_col = [
                r for r in items if 0.5 * (r["bbox_px"][0] + r["bbox_px"][2]) < mid_x
            ]
            right_col = [
                r for r in items if 0.5 * (r["bbox_px"][0] + r["bbox_px"][2]) >= mid_x
            ]
            if left_col and right_col:
                left_sorted = sorted(
                    left_col, key=lambda r: (r["bbox_px"][1], r["bbox_px"][0])
                )
                right_sorted = sorted(
                    right_col, key=lambda r: (r["bbox_px"][1], r["bbox_px"][0])
                )
                ordered.extend(left_sorted)
                ordered.extend(right_sorted)
            else:
                ordered.extend(
                    sorted(items, key=lambda r: (r["bbox_px"][1], r["bbox_px"][0]))
                )

        for reg in by_y:
            x1, _, x2, _ = reg["bbox_px"]
            w = x2 - x1
            spans_center = x1 < 0.42 * page_width and x2 > 0.58 * page_width
            if w > wide_thresh or spans_center:
                flush_band(band)
                band = []
                ordered.append(reg)
            else:
                band.append(reg)
        flush_band(band)

        result: list[dict[str, Any]] = []
        for idx, reg in enumerate(ordered):
            result.append({**reg, "reading_order": idx})
        return result

    def process_pdf(
        self,
        pdf_path: Path,
        original_filename: str,
        db: IndexDatabase,
        doc_id: str | None = None,
        engine_mode: str = "yolov8m",
    ) -> dict[str, Any]:
        if engine_mode not in {"yolov8m", "custom_cnn", "hybrid"}:
            raise ValueError(f"Unsupported engine_mode: {engine_mode}")
        if engine_mode in {"custom_cnn", "hybrid"} and not self.custom_cnn.is_ready():
            raise RuntimeError("Custom CNN checkpoint is not available.")

        doc_id = doc_id or uuid.uuid4().hex[:12]
        run_tag = uuid.uuid4().hex[:6]
        canonical_pdf = self.settings.uploads_dir / f"{doc_id}.pdf"
        if pdf_path.resolve() != canonical_pdf.resolve():
            shutil.copy2(pdf_path, canonical_pdf)

        page_out_dir = self.settings.pages_dir / doc_id
        crop_out_dir = self.settings.crops_dir / doc_id
        page_out_dir.mkdir(parents=True, exist_ok=True)
        crop_out_dir.mkdir(parents=True, exist_ok=True)
        old_crops = set(crop_out_dir.glob("*.png"))

        # Ensure chosen vision model is warmed up before measuring per-page latency
        if engine_mode in {"yolov8m", "hybrid"}:
            _ = self.model
        if engine_mode in {"custom_cnn", "hybrid"}:
            _ = self.custom_cnn.model

        t0 = time.perf_counter()
        pdf_doc = pymupdf.open(pdf_path)
        try:
            page_count = pdf_doc.page_count
            if page_count < 1:
                raise ValueError("PDF has zero pages.")

            pages_meta: list[dict[str, Any]] = []
            all_regions: list[dict[str, Any]] = []
            dpi = self.settings.render_dpi
            px_to_pt = 72.0 / float(dpi)

            for page_idx in range(page_count):
                page_num = page_idx + 1
                page = pdf_doc[page_idx]
                pix = page.get_pixmap(dpi=dpi, alpha=False)
                width, height = pix.width, pix.height

                page_rel = f"pages/{doc_id}/page_{page_num}.png"
                page_img_path = self.settings.data_dir / page_rel
                pix.save(str(page_img_path))

                pages_meta.append(
                    {
                        "doc_id": doc_id,
                        "page_number": page_num,
                        "width": width,
                        "height": height,
                        "image_rel_path": page_rel,
                    }
                )

                pil_page = Image.open(page_img_path).convert("RGB")
                raw_page_regions: list[dict[str, Any]] = []

                if engine_mode == "custom_cnn":
                    proposals = self.custom_cnn.segment_page_proposals(pil_page)
                    crops = [pil_page.crop(b) for b in proposals]
                    cnn_preds = self.custom_cnn.classify_crops(crops)
                    for det_idx, (box, cpred) in enumerate(zip(proposals, cnn_preds)):
                        x1, y1, x2, y2 = self.clamp_bbox(box, width, height)
                        cat = cpred["category"]
                        conf = float(cpred["confidence"])
                        if conf < self.settings.min_store_conf:
                            continue
                        raw_page_regions.append(
                            {
                                "_det_idx": det_idx,
                                "label_raw": CATEGORY_TO_REPRESENTATIVE_RAW.get(cat, "Text"),
                                "category": cat,
                                "confidence": round(conf, 4),
                                "bbox_px": [x1, y1, x2, y2],
                                "bbox_norm": [
                                    round(x1 / width, 6),
                                    round(y1 / height, 6),
                                    round(x2 / width, 6),
                                    round(y2 / height, 6),
                                ],
                            }
                        )
                else:
                    preds = self.model.predict(
                        source=str(page_img_path),
                        imgsz=self.settings.yolo_imgsz,
                        conf=self.settings.min_store_conf,
                        iou=self.settings.yolo_iou,
                        device=self.device,
                        verbose=False,
                    )
                    pred = preds[0]
                    names = pred.names

                    if pred.boxes is not None and len(pred.boxes) > 0:
                        xyxy_list = pred.boxes.xyxy.detach().cpu().tolist()
                        conf_list = pred.boxes.conf.detach().cpu().tolist()
                        cls_list = [int(c) for c in pred.boxes.cls.detach().cpu().tolist()]

                        clamped_boxes = [
                            self.clamp_bbox(xyxy, width, height) for xyxy in xyxy_list
                        ]
                        hybrid_preds = (
                            self.custom_cnn.classify_crops(
                                [pil_page.crop(b) for b in clamped_boxes]
                            )
                            if engine_mode == "hybrid" and self.custom_cnn.is_ready()
                            else None
                        )

                        for det_idx, (box_px, conf, cls_id) in enumerate(
                            zip(clamped_boxes, conf_list, cls_list)
                        ):
                            label_raw = names[cls_id]
                            category = RAW_TO_CATEGORY.get(label_raw, "Paragraph")
                            final_conf = float(conf)

                            if hybrid_preds is not None:
                                c_pred = hybrid_preds[det_idx]
                                c_prob_same = c_pred["probabilities"].get(category, 0.0)
                                if c_pred["category"] == category:
                                    final_conf = 0.75 * final_conf + 0.25 * float(c_pred["confidence"])
                                elif final_conf < 0.45 and float(c_pred["confidence"]) > 0.75:
                                    category = c_pred["category"]
                                    label_raw = CATEGORY_TO_REPRESENTATIVE_RAW.get(category, label_raw)
                                    final_conf = 0.50 * final_conf + 0.50 * float(c_pred["confidence"])
                                else:
                                    final_conf = 0.80 * final_conf + 0.20 * float(c_prob_same)

                            if final_conf < self.settings.min_store_conf:
                                continue

                            x1, y1, x2, y2 = box_px
                            raw_page_regions.append(
                                {
                                    "_det_idx": det_idx,
                                    "label_raw": label_raw,
                                    "category": category,
                                    "confidence": round(final_conf, 4),
                                    "bbox_px": [x1, y1, x2, y2],
                                    "bbox_norm": [
                                        round(x1 / width, 6),
                                        round(y1 / height, 6),
                                        round(x2 / width, 6),
                                        round(y2 / height, 6),
                                    ],
                                }
                            )

                ordered_regions = self.sort_regions_reading_order(
                    raw_page_regions, page_width=width
                )

                for reg in ordered_regions:
                    r_ord = reg["reading_order"]
                    reg_id = f"{doc_id}-p{page_num}-r{r_ord}"
                    x1, y1, x2, y2 = reg["bbox_px"]

                    crop_rel = f"crops/{doc_id}/p{page_num}_{engine_mode}_{run_tag}_r{r_ord}.png"
                    crop_path = self.settings.data_dir / crop_rel
                    crop_img = pil_page.crop((x1, y1, x2, y2))
                    crop_img.save(crop_path, format="PNG")

                    clip_rect = pymupdf.Rect(
                        x1 * px_to_pt,
                        y1 * px_to_pt,
                        x2 * px_to_pt,
                        y2 * px_to_pt,
                    )
                    native_text = _clean_extracted_text(
                        page.get_text("text", clip=clip_rect)
                    )
                    text_content = native_text
                    ocr_used = False

                    if (
                        len(native_text) < 3
                        and reg["label_raw"] in TEXT_BEARING_LABELS
                        and (x2 - x1) >= 16
                        and (y2 - y1) >= 12
                    ):
                        try:
                            ocr_text = _clean_extracted_text(
                                pytesseract.image_to_string(crop_img)
                            )
                            if ocr_text:
                                text_content = ocr_text
                                ocr_used = True
                        except Exception as exc:
                            logger.warning("Tesseract OCR fallback failed for %s: %s", reg_id, exc)

                    all_regions.append(
                        {
                            "id": reg_id,
                            "doc_id": doc_id,
                            "page_number": page_num,
                            "reading_order": r_ord,
                            "label_raw": reg["label_raw"],
                            "category": reg["category"],
                            "confidence": reg["confidence"],
                            "bbox_px": reg["bbox_px"],
                            "bbox_norm": reg["bbox_norm"],
                            "text_content": text_content,
                            "crop_rel_path": crop_rel,
                            "ocr_used": ocr_used,
                        }
                    )

            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            inferred_title = self._infer_document_title(
                pdf_doc, all_regions, original_filename
            )
            doc_meta = {
                "id": doc_id,
                "filename": original_filename,
                "title": inferred_title,
                "page_count": page_count,
                "processing_ms": round(elapsed_ms, 2),
                "ms_per_page": round(elapsed_ms / page_count, 2),
                "device": self.device,
                "engine_used": engine_mode,
                "pdf_path": str(canonical_pdf),
                "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
            db.insert_document_bundle(doc_meta, pages_meta, all_regions, replace=True)
            for old_crop in old_crops:
                old_crop.unlink(missing_ok=True)
        finally:
            pdf_doc.close()

        detail = db.get_document(doc_id, min_conf=self.settings.min_store_conf)
        assert detail is not None
        return detail

    @staticmethod
    def _infer_document_title(
        pdf_doc: pymupdf.Document,
        regions: list[dict[str, Any]],
        original_filename: str,
    ) -> str:
        p1_titles = [
            r
            for r in regions
            if r["page_number"] == 1
            and r["label_raw"] == "Title"
            and len(r.get("text_content", "").strip()) >= 4
        ]
        if not p1_titles:
            p1_titles = [
                r
                for r in regions
                if r["page_number"] == 1
                and r["category"] == "Title"
                and len(r.get("text_content", "").strip()) >= 4
            ]
        if p1_titles:
            best = max(p1_titles, key=lambda r: r["confidence"])
            first_line = best["text_content"].splitlines()[0].strip()
            if first_line:
                return first_line[:140]

        meta_title = (pdf_doc.metadata or {}).get("title", "").strip()
        if len(meta_title) >= 4:
            return meta_title[:140]

        stem = Path(original_filename).stem.replace("_", " ").replace("-", " ").strip()
        return stem or "Untitled Document"
