import React, { useEffect, useMemo } from "react";
import {
  BarChart3,
  CheckCircle2,
  Code2,
  Download,
  Layers,
  ScanText,
  SlidersHorizontal,
  X,
  Zap,
} from "lucide-react";
import {
  ALL_CATEGORIES,
  DEFAULT_CATEGORY_COLORS,
  type DocumentDetail,
  type RegionItem,
} from "../types";

interface StatsModalProps {
  doc: DocumentDetail | null;
  regions: RegionItem[];
  open: boolean;
  minConf: number;
  categoryColors?: Record<string, string>;
  onClose: () => void;
}

const ENGINE_DISPLAY_NAMES: Record<string, string> = {
  yolov8m: "YOLOv8m-DocLayNet",
  custom_cnn: "Custom 4-Block CNN",
  hybrid: "Hybrid Dual-CNN",
};

export const StatsModal: React.FC<StatsModalProps> = ({
  doc,
  regions,
  open,
  minConf,
  categoryColors,
  onClose,
}) => {
  useEffect(() => {
    if (!open) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, onClose]);

  const metrics = useMemo(() => {
    if (!doc) return null;
    const count = regions.length;
    const avgConf =
      count > 0
        ? regions.reduce((acc, r) => acc + r.confidence, 0) / count
        : null;
    const minRegionConf =
      count > 0 ? Math.min(...regions.map((r) => r.confidence)) : null;
    const maxRegionConf =
      count > 0 ? Math.max(...regions.map((r) => r.confidence)) : null;
    const ocrCount = regions.filter((r) => r.ocr_used).length;
    const ocrRate = count > 0 ? (ocrCount / count) * 100 : 0;
    const avgPerPage = doc.region_count / Math.max(1, doc.page_count);

    return {
      avgConf,
      minRegionConf,
      maxRegionConf,
      ocrCount,
      ocrRate,
      avgPerPage,
    };
  }, [doc, regions]);

  if (!open || !doc || !metrics) return null;

  const colors = { ...DEFAULT_CATEGORY_COLORS, ...categoryColors };
  const totalRegions = Math.max(0, doc.region_count);
  const engineLabel =
    ENGINE_DISPLAY_NAMES[doc.engine_used ?? "yolov8m"] ?? "YOLOv8m-DocLayNet";

  return (
    <div
      className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="analytics-modal-title"
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-[860px] bg-[#14171F] border border-[#262B38] rounded-xl shadow-[0_16px_40px_-8px_rgba(0,0,0,0.65)] flex flex-col overflow-hidden text-[#F4F5F7]"
      >
        {/* Modal Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-[#262B38] bg-[#0E1015]/60">
          <div className="flex items-center gap-3 min-w-0">
            <div className="w-9 h-9 rounded-lg bg-[#4F46E5]/15 border border-[#4F46E5]/35 flex items-center justify-center text-[#C3C0FF] shrink-0">
              <BarChart3 className="w-4 h-4" />
            </div>
            <div className="min-w-0">
              <h2
                id="analytics-modal-title"
                className="text-[15px] font-semibold text-[#F4F5F7] tracking-tight truncate"
              >
                Document Layout Analytics — {doc.filename}
              </h2>
              <p className="text-xs text-[#8B93A7] font-mono tabular-nums flex items-center gap-2 mt-0.5 truncate">
                <span>
                  {doc.page_count} {doc.page_count === 1 ? "Page" : "Pages"}
                </span>
                <span className="text-[#525A6C]">•</span>
                <span>{engineLabel}</span>
                <span className="text-[#525A6C]">•</span>
                <span>{doc.device.toUpperCase()}</span>
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <span className="hidden sm:inline font-mono text-[10px] text-[#8B93A7] bg-[#1B1F2A] px-2 py-1 rounded border border-[#262B38]">
              ESC
            </span>
            <button
              type="button"
              onClick={onClose}
              aria-label="Close analytics"
              className="w-8 h-8 rounded-lg flex items-center justify-center text-[#8B93A7] hover:text-[#F4F5F7] hover:bg-[#1B1F2A] border border-transparent hover:border-[#262B38] transition-colors cursor-pointer"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Modal Body */}
        <div className="p-6 space-y-5 overflow-y-auto max-h-[calc(86vh-132px)]">
          {/* Top 4 Real KPI Cards */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3.5">
            {/* 1. Total Regions */}
            <div className="bg-[#1B1F2A] border border-[#262B38] rounded-xl p-4 flex flex-col justify-between">
              <div className="flex items-center justify-between">
                <span className="font-mono text-[11px] uppercase tracking-wider text-[#8B93A7]">
                  Total Regions
                </span>
                <Layers className="w-4 h-4 text-[#4F46E5]" />
              </div>
              <div className="mt-3">
                <div className="font-mono tabular-nums text-2xl font-semibold text-[#F4F5F7]">
                  {doc.region_count}
                </div>
                <div className="mt-1 font-mono tabular-nums text-[11px] text-[#8B93A7]">
                  Avg {metrics.avgPerPage.toFixed(1)} / page
                </div>
              </div>
            </div>

            {/* 2. Avg Confidence */}
            <div className="bg-[#1B1F2A] border border-[#262B38] rounded-xl p-4 flex flex-col justify-between">
              <div className="flex items-center justify-between">
                <span className="font-mono text-[11px] uppercase tracking-wider text-[#8B93A7]">
                  Avg Confidence
                </span>
                <CheckCircle2 className="w-4 h-4 text-[#059669]" />
              </div>
              <div className="mt-3">
                <div className="font-mono tabular-nums text-2xl font-semibold text-[#F4F5F7]">
                  {metrics.avgConf !== null
                    ? `${(metrics.avgConf * 100).toFixed(1)}%`
                    : "—"}
                </div>
                <div className="mt-1 font-mono tabular-nums text-[11px] text-[#8B93A7]">
                  {metrics.minRegionConf !== null &&
                  metrics.maxRegionConf !== null
                    ? `Min ${(metrics.minRegionConf * 100).toFixed(0)}% · Max ${(metrics.maxRegionConf * 100).toFixed(0)}%`
                    : "No regions above threshold"}
                </div>
              </div>
            </div>

            {/* 3. Inference Speed */}
            <div className="bg-[#1B1F2A] border border-[#262B38] rounded-xl p-4 flex flex-col justify-between">
              <div className="flex items-center justify-between">
                <span className="font-mono text-[11px] uppercase tracking-wider text-[#8B93A7]">
                  Inference Speed
                </span>
                <Zap className="w-4 h-4 text-[#2563EB]" />
              </div>
              <div className="mt-3">
                <div className="font-mono tabular-nums text-2xl font-semibold text-[#F4F5F7]">
                  {doc.ms_per_page.toFixed(1)}{" "}
                  <span className="text-xs font-normal text-[#8B93A7]">
                    ms/page
                  </span>
                </div>
                <div className="mt-1 font-mono tabular-nums text-[11px] text-[#8B93A7]">
                  Total {doc.processing_ms.toFixed(0)} ms ·{" "}
                  {doc.device.toUpperCase()}
                </div>
              </div>
            </div>

            {/* 4. OCR Fallbacks */}
            <div className="bg-[#1B1F2A] border border-[#262B38] rounded-xl p-4 flex flex-col justify-between">
              <div className="flex items-center justify-between">
                <span className="font-mono text-[11px] uppercase tracking-wider text-[#8B93A7]">
                  OCR Fallbacks
                </span>
                <ScanText className="w-4 h-4 text-[#D97706]" />
              </div>
              <div className="mt-3">
                <div className="font-mono tabular-nums text-2xl font-semibold text-[#F4F5F7]">
                  {metrics.ocrCount}{" "}
                  <span className="text-xs font-normal text-[#8B93A7]">
                    {metrics.ocrCount === 1 ? "region" : "regions"}
                  </span>
                </div>
                <div className="mt-1 font-mono tabular-nums text-[11px] text-[#8B93A7]">
                  {metrics.ocrRate.toFixed(1)}% fallback · Tesseract
                </div>
              </div>
            </div>
          </div>

          {/* Semantic Category Distribution Card */}
          <div className="bg-[#1B1F2A] border border-[#262B38] rounded-xl p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-sm font-semibold text-[#F4F5F7]">
                  Semantic Category Distribution
                </h3>
                <p className="text-xs text-[#8B93A7] mt-0.5">
                  Breakdown across {doc.region_count} detected{" "}
                  {doc.region_count === 1 ? "region" : "regions"} ({doc.title})
                </p>
              </div>
              <span className="font-mono text-[11px] text-[#8B93A7] bg-[#0E1015] border border-[#262B38] px-2.5 py-1 rounded-md">
                7 Classes · DocLayNet
              </span>
            </div>

            {/* Stacked Multi-Color Overview Bar */}
            <div className="w-full h-3 rounded-full overflow-hidden flex bg-[#0E1015] p-0.5 border border-[#262B38] gap-0.5">
              {totalRegions > 0 ? (
                ALL_CATEGORIES.map((cat) => {
                  const cnt = doc.category_counts[cat] ?? 0;
                  if (cnt <= 0) return null;
                  const share = (cnt / totalRegions) * 100;
                  return (
                    <div
                      key={cat}
                      className="h-full first:rounded-l-full last:rounded-r-full transition-all duration-300"
                      style={{
                        width: `${share}%`,
                        backgroundColor: colors[cat],
                      }}
                      title={`${cat}: ${cnt} (${share.toFixed(1)}%)`}
                    />
                  );
                })
              ) : (
                <div className="w-full h-full rounded-full bg-[#262B38]/40" />
              )}
            </div>

            {/* Per-Category Horizontal Distribution Rows */}
            <div className="space-y-2 pt-1">
              {ALL_CATEGORIES.map((cat) => {
                const cnt = doc.category_counts[cat] ?? 0;
                const share =
                  totalRegions > 0 ? (cnt / totalRegions) * 100 : 0;
                const color = colors[cat];

                return (
                  <div
                    key={cat}
                    className="flex items-center gap-3 px-2 py-1.5 rounded-lg hover:bg-[#14171F]/60 transition-colors"
                  >
                    <div className="flex items-center gap-2 w-28 shrink-0">
                      <span
                        className="w-2.5 h-2.5 rounded-full shrink-0"
                        style={{ backgroundColor: color }}
                      />
                      <span className="text-xs font-medium text-[#F4F5F7]">
                        {cat}
                      </span>
                    </div>

                    <div className="flex-1 h-2 rounded-full bg-[#0E1015] border border-[#262B38]/80 overflow-hidden">
                      <div
                        className="h-full rounded-full transition-all duration-300"
                        style={{
                          width: `${Math.min(100, cnt > 0 ? Math.max(1.5, share) : 0)}%`,
                          backgroundColor: color,
                        }}
                      />
                    </div>

                    <div className="flex items-center justify-end gap-3 w-36 shrink-0 text-right font-mono tabular-nums text-xs">
                      <span className="text-[11px] text-[#8B93A7]">
                        {cnt} {cnt === 1 ? "region" : "regions"}
                      </span>
                      <span className="font-semibold text-[#F4F5F7] w-12">
                        {share.toFixed(1)}%
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        {/* Modal Footer */}
        <div className="px-6 py-3.5 bg-[#0E1015] border-t border-[#262B38] flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-1.5 font-mono tabular-nums text-[11px] text-[#8B93A7]">
            <SlidersHorizontal className="w-3.5 h-3.5 text-[#525A6C]" />
            <span>
              Filtered at ≥ {Math.round(minConf * 100)}% confidence threshold
            </span>
          </div>

          <div className="flex items-center gap-2.5">
            <a
              href={`/api/documents/${doc.id}/export?format=markdown&min_conf=${minConf.toFixed(2)}`}
              target="_blank"
              rel="noreferrer"
              className="h-8 inline-flex items-center gap-1.5 px-3.5 rounded-lg bg-[#1B1F2A] hover:bg-[#222736] text-[#F4F5F7] text-xs font-medium border border-[#262B38] transition-colors"
            >
              <Download className="w-3.5 h-3.5 text-[#8B93A7]" />
              <span>Export Markdown (.md)</span>
            </a>

            <a
              href={`/api/documents/${doc.id}/export?format=json&min_conf=${minConf.toFixed(2)}`}
              target="_blank"
              rel="noreferrer"
              className="h-8 inline-flex items-center gap-1.5 px-4 rounded-lg bg-[#4F46E5] hover:bg-[#4338CA] border border-white/10 text-[#F4F5F7] text-xs font-medium transition-colors"
            >
              <Code2 className="w-3.5 h-3.5" />
              <span>Export JSON</span>
            </a>
          </div>
        </div>
      </div>
    </div>
  );
};
