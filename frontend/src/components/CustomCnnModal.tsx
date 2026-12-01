import React from "react";
import { Flame, Loader2, X } from "lucide-react";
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
  onClose,
}) => {
  if (!open || !region) return null;

  const storedLabel =
    ENGINE_DISPLAY_NAMES[explanation?.stored_engine ?? "yolov8m"] ??
    "YOLOv8m-DocLayNet";
  const storedCat = explanation?.stored_category ?? explanation?.yolo_category ?? region.category;
  const storedConf = explanation?.stored_confidence ?? explanation?.yolo_confidence ?? region.confidence;

  return (
    <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-slate-900 border border-slate-700 rounded-2xl max-w-2xl w-full p-6 shadow-2xl space-y-5">
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-amber-500/20 border border-amber-500/40 flex items-center justify-center text-amber-400">
              <Flame className="w-4 h-4" />
            </div>
            <div>
              <h3 className="text-base font-bold text-white">
                Custom 4-Block CNN Inspector &amp; Grad-CAM
              </h3>
              <p className="text-xs text-slate-400">
                StudyLensRegionCNN (422,695 params · Conv Block 4 Activations) · Page{" "}
                {region.page_number}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close Custom CNN Inspector"
            className="p-1.5 rounded-lg bg-slate-800 text-slate-300 hover:text-white cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {loading || !explanation ? (
          <div className="py-14 flex flex-col items-center justify-center gap-2 text-slate-400 text-xs">
            <Loader2 className="w-6 h-6 animate-spin text-indigo-400" />
            <span>Computing forward pass &amp; Grad-CAM gradients...</span>
          </div>
        ) : (
          <>
            <div className="grid grid-cols-2 gap-4">
              <div className="bg-slate-950 border border-slate-800 rounded-xl p-3 space-y-2">
                <div className="text-xs font-semibold text-slate-300">
                  Cropped PDF Region (224×224 Input)
                </div>
                <div className="bg-white rounded-lg p-2 h-44 flex items-center justify-center overflow-hidden">
                  <img
                    src={region.crop_url}
                    alt="Original region crop"
                    className="max-h-full max-w-full object-contain"
                  />
                </div>
                <div className="text-[11px] text-slate-400 flex justify-between">
                  <span>Indexed ({storedLabel}):</span>
                  <span className="font-semibold text-emerald-400">
                    {storedCat} ({Math.round(storedConf * 100)}%)
                  </span>
                </div>
              </div>

              <div className="bg-slate-950 border border-slate-800 rounded-xl p-3 space-y-2">
                <div className="text-xs font-semibold text-slate-300">
                  Grad-CAM Attention Overlay (Conv Block 4)
                </div>
                <div className="bg-white rounded-lg p-2 h-44 flex items-center justify-center overflow-hidden">
                  <img
                    src={explanation.gradcam_data_url}
                    alt="Custom CNN Grad-CAM heatmap"
                    className="max-h-full max-w-full object-contain"
                  />
                </div>
                <div className="text-[11px] text-slate-400 flex justify-between">
                  <span>Custom 4-Block CNN:</span>
                  <span className="font-semibold text-indigo-400">
                    {explanation.predicted_category} (
                    {Math.round(explanation.confidence * 100)}%)
                  </span>
                </div>
              </div>
            </div>

            <div className="space-y-2">
              <div className="text-xs font-semibold text-slate-300">
                7-Class Softmax Probability Distribution (StudyLensRegionCNN)
              </div>
              <div className="grid grid-cols-1 gap-1.5">
                {ALL_CATEGORIES.map((cat) => {
                  const prob = explanation.probabilities[cat] ?? 0;
                  const pct = Math.round(prob * 100);
                  const color = DEFAULT_CATEGORY_COLORS[cat];
                  return (
                    <div key={cat} className="flex items-center gap-3 text-xs">
                      <span className="w-20 text-slate-300 font-medium">{cat}</span>
                      <div className="flex-1 h-2 bg-slate-950 rounded-full overflow-hidden">
                        <div
                          className="h-full rounded-full"
                          style={{ width: `${pct}%`, backgroundColor: color }}
                        />
                      </div>
                      <span className="w-10 text-right font-mono text-slate-400">
                        {pct}%
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
};
