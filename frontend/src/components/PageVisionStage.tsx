import React, { useMemo, useState } from "react";
import { ChevronLeft, ChevronRight, Minus, Plus } from "lucide-react";
import {
  DEFAULT_CATEGORY_COLORS,
  type PageDetail,
  type RegionItem,
} from "../types";

interface PageVisionStageProps {
  page: PageDetail | null;
  pageCount: number;
  minConf: number;
  onChangeMinConf: (val: number) => void;
  showBoxes: boolean;
  onToggleBoxes: () => void;
  selectedRegionId: string | null;
  onSelectRegion: (region: RegionItem) => void;
  onChangePage: (pageNumber: number) => void;
  categoryColors: Record<string, string>;
}

export const PageVisionStage: React.FC<PageVisionStageProps> = ({
  page,
  pageCount,
  minConf,
  onChangeMinConf,
  showBoxes,
  onToggleBoxes,
  selectedRegionId,
  onSelectRegion,
  onChangePage,
  categoryColors,
}) => {
  const [zoom, setZoom] = useState<number>(1.0);
  const [hoveredId, setHoveredId] = useState<string | null>(null);

  const colors = useMemo(
    () => ({ ...DEFAULT_CATEGORY_COLORS, ...categoryColors }),
    [categoryColors]
  );

  const orderedRegions = useMemo(() => {
    if (!page) return [];
    const filtered = page.regions.filter((r) => r.confidence >= minConf);
    // Keep active/hovered regions painted on top so their corner tags never sit behind neighbors
    return [...filtered].sort((a, b) => {
      const rank = (id: string) =>
        id === selectedRegionId ? 2 : id === hoveredId ? 1 : 0;
      return rank(a.id) - rank(b.id);
    });
  }, [page, minConf, selectedRegionId, hoveredId]);

  if (!page) {
    return (
      <main className="flex-1 flex items-center justify-center bg-[#0E1015] text-[#8B93A7] text-xs font-mono">
        Loading rendered PDF page...
      </main>
    );
  }

  return (
    <main className="flex-1 bg-[#0E1015] relative flex flex-col min-w-0 overflow-hidden">
      <div className="flex-1 overflow-auto px-8 pt-5 pb-16 flex flex-col items-center">
        {/* Centered Floating Pill Toolbar */}
        <div className="sticky top-0 z-20 mb-6 flex items-center gap-3.5 px-4 py-1.5 rounded-full bg-[#1B1F2A]/90 backdrop-blur-md border border-[#262B38] shadow-[0_8px_24px_-4px_rgba(0,0,0,0.45)] text-[#F4F5F7] whitespace-nowrap select-none">
          {/* Page Stepper */}
          <div className="flex items-center gap-1">
            <button
              type="button"
              disabled={page.page_number <= 1}
              onClick={() => onChangePage(page.page_number - 1)}
              aria-label="Previous page"
              className="w-6 h-6 rounded-full flex items-center justify-center text-[#8B93A7] hover:text-[#F4F5F7] hover:bg-[#262B38] disabled:opacity-35 disabled:pointer-events-none transition-colors cursor-pointer"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <span className="font-mono tabular-nums text-xs font-medium px-1.5 text-[#F4F5F7]">
              {`Page ${page.page_number} / ${pageCount}`}
            </span>
            <button
              type="button"
              disabled={page.page_number >= pageCount}
              onClick={() => onChangePage(page.page_number + 1)}
              aria-label="Next page"
              className="w-6 h-6 rounded-full flex items-center justify-center text-[#8B93A7] hover:text-[#F4F5F7] hover:bg-[#262B38] disabled:opacity-35 disabled:pointer-events-none transition-colors cursor-pointer"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>

          <div className="h-3.5 w-px bg-[#262B38]" />

          {/* Zoom Controls (65%–175%) */}
          <div className="flex items-center gap-1">
            <button
              type="button"
              onClick={() => setZoom((z) => Math.max(0.65, +(z - 0.15).toFixed(2)))}
              aria-label="Zoom out"
              className="w-6 h-6 rounded-full flex items-center justify-center text-[#8B93A7] hover:text-[#F4F5F7] hover:bg-[#262B38] transition-colors cursor-pointer"
            >
              <Minus className="w-3.5 h-3.5" />
            </button>
            <button
              type="button"
              onClick={() => setZoom(1.0)}
              title="Reset zoom to 100%"
              className="font-mono tabular-nums text-xs text-[#F4F5F7] w-11 text-center cursor-pointer"
            >
              {Math.round(zoom * 100)}%
            </button>
            <button
              type="button"
              onClick={() => setZoom((z) => Math.min(1.75, +(z + 0.15).toFixed(2)))}
              aria-label="Zoom in"
              className="w-6 h-6 rounded-full flex items-center justify-center text-[#8B93A7] hover:text-[#F4F5F7] hover:bg-[#262B38] transition-colors cursor-pointer"
            >
              <Plus className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="h-3.5 w-px bg-[#262B38]" />

          {/* SVG Boxes Toggle Switch */}
          <button
            type="button"
            role="switch"
            aria-checked={showBoxes}
            aria-label="Boxes"
            onClick={onToggleBoxes}
            className="inline-flex items-center gap-2 cursor-pointer group"
          >
            <span className="text-xs text-[#8B93A7] group-hover:text-[#F4F5F7] transition-colors">
              Boxes
            </span>
            <span
              className={`relative inline-flex h-4 w-7 items-center rounded-full transition-colors ${
                showBoxes ? "bg-[#4F46E5]" : "bg-[#262B38]"
              }`}
            >
              <span
                className={`inline-block h-3 w-3 rounded-full bg-[#F4F5F7] transition-transform ${
                  showBoxes ? "translate-x-3.5" : "translate-x-0.5"
                }`}
              />
            </span>
          </button>

          <div className="h-3.5 w-px bg-[#262B38]" />

          {/* Client-Side Confidence Slider (20%–90%) */}
          <div className="flex items-center gap-2">
            <label htmlFor="conf-slider" className="text-xs text-[#8B93A7]">
              Conf
            </label>
            <input
              id="conf-slider"
              type="range"
              min={0.2}
              max={0.9}
              step={0.05}
              value={minConf}
              onChange={(e) => onChangeMinConf(parseFloat(e.target.value))}
              className="w-18 studio-slider cursor-pointer"
            />
            <span className="font-mono tabular-nums text-xs font-medium text-[#F4F5F7] w-8 text-right">
              {Math.round(minConf * 100)}%
            </span>
          </div>
        </div>

        {/* Hero PDF Page Sheet */}
        <div
          className="relative rounded-[2px] overflow-hidden bg-white shadow-[0_16px_40px_-8px_rgba(0,0,0,0.65)] ring-1 ring-white/10 transition-[width] duration-150 shrink-0"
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
              {orderedRegions.map((reg) => {
                const [x1, y1, x2, y2] = reg.bbox_px;
                const w = x2 - x1;
                const h = y2 - y1;
                const color = colors[reg.category] ?? "#2563EB";
                const isSelected = reg.id === selectedRegionId;
                const isHovered = reg.id === hoveredId;
                const showTag = isHovered || isSelected;

                const labelText = `${reg.category} · ${Math.round(reg.confidence * 100)}%`;
                const tagHeight = 22;
                const tagWidth = Math.min(
                  page.width,
                  Math.max(96, labelText.length * 8.6 + 16)
                );
                const tagX = Math.min(x1, Math.max(0, page.width - tagWidth));
                const tagY = y1 >= tagHeight + 4 ? y1 - tagHeight - 2 : y1 + 2;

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
                      fillOpacity={isSelected ? 0.14 : isHovered ? 0.11 : 0.05}
                      stroke={color}
                      strokeWidth={isSelected || isHovered ? 2 : 1.5}
                      vectorEffect="non-scaling-stroke"
                      rx={3}
                    />

                    {isSelected && (
                      <>
                        <rect
                          x={Math.max(2, x1 - 6)}
                          y={Math.max(2, y1 - 6)}
                          width={Math.min(page.width - 4, w + 12)}
                          height={Math.min(page.height - 4, h + 12)}
                          fill="none"
                          stroke="#FACC15"
                          strokeWidth={2}
                          strokeDasharray="6 4"
                          vectorEffect="non-scaling-stroke"
                          rx={4}
                        />
                        {/* Corner Spotlight Handles */}
                        <rect
                          x={Math.max(0, x1 - 4)}
                          y={Math.max(0, y1 - 4)}
                          width={8}
                          height={8}
                          fill="#FACC15"
                          rx={1.5}
                        />
                        <rect
                          x={Math.min(page.width - 8, x2 - 4)}
                          y={Math.max(0, y1 - 4)}
                          width={8}
                          height={8}
                          fill="#FACC15"
                          rx={1.5}
                        />
                        <rect
                          x={Math.max(0, x1 - 4)}
                          y={Math.min(page.height - 8, y2 - 4)}
                          width={8}
                          height={8}
                          fill="#FACC15"
                          rx={1.5}
                        />
                        <rect
                          x={Math.min(page.width - 8, x2 - 4)}
                          y={Math.min(page.height - 8, y2 - 4)}
                          width={8}
                          height={8}
                          fill="#FACC15"
                          rx={1.5}
                        />
                      </>
                    )}

                    {showTag && (
                      <g className="pointer-events-none">
                        <rect
                          x={tagX}
                          y={tagY}
                          width={tagWidth}
                          height={tagHeight}
                          fill={isSelected ? "#FACC15" : color}
                          rx={4}
                        />
                        <text
                          x={tagX + 8}
                          y={tagY + 15}
                          fill={isSelected ? "#0E1015" : "#FFFFFF"}
                          fontSize="12"
                          fontWeight="600"
                          fontFamily="'JetBrains Mono', ui-monospace, monospace"
                        >
                          {labelText}
                        </text>
                      </g>
                    )}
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
