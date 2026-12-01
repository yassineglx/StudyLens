import React, { useState } from "react";
import { ChevronLeft, ChevronRight, ZoomIn, ZoomOut } from "lucide-react";
import {
  ALL_CATEGORIES,
  DEFAULT_CATEGORY_COLORS,
  type PageDetail,
  type RegionItem,
} from "../types";

interface PageVisionStageProps {
  page: PageDetail | null;
  pageCount: number;
  minConf: number;
  showBoxes: boolean;
  selectedRegionId: string | null;
  onSelectRegion: (region: RegionItem) => void;
  onChangePage: (pageNumber: number) => void;
  categoryColors: Record<string, string>;
}

export const PageVisionStage: React.FC<PageVisionStageProps> = ({
  page,
  pageCount,
  minConf,
  showBoxes,
  selectedRegionId,
  onSelectRegion,
  onChangePage,
  categoryColors,
}) => {
  const [zoom, setZoom] = useState<number>(1.0);
  const [hoveredId, setHoveredId] = useState<string | null>(null);

  if (!page) {
    return (
      <main className="flex-1 flex items-center justify-center bg-slate-950 text-slate-500 text-sm">
        Loading rendered PDF page...
      </main>
    );
  }

  const visibleRegions = page.regions.filter((r) => r.confidence >= minConf);
  const colors = { ...DEFAULT_CATEGORY_COLORS, ...categoryColors };

  return (
    <main className="flex-1 flex flex-col bg-slate-950 min-w-0">
      <div className="h-11 border-b border-slate-800/90 bg-slate-900/60 px-4 flex items-center justify-between gap-2 shrink-0">
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            disabled={page.page_number <= 1}
            onClick={() => onChangePage(page.page_number - 1)}
            aria-label="Previous page"
            className="p-1.5 rounded-md bg-slate-900 border border-slate-800 hover:border-slate-700 disabled:opacity-40 cursor-pointer"
          >
            <ChevronLeft className="w-4 h-4" />
          </button>
          <span className="text-xs font-semibold px-2.5 py-1 rounded bg-slate-900 border border-slate-800 text-slate-200">
            Page {page.page_number} / {pageCount}
          </span>
          <button
            type="button"
            disabled={page.page_number >= pageCount}
            onClick={() => onChangePage(page.page_number + 1)}
            aria-label="Next page"
            className="p-1.5 rounded-md bg-slate-900 border border-slate-800 hover:border-slate-700 disabled:opacity-40 cursor-pointer"
          >
            <ChevronRight className="w-4 h-4" />
          </button>
          <span className="ml-2 text-xs text-slate-400">
            {visibleRegions.length} active CNN regions on page
          </span>
        </div>

        <div className="hidden lg:flex items-center gap-2.5">
          {ALL_CATEGORIES.map((cat) => (
            <div key={cat} className="flex items-center gap-1 text-[11px] text-slate-300">
              <span
                className="w-2.5 h-2.5 rounded-xs inline-block"
                style={{ backgroundColor: colors[cat] }}
              />
              <span>{cat}</span>
            </div>
          ))}
        </div>

        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={() => setZoom((z) => Math.max(0.65, +(z - 0.15).toFixed(2)))}
            aria-label="Zoom out"
            className="p-1.5 rounded-md bg-slate-900 border border-slate-800 hover:border-slate-700 cursor-pointer"
          >
            <ZoomOut className="w-3.5 h-3.5" />
          </button>
          <span className="text-xs font-mono text-slate-300 w-12 text-center">
            {Math.round(zoom * 100)}%
          </span>
          <button
            type="button"
            onClick={() => setZoom((z) => Math.min(1.75, +(z + 0.15).toFixed(2)))}
            aria-label="Zoom in"
            className="p-1.5 rounded-md bg-slate-900 border border-slate-800 hover:border-slate-700 cursor-pointer"
          >
            <ZoomIn className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      <div className="flex-1 overflow-auto p-6 flex justify-center items-start">
        <div
          className="relative shadow-2xl rounded-sm overflow-hidden bg-white border border-slate-700/80 transition-all"
          style={{
            width: `${Math.round(680 * zoom)}px`,
            aspectRatio: `${page.width} / ${page.height}`,
          }}
        >
          <img
            src={page.image_url}
            alt={`Rendered PDF Page ${page.page_number}`}
            className="w-full h-full object-contain block select-none"
          />

          {showBoxes && (
            <svg
              data-testid="cnn-svg-overlay"
              viewBox={`0 0 ${page.width} ${page.height}`}
              className="absolute inset-0 w-full h-full"
            >
              {visibleRegions.map((reg) => {
                const [x1, y1, x2, y2] = reg.bbox_px;
                const w = x2 - x1;
                const h = y2 - y1;
                const color = colors[reg.category] ?? "#3B82F6";
                const isSelected = reg.id === selectedRegionId;
                const isHovered = reg.id === hoveredId;

                const labelText = `${reg.category} ${Math.round(reg.confidence * 100)}%`;
                const pillWidth = Math.min(page.width, Math.max(128, labelText.length * 10));
                const pillX = Math.min(x1, Math.max(0, page.width - pillWidth));
                const pillY = y1 >= 28 ? y1 - 26 : y1 + 2;

                return (
                  <g
                    key={reg.id}
                    data-region-id={reg.id}
                    onClick={() => onSelectRegion(reg)}
                    onMouseEnter={() => setHoveredId(reg.id)}
                    onMouseLeave={() => setHoveredId(null)}
                    className={`cursor-pointer ${isSelected ? "spotlight-box" : ""}`}
                  >
                    <rect
                      x={x1}
                      y={y1}
                      width={w}
                      height={h}
                      fill={color}
                      fillOpacity={isSelected ? 0.22 : isHovered ? 0.14 : 0.06}
                      stroke={color}
                      strokeWidth={isSelected ? 6 : isHovered ? 4 : 2.5}
                      rx={3}
                    />
                    {isSelected && (
                      <rect
                        x={Math.max(2, x1 - 8)}
                        y={Math.max(2, y1 - 8)}
                        width={Math.min(page.width - 4, w + 16)}
                        height={Math.min(page.height - 4, h + 16)}
                        fill="none"
                        stroke="#FACC15"
                        strokeWidth={4}
                        strokeDasharray="12 6"
                        rx={6}
                      />
                    )}
                    <rect
                      x={pillX}
                      y={pillY}
                      width={pillWidth}
                      height={24}
                      fill={color}
                      rx={4}
                    />
                    <text
                      x={pillX + 7}
                      y={pillY + 17}
                      fill="#FFFFFF"
                      fontSize="14"
                      fontWeight="700"
                      fontFamily="system-ui, -apple-system, sans-serif"
                    >
                      {labelText}
                    </text>
                  </g>
                );
              })}
            </svg>
          )}
        </div>
      </div>
    </main>
  );
};
