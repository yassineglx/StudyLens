from __future__ import annotations

from pydantic import BaseModel, Field


class RegionOut(BaseModel):
    id: str
    doc_id: str
    page_number: int
    reading_order: int
    label_raw: str
    category: str
    confidence: float
    bbox_px: list[int]
    bbox_norm: list[float]
    text_content: str
    crop_url: str
    ocr_used: bool = False


class PageSummaryOut(BaseModel):
    page_number: int
    width: int
    height: int
    image_url: str
    region_count: int = 0


class PageDetailOut(BaseModel):
    doc_id: str
    page_number: int
    width: int
    height: int
    image_url: str
    regions: list[RegionOut]


class OutlineItemOut(BaseModel):
    region_id: str
    page_number: int
    label_raw: str
    confidence: float
    text: str
    bbox_norm: list[float]


class DocumentSummaryOut(BaseModel):
    id: str
    filename: str
    title: str
    page_count: int
    processing_ms: float
    ms_per_page: float
    device: str
    engine_used: str = "yolov8m"
    created_at: str
    region_count: int
    category_counts: dict[str, int] = Field(default_factory=dict)
    thumbnail_url: str | None = None


class DocumentDetailOut(DocumentSummaryOut):
    pages: list[PageSummaryOut]
    outline: list[OutlineItemOut]
    raw_label_counts: dict[str, int] = Field(default_factory=dict)


class RegionSearchResponse(BaseModel):
    total: int
    regions: list[RegionOut]
