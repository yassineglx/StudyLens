export type CategoryName =
  | "Title"
  | "Paragraph"
  | "Table"
  | "Figure"
  | "List"
  | "Formula"
  | "Caption";

export interface RegionItem {
  id: string;
  doc_id: string;
  page_number: number;
  reading_order: number;
  label_raw: string;
  category: CategoryName | string;
  confidence: number;
  bbox_px: [number, number, number, number];
  bbox_norm: [number, number, number, number];
  text_content: string;
  crop_url: string;
  ocr_used: boolean;
}

export interface PageSummary {
  page_number: number;
  width: number;
  height: number;
  image_url: string;
  region_count: number;
}

export interface PageDetail {
  doc_id: string;
  page_number: number;
  width: number;
  height: number;
  image_url: string;
  regions: RegionItem[];
}

export interface OutlineItem {
  region_id: string;
  page_number: number;
  label_raw: string;
  confidence: number;
  text: string;
  bbox_norm: [number, number, number, number];
}

export interface DocumentSummary {
  id: string;
  filename: string;
  title: string;
  page_count: number;
  processing_ms: number;
  ms_per_page: number;
  device: string;
  engine_used?: EngineMode;
  created_at: string;
  region_count: number;
  category_counts: Record<string, number>;
  thumbnail_url: string | null;
}

export interface DocumentDetail extends DocumentSummary {
  pages: PageSummary[];
  outline: OutlineItem[];
  raw_label_counts: Record<string, number>;
}

export interface RegionSearchResponse {
  total: number;
  regions: RegionItem[];
}

export type EngineMode = "yolov8m" | "custom_cnn" | "hybrid";

export interface CustomCnnExplanation {
  region_id: string;
  doc_id: string;
  page_number: number;
  stored_engine?: EngineMode;
  stored_category?: string;
  stored_confidence?: number;
  yolo_category: string;
  yolo_confidence: number;
  model: string;
  predicted_category: string;
  confidence: number;
  probabilities: Record<string, number>;
  gradcam_data_url: string;
}

export interface HealthInfo {
  status: string;
  device: string;
  model: string;
  default_engine?: EngineMode;
  default_ui_conf?: number;
  custom_cnn_model?: string;
  custom_cnn_ready?: boolean;
  engines?: EngineMode[];
  categories: string[];
  category_colors: Record<string, string>;
}

export const DEFAULT_CATEGORY_COLORS: Record<string, string> = {
  Title: "#4F46E5",
  Paragraph: "#2563EB",
  Table: "#059669",
  Figure: "#D97706",
  List: "#7C3AED",
  Formula: "#E11D48",
  Caption: "#0891B2",
};

export const ALL_CATEGORIES: CategoryName[] = [
  "Title",
  "Table",
  "Figure",
  "Formula",
  "Paragraph",
  "List",
  "Caption",
];
