import type {
  CustomCnnExplanation,
  DocumentDetail,
  DocumentSummary,
  EngineMode,
  HealthInfo,
  PageDetail,
  RegionSearchResponse,
} from "../types";

async function checkJson<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let message = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      if (err?.detail) message = String(err.detail);
    } catch {
      // ignore parse failure
    }
    throw new Error(message);
  }
  return res.json() as Promise<T>;
}

export async function fetchHealth(): Promise<HealthInfo> {
  const res = await fetch("/api/health");
  return checkJson<HealthInfo>(res);
}

export async function fetchDocuments(minConf: number): Promise<DocumentSummary[]> {
  const res = await fetch(`/api/documents?min_conf=${minConf.toFixed(2)}`);
  return checkJson<DocumentSummary[]>(res);
}

export async function seedSampleDocuments(): Promise<DocumentSummary[]> {
  const res = await fetch("/api/documents/seed-samples", { method: "POST" });
  return checkJson<DocumentSummary[]>(res);
}

export async function uploadPdfDocument(
  file: File,
  engine: EngineMode = "yolov8m"
): Promise<DocumentDetail> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`/api/documents/upload?engine=${engine}`, {
    method: "POST",
    body: form,
  });
  return checkJson<DocumentDetail>(res);
}

export async function reanalyzeDocumentWithEngine(
  docId: string,
  engine: EngineMode
): Promise<DocumentDetail> {
  const res = await fetch(
    `/api/documents/${docId}/reanalyze?engine=${engine}`,
    { method: "POST" }
  );
  return checkJson<DocumentDetail>(res);
}

export async function inspectRegionCustomCnn(
  docId: string,
  regionId: string
): Promise<CustomCnnExplanation> {
  const res = await fetch(
    `/api/documents/${docId}/regions/${regionId}/custom-cnn`
  );
  return checkJson<CustomCnnExplanation>(res);
}

export async function fetchDocumentDetail(
  docId: string,
  minConf: number
): Promise<DocumentDetail> {
  const res = await fetch(`/api/documents/${docId}?min_conf=${minConf.toFixed(2)}`);
  return checkJson<DocumentDetail>(res);
}

export async function fetchDocumentPage(
  docId: string,
  pageNumber: number,
  minConf = 0.2
): Promise<PageDetail> {
  const res = await fetch(
    `/api/documents/${docId}/pages/${pageNumber}?min_conf=${minConf.toFixed(2)}`
  );
  return checkJson<PageDetail>(res);
}

export async function searchDocumentRegions(params: {
  docId: string;
  category?: string;
  query?: string;
  minConf: number;
  limit?: number;
}): Promise<RegionSearchResponse> {
  const qs = new URLSearchParams();
  qs.set("min_conf", params.minConf.toFixed(2));
  if (params.category && params.category !== "All") {
    qs.set("category", params.category);
  }
  if (params.query && params.query.trim()) {
    qs.set("q", params.query.trim());
  }
  if (params.limit !== undefined) {
    qs.set("limit", String(params.limit));
  }
  const res = await fetch(`/api/documents/${params.docId}/regions?${qs.toString()}`);
  return checkJson<RegionSearchResponse>(res);
}
