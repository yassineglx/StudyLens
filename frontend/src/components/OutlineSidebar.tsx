import React, { useMemo, useState } from "react";
import { Layers, ListTree } from "lucide-react";
import {
  ALL_CATEGORIES,
  DEFAULT_CATEGORY_COLORS,
  type DocumentDetail,
  type EngineMode,
  type OutlineItem,
} from "../types";

interface OutlineSidebarProps {
  doc: DocumentDetail | null;
  currentPage: number;
  selectedRegionId: string | null;
  minConf: number;
  selectedCategory: string;
  onSelectCategory: (cat: string) => void;
  engineMode: EngineMode;
  categoryColors: Record<string, string>;
  onJumpToPage: (pageNumber: number, regionId?: string) => void;
}

const ENGINE_SHORT_LABELS: Record<EngineMode, string> = {
  yolov8m: "YOLOv8m",
  custom_cnn: "Custom CNN",
  hybrid: "Hybrid",
};

export const OutlineSidebar: React.FC<OutlineSidebarProps> = ({
  doc,
  currentPage,
  selectedRegionId,
  minConf,
  selectedCategory,
  onSelectCategory,
  engineMode,
  categoryColors,
  onJumpToPage,
}) => {
  const [tab, setTab] = useState<"outline" | "pages">("outline");

  const colors = useMemo(
    () => ({ ...DEFAULT_CATEGORY_COLORS, ...categoryColors }),
    [categoryColors]
  );

  const outlineSelectionState = useMemo(() => {
    if (!doc) {
      return { hasExplicitOutlineSelection: false, fallbackRegionId: null };
    }
    const hasExplicitOutlineSelection = doc.outline.some(
      (item) => item.region_id === selectedRegionId
    );
    const firstOnPage = doc.outline.find(
      (item) => item.page_number === currentPage
    );
    return {
      hasExplicitOutlineSelection,
      fallbackRegionId: hasExplicitOutlineSelection
        ? null
        : (firstOnPage?.region_id ?? null),
    };
  }, [doc, selectedRegionId, currentPage]);

  const activeCategories = useMemo(() => {
    if (!doc) return [];
    return ALL_CATEGORIES.filter((cat) => (doc.category_counts[cat] ?? 0) > 0);
  }, [doc]);

  if (!doc) {
    return (
      <aside className="w-[248px] border-r border-[#262B38] bg-[#14171F] p-4 text-xs text-[#8B93A7] shrink-0 select-none">
        No document loaded.
      </aside>
    );
  }

  const activeEngineKey = doc.engine_used ?? engineMode;
  const shortEngine = ENGINE_SHORT_LABELS[activeEngineKey] ?? "YOLOv8m";
  const visibleRegionCount = doc.region_count;

  return (
    <aside className="w-[248px] border-r border-[#262B38] bg-[#14171F] flex flex-col shrink-0 select-none">
      {/* 1. Refined Segmented Tab Switcher */}
      <div className="p-3 pb-2.5 shrink-0">
        <div className="grid grid-cols-2 gap-1 rounded-lg bg-[#0E1015] p-1 border border-[#262B38]/80">
          <button
            type="button"
            onClick={() => setTab("outline")}
            className={`py-1.5 px-2.5 rounded-md text-xs font-medium inline-flex items-center justify-center gap-1.5 transition-all cursor-pointer ${
              tab === "outline"
                ? "bg-[#1E2330] text-[#F4F5F7] shadow-sm ring-1 ring-white/5"
                : "text-[#8B93A7] hover:text-[#F4F5F7]"
            }`}
          >
            <ListTree className="w-3.5 h-3.5 shrink-0" />
            <span>Outline</span>
          </button>

          <button
            type="button"
            onClick={() => setTab("pages")}
            className={`py-1.5 px-2.5 rounded-md text-xs font-medium inline-flex items-center justify-center gap-1.5 transition-all cursor-pointer ${
              tab === "pages"
                ? "bg-[#1E2330] text-[#F4F5F7] shadow-sm ring-1 ring-white/5"
                : "text-[#8B93A7] hover:text-[#F4F5F7]"
            }`}
          >
            <Layers className="w-3.5 h-3.5 shrink-0" />
            <span>Pages</span>
            <span
              aria-hidden="true"
              className={`font-mono tabular-nums text-[10px] px-1.5 py-0.2 rounded ${
                tab === "pages"
                  ? "bg-[#0E1015]/80 text-[#C3C0FF]"
                  : "bg-[#14171F] text-[#8B93A7]"
              }`}
            >
              {doc.page_count}
            </span>
          </button>
        </div>
      </div>

      {/* 2 & 3. Scrollable Navigation Body (Outline Tree or Pages Thumbnail Strip) */}
      <div className="flex-1 min-h-0 overflow-y-auto px-3 py-1.5">
        {tab === "outline" ? (
          <div>
            <div className="px-1.5 pb-2 flex items-center justify-between">
              <span className="text-[10px] font-semibold uppercase tracking-[0.08em] text-[#6B7280]">
                Document Outline
              </span>
              <span className="font-mono tabular-nums text-[10px] px-1.5 py-0.5 rounded bg-[#1B1F2A]/80 text-[#8B93A7] border border-[#262B38]/70">
                {doc.outline.length}
              </span>
            </div>

            {doc.outline.length === 0 ? (
              <p className="text-xs text-[#525A6C] px-1.5 py-3 leading-relaxed">
                No Title or Section-header regions detected above threshold.
              </p>
            ) : (
              <nav aria-label="Document Outline" className="space-y-0.5">
                {doc.outline.map((item: OutlineItem) => {
                  const isMainTitle = item.label_raw === "Title";
                  const isExplicitlySelected =
                    selectedRegionId === item.region_id;
                  const isFallbackCurrent =
                    outlineSelectionState.fallbackRegionId === item.region_id;
                  const isSamePageSibling =
                    item.page_number === currentPage &&
                    !isExplicitlySelected &&
                    !isFallbackCurrent;

                  return (
                    <div
                      key={item.region_id}
                      className={
                        isMainTitle
                          ? ""
                          : "ml-3 pl-3 border-l border-[#262B38]"
                      }
                    >
                      <button
                        type="button"
                        onClick={() =>
                          onJumpToPage(item.page_number, item.region_id)
                        }
                        title={item.text}
                        className={`group relative w-full text-left rounded-lg py-1.5 pr-2 pl-2.5 flex items-start justify-between gap-2 transition-colors cursor-pointer ${
                          isExplicitlySelected
                            ? "bg-[#4F46E5]/12 ring-1 ring-[#4F46E5]/25"
                            : isFallbackCurrent
                              ? "bg-[#1B1F2A]/85"
                              : "hover:bg-[#1B1F2A]/55"
                        }`}
                      >
                        {(isExplicitlySelected || isFallbackCurrent) && (
                          <span
                            className={`absolute left-1 top-1.5 bottom-1.5 w-0.5 rounded-full ${
                              isExplicitlySelected
                                ? "bg-[#4F46E5]"
                                : "bg-[#4F46E5]/75"
                            }`}
                            aria-hidden="true"
                          />
                        )}

                        <span
                          className={`line-clamp-2 leading-snug min-w-0 ${
                            isMainTitle
                              ? "text-[12.5px] font-semibold text-[#F4F5F7]"
                              : isExplicitlySelected || isFallbackCurrent
                                ? "text-[12px] font-medium text-[#F4F5F7]"
                                : "text-[12px] font-normal text-[#A8B0C2] group-hover:text-[#F4F5F7]"
                          }`}
                        >
                          {item.text}
                        </span>

                        <span
                          className={`text-[11px] font-mono tabular-nums px-1.5 py-0.5 rounded self-start mt-0.5 shrink-0 inline-flex items-center gap-1 transition-colors ${
                            isExplicitlySelected
                              ? "bg-[#4F46E5]/20 text-[#C3C0FF]"
                              : isFallbackCurrent
                                ? "bg-[#4F46E5]/14 text-[#C3C0FF]"
                                : "bg-[#1B1F2A]/70 text-[#8B93A7] group-hover:text-[#F4F5F7]"
                          }`}
                        >
                          {isSamePageSibling && (
                            <span
                              className="w-1 h-1 rounded-full bg-[#4F46E5]/80"
                              aria-hidden="true"
                            />
                          )}
                          {`p.${item.page_number}`}
                        </span>
                      </button>
                    </div>
                  );
                })}
              </nav>
            )}
          </div>
        ) : (
          <div className="space-y-2.5 pb-1">
            {doc.pages.map((p) => {
              const active = p.page_number === currentPage;
              return (
                <button
                  key={p.page_number}
                  type="button"
                  onClick={() => onJumpToPage(p.page_number)}
                  className={`group w-full text-left rounded-xl p-2 border transition-all cursor-pointer ${
                    active
                      ? "ring-1 ring-[#4F46E5]/80 border-[#4F46E5]/60 bg-[#4F46E5]/8 shadow-[0_0_20px_-6px_rgba(79,70,229,0.35)]"
                      : "bg-[#181C26] border-[#262B38] hover:border-[#3B4254]"
                  }`}
                >
                  <div className="w-full aspect-[1/1.38] rounded-lg bg-white border border-[#262B38]/80 overflow-hidden">
                    <img
                      src={p.image_url}
                      alt={`Page ${p.page_number}`}
                      className="w-full h-full object-contain block"
                      loading="lazy"
                    />
                  </div>

                  <div className="mt-2 px-0.5 flex items-center justify-between gap-2">
                    <span
                      className={`text-[11.5px] font-mono tabular-nums font-medium ${
                        active
                          ? "text-[#F4F5F7]"
                          : "text-[#A8B0C2] group-hover:text-[#F4F5F7]"
                      }`}
                    >
                      {`Page ${p.page_number}`}
                    </span>
                    <span
                      className={`text-[10px] font-mono tabular-nums px-1.5 py-0.5 rounded-md border ${
                        active
                          ? "bg-[#4F46E5]/20 border-[#4F46E5]/35 text-[#C3C0FF]"
                          : "bg-[#0E1015]/80 border-[#262B38] text-[#8B93A7]"
                      }`}
                    >
                      {`${p.region_count} ${p.region_count === 1 ? "region" : "regions"}`}
                    </span>
                  </div>
                </button>
              );
            })}
          </div>
        )}
      </div>

      {/* 4. Docked Real "Document Composition" Summary Card */}
      <div className="mx-3 mt-2 mb-2.5 p-3 rounded-xl bg-[#0E1015]/85 border border-[#262B38]/90 space-y-2.5 shrink-0">
        <div className="flex items-center justify-between gap-2">
          <span className="text-[11px] font-medium text-[#8B93A7]">
            Composition
          </span>
          <span className="font-mono tabular-nums text-[10px] px-1.5 py-0.5 rounded bg-[#1B1F2A] border border-[#262B38] text-[#8B93A7]">
            {`≥ ${Math.round(minConf * 100)}%`}
          </span>
        </div>

        {/* 6px Multi-Color Stacked Proportional Bar */}
        <div className="h-1.5 w-full rounded-full bg-[#1B1F2A] overflow-hidden flex gap-[1px]">
          {visibleRegionCount > 0 ? (
            activeCategories.map((cat) => {
              const cnt = doc.category_counts[cat] ?? 0;
              const pct = (cnt / visibleRegionCount) * 100;
              return (
                <div
                  key={cat}
                  className="h-full first:rounded-l-full last:rounded-r-full transition-all duration-300"
                  style={{
                    width: `${pct}%`,
                    backgroundColor: colors[cat],
                  }}
                  title={`${cat}: ${cnt} (${pct.toFixed(0)}%)`}
                />
              );
            })
          ) : (
            <div className="w-full h-full bg-[#262B38]/60 rounded-full" />
          )}
        </div>

        {/* 2-Column Interactive Micro-Legend */}
        {activeCategories.length > 0 ? (
          <div className="grid grid-cols-2 gap-1 pt-0.5">
            {activeCategories.map((cat) => {
              const cnt = doc.category_counts[cat] ?? 0;
              const color = colors[cat];
              const isCatActive = selectedCategory === cat;
              return (
                <button
                  key={cat}
                  type="button"
                  aria-label={`Toggle ${cat} composition filter`}
                  aria-pressed={isCatActive}
                  onClick={() =>
                    onSelectCategory(isCatActive ? "All" : cat)
                  }
                  className={`flex items-center justify-between gap-1.5 px-1.5 py-1 rounded-md text-left transition-colors border cursor-pointer ${
                    isCatActive
                      ? "text-[#F4F5F7]"
                      : "bg-transparent border-transparent text-[#A8B0C2] hover:bg-[#1B1F2A] hover:text-[#F4F5F7]"
                  }`}
                  style={
                    isCatActive
                      ? {
                          backgroundColor: `${color}20`,
                          borderColor: `${color}55`,
                        }
                      : undefined
                  }
                >
                  <span className="flex items-center gap-1.5 min-w-0">
                    <span
                      className="w-1.5 h-1.5 rounded-full shrink-0"
                      style={{ backgroundColor: color }}
                    />
                    <span className="text-[11px] truncate">{cat}</span>
                  </span>
                  <span className="font-mono tabular-nums text-[10.5px] text-[#8B93A7] shrink-0">
                    {cnt}
                  </span>
                </button>
              );
            })}
          </div>
        ) : (
          <p className="text-[11px] text-[#525A6C]">
            No regions above threshold
          </p>
        )}
      </div>

      {/* Bottom Status Footer */}
      <div className="px-3.5 py-2.5 border-t border-[#262B38]/80 flex items-center justify-between gap-2 text-[11px] text-[#8B93A7] shrink-0">
        <span className="font-mono tabular-nums truncate">
          {`${doc.page_count} ${doc.page_count === 1 ? "page" : "pages"} · ${visibleRegionCount} ${visibleRegionCount === 1 ? "region" : "regions"}`}
        </span>
        <span className="inline-flex items-center gap-1.5 font-mono text-[10.5px] text-[#8B93A7] shrink-0">
          <span
            className="w-1.5 h-1.5 rounded-full bg-[#059669]"
            aria-hidden="true"
          />
          <span>{shortEngine}</span>
        </span>
      </div>
    </aside>
  );
};
