from __future__ import annotations

from dataclasses import dataclass, field
import os
from pathlib import Path
import torch

DOCLAYNET_CLASSES: tuple[str, ...] = (
    "Caption",
    "Footnote",
    "Formula",
    "List-item",
    "Page-footer",
    "Page-header",
    "Picture",
    "Section-header",
    "Table",
    "Text",
    "Title",
)

RAW_TO_CATEGORY: dict[str, str] = {
    "Title": "Title",
    "Section-header": "Title",
    "Text": "Paragraph",
    "Table": "Table",
    "Picture": "Figure",
    "List-item": "List",
    "Formula": "Formula",
    "Caption": "Caption",
    "Footnote": "Caption",
    "Page-header": "Caption",
    "Page-footer": "Caption",
}

UI_CATEGORIES: tuple[str, ...] = (
    "Title",
    "Paragraph",
    "Table",
    "Figure",
    "List",
    "Formula",
    "Caption",
)

CATEGORY_COLORS: dict[str, str] = {
    "Title": "#4F46E5",      # Indigo
    "Paragraph": "#2563EB",  # Blue
    "Table": "#059669",      # Emerald
    "Figure": "#D97706",     # Amber
    "List": "#7C3AED",       # Violet
    "Formula": "#E11D48",    # Rose
    "Caption": "#0891B2",    # Cyan
}

DEFAULT_PROJECT_ROOT = Path(
    os.getenv("STUDYLENS_PROJECT_ROOT", str(Path(__file__).resolve().parents[2]))
)


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    return int(raw) if raw is not None and raw.strip() else default


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    return float(raw) if raw is not None and raw.strip() else default


def _env_str(name: str, default: str) -> str:
    raw = os.getenv(name)
    return raw.strip() if raw is not None and raw.strip() else default


@dataclass(slots=True)
class Settings:
    project_root: Path = field(default_factory=lambda: DEFAULT_PROJECT_ROOT)
    render_dpi: int = field(default_factory=lambda: _env_int("STUDYLENS_RENDER_DPI", 150))
    yolo_imgsz: int = 1024
    yolo_iou: float = 0.45
    min_store_conf: float = field(default_factory=lambda: _env_float("STUDYLENS_MIN_STORE_CONF", 0.20))
    default_ui_conf: float = field(default_factory=lambda: _env_float("STUDYLENS_DEFAULT_UI_CONF", 0.35))
    default_engine: str = field(default_factory=lambda: _env_str("STUDYLENS_DEFAULT_ENGINE", "yolov8m"))
    max_upload_bytes: int = field(default_factory=lambda: _env_int("STUDYLENS_MAX_UPLOAD_BYTES", 100 * 1024 * 1024))
    yolo_weights_filename: str = "yolov8m-doclaynet.pt"

    @property
    def data_dir(self) -> Path:
        return self.project_root / "data"

    @property
    def pages_dir(self) -> Path:
        return self.data_dir / "pages"

    @property
    def crops_dir(self) -> Path:
        return self.data_dir / "crops"

    @property
    def uploads_dir(self) -> Path:
        return self.data_dir / "uploads"

    @property
    def db_path(self) -> Path:
        return self.data_dir / "studylens.db"

    @property
    def models_dir(self) -> Path:
        return self.project_root / "models"

    @property
    def sample_pdfs_dir(self) -> Path:
        return self.project_root / "sample_pdfs"

    @property
    def yolo_weights_path(self) -> Path:
        return self.models_dir / self.yolo_weights_filename

    def ensure_dirs(self) -> None:
        for directory in (
            self.data_dir,
            self.pages_dir,
            self.crops_dir,
            self.uploads_dir,
            self.models_dir,
            self.sample_pdfs_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def get_device() -> str:
        return "cuda" if torch.cuda.is_available() else "cpu"
