import React from "react";
import { X } from "lucide-react";
import {
  ALL_CATEGORIES,
  DEFAULT_CATEGORY_COLORS,
  type DocumentDetail,
} from "../types";

interface StatsModalProps {
  doc: DocumentDetail | null;
  open: boolean;
  minConf: number;
  onClose: () => void;
}

export const StatsModal: React.FC<StatsModalProps> = ({
  doc,
  open,
  minConf,
  onClose,
}) => {
  if (!open || !doc) return null;

  const maxCat = Math.max(1, ...Object.values(doc.category_counts));

  return (
    <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-slate-900 border border-slate-700 rounded-2xl max-w-xl w-full p-6 shadow-2xl space-y-5">
        <div className="flex items-start justify-between">
          <div>
            <h3 className="text-base font-bold text-white">
              Document Visual Indexing Analytics
            </h3>
            <p className="text-xs text-slate-400 mt-0.5">{doc.title}</p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close analytics"
            className="p-1.5 rounded-lg bg-slate-800 text-slate-300 hover:text-white cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="grid grid-cols-3 gap-3">
          <div className="bg-slate-950 border border-slate-800 rounded-xl p-3">
            <div className="text-[11px] text-slate-400">Pages Analyzed</div>
            <div className="text-xl font-bold text-white mt-0.5">
              {doc.page_count}
            </div>
          </div>
          <div className="bg-slate-950 border border-slate-800 rounded-xl p-3">
            <div className="text-[11px] text-slate-400">CNN Regions</div>
            <div className="text-xl font-bold text-indigo-400 mt-0.5">
              {doc.region_count}
            </div>
          </div>
          <div className="bg-slate-950 border border-slate-800 rounded-xl p-3">
            <div className="text-[11px] text-slate-400">Inference Speed</div>
            <div className="text-xl font-bold text-emerald-400 mt-0.5">
              {doc.ms_per_page.toFixed(1)} ms/p
            </div>
          </div>
        </div>

        <div className="space-y-2.5">
          <div className="text-xs font-semibold text-slate-300">
            Semantic Content-Type Breakdown
          </div>
          {ALL_CATEGORIES.map((cat) => {
            const cnt = doc.category_counts[cat] ?? 0;
            const pct = Math.round((cnt / maxCat) * 100);
            const color = DEFAULT_CATEGORY_COLORS[cat];
            return (
              <div key={cat} className="space-y-1">
                <div className="flex justify-between text-xs">
                  <span className="text-slate-300 font-medium">{cat}</span>
                  <span className="font-mono text-slate-400">{cnt}</span>
                </div>
                <div className="h-2 rounded-full bg-slate-950 overflow-hidden">
                  <div
                    className="h-full rounded-full"
                    style={{ width: `${pct}%`, backgroundColor: color }}
                  />
                </div>
              </div>
            );
          })}
        </div>

        <div className="pt-2 border-t border-slate-800 flex justify-between items-center text-xs">
          <span className="text-slate-400">
            Raw 11-Class DocLayNet detections preserved in SQLite + FTS5
          </span>
          <a
            href={`/api/documents/${doc.id}/export?format=markdown&min_conf=${minConf.toFixed(2)}`}
            target="_blank"
            rel="noreferrer"
            className="px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-semibold"
          >
            Export Markdown Report
          </a>
        </div>
      </div>
    </div>
  );
};
