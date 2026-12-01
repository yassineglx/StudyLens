from __future__ import annotations

import shutil
from pathlib import Path
from huggingface_hub import hf_hub_download

REPO_ID = "hantian/yolo-doclaynet"
DEFAULT_WEIGHTS = "yolov8m-doclaynet.pt"


def ensure_yolo_weights(models_dir: Path, filename: str = DEFAULT_WEIGHTS) -> Path:
    models_dir.mkdir(parents=True, exist_ok=True)
    target = models_dir / filename
    if target.exists() and target.stat().st_size > 10_000_000:
        return target

    cached_path = Path(
        hf_hub_download(
            repo_id=REPO_ID,
            filename=filename,
        )
    )
    if cached_path.resolve() != target.resolve():
        shutil.copy2(cached_path, target)
    return target


if __name__ == "__main__":
    from backend.app.config import Settings

    s = Settings()
    path = ensure_yolo_weights(s.models_dir)
    print(f"Ready: {path} ({path.stat().st_size / 1e6:.1f} MB)")
