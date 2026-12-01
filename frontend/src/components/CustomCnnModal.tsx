import React, { useEffect } from "react";
import { Check, Download, Loader2, Sparkles, X } from "lucide-react";
import {
  ALL_CATEGORIES,
  DEFAULT_CATEGORY_COLORS,
  type CustomCnnExplanation,
  type RegionItem,
} from "../types";

interface CustomCnnModalProps {
  open: boolean;
  loading: boolean;
  region: RegionItem | null;
  explanation: CustomCnnExplanation | null;
  categoryColors?: Record<string, string>;
  onClose: () => void;
}

const ENGINE_DISPLAY_NAMES: Record<string, string> = {
  yolov8m: "YOLOv8m-DocLayNet",
  custom_cnn: "Custom 4-Block CNN",
  hybrid: "Hybrid Dual-CNN",
};

export const CustomCnnModal: React.FC<CustomCnnModalProps> = ({
  open,
  loading,
  region,
  explanation,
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

  if (!open || !region) return null;

  const colors = { ...DEFAULT_CATEGORY_COLORS, ...categoryColors };
  const storedLabel =
    ENGINE_DISPLAY_NAMES[explanation?.stored_engine ?? "yolov8m"] ??
    "YOLOv8m-DocLayNet";
  const storedCat =
    explanation?.stored_category ?? explanation?.yolo_category ?? region.category;
  const storedConf =
    explanation?.stored_confidence ??
    explanation?.yolo_confidence ??
    region.confidence;

  const agrees =
    explanation !== null && storedCat === explanation.predicted_category;
  const deltaPct = explanation
    ? Math.abs(storedConf - explanation.confidence) * 100
    : 0;

  const handleDownloadHeatmap = () => {
    if (!explanation?.gradcam_data_url) return;
    const link = document.createElement("a");
    link.href = explanation.gradcam_data_url;
    link.download = `studylens_gradcam_${region.id}.png`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div
      className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="gradcam-modal-title"
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-[820px] bg-[#14171F] border border-[#262B38] rounded-xl shadow-[0_16px_40px_-8px_rgba(0,0,0,0.65)] flex flex-col overflow-hidden text-[#F4F5F7]"
      >
        {/* Modal Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-[#262B38] bg-[#0E1015]/60">
          <div className="flex items-center gap-3 min-w-0">
            <div className="w-9 h-9 rounded-lg bg-[#4F46E5]/15 border border-[#4F46E5]/35 flex items-center justify-center text-[#C3C0FF] shrink-0">
              <Sparkles className="w-4 h-4" />
            </div>
            <div className="min-w-0">
              <div className="flex items-center gap-2 flex-wrap">
                <h3
                  id="gradcam-modal-title"
                  className="text-[15px] font-semibold text-[#F4F5F7] tracking-tight"
                >
                  Visual Attention Inspector (Grad-CAM)
                </h3>
                <span className="font-mono text-[10px] px-2 py-0.5 rounded-full bg-[#1B1F2A] text-[#8B93A7] border border-[#262B38]">
                  Custom 4-Block CNN
                </span>
              </div>
              <p className="text-xs text-[#8B93A7] flex items-center gap-2 mt-0.5 truncate">
                <span>
                  Active Target:{" "}
                  <strong className="text-[#F4F5F7] font-medium">
                    {region.category}
                  </strong>
                </span>
                <span className="text-[#525A6C]">•</span>
                <span className="font-mono tabular-nums">
                  Page {region.page_number}
                </span>
                <span className="text-[#525A6C]">•</span>
                <span className="font-mono text-[11px] text-[#8B93A7] truncate">
                  {region.id}
                </span>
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
              aria-label="Close Custom CNN Inspector"
              className="w-8 h-8 rounded-lg flex items-center justify-center text-[#8B93A7] hover:text-[#F4F5F7] hover:bg-[#1B1F2A] border border-transparent hover:border-[#262B38] transition-colors cursor-pointer"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        {loading || !explanation ? (
          <div className="py-16 flex flex-col items-center justify-center gap-2.5 text-[#8B93A7] text-xs font-mono">
            <Loader2 className="w-6 h-6 animate-spin text-[#4F46E5]" />
            <span>Computing forward pass &amp; Conv Block 4 gradients...</span>
          </div>
        ) : (
          <>
            {/* Side-by-Side Comparison Strip */}
            <div className="px-6 py-3 bg-[#1B1F2A]/75 border-b border-[#262B38] flex flex-wrap items-center justify-between gap-3 text-xs">
              <div className="flex flex-wrap items-center gap-4">
                <div className="flex items-center gap-2">
                  <span className="text-[#8B93A7]">Active Engine:</span>
                  <span className="font-mono font-medium text-[#F4F5F7]">
                    {storedLabel}
                  </span>
                  <span
                    className="font-mono tabular-nums text-[11px] px-2 py-0.5 rounded border text-[#F4F5F7]"
                    style={{
                      backgroundColor: `${colors[storedCat] ?? "#4F46E5"}20`,
                      borderColor: `${colors[storedCat] ?? "#4F46E5"}4D`,
                    }}
                  >
                    {storedCat} · {(storedConf * 100).toFixed(1)}%
                  </span>
                </div>

                <div className="hidden sm:block h-3.5 w-px bg-[#262B38]" />

                <div className="flex items-center gap-2">
                  <span className="text-[#8B93A7]">StudyLensRegionCNN:</span>
                  <span
                    className="font-mono tabular-nums text-[11px] px-2 py-0.5 rounded border text-[#F4F5F7]"
                    style={{
                      backgroundColor: `${colors[explanation.predicted_category] ?? "#4F46E5"}20`,
                      borderColor: `${colors[explanation.predicted_category] ?? "#4F46E5"}4D`,
                    }}
                  >
                    {explanation.predicted_category} ·{" "}
                    {(explanation.confidence * 100).toFixed(1)}%
                  </span>
                </div>
              </div>

              <span
                className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-mono font-medium border ${
                  agrees
                    ? "bg-[#059669]/15 text-[#68DBA9] border-[#059669]/35"
                    : "bg-[#D97706]/15 text-[#FCD34D] border-[#D97706]/35"
                }`}
              >
                {agrees ? (
                  <>
                    <Check className="w-3 h-3" />
                    <span>Agreement (Δ{deltaPct.toFixed(1)}%)</span>
                  </>
                ) : (
                  <span>
                    Divergent ({storedCat} vs {explanation.predicted_category})
                  </span>
                )}
              </span>
            </div>

            {/* Modal Body */}
            <div className="p-6 space-y-5 overflow-y-auto max-h-[calc(86vh-160px)]">
              {/* 2-Column Visual Comparison Cards */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium text-[#F4F5F7]">
                      Original Region Crop
                    </span>
                    <span className="font-mono text-[10px] text-[#8B93A7] bg-[#1B1F2A] px-2 py-0.5 rounded border border-[#262B38]">
                      224×224 input
                    </span>
                  </div>
                  <div className="bg-white rounded-lg p-3 h-52 flex items-center justify-center overflow-hidden border border-[#262B38]">
                    <img
                      src={region.crop_url}
                      alt="Original region crop"
                      className="max-h-full max-w-full object-contain"
                    />
                  </div>
                </div>

                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium text-[#F4F5F7]">
                      Conv Block 4 Grad-CAM
                    </span>
                    <span className="font-mono text-[10px] text-[#8B93A7] bg-[#1B1F2A] px-2 py-0.5 rounded border border-[#262B38]">
                      422,695 params
                    </span>
                  </div>
                  <div className="bg-white rounded-lg p-3 h-52 flex items-center justify-center overflow-hidden border border-[#262B38]">
                    <img
                      src={explanation.gradcam_data_url}
                      alt="Custom CNN Grad-CAM heatmap"
                      className="max-h-full max-w-full object-contain"
                    />
                  </div>
                </div>
              </div>

              {/* 7-Class Softmax Probability Distribution */}
              <div className="bg-[#1B1F2A] border border-[#262B38] rounded-xl p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-semibold text-[#F4F5F7]">
                      7-Class Softmax Probability Distribution
                    </span>
                    <span className="font-mono text-[11px] text-[#8B93A7]">
                      (StudyLensRegionCNN)
                    </span>
                  </div>
                  <span className="font-mono tabular-nums text-[11px] px-2 py-0.5 rounded bg-[#0E1015] border border-[#262B38] text-[#F4F5F7]">
                    Argmax: {explanation.predicted_category} (p=
                    {explanation.confidence.toFixed(3)})
                  </span>
                </div>

                <div className="space-y-2 pt-0.5">
                  {ALL_CATEGORIES.map((cat) => {
                    const prob = explanation.probabilities[cat] ?? 0;
                    const pct = prob * 100;
                    const color = colors[cat];
                    const isTop = cat === explanation.predicted_category;
                    return (
                      <div key={cat} className="flex items-center gap-3 text-xs">
                        <div className="flex items-center gap-2 w-24 shrink-0">
                          <span
                            className="w-2 h-2 rounded-full shrink-0"
                            style={{ backgroundColor: color }}
                          />
                          <span
                            className={`font-mono ${
                              isTop
                                ? "text-[#F4F5F7] font-semibold"
                                : "text-[#8B93A7]"
                            }`}
                          >
                            {cat}
                          </span>
                        </div>

                        <div className="flex-1 h-2 bg-[#0E1015] border border-[#262B38]/80 rounded-full overflow-hidden">
                          <div
                            className="h-full rounded-full transition-all duration-300"
                            style={{
                              width: `${Math.min(100, Math.max(pct > 0 ? 0.8 : 0, pct))}%`,
                              backgroundColor: color,
                            }}
                          />
                        </div>

                        <span
                          className={`w-12 text-right font-mono tabular-nums text-[11px] ${
                            isTop
                              ? "text-[#F4F5F7] font-semibold"
                              : "text-[#8B93A7]"
                          }`}
                        >
                          {pct.toFixed(1)}%
                        </span>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>
          </>
        )}

        {/* Modal Footer — Real Working Actions Only */}
        <div className="px-6 py-3.5 bg-[#0E1015] border-t border-[#262B38] flex items-center justify-between gap-3">
          <button
            type="button"
            disabled={loading || !explanation}
            onClick={handleDownloadHeatmap}
            className="h-8 inline-flex items-center gap-1.5 px-3 rounded-lg bg-[#1B1F2A] hover:bg-[#222736] disabled:opacity-45 disabled:pointer-events-none text-[#F4F5F7] text-xs font-medium border border-[#262B38] transition-colors cursor-pointer"
          >
            <Download className="w-3.5 h-3.5 text-[#8B93A7]" />
            <span>Download Heatmap (PNG)</span>
          </button>

          <button
            type="button"
            onClick={onClose}
            className="h-8 inline-flex items-center gap-1.5 px-4 rounded-lg bg-[#4F46E5] hover:bg-[#4338CA] border border-white/10 text-[#F4F5F7] text-xs font-medium transition-colors cursor-pointer"
          >
            <span>Close</span>
          </button>
        </div>
      </div>
    </div>
  );
};
