from __future__ import annotations

from collections import Counter, defaultdict
import io
import json
from pathlib import Path
import random

from huggingface_hub import hf_hub_download
from PIL import Image
import pyarrow.parquet as pq

from backend.app.config import DOCLAYNET_CLASSES, RAW_TO_CATEGORY, UI_CATEGORIES, Settings

REPO_ID = "docling-project/DocLayNet-v1.1"
TRAIN_SHARDS = (
    "data/train-00000-of-00029-8b4e0831de777e83.parquet",  # financial_reports
    "data/train-00010-of-00029-1e3d57ef6c5531f3.parquet",  # scientific_articles (rich in Formula, Picture, Table)
)
TEST_SHARD = "data/test-00000-of-00002-635b47e9044a436c.parquet"


def _select_stratified_rows(
    parquet_path: Path, target_count: int, seed: int = 42
) -> list[dict]:
    rng = random.Random(seed)
    pf = pq.ParquetFile(parquet_path)

    # Read metadata + bboxes + category_id first without image bytes to stratify fast
    meta_table = pf.read(columns=["category_id", "bboxes", "metadata"])
    n_total = meta_table.num_rows
    cids_col = meta_table["category_id"].to_pylist()
    meta_col = meta_table["metadata"].to_pylist()

    by_domain: dict[str, list[int]] = defaultdict(list)
    rare_priority: list[int] = []

    for idx in range(n_total):
        cids = cids_col[idx]
        if not cids:
            continue
        dom = (meta_col[idx] or {}).get("doc_category", "other")
        by_domain[dom].append(idx)
        # Prioritize pages containing Formula (3), Title (11), Table (9), or Picture (7)
        if any(c in (3, 11) for c in cids):
            rare_priority.append(idx)

    selected_set: set[int] = set()
    rng.shuffle(rare_priority)
    for idx in rare_priority[: target_count // 3]:
        selected_set.add(idx)

    domains = sorted(by_domain.keys())
    for dom in domains:
        rng.shuffle(by_domain[dom])

    ptr = {dom: 0 for dom in domains}
    while len(selected_set) < target_count:
        progressed = False
        for dom in domains:
            lst = by_domain[dom]
            while ptr[dom] < len(lst) and lst[ptr[dom]] in selected_set:
                ptr[dom] += 1
            if ptr[dom] < len(lst):
                selected_set.add(lst[ptr[dom]])
                ptr[dom] += 1
                progressed = True
                if len(selected_set) >= target_count:
                    break
        if not progressed:
            break

    selected_indices = sorted(selected_set)[:target_count]
    subset_table = pf.read().take(selected_indices)
    return subset_table.to_pylist()


def _export_split(
    rows: list[dict],
    split_name: str,
    yolo_root: Path,
    crops_root: Path,
    max_crops_per_cat: int,
    seed: int = 42,
) -> tuple[Counter, Counter, Counter]:
    rng = random.Random(seed)
    img_dir = yolo_root / "images" / split_name
    lbl_dir = yolo_root / "labels" / split_name
    img_dir.mkdir(parents=True, exist_ok=True)
    lbl_dir.mkdir(parents=True, exist_ok=True)

    for cat in UI_CATEGORIES:
        (crops_root / split_name / cat).mkdir(parents=True, exist_ok=True)

    class_counts: Counter = Counter()
    domain_counts: Counter = Counter()
    crop_candidates: dict[str, list[tuple[Image.Image, str]]] = defaultdict(list)

    for page_i, row in enumerate(rows):
        img_bytes = row["image"]["bytes"]
        pil_img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        w_img, h_img = pil_img.size

        meta = row.get("metadata") or {}
        domain_counts[meta.get("doc_category", "other")] += 1

        stem = f"{split_name}_{page_i:04d}"
        img_out = img_dir / f"{stem}.jpg"
        pil_img.save(img_out, format="JPEG", quality=90)

        yolo_lines: list[str] = []
        for b_i, (bbox, cid) in enumerate(zip(row["bboxes"], row["category_id"])):
            cls_idx = int(cid) - 1
            if not (0 <= cls_idx < len(DOCLAYNET_CLASSES)):
                continue
            bx, by, bw, bh = [float(v) for v in bbox]
            x1 = max(0.0, min(float(w_img), bx))
            y1 = max(0.0, min(float(h_img), by))
            x2 = max(x1, min(float(w_img), bx + bw))
            y2 = max(y1, min(float(h_img), by + bh))
            cw = x2 - x1
            ch = y2 - y1
            if cw < 2.0 or ch < 2.0:
                continue

            xc = max(0.0, min(1.0, (x1 + cw / 2.0) / w_img))
            yc = max(0.0, min(1.0, (y1 + ch / 2.0) / h_img))
            wn = max(0.001, min(1.0, cw / w_img))
            hn = max(0.001, min(1.0, ch / h_img))
            yolo_lines.append(f"{cls_idx} {xc:.6f} {yc:.6f} {wn:.6f} {hn:.6f}")

            cls_name = DOCLAYNET_CLASSES[cls_idx]
            class_counts[cls_name] += 1

            if cw >= 28 and ch >= 16:
                cat = RAW_TO_CATEGORY[cls_name]
                if len(crop_candidates[cat]) < max_crops_per_cat * 3:
                    crop = pil_img.crop((int(x1), int(y1), int(x2), int(y2))).resize(
                        (224, 224), Image.Resampling.BILINEAR
                    )
                    crop_candidates[cat].append((crop, f"{stem}_b{b_i}.jpg"))

        (lbl_dir / f"{stem}.txt").write_text("\n".join(yolo_lines), encoding="utf-8")

    crop_counts: Counter = Counter()
    for cat, items in crop_candidates.items():
        rng.shuffle(items)
        chosen = items[:max_crops_per_cat]
        for crop_img, fname in chosen:
            crop_img.save(crops_root / split_name / cat / fname, format="JPEG", quality=90)
        crop_counts[cat] = len(chosen)

    return class_counts, domain_counts, crop_counts


def prepare_doclaynet_datasets(
    train_pages: int = 800,
    test_pages: int = 200,
) -> dict:
    settings = Settings()
    ml_dir = settings.project_root / "ml"
    yolo_root = ml_dir / "datasets" / "doclaynet_yolo"
    crops_root = ml_dir / "datasets" / "doclaynet_crops"
    artifacts_dir = ml_dir / "artifacts"
    artifacts_dir.mkdir(parents=True, exist_ok=True)

    summary_path = artifacts_dir / "dataset_summary.json"
    if (
        summary_path.exists()
        and (yolo_root / "doclaynet.yaml").exists()
        and len(list((yolo_root / "images" / "train").glob("*.jpg"))) == train_pages
        and len(list((yolo_root / "images" / "val").glob("*.jpg"))) == test_pages
    ):
        return json.loads(summary_path.read_text(encoding="utf-8"))

    print("[prepare_doclaynet] Fetching official DocLayNet-v1.1 Parquet shards...")
    train_pqs = [
        Path(hf_hub_download(REPO_ID, filename=shard, repo_type="dataset"))
        for shard in TRAIN_SHARDS
    ]
    test_pq = Path(
        hf_hub_download(REPO_ID, filename=TEST_SHARD, repo_type="dataset")
    )

    print(f"[prepare_doclaynet] Stratified sampling {train_pages} multi-domain train & {test_pages} test pages...")
    per_shard = train_pages // len(train_pqs)
    train_rows: list[dict] = []
    for s_idx, pq_file in enumerate(train_pqs):
        count = per_shard if s_idx < len(train_pqs) - 1 else (train_pages - len(train_rows))
        train_rows.extend(_select_stratified_rows(pq_file, count, seed=42 + s_idx))
    test_rows = _select_stratified_rows(test_pq, test_pages, seed=42)

    train_cls, train_dom, train_crops = _export_split(
        train_rows, "train", yolo_root, crops_root, max_crops_per_cat=550, seed=42
    )
    test_cls, test_dom, test_crops = _export_split(
        test_rows, "val", yolo_root, crops_root, max_crops_per_cat=150, seed=42
    )

    yaml_lines = [
        f"path: {yolo_root.resolve()}",
        "train: images/train",
        "val: images/val",
        "names:",
    ]
    for i, name in enumerate(DOCLAYNET_CLASSES):
        yaml_lines.append(f"  {i}: {name}")
    (yolo_root / "doclaynet.yaml").write_text("\n".join(yaml_lines) + "\n", encoding="utf-8")

    summary = {
        "dataset_source": "docling-project/DocLayNet-v1.1 (IBM Research Official Parquet)",
        "full_benchmark_pages": 80863,
        "train_pages": len(train_rows),
        "test_pages": len(test_rows),
        "classes": list(DOCLAYNET_CLASSES),
        "ui_categories": list(UI_CATEGORIES),
        "train_class_counts": {c: int(train_cls[c]) for c in DOCLAYNET_CLASSES},
        "test_class_counts": {c: int(test_cls[c]) for c in DOCLAYNET_CLASSES},
        "train_domain_counts": dict(train_dom),
        "test_domain_counts": dict(test_dom),
        "train_crop_counts": {c: int(train_crops[c]) for c in UI_CATEGORIES},
        "test_crop_counts": {c: int(test_crops[c]) for c in UI_CATEGORIES},
    }
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"[prepare_doclaynet] Saved dataset summary to {summary_path}")
    return summary


if __name__ == "__main__":
    prepare_doclaynet_datasets()
