import React from "react";
import { ArrowUpRight, Crosshair, Search, Sparkles, X } from "lucide-react";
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
    <aside className="w-[340px] border-l border-[#262B38] bg-[#14171F] flex flex-col shrink-0">
      {/* Top Search & Semantic Filter Chips */}
      <div className="p-4 border-b border-[#262B38] space-y-3">
        <div className="relative flex items-center">
          <Search className="w-3.5 h-3.5 text-[#8B93A7] pointer-events-none absolute left-3" />
          <input
            type="text"
            aria-label="Search indexed document regions"
            placeholder="Search text, tables, formulas..."
            value={searchQuery}
            onChange={(e) => onChangeSearch(e.target.value)}
            className="w-full h-9 bg-[#0E1015] border border-[#262B38] focus:border-[#4F46E5] rounded-xl pl-8.5 pr-14 text-xs text-[#F4F5F7] placeholder:text-[#525A6C] focus:outline-none transition-colors"
          />
          {searchQuery ? (
            <button
              type="button"
              onClick={() => onChangeSearch("")}
              aria-label="Clear search"
              className="absolute right-2.5 p-0.5 rounded text-[#8B93A7] hover:text-[#F4F5F7] cursor-pointer"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          ) : (
            <span className="pointer-events-none absolute right-2.5 px-1.5 py-0.5 rounded bg-[#1B1F2A] border border-[#262B38] text-[10px] font-mono text-[#8B93A7]">
              FTS5
            </span>
          )}
        </div>

        <div
          aria-label="Region Type Filters"
          role="toolbar"
          className="flex flex-wrap gap-1.5"
        >
          <button
            type="button"
            aria-label="Filter All"
            onClick={() => onSelectCategory("All")}
            className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-medium transition-colors border cursor-pointer ${
              selectedCategory === "All"
                ? "bg-[#1B1F2A] text-[#F4F5F7] border-[#363D4F]"
                : "bg-[#0E1015] text-[#8B93A7] border-[#262B38] hover:text-[#F4F5F7] hover:border-[#363D4F]"
            }`}
          >
            <span>All</span>
            <span className="font-mono tabular-nums text-[10px] text-[#8B93A7]">
              {totalDocRegions}
            </span>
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
                className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-medium transition-colors border cursor-pointer ${
                  active
                    ? "text-[#F4F5F7]"
                    : "bg-[#0E1015] text-[#8B93A7] border-[#262B38] hover:text-[#F4F5F7] hover:border-[#363D4F]"
                }`}
                style={
                  active
                    ? {
                        backgroundColor: `${color}22`,
                        borderColor: `${color}66`,
                      }
                    : undefined
                }
              >
                <span
                  className="w-1.5 h-1.5 rounded-full shrink-0"
                  style={{ backgroundColor: color }}
                />
                <span>{cat}</span>
                <span className="font-mono tabular-nums text-[10px] opacity-80">
                  {count}
                </span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Scrollable Region Cards Stream */}
      <div className="flex-1 overflow-y-auto p-3.5 space-y-3">
        {regions.length === 0 ? (
          <div className="text-center py-12 px-4 text-xs text-[#8B93A7] leading-relaxed">
            No indexed regions match the selected content type, search query, and
            confidence threshold.
          </div>
        ) : (
          regions.map((reg) => {
            const color = colors[reg.category] ?? "#2563EB";
            const isSelected = reg.id === selectedRegionId;
            const showVisualCrop =
              VISUAL_CROP_CATEGORIES.has(reg.category) ||
              selectedCategory !== "All";

            return (
              <div
                key={reg.id}
                className={`relative rounded-xl bg-[#1B1F2A] p-3.5 border transition-colors flex flex-col gap-2.5 ${
                  isSelected
                    ? "border-[#FACC15]/75 shadow-[0_8px_24px_-4px_rgba(0,0,0,0.45)]"
                    : "border-[#262B38] hover:border-[#363D4F]"
                }`}
              >
                {isSelected && (
                  <span
                    className="absolute left-0 top-3 bottom-3 w-0.5 rounded-r bg-[#FACC15]"
                    aria-hidden="true"
                  />
                )}

                {/* Card Top Row: Soft Tinted Category Pill, Confidence %, OCR Badge & Page Jump */}
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2 min-w-0">
                    <span
                      className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-md text-[11px] font-mono font-medium text-[#F4F5F7] border shrink-0"
                      style={{
                        backgroundColor: `${color}20`,
                        borderColor: `${color}4D`,
                      }}
                    >
                      <span
                        className="w-1.5 h-1.5 rounded-full shrink-0"
                        style={{ backgroundColor: color }}
                      />
                      {reg.category}
                    </span>
                    <span className="font-mono tabular-nums text-[11px] text-[#8B93A7]">
                      {Math.round(reg.confidence * 100)}%
                    </span>
                    {reg.ocr_used && (
                      <span className="px-1.5 py-0.5 rounded text-[10px] font-mono font-medium bg-amber-500/15 text-amber-300 border border-amber-500/30">
                        OCR
                      </span>
                    )}
                  </div>

                  <button
                    type="button"
                    aria-label={`Jump to Page ${reg.page_number}`}
                    onClick={() => onJumpToRegion(reg)}
                    className="inline-flex items-center gap-0.5 font-mono tabular-nums text-[11px] text-[#8B93A7] hover:text-[#F4F5F7] transition-colors shrink-0 cursor-pointer"
                  >
                    <span>Page {reg.page_number}</span>
                    <ArrowUpRight className="w-3 h-3" />
                  </button>
                </div>

                {/* Crisp White-Backed Thumbnail Container */}
                {showVisualCrop && (
                  <div
                    onClick={() => onJumpToRegion(reg)}
                    className="rounded-lg bg-white p-2 border border-zinc-200 shadow-inner overflow-hidden cursor-pointer"
                  >
                    <img
                      src={reg.crop_url}
                      alt={`${reg.category} on page ${reg.page_number}`}
                      className="max-h-36 w-full object-contain mx-auto block"
                      loading="lazy"
                    />
                  </div>
                )}

                {/* Extracted Text Snippet */}
                {reg.text_content ? (
                  <p className="text-xs text-[#F4F5F7]/90 line-clamp-3 leading-relaxed">
                    {reg.text_content}
                  </p>
                ) : (
                  <p className="text-[11px] italic text-[#525A6C]">
                    Visual graphic region (non-textual)
                  </p>
                )}

                {/* Quiet Footer Action Bar */}
                <div className="pt-2 border-t border-[#262B38]/80 flex items-center justify-between gap-2">
                  <button
                    type="button"
                    onClick={() => onJumpToRegion(reg)}
                    className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[11px] font-mono font-medium transition-colors cursor-pointer ${
                      isSelected
                        ? "bg-[#4F46E5] text-[#F4F5F7]"
                        : "bg-[#14171F] hover:bg-[#222736] text-[#F4F5F7] border border-[#262B38]"
                    }`}
                  >
                    <Crosshair className="w-3 h-3" />
                    <span>Locate</span>
                  </button>

                  {customCnnReady && (
                    <button
                      type="button"
                      aria-label={`Inspect ${reg.id} with Custom CNN`}
                      onClick={() => onInspectCustomCnn(reg)}
                      title="Inspect crop with Custom 4-Block CNN + Grad-CAM"
                      className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[11px] font-mono font-medium text-[#8B93A7] hover:text-[#F4F5F7] hover:bg-[#14171F] transition-colors cursor-pointer"
                    >
                      <Sparkles className="w-3 h-3 text-[#FACC15]" />
                      <span>Grad-CAM</span>
                    </button>
                  )}
                </div>
              </div>
            );
          })
        )}
      </div>
    </aside>
  );
};
