import React from "react";
import { ArrowUpRight, Flame, Search, Sparkles, X } from "lucide-react";
import {
  ALL_CATEGORIES,
  DEFAULT_CATEGORY_COLORS,
  type DocumentDetail,
  type RegionItem,
} from "../types";

interface VisualIndexPaneProps {
  doc: DocumentDetail | null;
  regions: RegionItem[];
  selectedCategory: string;
  onSelectCategory: (cat: string) => void;
  searchQuery: string;
  onChangeSearch: (q: string) => void;
  selectedRegionId: string | null;
  onJumpToRegion: (region: RegionItem) => void;
  onInspectCustomCnn: (region: RegionItem) => void;
  customCnnReady: boolean;
  categoryColors: Record<string, string>;
}

const VISUAL_CROP_CATEGORIES = new Set(["Table", "Figure", "Formula"]);

export const VisualIndexPane: React.FC<VisualIndexPaneProps> = ({
  doc,
  regions,
  selectedCategory,
  onSelectCategory,
  searchQuery,
  onChangeSearch,
  selectedRegionId,
  onJumpToRegion,
  onInspectCustomCnn,
  customCnnReady,
  categoryColors,
}) => {
  const colors = { ...DEFAULT_CATEGORY_COLORS, ...categoryColors };
  const totalDocRegions = doc?.region_count ?? 0;

  return (
    <aside className="w-98 border-l border-slate-800 bg-slate-900/80 flex flex-col shrink-0">
      <div className="p-3.5 border-b border-slate-800 space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-1.5">
            <Sparkles className="w-4 h-4 text-indigo-400" />
            <h2 className="text-xs font-bold uppercase tracking-wider text-slate-200">
              Visual Content Index
            </h2>
          </div>
          <span className="text-xs text-slate-400 font-mono">
            {regions.length} match{regions.length === 1 ? "" : "es"}
          </span>
        </div>

        <div className="relative">
          <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            aria-label="Search indexed document regions"
            placeholder="Search text inside regions (FTS5)..."
            value={searchQuery}
            onChange={(e) => onChangeSearch(e.target.value)}
            className="w-full bg-slate-950 border border-slate-800 focus:border-indigo-500 rounded-lg pl-8.5 pr-8 py-1.5 text-xs text-slate-100 placeholder:text-slate-500 focus:outline-none"
          />
          {searchQuery && (
            <button
              type="button"
              onClick={() => onChangeSearch("")}
              aria-label="Clear search"
              className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-200 cursor-pointer"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          )}
        </div>

        <div className="flex flex-wrap gap-1.5">
          <button
            type="button"
            aria-label="Filter All"
            onClick={() => onSelectCategory("All")}
            className={`px-2.5 py-1 rounded-md text-xs font-medium transition border cursor-pointer ${
              selectedCategory === "All"
                ? "bg-indigo-600 text-white border-indigo-500"
                : "bg-slate-950 text-slate-300 border-slate-800 hover:border-slate-700"
            }`}
          >
            All ({totalDocRegions})
          </button>

          {ALL_CATEGORIES.map((cat) => {
            const count = doc?.category_counts?.[cat] ?? 0;
            const active = selectedCategory === cat;
            const color = colors[cat];
            return (
              <button
                key={cat}
                type="button"
                aria-label={`Filter ${cat}`}
                onClick={() => onSelectCategory(cat)}
                className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium transition border cursor-pointer ${
                  active
                    ? "text-white border-transparent shadow-sm"
                    : "bg-slate-950 text-slate-300 border-slate-800 hover:border-slate-700"
                }`}
                style={active ? { backgroundColor: color } : undefined}
              >
                {!active && (
                  <span
                    className="w-2 h-2 rounded-full"
                    style={{ backgroundColor: color }}
                  />
                )}
                <span>{cat}</span>
                <span className="opacity-80 font-mono text-[11px]">{count}</span>
              </button>
            );
          })}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-3 space-y-2.5">
        {regions.length === 0 ? (
          <div className="text-center py-10 px-4 text-xs text-slate-500">
            No indexed regions match the selected content type, search query, and
            confidence threshold.
          </div>
        ) : (
          regions.map((reg) => {
            const color = colors[reg.category] ?? "#3B82F6";
            const isSelected = reg.id === selectedRegionId;
            const showVisualCrop =
              VISUAL_CROP_CATEGORIES.has(reg.category) || selectedCategory !== "All";

            return (
              <div
                key={reg.id}
                className={`rounded-xl border p-3 transition ${
                  isSelected
                    ? "bg-indigo-950/40 border-indigo-400 shadow-md"
                    : "bg-slate-950/80 border-slate-800/90 hover:border-slate-700"
                }`}
              >
                <div className="flex items-center justify-between gap-2 mb-2">
                  <div className="flex items-center gap-1.5">
                    <span
                      className="px-2 py-0.5 rounded text-[11px] font-bold text-white"
                      style={{ backgroundColor: color }}
                    >
                      {reg.category}
                    </span>
                    <span className="text-[11px] text-slate-400 font-mono">
                      {reg.label_raw} · {Math.round(reg.confidence * 100)}%
                    </span>
                    {reg.ocr_used && (
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-300 border border-amber-500/30 font-semibold">
                        OCR
                      </span>
                    )}
                  </div>

                  <div className="flex items-center gap-1">
                    {customCnnReady && (
                      <button
                        type="button"
                        aria-label={`Inspect ${reg.id} with Custom CNN`}
                        onClick={() => onInspectCustomCnn(reg)}
                        title="Inspect crop with Custom 4-Block CNN + Grad-CAM"
                        className="inline-flex items-center gap-1 px-2 py-1 rounded-md bg-amber-500/15 hover:bg-amber-500/30 text-amber-300 border border-amber-500/30 text-[11px] font-semibold transition cursor-pointer"
                      >
                        <Flame className="w-3 h-3" />
                        <span>CNN</span>
                      </button>
                    )}
                    <button
                      type="button"
                      aria-label={`Jump to Page ${reg.page_number}`}
                      onClick={() => onJumpToRegion(reg)}
                      className="inline-flex items-center gap-1 px-2 py-1 rounded-md bg-indigo-600/20 hover:bg-indigo-600 text-indigo-300 hover:text-white border border-indigo-500/30 text-[11px] font-semibold transition cursor-pointer"
                    >
                      <span>Page {reg.page_number}</span>
                      <ArrowUpRight className="w-3 h-3" />
                    </button>
                  </div>
                </div>

                {showVisualCrop && (
                  <div
                    onClick={() => onJumpToRegion(reg)}
                    className="mb-2 rounded-lg bg-white p-1.5 border border-slate-700/70 overflow-hidden cursor-pointer"
                  >
                    <img
                      src={reg.crop_url}
                      alt={`${reg.category} on page ${reg.page_number}`}
                      className="max-h-36 w-full object-contain mx-auto"
                      loading="lazy"
                    />
                  </div>
                )}

                {reg.text_content ? (
                  <p className="text-xs text-slate-300 line-clamp-3 leading-relaxed">
                    {reg.text_content}
                  </p>
                ) : (
                  <p className="text-[11px] italic text-slate-500">
                    Visual graphic region (non-textual)
                  </p>
                )}
              </div>
            );
          })
        )}
      </div>
    </aside>
  );
};
