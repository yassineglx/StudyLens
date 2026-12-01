import React, { useState } from "react";
import type { DocumentDetail, OutlineItem } from "../types";

interface OutlineSidebarProps {
  doc: DocumentDetail | null;
  currentPage: number;
  selectedRegionId: string | null;
  onJumpToPage: (pageNumber: number, regionId?: string) => void;
}

export const OutlineSidebar: React.FC<OutlineSidebarProps> = ({
  doc,
  currentPage,
  selectedRegionId,
  onJumpToPage,
}) => {
  const [tab, setTab] = useState<"outline" | "pages">("outline");

  if (!doc) {
    return (
      <aside className="w-[220px] border-r border-[#262B38] bg-[#14171F] p-4 text-xs text-[#8B93A7] shrink-0 select-none">
        No document loaded.
      </aside>
    );
  }

  return (
    <aside className="w-[220px] border-r border-[#262B38] bg-[#14171F] flex flex-col justify-between shrink-0 select-none">
      {/* Segmented 2-Tab Pill Switcher */}
      <div className="p-3.5 pb-2">
        <div className="flex p-0.5 rounded-full bg-[#0E1015] border border-[#262B38]">
          <button
            type="button"
            onClick={() => setTab("outline")}
            className={`flex-1 py-1 px-2.5 text-center rounded-full text-xs font-medium transition-colors cursor-pointer ${
              tab === "outline"
                ? "bg-[#1B1F2A] text-[#F4F5F7] shadow-xs"
                : "text-[#8B93A7] hover:text-[#F4F5F7]"
            }`}
          >
            Outline
          </button>
          <button
            type="button"
            onClick={() => setTab("pages")}
            className={`flex-1 py-1 px-2.5 text-center rounded-full text-xs font-medium transition-colors cursor-pointer ${
              tab === "pages"
                ? "bg-[#1B1F2A] text-[#F4F5F7] shadow-xs"
                : "text-[#8B93A7] hover:text-[#F4F5F7]"
            }`}
          >
            Pages
          </button>
        </div>
      </div>

      {/* Scrollable Navigation Body */}
      <div className="flex-1 overflow-y-auto px-3 py-2">
        {tab === "outline" ? (
          doc.outline.length === 0 ? (
            <p className="text-xs text-[#525A6C] px-2 py-3 leading-relaxed">
              No Title or Section-header regions detected above threshold.
            </p>
          ) : (
            <nav aria-label="Document Outline" className="space-y-0.5">
              {doc.outline.map((item: OutlineItem) => {
                const isMainTitle = item.label_raw === "Title";
                const isSelected = selectedRegionId === item.region_id;
                const isActivePage = item.page_number === currentPage;
                const highlighted =
                  isSelected || (selectedRegionId === null && isActivePage);

                return (
                  <button
                    key={item.region_id}
                    type="button"
                    onClick={() => onJumpToPage(item.page_number, item.region_id)}
                    title={item.text}
                    className={`group relative w-full text-left rounded-lg py-1.5 pr-2.5 flex items-baseline justify-between gap-2 transition-colors cursor-pointer ${
                      isMainTitle ? "pl-2.5" : "pl-5"
                    } ${
                      highlighted
                        ? "bg-[#1B1F2A] text-[#F4F5F7]"
                        : "text-[#8B93A7] hover:bg-[#1B1F2A]/60 hover:text-[#F4F5F7]"
                    }`}
                  >
                    {highlighted && (
                      <span
                        className="absolute left-0 top-1.5 bottom-1.5 w-0.5 rounded-r bg-[#4F46E5]"
                        aria-hidden="true"
                      />
                    )}
                    <span
                      className={`text-xs leading-snug line-clamp-2 min-w-0 ${
                        isMainTitle ? "font-medium text-[#F4F5F7]" : "font-normal"
                      }`}
                    >
                      {item.text}
                    </span>
                    <span
                      className={`font-mono tabular-nums text-[11px] shrink-0 ${
                        highlighted
                          ? "text-[#C3C0FF]"
                          : "text-[#525A6C] group-hover:text-[#8B93A7]"
                      }`}
                    >
                      p. {item.page_number}
                    </span>
                  </button>
                );
              })}
            </nav>
          )
        ) : (
          <div className="space-y-2">
            {doc.pages.map((p) => {
              const active = p.page_number === currentPage;
              return (
                <button
                  key={p.page_number}
                  type="button"
                  onClick={() => onJumpToPage(p.page_number)}
                  className={`w-full rounded-lg p-2 border transition-colors flex items-center gap-2.5 cursor-pointer relative ${
                    active
                      ? "bg-[#1B1F2A] border-[#4F46E5]/60 text-[#F4F5F7]"
                      : "bg-[#0E1015]/60 border-[#262B38] hover:border-[#363D4F] text-[#8B93A7] hover:text-[#F4F5F7]"
                  }`}
                >
                  <img
                    src={p.image_url}
                    alt={`Page ${p.page_number}`}
                    className="w-11 h-15 object-cover rounded-[3px] bg-white border border-[#262B38] shrink-0"
                    loading="lazy"
                  />
                  <div className="text-left min-w-0 flex-1">
                    <div className="text-xs font-medium text-[#F4F5F7] font-mono tabular-nums">
                      Page {p.page_number}
                    </div>
                    <div className="text-[11px] text-[#8B93A7] font-mono tabular-nums mt-0.5">
                      {p.region_count} {p.region_count === 1 ? "region" : "regions"}
                    </div>
                  </div>
                </button>
              );
            })}
          </div>
        )}
      </div>

      {/* Quiet Bottom Summary Line */}
      <div className="px-4 py-3 border-t border-[#262B38] flex items-center justify-between">
        <span className="font-mono tabular-nums text-[11px] text-[#8B93A7]">
          {`${doc.page_count} ${doc.page_count === 1 ? "page" : "pages"} · ${doc.region_count} ${doc.region_count === 1 ? "region" : "regions"}`}
        </span>
        <span
          className="w-1.5 h-1.5 rounded-full bg-[#059669] shrink-0"
          title="Visual index ready"
        />
      </div>
    </aside>
  );
};
