import React, { useState } from "react";
import { BookOpen, FileSpreadsheet } from "lucide-react";
import type { DocumentDetail, OutlineItem } from "../types";

interface OutlineSidebarProps {
  doc: DocumentDetail | null;
  currentPage: number;
  onJumpToPage: (pageNumber: number, regionId?: string) => void;
}

export const OutlineSidebar: React.FC<OutlineSidebarProps> = ({
  doc,
  currentPage,
  onJumpToPage,
}) => {
  const [tab, setTab] = useState<"outline" | "pages">("outline");

  if (!doc) {
    return (
      <aside className="w-64 border-r border-slate-800 bg-slate-900/60 p-4 text-xs text-slate-500">
        No document loaded.
      </aside>
    );
  }

  return (
    <aside className="w-66 border-r border-slate-800 bg-slate-900/75 flex flex-col shrink-0">
      <div className="p-2 border-b border-slate-800 grid grid-cols-2 gap-1 bg-slate-950/60">
        <button
          type="button"
          onClick={() => setTab("outline")}
          className={`flex items-center justify-center gap-1.5 py-1.5 rounded-md text-xs font-medium transition cursor-pointer ${
            tab === "outline"
              ? "bg-indigo-600/20 text-indigo-300 border border-indigo-500/30"
              : "text-slate-400 hover:text-slate-200"
          }`}
        >
          <BookOpen className="w-3.5 h-3.5" />
          Outline ({doc.outline.length})
        </button>
        <button
          type="button"
          onClick={() => setTab("pages")}
          className={`flex items-center justify-center gap-1.5 py-1.5 rounded-md text-xs font-medium transition cursor-pointer ${
            tab === "pages"
              ? "bg-indigo-600/20 text-indigo-300 border border-indigo-500/30"
              : "text-slate-400 hover:text-slate-200"
          }`}
        >
          <FileSpreadsheet className="w-3.5 h-3.5" />
          Pages ({doc.page_count})
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-2.5 space-y-1.5">
        {tab === "outline" ? (
          doc.outline.length === 0 ? (
            <p className="text-xs text-slate-500 p-2">
              No Title or Section-header regions detected above threshold.
            </p>
          ) : (
            doc.outline.map((item: OutlineItem) => {
              const isMainTitle = item.label_raw === "Title";
              const active = item.page_number === currentPage;
              return (
                <button
                  key={item.region_id}
                  type="button"
                  onClick={() => onJumpToPage(item.page_number, item.region_id)}
                  className={`w-full text-left rounded-lg px-2.5 py-2 transition border cursor-pointer ${
                    active
                      ? "bg-indigo-500/15 border-indigo-500/40 text-white"
                      : "bg-slate-950/50 border-slate-800/70 hover:border-slate-700 text-slate-300"
                  } ${isMainTitle ? "" : "pl-4"}`}
                >
                  <div className="flex items-center justify-between gap-2 text-[10px] text-slate-400 mb-0.5">
                    <span className="uppercase tracking-wider font-semibold text-indigo-400">
                      {item.label_raw}
                    </span>
                    <span className="font-mono px-1.5 py-0.2 rounded bg-slate-800 text-slate-300">
                      p.{item.page_number}
                    </span>
                  </div>
                  <p className="text-xs font-medium line-clamp-2 leading-snug">
                    {item.text}
                  </p>
                </button>
              );
            })
          )
        ) : (
          doc.pages.map((p) => {
            const active = p.page_number === currentPage;
            return (
              <button
                key={p.page_number}
                type="button"
                onClick={() => onJumpToPage(p.page_number)}
                className={`w-full rounded-lg p-2 border transition flex items-center gap-3 cursor-pointer ${
                  active
                    ? "bg-indigo-600/15 border-indigo-500 text-white"
                    : "bg-slate-950/60 border-slate-800 hover:border-slate-700 text-slate-300"
                }`}
              >
                <img
                  src={p.image_url}
                  alt={`Page ${p.page_number}`}
                  className="w-12 h-16 object-cover rounded bg-white border border-slate-700 shrink-0"
                />
                <div className="text-left min-w-0">
                  <div className="text-xs font-semibold">Page {p.page_number}</div>
                  <div className="text-[11px] text-slate-400 mt-0.5">
                    {p.region_count} CNN regions
                  </div>
                </div>
              </button>
            );
          })
        )}
      </div>
    </aside>
  );
};
